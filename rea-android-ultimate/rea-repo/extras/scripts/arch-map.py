#!/usr/bin/env python3
# Generate a Mermaid dependency diagram from APK package structure or method call graph
import sys, zipfile, re, subprocess, os

def package_mode(apk, out):
    z = zipfile.ZipFile(apk)
    packages = set()
    for name in z.namelist():
        if name.endswith(".smali") or name.endswith(".class"):
            parts = name.replace("\\", "/").split("/")
            if len(parts) >= 2:
                pkg = ".".join(parts[:-1])[:60]
                packages.add(pkg)
    lines = ["graph TD"]
    pkgs = sorted(packages)[:40]
    for p in pkgs:
        safe = p.replace(".", "_").replace("/", "_").replace("-", "_")
        lines.append(f"  {safe}[\"{p}\"]")
    for p in pkgs:
        if "." in p:
            parent = p.rsplit(".", 1)[0]
            parent_safe = parent.replace(".", "_").replace("/", "_").replace("-", "_")
            child_safe = p.replace(".", "_").replace("/", "_").replace("-", "_")
            if any(x.split("[")[0].strip() == parent_safe for x in lines):
                lines.append(f"  {parent_safe} --> {child_safe}")
    mermaid = "\n".join(lines)
    open(out, "w").write(mermaid)
    print(f"Wrote package diagram to {out} ({len(pkgs)} packages)")

def method_mode(apk, method, out):
    # Use rea xrefs to get callers/callees
    rea = os.path.join(os.path.dirname(__file__), "..", "..", "rea")
    rea = os.path.abspath(rea)
    try:
        r = subprocess.run([rea, "xrefs", apk, method], capture_output=True, text=True, timeout=120)
        output = r.stdout + r.stderr
    except Exception as e:
        output = str(e)
    lines = ["graph TD"]
    safe_method = method.replace(".", "_").replace("/", "_")
    lines.append(f"  {safe_method}[\"{method}\"]")
    # parse callers/callees from output (best effort)
    for line in output.splitlines():
        if "caller" in line.lower() or "callee" in line.lower() or "->" in line:
            # extract identifiers
            for m in re.finditer(r'[\w.]+/[\w]+', line):
                sym = m.group(0).replace("/", ".")
                safe = sym.replace(".", "_")
                lines.append(f"  {safe}[\"{sym}\"]")
                lines.append(f"  {safe} --> {safe_method}")
    mermaid = "\n".join(lines)
    open(out, "w").write(mermaid)
    print(f"Wrote method call graph to {out}")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: arch-map.py <apk> <output.mmd> [--method <class.method>]"); sys.exit(1)
    apk, out = sys.argv[1], sys.argv[2]
    method = None
    if "--method" in sys.argv:
        method = sys.argv[sys.argv.index("--method")+1]
    if method:
        method_mode(apk, method, out)
    else:
        package_mode(apk, out)
