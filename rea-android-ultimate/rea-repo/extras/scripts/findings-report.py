#!/usr/bin/env python3
# Export notes and evidence as Markdown or HTML with links back to code
import sys, json, html

def main(inp, outp, fmt="html"):
    data = json.load(open(inp))
    title = data.get("title", "Findings Report")
    findings = data.get("findings", [])
    if fmt == "md":
        lines = [f"# {title}\n"]
        for f in findings:
            sev = f.get("severity", "info").upper()
            lines.append(f"## [{sev}] {f.get('title','')}")
            lines.append(f"\n{f.get('description','')}\n")
            if f.get("file"):
                lines.append(f"**File:** `{f['file']}` (line {f.get('line','')})\n")
            if f.get("evidence"):
                lines.append(f"**Evidence:** {f['evidence']}\n")
        open(outp, "w").write("\n".join(lines))
    else:
        body = ""
        for f in findings:
            sev = f.get("severity", "info")
            color = {"high": "#ef4444", "medium": "#f59e0b", "low": "#22c55e"}.get(sev, "#94a3b8")
            body += f'<div style="border-left:4px solid {color};padding:.5rem 1rem;margin:.5rem 0;">'
            body += f'<h3>[{sev.upper()}] {html.escape(f.get("title",""))}</h3>'
            body += f'<p>{html.escape(f.get("description",""))}</p>'
            if f.get("file"):
                body += f'<p><code>{html.escape(f["file"])}:{f.get("line","")}</code></p>'
            if f.get("evidence"):
                body += f'<p><em>{html.escape(f["evidence"])}</em></p>'
            body += '</div>'
        doc = f"<!DOCTYPE html><html><head><meta charset=utf-8><title>{html.escape(title)}</title></head><body><h1>{html.escape(title)}</h1>{body}</body></html>"
        open(outp, "w").write(doc)
    print(f"Wrote {outp}")

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: findings-report.py <input.json> <output> <md|html>"); sys.exit(1)
    main(sys.argv[1], sys.argv[2], sys.argv[3])
