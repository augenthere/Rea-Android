import { z } from "incur";
import {
  isFissionAvailable,
  getDecompilerOptions,
  promptDecompilerChoice,
  runFissionDecomp,
} from "../fission.js";
import type { CliInstance } from "./types.js";
import type { Logger } from "pino";

export const registerFissionCommands = (
  cli: CliInstance,
  logger: Logger,
): void => {
  // fission-available: Check if Fission is available
  cli.command("fission-available", {
    description: "Check if Fission decompiler is available",
    run: async () => {
      return { available: isFissionAvailable() };
    },
  });

  // fission-info: Show decompiler options
  cli.command("fission-info", {
    description: "Show available decompilers (Ghidra vs Fission) with pros/cons",
    run: async () => {
      const options = await import("../fission.js").then((m) => m.getDecompilerOptions());
      return { options };
    },
  });

  // fission-decomp: Decompile using Fission
  cli.command("fission-decomp", {
    description: "Decompile native binary using Fission",
    args: z.object({
      path: z.string().describe("Path to the native binary"),
    }),
    options: z.object({
      addr: z.string().optional().describe("Function address to decompile (hex)"),
      all: z.boolean().optional().default(false).describe("Decompile all functions"),
      timeout: z.number().optional().default(300000).describe("Timeout in ms"),
    }),
    run: async ({ args, options }) => {
      if (!require("node:fs").existsSync(args.path)) {
        throw new Error(`Binary not found: ${args.path}`);
      }

      const resourceRoot = "/data/local/tmp/androidharness-scratch/fission/fission-aarch64-linux-android/share/fission";
      if (!require("node:fs").existsSync(resourceRoot)) {
        throw new Error("Fission resources not found. Run setup first.");
      }

      const result = await runFissionDecomp({
        binaryPath: args.path,
        resourceRoot,
        functionAddress: options.addr,
        decompileAll: options.all,
        timeoutMs: options.timeout,
      });

      return result;
    },
  });

  // fission-choose: Interactive decompiler selection
  cli.command("fission-choose", {
    description: "Interactive decompiler selection (Ghidra vs Fission)",
    args: z.object({
      path: z.string().describe("Path to the native binary"),
    }),
    options: z.object({
      addr: z.string().optional().describe("Function address to decompile (hex)"),
      all: z.boolean().optional().default(false).describe("Decompile all functions"),
    }),
    run: async ({ args, options }) => {
      const options = await import("../fission.js").then((m) => m.getDecompilerOptions());

      console.log("\n╔════════════════════════════════════════════════════════════╗");
      console.log("║          Choose Decompiler for Native Binary                 ║");
      console.log("╚════════════════════════════════════════════════════════════╝\n");

      const available = options.filter((o) => o.available);
      if (available.length === 0) {
        console.log("No decompilers available!");
        return { error: "No decompilers available" };
      }

      console.log("Available decompilers:\n");
      available.forEach((opt, i) => {
        console.log(`${i + 1}. ${opt.name} — ${opt.description}`);
        console.log("   Pros:");
        opt.pros.forEach((p) => console.log(`     + ${p}`));
        console.log("   Cons:");
        opt.cons.forEach((c) => console.log(`     - ${c}`));
        console.log("");
      }

      // For non-interactive, auto-pick Ghidra as default
      const ghidra = options.find((o) => o.name === "Ghidra");
      const choice = available.find((o) => o.name === "Ghidra") || available[0];

      console.log(`Auto-selecting: ${choice.name} (use REA CLI for interactive selection)`);
      return { selected: choice.name.toLowerCase(), reason: `Auto-selected ${choice.name}` };
    },
  });

  // fission-decomp-all: Decompile all functions with Fission
  cli.command("fission-decomp-all", {
    description: "Decompile all functions in a binary using Fission",
    args: z.object({
      path: z.string().describe("Path to the native binary"),
    }),
    options: z.object({
      timeout: z.number().optional().default(600000).describe("Timeout in ms"),
      output: z.string().optional().describe("Output file path"),
    }),
    run: async ({ args, options }) => {
      const result = await (await import("../fission.js")).runFissionDecomp({
        binaryPath: args.path,
        resourceRoot: "/data/local/tmp/androidharness-scratch/fission/fission-aarch64-linux-android/share/fission",
        decompileAll: true,
        timeoutMs: options.timeout,
      });

      if (options.output && result.success && result.output) {
        const fs = await import("node:fs");
        fs.writeFileSync(options.output, result.output);
      }

      return result;
    },
  });
};
