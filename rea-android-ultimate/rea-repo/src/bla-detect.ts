/**
 * BLA signature detection module.
 *
 * Detects Budget Limiting / Anti-analysis (BLA) signatures in a target payload.
 * Focuses on canary patterns, honey SourceMap signatures, sidecar entanglement
 * files and BLA-specific string markers. Returns a confidence score.
 */

export interface BlaDetectionInput {
  /** Raw artifact bytes or decoded text. */
  content: string | Uint8Array;
  /** Optional file path or artifact identifier. */
  path?: string;
  /** Optional set of known sidecar file names. */
  sidecarFiles?: string[];
}

export interface BlaDetectionResult {
  detected: boolean;
  confidence: number; // 0..1
  canaries: string[];
  honeySourceMaps: string[];
  sidecarEntanglements: string[];
  blaStrings: string[];
  blaShieldMarkers: string[];
  reasons: string[];
}

const CANARY_MARKERS = [
  "__BLA_CANARY__",
  "BLA_CANARY",
  "canary:bla",
  "BLA::CANARY",
];

const HONEY_SOURCEMAP_MARKERS = [
  "//# sourceMappingURL=",
  "/*# sourceMappingURL=",
  "sourceMappingURL",
];

const BLA_STRING_PATTERNS = [
  /BLA[_-]?BUDGET/i,
  /BLA[_-]?SEAL/i,
  /BLA[_-]?CANARY/i,
  /anti[_-]?analysis/i,
  /budget[_-]?raise/i,
];

const SIDECAR_SUSPECT_EXTENSIONS = [".map", ".sidecar", ".bla", ".seal"];

const BLA_SHIELD_MARKERS = [
  "assets/bla-shield/",
  "bla-canary-tokens",
  "bla-attestation-manifest",
  "bla-shield",
  "PROTECTED_CANARY_CREDENTIAL",
  "TRANSPORT_ENDPOINT",
  "TRANSPORT_QUERY_CONFLICT",
  "tee_bridge_stub",
  "proguard-mapping.txt",
];

function toText(content: string | Uint8Array): string {
  if (typeof content === "string") return content;
  return new TextDecoder("utf-8", { fatal: false }).decode(content);
}

function findMarkers(text: string, markers: string[]): string[] {
  const found: string[] = [];
  for (const marker of markers) {
    if (text.includes(marker)) found.push(marker);
  }
  return found;
}

function findBlaStrings(text: string): string[] {
  const matches = new Set<string>();
  for (const pattern of BLA_STRING_PATTERNS) {
    const global = new RegExp(pattern.source, pattern.flags.includes("g") ? pattern.flags : pattern.flags + "g");
    let m: RegExpExecArray | null;
    while ((m = global.exec(text)) !== null) {
      matches.add(m[0]);
      if (global.lastIndex === m.index) global.lastIndex++;
    }
  }
  return [...matches];
}

function detectSidecarEntanglements(sidecarFiles: string[] = []): string[] {
  return sidecarFiles.filter((file) =>
    SIDECAR_SUSPECT_EXTENSIONS.some((ext) => file.toLowerCase().endsWith(ext))
  );
}

export function detectBla(input: BlaDetectionInput): BlaDetectionResult {
  if (!input || input.content == null) {
    throw new Error("BlaDetectionInput.content is required");
  }

  const text = toText(input.content);
  const canaries = findMarkers(text, CANARY_MARKERS);
  const honeySourceMaps = findMarkers(text, HONEY_SOURCEMAP_MARKERS);
  const blaStrings = findBlaStrings(text);
  const sidecarEntanglements = detectSidecarEntanglements(input.sidecarFiles);
  const blaShieldMarkers = findMarkers(text, BLA_SHIELD_MARKERS);

  const reasons: string[] = [];
  let score = 0;

  if (canaries.length) {
    score += 0.35;
    reasons.push(`canary markers: ${canaries.join(", ")}`);
  }
  if (honeySourceMaps.length) {
    score += 0.2;
    reasons.push(`honey SourceMap signatures: ${honeySourceMaps.join(", ")}`);
  }
  if (blaStrings.length) {
    score += 0.25;
    reasons.push(`BLA string patterns: ${blaStrings.join(", ")}`);
  }
  if (sidecarEntanglements.length) {
    score += 0.2;
    reasons.push(`sidecar entanglement files: ${sidecarEntanglements.join(", ")}`);
  }
  if (blaShieldMarkers.length) {
    score += 0.5;
    reasons.push(`BLA shield markers: ${blaShieldMarkers.join(", ")}`);
  }

  const confidence = Math.min(1, score);
  return {
    detected: confidence >= 0.4,
    confidence,
    canaries,
    honeySourceMaps,
    sidecarEntanglements,
    blaStrings,
    blaShieldMarkers,
    reasons,
  };
}

export default detectBla;
