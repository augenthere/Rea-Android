#!/usr/bin/env python3
"""Extract crypto keys, secrets, and sensitive data from decompiled C code.
Usage: crypto-extract.py <decompiled.txt> [output.json]
Scans Ghidra decompiled output for: AES keys, RSA, SHA, base64, URLs, IPs,
passwords, tokens, API keys, and hardcoded strings.
"""
import re, sys, json, os

if len(sys.argv) < 2:
    print("Usage: crypto-extract.py <decompiled.txt> [output.json]")
    sys.exit(1)

path = sys.argv[1]
output = sys.argv[2] if len(sys.argv) > 2 else path.replace('.txt', '_crypto.json')

with open(path) as f:
    content = f.read()

findings = []

# ── Pattern definitions ──────────────────────────────────────────────────────
patterns = [
    # Crypto algorithms
    (r'aes[_\s]*(?:encrypt|decrypt|key|iv|cbc|ecb|gcm|ctr)', 'AES operation', 'crypto'),
    (r'rsa[_\s]*(?:encrypt|decrypt|key|sign|verify|pub|priv)', 'RSA operation', 'crypto'),
    (r'sha[_\s]*(?:1|256|512|384)', 'SHA hash', 'crypto'),
    (r'md5', 'MD5 hash', 'crypto'),
    (r'hmac', 'HMAC', 'crypto'),
    (r'des[_\s]*(?:encrypt|decrypt|key)', 'DES operation', 'crypto'),
    (r'rc4|arc4', 'RC4 cipher', 'crypto'),
    (r'blowfish', 'Blowfish cipher', 'crypto'),
    (r'chacha', 'ChaCha cipher', 'crypto'),
    (r'pbkdf', 'PBKDF key derivation', 'crypto'),
    (r'pkcs', 'PKCS padding/encryption', 'crypto'),
    
    # Network
    (r'https?://[^\s"\'<>]+', 'URL', 'network'),
    (r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}(?::\d+)?', 'IP address', 'network'),
    (r'port\s*[:=]\s*\d{2,5}', 'Port number', 'network'),
    
    # Secrets
    (r'(?i)(?:password|passwd|pwd)\s*[:=]\s*["\'][^"\']+["\']', 'Hardcoded password', 'secret'),
    (r'(?i)(?:api[_\s]?key|apikey|api_secret)\s*[:=]\s*["\'][^"\']+["\']', 'API key', 'secret'),
    (r'(?i)(?:token|access_token|auth_token|bearer)\s*[:=]\s*["\'][^"\']+["\']', 'Auth token', 'secret'),
    (r'(?i)(?:secret|private_key|client_secret)\s*[:=]\s*["\'][^"\']+["\']', 'Secret/private key', 'secret'),
    
    # Base64 (potential encoded data)
    (r'[A-Za-z0-9+/]{40,}={0,2}', 'Base64-like string', 'encoding'),
    
    # Crypto functions
    (r'EVP_|Cipher_|Digest_|HMAC_|RSA_|AES_', 'OpenSSL function call', 'crypto-api'),
    (r'CryptEncrypt|CryptDecrypt|CryptGenKey', 'Windows Crypto API', 'crypto-api'),
    
    # Suspicious
    (r'ptrace|/proc/self|anti.?debug|isDebuggerConnected', 'Anti-debug technique', 'anti-debug'),
    (r'root|su\b|/system/bin/su|/sbin/su', 'Root detection', 'anti-debug'),
]

# ── Extract strings from decompiled functions ────────────────────────────────
# Split into functions
functions = re.split(r'===== (.+?) @ (\w+) =====', content)
# functions[0] is preamble, then alternating name, addr, body

func_data = []
for i in range(1, len(functions), 3):
    if i+2 < len(functions):
        func_data.append({
            'name': functions[i],
            'addr': functions[i+1],
            'body': functions[i+2]
        })

# ── Scan each function ───────────────────────────────────────────────────────
for func in func_data:
    for pattern, desc, category in patterns:
        matches = re.findall(pattern, func['body'], re.IGNORECASE)
        if matches:
            # False-positive checks
            # Skip if matches are only in comments
            body_lines = func['body'].splitlines()
            real_matches = []
            for line in body_lines:
                if line.strip().startswith('//') or line.strip().startswith('*'):
                    continue
                m = re.search(pattern, line, re.IGNORECASE)
                if m:
                    real_matches.append(m.group(0))
            if not real_matches:
                continue
            # Skip if function name suggests it's not relevant
            if func['name'].startswith('FUN_') and category == 'strings':
                # Only include strings findings for named functions
                pass
            # Deduplicate
            unique = list(set(str(m) for m in real_matches))[:10]
            # Confidence scoring
            confidence = 'high'
            if category == 'encoding' and len(unique) > 20:
                confidence = 'low'  # Many base64 matches = likely false positive
            if category == 'strings' and len(unique) > 30:
                confidence = 'low'
            findings.append({
                'function': func['name'],
                'address': func['addr'],
                'category': category,
                'description': desc,
                'matches': unique,
                'count': len(real_matches),
                'confidence': confidence
            })

# ── Extract hardcoded strings ────────────────────────────────────────────────
# Find string literals in decompiled code
string_literals = re.findall(r'"([^"]{8,})"', content)
# Filter for interesting ones
interesting_strings = []
for s in set(string_literals):
    if any(kw in s.lower() for kw in ['http', 'https', 'password', 'secret', 'key', 'token',
                                       'api', 'auth', 'login', 'admin', 'root', 'debug',
                                       '.com', '.org', '.net', '192.', '10.', '172.']):
        interesting_strings.append(s)

if interesting_strings:
    findings.append({
        'function': 'ALL',
        'address': 'N/A',
        'category': 'strings',
        'description': 'Interesting hardcoded strings',
        'matches': interesting_strings[:50],
        'count': len(interesting_strings)
    })

# ── Summary ──────────────────────────────────────────────────────────────────
summary = {}
for f in findings:
    cat = f['category']
    summary[cat] = summary.get(cat, 0) + 1

print(f"Scanned: {len(func_data)} functions")
print(f"Findings: {len(findings)}")
print(f"Categories: {json.dumps(summary)}")
print()

# Print top findings
for cat in ['secret', 'crypto', 'crypto-api', 'network', 'anti-debug', 'encoding', 'strings']:
    cat_findings = [f for f in findings if f['category'] == cat]
    if cat_findings:
        print(f"\n=== {cat.upper()} ({len(cat_findings)} findings) ===")
        for f in cat_findings[:10]:
            print(f"  [{f['function']} @ {f['address']}] {f['description']}: {f['matches'][:3]}")

# Save JSON
with open(output, 'w') as f:
    json.dump({'findings': findings, 'summary': summary, 'function_count': len(func_data)}, f, indent=2)
print(f"\nSaved: {output}")
