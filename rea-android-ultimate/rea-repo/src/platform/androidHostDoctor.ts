/**
 * Android host diagnostics surfaced through `rea doctor`.
 *
 * These checks only run on Android (Termux/AndroidHarness) hosts; on other
 * platforms the caller should skip them. They cover the conditions REA needs
 * to launch any analysis tool on Android: a writable temp directory, the Termux
 * exec interceptor, and a usable Java runtime.
 */

import { accessSync, constants, readdirSync } from "node:fs";
import { spawnSync } from "node:child_process";
import type { DoctorCheck } from "../application/Doctor.js";
import {
  androidJvmArguments,
  defaultAndroidJvmHeapMib,
  isAndroidHost,
  resolveWritableTempDir,
} from "./hostPlatform.js";
import {
  androidToolchainSummary,
  findGhidra,
  findRizin,
} from "./androidToolchain.js";
import {
  findRish,
  shizukuStatus,
} from "./androidShizuku.js";

const isWritable = (path: string): boolean => {
  try {
    accessSync(path, constants.W_OK);
    return true;
  } catch {
    return false;
  }
};

const isExecutable = (path: string): boolean => {
  try {
    accessSync(path, constants.F_OK | constants.X_OK);
    return true;
  } catch {
    return false;
  }
};

/** Resolve a runnable java binary from JAVA_HOME or PATH on Android. */
const resolveJavaBinary = (javaHome: string | undefined): string | undefined => {
  if (javaHome !== undefined) {
    const direct = `${javaHome}/bin/java`;
    if (isExecutable(direct)) return direct;
    // Termux layout: JAVA_HOME points at lib/jvm with JDK subdirs.
    try {
      const candidates = readdirSync(javaHome, { withFileTypes: true })
        .filter((entry) => entry.isDirectory())
        .map((entry) => `${javaHome}/${entry.name}/bin/java`)
        .filter((candidate) => isExecutable(candidate));
      if (candidates.length > 0) return candidates[0];
    } catch {
      // Fall through to PATH lookup below.
    }
    return undefined;
  }
  return "java";
};

/** Probe the Termux exec interceptor used to run binaries under app data. */
const inspectTermuxExecInterceptor = (): DoctorCheck => {
  const prefix = process.env.PREFIX;
  if (prefix === undefined || prefix.length === 0) {
    return {
      name: "android-termux-exec-interceptor",
      ok: false,
      classification: "missing_dependency",
      detail: "PREFIX is not set; Termux exec interceptor cannot be located.",
      remediation:
        "Run inside a Termux/AndroidHarness environment where PREFIX points at the Termux root.",
    };
  }
  const preload = `${prefix}/lib/libtermux-exec.so`;
  if (!isExecutable(preload)) {
    return {
      name: "android-termux-exec-interceptor",
      ok: false,
      classification: "missing_dependency",
      detail: `Termux exec interceptor not found at ${preload}.`,
      remediation:
        "Reinstall Termux (`pkg install termux`) or update the AndroidHarness runtime so the exec interceptor is available.",
    };
  }
  return {
    name: "android-termux-exec-interceptor",
    ok: true,
    classification: "healthy",
    detail: `Termux exec interceptor available at ${preload}.`,
  };
};

/** Probe a writable temporary directory for JVM and tooling. */
const inspectWritableTemp = (): DoctorCheck => {
  const resolved = resolveWritableTempDir();
  if (!isWritable(resolved)) {
    return {
      name: "android-writable-temp",
      ok: false,
      classification: "config_drift",
      detail: `Resolved temp directory ${resolved} is not writable.`,
      remediation:
        "Set TMPDIR/TMP/TEMP to a writable directory under the app data path, or ensure /data/local/tmp is writable.",
    };
  }
  return {
    name: "android-writable-temp",
    ok: true,
    classification: "healthy",
    detail: `Writable temp directory resolved to ${resolved}.`,
    details: { tmpdir: resolved, jvm_args: [...androidJvmArguments()] },
  };
};

/** Probe a Java runtime suitable for jadx/ghidra on Android. */
const inspectJavaRuntime = (): DoctorCheck => {
  const javaHome = process.env.JAVA_HOME;
  const javaBin = resolveJavaBinary(javaHome);
  if (javaBin === undefined) {
    return {
      name: "android-java-runtime",
      ok: false,
      classification: "missing_dependency",
      detail:
        javaHome !== undefined
          ? `No java binary found under ${javaHome} (expected bin/java or a JDK subdir).`
          : "No java binary found on PATH.",
      remediation:
        "Install OpenJDK 17+ (`pkg install openjdk-17`), set JAVA_HOME to its root (e.g. $PREFIX/lib/jvm), or ensure `java` is on PATH.",
    };
  }
  let version: string | undefined;
  try {
    const versionResult = spawnSync(javaBin, ["-version"], {
      timeout: 15_000,
      stdio: ["pipe", "pipe", "pipe"],
    });
    if (versionResult.error !== undefined) throw versionResult.error;
    version = versionResult.stderr.toString("utf8").trim();
  } catch (cause) {
    return {
      name: "android-java-runtime",
      ok: false,
      classification: "missing_dependency",
      detail: `Java runtime ${javaBin} is unavailable: ${cause instanceof Error ? cause.message : String(cause)}.`,
      remediation:
        "Install OpenJDK 17+ (`pkg install openjdk-17`) and set JAVA_HOME, or point REA_JAVA_HOME at an existing JDK.",
    };
  }
  const major = /^.*version "(\d+)/u.exec(version)?.[1];
  if (major === undefined) {
    return {
      name: "android-java-runtime",
      ok: false,
      classification: "config_drift",
      detail: `Java runtime ${javaBin} reported an unparseable version.`,
      remediation: "Verify the selected Java runtime with `java -version`.",
    };
  }
  if (Number(major) < 17) {
    return {
      name: "android-java-runtime",
      ok: false,
      classification: "unsupported_host",
      detail: `Java runtime ${javaBin} is JDK ${major}; REA needs JDK 17 or newer.`,
      remediation: "Install OpenJDK 17+ (`pkg install openjdk-17`).",
    };
  }
  return {
    name: "android-java-runtime",
    ok: true,
    classification: "healthy",
    detail: `Java runtime ${javaBin} is JDK ${major}.`,
    details: { java_major: major, suggested_heap_mib: defaultAndroidJvmHeapMib() },
  };
};

/** Probe the APK-first toolchain (apktool, aapt2, jadx). */
const inspectApkToolchain = (): DoctorCheck => {
  const summary = androidToolchainSummary();
  const missing: string[] = [];
  if (summary.apktoolJar === undefined) missing.push("apktool.jar");
  if (summary.aapt2 === undefined) missing.push("aapt2");
  if (summary.jadxJar === undefined) missing.push("jadx");
  if (missing.length > 0) {
    return {
      name: "android-apk-toolchain",
      ok: false,
      classification: "missing_dependency",
      detail: `Missing APK analysis tools: ${missing.join(", ")}.`,
      remediation:
        "Install apktool (`pkg install apktool`) and aapt2, or place apktool.jar/jadx under the AndroidHarness workspace .harness directory.",
      details: { ...summary },
    };
  }
  return {
    name: "android-apk-toolchain",
    ok: true,
    classification: "healthy",
    detail: "apktool, aapt2, and jadx are available for APK-first analysis.",
    details: { ...summary },
  };
};

/** Probe Shizuku (rish) availability for system commands. */
const inspectShizuku = (): DoctorCheck => {
  const rish = findRish();
  if (rish === undefined) {
    return {
      name: "android-shizuku",
      ok: false,
      classification: "missing_dependency",
      detail: "rish (Shizuku shell loader) was not found in any candidate location.",
      remediation:
        "Copy rish and rish_shizuku.dex from the Shizuku app into an app-readable directory (e.g. $PREFIX/bin or /data/local/tmp) and set RISH_PATH.",
    };
  }
  const status = shizukuStatus();
  if (!status.available) {
    return {
      name: "android-shizuku",
      ok: false,
      classification: "runtime_failure",
      detail: `rish found at ${rish} but Shizuku service is not reachable (uid=${status.uid ?? "unknown"}).`,
      remediation:
        "Start the Shizuku service (app or adb) and grant permission to this app, then rerun rea doctor.",
    };
  }
  return {
    name: "android-shizuku",
    ok: true,
    classification: "healthy",
    detail: `Shizuku is available via rish at ${rish} (uid=${status.uid}).`,
  };
};

/** Probe rizin (native binary reverse engineering). */
const inspectRizin = (): DoctorCheck => {
  const rizin = findRizin();
  if (rizin === undefined) {
    return {
      name: "android-rizin",
      ok: false,
      classification: "missing_dependency",
      detail: "rizin was not found; native binary analysis is unavailable.",
      remediation: "Install rizin (`pkg install rizin`) for native binary reverse engineering.",
    };
  }
  return {
    name: "android-rizin",
    ok: true,
    classification: "healthy",
    detail: `rizin is available at ${rizin} (replaces Ghidra/Hopper/IDA on Android).`,
  };
};

/**
 * Probe Ghidra headless decompilation.
 *
 * Ghidra 11.0 DEV is bundled with REA Android V6 as a native ARM64 build.
 * The headless analyzeHeadless wrapper drives decompilation through the
 * native decompile binary, which requires libc++_shared.so with __ndk1
 * symbols. On some Android builds that shared library is unavailable, so
 * this check reports the decompile binary's executability as well as the
 * wrapper script's.
 */
const inspectGhidra = (): DoctorCheck => {
  const ghidra = findGhidra();
  if (ghidra === undefined) {
    return {
      name: "android-ghidra",
      ok: false,
      classification: "missing_dependency",
      detail: "Ghidra 11.0 DEV was not found; native decompilation is unavailable.",
      remediation: "Extract ghidra-arm64.tar.gz into the scratch directory (scratch/ghidra/ghidra_11.0_DEV) or set GHIDRA_HOME to the Ghidra installation root.",
    };
  }

  const analyzeHeadless = join(ghidra, "support", "analyzeHeadless");
  let headlessExecutable = false;
  try {
    accessSync(analyzeHeadless, constants.F_OK | constants.X_OK);
    headlessExecutable = true;
  } catch {
    // Not executable; report below.
  }

  const decompileBin = join(
    ghidra,
    "Ghidra",
    "Features",
    "Decompiler",
    "os",
    "linux_arm_64",
    "decompile",
  );
  let decompileExecutable = false;
  try {
    accessSync(decompileBin, constants.F_OK | constants.X_OK);
    decompileExecutable = true;
  } catch {
    // Not executable; report below.
  }

  if (!headlessExecutable) {
    return {
      name: "android-ghidra",
      ok: false,
      classification: "missing_dependency",
      detail: `Ghidra analyzeHeadless script is not executable at ${analyzeHeadless}.`,
      remediation: "Run sh setup.sh to fix file permissions, or extract ghidra-arm64.tar.gz again into the scratch directory.",
    };
  }

  if (!decompileExecutable) {
    return {
      name: "android-ghidra",
      ok: false,
      classification: "missing_dependency",
      detail: `Ghidra native decompiler binary is missing or not executable at ${decompileBin}. Native decompilation to C pseudocode will fail; rizin fallback is used instead.`,
      remediation: "Install libc++_shared.so from Android NDK r30 (arm64-v8a) into /tmp or set LD_LIBRARY_PATH to its directory, then rerun setup.sh. Without it, Ghidra headless decompilation falls back to rizin.",
    };
  }

  return {
    name: "android-ghidra",
    ok: true,
    classification: "healthy",
    detail: `Ghidra 11.0 DEV headless decompiler is available at ${ghidra} (analyzeHeadless + native decompile binary).`,
  };
};

/**
 * Compose Android host diagnostics. Returns an empty array on non-Android
 * hosts so callers can always spread the result into their check list.
 */
export const inspectAndroidHost = (): readonly DoctorCheck[] => {
  if (!isAndroidHost()) return [];
  return [
    inspectTermuxExecInterceptor(),
    inspectWritableTemp(),
    inspectJavaRuntime(),
    inspectApkToolchain(),
    inspectRizin(),
    inspectGhidra(),
    inspectShizuku(),
  ];
};
