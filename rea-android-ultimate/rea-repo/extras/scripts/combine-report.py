#!/usr/bin/env python3
# Combine all pipeline outputs into a single HTML dashboard
import os,sys,glob,html

def read(path):
    try: return open(path).read()
    except Exception: return ""

def main(indir,out):
    files=sorted(glob.glob(os.path.join(indir,"*")))
    sections=""
    for f in files:
        if not os.path.isfile(f): continue
        name=os.path.basename(f)
        content=read(f)
        sections+=f"<h2>{html.escape(name)}</h2><pre>{html.escape(content[:20000])}</pre>\n"
    doc=f"""<!DOCTYPE html><html><head><meta charset=utf-8><title>REA Combined Report</title>
<style>body{{font-family:sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;}}pre{{background:#f4f4f4;padding:.5rem;overflow:auto;max-height:400px;}}</style>
</head><body><h1>REA Combined Report</h1>{sections}</body></html>"""
    open(out,"w").write(doc)
    print("Wrote",out)

if __name__=="__main__":
    if len(sys.argv)!=3:
        print("Usage: combine-report.py <input_dir> <output.html>"); sys.exit(1)
    main(sys.argv[1],sys.argv[2])
