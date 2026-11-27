---
name: native-analysis
description: Native binary analysis workflow using Ghidra + rizin + REA on Android
---

# Native Analysis Workflow

## When to use
When analyzing native libraries (.so), executables, or any non-Java binary.

## Tools available
- **Ghidra 11.0** (headless, ARM64): Deep decompilation to C pseudocode
- **rizin 0.9.1**: Disassembly, debugging, binary analysis
- **REA**: JNI mapping, native tracing, address resolution
- **jadx**: DEX decompilation (for JNI bridge analysis)

## Workflow

### 1. Extract native libs from APK
```bash
unzip -j app.apk "lib/arm64-v8a/*.so" -d /tmp/libs/
```

### 2. Triage with REA
```bash
rea inspect-binary-layout <lib.so>
rea inspect-native-api <lib.so> <function>
rea trace-native-values <lib.so>
```

### 3. Deep decompile with Ghidra
```bash
bash ghidra-decompile.sh <lib.so> output.txt
# Output: C pseudocode for all functions
```

### 4. Cross-reference
- Match Ghidra function names with REA's JNI mapping
- Use `rea trace-android-references` to find Java→native call sites
- Use rizin for instruction-level analysis

### 5. Analyze findings
- Look for crypto calls (AES, RSA, SHA)
- Look for network calls (socket, connect, send/recv)
- Look for JNI registration (RegisterNatives)
- Look for anti-debug (ptrace, /proc/self/status)

## Commands

| Command | Tool | Purpose |
|---|---|---|
| `rea inspect-binary-layout` | REA | Binary structure overview |
| `rea inspect-native-api` | REA | Function API boundary |
| `rea trace-native-values` | REA | Def-use and call tracing |
| `rea trace-native-ui-action` | REA | UI action → native handler |
| `rea execute-rizin-command` | REA | Raw rizin commands |
| `bash ghidra-decompile.sh` | Ghidra | Full decompilation to C |
| `rea xrefs` | REA | Cross-references to address |

## Tips
- Start with Ghidra for overview, then rizin for specific instructions
- Use `rea trace-android-references` to find which Java methods call native code
- Ghidra's decompiled C is more readable than rizin's disassembly
- For JNI: look for `RegisterNatives` in Ghidra output, then trace back to Java callers
