/**
 * Fission decompiler integration module.
 *
 * Provides Fission decompiler integration as an alternative to Ghidra.
 */

export interface FissionConfig {
  binaryPath: string;
  resourceRoot: string;
  functionAddress?: string;
  decompileAll?: boolean;
  timeoutMs?: number;
}

export interface FissionResult {
  success: boolean;
  output?: string;
  error?: string;
  functionsFound?: number;
}

export interface DecompilerOption {
  name: string;
  description: string;
  pros: string[];
  cons: string[];
  available: boolean;
}

const FISSION_HOME = "/data/local/tmp/androidharness-scratch/fission/fission-aarch64-linux-android";
const FISSION_RESOURCE_ROOT = "/data/local/tmp/androidharness-scratch/fission/fission-aarch64-linux-android/share/fission";

export function isFissionAvailable(): boolean {
  const fs = require("node:fs");
  try {
    return require("node:fs").existsSync(`${FISSION_HOME}/bin/fission_cli`);
  } catch {
    return false;
  }
}

export function getDecompilerOptions(): DecompilerOption[] {
  const ghidraAvailable = true; // Ghidra is always available if setup completed
  const fissionAvailable = isFissionAvailable();

  return [
    {
      name: "Ghidra",
      description: "NSA's mature decompiler with Java-based analysis engine",
      pros: [
        "Mature, battle-tested decompiler (20+ years)",
        "Supports all major architectures (ARM64, x86, MIPS, PPC, etc.)",
        "Rich type recovery and symbol recovery",
        "Full GUI available on desktop",
        "Proven track record on complex binaries",
      ],
      cons: [
        "Requires JVM (Java 17) — heavier memory footprint",
        "Ghidra decompiler binary needs specific libc++_shared.so on Android",
        "Auto-analysis crashes on Android headless (requires -noanalysis workaround)",
        "Slower startup and analysis due to JVM warmup",
      ],
      available: ghidraAvailable,
    },
    {
      name: "Fission",
      description: "Rust-native, CLI-first decompiler with Ghidra SLEIGH specs",
      pros: [
        "Native Rust — no JVM overhead, faster startup",
        "Lower memory footprint (~180 MB RSS vs 512MB+ for Ghidra)",
        "Built-in semantic verification (emulator + solver)",
        "Native JSON output, MCP-native for AI agents",
        "Single binary + resources (~117 MB total)",
      ],
      cons: [
        "Pre-1.0 (pre-1.0, ~29 stars) — less mature",
        "No APK/DEX support (need JADX separately)",
        "Fewer architectures than Ghidra (core: ARM64, x86-64, ARM32, MIPS, PPC, RISC-V)",
        "SLEIGH specs must be bundled correctly (resource root required)",
        "Less mature type recovery and symbol recovery",
      ],
      available: fissionAvailable,
    },
  ];
}

export interface DecompilerChoice {
  selected: "ghidra" | "fission";
  reason?: string;
}

export async function promptDecompilerChoice(): Promise<DecompilerChoice> {
  const options = getDecompilerOptions();

  console.log("\n╔════════════════════════════════════════════════════════════╗");
  console.log("║          Choose Decompiler for Native Binary                 ║");
  console.log("╚════════════════════════════════════════════════════════════╝\n");

  options.forEach((opt, i) => {
    const status = opt.available ? "✅ Available" : "❌ Unavailable";
    console.log(`${i + 1}. ${opt.name} — ${status}`);
    console.log(`   ${opt.description}\n`);
    console.log("   Pros:");
    opt.pros.forEach((p) => console.log(`     + ${p}`));
    console.log("   Cons:");
    opt.cons.forEach((c) => console.log(`     - ${c}`));
    console.log("");
  });

  // For non-interactive use, default to Ghidra if available
  // In real CLI, would prompt user; here we default to Ghidra
  const available = options.filter((o) => o.available);
  const defaultChoice = available.find((o) => o.name === "Ghidra") || available[0];

  return {
    selected: defaultChoice.name.toLowerCase() as "ghidra" | "fission",
    reason: `Defaulting to ${defaultChoice.name} (${defaultChoice.available ? "available" : "unavailable"})`,
  };
}

export async function runFissionDecomp(config: FissionConfig): Promise<FissionResult> {
  const { spawn } = require("node:child_process");
  const fs = require("node:fs");

  if (!fs.existsSync(config.binaryPath)) {
    return { success: false, error: `Binary not found: ${config.binaryPath}` };
  }

  if (!config.resourceRoot || !require("node:fs").existsSync(config.resourceRoot)) {
    return { success: false, error: "Fission resource root not found. Run setup first." };
  }

  const binaryName = config.binaryPath.split("/").pop() || "binary";
  const outputPath = config.functionAddress
    ? `/tmp/fission_decomp_${Date.now()}.txt`
    : `/tmp/fission_decomp_${binaryName}_${Date.now()}.txt`;

  const args = [
    "--resource-root",
    config.resourceRoot,
    "decomp",
    config.binaryPath,
  ];

  if (config.functionAddress) {
    args.push("--addr", config.functionAddress);
  } else if (config.decompileAll) {
    args.push("--all");
  } else {
    // Default: try to decompile entry point or first function
    args.push("--all");
  }

  const timeout = config.timeoutMs || 300000;

  return new Promise((resolve) => {
    const child = spawn(`${FISSION_HOME}/bin/fission_cli`, args, {
      timeout: config.timeoutMs || 300000,
      env: {
        ...process.env,
        FISSION_RESOURCE_ROOT: config.resourceRoot,
      },
    });

    let stdout = "";
    let stderr = "";

    child.stdout.on("data", (data) => (stdout += data.toString()));
    child.stderr.on("data", (data) => (stderr += data.toString()));

    child.on("close", (code) => {
      if (code === 0 && stdout.trim()) {
        const funcCount = (stdout.match(/^Function:|^=====/gm) || []).length;
        resolve({ success: true, output: stdout, functionsFound: funcCount });
      } else {
        resolve({ success: false, error: stderr || `Exit code ${code}` });
      }
    });

    child.on("error", (err) => {
      resolve({ success: false, error: err.message });
    });
  });
}

export default {
  isFissionAvailable,
  getDecompilerOptions,
  promptDecompilerChoice,
  runFissionDecomp,
};
