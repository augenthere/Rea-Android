"""Example REA Android V6 plugin: extracts function names from decompiled C code.
Usage: python3 plugin-runner.py example-plugin.py <decompiled.txt>
"""
import re, os, sys

def run(target, **kwargs):
    """Extract and categorize functions from decompiled code."""
    with open(target) as f:
        content = f.read()
    
    funcs = re.findall(r'===== (\S+) @ (\w+) =====', content)
    
    categories = {
        'crypto': [], 'network': [], 'jni': [], 'file_io': [],
        'memory': [], 'string': [], 'other': []
    }
    
    for name, addr in funcs:
        lower = name.lower()
        if any(k in lower for k in ['crypt', 'aes', 'rsa', 'hash', 'sha', 'md5', 'hmac', 'base64']):
            categories['crypto'].append(name)
        elif any(k in lower for k in ['socket', 'connect', 'send', 'recv', 'http', 'url']):
            categories['network'].append(name)
        elif any(k in lower for k in ['jni', 'register', 'getmethod', 'getfield', 'findclass']):
            categories['jni'].append(name)
        elif any(k in lower for k in ['fopen', 'fread', 'fwrite', 'open', 'read', 'write', 'file']):
            categories['file_io'].append(name)
        elif any(k in lower for k in ['malloc', 'free', 'memcpy', 'memset', 'realloc']):
            categories['memory'].append(name)
        elif any(k in lower for k in ['strcpy', 'strcmp', 'strlen', 'sprintf', 'strcat']):
            categories['string'].append(name)
        else:
            categories['other'].append(name)
    
    result = {
        'total_functions': len(funcs),
        'categories': {k: len(v) for k, v in categories.items()},
        'interesting': {k: v for k, v in categories.items() if k != 'other' and v},
    }
    
    print(f"Total functions: {len(funcs)}")
    for cat, names in categories.items():
        if names and cat != 'other':
            print(f"  {cat}: {len(names)} — {', '.join(names[:5])}")
    
    return result
