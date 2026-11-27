#!/usr/bin/env python3
"""Automated JNI bridge reconstruction.
Usage: jni-bridge.py <apk> [output.json]
Combines: REA trace-android-references + Ghidra decompiled C + smali native method declarations
to build a complete Java→native call chain map.
"""
import os, sys, json, re, subprocess, zipfile, tempfile

if len(sys.argv) < 2:
    print("Usage: jni-bridge.py <apk> [output.json]")
    sys.exit(1)

apk = sys.argv[1]
output = sys.argv[2] if len(sys.argv) > 2 else apk.replace('.apk', '_jni_bridge.json')
workdir = tempfile.mkdtemp(prefix='jni_')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
EXTRAS = os.path.join(WS, "rea-android-ultimate/rea-repo/extras/scripts")
GHIDRA = f"bash {WS}/scripts/ghidra-decompile.sh"

# ── 1. Extract native libs ───────────────────────────────────────────────────
native_libs = []
lib_dir = os.path.join(workdir, "libs")
os.makedirs(lib_dir, exist_ok=True)
try:
    with zipfile.ZipFile(apk) as z:
        for name in z.namelist():
            if name.endswith('.so') and 'lib/' in name:
                z.extract(name, workdir)
                native_libs.append(os.path.join(workdir, name))
except Exception as e:
    print(f"Error extracting APK: {e}")
    sys.exit(1)

print(f"Found {len(native_libs)} native libs")

# ── 2. Decompile each .so with Ghidra ────────────────────────────────────────
jni_patterns = {
    'RegisterNatives': r'RegisterNatives',
    'GetMethodID': r'GetMethodID',
    'GetStaticMethodID': r'GetStaticMethodID',
    'GetFieldID': r'GetFieldID',
    'GetStaticFieldID': r'GetStaticFieldID',
    'FindClass': r'FindClass',
    'NewStringUTF': r'NewStringUTF',
    'CallVoidMethod': r'CallVoidMethod',
    'CallObjectMethod': r'CallObjectMethod',
    'CallIntMethod': r'CallIntMethod',
    'CallBooleanMethod': r'CallBooleanMethod',
    'CallLongMethod': r'CallLongMethod',
    'CallDoubleMethod': r'CallDoubleMethod',
    'CallFloatMethod': r'CallFloatMethod',
    'CallShortMethod': r'CallShortMethod',
    'CallByteMethod': r'CallByteMethod',
    'CallCharMethod': r'CallCharMethod',
    'GetObjectClass': r'GetObjectClass',
    'GetArrayLength': r'GetArrayLength',
    'NewObject': r'NewObject',
    'SetObjectField': r'SetObjectField',
    'SetIntField': r'SetIntField',
    'GetStringUTFChars': r'GetStringUTFChars',
    'ReleaseStringUTFChars': r'ReleaseStringUTFChars',
}

jni_calls_found = {}  # func_name -> list of JNI calls
jni_strings = []  # string literals that look like class/method names

for so in native_libs:
    lib_name = os.path.basename(so)
    out_file = os.path.join(workdir, f"{lib_name}_decompiled.txt")
    
    # Run Ghidra
    subprocess.run(
        ['bash', f'{WS}/scripts/ghidra-decompile.sh', so, out_file],
        capture_output=True, text=True, timeout=300
    )
    
    if not os.path.exists(out_file):
        print(f"  Ghidra failed on {lib_name}")
        continue
    
    with open(out_file) as f:
        content = f.read()
    
    # Split into functions
    funcs = re.split(r'===== (\S+) @ (\w+) =====', content)
    for i in range(1, len(funcs), 3):
        if i + 2 >= len(funcs):
            break
        func_name = funcs[i]
        func_addr = funcs[i+1]
        body = funcs[i+2]
        
        # Find JNI calls in this function
        calls = []
        for jni_name, pattern in jni_patterns.items():
            if re.search(pattern, body):
                calls.append(jni_name)
        
        if calls:
            jni_calls_found[f"{lib_name}::{func_name}"] = {
                'lib': lib_name,
                'function': func_name,
                'address': func_addr,
                'jni_calls': calls,
                'has_register_natives': 'RegisterNatives' in calls,
            }
        
        # Extract string literals that look like class/method names
        strings = re.findall(r'"([^"]+)"', body)
        for s in strings:
            # JNI class names: com/example/Foo or com/example/Foo.method
            is_jni_class = '/' in s and len(s.split('/')) >= 2 and not ' ' in s and len(s) < 200
            # JNI method signatures: (II)V, (Ljava/lang/String;)I, etc.
            is_jni_sig = bool(re.match(r'^\([A-Za-z0-9;/\[\]]*\)[A-Za-z0-9;/\[\]]+$', s))
            # JNI method names: camelCase or snake_case identifiers that are likely JNI
            is_jni_method = (len(s) > 3 and s[0].islower() and '(' in s and ')' in s and
                            not any(kw in s.lower() for kw in ['decltype', 'std::', 'libcpp', 'execute', 'cannot', 'create', 'thread']))
            if is_jni_class or is_jni_sig or is_jni_method:
                jni_strings.append({
                    'lib': lib_name,
                    'function': func_name,
                    'string': s
                })

print(f"Found {len(jni_calls_found)} functions with JNI calls")
print(f"Found {len(jni_strings)} JNI-related string literals")

# ── 3. Find native method declarations in smali ──────────────────────────────
native_methods = []
try:
    import tempfile, shutil
    decode_dir = os.path.join(workdir, "decoded")
    subprocess.run(
        ['java', '-jar', '/data/local/tmp/androidharness-scratch/rea_port/.harness/apktool.jar',
         'd', '-f', '-o', decode_dir, apk],
        capture_output=True, text=True, timeout=300
    )
    
    # Search smali for native methods
    for root, _, files in os.walk(decode_dir):
        for f in files:
            if not f.endswith('.smali'):
                continue
            path = os.path.join(root, f)
            try:
                with open(path) as fh:
                    for line in fh:
                        if '.method' in line and 'native' in line.lower():
                            # Parse: .method [modifiers] native <return> <name>(<params>)
                            native_methods.append({
                                'file': os.path.relpath(path, decode_dir),
                                'declaration': line.strip()
                            })
            except Exception:
                pass
except Exception as e:
    print(f"Smali extraction failed: {e}")

print(f"Found {len(native_methods)} native method declarations in smali")

# ── 4. Build bridge map ──────────────────────────────────────────────────────
bridge = {
    'apk': os.path.basename(apk),
    'native_libs': [os.path.basename(l) for l in native_libs],
    'jni_functions': list(jni_calls_found.values()),
    'jni_strings': jni_strings[:100],  # limit
    'native_methods': native_methods[:200],  # limit
    'summary': {
        'total_jni_functions': len(jni_calls_found),
        'register_natives_count': sum(1 for v in jni_calls_found.values() if v['has_register_natives']),
        'total_native_methods': len(native_methods),
        'total_jni_strings': len(jni_strings),
    }
}

# ── 5. Save output ───────────────────────────────────────────────────────────
with open(output, 'w') as f:
    json.dump(bridge, f, indent=2)

print(f"\n=== JNI Bridge Summary ===")
print(f"  JNI functions: {bridge['summary']['total_jni_functions']}")
print(f"  RegisterNatives: {bridge['summary']['register_natives_count']}")
print(f"  Native methods (smali): {bridge['summary']['total_native_methods']}")
print(f"  JNI strings: {bridge['summary']['total_jni_strings']}")
print(f"  Output: {output}")
