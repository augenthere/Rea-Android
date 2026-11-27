#!/usr/bin/env node
// Unified MCP server v6: proxies REA (154 tools) + extras (36 tools) + v6 tools
const { spawnSync } = require('child_process');
const readline = require('readline');
const path = require('path');

const ROOT = path.resolve(__dirname);
const REA_ROOT = path.join(ROOT, 'rea-android-ultimate', 'rea-repo');
const EXTRAS = path.join(REA_ROOT, 'extras', 'scripts');
const V6_TOOLS = ROOT; // v6 standalone tools are in workspace root

const TOOLS = [
  // ── Original extras (36) ────────────────────────────────────────────────
  { name: 'smali_patch', description: 'Patch smali, rebuild, sign, install APK', script: 'smali-patch.sh', dir: EXTRAS, params: ['decodedDir','patchFile','outputApk'] },
  { name: 'jni_map', description: 'Map Java native methods to exported .so symbols', script: 'jni-map.py', dir: EXTRAS, params: ['extractedDir'] },
  { name: 'sqlite_extract', description: 'Extract SQLite databases from app data', script: 'sqlite-extract.sh', dir: EXTRAS, params: ['appDataDir','outDir?'] },
  { name: 'prefs_extract', description: 'Extract SharedPreferences and keystores', script: 'prefs-extract.sh', dir: EXTRAS, params: ['appDataDir','outDir?'] },
  { name: 'rn_extract', description: 'Extract React Native bundle from APK', script: 'rn-extract.sh', dir: EXTRAS, params: ['apkPath','outDir?'] },
  { name: 'flutter_extract', description: 'Extract Flutter snapshot from APK', script: 'flutter-extract.sh', dir: EXTRAS, params: ['apkPath','outDir?'] },
  { name: 'room_schema', description: 'Extract Room/SQLite schemas from APK', script: 'room-schema.sh', dir: EXTRAS, params: ['apk','outDir?'] },
  { name: 'batch_analyze', description: 'Batch analyze a folder of APKs', script: 'batch-analyze.sh', dir: EXTRAS, params: ['apkDir','outDir?'] },
  { name: 'report_html', description: 'Generate HTML report from JSON', script: 'report-html.py', dir: EXTRAS, params: ['inputJson','outputHtml'] },
  { name: 'malware_triage', description: 'Score an APK scan JSON', script: 'malware-triage.py', dir: EXTRAS, params: ['scanJson'] },
  { name: 'malware_deep', description: 'Deep malware triage for an APK', script: 'malware-deep.py', dir: EXTRAS, params: ['apk','json?','html?'] },
  { name: 'manifest_check', description: 'Check manifest and network security config', script: 'manifest-check.py', dir: EXTRAS, params: ['apk'] },
  { name: 'lib_detect', description: 'Detect third-party SDKs and vulnerable libs', script: 'lib-detect.py', dir: EXTRAS, params: ['apk'] },
  { name: 'secret_scan', description: 'Entropy-based secret scanner', script: 'secret-scan.py', dir: EXTRAS, params: ['apk'] },
  { name: 'baseline_diff', description: 'Diff two scan JSONs', script: 'baseline-diff.py', dir: EXTRAS, params: ['oldScan','newScan'] },
  { name: 'apk_cache', description: 'Hash-based APK result caching', script: 'apk-cache.py', dir: EXTRAS, params: ['apk','command...'] },
  { name: 'native_patch', description: 'Patch bytes/strings in native .so', script: 'native-patch.py', dir: EXTRAS, params: ['input','output','--find','--replace'] },
  { name: 'deobfuscate', description: 'Decode obfuscated strings in APK', script: 'deobfuscate.py', dir: EXTRAS, params: ['apkOrDir','--out?'] },
  { name: 'rust_decompile', description: 'Rust binary decompilation via rizin', script: 'rust-decompile.sh', dir: EXTRAS, params: ['binaryOrApk','outDir?'] },
  { name: 'perf_startup', description: 'Measure cold-start time', script: 'perf-startup.sh', dir: EXTRAS, params: ['target','iterations?'] },
  { name: 'perf_memory', description: 'Sample memory usage', script: 'perf-memory.sh', dir: EXTRAS, params: ['package','samples?','interval?'] },
  { name: 'perf_cpu', description: 'Sample CPU usage', script: 'perf-cpu.sh', dir: EXTRAS, params: ['package','samples?','interval?'] },
  { name: 'perf_anr', description: 'Check for ANR traces', script: 'perf-anr.sh', dir: EXTRAS, params: [] },
  { name: 'trace_runtime', description: 'Run unified Frida tracer', script: 'trace-runtime.sh', dir: EXTRAS, params: ['package','duration?','outFile?'] },
  { name: 'trace_analyze', description: 'Analyze trace JSONL', script: 'trace-analyze.py', dir: EXTRAS, params: ['traceFile','outJson?'] },
  { name: 'repack', description: 'Rebuild, align, sign, install APK', script: 'repack.sh', dir: EXTRAS, params: ['decodedDir','outputApk'] },
  { name: 'full_pipeline', description: 'Run full analysis pipeline', script: 'full-pipeline.sh', dir: EXTRAS, params: ['apk','outDir?'] },
  { name: 'combine_report', description: 'Combine outputs into HTML dashboard', script: 'combine-report.py', dir: EXTRAS, params: ['inputDir','outputHtml'] },
  { name: 'format_identify', description: 'Identify file format from magic bytes', script: 'format-identify.py', dir: EXTRAS, params: ['file'] },
  { name: 'ui_mapping', description: 'Map layout XML to activities/fragments', script: 'ui-mapping.py', dir: EXTRAS, params: ['apk'] },
  { name: 'version_compare', description: 'Compare two APK versions', script: 'version-compare.sh', dir: EXTRAS, params: ['apk1','apk2'] },
  { name: 'symbol_notes', description: 'Save/reapply renamed symbols', script: 'symbol-notes.py', dir: EXTRAS, params: ['add|list|apply', '...'] },
  { name: 'api_surface', description: 'Extract API endpoints from APK', script: 'api-surface.py', dir: EXTRAS, params: ['apk'] },
  { name: 'findings_report', description: 'Export findings as Markdown/HTML', script: 'findings-report.py', dir: EXTRAS, params: ['inputJson','output','format'] },
  { name: 'arch_map', description: 'Generate architecture diagram', script: 'arch-map.py', dir: EXTRAS, params: ['apk','output','--method?'] },
  { name: 'regression_test', description: 'Run regression test suite', script: 'regression-test.sh', dir: EXTRAS, params: [] },

  // ── v6 new tools (20) ───────────────────────────────────────────────────
  { name: 'ghidra_decompile', description: 'Decompile native binary to C via Ghidra headless', script: 'ghidra-decompile.sh', dir: V6_TOOLS, params: ['binary','output?'] },
  { name: 'triage', description: 'Automated triage with prioritized findings', script: 'triage.py', dir: V6_TOOLS, params: ['apkOrBinary','outDir?'] },
  { name: 'crypto_extract', description: 'Extract crypto keys/secrets from decompiled C', script: 'crypto-extract.py', dir: V6_TOOLS, params: ['decompiledTxt','output?'] },
  { name: 'vuln_scan', description: 'Vulnerability pattern scanner (40+ patterns)', script: 'vuln-scan.py', dir: V6_TOOLS, params: ['fileOrDir','output?'] },
  { name: 'callgraph', description: 'Interactive HTML call graph from decompiled code', script: 'callgraph.py', dir: V6_TOOLS, params: ['decompiledTxt','output?'] },
  { name: 'binary_diff', description: 'Compare two binaries/APKs', script: 'binary-diff.sh', dir: V6_TOOLS, params: ['file1','file2','outDir?'] },
  { name: 'batch_analyze', description: 'Batch analyze directory of targets', script: 'batch-analyze.sh', dir: V6_TOOLS, params: ['dir','outDir?','jobs?'] },
  { name: 'evidence_report', description: 'Generate combined HTML evidence report', script: 'evidence-report.py', dir: V6_TOOLS, params: ['outDir','--title?'] },
  { name: 'native_analyze', description: 'Native analysis pipeline (Ghidra + rizin)', script: 'native-analysis.sh', dir: V6_TOOLS, params: ['binaryOrApk','outDir?'] },
  { name: 'jni_bridge', description: 'Reconstruct JNI bridge (Java↔native map)', script: 'jni-bridge.py', dir: V6_TOOLS, params: ['apk','output?'] },
  { name: 'symbol_recovery', description: 'Recover function names from stripped binaries', script: 'symbol-recovery.py', dir: V6_TOOLS, params: ['decompiledTxt','output?'] },
  { name: 'rea_tui', description: 'Interactive terminal UI for browsing results', script: 'rea-tui.py', dir: V6_TOOLS, params: ['analysisDir?'] },
  { name: 'plugin_runner', description: 'Run a community plugin', script: 'plugin-runner.py', dir: V6_TOOLS, params: ['pluginName','target','...'] },
  { name: 'remote_analyze', description: 'Remote analysis bridge', script: 'remote-analyze.sh', dir: V6_TOOLS, params: ['file','host','port?'] },
  { name: 'full_analysis', description: 'Full multi-engine analysis pipeline', script: 'full-analysis.sh', dir: V6_TOOLS, params: ['target','outDir?'] },
  { name: 'analysis_cache', description: 'Analysis cache management', script: 'analysis-cache.py', dir: V6_TOOLS, params: ['check|store|get|list|clean|stats', '...'] },
  { name: 'rea_clean', description: 'Cleanup temp files and cache', script: 'rea-clean.sh', dir: V6_TOOLS, params: ['--list|--scratch|--logs|--all','--dry-run?','--yes?'] },
  { name: 'verify_env', description: 'Verify environment setup', script: 'verify-env.sh', dir: V6_TOOLS, params: [] },
  { name: 'verify_counts', description: 'Verify tool counts match README', script: 'verify-counts.sh', dir: V6_TOOLS, params: [] },
  { name: 'example_plugin', description: 'Example plugin (function categorization)', script: 'example-plugin.py', dir: V6_TOOLS, params: ['decompiledTxt'] },
];

function runTool(name, args) {
  const tool = TOOLS.find(t => t.name === name);
  if (!tool) return { error: 'Unknown tool' };
  const scriptPath = path.join(tool.dir, tool.script);
  const r = spawnSync(scriptPath, args, { encoding: 'utf8', timeout: 300000, maxBuffer: 10*1024*1024 });
  return { content: [{ type: 'text', text: (r.stdout || '') + (r.stderr ? '\nSTDERR:\n' + r.stderr : '') }], isError: r.status !== 0 };
}

const rl = readline.createInterface({ input: process.stdin, output: process.stdout, terminal: false });

function send(msg) { process.stdout.write(JSON.stringify(msg) + '\n'); }
