#!/usr/bin/env python3
# Map Java native method declarations to exported .so symbols
import os, re, subprocess, sys, json

def find_native_methods(src_dir):
    res=[]
    for root,_,files in os.walk(src_dir):
        for f in files:
            if not f.endswith('.java') and not f.endswith('.smali'): continue
            p=os.path.join(root,f)
            for i,line in enumerate(open(p,errors='ignore'),1):
                m=re.search(r'native\s+[\w<>,\[\]]+\s+(\w+)\s*\(', line)
                if m:
                    res.append((p,i,m.group(1),line.strip()))
    return res

def list_exports(so):
    out=subprocess.check_output(['nm','-D','--defined-only',so],stderr=subprocess.DEVNULL,text=True,errors='ignore')
    syms=[]
    for line in out.splitlines():
        parts=line.split()
        if len(parts)>=3 and 'T' in parts[1]:
            syms.append(parts[2])
    return syms

def main(apk_or_dir):
    # Expect a directory containing extracted apk (with lib/ and smali/java)
    base=apk_or_dir
    natives=find_native_methods(base)
    exports={}
    libdir=os.path.join(base,'lib')
    for root,_,files in os.walk(libdir):
        for f in files:
            if f.endswith('.so'):
                exports[os.path.join(root,f)]=list_exports(os.path.join(root,f))
    mapping=[]
    for p,i,name,line in natives:
        # JNI naming: Java_pkg_Class_method
        for so,syms in exports.items():
            cand='Java_'+name
            matches=[s for s in syms if name in s or cand in s]
            if matches:
                mapping.append({'file':p,'line':i,'method':name,'so':so,'symbols':matches})
    print(json.dumps(mapping,indent=2))

if __name__=='__main__':
    if len(sys.argv)!=2:
        print('Usage: jni-map.py <extracted_apk_dir>'); sys.exit(1)
    main(sys.argv[1])
