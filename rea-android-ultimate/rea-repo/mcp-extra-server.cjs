#!/usr/bin/env node
// Standalone MCP server exposing REA v5 extra helper tools
const { spawnSync } = require('child_process');
const readline = require('readline');
const path = require('path');

const ROOT = path.resolve(__dirname);
const EXTRAS = path.join(ROOT, 'extras', 'scripts');
const PRESETS = path.join(ROOT, 'extras', 'frida-presets');

const TOOLS = [
  { name: 'smali_patch', description: 'Patch smali, rebuild, sign, and install an APK', script: 'smali-patch.sh', params: ['decodedDir','patchFile','outputApk'] },
  { name: 'jni_map', description: 'Map Java native methods to exported .so symbols', script: 'jni-map.py', params: ['extractedDir'] },
  { name: 'sqlite_extract', description: 'Extract SQLite databases from an app data directory', script: 'sqlite-extract.sh', params: ['appDataDir','outDir?'] },
  { name: 'prefs_extract', description: 'Extract SharedPreferences and keystores', script: 'prefs-extract.sh', params: ['appDataDir','outDir?'] },
  { name: 'rn_extract', description: 'Extract React Native bundle from APK', script: 'rn-extract.sh', params: ['apkPath','outDir?'] },
  { name: 'flutter_extract', description: 'Extract Flutter snapshot from APK', script: 'flutter-extract.sh', params: ['apkPath','outDir?'] },
  { name: 'room_schema', description: 'Extract Room/SQLite schemas from APK', script: 'room-schema.sh', params: ['apk','outDir?'] },
  { name: 'batch_analyze', description: 'Batch analyze a folder of APKs', script: 'batch-analyze.sh', params: ['apkDir','outDir?'] },
  { name: 'report_html', description: 'Generate HTML report from JSON', script: 'report-html.py', params: ['inputJson','outputHtml'] },
  { name: 'malware_triage', description: 'Score an APK scan JSON', script: 'malware-triage.py', params: ['scanJson'] },
  { name: 'malware_deep', description: 'Deep malware triage for an APK', script: 'malware-deep.py', params: ['apk','json?','html?'] },
  { name: 'manifest_check', description: 'Check manifest and network security config', script: 'manifest-check.py', params: ['apk'] },
  { name: 'lib_detect', description: 'Detect third-party SDKs and vulnerable libs', script: 'lib-detect.py', params: ['apk'] },
  { name: 'secret_scan', description: 'Entropy-based secret scanner', script: 'secret-scan.py', params: ['apk'] },
  { name: 'baseline_diff', description: 'Diff two scan JSONs', script: 'baseline-diff.py', params: ['oldScan','newScan'] },
  { name: 'apk_cache', description: 'Hash-based APK result caching', script: 'apk-cache.py', params: ['apk','command...'] },
  { name: 'native_patch', description: 'Patch bytes/strings in native .so', script: 'native-patch.py', params: ['input','output','--find','--replace'] },
  { name: 'deobfuscate', description: 'Decode obfuscated strings in APK', script: 'deobfuscate.py', params: ['apkOrDir','--out?'] },
  { name: 'rust_decompile', description: 'Rust binary decompilation via rizin', script: 'rust-decompile.sh', params: ['binaryOrApk','outDir?'] },
  { name: 'perf_startup', description: 'Measure cold-start time', script: 'perf-startup.sh', params: ['target','iterations?'] },
  { name: 'perf_memory', description: 'Sample memory usage', script: 'perf-memory.sh', params: ['package','samples?','interval?'] },
  { name: 'perf_cpu', description: 'Sample CPU usage', script: 'perf-cpu.sh', params: ['package','samples?','interval?'] },
  { name: 'perf_anr', description: 'Check for ANR traces', script: 'perf-anr.sh', params: [] },
  { name: 'trace_runtime', description: 'Run unified Frida tracer', script: 'trace-runtime.sh', params: ['package','duration?','outFile?'] },
  { name: 'trace_analyze', description: 'Analyze trace JSONL', script: 'trace-analyze.py', params: ['traceFile','outJson?'] },
  { name: 'repack', description: 'Rebuild, align, sign, install APK', script: 'repack.sh', params: ['decodedDir','outputApk'] },
  { name: 'full_pipeline', description: 'Run full analysis pipeline', script: 'full-pipeline.sh', params: ['apk','outDir?'] },
  { name: 'combine_report', description: 'Combine outputs into HTML dashboard', script: 'combine-report.py', params: ['inputDir','outputHtml'] },
  { name: 'format_identify', description: 'Identify file format from magic bytes', script: 'format-identify.py', params: ['file'] },
  { name: 'ui_mapping', description: 'Map layout XML to activities/fragments', script: 'ui-mapping.py', params: ['apk'] },
  { name: 'version_compare', description: 'Compare two APK versions', script: 'version-compare.sh', params: ['apk1','apk2'] },
  { name: 'symbol_notes', description: 'Save/reapply renamed symbols', script: 'symbol-notes.py', params: ['add|list|apply', '...'] },
  { name: 'api_surface', description: 'Extract API endpoints from APK', script: 'api-surface.py', params: ['apk'] },
  { name: 'findings_report', description: 'Export findings as Markdown/HTML', script: 'findings-report.py', params: ['inputJson','output','format'] },
  { name: 'arch_map', description: 'Generate architecture diagram', script: 'arch-map.py', params: ['apk','output','--method?'] },
  { name: 'regression_test', description: 'Run regression test suite', script: 'regression-test.sh', params: [] },
];

function runTool(name, args) {
  const tool = TOOLS.find(t => t.name === name);
  if (!tool) return { error: 'Unknown tool' };
  const scriptPath = path.join(EXTRAS, tool.script);
  const r = spawnSync(scriptPath, args, { encoding: 'utf8', timeout: 300000, maxBuffer: 10*1024*1024 });
  return { content: [{ type: 'text', text: (r.stdout || '') + (r.stderr ? '\nSTDERR:\n' + r.stderr : '') }], isError: r.status !== 0 };
}

const rl = readline.createInterface({ input: process.stdin, output: process.stdout, terminal: false });

function send(msg) { process.stdout.write(JSON.stringify(msg) + '\n'); }

rl.on('line', (line) => {
  if (!line.trim()) return;
  let msg;
  try { msg = JSON.parse(line); } catch(e) { return; }
  const { id, method, params } = msg;
  if (method === 'initialize') {
    send({ jsonrpc: '2.0', id, result: { protocolVersion: '2024-11-05', capabilities: { tools: {} }, serverInfo: { name: 'rea-extra-mcp', version: '1.0.0' } } });
  } else if (method === 'tools/list') {
    send({ jsonrpc: '2.0', id, result: { tools: TOOLS.map(t => ({ name: t.name, description: t.description, inputSchema: { type: 'object', properties: {}, additionalProperties: true } })) } });
  } else if (method === 'tools/call') {
    const { name, arguments: args } = params;
    const tool = TOOLS.find(t => t.name === name);
    if (!tool) { send({ jsonrpc: '2.0', id, error: { code: -32601, message: 'Unknown tool' } }); return; }
    const argArr = args ? Object.values(args) : [];
    const result = runTool(name, argArr);
    send({ jsonrpc: '2.0', id, result });
  } else if (method === 'notifications/initialized') {
    // no response needed
  } else {
    send({ jsonrpc: '2.0', id, error: { code: -32601, message: 'Method not found' } });
  }
});
