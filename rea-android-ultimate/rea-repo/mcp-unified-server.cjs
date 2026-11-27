#!/usr/bin/env node
// Unified MCP server: proxies rea (154 tools) + rea-extra (36 tools) through one endpoint
const { spawn } = require('child_process');
const readline = require('readline');
const path = require('path');

const ROOT = path.resolve(__dirname);
const REA_CMD = ['node', path.join(ROOT, 'scripts', 'rea.mjs'), 'mcp'];
const EXTRA_CMD = ['node', path.join(ROOT, 'mcp-extra-server.cjs')];

function spawnBackend(cmd, name) {
  const proc = spawn(cmd[0], cmd.slice(1), { stdio: ['pipe', 'pipe', 'pipe'], cwd: ROOT });
  const rl = readline.createInterface({ input: proc.stdout, terminal: false });
  const pending = new Map();
  rl.on('line', (line) => {
    if (!line.trim()) return;
    let msg;
    try { msg = JSON.parse(line); } catch (e) { return; }
    if (msg.id !== undefined && pending.has(msg.id)) {
      const { resolve } = pending.get(msg.id);
      pending.delete(msg.id);
      resolve(msg);
    }
  });
  proc.stderr.on('data', (d) => { /* ignore */ });
  return { name, proc, pending, nextId: 1 };
}

const rea = spawnBackend(REA_CMD, 'rea');
const extra = spawnBackend(EXTRA_CMD, 'extra');

function callBackend(backend, method, params) {
  return new Promise((resolve, reject) => {
    const id = backend.nextId++;
    backend.pending.set(id, { resolve, reject });
    const msg = { jsonrpc: '2.0', id, method, params };
    backend.proc.stdin.write(JSON.stringify(msg) + '\n');
    setTimeout(() => {
      if (backend.pending.has(id)) {
        backend.pending.delete(id);
        reject(new Error('timeout'));
      }
    }, 60000);
  });
}

// Initialize both backends
let reaTools = [];
let extraTools = [];
let initialized = false;

async function initBackends() {
  await callBackend(rea, 'initialize', { protocolVersion: '2024-11-05', capabilities: {}, clientInfo: { name: 'unified', version: '1.0' } });
  // send initialized notification (no response expected)
  rea.proc.stdin.write(JSON.stringify({ jsonrpc: '2.0', method: 'notifications/initialized', params: {} }) + '\n');
  await callBackend(extra, 'initialize', { protocolVersion: '2024-11-05', capabilities: {}, clientInfo: { name: 'unified', version: '1.0' } });
  extra.proc.stdin.write(JSON.stringify({ jsonrpc: '2.0', method: 'notifications/initialized', params: {} }) + '\n');
  const reaRes = await callBackend(rea, 'tools/list', {});
  const extraRes = await callBackend(extra, 'tools/list', {});
  reaTools = reaRes.result?.tools || [];
  extraTools = extraRes.result?.tools || [];
  initialized = true;
}

const rl = readline.createInterface({ input: process.stdin, terminal: false });
rl.on('line', async (line) => {
  if (!line.trim()) return;
  let msg;
  try { msg = JSON.parse(line); } catch (e) { return; }
  const { id, method, params } = msg;
  if (method === 'initialize') {
    await initBackends();
    process.stdout.write(JSON.stringify({ jsonrpc: '2.0', id, result: { protocolVersion: '2024-11-05', capabilities: { tools: {} }, serverInfo: { name: 'rea-unified-mcp', version: '1.0.0' } } }) + '\n');
  } else if (method === 'tools/list') {
    if (!initialized) await initBackends();
    const allTools = [...reaTools, ...extraTools];
    process.stdout.write(JSON.stringify({ jsonrpc: '2.0', id, result: { tools: allTools } }) + '\n');
  } else if (method === 'tools/call') {
    if (!initialized) await initBackends();
    const { name } = params;
    const isExtra = extraTools.some(t => t.name === name);
    const backend = isExtra ? extra : rea;
    try {
      const res = await callBackend(backend, 'tools/call', params);
      process.stdout.write(JSON.stringify({ jsonrpc: '2.0', id, result: res.result }) + '\n');
    } catch (e) {
      process.stdout.write(JSON.stringify({ jsonrpc: '2.0', id, error: { code: -32000, message: String(e) } }) + '\n');
    }
  } else if (method === 'notifications/initialized') {
    // no response
  } else {
    process.stdout.write(JSON.stringify({ jsonrpc: '2.0', id, error: { code: -32601, message: 'Method not found' } }) + '\n');
  }
});

process.on('SIGTERM', () => { rea.proc.kill(); extra.proc.kill(); process.exit(0); });
process.on('SIGINT', () => { rea.proc.kill(); extra.proc.kill(); process.exit(0); });
