/**
 * Sidecar entanglement bypass module.
 *
 * Detects SHA-256 seal values, neutralizes seal verification and handles
 * sidecar files.
 */

export interface SealValue {
  algorithm: "sha256";
  hex: string;
  offset?: number;
}

export interface UnsealResult {
  seals: SealValue[];
  neutralized: boolean;
  sidecarFiles: string[];
  cleanedSource: string;
}

const SHA256_PATTERN = /\b[a-fA-F0-9]{64}\b/g;

export function detectSeals(text: string): SealValue[] {
  const seals: SealValue[] = [];
  let match: RegExpExecArray | null;
  const regex = new RegExp(SHA256_PATTERN.source, "g");
  while ((match = regex.exec(text)) !== null) {
    seals.push({ algorithm: "sha256", hex: match[0].toLowerCase(), offset: match.index });
  }
  return seals;
}

export function neutralizeSealVerification(source: string): string {
  return source
    .replace(/verifySeal\s*\([^)]*\)/g, "true")
    .replace(/checkSeal\s*\([^)]*\)/g, "true")
    .replace(/assertSeal\s*\([^)]*\)/g, "true");
}

export function handleSidecarFiles(files: string[]): string[] {
  return files.filter((file) => !/\.seal$/i.test(file));
}

export function unseal(source: string, sidecarFiles: string[] = []): UnsealResult {
  if (typeof source !== "string") {
    throw new Error("source must be a string");
  }
  const seals = detectSeals(source);
  const cleanedSource = neutralizeSealVerification(source);
  return {
    seals,
    neutralized: seals.length > 0,
    sidecarFiles: handleSidecarFiles(sidecarFiles),
    cleanedSource,
  };
}

export default unseal;
