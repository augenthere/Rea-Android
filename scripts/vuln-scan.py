#!/usr/bin/env python3
"""Vulnerability pattern scanner for decompiled C code and smali.
Usage: vuln-scan.py <file_or_dir> [output.json]
Scans for: buffer overflow, format string, command injection, use-after-free,
integer overflow, path traversal, SQL injection, hardcoded creds, and more.
"""
import os, sys, re, json, glob

if len(sys.argv) < 2:
    print("Usage: vuln-scan.py <file_or_dir> [output.json]")
    sys.exit(1)

target = sys.argv[1]
output = sys.argv[2] if len(sys.argv) > 2 else None

# Collect files
files = []
if os.path.isdir(target):
    for root,_,fs in os.walk(target):
        for f in fs:
            if f.endswith(('.c', '.cpp', '.h', '.txt', '.smali', '.java')):
                files.append(os.path.join(root, f))
else:
    files.append(target)

# ── Vulnerability patterns ───────────────────────────────────────────────────
# (pattern, vuln_type, severity, description)
VULN_PATTERNS = [
    # Buffer overflow
    (r'\bstrcpy\s*\(', 'buffer-overflow', 'high', 'strcpy without bounds check'),
    (r'\bstrcat\s*\(', 'buffer-overflow', 'high', 'strcat without bounds check'),
    (r'\bsprintf\s*\([^)]*%s', 'buffer-overflow', 'high', 'sprintf with %s (potential overflow)'),
    (r'\bgets\s*\(', 'buffer-overflow', 'critical', 'gets() is inherently unsafe'),
    (r'\bscanf\s*\([^)]*%s', 'buffer-overflow', 'high', 'scanf with %s (potential overflow)'),
    (r'\bmemcpy\s*\([^)]*,\s*[^)]*,\s*[^)]*\)', 'buffer-overflow', 'medium', 'memcpy — verify bounds'),
    
    # Format string
    (r'printf\s*\(\s*[a-zA-Z_]\w*\s*\)', 'format-string', 'high', 'printf with variable format string'),
    (r'fprintf\s*\([^,]+,\s*[a-zA-Z_]\w*\s*\)', 'format-string', 'high', 'fprintf with variable format'),
    (r'sprintf\s*\([^,]+,\s*[a-zA-Z_]\w*\s*\)', 'format-string', 'high', 'sprintf with variable format'),
    (r'snprintf\s*\([^,]+,\s*[^,]+,\s*[a-zA-Z_]\w*\s*\)', 'format-string', 'medium', 'snprintf with variable format'),
    
    # Command injection
    (r'\bsystem\s*\(', 'command-injection', 'critical', 'system() call — command injection risk'),
    (r'\bpopen\s*\(', 'command-injection', 'critical', 'popen() call — command injection risk'),
    (r'\bexec[lvpe]*\s*\(', 'command-injection', 'high', 'exec*() call — command execution'),
    (r'Runtime\.getRuntime\(\)\.exec', 'command-injection', 'high', 'Java Runtime.exec()'),
    
    # Use-after-free / memory
    (r'\bfree\s*\(([^)]+)\)\s*;[^}]*\1', 'use-after-free', 'high', 'Potential use-after-free (heuristic)'),
    
    # Integer overflow
    (r'malloc\s*\([^)]*\*[^)]*\)', 'integer-overflow', 'medium', 'malloc with multiplication — integer overflow risk'),
    (r'calloc\s*\([^)]*,\s*[^)]*\)', 'integer-overflow', 'low', 'calloc — verify overflow'),
    
    # Path traversal
    (r'\.\./', 'path-traversal', 'medium', 'Path traversal sequence'),
    (r'getExternalStorage|getFilesDir|getCacheDir', 'path-traversal', 'low', 'File path from user-controlled location'),
    
    # SQL injection (smali/Java)
    (r'rawQuery\s*\([^)]*\+', 'sql-injection', 'high', 'SQL rawQuery with string concatenation'),
    (r'execSQL\s*\([^)]*\+', 'sql-injection', 'high', 'SQL execSQL with string concatenation'),
    (r'query\s*\([^)]*\+[^)]*\)', 'sql-injection', 'medium', 'SQL query with concatenation'),
    
    # Hardcoded credentials
    (r'(?i)password\s*=\s*["\'][^"\']{4,}["\']', 'hardcoded-cred', 'critical', 'Hardcoded password'),
    (r'(?i)api[_-]?key\s*=\s*["\'][^"\']{8,}["\']', 'hardcoded-cred', 'critical', 'Hardcoded API key'),
    (r'(?i)secret\s*=\s*["\'][^"\']{8,}["\']', 'hardcoded-cred', 'critical', 'Hardcoded secret'),
    (r'(?i)token\s*=\s*["\'][^"\']{8,}["\']', 'hardcoded-cred', 'high', 'Hardcoded token'),
    
    # Network security
    (r'http://[^\s"\'<>]+', 'insecure-http', 'medium', 'Insecure HTTP URL'),
    (r'TrustAllCerts|ALLOW_ALL_HOSTNAME|setHostnameVerifier', 'ssl-bypass', 'high', 'SSL verification bypass'),
    (r'checkServerTrusted.*return', 'ssl-bypass', 'high', 'Empty trust manager (SSL bypass)'),
    
    # Android specific
    (r'android:debuggable\s*=\s*"true"', 'debuggable', 'high', 'App is debuggable'),
    (r'android:allowBackup\s*=\s*"true"', 'backup-enabled', 'low', 'Backup enabled (data extraction risk)'),
    (r'Log\.[dviwe]\s*\(', 'logging', 'low', 'Debug logging (info leak risk)'),
    
    # JNI
    (r'RegisterNatives', 'jni', 'info', 'JNI native method registration'),
    (r'GetMethodID|GetFieldID|FindClass', 'jni', 'info', 'JNI reflection calls'),
    
    # Obfuscation indicators
    (r'a\.a\.a|b\.b\.b|c\.c\.c', 'obfuscation', 'info', 'Potential obfuscated class names'),
]

# ── Scan ─────────────────────────────────────────────────────────────────────
results = []
for filepath in files:
    try:
        with open(filepath, 'r', errors='ignore') as f:
            lines = f.readlines()
    except Exception:
        continue
    
    for i, line in enumerate(lines, 1):
        for pattern, vuln_type, severity, desc in VULN_PATTERNS:
            if re.search(pattern, line):
                # False-positive checks
                stripped = line.strip()
                # Skip if in a comment
                if stripped.startswith('//') or stripped.startswith('#') or stripped.startswith('*'):
                    continue
                # Skip if it's a string literal containing the pattern name (not actual code)
                if f'"{pattern}' in line or f"'{pattern}" in line:
                    continue
                # Skip if in a test file
                if 'test' in filepath.lower() and 'test' in os.path.basename(filepath).lower():
                    # Only skip low/info severity in test files
                    if severity in ('low', 'info'):
                        continue
                # For command-injection: skip if the argument is a constant string
                if vuln_type == 'command-injection' and re.search(r'system\s*\(\s*"[^"]*"\s*\)', line):
                    severity = 'medium'  # Downgrade if constant string
                # For format-string: skip if format is a string literal
                if vuln_type == 'format-string' and re.search(r'printf\s*\(\s*"[^"]*"\s*\)', line):
                    continue
                results.append({
                    'file': os.path.relpath(filepath, target if os.path.isdir(target) else os.path.dirname(target)),
                    'line': i,
                    'type': vuln_type,
                    'severity': severity,
                    'description': desc,
                    'code': line.strip()[:200],
                    'confidence': 'high' if severity in ('critical', 'high') else 'medium'
                })

# Deduplicate
seen = set()
unique = []
for r in results:
    key = (r['file'], r['line'], r['type'])
    if key not in seen:
        seen.add(key)
        unique.append(r)
results = unique

# Sort by severity
sev_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3, 'info': 4}
results.sort(key=lambda r: (sev_order.get(r['severity'], 5), r['file'], r['line']))

# Summary
summary = {}
for r in results:
    summary[r['severity']] = summary.get(r['severity'], 0) + 1
type_summary = {}
for r in results:
    type_summary[r['type']] = type_summary.get(r['type'], 0) + 1

print(f"Scanned {len(files)} files, found {len(results)} vulnerabilities")
print(f"Severity: {json.dumps(summary)}")
print(f"Types: {json.dumps(type_summary)}")
print()

# Print top findings
for r in results[:30]:
    print(f"  [{r['severity'].upper()}] {r['type']}: {r['description']}")
    print(f"    {r['file']}:{r['line']}")
    print(f"    {r['code'][:120]}")
    print()

# Save JSON
if output:
    with open(output, 'w') as f:
        json.dump({'findings': results, 'summary': summary, 'type_summary': type_summary, 'files_scanned': len(files)}, f, indent=2)
    print(f"Saved: {output}")
