#!/usr/bin/env python3
# Check AndroidManifest.xml and network security config for weaknesses
import sys, zipfile, re, json

def analyze(apk):
    z=zipfile.ZipFile(apk)
    findings={"cleartext_traffic":None,"debuggable":None,"allow_backup":None,
              "network_security_config":None,"exported_components":[],"issues":[]}
    # manifest
    try:
        manifest=z.read("AndroidManifest.xml")
        text=manifest.decode("utf-8","ignore")
        # binary manifest may not be text; try strings
        if "AndroidManifest" not in text or len(text)<100:
            # fallback: search raw bytes
            raw=manifest
        else:
            raw=manifest
        # crude checks on raw bytes (works for text or binary-ish)
        low=manifest.lower()
        if b'usesCleartextTraffic="true"' in low or b'cleartexttraffic' in low:
            findings["cleartext_traffic"]=True
            findings["issues"].append({"severity":"high","msg":"Cleartext traffic enabled"})
        else:
            findings["cleartext_traffic"]=False
        if b'debuggable="true"' in low:
            findings["debuggable"]=True
            findings["issues"].append({"severity":"high","msg":"App is debuggable"})
        else:
            findings["debuggable"]=False
        if b'allowBackup="true"' in low:
            findings["allow_backup"]=True
            findings["issues"].append({"severity":"medium","msg":"allowBackup enabled (data extraction risk)"})
        else:
            findings["allow_backup"]=False
        if b'networkSecurityConfig' in low:
            findings["network_security_config"]=True
        # exported components
        for m in re.finditer(rb'<(activity|service|receiver|provider)[^>]*android:exported="true"', low):
            findings["exported_components"].append(m.group(0).decode("utf-8","ignore")[:80])
    except KeyError:
        findings["issues"].append({"severity":"low","msg":"AndroidManifest.xml not found"})
    # network security config
    for name in z.namelist():
        if "network_security_config" in name.lower() or name.endswith("network_security_config.xml"):
            try:
                cfg=z.read(name).decode("utf-8","ignore")
                if "cleartextTrafficPermitted" in cfg and "true" in cfg:
                    findings["issues"].append({"severity":"high","msg":f"Weak network security config in {name}"})
            except Exception: pass
    print(json.dumps(findings,indent=2))

if __name__=="__main__":
    if len(sys.argv)!=2:
        print("Usage: manifest-check.py <apk>"); sys.exit(1)
    analyze(sys.argv[1])
