#!/usr/bin/env python3
# Extract layouts, images, fonts, raw JSON, config files from an APK with an index
import sys, zipfile, os, json

CATEGORIES = {
    "layouts": lambda n: n.startswith("res/layout") and n.endswith(".xml"),
    "images": lambda n: n.startswith("res/drawable") or n.startswith("res/mipmap") or n.endswith((".png",".jpg",".jpeg",".webp",".svg")),
    "fonts": lambda n: n.startswith("res/font") or n.endswith((".ttf",".otf")),
    "raw_json": lambda n: n.endswith(".json"),
    "config": lambda n: n.endswith((".xml",".properties",".conf",".cfg",".ini")) and "layout" not in n,
    "assets": lambda n: n.startswith("assets/"),
}

def analyze(apk, outdir):
    z = zipfile.ZipFile(apk)
    os.makedirs(outdir, exist_ok=True)
    index = {k: [] for k in CATEGORIES}
    for info in z.infolist():
        if info.is_dir(): continue
        for cat, pred in CATEGORIES.items():
            if pred(info.filename):
                index[cat].append(info.filename)
                target = os.path.join(outdir, info.filename)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with open(target, "wb") as f:
                    f.write(z.read(info))
                break
    # write index
    with open(os.path.join(outdir, "index.json"), "w") as f:
        json.dump({k: len(v) for k, v in index.items()}, f, indent=2)
    with open(os.path.join(outdir, "index.txt"), "w") as f:
        for cat, files in index.items():
            f.write(f"\n=== {cat} ({len(files)}) ===\n")
            for fn in files:
                f.write(fn + "\n")
    print(f"Extracted to {outdir}")
    for cat, files in index.items():
        print(f"  {cat}: {len(files)}")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: resource-extract.py <apk> <out_dir>"); sys.exit(1)
    analyze(sys.argv[1], sys.argv[2])
