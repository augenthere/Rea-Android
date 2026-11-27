#!/usr/bin/env python3
"""Analysis cache — skip re-analysis of unchanged APKs/binaries.
Usage:
  analysis-cache.py check <file>     # Check if cached (exit 0 = cached, 1 = not)
  analysis-cache.py store <file> <result_dir>  # Store result
  analysis-cache.py get <file>       # Print cached result path
  analysis-cache.py list            # List all cached entries
  analysis-cache.py clean           # Remove all cached entries
  analysis-cache.py stats           # Show cache size
"""
import os, sys, hashlib, json, shutil, time

CACHE_DIR = os.path.expanduser("~/.rea_cache")
INDEX_FILE = os.path.join(CACHE_DIR, "index.json")

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()

def load_index():
    if os.path.exists(INDEX_FILE):
        try:
            with open(INDEX_FILE) as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_index(idx):
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(INDEX_FILE, 'w') as f:
        json.dump(idx, f, indent=2)

def cmd_check(path):
    idx = load_index()
    h = sha256_file(path)
    if h in idx:
        entry = idx[h]
        if os.path.exists(entry['result_dir']):
            print(f"CACHED: {entry['result_dir']} (analyzed {entry['timestamp']})")
            return 0
    print("NOT CACHED")
    return 1

def cmd_store(path, result_dir):
    idx = load_index()
    h = sha256_file(path)
    cache_dest = os.path.join(CACHE_DIR, h[:12])
    if os.path.exists(cache_dest):
        shutil.rmtree(cache_dest)
    shutil.copytree(result_dir, cache_dest)
    idx[h] = {
        'file': os.path.basename(path),
        'result_dir': cache_dest,
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        'size': os.path.getsize(path)
    }
    save_index(idx)
    print(f"Stored: {cache_dest}")

def cmd_get(path):
    idx = load_index()
    h = sha256_file(path)
    if h in idx and os.path.exists(idx[h]['result_dir']):
        print(idx[h]['result_dir'])
        return 0
    print("NOT FOUND")
    return 1

def cmd_list():
    idx = load_index()
    if not idx:
        print("Cache is empty")
        return
    for h, entry in idx.items():
        exists = "✓" if os.path.exists(entry['result_dir']) else "✗"
        print(f"  {exists} {entry['file']}  {entry['timestamp']}  {entry['result_dir']}")

def cmd_clean():
    if os.path.exists(CACHE_DIR):
        shutil.rmtree(CACHE_DIR)
        print("Cache cleared")
    else:
        print("Cache already empty")

def cmd_stats():
    if not os.path.exists(CACHE_DIR):
        print("Cache is empty")
        return
    total = 0
    for root,_,files in os.walk(CACHE_DIR):
        for f in files:
            total += os.path.getsize(os.path.join(root, f))
    print(f"Cache entries: {len(load_index())}")
    print(f"Cache size: {total / (1024*1024):.1f} MB")
    print(f"Cache location: {CACHE_DIR}")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    cmd = sys.argv[1]
    if cmd == 'check':
        sys.exit(cmd_check(sys.argv[2]))
    elif cmd == 'store':
        cmd_store(sys.argv[2], sys.argv[3])
    elif cmd == 'get':
        sys.exit(cmd_get(sys.argv[2]))
    elif cmd == 'list':
        cmd_list()
    elif cmd == 'clean':
        cmd_clean()
    elif cmd == 'stats':
        cmd_stats()
    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)
