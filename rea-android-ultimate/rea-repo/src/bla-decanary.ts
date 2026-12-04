/**
 * Canary stripping module.
 *
 * Removes BLA canaries via dead-code elimination, shadow state machine removal
 * and honey token stripping. Operates on source text and returns cleaned output.
 */

export interface DecanaryResult {
  cleaned: string;
  removedCanaries: number;
  removedShadowStates: number;
  removedHoneyTokens: number;
}

const CANARY_LINE_PATTERNS = [
  /.*__BLA_CANARY__.*\n?/g,
  /.*BLA_CANARY.*\n?/g,
  /Java_com_enclave_[A-Za-z0-9_]+_.*\n?/g,
  /Java_com_tarpit_[A-Za-z0-9_]+_.*\n?/g,
  /tarpit_[A-Za-z0-9_]+.*\n?/g,
  /shamir.*\n?/g,
  /quorum.*\n?/g,
  /halt_baddata\(\);.*\n?/g,
];

const SHADOW_STATE_PATTERNS = [
  /shadowState\s*=\s*[^;]+;/g,
  /__shadow_[A-Za-z0-9_]+\s*=\s*[^;]+;/g,
];

const HONEY_TOKEN_PATTERNS = [
  /honeyToken\s*=\s*[^;]+;/g,
  /__HONEY_[A-Za-z0-9_]+\s*=\s*[^;]+;/g,
  /PROTECTED_CANARY_CREDENTIAL.*\n?/g,
  /TRANSPORT_ENDPOINT.*\n?/g,
  /TRANSPORT_QUERY_CONFLICT.*\n?/g,
];

export function stripCanaries(source: string): DecanaryResult {
  if (typeof source !== "string") {
    throw new Error("source must be a string");
  }

  let cleaned = source;
  let removedCanaries = 0;
  let removedShadowStates = 0;
  let removedHoneyTokens = 0;

  // Remove entire BLA-injected function blocks first
  const blaFuncPattern = /===== (Java_com_enclave_|Java_com_tarpit_|.*tarpit_|.*shamir|.*quorum)[^\n]* =====\n.*?(?=\n===== |\Z)/gis;
  const blaMatches = cleaned.match(blaFuncPattern);
  removedCanaries += blaMatches ? blaMatches.length : 0;
  cleaned = cleaned.replace(blaFuncPattern, "");

  for (const pattern of CANARY_LINE_PATTERNS) {
    const matches = cleaned.match(pattern);
    removedCanaries += matches ? matches.length : 0;
    cleaned = cleaned.replace(pattern, "");
  }

  for (const pattern of SHADOW_STATE_PATTERNS) {
    const matches = cleaned.match(pattern);
    removedShadowStates += matches ? matches.length : 0;
    cleaned = cleaned.replace(pattern, "");
  }

  for (const pattern of HONEY_TOKEN_PATTERNS) {
    const matches = cleaned.match(pattern);
    removedHoneyTokens += matches ? matches.length : 0;
    cleaned = cleaned.replace(pattern, "");
  }

  return {
    cleaned,
    removedCanaries,
    removedShadowStates,
    removedHoneyTokens,
  };
}

export default stripCanaries;
