#!/usr/bin/env python3
"""Generate a combined HTML evidence report from multiple analysis sources.
Usage: evidence-report.py <output_dir> [--title "Report Title"]
Combines: REA analysis, Ghidra decompilation, rizin findings, security scan results.
"""
import os, sys, json, glob, html, time, argparse

def find_files(d, patterns):
    results = []
    for p in patterns:
        results.extend(glob.glob(os.path.join(d, '**', p), recursive=True))
    return sorted(set(results))

def read_text(path, max_chars=5000):
    try:
        with open(path) as f:
            return f.read()[:max_chars]
    except Exception:
        return ""

def read_json(path):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return None

def build_report(outdir, title):
    # Collect data
    sections = []
    
    # 1. APK info
    apk_info = None
    for f in find_files(outdir, ['inspect.json', '*inspect*.json']):
        data = read_json(f)
        if data and 'raw_result' in data:
            apk_info = data
            break
    
    if apk_info:
        raw = apk_info['raw_result']
        loaded = raw.get('loaded', {})
        info = {}
        for c in raw.get('calls', []):
            if c['operation'] == 'get_app_info':
                try:
                    info = json.loads(c['response']['content'][0]['text'])
                except Exception:
                    pass
        sections.append(('APK Overview', f"""
            <table class="info-table">
            <tr><td>Package</td><td>{info.get('package','N/A')}</td></tr>
            <tr><td>Version</td><td>{info.get('version_name','N/A')} ({info.get('version_code','N/A')})</td></tr>
            <tr><td>minSdk</td><td>{info.get('min_sdk','N/A')}</td></tr>
            <tr><td>targetSdk</td><td>{info.get('target_sdk','N/A')}</td></tr>
            <tr><td>Classes</td><td>{loaded.get('class_count','N/A')}</td></tr>
            <tr><td>Resources</td><td>{loaded.get('resource_count','N/A')}</td></tr>
            <tr><td>Permissions</td><td>{len(info.get('permissions',[]))}</td></tr>
            </table>
        """))
    
    # 2. Security findings
    security_items = []
    for f in find_files(outdir, ['*secret*', '*manifest*', '*lib-detect*', '*scan*']):
        data = read_json(f)
        if data:
            security_items.append((os.path.basename(f), data))
    if security_items:
        sec_html = ""
        for name, data in security_items:
            sec_html += f"<h4>{html.escape(name)}</h4><pre>{html.escape(json.dumps(data, indent=2)[:3000])}</pre>"
        sections.append(('Security Analysis', sec_html))
    
    # 3. Decompiled C (Ghidra)
    decompiled_files = find_files(outdir, ['*_decompiled.txt', '*_decompiled*.txt'])
    if decompiled_files:
        ghidra_html = ""
        for f in decompiled_files:
            content = read_text(f, 10000)
            func_count = content.count('=====')
            ghidra_html += f"<h4>{html.escape(os.path.basename(f))} ({func_count} functions)</h4>"
            ghidra_html += f"<pre class='code'>{html.escape(content[:5000])}</pre>"
            if len(content) > 5000:
                ghidra_html += f"<p class='truncated'>... truncated ({len(content)} chars total)</p>"
        sections.append(('Ghidra Decompiled C', ghidra_html))
    
    # 4. rizin output
    rizin_files = find_files(outdir, ['*rizin*', '*trace*'])
    if rizin_files:
        rizin_html = ""
        for f in rizin_files:
            content = read_text(f, 5000)
            if content.strip():
                rizin_html += f"<h4>{html.escape(os.path.basename(f))}</h4><pre>{html.escape(content[:3000])}</pre>"
        if rizin_html:
            sections.append(('rizin Analysis', rizin_html))
    
    # 5. Native libs
    native_libs = find_files(outdir, ['*.so'])
    if native_libs:
        libs_html = "<ul>" + "".join(f"<li>{html.escape(os.path.basename(l))} ({os.path.getsize(l)//1024} KB)</li>" for l in native_libs) + "</ul>"
        sections.append(('Native Libraries', libs_html))
    
    # Build HTML
    sections_html = ""
    for title, content in sections:
        sections_html += f"""
        <section>
            <h2>{html.escape(title)}</h2>
            {content}
        </section>
        """
    
    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{html.escape(title)}</title>
    <style>
        :root {{ --bg: #0d1117; --fg: #c9d1d9; --accent: #58a6ff; --border: #30363d; --surface: #161b22; --success: #3fb950; --warning: #d29922; }}
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: var(--bg); color: var(--fg); padding: 20px; line-height: 1.6; }}
        h1 {{ color: var(--accent); margin-bottom: 10px; }}
        h2 {{ color: var(--accent); margin: 20px 0 10px; border-bottom: 1px solid var(--border); padding-bottom: 5px; }}
        h3 {{ margin: 15px 0 5px; }}
        h4 {{ color: var(--fg); margin: 10px 0 5px; font-size: 0.9em; }}
        section {{ background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 15px; margin-bottom: 15px; }}
        .info-table {{ width: 100%; border-collapse: collapse; }}
        .info-table td {{ padding: 5px 10px; border-bottom: 1px solid var(--border); }}
        .info-table td:first-child {{ font-weight: bold; color: var(--accent); width: 150px; }}
        pre {{ background: #0d1117; border: 1px solid var(--border); border-radius: 6px; padding: 10px; overflow-x: auto; font-size: 12px; max-height: 400px; overflow-y: auto; }}
        .code {{ font-family: 'Consolas', 'Monaco', monospace; }}
        .truncated {{ color: var(--warning); font-style: italic; font-size: 0.85em; }}
        ul {{ padding-left: 20px; }}
        .meta {{ color: #8b949e; font-size: 0.85em; margin-bottom: 20px; }}
        .summary {{ display: flex; gap: 15px; margin-bottom: 20px; flex-wrap: wrap; }}
        .summary-card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 15px; flex: 1; min-width: 120px; text-align: center; }}
        .summary-card .value {{ font-size: 2em; font-weight: bold; color: var(--accent); }}
        .summary-card .label {{ font-size: 0.85em; color: #8b949e; }}
    </style>
</head>
<body>
    <h1>{html.escape(title)}</h1>
    <p class="meta">Generated: {time.strftime('%Y-%m-%d %H:%M:%S')} | REA Android V6 Multi-Engine Analysis</p>
    
    <div class="summary">
        <div class="summary-card"><div class="value">{len(sections)}</div><div class="label">Analysis Sections</div></div>
        <div class="summary-card"><div class="value">{len(decompiled_files)}</div><div class="label">Decompiled Binaries</div></div>
        <div class="summary-card"><div class="value">{len(native_libs)}</div><div class="label">Native Libraries</div></div>
    </div>
    
    {sections_html}
    
    <footer style="margin-top:30px; text-align:center; color:#8b949e; font-size:0.8em;">
        Generated by REA Android V6 Multi-Engine Analysis Platform
    </footer>
</body>
</html>"""
    
    output_path = os.path.join(outdir, 'report.html')
    with open(output_path, 'w') as f:
        f.write(html_doc)
    print(f"Report generated: {output_path}")
    print(f"Sections: {len(sections)}")
    print(f"Decompiled files: {len(decompiled_files)}")
    print(f"Native libs: {len(native_libs)}")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Generate combined evidence report')
    parser.add_argument('outdir', help='Directory containing analysis results')
    parser.add_argument('--title', default='REA Analysis Report', help='Report title')
    args = parser.parse_args()
    build_report(args.outdir, args.title)
