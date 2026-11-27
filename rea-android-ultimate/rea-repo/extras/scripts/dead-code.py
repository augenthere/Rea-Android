#!/usr/bin/env python3
# Find classes/methods that nothing references (heuristic, smali-based)
import sys, zipfile, re, json

def analyze(apk):
    z = zipfile.ZipFile(apk)
    classes = set()
    references = set()
    # collect all class names
    for info in z.namelist():
        if info.endswith(".smali"):
            # class name from path
            cls = info.replace("/", ".").replace(".smali", "").split("smali.")[-1]
            classes.add(cls)
    # collect references (invoke, new-instance, etc.)
    for info in z.namelist():
        if not info.endswith(".smali"):
            continue
        try:
            data = z.read(info).decode("utf-8", "ignore")
        except Exception:
            continue
        for m in re.finditer(r'L([\w/$]+);', data):
            ref = m.group(1).replace("/", ".")
            references.add(ref)
    # dead = classes not in references
    dead = sorted(classes - references)
    result = {
        "total_classes": len(classes),
        "referenced": len(classes & references),
        "dead_count": len(dead),
        "dead_classes": dead[:100],
    }
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: dead-code.py <apk>"); sys.exit(1)
    analyze(sys.argv[1])
