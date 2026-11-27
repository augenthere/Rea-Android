#!/usr/bin/env python3
# Analyze trace-runtime.js JSONL output into a summary/timeline
import json,sys,collections

def main(inp,out=None):
    events=[]
    with open(inp) as f:
        for line in f:
            line=line.strip()
            if not line: continue
            try: events.append(json.loads(line))
            except Exception: continue
    summary=collections.defaultdict(lambda: collections.Counter())
    for e in events:
        t=e.get("type","unknown")
        summary[t][e.get("api",e.get("msg",""))]+=1
    print("=== Event Summary ===")
    for t,c in summary.items():
        print(f"\n[{t}]")
        for k,v in c.most_common():
            print(f"  {k}: {v}")
    # unique values
    print("\n=== Unique Endpoints ===")
    urls=set(e.get("url") for e in events if e.get("type")=="network" and e.get("url"))
    for u in sorted(urls)[:50]:
        print(" ",u)
    print("\n=== JNI Libraries ===")
    libs=set(e.get("name") for e in events if e.get("type")=="jni")
    for l in sorted(libs):
        print(" ",l)
    if out:
        with open(out,"w") as f:
            json.dump({"events":events,"summary":{k:dict(v) for k,v in summary.items()}},f,indent=2)
        print(f"\nWrote {out}")

if __name__=="__main__":
    if len(sys.argv)<2:
        print("Usage: trace-analyze.py <trace.jsonl> [out.json]"); sys.exit(1)
    main(sys.argv[1], sys.argv[2] if len(sys.argv)>2 else None)
