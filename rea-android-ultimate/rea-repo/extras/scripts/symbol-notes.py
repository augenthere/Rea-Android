#!/usr/bin/env python3
# Save and reapply renamed symbols/notes across APK versions
import sys, json, os

NOTES_FILE = os.environ.get("REA_NOTES", os.path.expanduser("~/.rea_symbol_notes.json"))

def load():
    if os.path.exists(NOTES_FILE):
        return json.load(open(NOTES_FILE))
    return {}

def save(data):
    with open(NOTES_FILE, "w") as f:
        json.dump(data, f, indent=2)

def main():
    if len(sys.argv) < 2:
        print("Usage: symbol-notes.py <add|list|apply> [args...]"); sys.exit(1)
    cmd = sys.argv[1]
    data = load()
    if cmd == "add":
        # symbol-notes.py add <original> <renamed> [note]
        orig, renamed = sys.argv[2], sys.argv[3]
        note = sys.argv[4] if len(sys.argv) > 4 else ""
        data[orig] = {"renamed": renamed, "note": note}
        save(data)
        print(f"Saved: {orig} -> {renamed}")
    elif cmd == "list":
        for k, v in data.items():
            print(f"{k} -> {v['renamed']}  # {v.get('note','')}")
    elif cmd == "apply":
        # symbol-notes.py apply <file>  (replaces original names in a text file)
        path = sys.argv[2]
        text = open(path).read()
        for orig, v in data.items():
            text = text.replace(orig, v["renamed"])
        open(path + ".renamed", "w").write(text)
        print(f"Wrote {path}.renamed")
    else:
        print("Unknown command:", cmd)

if __name__ == "__main__":
    main()
