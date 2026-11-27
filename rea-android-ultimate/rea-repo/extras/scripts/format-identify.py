#!/usr/bin/env python3
# Identify file format/protocol from magic bytes
import sys, os

MAGICS = [
    (b"\x50\x4b\x03\x04", "ZIP/APK/JAR"),
    (b"\x1f\x8b", "GZIP"),
    (b"PK", "ZIP"),
    (b"\x7fELF", "ELF binary"),
    (b"MZ", "PE/Windows executable"),
    (b"\xca\xfe\xba\xbe", "Java class file"),
    (b"dex\n", "Android DEX"),
    (b"SQLite format 3", "SQLite database"),
    (b"{", "JSON (likely)"),
    (b"[", "JSON array (likely)"),
    (b"<?xml", "XML"),
    (b"\x08", "Protocol Buffers (possible)"),
]

def identify(path):
    with open(path, "rb") as f:
        head = f.read(64)
    results = []
    for magic, name in MAGICS:
        if head.startswith(magic):
            results.append(name)
    # protobuf heuristic: check for field tags
    if not results:
        # try parse as JSON
        try:
            import json
            json.loads(open(path).read())
            results.append("JSON")
        except Exception:
            pass
    if not results:
        results.append("Unknown / custom binary")
    print(f"File: {path}")
    print(f"Size: {os.path.getsize(path)} bytes")
    print(f"Identified: {', '.join(results)}")
    # hex dump first 32 bytes
    print("Hex:", head[:32].hex(" "))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: format-identify.py <file>"); sys.exit(1)
    identify(sys.argv[1])
