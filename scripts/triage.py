#!/usr/bin/env python3
"""Automated triage: run all analysis on a target, return prioritized findings.
Usage: triage.py <apk_or_binary> [output_dir]
Combines: REA identify, lib-detect, secret-scan, manifest-check, arch-map,
          Ghidra decompile (if native), rizin trace, and ranks findings.
"""
import os, sys, json, subprocess, glob, re, time, html

TARGET = sys.argv[1]
OUTDIR = sys.argv[2] if len(sys.argv) > 2 else "/tmp/scratchpad/triage_out"
os.makedirs(OUTDIR, exist_ok=True)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
EXTRAS = os.path.join(WS, "rea-android-ultimate/rea-repo/extras/scripts")
REA = f"node {WS}/rea-android-ultimate/rea-repo/scripts/rea.mjs"
GHIDRA = f"bash {WS}/scripts/ghidra-decompile.sh"

findings = []  # list of (priority, category, finding, detail)

def log(msg):
    print(msg, flush=True)

def run(cmd, timeout=120):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return r.stdout + r.stderr, r.returncode
    except subprocess.TimeoutExpired:
        return "TIMEOUT", -1
    except Exception as e:
        return str(e), -1

# ── 1. Identify ──────────────────────────────────────────────────────────────
log("[1/6] Identifying target...")
out, _ = run(f'aapt2 dump badging "{TARGET}" 2>/dev/null')
pkg = ""
for line in out.splitlines():
    if line.startswith("package:"):
        pkg = line.split("name='")[1].split("'")[0] if "name='" in line else ""
    if "native-code:" in line:
        findings.append((2, "NATIVE", "Native libraries present", line.strip()))
if pkg:
    findings.append((3, "IDENTITY", f"Package: {pkg}", out.splitlines()[0] if out else ""))
    # minSdk/targetSdk
    for line in out.splitlines():
        if "minSdkVersion:" in line:
            findings.append((4, "SDK", line.strip(), ""))
        if "targetSdkVersion:" in line:
            findings.append((4, "SDK", line.strip(), ""))

# ── 2. Security scan ─────────────────────────────────────────────────────────
log("[2/6] Security scanning...")
out, _ = run(f'python3 "{EXTRAS}/lib-detect.py" "{TARGET}"')
try:
    data = json.loads(out)
    for v in data.get('vulnerable', []):
        findings.append((1, "CVE", f"{v['lib']}: {v['cve']} ({v['severity']})", "High-risk library detected"))
    for d in data.get('detected', []):
        findings.append((3, "LIBRARY", f"Detected: {d}", ""))
except Exception:
    pass

out, _ = run(f'python3 "{EXTRAS}/secret-scan.py" "{TARGET}"')
try:
    data = json.loads(out)
    if data.get('count', 0) > 0:
        for f in data.get('findings', []):
            findings.append((1, "SECRET", f.get('type', 'secret'), f.get('value', '')[:50]))
except Exception:
    pass

out, _ = run(f'python3 "{EXTRAS}/manifest-check.py" "{TARGET}"')
try:
    data = json.loads(out)
    for issue in data.get('issues', []):
        findings.append((2, "MANIFEST", str(issue), ""))
    if data.get('debuggable'):
        findings.append((1, "MANIFEST", "App is debuggable", "Security risk"))
    if data.get('cleartext_traffic'):
        findings.append((2, "MANIFEST", "Cleartext traffic allowed", "Security risk"))
    for comp in data.get('exported_components', []):
        findings.append((3, "MANIFEST", f"Exported component: {comp}", ""))
except Exception:
    pass

# ── 3. Native analysis (if APK) ──────────────────────────────────────────────
log("[3/6] Native analysis...")
import zipfile
native_libs = []
try:
    with zipfile.ZipFile(TARGET) as z:
        for name in z.namelist():
            if name.endswith('.so') and 'arm64' in name:
                native_libs.append(name)
except Exception:
    pass

if native_libs:
    findings.append((2, "NATIVE", f"{len(native_libs)} ARM64 native libs", ", ".join(native_libs[:5])))
    # Extract and analyze first lib
    libdir = os.path.join(OUTDIR, "native_libs")
    os.makedirs(libdir, exist_ok=True)
    try:
        with zipfile.ZipFile(TARGET) as z:
            for name in native_libs[:3]:
                z.extract(name, OUTDIR)
                so_path = os.path.join(OUTDIR, name)
                # rizin quick analysis
                out, _ = run(f'rizin -q -c "ii" "{so_path}" 2>/dev/null | head -20')
                if 'socket' in out.lower() or 'connect' in out.lower() or 'send' in out.lower():
                    findings.append((2, "NATIVE", f"{os.path.basename(name)}: network calls detected", "Potential data exfiltration"))
                if 'encrypt' in out.lower() or 'decrypt' in out.lower() or 'aes' in out.lower():
                    findings.append((2, "NATIVE", f"{os.path.basename(name)}: crypto calls detected", "Encryption present"))
    except Exception:
        pass

# ── 4. Ghidra decompile (if binary) ─────────────────────────────────────────
log("[4/6] Ghidra analysis...")
if os.path.isfile(TARGET) and not TARGET.endswith('.apk'):
    out, rc = run(f'bash /storage/emulated/0/Rea\\ V5/ghidra-decompile.sh "{TARGET}" "{OUTDIR}/ghidra_out.txt" 2>/dev/null', timeout=300)
    if rc == 0 and os.path.exists(f"{OUTDIR}/ghidra_out.txt"):
        content = open(f"{OUTDIR}/ghidra_out.txt").read()
        func_count = content.count('=====')
        findings.append((3, "GHIDRA", f"Decompiled {func_count} functions", f"{len(content)} chars"))
        # Check for interesting patterns
        for pattern, desc in [('strcpy', 'Potential buffer overflow (strcpy)'),
                              ('sprintf', 'Potential format string (sprintf)'),
                              ('system(', 'Command execution (system)'),
                              ('exec(', 'Command execution (exec)'),
                              ('socket', 'Network socket usage'),
                              ('encrypt', 'Encryption function'),
                              ('decrypt', 'Decryption function'),
                              ('password', 'Password reference'),
                              ('token', 'Token reference'),
                              ('key', 'Key reference')]:
            count = content.lower().count(pattern.lower())
            if count > 0:
                findings.append((2, "PATTERN", f"'{pattern}' found {count}x in decompiled code", desc))

# ── 5. Permission analysis ───────────────────────────────────────────────────
log("[5/6] Permission analysis...")
out, _ = run(f'aapt2 dump badging "{TARGET}" 2>/dev/null')
dangerous_perms = ['WRITE_SETTINGS', 'SYSTEM_ALERT_WINDOW', 'INJECT_EVENTS', 'STATUS_BAR',
                   'INTERNAL_SYSTEM_WINDOW', 'START_ACTIVITIES_FROM_BACKGROUND', 'STOP_APP_SWITCHES',
                   'WRITE_SECURE_SETTINGS', 'EXPAND_STATUS_BAR']
for line in out.splitlines():
    if 'uses-permission' in line:
        for dp in dangerous_perms:
            if dp in line:
                findings.append((2, "PERMISSION", f"Dangerous: {dp}", "Elevated permission"))

# ── 6. Rank and report ───────────────────────────────────────────────────────
log("[6/6] Generating triage report...")

# Sort by priority (1=highest)
findings.sort(key=lambda x: x[0])

# Print report
print("\n" + "="*60)
print("  TRIAGE REPORT")
print("="*60)
print(f"  Target: {os.path.basename(TARGET)}")
print(f"  Findings: {len(findings)}")
print(f"  Critical: {sum(1 for f in findings if f[0]==1)}")
print(f"  High: {sum(1 for f in findings if f[0]==2)}")
print(f"  Medium: {sum(1 for f in findings if f[0]==3)}")
print(f"  Low: {sum(1 for f in findings if f[0]>=4)}")
print("="*60)

priority_labels = {1: "🔴 CRITICAL", 2: "🟠 HIGH", 3: "🟡 MEDIUM", 4: "🔵 LOW", 5: "⚪ INFO"}
for prio, cat, finding, detail in findings:
    label = priority_labels.get(prio, "⚪ INFO")
    print(f"\n{label} [{cat}] {finding}")
    if detail:
        print(f"  → {detail}")

# Save JSON report
report = {
    'target': os.path.basename(TARGET),
    'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
    'findings': [{'priority': p, 'category': c, 'finding': f, 'detail': d} for p,c,f,d in findings],
    'summary': {
        'total': len(findings),
        'critical': sum(1 for f in findings if f[0]==1),
        'high': sum(1 for f in findings if f[0]==2),
        'medium': sum(1 for f in findings if f[0]==3),
        'low': sum(1 for f in findings if f[0]>=4),
    }
}
report_path = os.path.join(OUTDIR, 'triage_report.json')
with open(report_path, 'w') as f:
    json.dump(report, f, indent=2)
print(f"\nJSON report saved: {report_path}")

# Generate HTML
html_path = os.path.join(OUTDIR, 'triage_report.html')
html_doc = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>Triage Report</title>
<style>
body {{ font-family: sans-serif; background: #0d1117; color: #c9d1d9; padding: 20px; }}
h1 {{ color: #58a6ff; }}
.finding {{ background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 12px; margin: 8px 0; }}
.critical {{ border-left: 4px solid #f85149; }}
.high {{ border-left: 4px solid #d29922; }}
.medium {{ border-left: 4px solid #58a6ff; }}
.low {{ border-left: 4px solid #8b949e; }}
.cat {{ font-weight: bold; color: #58a6ff; font-size: 0.85em; }}
.detail {{ color: #8b949e; font-size: 0.85em; }}
.summary {{ display: flex; gap: 10px; margin: 15px 0; flex-wrap: wrap; }}
.card {{ background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 12px; text-align: center; min-width: 80px; }}
.card .v {{ font-size: 1.8em; font-weight: bold; }}
.card .l {{ font-size: 0.8em; color: #8b949e; }}
</style></head><body>
<h1>Triage Report: {html.escape(os.path.basename(TARGET))}</h1>
<p style="color:#8b949e">{time.strftime('%Y-%m-%d %H:%M:%S')} | {len(findings)} findings</p>
<div class="summary">
  <div class="card"><div class="v" style="color:#f85149">{report['summary']['critical']}</div><div class="l">Critical</div></div>
  <div class="card"><div class="v" style="color:#d29922">{report['summary']['high']}</div><div class="l">High</div></div>
  <div class="card"><div class="v" style="color:#58a6ff">{report['summary']['medium']}</div><div class="l">Medium</div></div>
  <div class="card"><div class="v" style="color:#8b949e">{report['summary']['low']}</div><div class="l">Low</div></div>
</div>
"""
for p, c, f, d in findings:
    prio_class = {1: 'critical', 2: 'high', 3: 'medium'}.get(p, 'low')
    html_doc += f'<div class="finding {prio_class}"><span class="cat">[{c}]</span> {html.escape(f)}'
    if d:
        html_doc += f'<br><span class="detail">→ {html.escape(d)}</span>'
    html_doc += '</div>\n'
html_doc += "</body></html>"
with open(html_path, 'w') as f:
    f.write(html_doc)
print(f"HTML report: {html_path}")
