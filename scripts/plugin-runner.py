#!/usr/bin/env python3
"""Plugin system for REA Android V6.
Usage: plugin-runner.py <plugin_name> <target> [args...]
       plugin-runner.py --list
       plugin-runner.py --install <plugin_file.py>
Plugins are Python files in ~/.rea_plugins/ with a run(target, **kwargs) function.
"""
import os, sys, json, importlib.util, glob, shutil

PLUGIN_DIR = os.path.expanduser("~/.rea_plugins")
os.makedirs(PLUGIN_DIR, exist_ok=True)

def list_plugins():
    plugins = glob.glob(os.path.join(PLUGIN_DIR, "*.py"))
    if not plugins:
        print("No plugins installed.")
        print(f"Plugin directory: {PLUGIN_DIR}")
        return
    print(f"Installed plugins ({len(plugins)}):")
    for p in sorted(plugins):
        name = os.path.basename(p)
        # Try to read description from docstring
        try:
            with open(p) as f:
                lines = f.readlines()
            desc = ""
            for line in lines:
                if line.strip().startswith('"""') or line.strip().startswith("'''"):
                    desc = line.strip().strip('"').strip("'")
                    break
            print(f"  {name}: {desc}")
        except Exception:
            print(f"  {name}")

def install_plugin(path):
    if not os.path.exists(path):
        print(f"Plugin file not found: {path}")
        sys.exit(1)
    name = os.path.basename(path)
    dest = os.path.join(PLUGIN_DIR, name)
    shutil.copy(path, dest)
    print(f"Installed: {name} → {PLUGIN_DIR}")

def run_plugin(name, target, extra_args):
    plugin_path = os.path.join(PLUGIN_DIR, name if name.endswith('.py') else name + '.py')
    if not os.path.exists(plugin_path):
        print(f"Plugin not found: {name}")
        sys.exit(1)
    
    spec = importlib.util.spec_from_file_location("plugin", plugin_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    
    if not hasattr(mod, 'run'):
        print(f"Plugin {name} has no run() function")
        sys.exit(1)
    
    kwargs = {}
    for arg in extra_args:
        if '=' in arg:
            k, v = arg.split('=', 1)
            kwargs[k] = v
    
    print(f"Running plugin: {name} on {target}")
    result = mod.run(target, **kwargs)
    if result is not None:
        print(json.dumps(result, indent=2) if isinstance(result, (dict, list)) else result)
    return result

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    
    cmd = sys.argv[1]
    if cmd == '--list':
        list_plugins()
    elif cmd == '--install':
        install_plugin(sys.argv[2])
    else:
        target = sys.argv[2] if len(sys.argv) > 2 else None
        extra = sys.argv[3:] if len(sys.argv) > 3 else []
        run_plugin(cmd, target, extra)
