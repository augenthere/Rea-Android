#!/usr/bin/env python3
# Basic deobfuscation: decode Base64/hex/XOR strings in smali and report
import os,sys,re,base64,zipfile,tempfile,shutil

def try_decode(s):
    out=[]
    # Base64
    try:
        if len(s)%4==0:
            d=base64.b64decode(s)
            if all(32<=b<127 or b in (9,10,13) for b in d):
                out.append(("base64",d.decode("utf-8","ignore")))
    except Exception: pass
    # Hex
    if re.fullmatch(r"[0-9a-fA-F]+", s) and len(s)%2==0 and len(s)>4:
        try:
            d=bytes.fromhex(s)
            if all(32<=b<127 or b in (9,10,13) for b in d):
                out.append(("hex",d.decode("utf-8","ignore")))
        except Exception: pass
    # XOR with common keys
    for key in (0x55,0xAA,0x37,0x1F,0xFF):
        try:
            d=bytes(b^key for b in s.encode())
            if all(32<=b<127 or b in (9,10,13) for b in d) and len(d)>3:
                out.append((f"xor_0x{key:02x}",d.decode("utf-8","ignore")))
        except Exception: pass
    return out

def analyze(path):
    tmp=tempfile.mkdtemp()
    try:
        if path.endswith(".apk"):
            z=zipfile.ZipFile(path)
            z.extractall(tmp)
        else:
            shutil.copytree(path,tmp,dirs_exist_ok=True)
        results=[]
        for root,_,files in os.walk(tmp):
            for f in files:
                if not f.endswith((".smali",".java",".txt")): continue
                fp=os.path.join(root,f)
                for line in open(fp,errors="ignore"):
                    for m in re.finditer(r'"([A-Za-z0-9+/=]{8,})"', line):
                        dec=try_decode(m.group(1))
                        for kind,val in dec:
                            results.append((f,kind,m.group(1),val))
        return results
    finally:
        shutil.rmtree(tmp,ignore_errors=True)

def main():
    if len(sys.argv)<2:
        print("Usage: deobfuscate.py <apk_or_dir> [--out out.txt]"); sys.exit(1)
    res=analyze(sys.argv[1])
    outp=sys.argv[sys.argv.index("--out")+1] if "--out" in sys.argv else None
    lines=[]
    for f,kind,enc,dec in res[:200]:
        lines.append(f"{f}: [{kind}] {enc} -> {dec}")
    text="\n".join(lines)
    print(f"Found {len(res)} decoded strings (showing up to 200)")
    print(text[:4000])
    if outp:
        open(outp,"w").write(text)
        print(f"Wrote {outp}")

if __name__=="__main__":
    main()
