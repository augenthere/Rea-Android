#!/usr/bin/env python3
"""Generate an interactive HTML call graph from Ghidra decompiled output or rizin analysis.
Usage: callgraph.py <decompiled.txt|rizin_output.txt> [output.html]
Parses function calls and generates an interactive SVG/HTML call graph.
"""
import sys, re, os, json

if len(sys.argv) < 2:
    print("Usage: callgraph.py <decompiled.txt> [output.html]")
    sys.exit(1)

path = sys.argv[1]
output = sys.argv[2] if len(sys.argv) > 2 else path.replace('.txt', '_callgraph.html')

with open(path) as f:
    content = f.read()

# ── Parse functions and their calls ──────────────────────────────────────────
# Extract function names
func_pattern = re.compile(r'===== (\S+) @ (\w+) =====')
func_matches = list(func_pattern.finditer(content))

functions = {}  # name -> {addr, calls: set, called_by: set}
func_order = []

for i, m in enumerate(func_matches):
    name = m.group(1)
    addr = m.group(2)
    start = m.end()
    end = func_matches[i+1].start() if i+1 < len(func_matches) else len(content)
    body = content[start:end]
    
    # Find function calls in body (identifier followed by ( )
    calls = set(re.findall(r'\b([a-zA-Z_]\w*)\s*\(', body))
    # Filter out C keywords and common functions
    keywords = {'if', 'while', 'for', 'switch', 'return', 'sizeof', 'typeof',
                'memcpy', 'memset', 'malloc', 'free', 'printf', 'sprintf',
                'strlen', 'strcmp', 'strcpy', 'strcat', 'atoi', 'atol',
                'read', 'write', 'open', 'close', 'fopen', 'fclose'}
    calls = {c for c in calls if c not in keywords and c != name}
    
    functions[name] = {'addr': addr, 'calls': calls, 'called_by': set()}
    func_order.append(name)

# Build reverse edges
for name, info in functions.items():
    for callee in info['calls']:
        if callee in functions:
            functions[callee]['called_by'].add(name)

# ── Identify interesting functions ───────────────────────────────────────────
interesting_keywords = ['crypt', 'encrypt', 'decrypt', 'hash', 'key', 'secret',
                        'password', 'token', 'socket', 'connect', 'send', 'recv',
                        'jni', 'register', 'check', 'verify', 'auth', 'license',
                        'ptrace', 'debug', 'root', 'system', 'exec', 'open', 'read',
                        'write', 'malloc', 'free']

def is_interesting(name):
    return any(kw in name.lower() for kw in interesting_keywords)

# ── Build HTML with D3.js (inline, no CDN) ──────────────────────────────────
# Use a simple force-directed layout with SVG
nodes = []
edges = []
node_set = set()

# Limit to 200 nodes max for performance
interesting_funcs = [f for f in func_order if is_interesting(f)]
other_funcs = [f for f in func_order if not is_interesting(f)]
# Prioritize interesting functions, then fill with others
selected = interesting_funcs[:150] + other_funcs[:50]
selected = selected[:200]
selected_set = set(selected)

for name in selected:
    info = functions[name]
    color = '#f85149' if any(kw in name.lower() for kw in ['crypt', 'encrypt', 'decrypt', 'key', 'secret', 'password', 'token']) else \
            '#d29922' if any(kw in name.lower() for kw in ['socket', 'connect', 'send', 'recv', 'network']) else \
            '#58a6ff' if any(kw in name.lower() for kw in ['jni', 'register', 'check', 'verify', 'auth']) else \
            '#8b949e'
    nodes.append({'id': name, 'addr': info['addr'], 'color': color,
                  'calls': len(info['calls']), 'called_by': len(info['called_by']),
                  'interesting': is_interesting(name)})

for name in selected:
    for callee in functions[name]['calls']:
        if callee in selected_set:
            edges.append({'source': name, 'target': callee})

# ── Generate HTML ────────────────────────────────────────────────────────────
nodes_json = json.dumps(nodes)
edges_json = json.dumps(edges)

html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Call Graph</title>
<style>
  body {{ margin: 0; background: #0d1117; color: #c9d1d9; font-family: sans-serif; overflow: hidden; }}
  #graph {{ width: 100vw; height: 100vh; }}
  .node {{ cursor: pointer; }}
  .node text {{ font-size: 10px; fill: #c9d1d9; pointer-events: none; }}
  .link {{ stroke: #30363d; stroke-opacity: 0.6; }}
  .tooltip {{ position: absolute; background: #161b22; border: 1px solid #30363d; border-radius: 6px; padding: 8px; font-size: 12px; pointer-events: none; display: none; max-width: 300px; }}
  #controls {{ position: absolute; top: 10px; left: 10px; background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 10px; z-index: 10; }}
  #controls button {{ background: #21262d; color: #c9d1d9; border: 1px solid #30363d; border-radius: 4px; padding: 5px 10px; margin: 2px; cursor: pointer; }}
  #controls button:hover {{ background: #30363d; }}
  #info {{ position: absolute; bottom: 10px; left: 10px; background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 10px; font-size: 12px; z-index: 10; }}
  h3 {{ margin: 0 0 8px; color: #58a6ff; }}
</style>
</head>
<body>
<div id="controls">
  <h3>Call Graph ({len(nodes)} nodes, {len(edges)} edges)</h3>
  <button onclick="zoom(1.2)">Zoom In</button>
  <button onclick="zoom(0.8)">Zoom Out</button>
  <button onclick="resetView()">Reset</button>
  <button onclick="toggleLabels()">Labels</button>
  <br>
  <input type="text" id="search" placeholder="Search functions..." style="margin-top:5px; width:180px; padding:4px; background:#0d1117; color:#c9d1d9; border:1px solid #30363d; border-radius:4px;">
</div>
<div id="info">Click a node for details</div>
<div class="tooltip" id="tooltip"></div>
<svg id="graph"></svg>

<script>
const nodes = {nodes_json};
const edges = {edges_json};

const svg = document.getElementById('graph');
const width = window.innerWidth;
const height = window.innerHeight;
svg.setAttribute('width', width);
svg.setAttribute('height', height);

// Simple force-directed layout
const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');
svg.appendChild(g);

// State
let scale = 1, tx = 0, ty = 0;
let showLabels = true;

// Position nodes in a circle initially
nodes.forEach((n, i) => {{
  const angle = (i / nodes.length) * Math.PI * 2;
  const r = Math.min(width, height) * 0.35;
  n.x = width/2 + r * Math.cos(angle);
  n.y = height/2 + r * Math.sin(angle);
  n.vx = 0; n.vy = 0;
}});

// Force simulation (simple)
function simulate() {{
  // Repulsion
  for (let i = 0; i < nodes.length; i++) {{
    for (let j = i+1; j < nodes.length; j++) {{
      const dx = nodes[j].x - nodes[i].x;
      const dy = nodes[j].y - nodes[i].y;
      const dist = Math.sqrt(dx*dx + dy*dy) || 1;
      const force = 5000 / (dist * dist);
      nodes[i].vx -= force * dx / dist;
      nodes[i].vy -= force * dy / dist;
      nodes[j].vx += force * dx / dist;
      nodes[j].vy += force * dy / dist;
    }}
  }}
  // Attraction (edges)
  const nodeMap = {{}};
  nodes.forEach(n => nodeMap[n.id] = n);
  edges.forEach(e => {{
    const s = nodeMap[e.source], t = nodeMap[e.target];
    if (!s || !t) return;
    const dx = t.x - s.x, dy = t.y - s.y;
    const dist = Math.sqrt(dx*dx + dy*dy) || 1;
    const force = (dist - 80) * 0.01;
    s.vx += force * dx / dist;
    s.vy += force * dy / dist;
    t.vx -= force * dx / dist;
    t.vy -= force * dy / dist;
  }});
  // Center gravity
  nodes.forEach(n => {{
    n.vx += (width/2 - n.x) * 0.001;
    n.vy += (height/2 - n.y) * 0.001;
    n.x += n.vx; n.y += n.vy;
    n.vx *= 0.9; n.vy *= 0.9;
  }});
}}

// Run simulation
for (let i = 0; i < 200; i++) simulate();

// Render
function render() {{
  g.innerHTML = '';
  // Edges
  edges.forEach(e => {{
    const s = nodes.find(n => n.id === e.source);
    const t = nodes.find(n => n.id === e.target);
    if (!s || !t) return;
    const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
    line.setAttribute('x1', s.x); line.setAttribute('y1', s.y);
    line.setAttribute('x2', t.x); line.setAttribute('y2', t.y);
    line.setAttribute('class', 'link');
    g.appendChild(line);
  }});
  // Nodes
  nodes.forEach(n => {{
    const circle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
    circle.setAttribute('cx', n.x); circle.setAttribute('cy', n.y);
    circle.setAttribute('r', Math.max(4, Math.min(12, 4 + n.calls * 0.5)));
    circle.setAttribute('fill', n.color);
    circle.setAttribute('class', 'node');
    circle.setAttribute('data-id', n.id);
    circle.addEventListener('click', () => showInfo(n));
    circle.addEventListener('mouseover', (e) => showTooltip(e, n));
    circle.addEventListener('mouseout', hideTooltip);
    g.appendChild(circle);
    if (showLabels) {{
      const text = document.createElementNS('http://www.w3.org/2000/svg', 'text');
      text.setAttribute('x', n.x + 8); text.setAttribute('y', n.y + 4);
      text.textContent = n.id.length > 20 ? n.id.substring(0,20)+'...' : n.id;
      g.appendChild(text);
    }}
  }});
}}

function showInfo(n) {{
  document.getElementById('info').innerHTML = 
    '<b>' + n.id + '</b><br>Addr: ' + n.addr + '<br>Calls: ' + n.calls + '<br>Called by: ' + n.called_by;
}}

function showTooltip(e, n) {{
  const t = document.getElementById('tooltip');
  t.innerHTML = n.id + '<br>Calls: ' + n.calls + ' | Called by: ' + n.called_by;
  t.style.left = (e.pageX + 10) + 'px';
  t.style.top = (e.pageY + 10) + 'px';
  t.style.display = 'block';
}}

function hideTooltip() {{
  document.getElementById('tooltip').style.display = 'none';
}}

function zoom(factor) {{
  scale *= factor;
  g.setAttribute('transform', 'translate(' + tx + ',' + ty + ') scale(' + scale + ')');
}}

function resetView() {{
  scale = 1; tx = 0; ty = 0;
  g.setAttribute('transform', '');
}}

function toggleLabels() {{
  showLabels = !showLabels;
  render();
}}

// Drag
let dragging = false, lastX, lastY;
svg.addEventListener('mousedown', (e) => {{ dragging = true; lastX = e.clientX; lastY = e.clientY; }});
svg.addEventListener('mousemove', (e) => {{
  if (!dragging) return;
  tx += e.clientX - lastX; ty += e.clientY - lastY;
  lastX = e.clientX; lastY = e.clientY;
  g.setAttribute('transform', 'translate(' + tx + ',' + ty + ') scale(' + scale + ')');
}});
svg.addEventListener('mouseup', () => dragging = false);

// Search
document.getElementById('search').addEventListener('input', (e) => {{
  const q = e.target.value.toLowerCase();
  nodes.forEach(n => {{
    const circle = svg.querySelector('circle[data-id="' + n.id + '"]');
    if (circle) circle.setAttribute('opacity', q && !n.id.toLowerCase().includes(q) ? 0.2 : 1);
  }});
}});

render();
</script>
</body>
</html>"""

with open(output, 'w') as f:
    f.write(html_doc)
print(f"Call graph: {output}")
print(f"Nodes: {len(nodes)}, Edges: {len(edges)}")
print(f"Interesting functions: {sum(1 for n in nodes if n['interesting'])}")
