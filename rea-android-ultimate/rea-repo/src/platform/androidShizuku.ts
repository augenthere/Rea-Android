/**
 * Shizuku integration for Android (Termux/AndroidHarness) hosts.
 *
 * Shizuku grants ADB-shell (UID 2000) privileges to apps without root. On
 * Android, system commands such as `pm`, `am`, `logcat` and `dumpsys` require
 * those privileges; running them as the app UID fails with permission denied.
 *
 * Shizuku ships a `rish` shell loader that runs a command with Shizuku
 * privileges. This module detects `rish`, validates that the Shizuku service is
 * reachable, and exposes a helper to run commands through it.
 */

import { accessSync, constants } from "node:fs";
import { execFileSync, spawnSync } from "node:child_process";
import { isAbsolute, join } from "node:path";

const isExecutable = (path: string): boolean => {
  try {
    accessSync(path, constants.F_OK | constants.X_OK);
    return true;
  } catch {
    return false;
  }
};

/** Candidate rish loader locations. */
const RISH_CANDIDATES = [
  process.env.RISH_PATH,
  "/storage/emulated/0/Podcasts/rish",
  "/data/local/tmp/rish",
  "/data/local/tmp/androidharness-scratch/rish",
  "/data/user/0/com.androidharness.app/files/rish",
];

export const findRish = (): string | undefined => {
  const fromPath = process.env.PATH?.split(":")
    .map((dir) => join(dir, "rish"))
    .find(isExecutable);
  if (fromPath !== undefined) return fromPath;
  return RISH_CANDIDATES.find(isExecutable);
};

const shizukuEnv = {
  ...process.env,
  RISH_APPLICATION_ID: "com.androidharness.app",
  MANAGER_APPLICATION_ID: "moe.shizuku.privileged.api",
};

export const shizukuAvailable = (): boolean => {
  const rish = findRish();
  if (rish === undefined) return false;
  try {
    const result = spawnSync(rish, ["-c", "id"], {
      encoding: "utf8",
      timeout: 15_000,
      env: shizukuEnv,
      stdio: ["ignore", "pipe", "pipe"],
    });
    const output = `${result.stdout ?? ""}\n${result.stderr ?? ""}`;
    return /uid=2000/u.test(output);
  } catch {
    return false;
  }
};

export const shizukuShell = (
  command: string,
  timeoutMs: number = 30_000,
): string => {
  const rish = findRish();
  if (rish === undefined) throw new Error("rish not found");
  return execFileSync(rish, ["-c", command], {
    encoding: "utf8",
    timeout: timeoutMs,
    env: shizukuEnv,
  });
};

export const shizukuStatus = (): {
  readonly available: boolean;
  readonly rishPath: string | undefined;
  readonly uid: string | undefined;
} => {
  const rish = findRish();
  if (rish === undefined)
    return { available: false, rishPath: undefined, uid: undefined };
  try {
    const result = spawnSync(rish, ["-c", "id"], {
      encoding: "utf8",
      timeout: 15_000,
      env: shizukuEnv,
      stdio: ["ignore", "pipe", "pipe"],
    });
    const output = `${result.stdout ?? ""}\n${result.stderr ?? ""}`.trim();
    const uid = /uid=(\d+)/u.exec(output)?.[1];
    return { available: uid === "2000", rishPath: rish, uid };
  } catch {
    return { available: false, rishPath: rish, uid: undefined };
  }
};
