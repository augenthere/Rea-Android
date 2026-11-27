#!/usr/bin/env python3
# Detect third-party SDKs/libraries in an APK and flag known-vulnerable ones
import sys, zipfile, json, re

KNOWN_VULN = {
    "okhttp": {"versions": ["3.x"], "cve": "CVE-2021-0341", "severity": "high"},
    "jackson": {"versions": ["2.9.x"], "cve": "CVE-2019-12086", "severity": "high"},
    "fastjson": {"versions": ["1.2.x"], "cve": "CVE-2022-25845", "severity": "critical"},
    "log4j": {"versions": ["2.x"], "cve": "CVE-2021-44228", "severity": "critical"},
    "gson": {"versions": [], "cve": None, "severity": "info"},
    "retrofit": {"versions": [], "cve": None, "severity": "info"},
}

def analyze(apk):
    z=zipfile.ZipFile(apk)
    libs=set()
    for name in z.namelist():
        low=name.lower()
        for lib in KNOWN_VULN:
            if lib in low:
                libs.add(lib)
        # jar names
        if low.endswith(".jar"):
            base=os.path.basename(low)
            for lib in KNOWN_VULN:
                if lib in base:
                    libs.add(lib)
    import os
    result={"detected":sorted(libs),"vulnerable":[],"safe":[]}
    for lib in sorted(libs):
        info=KNOWN_VULN.get(lib,{})
        if info.get("cve"):
            result["vulnerable"].append({"lib":lib,"cve":info["cve"],"severity":info["severity"]})
        else:
            result["safe"].append(lib)
    result["cve_source"]="bundled snapshot (update from OSV/NVD for latest)"
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    if len(sys.argv)!=2:
        print("Usage: lib-detect.py <apk>"); sys.exit(1)
    analyze(sys.argv[1])
