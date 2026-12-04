/**
 * Budget auto-raising module for BLA-targeted analysis.
 */

export interface BlaBudgetLimits {
  maxStrings: number;
  maxFunctions: number;
  maxDepth: number;
  maxMemoryMb: number;
  maxTimeMs: number;
}

export interface RaisedBlaBudget extends BlaBudgetLimits {
  raised: boolean;
  reason: string;
  raisedAt: string;
}

const DEFAULT_BUDGET: BlaBudgetLimits = {
  maxStrings: 10_000,
  maxFunctions: 5_000,
  maxDepth: 64,
  maxMemoryMb: 256,
  maxTimeMs: 30_000,
};

const BLA_TARGETED_BUDGET: BlaBudgetLimits = {
  maxStrings: 100_000,
  maxFunctions: 50_000,
  maxDepth: 256,
  maxMemoryMb: 1024,
  maxTimeMs: 300_000,
};

export function getBaseBudget(): BlaBudgetLimits {
  return { ...DEFAULT_BUDGET };
}

export function raiseBudgetForBla(detected: boolean, reason = "BLA detected"): RaisedBlaBudget {
  const base = detected ? BLA_TARGETED_BUDGET : DEFAULT_BUDGET;
  return {
    ...base,
    raised: detected,
    reason: detected ? reason : "no BLA detected; base budget retained",
    raisedAt: new Date().toISOString(),
  };
}

export function autoRaiseBudget(confidence: number, threshold = 0.4): RaisedBlaBudget {
  const detected = Number.isFinite(confidence) && confidence >= threshold;
  return raiseBudgetForBla(detected, `confidence ${confidence.toFixed(3)} >= ${threshold}`);
}

export const BLA_BUDGET_CONFIG = {
  default: DEFAULT_BUDGET,
  blaTargeted: BLA_TARGETED_BUDGET,
  threshold: 0.4,
};

export default autoRaiseBudget;
