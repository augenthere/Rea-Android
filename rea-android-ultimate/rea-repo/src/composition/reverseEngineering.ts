import type { ReverseEngineeringServiceRuntimeOptions } from "../application/reverse/ReverseEngineeringService.js";
import type { ReverseEngineeringCommandPort } from "../application/reverse/ReverseEngineeringCommandPort.js";
import { ReverseEngineeringService } from "../application/reverse/ReverseEngineeringService.js";
import {
  objdumpCommand,
  OBJDUMP_PROVIDER_IDENTITY,
} from "../objdump/ObjdumpCommand.js";
import {
  rizinCommand,
  RIZIN_PROVIDER_IDENTITY,
} from "../rizin/RizinCommand.js";
import { resolveWindowsProviderExecutable } from "./resolveWindowsProviderExecutable.js";
import { isAndroidHost } from "../platform/hostPlatform.js";

export const createReverseEngineeringCommandPort = (
  environment: Readonly<NodeJS.ProcessEnv>,
  platform: NodeJS.Platform = process.platform,
): ReverseEngineeringCommandPort => ({
  objdump: (input) => ({
    executable: providerExecutable(
      environment.REA_OBJDUMP_COMMAND ?? "objdump",
      environment,
      platform,
    ),
    arguments: objdumpCommand(input),
    identity: OBJDUMP_PROVIDER_IDENTITY,
    environmentOverrides: { DEBUGINFOD_URLS: "" },
  }),
  rizin: (input) => {
    const baseExecutable =
      environment.REA_RIZIN_COMMAND ?? "rizin";
    const args = rizinCommand(input);
    // On Android, rizin is a Termux binary whose linker cannot resolve
    // libzip without LD_LIBRARY_PATH, and the Termux exec interceptor loses
    // that variable. Route through /system/bin/env so the library path
    // survives into rizin's process.
    if (isAndroidHost() && baseExecutable === "rizin") {
      const prefix = process.env.PREFIX ?? "/data/local/tmp/androidharness/com.androidharness.app/linux";
      return {
        executable: "/system/bin/env",
        arguments: [
          `LD_LIBRARY_PATH=${prefix}/lib`,
          "rizin",
          ...args,
        ],
        identity: RIZIN_PROVIDER_IDENTITY,
      };
    }
    return {
      executable: providerExecutable(baseExecutable, environment, platform),
      arguments: args,
      identity: RIZIN_PROVIDER_IDENTITY,
    };
  },
});

const providerExecutable = (
  executable: string,
  environment: Readonly<NodeJS.ProcessEnv>,
  platform: NodeJS.Platform,
): string =>
  platform === "win32"
    ? resolveWindowsProviderExecutable(executable, environment)
    : executable;

/** Compose BYO reverse-engineering commands without acquiring tools at import time. */
export const createReverseEngineeringService = (
  environment: Readonly<NodeJS.ProcessEnv> = process.env,
  options: ReverseEngineeringServiceRuntimeOptions = {},
): ReverseEngineeringService => {
  const environmentSnapshot = { ...environment };
  return new ReverseEngineeringService({
    ...options,
    environment: environmentSnapshot,
    commands: createReverseEngineeringCommandPort(environmentSnapshot),
  });
};
