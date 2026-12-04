import { z } from "incur";
import { BlaDetectionInput, detectBla } from "../bla-detect.js";
import { autoRaiseBudget } from "../bla-budget.js";
import { decryptBlaString, extractEncryptedStrings } from "../bla-deobfuscate.js";
import { stripCanaries } from "../bla-decanary.js";
import { unseal } from "../bla-unseal.js";
import { cleanEnvironment } from "../bla-runtime.js";
import type { CliInstance } from "./types.js";
import type { Logger } from "pino";

export const registerBlaCommands = (
  cli: CliInstance,
  logger: Logger,
): void => {
  // bla-detect: Detect BLA hardening signatures
  cli.command("bla-detect", {
    description: "Detect BLA (Budget Limiting / Anti-analysis) hardening signatures in a target",
    args: z.object({
      path: z.string().describe("Path to the target file"),
    }),
    options: z.object({
      sidecars: z.string().optional().describe("Comma-separated sidecar file names"),
    }),
    run: async ({ args, options }) => {
      const fs = await import("node:fs");
      const content = fs.readFileSync(args.path, "utf-8");
      const sidecarFiles = options.sidecars?.split(",").map((s) => s.trim()) ?? [];
      const result = detectBla({ content, path: args.path, sidecarFiles });
      return result;
    },
  });

  // bla-budget: Auto-raise budgets for BLA targets
  cli.command("bla-budget", {
    description: "Auto-raise REA analysis budgets when BLA hardening is detected",
    args: z.object({
      path: z.string().describe("Path to the target file"),
    }),
    options: z.object({
      confidence: z.number().optional().default(0.4).describe("Confidence threshold for BLA detection"),
    }),
    run: async ({ args, options }) => {
      const fs = await import("node:fs");
      const content = fs.readFileSync(args.path, "utf-8");
      const detection = detectBla({ content, path: args.path });
      const budget = autoRaiseBudget(detection.confidence, options.confidence);
      return { detection, budget };
    },
  });

  // bla-deobfuscate: Decrypt BLA-encrypted strings
  cli.command("bla-deobfuscate", {
    description: "Decrypt BLA-encrypted strings (AST Span XOR + keystream)",
    args: z.object({
      path: z.string().describe("Path to the target file"),
    }),
    options: z.object({
      key: z.string().optional().describe("Hex decryption key"),
      nonce: z.string().optional().default("00").describe("Hex nonce"),
    }),
    run: async ({ args, options }) => {
      const fs = await import("node:fs");
      const content = fs.readFileSync(args.path, "utf-8");
      const tokens = extractEncryptedStrings(content);
      const key = options.key ? Buffer.from(options.key, "hex") : new Uint8Array(0);
      const nonce = options.nonce ? Buffer.from(options.nonce, "hex") : new Uint8Array([0]);
      const results = tokens.map((token) => {
        const cipher = Buffer.from(token, "hex");
        return decryptBlaString({ cipher: new Uint8Array(cipher) }, new Uint8Array(key), new Uint8Array(nonce));
      });
      return { tokens, results };
    },
  });

  // bla-decanary: Strip BLA canaries
  cli.command("bla-decanary", {
    description: "Strip BLA canaries, shadow state machines, and honey tokens from source",
    args: z.object({
      path: z.string().describe("Path to the source file"),
    }),
    options: z.object({
      output: z.string().optional().describe("Output file path"),
    }),
    run: async ({ args, options }) => {
      const fs = await import("node:fs");
      const content = fs.readFileSync(args.path, "utf-8");
      const result = stripCanaries(content);
      if (options.output) {
        fs.writeFileSync(options.output, result.cleaned);
      }
      return result;
    },
  });

  // bla-unseal: Neutralize sidecar entanglement
  cli.command("bla-unseal", {
    description: "Detect SHA-256 seals, neutralize verification, handle sidecar files",
    args: z.object({
      path: z.string().describe("Path to the source file"),
    }),
    options: z.object({
      sidecars: z.string().optional().describe("Comma-separated sidecar file names"),
    }),
    run: async ({ args, options }) => {
      const fs = await import("node:fs");
      const content = fs.readFileSync(args.path, "utf-8");
      const sidecarFiles = options.sidecars?.split(",").map((s) => s.trim()) ?? [];
      const result = unseal(content, sidecarFiles);
      return result;
    },
  });

  // bla-clean-env: Clean analysis environment
  cli.command("bla-clean-env", {
    description: "Clean analysis environment (hide Frida/CDP/Node Inspector, spoof process name)",
    options: z.object({
      processName: z.string().optional().default("python3").describe("Process name to spoof"),
      hideFrida: z.boolean().optional().default(true).describe("Hide Frida env vars"),
      hideCdp: z.boolean().optional().default(true).describe("Hide CDP env vars"),
      hideNodeInspector: z.boolean().optional().default(true).describe("Hide Node Inspector env vars"),
    }),
    run: async ({ options }) => {
      const result = cleanEnvironment({
        processName: options.processName,
        hideFrida: options.hideFrida,
        hideCdp: options.hideCdp,
        hideNodeInspector: options.hideNodeInspector,
      });
      return result;
    },
  });
};
