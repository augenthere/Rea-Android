#!/usr/bin/env python3
# Map translated strings to resource keys and screens
import sys, zipfile, re, json

def analyze(apk):
    z = zipfile.ZipFile(apk)
    # collect string resources from values*/strings.xml
    strings = {}
    for info in z.namelist():
        if not info.endswith("strings.xml"):
            continue
        lang = "default"
        if "/values-" in info:
            lang = info.split("/values-")[1].split("/")[0]
        try:
            data = z.read(info).decode("utf-8", "ignore")
        except Exception:
            continue
        for m in re.finditer(r'<string name="([^"]+)">([^<]+)</string>', data):
            key, val = m.group(1), m.group(2)
            strings.setdefault(key, {})[lang] = val
    # find which classes reference R.string.xxx
    refs = {}
    for info in z.namelist():
        if not (info.endswith(".smali") or info.endswith(".java")):
            continue
        try:
            data = z.read(info).decode("utf-8", "ignore")
        except Exception:
            continue
        for m in re.finditer(r'R\.string\.(\w+)', data):
            refs.setdefault(m.group(1), []).append(info)
    result = {
        "string_count": len(strings),
        "languages": sorted({l for v in strings.values() for l in v}),
        "strings": {k: v for k, v in list(strings.items())[:50]},
        "usage": {k: v[:3] for k, v in list(refs.items())[:50]},
    }
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: localization-map.py <apk>"); sys.exit(1)
    analyze(sys.argv[1])
