#!/usr/bin/env python3
# Map layout XML files to activities/fragments that reference them
import sys, zipfile, re, json

def analyze(apk):
    z = zipfile.ZipFile(apk)
    names = z.namelist()
    layouts = [n for n in names if n.startswith("res/layout") and n.endswith(".xml")]
    # read manifest
    manifest = ""
    try:
        manifest = z.read("AndroidManifest.xml").decode("utf-8", "ignore")
    except KeyError:
        pass
    # find layout references in smali/decompiled (R.layout.xxx)
    layout_refs = {}
    for n in names:
        if not (n.endswith(".smali") or n.endswith(".java")):
            continue
        try:
            data = z.read(n).decode("utf-8", "ignore")
        except Exception:
            continue
        for m in re.finditer(r'R\.layout\.(\w+)', data):
            layout_refs.setdefault(m.group(1), []).append(n)
    result = {"layouts": layouts, "layout_usage": {k: v[:5] for k, v in layout_refs.items()}, "total_layouts": len(layouts)}
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: ui-mapping.py <apk>"); sys.exit(1)
    analyze(sys.argv[1])
