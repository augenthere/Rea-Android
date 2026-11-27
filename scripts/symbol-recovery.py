#!/usr/bin/env python3
"""Symbol recovery for stripped binaries.
Usage: symbol-recovery.py <decompiled.txt> [output.json]
Analyzes Ghidra decompiled output to suggest meaningful function names
based on behavioral patterns (crypto, network, JNI, file I/O, etc.).
Outputs a rename script for Ghidra/rizin.
"""
import re, sys, json, os

if len(sys.argv) < 2:
    print("Usage: symbol-recovery.py <decompiled.txt> [output.json]")
    sys.exit(1)

path = sys.argv[1]
output = sys.argv[2] if len(sys.argv) > 2 else path.replace('.txt', '_symbols.json')

with open(path) as f:
    content = f.read()

# ── Parse functions ──────────────────────────────────────────────────────────
func_pattern = re.compile(r'===== (\S+) @ (\w+) =====')
func_matches = list(func_pattern.finditer(content))

functions = []
for i, m in enumerate(func_matches):
    name = m.group(1)
    addr = m.group(2)
    start = m.end()
    end = func_matches[i+1].start() if i+1 < len(func_matches) else len(content)
    body = content[start:end]
    functions.append({'name': name, 'addr': addr, 'body': body})

# ── Behavioral patterns for naming ────────────────────────────────────────────
# (pattern_in_body, suggested_name_suffix, confidence)
BEHAVIOR_PATTERNS = [
    # Crypto
    (r'aes[_\s]*(?:encrypt|decrypt)', 'aes_crypt', 0.9),
    (r'rsa[_\s]*(?:encrypt|decrypt|sign)', 'rsa_operation', 0.9),
    (r'sha256|sha_256|SHA256', 'sha256_hash', 0.9),
    (r'sha1|sha_1\b', 'sha1_hash', 0.8),
    (r'md5', 'md5_hash', 0.8),
    (r'hmac', 'hmac_compute', 0.9),
    (r'base64', 'base64_encode_decode', 0.8),
    (r'xor.*key|xor.*0x', 'xor_cipher', 0.7),
    
    # Network
    (r'socket\s*\(', 'create_socket', 0.9),
    (r'connect\s*\(', 'connect_socket', 0.8),
    (r'send\s*\(|sendto\s*\(', 'send_data', 0.8),
    (r'recv\s*\(|recvfrom\s*\(', 'recv_data', 0.8),
    (r'getaddrinfo|gethostbyname', 'resolve_host', 0.9),
    (r'http|https|url', 'http_request', 0.7),
    
    # File I/O
    (r'fopen\s*\(', 'file_open', 0.8),
    (r'fread\s*\(|fwrite\s*\(', 'file_read_write', 0.8),
    (r'open\s*\([^)]*O_CREAT|open\s*\([^)]*O_WRONLY', 'file_create', 0.7),
    (r'read\s*\(|write\s*\(', 'file_io', 0.6),
    
    # JNI
    (r'RegisterNatives', 'jni_register_natives', 0.95),
    (r'GetMethodID|GetStaticMethodID', 'jni_get_method', 0.9),
    (r'GetFieldID|GetStaticFieldID', 'jni_get_field', 0.9),
    (r'FindClass', 'jni_find_class', 0.9),
    (r'NewStringUTF', 'jni_new_string', 0.8),
    (r'GetObjectClass', 'jni_get_class', 0.8),
    
    # Memory
    (r'malloc\s*\(', 'allocate_memory', 0.6),
    (r'free\s*\(', 'free_memory', 0.5),
    (r'memcpy\s*\(', 'copy_memory', 0.5),
    (r'memset\s*\(', 'set_memory', 0.5),
    
    # Anti-debug / security
    (r'ptrace', 'anti_debug_ptrace', 0.9),
    (r'/proc/self/status|/proc/self/maps', 'anti_debug_proc', 0.9),
    (r'isDebuggerConnected|amIDebuggable', 'debug_check', 0.9),
    (r'root|su\b|/system/bin/su', 'root_check', 0.8),
    
    # String operations
    (r'strcpy|strncpy', 'string_copy', 0.6),
    (r'strcat|strncat', 'string_concat', 0.6),
    (r'strcmp|strncmp', 'string_compare', 0.6),
    (r'sprintf|snprintf', 'format_string', 0.6),
    
    # Android specific
    (r'__android_log', 'android_log', 0.8),
    (r'JNI_OnLoad', 'jni_on_load', 0.95),
    (r'JNI_OnUnload', 'jni_on_unload', 0.95),
    
    # Threading
    (r'pthread_create', 'create_thread', 0.8),
    (r'pthread_mutex', 'mutex_operation', 0.7),
    (r'sem_wait|sem_post', 'semaphore_operation', 0.8),
]

# ── Analyze each function ────────────────────────────────────────────────────
suggestions = []
for func in functions:
    if not func['name'].startswith('FUN_') and not func['name'].startswith('sub_'):
        continue  # Already has a meaningful name
    
    matches = []
    for pattern, name_suffix, confidence in BEHAVIOR_PATTERNS:
        if re.search(pattern, func['body'], re.IGNORECASE):
            matches.append((name_suffix, confidence))
    
    if not matches:
        continue
    
    # Pick best match (highest confidence)
    best = max(matches, key=lambda x: x[1])
    suggested_name = best[0]
    
    # Add confidence based on number of matching patterns
    confidence = min(0.95, best[1] + 0.05 * (len(matches) - 1))
    
    suggestions.append({
        'original': func['name'],
        'address': func['addr'],
        'suggested': suggested_name,
        'confidence': round(confidence, 2),
        'matched_patterns': [m[0] for m in matches],
        'pattern_count': len(matches)
    })

# Sort by confidence (highest first)
suggestions.sort(key=lambda s: -s['confidence'])

# ── Generate rename scripts ───────────────────────────────────────────────────
# rizin rename commands
rizin_cmds = []
for s in suggestions:
    rizin_cmds.append(f"s {s['address']}; afn {s['suggested']}_{s['address']}")

# Ghidra rename script (Java)
ghidra_script = '''// Auto-generated symbol recovery script
// Run in Ghidra: Script Manager -> Run
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;

public class SymbolRecovery extends GhidraScript {
    public void run() throws Exception {
'''
for s in suggestions[:100]:  # Limit to top 100
    ghidra_script += f'        // {s["original"]} -> {s["suggested"]} (conf: {s["confidence"]})\n'
    ghidra_script += f'        Symbol sym = getFunctionAt(toAddr(0x{s["address"]}));\n'
    ghidra_script += f'        if (sym != null) sym.setName("{s["suggested"]}_{s["address"]}", SourceType.ANALYSIS);\n'
ghidra_script += '''    }
}
'''

# Save outputs
base = os.path.splitext(output)[0]
with open(output, 'w') as f:
    json.dump({'suggestions': suggestions, 'total_functions': len(functions),
               'unnamed_functions': sum(1 for fn in functions if fn['name'].startswith('FUN_') or fn['name'].startswith('sub_')),
               'suggested_renames': len(suggestions)}, f, indent=2)

with open(base + '_rename.rizin', 'w') as f:
    f.write('\n'.join(rizin_cmds))

with open(base + '_rename.java', 'w') as f:
    f.write(ghidra_script)

# ── Print summary ────────────────────────────────────────────────────────────
print(f"Analyzed {len(functions)} functions ({sum(1 for fn in functions if fn['name'].startswith('FUN_') or fn['name'].startswith('sub_'))} unnamed)")
print(f"Suggested {len(suggestions)} renames")
print()
# Top suggestions
for s in suggestions[:20]:
    print(f"  {s['original']} @ {s['address']} → {s['suggested']} (conf: {s['confidence']}, patterns: {s['pattern_count']})")
print()
print(f"Saved: {output}")
print(f"  rizin rename script: {base}_rename.rizin")
print(f"  Ghidra rename script: {base}_rename.java")
