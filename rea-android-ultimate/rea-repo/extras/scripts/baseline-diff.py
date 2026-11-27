#!/usr/bin/env python3
# Diff two scan JSON files: show only new permissions, components, secrets
import sys, json

def load(p): return json.load(open(p))

def main(old,new):
    a=load(old); b=load(new)
    diff={"new_permissions":[],"removed_permissions":[],
          "new_components":[],"new_secrets":[],"summary":{}}
    # permissions
    op=set(a.get("permissions",[])); np=set(b.get("permissions",[]))
    diff["new_permissions"]=sorted(np-op)
    diff["removed_permissions"]=sorted(op-np)
    # exported components
    oc=set(a.get("exported_components",[])); nc=set(b.get("exported_components",[]))
    diff["new_components"]=sorted(nc-oc)
    # secrets
    os=set(a.get("secrets",[])); ns=set(b.get("secrets",[]))
    diff["new_secrets"]=sorted(ns-os)
    diff["summary"]={"new_perms":len(diff["new_permissions"]),"new_components":len(diff["new_components"]),"new_secrets":len(diff["new_secrets"])}
    print(json.dumps(diff,indent=2))

if __name__=="__main__":
    if len(sys.argv)!=3:
        print("Usage: baseline-diff.py <old_scan.json> <new_scan.json>"); sys.exit(1)
    main(sys.argv[1],sys.argv[2])
