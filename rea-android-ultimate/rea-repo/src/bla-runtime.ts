/**
 * Clean analysis environment module.
 *
 * Hides Frida/CDP/Node Inspector, spoofs process names and prepares a clean
 * environment for analysis.
 */

export interface CleanEnvironmentOptions {
  processName?: string;
  hideFrida?: boolean;
  hideCdp?: boolean;
  hideNodeInspector?: boolean;
}

export interface CleanEnvironmentResult {
  applied: string[];
  warnings: string[];
}

const FRIDA_ENV_VARS = ["FRIDA_PORT", "FRIDA_DEVICE", "FRIDA_SCRIPT"];
const CDP_ENV_VARS = ["CDP_PORT", "REMOTE_DEBUGGING_PORT"];
const NODE_INSPECTOR_ENV_VARS = ["NODE_OPTIONS", "NODE_INSPECT"];

export function cleanEnvironment(options: CleanEnvironmentOptions = {}): CleanEnvironmentResult {
  const applied: string[] = [];
  const warnings: string[] = [];

  const hideFrida = options.hideFrida ?? true;
  const hideCdp = options.hideCdp ?? true;
  const hideNodeInspector = options.hideNodeInspector ?? true;

  if (hideFrida) {
    for (const key of FRIDA_ENV_VARS) {
      if (process.env[key] !== undefined) {
        delete process.env[key];
        applied.push(`removed env ${key}`);
      }
    }
  }

  if (hideCdp) {
    for (const key of CDP_ENV_VARS) {
      if (process.env[key] !== undefined) {
        delete process.env[key];
        applied.push(`removed env ${key}`);
      }
    }
  }

  if (hideNodeInspector) {
    for (const key of NODE_INSPECTOR_ENV_VARS) {
      if (process.env[key] !== undefined) {
        delete process.env[key];
        applied.push(`removed env ${key}`);
      }
    }
  }

  if (options.processName) {
    try {
      process.title = options.processName;
      applied.push(`set process title to ${options.processName}`);
    } catch (err) {
      warnings.push(`could not set process title: ${String(err)}`);
    }
  }

  return { applied, warnings };
}

export default cleanEnvironment;
