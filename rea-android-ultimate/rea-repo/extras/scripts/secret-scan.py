#!/usr/bin/env python3
# Entropy-based secret scanner with false-positive allowlist
import sys, zipfile, re, json, math

ALLOWLIST = {"example","test","sample","placeholder","changeme","password123",
             "your_api_key","xxx","TODO","FIXME"}

def entropy(s):
    if not s: return 0
    from collections import Counter
    c=Counter(s)
    n=len(s)
    return -sum((v/n)*math.log2(v/n) for v in c.values())

PATTERNS = [
    ("aws_key", re.compile(rb"AKIA[0-9A-Z]{16}")),
    ("generic_secret", re.compile(rb"(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*['\"]?([A-Za-z0-9_\-]{16,})['\"]?")),
    ("private_key", re.compile(rb"-----BEGIN (RSA |EC )?PRIVATE KEY-----")),
    ("jwt", re.compile(rb"eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")),
]

def scan(apk):
    z=zipfile.ZipFile(apk)
    findings=[]
    for info in z.infolist():
        if not (info.filename.endswith((".dex",".xml",".json",".properties",".txt",".smali"))):
            continue
        try:
            data=z.read(info)
        except Exception:
            continue
        for name,pat in PATTERNS:
            for m in pat.finditer(data):
                val=m.group(0).decode("utf-8","ignore")
                if any(a in val.lower() for a in ALLOWLIST):
                    continue
                if name=="generic_secret":
                    # entropy check on captured group
                    grp=m.group(2).decode("utf-8","ignore") if m.lastindex else val
                    if entropy(grp) < 3.0:
                        continue
                findings.append({"file":info.filename,"type":name,"value":val[:120],"severity":"high" if name in ("aws_key","private_key","jwt") else "medium"})
    # dedup
    seen=set(); uniq=[]
    for f in findings:
        key=(f["type"],f["value"])
        if key in seen: continue
        seen.add(key); uniq.append(f)
    print(json.dumps({"findings":uniq,"count":len(uniq)},indent=2))

if __name__=="__main__":
    if len(sys.argv)!=2:
        print("Usage: secret-scan.py <apk>"); sys.exit(1)
    scan(sys.argv[1])
