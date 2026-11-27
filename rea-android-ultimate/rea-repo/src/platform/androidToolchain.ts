/**
 * Android (Termux/AndroidHarness) toolchain discovery for APK-first workflows.
 *
 * REA already ships Android analysis (jadx/apktool) as a first-class target.
 * On an Android host the supporting binaries (aapt2, apktool, jadx) are often
 * installed by Termux or by AndroidHarness itself, but not always on PATH or
 * with their supporting jars in the expected location. This module locates
 * them so doctor and setup can report and repair the gaps.
 */

import { accessSync, constants, readdirSync } from "node:fs";
import { isAbsolute, join } from "node:path";

const isExecutable = (path: string): boolean => {
  try {
    accessSync(path, constants.F_OK | constants.X_OK);
    return true;
  } catch {
    return false;
  }
};

/** Candidate apktool jar locations on an Android host. */
const APKTOOL_JAR_CANDIDATES = [
  process.env.REA_APKTOOL_JAR,
  "/storage/emulated/0/Android/data/com.androidharness.app/files/workspace/.harness/apktool.jar",
  "/data/local/tmp/androidharness/com.androidharness.app/files/workspace/.harness/apktool.jar",
  "/data/user/0/com.androidharness.app/files/.harness/apktool.jar",
];

/** Candidate jadx installation roots on an Android host. */
const JVM_ROOT_CANDIDATES = [
  process.env.REA_JADX_HOME,
  // Bundled with the workspace copy so the bridge JAR is self-contained.
  "/storage/emulated/0/Rea Android Ultimate - Archive/.harness/jadx",
  "/storage/emulated/0/Android/data/com.androidharness.app/files/workspace/.harness/jadx",
  "/data/local/tmp/androidharness/com.androidharness.app/files/workspace/.harness/jadx",
  "/data/user/0/com.androidharness.app/files/.harness/jadx",
];

export const findApktoolJar = (): string | undefined => {
  for (const candidate of APKTOOL_JAR_CANDIDATES) {
    if (candidate === undefined || candidate.length === 0) continue;
    if (!isAbsolute(candidate)) continue;
    try {
      accessSync(candidate, constants.F_OK | constants.R_OK);
      return candidate;
    } catch {
      // Try next candidate.
    }
  }
  return undefined;
};

export const findAapt2 = (): string | undefined => {
  const fromPath = process.env.PATH?.split(":")
    .map((dir) => join(dir, "aapt2"))
    .find(isExecutable);
  if (fromPath !== undefined) return fromPath;
  const candidates = [
    "/data/local/tmp/androidharness/com.androidharness.app/linux/bin/aapt2",
    "/data/user/0/com.androidharness.app/files/linux/bin/aapt2",
  ];
  return candidates.find(isExecutable);
};

/**
 * Find a jadx installation root, preferring one that contains the
 * jadx-headless-mcp bridge JAR. The bridge JAR provides the
 * JadxSession / SessionHolder / MCP Server classes that REA's APK
 * analysis requires. The plain jadx-1.5.6-all.jar engine lacks those
 * classes and cannot serve as the bridge.
 */
export const findJadxRoot = (): string | undefined => {
  // First pass: prefer roots containing the bridge JAR (jadx-headless-mcp).
  for (const candidate of JVM_ROOT_CANDIDATES) {
    if (candidate === undefined || candidate.length === 0) continue;
    if (!isAbsolute(candidate)) continue;
    try {
      const libDir = join(candidate, "lib");
      const jars = readdirSync(libDir).filter(
        (name) => name.startsWith("jadx") && name.endsWith("-all.jar"),
      );
      const bridge = jars.find((name) => name.startsWith("jadx-headless-mcp"));
      if (bridge !== undefined) return candidate;
    } catch {
      // Try next candidate.
    }
  }
  // Fall back to any jadx root containing a jadx-all jar (plain engine).
  for (const candidate of JVM_ROOT_CANDIDATES) {
    if (candidate === undefined || candidate.length === 0) continue;
    if (!isAbsolute(candidate)) continue;
    try {
      accessSync(join(candidate, "lib", "jadx-1.5.6-all.jar"), constants.F_OK);
      return candidate;
    } catch {
      // Try next candidate.
    }
  }
  return undefined;
};

export const findJadxJar = (): string | undefined => {
  const root = findJadxRoot();
  if (root === undefined) return undefined;
  try {
    const jars = readdirSync(join(root, "lib")).filter(
      (name) => name.startsWith("jadx") && name.endsWith("-all.jar"),
    );
    // Prefer the bridge JAR (jadx-headless-mcp) over the plain jadx engine.
    // The bridge JAR contains JadxSession/SessionHolder/MCP Server classes;
    // the plain engine does not.
    const bridge = jars.find((name) => name.startsWith("jadx-headless-mcp"));
    const jar = bridge ?? jars[0];
    return jar === undefined ? undefined : join(root, "lib", jar);
  } catch {
    return undefined;
  }
};

export const findRizin = (): string | undefined => {
  const fromPath = process.env.PATH?.split(":")
    .map((dir) => join(dir, "rizin"))
    .find(isExecutable);
  if (fromPath !== undefined) return fromPath;
  const candidates = [
    "/data/local/tmp/androidharness/com.androidharness.app/linux/bin/rizin",
    "/data/user/0/com.androidharness.app/files/linux/bin/rizin",
  ];
  return candidates.find(isExecutable);
};

/** Find the Ghidra installation root on an Android host.
 *
 * Ghidra is bundled with REA Android V6 as a headless ARM64 build. The
 * analyzeHeadless wrapper lives at <ghidra>/support/analyzeHeadless and the
 * native decompile binary lives at
 * <ghidra>/Ghidra/Features/Decompiler/os/linux_arm_64/decompile.
 */
export const findGhidra = (): string | undefined => {
  const fromEnv = process.env.GHIDRA_HOME;
  if (fromEnv !== undefined && fromEnv.length > 0) {
    if (isAbsolute(fromEnv)) {
      try {
        accessSync(fromEnv, constants.F_OK | constants.R_OK);
        return fromEnv;
      } catch {
        // Fall through to candidate search below.
      }
    }
  }
  const candidates = [
    "/data/local/tmp/androidharness/com.androidharness.app/linux/tmp/rea_port/ghidra/ghidra_11.0_DEV",
    "/data/user/0/com.androidharness.app/files/workspace/ghidra-install/ghidra_11.0_DEV",
    "/data/local/tmp/androidharness/com.androidharness.app/files/workspace/ghidra-install/ghidra_11.0_DEV",
  ];
  for (const candidate of candidates) {
    try {
      accessSync(join(candidate, "support", "analyzeHeadless"), constants.F_OK | constants.R_OK);
      return candidate;
    } catch {
      // Try next candidate.
    }
  }
  return undefined;
};

export const androidToolchainSummary = (): {
  readonly apktoolJar: string | undefined;
  readonly aapt2: string | undefined;
  readonly jadxRoot: string | undefined;
  readonly jadxJar: string | undefined;
  readonly rizin: string | undefined;
} => ({
  apktoolJar: findApktoolJar(),
  aapt2: findAapt2(),
  jadxRoot: findJadxRoot(),
  jadxJar: findJadxJar(),
  rizin: findRizin(),
});

export const androidApktoolCommand = (): string | undefined => {
  const jar = findApktoolJar();
  if (jar === undefined) return undefined;
  const java = process.env.JAVA_HOME
    ? `${process.env.JAVA_HOME}/bin/java`
    : "java";
  return `${java} -jar ${jar}`;
};
