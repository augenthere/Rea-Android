/**
 * B-Bla (Break-BLA) — BLA counter-measures module.
 *
 * Re-exports all BLA detection, budget-raising, deobfuscation, canary-stripping,
 * seal-bypass, and runtime-cleaning utilities.
 */

export { detectBla, type BlaDetectionInput, type BlaDetectionResult } from "./bla-detect.js";
export { autoRaiseBudget, getBaseBudget, raiseBudgetForBla, type BlaBudgetLimits, type RaisedBlaBudget, BLA_BUDGET_CONFIG } from "./bla-budget.js";
export { decryptBlaString, extractEncryptedStrings, type EncryptedString, type DecryptionResult } from "./bla-deobfuscate.js";
export { stripCanaries, type DecanaryResult } from "./bla-decanary.js";
export { unseal, detectSeals, neutralizeSealVerification, handleSidecarFiles, type SealValue, type UnsealResult } from "./bla-unseal.js";
export { cleanEnvironment, type CleanEnvironmentOptions, type CleanEnvironmentResult } from "./bla-runtime.js";

/**
 * Fission decompiler integration.
 */
export { 
  isFissionAvailable, 
  getDecompilerOptions, 
  promptDecompilerChoice, 
  runFissionDecomp, 
  type FissionConfig, 
  type FissionResult, 
  type DecompilerOption,
  type DecompilerChoice,
} from "./fission.js";
