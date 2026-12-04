#!/usr/bin/env python3
"""BLA string decryptor."""

import argparse
import json
import re
import sys


def keystream(key: bytes, nonce: bytes, length: int) -> bytes:
    state = 0x9E3779B9
    out = bytearray(length)
    for i in range(length):
        state = (state * 31 + (key[i % len(key)] if key else 0) + (nonce[i % len(nonce)] if nonce else 0)) & 0xFFFFFFFF
        out[i] = state & 0xFF
    return bytes(out)


def xor_bytes(data: bytes, key: bytes) -> bytes:
    return bytes(a ^ b for a, b in zip(data, key))


def decrypt(cipher: bytes, key: bytes, nonce: bytes = b"\x00") -> str:
    stream = keystream(key, nonce, len(cipher))
    return xor_bytes(cipher, stream).decode("utf-8", errors="replace")


def extract(text: str):
    return re.findall(r"BLA_ENC\(([^)]+)\)", text)


def main():
    parser = argparse.ArgumentParser(description="BLA string decryptor")
    parser.add_argument("input", help="Input file or hex string")
    parser.add_argument("--key", required=True, help="Hex key")
    parser.add_argument("--nonce", default="00", help="Hex nonce")
    parser.add_argument("--hex", action="store_true", help="Treat input as hex")
    args = parser.parse_args()

    try:
        key = bytes.fromhex(args.key)
        nonce = bytes.fromhex(args.nonce)
    except ValueError as exc:
        print(f"ERROR: invalid hex: {exc}", file=sys.stderr)
        return 2

    if args.hex:
        try:
            cipher = bytes.fromhex(args.input)
        except ValueError as exc:
            print(f"ERROR: invalid cipher hex: {exc}", file=sys.stderr)
            return 2
        print(decrypt(cipher, key, nonce))
        return 0

    try:
        with open(args.input, "r", encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        print(f"ERROR: cannot read input: {exc}", file=sys.stderr)
        return 1

    tokens = extract(text)
    results = []
    for token in tokens:
        try:
            cipher = bytes.fromhex(token)
            results.append({"token": token, "plaintext": decrypt(cipher, key, nonce)})
        except ValueError:
            results.append({"token": token, "error": "invalid hex"})
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
