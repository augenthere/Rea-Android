#!/usr/bin/env python3
# Generate a single-file HTML report from rea JSON outputs
import json,sys,html

def main(inp,outp):
    data=json.load(open(inp))
    title=data.get('title','REA Report')
    sections=data.get('sections',[])
    body=''
    for s in sections:
        body+=f"<h2>{html.escape(s.get('title',''))}</h2>\n"
        for item in s.get('items',[]):
            body+=f"<pre>{html.escape(str(item))}</pre>\n"
    html_doc=f"""<!DOCTYPE html><html><head><meta charset=utf-8><title>{html.escape(title)}</title>
<style>body{{font-family:sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;}}pre{{background:#f4f4f4;padding:.5rem;overflow:auto;}}</style>
</head><body><h1>{html.escape(title)}</h1>{body}</body></html>"""
    open(outp,'w').write(html_doc)
    print('Wrote',outp)

if __name__=='__main__':
    if len(sys.argv)!=3:
        print('Usage: report-html.py <input.json> <output.html>'); sys.exit(1)
    main(sys.argv[1],sys.argv[2])
