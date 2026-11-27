import { expect, it as test } from "vitest";

import { inspectAndroidHost } from "../../../src/platform/androidHostDoctor.js";
import { isAndroidHost } from "../../../src/platform/hostPlatform.js";

const it = test.skipIf(process.platform === "win32");

it("returns no checks on non-Android hosts", () => {
  if (isAndroidHost()) return;
  expect(inspectAndroidHost()).toEqual([]);
});

it("returns three checks on Android hosts", () => {
  if (!isAndroidHost()) return;
  const checks = inspectAndroidHost();
  expect(checks).toHaveLength(6);
  const names = checks.map((check) => check.name).sort();
  expect(names).toEqual([
    "android-apk-toolchain",
    "android-java-runtime",
    "android-rizin",
    "android-shizuku",
    "android-termux-exec-interceptor",
    "android-writable-temp",
  ]);
  // Every check carries a classification and a remediation when it fails.
  for (const check of checks) {
    expect(typeof check.ok).toBe("boolean");
    expect(typeof check.classification).toBe("string");
    if (!check.ok) {
      expect(typeof check.remediation).toBe("string");
      expect((check.remediation ?? "").length).toBeGreaterThan(0);
    }
  }
});

it("classifies the Termux exec interceptor as missing when PREFIX is unset", () => {
  if (!isAndroidHost()) return;
  const original = process.env.PREFIX;
  delete process.env.PREFIX;
  try {
    const check = inspectAndroidHost().find(
      (candidate) => candidate.name === "android-termux-exec-interceptor",
    );
    expect(check).toBeDefined();
    expect(check?.ok).toBe(false);
    expect(check?.classification).toBe("missing_dependency");
  } finally {
    if (original !== undefined) process.env.PREFIX = original;
  }
});
