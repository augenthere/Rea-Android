/**
 * String decryption module for BLA-encrypted strings.
 *
 * Reverses AST Span XOR + keystream encryption. Provides helpers to extract
 * candidate encrypted strings and decrypt them with a provided key/nonce.
 */

export interface EncryptedString {
  cipher: Uint8Array;
  nonce?: Uint8Array;
  span?: number;
}

export interface DecryptionResult {
  plaintext: string;
  ok: boolean;
  error?: string;
}

function xorBytes(data: Uint8Array, key: Uint8Array): Uint8Array {
  const out = new Uint8Array(data.length);
  for (let i = 0; i < data.length; i++) {
    out[i] = data[i] ^ key[i % key.length];
  }
  return out;
}

function keystream(key: Uint8Array, nonce: Uint8Array, length: number): Uint8Array {
  const stream = new Uint8Array(length);
  let state = 0x9e3779b9;
  for (let i = 0; i < length; i++) {
    state = (state * 31 + (key[i % key.length] ?? 0) + (nonce[i % nonce.length] ?? 0)) >>> 0;
    stream[i] = state & 0xff;
  }
  return stream;
}

export function decryptBlaString(
  encrypted: EncryptedString,
  key: Uint8Array,
  nonce?: Uint8Array
): DecryptionResult {
  try {
    if (!encrypted || !encrypted.cipher) {
      throw new Error("encrypted.cipher is required");
    }
    if (!key || key.length === 0) {
      throw new Error("decryption key is required");
    }
    const n = nonce ?? encrypted.nonce ?? new Uint8Array([0]);
    const span = encrypted.span ?? encrypted.cipher.length;
    const sliced = encrypted.cipher.slice(0, span);
    const stream = keystream(key, n, sliced.length);
    const xored = xorBytes(sliced, stream);
    const plaintext = new TextDecoder("utf-8", { fatal: false }).decode(xored);
    return { plaintext, ok: true };
  } catch (err) {
    return { plaintext: "", ok: false, error: String(err) };
  }
}

export function extractEncryptedStrings(text: string): string[] {
  const pattern = /BLA_ENC\(([^)]+)\)/g;
  const results: string[] = [];
  let match: RegExpExecArray | null;
  while ((match = pattern.exec(text)) !== null) {
    results.push(match[1]);
  }
  return results;
}

export default decryptBlaString;
