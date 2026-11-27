const http = require('http');
const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');

const PORT = process.env.PORT || 8080;
const ROOT = path.resolve(__dirname, '..');
const REPO = path.join(ROOT, 'rea-repo');
const TOOLS = path.join(ROOT, '.harness');
const TMP = process.env.REA_TMP || require('os').tmpdir();

const ENV = {
  ...process.env,
  PATH: path.join(TOOLS,'bin') + ':' + (process.env.PATH||''),
  LD_LIBRARY_PATH: path.join(TOOLS,'lib') + ':/data/local/tmp/androidharness/com.androidharness.app/linux/lib',
  JAVA_HOME: path.join(TOOLS,'lib','jvm','java-21-openjdk'),
  REA_APKTOOL_JAR: path.join(TOOLS,'apktool.jar'),
  REA_JADX_HOME: path.join(TOOLS,'jadx'),
  HOME: path.join(TMP,'home'),
  TMPDIR: path.join(TMP,'tmp'),
};

// Privileged tools that require Shizuku
const PRIVILEGED = new Set(['./rea-scan','./rea-secrets','./rea-hardening','./rea-native','node extras/scripts/full-pipeline.sh','node extras/scripts/trace-runtime.sh','node extras/scripts/memory-dump.sh','node extras/scripts/network-capture.sh','node extras/scripts/sqlite-extract.sh','node extras/scripts/prefs-extract.sh','node extras/scripts/room-schema.sh','node extras/scripts/perf-startup.sh','node extras/scripts/perf-memory.sh','node extras/scripts/perf-cpu.sh','node extras/scripts/perf-anr.sh']);

function hasShizuku() {
  try {
    const r = spawnSync('/data/local/tmp/androidharness-scratch/rish', ['-c','id'], { encoding:'utf8', timeout:5000, env:{...ENV, RISH_APPLICATION_ID:'com.androidharness.app', MANAGER_APPLICATION_ID:'moe.shizuku.privileged.api'}, stdio:['ignore','pipe','pipe'] });
    const out = (r.stdout||'') + (r.stderr||'');
    return /uid=2000/.test(out);
  } catch(e) { return false; }
}

let currentMode = hasShizuku() ? 'shizuku' : 'static';

function runTool(cmd, args) {
  const key = cmd + ' ' + (args||[]).join(' ');
  const isPriv = PRIVILEGED.has(cmd) || [...PRIVILEGED].some(p => key.startsWith(p));
  if (currentMode === 'static' && isPriv) {
    return { code: 1, stdout: '', stderr: 'This tool requires Shizuku. Switch to shizuku mode or start Shizuku service.' };
  }
  try {
    const r = spawnSync(cmd, args || [], { cwd: REPO, encoding: 'utf8', timeout: 300000, maxBuffer: 10*1024*1024, env: ENV });
    return { code: r.status, stdout: r.stdout || '', stderr: r.stderr || '' };
  } catch (e) {
    return { code: -1, stdout: '', stderr: String(e) };
  }
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url, `http://localhost:${PORT}`);
  if (url.pathname === '/api/mode' && req.method === 'GET') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ mode: currentMode, shizuku_available: hasShizuku() }));
    return;
  }
  if (url.pathname === '/api/mode' && req.method === 'POST') {
    let body = '';
    req.on('data', d => body += d);
    req.on('end', () => {
      try {
        const { mode } = JSON.parse(body);
        if (mode === 'shizuku' || mode === 'static') {
          if (mode === 'shizuku' && !hasShizuku()) {
            res.writeHead(400, { 'Content-Type': 'application/json' });
            res.end(JSON.stringify({ error: 'Shizuku not available' }));
            return;
          }
          currentMode = mode;
          res.writeHead(200, { 'Content-Type': 'application/json' });
          res.end(JSON.stringify({ mode: currentMode }));
        } else {
          res.writeHead(400, { 'Content-Type': 'application/json' });
          res.end(JSON.stringify({ error: 'Invalid mode' }));
        }
      } catch (e) {
        res.writeHead(400, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ error: String(e) }));
      }
    });
    return;
  }
  if (url.pathname === '/api/run' && req.method === 'POST') {
    let body = '';
    req.on('data', d => body += d);
    req.on('end', () => {
      try {
        const { tool, args } = JSON.parse(body);
        const result = runTool(tool, args || []);
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify(result));
      } catch (e) {
        res.writeHead(400, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ error: String(e) }));
      }
    });
    return;
  }
  let filePath = path.join(__dirname, 'public', url.pathname === '/' ? 'index.html' : url.pathname);
  if (!fs.existsSync(filePath)) {
    res.writeHead(404); res.end('Not found'); return;
  }
  const ext = path.extname(filePath);
  const mime = { '.html':'text/html', '.js':'application/javascript', '.css':'text/css', '.json':'application/json' }[ext] || 'text/plain';
  res.writeHead(200, { 'Content-Type': mime });
  res.end(fs.readFileSync(filePath));
});

server.listen(PORT, () => {
  console.log(`REA Workbench running at http://localhost:${PORT} (mode: ${currentMode})`);
});
