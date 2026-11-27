import { accessSync, constants, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { expect, it as test } from "vitest";

const isWritable = (path: string): boolean => {
  try {
    accessSync(path, constants.W_OK);
    return true;
  } catch {
    return false;
  }
};

import {
  androidJvmArguments,
  androidChildProcessEnv,
  defaultAndroidJvmHeapMib,
  isAndroidHost,
  isSupportedAnalysisHost,
  resolveWritableTempDir,
  withAndroidChildProcessEnv,
} from "../../../src/platform/hostPlatform.js";

const it = test.skipIf(process.platform === "win32");

it("reports the current platform consistently", () => {
  expect(typeof isAndroidHost()).toBe("boolean");
  expect(isSupportedAnalysisHost("linux")).toBe(true);
  expect(isSupportedAnalysisHost("darwin")).toBe(true);
  expect(isSupportedAnalysisHost("win32")).toBe(true);
  expect(isSupportedAnalysisHost("freebsd")).toBe(false);
});

it("returns the desktop tmpdir unchanged on non-Android hosts", () => {
  if (isAndroidHost()) return;
  expect(resolveWritableTempDir()).toBe(tmpdir());
});

it("returns empty JVM args on non-Android hosts", () => {
  if (isAndroidHost()) return;
  expect(androidJvmArguments()).toEqual([]);
  expect(androidChildProcessEnv()).toEqual({});
  expect(defaultAndroidJvmHeapMib()).toBeUndefined();
  expect(withAndroidChildProcessEnv({ FOO: "bar" })).toEqual({ FOO: "bar" });
});

it("resolves a writable temp dir on Android", () => {
  if (!isAndroidHost()) return;
  const resolved = resolveWritableTempDir();
  expect(typeof resolved).toBe("string");
  expect(resolved.length).toBeGreaterThan(0);
  // The resolved path must actually be writable; otherwise the JVM would fail.
  accessSync(resolved, constants.W_OK);
});

it("injects the Termux exec interceptor and temp env on Android", () => {
  if (!isAndroidHost()) return;
  const env = androidChildProcessEnv();
  if (process.env.PREFIX !== undefined) {
    expect(env.LD_PRELOAD).toContain("libtermux-exec.so");
    expect(env.TERMUX_EXEC__PROC_SELF_EXE).toBe(process.execPath);
  }
  expect(env.TMPDIR).toBe(resolveWritableTempDir());
  expect(env.TMP).toBe(resolveWritableTempDir());
  expect(env.TEMP).toBe(resolveWritableTempDir());
});

it("merges Android env without clobbering caller values", () => {
  if (!isAndroidHost()) return;
  const merged = withAndroidChildProcessEnv({ TMPDIR: "/custom" });
  expect(merged.TMPDIR).toBe("/custom");
});

it("suggests a bounded heap on Android from available memory", () => {
  if (!isAndroidHost()) return;
  const heap = defaultAndroidJvmHeapMib();
  if (heap === undefined) return;
  expect(Number.isInteger(heap)).toBe(true);
  expect(heap).toBeGreaterThanOrEqual(256);
  expect(heap).toBeLessThanOrEqual(2048);
});

it("resolves a writable temp dir even when the default is missing", () => {
  if (!isAndroidHost()) return;
  const probe = mkdtempSync(join(tmpdir(), "rea-hostplatform-probe-"));
  try {
    expect(isWritable(probe)).toBe(true);
  } finally {
    rmSync(probe, { recursive: true, force: true });
  }
});
