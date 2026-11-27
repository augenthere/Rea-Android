/**
 * Host-platform helpers for environments where `process.platform` is not one
 * of the desktop values REA historically assumed (linux/darwin/win32).
 *
 * Android (Termux/AndroidHarness) reports `process.platform === "android"`.
 * Centralising the checks here keeps provider host gates, temp-directory
 * resolution, and spawn behaviour consistent instead of scattering string
 * comparisons across the codebase.
 */

import { accessSync, constants, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { isAbsolute } from "node:path";

export const isAndroidHost = (): boolean => process.platform === "android";

export const isWindowsHost = (): boolean => process.platform === "win32";

export const isMacHost = (): boolean => process.platform === "darwin";

export const isLinuxHost = (): boolean =>
  process.platform === "linux" || process.platform === "android";

/**
 * Candidate writable temp directories on an Android host, in priority order.
 * Mirrors the layout used by AndroidHarness (app-private Linux prefix) and
 * Termux, falling back to the system temp location.
 */
const ANDROID_TEMP_CANDIDATES = [
  process.env.TMPDIR,
  process.env.TMP,
  process.env.TEMP,
  "/data/user/0/com.androidharness.app/files/linux/tmp",
  "/data/local/tmp/androidharness-scratch",
  "/data/local/tmp",
];

const isWritableDir = (path: string): boolean => {
  try {
    accessSync(path, constants.W_OK);
    return true;
  } catch {
    return false;
  }
};

/**
 * Resolve a writable temporary directory for the current host.
 *
 * On Android the default `os.tmpdir()` often points at a non-existent or
 * non-writable `/tmp`, so we probe a prioritised list of known-writable
 * locations and fall back to `os.tmpdir()` (which is correct on desktop).
 */
export const resolveWritableTempDir = (): string => {
  if (isAndroidHost()) {
    for (const candidate of ANDROID_TEMP_CANDIDATES) {
      if (candidate !== undefined && candidate.length > 0 && isAbsolute(candidate) && isWritableDir(candidate)) {
        return candidate;
      }
    }
    // Last resort: try to create/use the app-private path even if the probe
    // failed (the caller is expected to mkdir it).
    const fallback = "/data/user/0/com.androidharness.app/files/linux/tmp";
    return fallback;
  }
  return tmpdir();
};

/**
 * Environment variables that should be propagated to child processes on an
 * Android host so the Termux exec interceptor and Android linker resolve
 * correctly. Returns an empty object on non-Android hosts.
 */
export const androidChildProcessEnv = (): Readonly<Record<string, string>> => {
  if (!isAndroidHost()) return {};
  const result: Record<string, string> = {};
  const prefix = process.env.PREFIX;
  if (prefix !== undefined && prefix.length > 0) {
    result.LD_PRELOAD = `${prefix}/lib/libtermux-exec-ld-preload.so`;
    result.TERMUX_EXEC__PROC_SELF_EXE = process.execPath;
  }
  const temp = resolveWritableTempDir();
  result.TMPDIR = temp;
  result.TMP = temp;
  result.TEMP = temp;
  return result;
};

/**
 * Merge Android child-process environment variables into a base environment.
 * On non-Android hosts returns the base unchanged.
 */
export const withAndroidChildProcessEnv = (
  base: Readonly<Record<string, string | undefined>>,
): Readonly<Record<string, string | undefined>> => {
  if (!isAndroidHost()) return base;
  const extra = androidChildProcessEnv();
  // If the caller passed an `env` object, merge the Android extras into it
  // instead of replacing the whole environment.
  const mergedEnv =
    base.env === undefined
      ? { ...process.env, ...extra }
      : { ...(base.env as Record<string, string | undefined>), ...extra };
  return { ...base, env: mergedEnv };
};

/**
 * JVM arguments that must be injected for Android hosts (writable tmpdir).
 */
export const androidJvmArguments = (): readonly string[] => {
  if (!isAndroidHost()) return [];
  return [`-Djava.io.tmpdir=${resolveWritableTempDir()}`];
};

/**
 * Suggest a conservative JVM heap (in MiB) for an Android host, based on
 * available memory. Returns undefined on non-Android hosts or when memory
 * cannot be determined, so callers keep their existing defaults.
 */
export const defaultAndroidJvmHeapMib = (): number | undefined => {
  if (!isAndroidHost()) return undefined;
  try {
    const meminfo = readFileSync("/proc/meminfo", "utf8");
    const match = /^MemAvailable:\s*(\d+)\s*kB/mu.exec(meminfo);
    if (match === null) return undefined;
    const availableKb = Number(match[1]);
    if (!Number.isFinite(availableKb) || availableKb <= 0) return undefined;
    // Use ~25% of available memory, clamped to a sane phone range.
    const mib = Math.floor((availableKb / 1024) * 0.25);
    return Math.min(Math.max(mib, 256), 2048);
  } catch {
    return undefined;
  }
};

/**
 * Returns true when the given platform string is one REA can run analysis on.
 * Keeps the definition in one place so provider host gates stay consistent.
 */
export const isSupportedAnalysisHost = (platform: string = process.platform): boolean => {
  if (platform === "linux" || platform === "darwin" || platform === "android") return true;
  if (platform === "win32") return true; // x64 checked separately by callers
  return false;
};
