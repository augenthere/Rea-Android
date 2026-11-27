#!/usr/bin/env python3
"""Interactive TUI for browsing REA analysis results.
Usage: python3 rea-tui.py [analysis_dir]
Keys: ↑↓ navigate, Enter select, q quit, Tab switch panels
"""
import curses, os, sys, json, glob

DIR = sys.argv[1] if len(sys.argv) > 1 else "."

def load_findings(d):
    findings = []
    for root,_,files in os.walk(d):
        for f in files:
            if f.endswith('.json'):
                try:
                    data = json.load(open(os.path.join(root,f)))
                    if 'findings' in data:
                        for finding in data['findings']:
                            finding['_source'] = f
                            findings.append(finding)
                except Exception:
                    pass
    return findings

def load_decompiled(d):
    files = []
    for root,_,fs in os.walk(d):
        for f in fs:
            if f.endswith('_decompiled.txt') or f.endswith('.txt'):
                path = os.path.join(root, f)
                files.append((f, path))
    return files

def main(stdscr):
    curses.curs_set(0)
    curses.start_color()
    curses.init_pair(1, curses.COLOR_CYAN, curses.COLOR_BLACK)
    curses.init_pair(2, curses.COLOR_RED, curses.COLOR_BLACK)
    curses.init_pair(3, curses.COLOR_YELLOW, curses.COLOR_BLACK)
    curses.init_pair(4, curses.COLOR_GREEN, curses.COLOR_BLACK)
    curses.init_pair(5, curses.COLOR_WHITE, curses.COLOR_BLACK)
    
    findings = load_findings(DIR)
    decompiled = load_decompiled(DIR)
    
    # Panels: 0 = findings, 1 = decompiled files, 2 = file viewer
    panel = 0
    sel = 0
    scroll = 0
    view_file = None
    view_lines = []
    view_scroll = 0
    
    while True:
        stdscr.clear()
        h, w = stdscr.getmaxyx()
        
        # Header
        stdscr.attron(curses.color_pair(1) | curses.A_BOLD)
        stdscr.addstr(0, 0, f" REA TUI — {DIR}  |  Tab: switch panel  q: quit  ↑↓: navigate")
        stdscr.attroff(curses.color_pair(1) | curses.A_BOLD)
        
        if panel == 0:
            # Findings panel
            stdscr.addstr(2, 0, f" Findings ({len(findings)}):", curses.A_BOLD)
            visible = h - 5
            for i in range(visible):
                idx = scroll + i
                if idx >= len(findings):
                    break
                f = findings[idx]
                prio = f.get('priority', 4)
                color = {1: 2, 2: 3, 3: 4, 4: 5}.get(prio, 5)
                text = f"[{f.get('category','?')}] {f.get('finding', f.get('description','?'))}"[:w-4]
                if idx == sel:
                    stdscr.attron(curses.A_REVERSE)
                stdscr.addstr(3 + i, 2, text, curses.color_pair(color))
                if idx == sel:
                    stdscr.attroff(curses.A_REVERSE)
            # Detail panel
            if sel < len(findings):
                f = findings[sel]
                detail = f.get('detail', '') or f.get('code', '') or ''
                stdscr.addstr(h-4, 0, f" Detail: {detail[:w-10]}", curses.color_pair(5))
                stdscr.addstr(h-3, 0, f" Source: {f.get('_source','?')}", curses.color_pair(5))
        
        elif panel == 1:
            # Decompiled files panel
            stdscr.addstr(2, 0, f" Decompiled files ({len(decompiled)}):", curses.A_BOLD)
            visible = h - 5
            for i in range(visible):
                idx = scroll + i
                if idx >= len(decompiled):
                    break
                name, path = decompiled[idx]
                size = os.path.getsize(path) // 1024
                text = f"{name} ({size} KB)"
                if idx == sel:
                    stdscr.attron(curses.A_REVERSE)
                stdscr.addstr(3 + i, 2, text[:w-4])
                if idx == sel:
                    stdscr.attroff(curses.A_REVERSE)
            if sel < len(decompiled):
                name, path = decompiled[sel]
                stdscr.addstr(h-3, 0, f" Press Enter to view: {name}", curses.color_pair(1))
        
        elif panel == 2 and view_file:
            # File viewer panel
            stdscr.addstr(2, 0, f" Viewing: {view_file} (lines {view_scroll+1}-{view_scroll+h-5})", curses.A_BOLD)
            visible = h - 5
            for i in range(visible):
                idx = view_scroll + i
                if idx >= len(view_lines):
                    break
                line = view_lines[idx][:w-2]
                stdscr.addstr(3 + i, 2, line)
            stdscr.addstr(h-3, 0, f" q: back  ↑↓: scroll  (line {view_scroll+1}/{len(view_lines)})", curses.color_pair(5))
        
        # Status bar
        panel_name = ['Findings', 'Files', 'Viewer'][panel]
        stdscr.addstr(h-1, 0, f" Panel: {panel_name} | Items: {len(findings) if panel==0 else len(decompiled) if panel==1 else len(view_lines)}", curses.color_pair(1))
        
        stdscr.refresh()
        
        key = stdscr.getch()
        if key == ord('q'):
            if panel == 2:
                panel = 1
                view_file = None
            else:
                break
        elif key == 9:  # Tab
            panel = (panel + 1) % 3
            if panel == 2 and view_file is None:
                panel = 0
            sel = 0
            scroll = 0
        elif key == curses.KEY_UP:
            if panel == 2:
                view_scroll = max(0, view_scroll - 1)
            else:
                sel = max(0, sel - 1)
                if sel < scroll:
                    scroll = sel
        elif key == curses.KEY_DOWN:
            max_items = len(findings) if panel == 0 else len(decompiled)
            if panel == 2:
                view_scroll = min(len(view_lines) - 1, view_scroll + 1)
            else:
                sel = min(max_items - 1, sel + 1)
                if sel >= scroll + (h - 5):
                    scroll = sel - (h - 6)
        elif key == 10:  # Enter
            if panel == 1 and sel < len(decompiled):
                name, path = decompiled[sel]
                view_file = name
                with open(path) as f:
                    view_lines = f.readlines()
                view_scroll = 0
                panel = 2
            elif panel == 0 and sel < len(findings):
                # Show finding detail
                f = findings[sel]
                detail = f.get('detail', '') or f.get('code', '')
                # Just show in status bar (already shown)
                pass

if __name__ == '__main__':
    curses.wrapper(main)
