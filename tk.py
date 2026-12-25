#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tutorial-kit —— 把一份 app.json 变成「教程长图 + 竖版视频 + 静态站」。

    tk doctor                 环境自检
    tk init demo              生成示例数据
    tk screens app.json       只渲染界面图
    tk guide   app.json       长图
    tk video   app.json       视频（TTS + ffmpeg）
    tk site    app.json       静态站
    tk deploy  out/site --project xxx
    tk all     app.json       全流程（screens→guide→video→site）

设计原则：确定性全在代码里，判断留给模型。数据只描述「说什么」，不描述「怎么画」。
"""
import argparse
import hashlib, json, os, re, shutil, subprocess, sys, tempfile, glob, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TPL = ROOT / "templates"

# ─────────────────────────── 图标 / 国旗 ───────────────────────────
ICONS = {
 'scan': '<path d="M3 8V5.5A2.5 2.5 0 0 1 5.5 3H8M16 3h2.5A2.5 2.5 0 0 1 21 5.5V8M21 16v2.5a2.5 2.5 0 0 1-2.5 2.5H16M8 21H5.5A2.5 2.5 0 0 1 3 18.5V16"/>',
 'plus': '<path d="M12 5v14M5 12h14"/>',
 'rocket': '<path d="M12 2.5c2.6 2.4 3.8 5.6 3.8 8.8L12 15l-3.8-3.7C8.2 8.1 9.4 4.9 12 2.5z"/><path d="M8.2 11.3 5 12.6l1.7 3.1M15.8 11.3 19 12.6l-1.7 3.1"/><circle cx="12" cy="8.6" r="1.3"/><path d="M10.2 15.5 12 20l1.8-4.5"/>',
 'compass': '<circle cx="12" cy="12" r="9"/><path d="M15.6 8.4l-2.2 5.4-5.4 2.2 2.2-5.4z"/>',
 'timer': '<circle cx="12" cy="13.5" r="8"/><path d="M12 9.5v4l2.4 2M9.5 2.5h5"/>',
 'pin': '<path d="M12 21.5s7-6.4 7-11.5a7 7 0 1 0-14 0c0 5.1 7 11.5 7 11.5z"/><circle cx="12" cy="9.8" r="2.4"/>',
 'reload': '<path d="M20.5 12a8.5 8.5 0 1 1-2.6-6.1"/><path d="M20.5 3.5V9h-5.5"/>',
 'more': '<circle cx="5.5" cy="12" r="1.4" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.4" fill="currentColor" stroke="none"/><circle cx="18.5" cy="12" r="1.4" fill="currentColor" stroke="none"/>',
 'home': '<path d="M3.5 10.2 12 3.2l8.5 7v9.3a1.5 1.5 0 0 1-1.5 1.5h-4.6v-6.4H9.6V21H5a1.5 1.5 0 0 1-1.5-1.5z"/>',
 'folder': '<path d="M3.2 7.2a2 2 0 0 1 2-2h3.6l2 2h7.9a2 2 0 0 1 2 2v8.6a2 2 0 0 1-2 2H5.2a2 2 0 0 1-2-2z"/>',
 'wave': '<path d="M2 12.5h3.2l2.3-6 3.4 12 2.8-8.5 1.8 4h6.5"/>',
 'gear': '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.6 1.65 1.65 0 0 0 10 3.09V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9v.09a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>',
 'globe': '<circle cx="12" cy="12" r="9"/><path d="M3.2 12h17.6M12 3c2.6 2.6 3.9 5.7 3.9 9s-1.3 6.4-3.9 9c-2.6-2.6-3.9-5.7-3.9-9S9.4 5.6 12 3z"/>',
 'chev': '<path d="M9 5.5 15.5 12 9 18.5"/>',
 'chevdown': '<path d="M5.5 9 12 15.5 18.5 9"/>',
 'clock': '<circle cx="12" cy="12" r="9"/><path d="M12 7.5V12l3 1.8"/>',
 'cloud': '<path d="M7 18.5a4.5 4.5 0 0 1-.4-9A6 6 0 0 1 18 9.6a4.2 4.2 0 0 1 .4 8.9z"/>',
 'check': '<path d="M5 12.5 10 17.5 19.5 7"/>',
 'star': '<path d="M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.9-5.2-2.8-5.2 2.8 1-5.9L3.5 9.7l5.9-.8z"/>',
 'speed': '<path d="M4 18a9 9 0 1 1 16 0"/><path d="M12 14l4-4"/>',
 'mail': '<rect x="2.5" y="5" width="19" height="14" rx="2.5"/><path d="M3 7l9 6 9-6"/>',
 'key': '<circle cx="8" cy="15" r="4.2"/><path d="M11 12 20 3M17.5 5.5 20 8M15 8l2.5 2.5"/>',
 'phone': '<rect x="6.5" y="2.5" width="11" height="19" rx="2.8"/><path d="M10.5 19.2h3"/>',
}
FLAGS = {
 'hk': '<rect width="40" height="40" fill="#DE2910"/><g fill="#fff"><ellipse cx="20" cy="13.4" rx="3.1" ry="5.4"/><ellipse cx="20" cy="13.4" rx="3.1" ry="5.4" transform="rotate(72 20 20)"/><ellipse cx="20" cy="13.4" rx="3.1" ry="5.4" transform="rotate(144 20 20)"/><ellipse cx="20" cy="13.4" rx="3.1" ry="5.4" transform="rotate(216 20 20)"/><ellipse cx="20" cy="13.4" rx="3.1" ry="5.4" transform="rotate(288 20 20)"/></g>',
 'uk': '<rect width="40" height="40" fill="#0A17A7"/><path d="M0 0 40 40M40 0 0 40" stroke="#fff" stroke-width="8"/><path d="M0 0 40 40M40 0 0 40" stroke="#E00" stroke-width="3.4"/><path d="M20 0v40M0 20h40" stroke="#fff" stroke-width="12"/><path d="M20 0v40M0 20h40" stroke="#E00" stroke-width="6.6"/>',
 'jp': '<rect width="40" height="40" fill="#fff"/><circle cx="20" cy="20" r="9" fill="#BC002D"/>',
 'sg': '<rect width="40" height="40" fill="#fff"/><rect width="40" height="20" fill="#ED2939"/><circle cx="12" cy="10" r="6.2" fill="#fff"/><circle cx="14.6" cy="10" r="5.2" fill="#ED2939"/>',
 'us': '<rect width="40" height="40" fill="#fff"/><g fill="#B22234"><rect width="40" height="3.1"/><rect y="6.2" width="40" height="3.1"/><rect y="12.4" width="40" height="3.1"/><rect y="18.6" width="40" height="3.1"/><rect y="24.8" width="40" height="3.1"/><rect y="31" width="40" height="3.1"/><rect y="37.2" width="40" height="3.1"/></g><rect width="17" height="15.5" fill="#3C3B6E"/>',
 'kr': '<rect width="40" height="40" fill="#fff"/><circle cx="20" cy="20" r="9" fill="#CD2E3A"/><path d="M11 20a9 9 0 0 0 18 0 4.5 4.5 0 0 0-9 0 4.5 4.5 0 0 1-9 0z" fill="#0047A0"/>',
 'de': '<rect width="40" height="40" fill="#000"/><rect y="13.3" width="40" height="13.3" fill="#DD0000"/><rect y="26.6" width="40" height="13.4" fill="#FFCE00"/>',
}
BRAND = '#007AFF'

def ic(name, s=26, c=BRAND, sw=1.7):
    body = ICONS.get(name)
    if not body: return ''
    return (f'<svg width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="{c}" '
            f'stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{body}</svg>')

def info_icon(s=21):
    return (f'<svg width="{s}" height="{s}" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10.5" fill="none" '
            f'stroke="{BRAND}" stroke-width="1.5"/><text x="12" y="16.6" font-size="12.6" fill="{BRAND}" '
            f'text-anchor="middle" font-family="Georgia,serif" font-style="italic">i</text></svg>')

def flag_box(k, s=27):
    body = FLAGS.get(k)
    if not body: return ''
    return f'<span class="flag" style="width:{s}px;height:{s}px"><svg viewBox="0 0 40 40">{body}</svg></span>'

# ─────────────────────────── 屏幕构建 ───────────────────────────
def statusbar(c='#fff'):
    return f'''<div class="sb"><span class="tm">9:41</span>
<span class="rt"><svg width="17" height="11" viewBox="0 0 17 11"><g fill="{c}"><rect x="0" y="7" width="3" height="4" rx="1"/><rect x="4.4" y="5.2" width="3" height="5.8" rx="1"/><rect x="8.8" y="3" width="3" height="8" rx="1"/><rect x="13.2" y="0" width="3" height="11" rx="1"/></g></svg>
<svg width="16" height="11" viewBox="0 0 16 11" fill="none" stroke="{c}" stroke-width="1.5" stroke-linecap="round"><path d="M1 3.6a10 10 0 0 1 14 0M3.6 6.3a6.4 6.4 0 0 1 8.8 0M6.2 9a2.8 2.8 0 0 1 3.6 0"/></svg>
<svg width="24" height="11" viewBox="0 0 24 11"><rect x="0.6" y="0.6" width="19.5" height="9.8" rx="2.8" fill="none" stroke="{c}" stroke-opacity=".4" stroke-width="1.1"/><rect x="2.2" y="2.2" width="14.5" height="6.6" rx="1.8" fill="{c}"/><path d="M21.6 3.8v3.4c.9-.3 1.4-.9 1.4-1.7s-.5-1.4-1.4-1.7z" fill="{c}" fill-opacity=".45"/></svg></span></div>'''

def win_titlebar(name=''):
    mn = '<svg viewBox="0 0 12 12"><path d="M2 8.5h8"/></svg>'
    mx = '<svg viewBox="0 0 12 12"><rect x="2" y="2" width="8" height="8" rx="0.5"/></svg>'
    cl = '<svg viewBox="0 0 12 12"><path d="M2.5 2.5l7 7M9.5 2.5l-7 7"/></svg>'
    return (f'<div class="sb"><div class="tbl"><span class="lg">{ic("shield",11,"#fff",2.2)}</span>'
            f'<span class="tt">{name}</span></div>'
            f'<div class="rt"><span class="wb">{mn}</span><span class="wb">{mx}</span><span class="wb x">{cl}</span></div></div>')

def nav_bar(spec, theme='ios', appname=''):
    if spec.get('bare'):
        return f'<div class="nav bare">{statusbar("#1C1B1F" if theme == "android" else "#fff")}</div>'
    if theme == 'web':
        title = spec.get('title') or appname
        url = spec.get('url', '')
        back = '<svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg>'
        fwd = '<svg viewBox="0 0 24 24"><path d="M9 5l7 7-7 7"/></svg>'
        rel = '<svg viewBox="0 0 24 24"><path d="M20 11a8 8 0 1 0-2.3 6.3"/><path d="M20 5v6h-6"/></svg>'
        lock = ('<svg class="lock" viewBox="0 0 12 14" fill="none" stroke="#5F6368" stroke-width="1.3">'
                '<rect x="1.4" y="6" width="9.2" height="6.6" rx="1.4"/><path d="M3.6 6V4.2a2.4 2.4 0 0 1 4.8 0V6"/></svg>')
        star = '<svg class="star" viewBox="0 0 24 24"><path d="M12 3.6l2.6 5.3 5.9.8-4.3 4.1 1 5.8-5.2-2.8-5.2 2.8 1-5.8L3.5 9.7l5.9-.8z"/></svg>'
        plus = '<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>'
        close = '<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg>'
        return (f'<div class="nav"><div class="tabs">'
                f'<div class="tab"><span class="fav" style="background:#1a73e8;color:#fff;font-size:10px;'
                f'display:flex;align-items:center;justify-content:center;font-weight:700">G</span>'
                f'<span class="tt">{title}</span><span class="cls">{close}</span></div>'
                f'<div class="tabnew">{plus}</div></div>'
                f'<div class="nb"><div class="nbtns"><span class="nb1">{back}</span><span class="nb1">{fwd}</span>'
                f'<span class="nb1">{rel}</span></div>'
                f'<div class="omni">{lock}<span class="url">{url}</span>{star}</div>'
                f'<div class="righticons"><span class="nb2">⬒</span><span class="avatar">H</span></div></div></div>')

    if theme == 'win':
        title = spec.get('title', ''); left = spec.get('left'); right = spec.get('right')
        lh = ic('chev', 18, '#4B4B52', 2) if left == 'back' else (ic(left, 18, '#4B4B52', 1.9) if left else '')
        rh = ''
        if isinstance(right, dict) and right.get('text'): rh = f'<span>{right["text"]}</span>'
        elif right == 'plus': rh = ic('plus', 19, '#4B4B52', 2)
        elif right: rh = ic(right, 19, '#4B4B52', 1.9)
        return (f'<div class="nav">{win_titlebar(appname)}<div class="nb"><div class="nlw">{lh}</div>'
                f'<div class="nt">{title}</div><div class="nrw">{rh}</div></div></div>')
    title = spec.get('title', '')
    left = spec.get('left')
    right = spec.get('right')
    lh = ''
    if left == 'back': lh = ic('chev', 24, '#fff', 2.2)
    elif left: lh = ic(left, 25, '#fff', 1.9)
    rh = ''
    if isinstance(right, dict) and right.get('text'):
        rh = f'<span style="font-size:17px;font-weight:600;color:#fff">{right["text"]}</span>'
    elif right == 'plus': rh = ic('plus', 26, '#fff', 2)
    elif right: rh = ic(right, 25, '#fff', 1.9)
    return f'<div class="nav">{statusbar()}<div class="nb"><div class="nlw">{lh}</div><div class="nt">{title}</div><div class="nrw">{rh}</div></div></div>'

def tab_bar(active=0, items=None, theme='ios'):
    items = items or [('home','首页'),('folder','配置'),('wave','数据'),('gear','设置')]
    out = []
    for i, (icn, label) in enumerate(items):
        c = BRAND if i == active else '#8A8A8E'
        sz = 20 if theme == 'win' else 25
        cls = 'tb on' if (theme == 'win' and i == active) else 'tb'
        out.append(f'<div class="{cls}">{ic(icn, sz, c)}<span style="color:{c}">{label}</span></div>')
    return '<div class="tabbar">' + "".join(out) + '</div>'

def row_html(r):
    h = r.get('h', 52)
    icon = f'<span class="ri">{ic(r["icon"], 25, r.get("iconColor", BRAND))}</span>' if r.get('icon') else '<span class="ri"></span>'
    label = f'<span class="rl">{r.get("label","")}</span>'
    if r.get('hint'): label += f'<span class="opt"> {r["hint"]}</span>'
    if r.get('sub'): label += f'<span class="rsub">{r["sub"]}</span>'
    val = ''
    if 'value' in r and not r.get('toggle') and not r.get('chev') is None:
        v = r['value']
        if r.get('hl'): v = f'<span class="hl">{v}</span>'
        val = f'<span class="rv">{v}</span>'
    tog = ''
    if 'toggle' in r:
        tog = f'<span class="sw{" on" if r["toggle"] else ""}"></span>'
        val = ''
    ch = ''
    if r.get('chev', True) and 'toggle' not in r:
        ch = f'<span class="cv">{ic("chev", 17, "#C4C4C8", 2.1)}</span>'
    if r.get('info'): ch = f'<span class="cv" style="margin-left:4px">{info_icon(21)}</span>'
    return (f'<div class="row" style="height:{h}px">{icon}<span class="rmain">{label}</span>{val}{tog}{ch}</div>')

def node_html(n):
    left = flag_box(n['flag']) if n.get('flag') else (f'<span class="nicon" style="background:{n.get("color","#007AFF")}">{ic(n.get("icon","home"),16,"#fff",2.2)}</span>' if n.get('icon') else '<span class="nd"></span>')
    dot = '<span class="dot"></span>' if n.get('sel') else ''
    ms = f'<span class="ms">{n["ms"]}</span>' if n.get('ms') else ''
    subline = f'<div class="np">{n["proto"]}</div>' if n.get('proto') else ''
    ti = f'<div class="nsub">{n["time"]}</div>' if n.get('time') else ''
    return (f'<div class="nrow"><span class="ndot">{dot}</span>{left}'
            f'<span class="nmain"><div class="nn">{n.get("name","")}</div>{ti}{subline}</span>'
            f'{ms}<span class="ni">{info_icon(21)}</span></div>')

def sub_html(s):
    arrow = ic('chevdown' if s.get('open') else 'chev', 22, BRAND, 2.2)
    ti = f'<div class="nsub">{s["time"]}</div>' if s.get('time') else ''
    return (f'<div class="nrow sub"><span class="ndot"></span><span class="nd">{arrow}</span>'
            f'<span class="nmain"><div class="nn">{s.get("name","")}</div>{ti}</span>'
            f'<span class="nr2">{ic("reload",21,BRAND,1.9)}</span><span class="ni">{info_icon(21)}</span></div>')

def pick_html(p):
    ck = f'<span class="ck">{ic("check",20,BRAND,2.6)}</span>' if p.get('on') else ''
    return f'<div class="row" style="height:{p.get("h",50)}px"><span class="rmain"><span class="rl">{p.get("label","")}</span></span>{ck}</div>'

def card_html(items):
    return '<div class="card">' + "".join(items) + '</div>'

def body_html(items):
    out = []
    for it in items:
        if 'card' in it:
            rows = []
            for r in it['card']:
                if 'node' in r: rows.append(node_html(r['node']))
                elif 'sub' in r: rows.append(sub_html(r['sub']))
                elif 'pick' in r: rows.append(pick_html(r['pick']))
                elif 'html' in r: rows.append(r['html'])
                else: rows.append(row_html(r))
            out.append(card_html(rows).replace('<div class="card"',
                f'<div class="card" style="grid-column:1/-1"') if it.get('span') else card_html(rows))
        elif 'ghead' in it: out.append(f'<div class="ghead">{it["ghead"]}</div>')
        elif 'note' in it: out.append(f'<div class="note">{it["note"]}</div>')
        elif 'empty' in it:
            e = it['empty']
            out.append(f'<div class="empty">{e.get("t","")}<br><span>{e.get("s","")}</span></div>')
        elif 'tools' in it:
            out.append(f'<div class="tools"><span>{ic("pin",21,"#8A8A8E",1.8)}</span>'
                       f'<span>{ic("reload",21,"#8A8A8E",1.8)}</span>'
                       f'<span>{ic("more",21,"#8A8A8E",1.8)}</span></div>')
        elif 'html' in it: out.append(it['html'])
    return '<div class="body">' + "".join(out) + '</div>'

def build_screen(sid, spec, theme='ios', appname=''):
    nav = nav_bar(spec.get('nav', {}), theme, appname) if spec.get('nav') else ''
    body = body_html(spec.get('body', []))
    tb = spec.get('tab')
    if isinstance(tb, dict):
        tab = tab_bar(tb.get('active', 0), [tuple(x) for x in tb.get('items', [])] or None, theme)
    elif tb is not None:
        tab = tab_bar(tb, theme=theme)
    else:
        tab = ''
    alert = ''
    if spec.get('alert'):
        a = spec['alert']
        alert = (f'<div class="dimlayer"></div><div class="alert"><div class="ah">{a.get("title","")}</div>'
                 f'<div class="ab">{a.get("msg","")}</div><div class="ar2"><span>{a.get("cancel","不允许")}</span>'
                 f'<span class="pri">{a.get("ok","允许")}</span></div></div>')
    return f'<div class="screen" id="{sid}">{nav}{body}{alert}{tab}</div>'

def screens_html(app):
    parts = []
    for sid, spec in app.get('screens', {}).items():
        parts.append(build_screen(sid, spec, app.get('theme','ios'), app.get('app','')))
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<style>{css(app.get('theme','ios'))}</style></head><body>{''.join(parts)}</body></html>"""

# ─────────────────────────── CSS ───────────────────────────
THEMES = {'ios': (390, 844, 2.7), 'android': (412, 915, 2.6), 'win': (1280, 800, 2), 'web': (1440, 900, 2)}

def css(theme='ios'):
    f = TPL / f"ui-{theme}.css"
    if not f.exists(): f = TPL / "ui.css"
    return f.read_text() if f.exists() else ""

# ─────────────────────────── 渲染 ───────────────────────────
def find_playwright():
    ex = os.environ.get('TK_PLAYWRIGHT')
    if ex and Path(ex).exists(): return ex
    pats = [str(ROOT / 'node_modules/playwright-core/index.mjs'),
            '/usr/lib/node_modules/playwright-core/index.mjs',
            '/usr/local/lib/node_modules/playwright-core/index.mjs',
            os.path.expanduser('~/.npm-global/lib/node_modules/playwright-core/index.mjs')]
    for depth in range(2, 8):
        pats.append('/home/user/' + '/'.join(['*'] * depth) + '/node_modules/playwright-core/index.mjs')
    for p in pats:
        g = glob.glob(p)
        if g: return g[0]
    try:
        root = subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip()
        cand = Path(root) / 'playwright-core/index.mjs'
        if cand.exists(): return str(cand)
    except Exception:
        pass
    return None

def find_chromium():
    for c in [os.environ.get('TK_CHROMIUM'), '/usr/local/bin/chromium', '/usr/bin/chromium',
              '/usr/bin/chromium-browser', '/usr/bin/google-chrome']:
        if c and Path(c).exists(): return c
    return None

def run_node(script, cwd=None):
    p = subprocess.run(['node', '-e', script], capture_output=True, text=True, cwd=cwd)
    if p.returncode != 0:
        raise SystemExit("渲染失败：\n" + (p.stderr or p.stdout)[-1500:])
    return p.stdout

RENDER_JS = """
import {{ chromium }} from {pw!r};
const b = await chromium.launch({{ executablePath: {cr!r}, args: ['--no-sandbox'] }});
const out = [];
{body}
await b.close();
console.log(JSON.stringify(out));
"""

def render_screens(app, html_path, outdir, dsf=None):
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    w, h, d = THEMES.get(app.get('theme', 'ios'), THEMES['ios'])
    dsf = dsf or d
    ids = list(app.get('screens', {}).keys())
    body = f"""
const p = await b.newPage({{ viewport: {{ width: {w}, height: {h} }}, deviceScaleFactor: {dsf} }});
await p.goto('file://{html_path}');
for (const id of {json.dumps(ids)}) {{
  await p.evaluate(i => {{ document.querySelectorAll('.screen').forEach(e => e.style.display = e.id === i ? 'block' : 'none'); }}, id);
  await p.waitForTimeout(120);
  const path = {str(outdir)!r} + '/' + id + '.png';
  await p.locator('#' + id).screenshot({{ path }});
  out.push(path);
}}
"""
    run_node(RENDER_JS.format(pw=find_playwright(), cr=find_chromium(), body=body))
    return [str(Path(outdir) / f"{i}.png") for i in ids]

# ─────────────────────────── 长图 ───────────────────────────
GUIDE_CSS = """
*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;background:#fff;font-family:"PingFang SC","Noto Sans CJK SC",sans-serif;color:#111113;-webkit-font-smoothing:antialiased}
.block{width:1080px}
.hero{background:linear-gradient(160deg,#0b1020,#101a33 55%,#0a1226);color:#fff;padding:88px 64px 76px}
.kick{font-size:24px;font-weight:700;letter-spacing:.16em;color:#6ea8ff}
h1{font-size:80px;line-height:1.14;font-weight:800;margin-top:26px;letter-spacing:-.02em}
.hero .sub{font-size:30px;color:#a8b6cc;margin-top:26px;line-height:1.55}
.chips{display:flex;gap:16px;margin-top:40px;flex-wrap:wrap}
.chips span{font-size:24px;color:#dfe8f5;border:1px solid #2c3a52;border-radius:100px;padding:12px 26px}
.sec{padding:64px 64px 56px}
.num{display:inline-flex;align-items:center;justify-content:center;width:64px;height:64px;border-radius:18px;background:#0071e3;color:#fff;font-size:26px;font-weight:800;flex:none}
.hd{display:flex;align-items:center;gap:22px}
h2{font-size:46px;font-weight:800;line-height:1.3;letter-spacing:-.01em}
.lead{font-size:28px;color:#3a3a42;line-height:1.72;margin-top:28px}
ul{list-style:none;margin-top:30px}
li{position:relative;padding-left:38px;font-size:27px;line-height:1.78;color:#2b2b31;margin-bottom:16px}
li::before{content:"";position:absolute;left:6px;top:19px;width:11px;height:11px;border-radius:50%;background:#0071e3}
li b{color:#0071e3;font-weight:700}
.imgbox{margin:40px 0 10px;text-align:center}
.imgbox img{width:600px;border-radius:22px;box-shadow:0 12px 44px rgba(10,20,40,.14);border:1px solid #e7e7ee}
.cap{font-size:22px;color:#8a8a93;margin-top:18px}
.warn{background:#fff4f3;border-left:8px solid #d9342b;border-radius:0 16px 16px 0;padding:30px 34px;font-size:26px;line-height:1.75;color:#7d221c;margin-top:32px}
.warn strong{color:#b32419;font-weight:800}
.tips{background:#f5f8fd;border-radius:20px;padding:44px 48px}
.tips h3{font-size:34px;font-weight:800;margin-bottom:28px}
.tip{margin-bottom:26px}
.tip h4{font-size:27px;font-weight:700;color:#0b3fa8;margin-bottom:8px}
.tip p{font-size:25px;color:#3a3a42;line-height:1.72}
.faq{background:#0d1526;color:#e8eef8;padding:70px 64px}
.faq h3{font-size:46px;font-weight:800;margin-bottom:36px}
.q{margin-bottom:34px}
.q h4{font-size:27px;font-weight:700;color:#7fb2ff;margin-bottom:10px}
.q p{font-size:25px;color:#c2cee0;line-height:1.78}
.end{background:#0071e3;color:#fff;padding:64px;text-align:center}
.end p{font-size:28px;line-height:1.7;opacity:.94}
.end .big{font-size:38px;font-weight:800;margin-bottom:16px;opacity:1}
"""

def guide_html(app, shots_dir):
    h = app.get('hero', {})
    parts = [f'''<div class="block hero">
<div class="kick">{h.get("kicker","实操教程")}</div>
<h1>{"<br>".join(h.get("title_lines") or [app.get("app","")])}</h1>
<div class="sub">{"<br>".join(h.get("sub_lines", []))}</div>
<div class="chips">{"".join(f"<span>{c}</span>" for c in h.get("chips", []))}</div>
</div>''']
    pre = app.get('prepare')
    if pre:
        lis = "".join(f'<li><b>{p["t"]}</b>：{p["d"]}</li>' for p in pre)
        parts.append(f'''<div class="block sec"><div class="hd"><span class="num">00</span><h2>{app.get("prepare_title","开始之前，先备齐")}</h2></div>
<div class="lead">{app.get("prepare_lead","")}</div><ul>{lis}</ul></div>''')
    for st in app.get('steps', []):
        img = ''
        if st.get('screen'):
            img = f'<div class="imgbox"><img src="{shots_dir}/{st["screen"]}.png"><div class="cap">{st.get("cap","")}</div></div>'
        warn = f'<div class="warn">{st["warn"]}</div>' if st.get('warn') else ''
        pts = "".join(f'<li>{p}</li>' for p in st.get('points', []))
        parts.append(f'''<div class="block sec"><div class="hd"><span class="num">{st["n"]}</span><h2>{st["title"]}</h2></div>
<div class="lead">{st.get("lead","")}</div>{warn}{img}<ul>{pts}</ul></div>''')
    if app.get('reminders'):
        tips = "".join(f'<div class="tip"><h4>{t["t"]}</h4><p>{t["d"]}</p></div>' for t in app['reminders'])
        parts.append(f'<div class="block sec"><div class="tips"><h3>必须记住的</h3>{tips}</div></div>')
    if app.get('faq'):
        qa = "".join(f'<div class="q"><h4>{q["q"]}</h4><p>{q["a"]}</p></div>' for q in app['faq'])
        parts.append(f'<div class="block faq"><h3>常见问题</h3>{qa}</div>')
    parts.append(f'''<div class="block end"><div class="big">{app.get("end_big","照着做一遍就行")}</div><p>{app.get("end_p","")}</p></div>''')
    gc = GUIDE_CSS.replace('.imgbox img{width:600px;', '.imgbox img{width:940px;') if app.get('theme') in ('win', 'web') else GUIDE_CSS
    return f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><style>{gc}</style></head><body>{"".join(parts)}</body></html>'

def compose_guide(app, shots_dir, out_png):
    html = guide_html(app, shots_dir)
    p = ROOT / '_build_guide.html'
    p.write_text(html)
    body = f"""
const p2 = await b.newPage({{ viewport: {{ width: 1080, height: 1400 }}, deviceScaleFactor: 2 }});
await p2.goto('file://{p}');
await p2.waitForTimeout(600);
const n = await p2.locator('.block').count();
for (let i = 0; i < n; i++) {{ await p2.locator('.block').nth(i).screenshot({{ path: {str(ROOT / "_blocks")!r} + '/b' + String(i).padStart(2,'0') + '.png' }}); }}
out.push(n);
"""
    shutil.rmtree(ROOT / '_blocks', ignore_errors=True)
    (ROOT / '_blocks').mkdir()
    run_node(RENDER_JS.format(pw=find_playwright(), cr=find_chromium(), body=body))
    from PIL import Image
    files = sorted((ROOT / '_blocks').glob('b*.png'))
    ims = []
    for f in files:
        im = Image.open(f).convert('RGB')
        if im.width != 1080: im = im.resize((1080, round(im.height * 1080 / im.width)), Image.LANCZOS)
        ims.append(im)
    H = sum(i.height for i in ims)
    out = Image.new('RGB', (1080, H), 'white')
    y = 0
    for i in ims: out.paste(i, (0, y)); y += i.height
    out.save(out_png, optimize=True)
    return out_png, (1080, H)

# ─────────────────────────── 视频 ───────────────────────────
VID_CSS = """
*{margin:0;padding:0;box-sizing:border-box}
body{width:720px;height:1280px;font-family:"PingFang SC","Noto Sans CJK SC",sans-serif;overflow:hidden}
.page{width:720px;height:1280px;position:relative;background:#fff}
.stage{position:absolute;top:0;left:0;width:720px;height:1030px;display:flex;align-items:center;justify-content:center;background:linear-gradient(170deg,#eef2f9,#e2e7f1);overflow:hidden}
.stage img{height:990px;width:auto;border-radius:40px;box-shadow:0 24px 64px rgba(16,28,52,.22)}
.foot{position:absolute;bottom:0;left:0;width:720px;height:250px;background:#fff;border-top:1px solid #E8E8EE;padding:30px 46px}
.tag{display:inline-block;font-size:20px;font-weight:800;color:#0071E3;letter-spacing:.1em;margin-bottom:12px}
.tip{font-size:27px;line-height:1.46;color:#1D1D1F;font-weight:500}
.tip b{color:#0071E3;font-weight:800}
.tip i{color:#D9342B;font-style:normal;font-weight:800}
.center{display:flex;flex-direction:column;align-items:center;justify-content:center;height:1030px;padding:0 56px;text-align:center}
h1{font-size:70px;line-height:1.16;font-weight:800;color:#111;letter-spacing:-.02em}
.sub{font-size:27px;color:#5c5c66;margin-top:24px;line-height:1.5}
.badges{display:flex;gap:14px;margin-top:46px}
.badge{font-size:22px;color:#5c5c66;border:1.5px solid #D2D2D8;border-radius:100px;padding:11px 24px;font-weight:600}
.plist{width:600px;margin:0 auto}
.prow{display:flex;gap:24px;align-items:center;background:#F5F6FA;border-radius:20px;padding:26px 28px;margin-bottom:20px;text-align:left}
.prow .nm{font-size:26px;font-weight:700;color:#1D1D1F}
.prow .ds{font-size:21px;color:#6E6E73;margin-top:7px;line-height:1.4}
.endwrap{display:flex;flex-direction:column;gap:22px;width:600px;margin:0 auto}
.eitem{background:#FFF5F4;border-left:8px solid #D9342B;border-radius:0 18px 18px 0;padding:24px 28px;text-align:left}
.eitem .h{font-size:25px;font-weight:800;color:#9B2318;margin-bottom:8px}
.eitem .p{font-size:21px;color:#5c4a48;line-height:1.5}
"""

VID_CSS_LAND = """
*{margin:0;padding:0;box-sizing:border-box}
body{width:1280px;height:720px;font-family:"Segoe UI","PingFang SC","Noto Sans CJK SC",sans-serif;overflow:hidden}
.page{width:1280px;height:720px;position:relative;background:#fff}
.stage{position:absolute;top:0;left:0;width:940px;height:720px;display:flex;align-items:center;justify-content:center;
  background:linear-gradient(165deg,#edf1f9,#dde3f0);overflow:hidden}
.stage img{max-width:916px;max-height:600px;width:auto;height:auto;border-radius:9px;box-shadow:0 20px 52px rgba(14,26,48,.26)}
.foot{position:absolute;left:940px;top:0;width:340px;height:720px;background:#fff;border-left:1px solid #E6E8EF;
  padding:0 34px;display:flex;flex-direction:column;justify-content:center}
.tag{font-size:20px;font-weight:800;color:#0F62D9;letter-spacing:.06em;margin-bottom:16px;line-height:1.35}
.tip{font-size:25px;line-height:1.5;color:#1B1B1F;font-weight:500}
.tip b{color:#0F62D9;font-weight:800}
.tip i{color:#C23B2E;font-style:normal;font-weight:800}
.rule{width:38px;height:4px;border-radius:2px;background:#0F62D9;margin-bottom:22px}
.page.c .stage{width:1280px;height:560px}
.page.c .foot{left:0;top:560px;width:1280px;height:160px;border-left:none;border-top:1px solid #E6E8EF;
  padding:22px 64px;flex-direction:row;align-items:center;gap:34px}
.page.c .tag{margin:0;white-space:nowrap}
.center{display:flex;flex-direction:column;align-items:center;justify-content:center;height:560px;padding:0 90px;text-align:center}
h1{font-size:62px;line-height:1.14;font-weight:800;color:#111;letter-spacing:-.02em}
.sub{font-size:24px;color:#5c5c66;margin-top:18px;line-height:1.5}
.badges{display:flex;gap:14px;margin-top:30px}
.badge{font-size:19px;color:#5c5c66;border:1.5px solid #D2D2D8;border-radius:100px;padding:9px 20px;font-weight:600}
.plist,.endwrap{width:820px;display:flex;gap:16px;justify-content:center}
.prow{flex:1;background:#F5F6FA;border-radius:14px;padding:20px 22px;text-align:left}
.prow .nm{font-size:22px;font-weight:700;color:#1D1D1F}
.prow .ds{font-size:18px;color:#6E6E73;margin-top:6px;line-height:1.4}
.eitem{flex:1;background:#FFF5F4;border-left:7px solid #C23B2E;border-radius:0 12px 12px 0;padding:18px 22px;text-align:left}
.eitem .h{font-size:20px;font-weight:800;color:#9B2318;margin-bottom:6px}
.eitem .p{font-size:17px;color:#5c4a48;line-height:1.45}
"""

VID_CSS_WEB = """
*{margin:0;padding:0;box-sizing:border-box}
body{width:1280px;height:800px;font-family:"Segoe UI","PingFang SC","Noto Sans CJK SC",sans-serif;overflow:hidden}
.page{width:1280px;height:800px;position:relative;background:#fff}
.stage{position:absolute;top:0;left:0;width:1280px;height:690px;display:flex;align-items:center;justify-content:center;
  background:linear-gradient(170deg,#eef2f9,#dfe5f1);overflow:hidden}
.stage img{max-width:1244px;max-height:668px;width:auto;height:auto;border-radius:8px;
  box-shadow:0 18px 48px rgba(14,26,48,.24)}
.foot{position:absolute;bottom:0;left:0;width:1280px;height:110px;background:#fff;border-top:1px solid #E6E8EF;
  display:flex;align-items:center;gap:26px;padding:0 52px}
.tag{font-size:19px;font-weight:800;color:#0F62D9;letter-spacing:.05em;white-space:nowrap}
.tip{font-size:23px;line-height:1.45;color:#1B1B1F;font-weight:500}
.tip b{color:#0F62D9;font-weight:800}
.tip i{color:#C23B2E;font-style:normal;font-weight:800}
.center{display:flex;flex-direction:column;align-items:center;justify-content:center;height:690px;padding:0 100px;text-align:center}
h1{font-size:60px;line-height:1.14;font-weight:800;color:#111;letter-spacing:-.02em}
.sub{font-size:24px;color:#5c5c66;margin-top:18px;line-height:1.5}
.badges{display:flex;gap:14px;margin-top:30px}
.badge{font-size:19px;color:#5c5c66;border:1.5px solid #D2D2D8;border-radius:100px;padding:9px 20px;font-weight:600}
.plist,.endwrap{width:880px;display:flex;gap:16px;justify-content:center}
.prow{flex:1;background:#F5F6FA;border-radius:14px;padding:20px 22px;text-align:left}
.prow .nm{font-size:22px;font-weight:700;color:#1D1D1F}
.prow .ds{font-size:18px;color:#6E6E73;margin-top:6px;line-height:1.4}
.eitem{flex:1;background:#FFF5F4;border-left:7px solid #C23B2E;border-radius:0 12px 12px 0;padding:18px 22px;text-align:left}
.eitem .h{font-size:20px;font-weight:800;color:#9B2318;margin-bottom:6px}
.eitem .p{font-size:17px;color:#5c4a48;line-height:1.45}
"""

def vpage(stage, tag, tip, mode='port'):
    if mode == 'web':
        c = ' c' if 'class="center"' in stage else ''
        return f"""<!doctype html><html><head><meta charset="utf-8"><style>{VID_CSS_WEB}</style></head>
<body><div class="page{c}"><div class="stage">{stage}</div>
<div class="foot"><div class="tag">{tag}</div><div class="tip">{tip}</div></div></div></body></html>"""
    if mode == 'land':
        c = ' c' if 'class="center"' in stage else ''
        return f"""<!doctype html><html><head><meta charset="utf-8"><style>{VID_CSS_LAND}</style></head>
<body><div class="page{c}"><div class="stage">{stage}</div>
<div class="foot"><div class="tag">{tag}</div><div class="tip">{tip}</div></div></div></body></html>"""
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{VID_CSS}</style></head>
<body><div class="page"><div class="stage">{stage}</div>
<div class="foot"><div class="tag">{tag}</div><div class="tip">{tip}</div></div></div></body></html>"""

def video_frames(app, shots_dir):
    h = app.get('hero', {})
    frames = []
    cover = f"""<div class="center">
<div style="font-size:21px;font-weight:800;color:#0071E3;letter-spacing:.18em;margin-bottom:32px">{h.get("kicker","实操教程")}</div>
<h1>{"<br>".join(h.get("title_lines") or [app.get("app","")])}</h1>
<div class="sub">{"<br>".join(h.get("sub_lines", []))}</div>
<div class="badges">{"".join(f'<span class="badge">{c}</span>' for c in h.get("chips", []))}</div>
</div>"""
    frames.append((cover, app.get('cover_tag', '开始之前'), app.get('cover_tip', ''), app.get('cover_voice', '')))
    if app.get('prepare'):
        rows = "".join(f'<div class="prow"><div><div class="nm">{p["t"]}</div><div class="ds">{p["d"]}</div></div></div>' for p in app['prepare'])
        frames.append((f'<div class="center"><div style="font-size:48px;font-weight:800;color:#1D1D1F;margin-bottom:44px">{app.get("prepare_title","先准备")}</div><div class="plist">{rows}</div></div>',
                       '准备', app.get('prepare_tip', ''), app.get('prepare_voice', '')))
    for st in app.get('steps', []):
        if not st.get('screen'): continue
        stage = f'<img src="{shots_dir}/{st["screen"]}.png">'
        frames.append((stage, f'{st["n"]} {st.get("tag", st["title"])}', st.get('tip', ''), st.get('voice', '')))
    if app.get('reminders'):
        items = "".join(f'<div class="eitem"><div class="h">{t["t"]}</div><div class="p">{t["d"]}</div></div>' for t in app['reminders'])
        frames.append((f'<div class="center"><div style="font-size:46px;font-weight:800;color:#1D1D1F;margin-bottom:40px">{app.get("end_tag","三个提醒")}</div><div class="endwrap">{items}</div></div>',
                       app.get('end_tag', '三个提醒'), app.get('end_tip', ''), app.get('end_voice', '')))
    return frames

def compose_video(app, shots_dir, out_mp4, voice='zh-CN-XiaoxiaoNeural', rate='+4%'):
    theme = app.get('theme', 'ios')
    if theme == 'win': MODE, VW, VH = 'land', 1280, 720
    elif theme == 'web': MODE, VW, VH = 'web', 1280, 800
    else: MODE, VW, VH = 'port', 720, 1280
    frames = video_frames(app, shots_dir)
    tmp = ROOT / '_vid'
    shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()
    htmls = []
    for i, (stage, tag, tip, voice_txt) in enumerate(frames):
        p = tmp / f'p{i+1}.html'
        p.write_text(vpage(stage, tag, tip, MODE))
        htmls.append(p)
    body = f"""
const p2 = await b.newPage({{ viewport: {{ width: {VW}, height: {VH} }}, deviceScaleFactor: 2 }});
for (let i = 1; i <= {len(htmls)}; i++) {{
  await p2.goto('file://{tmp}/p' + i + '.html');
  await p2.waitForTimeout(400);
  await p2.screenshot({{ path: {str(tmp)!r} + '/s' + i + '.png' }});
}}
out.push({len(htmls)});
"""
    run_node(RENDER_JS.format(pw=find_playwright(), cr=find_chromium(), body=body))
    env = dict(os.environ)
    tts_path = os.environ.get('TK_TTS_PATH') or os.path.expanduser('~/.config/tourwright-tts')
    if Path(tts_path).exists():
        env['PYTHONPATH'] = tts_path + ((':' + env['PYTHONPATH']) if env.get('PYTHONPATH') else '')
    segs = []
    for i, (_, _, _, vt) in enumerate(frames):
        mp3 = tmp / f'a{i+1}.mp3'
        txt = vt or frames[i][1]
        r = None
        for attempt in range(4):
            r = subprocess.run(['edge-tts', '--voice', voice, f'--rate={rate}', '--text', txt,
                                '--write-media', str(mp3)], env=env, capture_output=True, text=True)
            if r.returncode == 0 and mp3.exists() and mp3.stat().st_size > 2000: break
            print(f'  TTS 第 {i+1} 段第 {attempt+1} 次失败，重试…', flush=True)
            time.sleep(2 + attempt * 3)
        else:
            raise SystemExit(f"TTS 失败（第 {i+1} 段，已重试 4 次）：\n{(r.stderr if r else '')[-600:]}")
        d = float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(mp3)],
                                 capture_output=True, text=True).stdout.strip() or 0)
        T = round(d + 0.9, 2)
        v = tmp / f'v{i+1}.mp4'
        subprocess.run(['ffmpeg','-y','-v','error','-loop','1','-framerate','25','-i',str(tmp/f's{i+1}.png'),
                        '-i',str(mp3),'-filter_complex',
                        f"[0:v]scale={VW}:{VH},fade=t=in:st=0:d=0.3,fade=t=out:st={round(T-0.3,2)}:d=0.3[v];[1:a]apad[a]",
                        '-map','[v]','-map','[a]','-t',str(T),'-c:v','libx264','-crf','20','-preset','veryfast',
                        '-pix_fmt','yuv420p','-r','25','-c:a','aac','-b:a','192k','-ar','44100','-ac','2',str(v)], check=True)
        segs.append(v)
        print(f'  seg {i+1}/{len(frames)}  {d:.1f}s', flush=True)
    lst = tmp / 'list.txt'
    lst.write_text("\n".join(f"file '{s}'" for s in segs))
    subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',str(lst),'-c','copy',str(out_mp4)], check=True)
    dur = subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(out_mp4)],
                         capture_output=True, text=True).stdout.strip()
    return out_mp4, float(dur or 0)

# ─────────────────────────── 站点 ───────────────────────────
SITE_CSS = """
:root{--ink:#111113;--ink2:#2b2b31;--grey:#6a6a72;--line:#e8e8ee;--blue:#0071e3;--soft:#f6f6f9;--red:#c0392b;--maxw:720px}
*{margin:0;padding:0;box-sizing:border-box;-webkit-text-size-adjust:100%}
html{scroll-behavior:smooth}
body{font-family:-apple-system,"PingFang SC","Noto Sans SC",sans-serif;color:var(--ink);background:#fff;line-height:1.7}
img{max-width:100%;display:block;height:auto}
a{color:var(--blue);text-decoration:none}
#bar{position:fixed;top:0;left:0;height:3px;width:0;background:var(--blue);z-index:99}
.top{position:sticky;top:0;z-index:50;background:#fffffff2;backdrop-filter:blur(14px);border-bottom:1px solid var(--line);height:50px;display:flex;align-items:center;padding:0 18px;font-size:14px;font-weight:600}
.top .now{margin-left:auto;color:var(--grey);font-weight:500;font-size:13px}
.hero{background:#0e0e10;color:#fff;padding:44px 22px 40px}
.hero .in{max-width:var(--maxw);margin:0 auto}
.kicker{font-size:12px;font-weight:700;letter-spacing:.22em;color:#79b8ff;margin-bottom:16px}
.hero h1{font-size:clamp(31px,8.2vw,44px);line-height:1.16;font-weight:800;letter-spacing:-.02em}
.hero .sub{font-size:clamp(14px,3.6vw,16.5px);color:#b6b6be;margin-top:15px;line-height:1.65}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:20px}
.chips span{font-size:12.5px;font-weight:600;color:#e6e6ec;border:1px solid #34343a;border-radius:100px;padding:7px 14px}
.vwrap{margin-top:28px;border-radius:18px;overflow:hidden;background:#000;position:relative;aspect-ratio:var(--vidar,9/16)}
.vwrap .cover{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;cursor:pointer;z-index:2}
.vwrap video{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;display:none;background:#000}
.vwrap.on .cover{display:none}
.vwrap.on video{display:block}
.pbtn{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:66px;height:66px;border-radius:50%;background:#ffffffeb;box-shadow:0 8px 26px #0006;z-index:3}
.pbtn:after{content:"";position:absolute;left:27px;top:21px;border-left:19px solid #111;border-top:12px solid transparent;border-bottom:12px solid transparent}
.vnote{font-size:12.5px;color:#8a8a93;margin-top:12px;text-align:center}
@media(min-width:820px){.hero .in{display:flex;align-items:center;gap:52px}.hero .txt{flex:1}.vidcol{flex:none;width:var(--vidw,302px)}.vwrap{margin-top:0}}
main{max-width:var(--maxw);margin:0 auto;padding:0 22px}
.toc{margin:32px 0 8px;background:var(--soft);border-radius:16px;padding:16px 18px}
.toc h2{font-size:13px;letter-spacing:.16em;color:var(--grey);font-weight:700;margin-bottom:10px}
.toc ol{list-style:none;display:grid;grid-template-columns:1fr 1fr;gap:2px 14px}
.toc li a{display:block;font-size:13.5px;color:var(--ink2);padding:5px 0;border-bottom:1px solid #ececf2}
.warnbox{background:#fff4f3;border-left:5px solid var(--red);border-radius:0 12px 12px 0;padding:14px 16px;font-size:14px;line-height:1.75;color:#7d221c;margin-top:16px}
section.step{padding:36px 0 10px;border-top:1px solid var(--line);scroll-margin-top:64px}
section.step:first-of-type{border-top:none}
.num{display:inline-flex;align-items:center;justify-content:center;min-width:44px;height:44px;border-radius:13px;background:var(--blue);color:#fff;font-size:17px;font-weight:800;margin-bottom:12px}
section.step h2{font-size:clamp(21px,5.4vw,26px);font-weight:800;line-height:1.32}
.lead{font-size:15.5px;color:#3a3a42;margin-top:12px;line-height:1.75}
.shot{margin:20px 0 6px;text-align:center}
.shot img{width:100%;max-width:var(--shotw,390px);margin:0 auto;border-radius:20px;border:1px solid var(--line);box-shadow:0 10px 34px #0a14281f}
.cap{font-size:12px;color:#9a9aa3;margin-top:9px;text-align:center}
ul.pts{list-style:none;margin-top:16px}
ul.pts li{position:relative;padding-left:20px;font-size:15px;line-height:1.75;color:#2b2b31;margin-bottom:9px}
ul.pts li:before{content:"";position:absolute;left:4px;top:10px;width:6px;height:6px;border-radius:50%;background:var(--blue)}
ul.pts li b{color:var(--blue);font-weight:700}
.tips{margin:34px 0 0;background:#0e0e10;border-radius:18px;padding:24px 22px;color:#fff}
.tips h3{font-size:17px;font-weight:800;margin-bottom:16px}
.tip{margin-bottom:16px}
.tip h4{font-size:14.5px;font-weight:700;color:#ff8f86;margin-bottom:5px}
.tip p{font-size:13.5px;color:#c3c3ca;line-height:1.7}
details{background:var(--soft);border-radius:14px;margin-bottom:10px;overflow:hidden}
details summary{list-style:none;cursor:pointer;padding:15px 18px;font-size:14.5px;font-weight:700;position:relative;padding-right:40px}
details summary::-webkit-details-marker{display:none}
details summary:after{content:"+";position:absolute;right:18px;top:13px;font-size:19px;color:var(--blue)}
details p{font-size:13.5px;color:#4a4a52;line-height:1.8;padding:0 18px 16px}
.dl{margin:34px 0 0;background:var(--soft);border-radius:16px;padding:20px}
.dl a{display:inline-block;background:var(--blue);color:#fff;font-size:14px;font-weight:700;border-radius:100px;padding:10px 22px}
footer{max-width:var(--maxw);margin:44px auto 0;padding:26px 22px 44px;border-top:1px solid var(--line);font-size:12.5px;color:#9a9aa3;line-height:1.8}
"""

def build_site(app, shots_dir, site_dir, video_name, guide_name):
    from PIL import Image
    theme = app.get('theme', 'ios')
    land = theme in ('win', 'web')
    if theme == 'web':
        W_WEBP, IMG_ATTR = 1280, ('1440', '900', '1440/900')
        SITE_VARS = ":root{--maxw:1120px;--shotw:1000px;--vidar:16/10;--vidw:520px}"
    elif theme == 'win':
        W_WEBP, IMG_ATTR = 1160, ('1280', '800', '1280/800')
        SITE_VARS = ":root{--shotw:940px;--vidar:16/9;--vidw:460px}"
    else:
        W_WEBP, IMG_ATTR = 760, ('760', '1645', '1053/2279')
        SITE_VARS = ":root{--shotw:390px;--vidar:9/16;--vidw:302px}"
    site = Path(site_dir); (site / 'img').mkdir(parents=True, exist_ok=True)
    for st in app.get('steps', []):
        sid = st.get('screen')
        if not sid: continue
        src = Path(shots_dir) / f'{sid}.png'
        if not src.exists(): continue
        im = Image.open(src).convert('RGB')
        im.resize((W_WEBP, round(im.height * W_WEBP / im.width)), Image.LANCZOS).save(site / 'img' / f'{sid}.webp', 'WEBP', quality=84, method=6)
    poster = app.get('poster')
    pfile = site / 'img' / 'poster.jpg'
    if poster and Path(poster).exists():
        shutil.copy(poster, pfile)
    elif not pfile.exists():
        first = next((s.get('screen') for s in app.get('steps', []) if s.get('screen')), None)
        if first and (Path(shots_dir) / f'{first}.png').exists():
            Image.open(Path(shots_dir) / f'{first}.png').convert('RGB').resize(
                (1280, 800) if theme == 'web' else ((1280, 720) if theme == 'win' else (720, 1280)),
                Image.LANCZOS).save(pfile, 'JPEG', quality=88)
    for f, nm in [(video_name, 'video.mp4'), (guide_name, 'guide.png')]:
        if f and Path(f).exists(): shutil.copy(f, site / nm)

    h = app.get('hero', {})
    secs, toc = [], []
    for st in app.get('steps', []):
        sid = st['n']
        im = ''
        if st.get('screen'):
            im = (f'<div class="shot"><img src="img/{st["screen"]}.webp" alt="{st.get("cap","")}" '
                  f'width="{IMG_ATTR[0]}" height="{IMG_ATTR[1]}" loading="lazy" style="aspect-ratio:{IMG_ATTR[2]}"><div class="cap">{st.get("cap","")}</div></div>')
        warn = f'<div class="warnbox">{st["warn"]}</div>' if st.get('warn') else ''
        pts = "".join(f'<li>{p}</li>' for p in st.get('points', []))
        secs.append(f'''<section class="step" id="s{sid}"><span class="num">{sid}</span>
<h2>{st["title"]}</h2><p class="lead">{st.get("lead","")}</p>{warn}{im}<ul class="pts">{pts}</ul></section>''')
        toc.append(f'<li><a href="#s{sid}">{sid} {st["title"].split("，")[0]}</a></li>')

    pre = ''
    if app.get('prepare'):
        lis = "".join(f'<li><b>{p["t"]}</b>：{p["d"]}</li>' for p in app['prepare'])
        pre = f'''<section class="step" id="s00"><span class="num">00</span><h2>{app.get("prepare_title","开始之前")}</h2>
<p class="lead">{app.get("prepare_lead","")}</p><ul class="pts">{lis}</ul></section>'''

    tips = ''
    if app.get('reminders'):
        tips = '<div class="tips" id="tips"><h3>必须记住的</h3>' + "".join(
            f'<div class="tip"><h4>{t["t"]}</h4><p>{t["d"]}</p></div>' for t in app['reminders']) + '</div>'
    faq = ''
    if app.get('faq'):
        faq = '<section class="step" id="faq" style="border-top:none;padding-top:34px"><h2 style="font-size:22px;margin-bottom:16px">常见问题</h2>' + \
              "".join(f'<details><summary>{q["q"]}</summary><p>{q["a"]}</p></details>' for q in app['faq']) + '</section>'

    html = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{app.get('seo_title', app.get('app',''))}</title>
<meta name="description" content="{app.get('seo_desc','')}">
<meta property="og:image" content="img/poster.jpg"><meta name="theme-color" content="#0e0e10">
<style>{SITE_CSS}{SITE_VARS}</style></head><body>
<div id="bar"></div>
<div class="top"><a href="{app.get('back_link','../')}">‹ 返回</a><span class="now">{app.get('app','')}</span></div>
<header class="hero"><div class="in"><div class="txt">
<div class="kicker">{h.get('kicker','实操教程')}</div>
<h1>{"<br>".join(h.get('title_lines') or [app.get('app','')])}</h1>
<p class="sub">{"<br>".join(h.get('sub_lines', []))}</p>
<div class="chips">{"".join(f"<span>{c}</span>" for c in h.get('chips', []))}</div>
</div><div class="vidcol"><div class="vwrap" id="vwrap">
<img class="cover" id="cover" src="img/poster.jpg" alt="封面"><div class="pbtn"></div>
<video id="vid" controls playsinline preload="none" src="video.mp4" poster="img/poster.jpg"></video>
</div><div class="vnote">点封面开始播放 · 手机可全屏</div></div></div></header>
<main>
<nav class="toc"><h2>目录</h2><ol>{"".join(toc)}</ol></nav>
{pre}{"".join(secs)}{tips}{faq}
<div class="dl"><h3>想要一张图看完？</h3><p>长图版适合存到手机相册。</p><a href="guide.png" download>下载长图</a></div>
</main>
<footer>{app.get('footer','')}</footer>
<script>
const bar=document.getElementById('bar');
addEventListener('scroll',()=>{{const h=document.documentElement;bar.style.width=(h.scrollTop/(h.scrollHeight-h.clientHeight)*100)+'%'}});
const w=document.getElementById('vwrap'),c=document.getElementById('cover'),v=document.getElementById('vid');
c.onclick=()=>{{w.classList.add('on');v.play()}};
</script></body></html>"""
    (site / 'index.html').write_text(html)
    return site

# ─────────────────────────── 部署 ───────────────────────────
def deploy(site_dir, project, branch='main'):
    token = os.environ.get('CLOUDFLARE_API_TOKEN')
    acct = os.environ.get('CLOUDFLARE_ACCOUNT_ID')
    if not token or not acct:
        raise SystemExit("缺少环境变量 CLOUDFLARE_API_TOKEN / CLOUDFLARE_ACCOUNT_ID")
    wr = shutil.which('wrangler') or os.path.expanduser('~/.npm-global/bin/wrangler')
    if not Path(wr).exists(): raise SystemExit("找不到 wrangler，先 npm i -g wrangler")
    # 项目不存在时先创建，否则 deploy 会直接失败
    import urllib.request
    api = f"https://api.cloudflare.com/client/v4/accounts/{acct}/pages/projects/{project}"
    try:
        req = urllib.request.Request(api, headers={'Authorization': f'Bearer {token}'})
        urllib.request.urlopen(req, timeout=20)
    except Exception:
        print(f'· 项目 {project} 不存在，先创建…')
        subprocess.run([wr, 'pages', 'project', 'create', project, f'--production-branch={branch}'],
                       capture_output=True, text=True)
    p = subprocess.run([wr, 'pages', 'deploy', str(site_dir), f'--project-name={project}',
                        f'--branch={branch}', '--commit-dirty=true'], capture_output=True, text=True)
    print(p.stdout[-2000:]); 
    if p.returncode != 0:
        print(p.stderr[-2000:]); raise SystemExit(1)

# ─────────────────────────── 命令 ───────────────────────────
def load(path):
    p = Path(path)
    if not p.exists(): raise SystemExit(f"找不到 {p}")
    return json.loads(p.read_text())

def outdirs(app):
    o = ROOT / 'out' / app.get('slug', 'demo')
    return o, o / 'screens'

def cmd_doctor(a):
    ok = True
    pw, cr = find_playwright(), find_chromium()
    tts = shutil.which('edge-tts'); ff = shutil.which('ffmpeg')
    from PIL import Image  # noqa
    rows = [('playwright-core', bool(pw), pw or '未找到：npm i playwright-core'),
            ('chromium', bool(cr), cr or '未找到：装 chromium 或设 TK_CHROMIUM'),
            ('ffmpeg', bool(ff), ff or '未找到'),
            ('edge-tts', bool(tts), tts or '未找到：pip install edge-tts'),
            ('Pillow', True, 'ok'),
            ('中文字体', True, 'ok' if glob.glob('/usr/share/fonts/**/NotoSansCJK*', recursive=True) or glob.glob('/usr/share/fonts/**/PingFang*', recursive=True) else '可能缺，图里会变方框')]
    for k, v, d in rows:
        if not v: ok = False
        print(f"{'✓' if v else '✗'} {k:<16} {d}")
    print('\n全部就绪' if ok else '\n有缺项，先补上再跑')
    return 0 if ok else 1

def cmd_screens(a):
    app = load(a.app); _, sd = outdirs(app)
    p = ROOT / '_build_screens.html'; p.write_text(screens_html(app))
    files = render_screens(app, p, sd)
    print(f"✓ {len(files)} 屏 → {sd}")
    return 0

def cmd_guide(a):
    app = load(a.app); od, sd = outdirs(app)
    out = od / f"{app.get('slug','demo')}-guide.png"
    p, size = compose_guide(app, sd, out)
    print(f"✓ 长图 {size[0]}×{size[1]} → {p}")
    return 0

def cmd_video(a):
    app = load(a.app); od, sd = outdirs(app)
    out = od / f"{app.get('slug','demo')}.mp4"
    p, dur = compose_video(app, sd, out, voice=a.voice, rate=a.rate)
    print(f"✓ 视频 {dur:.1f}s → {p}")
    return 0

def cmd_site(a):
    app = load(a.app); od, sd = outdirs(app)
    site = build_site(app, sd, od / 'site', od / f"{app.get('slug','demo')}.mp4", od / f"{app.get('slug','demo')}-guide.png")
    print(f"✓ 站点 → {site}")
    return 0

def cmd_all(a):
    app = load(a.app); od, sd = outdirs(app)
    od.mkdir(parents=True, exist_ok=True)
    print('· 渲染界面…')
    p = ROOT / '_build_screens.html'; p.write_text(screens_html(app))
    files = render_screens(app, p, sd); print(f'  {len(files)} 屏')
    print('· 拼长图…')
    gp, size = compose_guide(app, sd, od / f"{app.get('slug','demo')}-guide.png")
    print(f'  {size[0]}×{size[1]}')
    print('· 合成视频…')
    vp, dur = compose_video(app, sd, od / f"{app.get('slug','demo')}.mp4", voice=a.voice, rate=a.rate)
    print(f'  {dur:.1f}s')
    print('· 生成站点…')
    site = build_site(app, sd, od / 'site', vp, gp)
    poster = site / 'img' / 'poster.jpg'
    if not poster.exists():
        from PIL import Image
        Image.open(files[0]).convert('RGB').resize((720, 1280), Image.LANCZOS).save(poster, 'JPEG', quality=88)
    print(f'✓ 全部完成 → {od}')
    return 0

def cmd_init(a):
    dst = Path(a.path or '.') / 'app.json'
    src = ROOT / 'examples' / 'demo' / 'app.json'
    shutil.copy(src, dst)
    print(f'✓ 模板 → {dst}\n改完跑：tk all {dst}')
    return 0

# ─────────────────── vistaro 导出（把同一份 app.json 变成外部时间轴） ───────────────────
VISTARO_ADAPT = """
html,body{width:%(w)dpx;height:%(h)dpx;padding:0;margin:0;background:#fff;display:block;overflow:hidden}
.screen{position:absolute;top:0;left:0;border-radius:0;box-shadow:none}
.screen:not(:first-of-type){display:none}
"""

def vsec(txt, cps=4.8, pad=0.9):
    txt = re.sub(r'<[^>]+>', '', txt or '')
    return round(pad + len(txt) / cps, 1)

def build_vistaro(app, outdir, starts=None, intro_dur=0.0, outro_dur=0.0, tail=1.2):
    """app.json → index.html + vistaro.config.json。
    starts 为每步起始秒数（来自真实 TTS 时长）；不给就按字数估算。"""
    theme = app.get('theme', 'ios')
    w, h, _ = THEMES.get(theme, THEMES['ios'])
    d = Path(outdir); d.mkdir(parents=True, exist_ok=True)
    body = ''.join(build_screen(sid, spec, theme, app.get('app', '')) for sid, spec in app.get('screens', {}).items())
    (d / 'index.html').write_text(
        f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
        f'<title>{app.get("app","")}</title><style>{css(theme)}</style>'
        f'<style>{VISTARO_ADAPT % {"w": w, "h": h}}</style></head><body>{body}</body></html>')
    steps, t, prev = [], float(intro_dur), float(intro_dur)
    for i, st in enumerate(app.get('steps', [])):
        sid = st.get('screen')
        at = round(starts[i], 2) if starts else round(t, 1)
        hit = st.get('hit')
        if hit:
            ct = round(max(prev + 0.35, at - 0.9), 2)
            steps.append({'id': f'{sid}-click', 'time': f'{ct}s', 'action': 'click',
                          'target': hit, 'guide': False, 'subtitle': None})
        act = {'id': sid, 'time': f'{at}s', 'action': 'transitionScreen' if i else 'wait',
               'title': st.get('title', ''), 'subtitle': st.get('cap', ''),
               'narration': st.get('voice', '')}
        if i:
            act['target'] = f'#{sid}'; act['transition'] = 'cut'
        steps.append(act)
        prev = at
        t = at + (starts[i + 1] - at if (starts and i + 1 < len(starts)) else vsec(st.get('voice') or st.get('cap')))
    hero = app.get('hero', {})
    prep = app.get('prepare', [])
    brand = {'accent': '#1a73e8'}
    if app.get('cover_tag') or hero.get('title_lines'):
        brand['intro'] = {'title': (app.get('app') or '').strip(),
                          'subtitle': ' · '.join(x['t'] for x in prep[:2]) if prep else (app.get('cover_tip') or ''),
                          'duration': round(intro_dur, 1), 'background': '#0e0e10', 'color': '#fff'}
    if outro_dur:
        brand['outro'] = {'title': app.get('end_big') or '完成', 'subtitle': app.get('end_p') or '',
                          'duration': round(outro_dur, 1), 'background': '#0e0e10', 'color': '#fff'}
    cfg = {'meta': {'title': app.get('seo_title') or app.get('app', ''), 'slug': app.get('slug', 'demo'),
                    'app': app.get('app', ''), 'locale': 'zh-CN', 'cursor': 'mac',
                    'subtitleScale': 0.45 if theme in ('ios', 'android') else 1,
                    'tailMs': int(tail * 1000), 'brand': brand},
           'steps': steps}
    (d / 'vistaro.config.json').write_text(json.dumps(cfg, ensure_ascii=False, indent=2))
    return d, len(steps), t

def vistaro_bin():
    ex = os.environ.get('TK_VISTARO')
    if ex:
        return ex.split()
    return ['npx', '-y', 'vistaro']

NARR_SCALE = {'ios': 3, 'android': 3, 'win': 1, 'web': 1}

def compose_narrated(app, outdir, out_mp4, voice='zh-CN-XiaoxiaoNeural', rate='+4%',
                     intro_dur=3.0, outro_dur=2.5, tail=1.2):
    """有声演示片：vistaro 出画面，edge-tts 出中文旁白，两边共用同一组真实时长。"""
    theme = app.get('theme', 'ios')
    w, h, _ = THEMES.get(theme, THEMES['ios'])
    scale = NARR_SCALE.get(theme, 1)
    steps = app.get('steps', [])
    tmp = ROOT / '_vid_narr'
    shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()
    env = dict(os.environ)
    tts_path = os.environ.get('TK_TTS_PATH') or os.path.expanduser('~/.config/tourwright-tts')
    if Path(tts_path).exists():
        env['PYTHONPATH'] = tts_path + ((':' + env['PYTHONPATH']) if env.get('PYTHONPATH') else '')
    cache = Path(outdir).parent / 'voice'
    cache.mkdir(parents=True, exist_ok=True)
    mp3s, durs = [], []
    for i, st in enumerate(steps):
        txt = st.get('voice') or st.get('cap') or st.get('title') or ''
        key = hashlib.md5((voice + rate + txt).encode()).hexdigest()[:10]
        mp3 = cache / f"{app.get('slug','demo')}-{i+1}-{key}.mp3"
        if mp3.exists() and mp3.stat().st_size > 2000:
            d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                      '-of', 'csv=p=0', str(mp3)], capture_output=True, text=True).stdout.strip() or 0)
            mp3s.append(mp3); durs.append(d)
            print(f'  voice {i+1}/{len(steps)}  {d:.1f}s  复用缓存', flush=True)
            continue
        r = None
        for attempt in range(4):
            r = subprocess.run(['edge-tts', '--voice', voice, f'--rate={rate}', '--text', txt,
                                '--write-media', str(mp3)], env=env, capture_output=True, text=True)
            if r.returncode == 0 and mp3.exists() and mp3.stat().st_size > 2000: break
            print(f'  TTS 第 {i+1} 段第 {attempt+1} 次失败，重试…', flush=True)
            time.sleep(2 + attempt * 3)
        else:
            raise SystemExit(f'TTS 失败（第 {i+1} 段，已重试 4 次）：\n{(r.stderr if r else "")[-600:]}')
        d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                  '-of', 'csv=p=0', str(mp3)], capture_output=True, text=True).stdout.strip() or 0)
        mp3s.append(mp3); durs.append(d)
        print(f'  voice {i+1}/{len(steps)}  {d:.1f}s', flush=True)
    starts, t = [], intro_dur
    for d in durs:
        starts.append(round(t, 2)); t += d
    T = round(t + outro_dur + tail, 2)
    d, n, _ = build_vistaro(app, outdir, starts, intro_dur, outro_dur, tail)
    silent = tmp / 'silent.mp4'
    cmd = vistaro_bin() + ['export', str(d), '-o', str(silent), '-d', str(T),
                           '-w', str(w), '-H', str(h), '--scale', str(scale)]
    print(f'  vistaro 录制 {T:.1f}s  {w * scale}×{h * scale} …', flush=True)
    r = subprocess.run(cmd, env=dict(os.environ), capture_output=True, text=True)
    if not silent.exists():
        raise SystemExit(f'vistaro 导出失败：\n{(r.stdout or "")[-1200:]}\n{(r.stderr or "")[-800:]}')
    inputs, fl = [], []
    for i, m in enumerate(mp3s):
        inputs += ['-i', str(m)]
        fl.append(f'[{i+1}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}]')
    tag = ''.join(f'[a{i}]' for i in range(len(mp3s)))
    ms = int(intro_dur * 1000)
    fl.append(f'{tag}concat=n={len(mp3s)}:v=0:a=1,adelay={ms}|{ms},apad=whole_dur={T}[out]')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(silent)] + inputs +
                   ['-filter_complex', ';'.join(fl), '-map', '0:v', '-map', '[out]',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-ac', '2',
                    '-t', str(T), str(out_mp4)], check=True)
    dur = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                          '-of', 'csv=p=0', str(out_mp4)], capture_output=True, text=True).stdout.strip()
    return out_mp4, float(dur or 0)

def cmd_vistaro(a):
    app = load(a.app); od, _ = outdirs(app)
    d, n, dur = build_vistaro(app, od / 'vistaro')
    print(f'✓ {d}\n  {n} 条动作，约 {dur:.1f}s')
    print(f'  npx vistaro check {d}')
    print(f'  npx vistaro export {d} -o {d}/demo.mp4 -w 1440 -H 900')
    return 0

def cmd_narrated(a):
    app = load(a.app); od, _ = outdirs(app)
    out = od / f"{app.get('slug','demo')}-narrated.mp4"
    p, dur = compose_narrated(app, od / 'vistaro', out, voice=a.voice, rate=a.rate)
    print(f'✓ 有声演示片 {dur:.1f}s → {p}')
    return 0

def main():
    ap = argparse.ArgumentParser(prog='tk', description='tutorial-kit')
    sp = ap.add_subparsers(dest='cmd')
    for name, fn, helptext in [('doctor', cmd_doctor, '环境自检'), ('screens', cmd_screens, '渲染界面'),
                               ('guide', cmd_guide, '长图'), ('video', cmd_video, '视频'),
                               ('site', cmd_site, '站点'), ('all', cmd_all, '全流程'),
                               ('vistaro', cmd_vistaro, '导出为 vistaro 时间轴'),
                               ('narrated', cmd_narrated, '有声演示片（vistaro 画面 + edge-tts 旁白）')]:
        s = sp.add_parser(name, help=helptext)
        if name != 'doctor': s.add_argument('app')
        if name in ('video', 'all', 'narrated'):
            s.add_argument('--voice', default='zh-CN-XiaoxiaoNeural')
            s.add_argument('--rate', default='+4%')
        s.set_defaults(func=fn)
    s = sp.add_parser('deploy', help='部署到 Cloudflare Pages')
    s.add_argument('dir'); s.add_argument('--project', required=True); s.add_argument('--branch', default='main')
    s.set_defaults(func=lambda a: (deploy(a.dir, a.project, a.branch), 0)[1])
    s = sp.add_parser('init', help='生成示例数据')
    s.add_argument('path', nargs='?', default='.')
    s.set_defaults(func=cmd_init)
    a = ap.parse_args()
    if not a.cmd: ap.print_help(); return 0
    return a.func(a) or 0

if __name__ == '__main__':
    sys.exit(main())
