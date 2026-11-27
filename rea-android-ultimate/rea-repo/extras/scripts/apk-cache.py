#!/usr/bin/env python3
# Hash an APK and cache scan results for instant re-runs
import hashlib, json, os, sys, subprocess

CACHE_DIR = os.environ.get("REA_CACHE", os.path.expanduser("~/.rea_cache"))

def sha256(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for chunk in iter(lambda:f.read(65536),b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    if len(sys.argv)<3:
        print("Usage: apk-cache.py <apk> <command...>  (e.g. apk-cache.py app.apk rea-scan)"); sys.exit(1)
    apk=sys.argv[1]; cmd=sys.argv[2:]
    key=sha256(apk)
    os.makedirs(CACHE_DIR,exist_ok=True)
    cache_file=os.path.join(CACHE_DIR, key + ".json")
    cache_key=" ".join(cmd)
    if os.path.exists(cache_file):
        cached=json.load(open(cache_file))
        if cache_key in cached:
            print("[CACHE HIT]", cache_file)
            print(cached[cache_key])
            return
    # run command
    result=subprocess.run(cmd+[apk], capture_output=True, text=True)
    out=result.stdout
    cached={}
    if os.path.exists(cache_file):
        cached=json.load(open(cache_file))
    cached[cache_key]=out
    with open(cache_file,"w") as f:
        json.dump(cached,f)
    print(out)
    if result.stderr:
        sys.stderr.write(result.stderr)

if __name__=="__main__":
    main()
