#!/usr/bin/env python3
# Find feature flags, BuildConfig values, and remote config keys
import sys, zipfile, re, json

def analyze(apk):
    z = zipfile.ZipFile(apk)
    flags = set()
    buildconfig = {}
    remote = set()
    for info in z.infolist():
        if not (info.filename.endswith((".smali", ".dex", ".xml", ".json"))):
            continue
        try:
            data = z.read(info).decode("utf-8", "ignore")
        except Exception:
            continue
        # BuildConfig boolean fields
        for m in re.finditer(r'BuildConfig\.(\w+)\s*=\s*(true|false|"[^"]*"|\d+)', data):
            buildconfig[m.group(1)] = m.group(2)
        # Remote config keys (Firebase, etc.)
        for m in re.finditer(r'(remote_config|firebase_remote|feature_flag|experiment)[_a-zA-Z0-9]*\s*[:=]\s*["\']([^"\']+)["\']', data, re.I):
            remote.add(m.group(2))
        # generic flag patterns
        for m in re.finditer(r'(\w*[Ff]lag\w*)\s*[:=]\s*(true|false)', data):
            flags.add((m.group(1), m.group(2)))
    result = {
        "build_config": buildconfig,
        "feature_flags": [{"name": n, "value": v} for n, v in sorted(flags)],
        "remote_config_keys": sorted(remote),
    }
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: feature-flags.py <apk>"); sys.exit(1)
    analyze(sys.argv[1])
