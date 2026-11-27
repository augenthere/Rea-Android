#!/usr/bin/env python3
# Extract API endpoints/URLs from APK code and captured traffic
import sys, zipfile, re, json

URL_RE = re.compile(rb"https?://[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]+")

def analyze(apk):
    z = zipfile.ZipFile(apk)
    endpoints = set()
    for info in z.infolist():
        if not (info.filename.endswith((".dex", ".smali", ".xml", ".json", ".txt"))):
            continue
        try:
            data = z.read(info)
        except Exception:
            continue
        for m in URL_RE.finditer(data):
            url = m.group(0).decode("utf-8", "ignore")
            # filter out common non-API URLs
            if any(x in url for x in ["schemas.android.com", "www.w3.org", "xml.org", "example.com"]):
                continue
            endpoints.add(url)
    result = {"endpoints": sorted(endpoints), "count": len(endpoints)}
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: api-surface.py <apk>"); sys.exit(1)
    analyze(sys.argv[1])
