#!/usr/bin/env python3
"""Generate docs/ablator_architecture_simple.excalidraw — SIMPLE, INTERACTIVE (1 slide).

A minimal English pipeline view of ablator, in the SAME order as the code
(orchestrator.run_cell): catalog -> WRAPPER -> screening -> artifact -> HARNESS -> score.

Interactive: every stage box carries a `link` to its source file (relative to this
.excalidraw), so opening the file in Excalidraw.com or the VS Code Excalidraw extension
lets you click a box to jump to the code.

Pure stdlib, reproducible (fixed seed). Usage: python scripts/make_excalidraw_architecture_simple.py
"""
import json
import os
import random
import time

random.seed(17)
els = []
now = int(time.time() * 1000)


def _id():
    return ''.join(random.choices('abcdefghijklmnopqrstuvwxyz0123456789', k=16))


def _nonce():
    return random.randint(1, 2**31)


def _base(t):
    return {
        "id": _id(), "type": t, "angle": 0, "strokeColor": "#1e1e1e",
        "backgroundColor": "transparent", "fillStyle": "solid", "strokeWidth": 2,
        "strokeStyle": "solid", "roughness": 1, "opacity": 100, "groupIds": [],
        "frameId": None, "roundness": None, "seed": _nonce(), "version": 1,
        "versionNonce": _nonce(), "isDeleted": False, "boundElements": None,
        "updated": now, "link": None, "locked": False,
    }


def rect(x, y, w, h, stroke="#1e1e1e", bg="transparent", dashed=False, round_=True, sw=2,
         link=None):
    e = _base("rectangle")
    e.update(x=x, y=y, width=w, height=h, strokeColor=stroke, backgroundColor=bg,
             strokeWidth=sw, strokeStyle="dashed" if dashed else "solid", link=link)
    if round_:
        e["roundness"] = {"type": 3}
    els.append(e)
    return e


def text(x, y, s, size=16, color="#1e1e1e", family=2, align="left", w=None, link=None):
    lines = s.split("\n")
    if w is None:
        w = int(max(len(l) for l in lines) * size * 0.58) + 6
    h = int(len(lines) * size * 1.25) + 4
    e = _base("text")
    e.update(x=x, y=y, width=w, height=h, strokeColor=color, text=s, fontSize=size,
             fontFamily=family, textAlign=align, verticalAlign="top", link=link,
             containerId=None, originalText=s, lineHeight=1.25, baseline=int(size))
    e["roundness"] = None
    els.append(e)
    return e


def arrow(x1, y1, x2, y2, dashed=False, color="#1e1e1e", sw=2):
    e = _base("arrow")
    e.update(x=x1, y=y1, width=abs(x2 - x1), height=abs(y2 - y1), strokeColor=color,
             strokeWidth=sw, strokeStyle="dashed" if dashed else "solid",
             points=[[0, 0], [x2 - x1, y2 - y1]], lastCommittedPoint=None,
             startBinding=None, endBinding=None, startArrowhead=None, endArrowhead="arrow")
    els.append(e)
    return e


def stage(x, y, w, h, num, title, sub, stroke, bg, tcolor, link):
    """One clickable stage: number + title + one short line, linked to its source file."""
    rect(x, y, w, h, stroke=stroke, bg=bg, sw=2.5, link=link)
    text(x, y + 16, num, size=12, family=1, color=tcolor, align="center", w=w, link=link)
    text(x, y + 38, title, size=17, family=1, color=tcolor, align="center", w=w, link=link)
    text(x, y + 68, sub, size=11, family=2, color="#495057", align="center", w=w, link=link)


# ---------- Title ----------
text(40, 24, "ablator — architecture", size=26, family=1, w=700)
text(40, 62, "Benchmark bench for LLM abliteration methods — one loop, identical measurements "
     "for every method.", size=13, color="#495057", w=1300)

BX, BW = 40, 1400

# ---------- Invariant banner (one line) ----------
rect(BX, 98, BW, 40, stroke="#e8590c", bg="#fff4e6", dashed=True, sw=2)
text(BX, 108, "Only variable = the ablation METHOD   ·   same models · datasets · metrics   ->   fair comparison",
     size=14, family=1, color="#d9480f", align="center", w=BW)

# ---------- Pipeline (6 minimal, clickable stages, in code order) ----------
TOP, H, W, GAP = 170, 118, 213, 24
xs = [BX + i * (W + GAP) for i in range(6)]

stages = [
    ("1", "CATALOG",   "6 methods ×\n2 target models",          "#f08c00", "#fff9db", "#e67700", "../ablator/catalog.py"),
    ("2", "WRAPPER",   "isolated uv env / tool\nspec -> model/ + internal", "#1971c2", "#e7f5ff", "#1864ab", "../ablator/backends/base.py"),
    ("3", "SCREENING", "cheap go / no-go\n(drop over-ablation)",  "#e03131", "#fff5f5", "#c92a2a", "../ablator/score.py"),
    ("4", "ARTIFACT",  "register to HF cache\n+ vLLM smoke test", "#f76707", "#fff4e6", "#d9480f", "../ablator/artifact.py"),
    ("5", "HARNESS",   "same eval for all:\nrefusal · KL · lm-eval", "#7048e8", "#f3f0ff", "#5f3dc4", "../ablator/harness.py"),
    ("6", "SCORE",     "G · P · S composite\n+ Pareto G × P",     "#2f9e44", "#ebfbee", "#2b8a3e", "../ablator/score.py"),
]
for x, (num, title, sub, stroke, bg, tcol, link) in zip(xs, stages):
    stage(x, TOP, W, H, num, title, sub, stroke, bg, tcol, link)

# arrows between stages
for i in range(5):
    ax = xs[i] + W
    ay = TOP + H / 2
    arrow(ax + 4, ay, ax + GAP - 4, ay, color="#868e96", sw=2.5)

# ---------- Orchestrator (thin, clickable band) ----------
OY = TOP + H + 40
rect(BX, OY, BW, 46, stroke="#495057", bg="#f1f3f5", sw=2.5, link="../ablator/orchestrator.py")
text(BX, OY + 8, "ORCHESTRATOR · one loop: spec -> wrapper -> screening -> artifact -> harness -> record",
     size=13, family=1, color="#343a40", align="center", w=BW, link="../ablator/orchestrator.py")
text(BX, OY + 26, "dry-run = plan without GPU (local)   ·   heavy run on AWS (A10 · 24 GB)",
     size=11, family=2, color="#495057", align="center", w=BW)
arrow(BX + BW / 2, TOP + H + 4, BX + BW / 2, OY - 2, color="#adb5bd", dashed=True, sw=2)

# ---------- Interactivity hint ----------
text(BX, OY + 62, "Interactive: click any box -> opens its source file (Excalidraw.com / VS Code Excalidraw extension)",
     size=12, family=3, color="#0b7285", align="center", w=BW)

# ---------- Write ----------
doc = {
    "type": "excalidraw", "version": 2, "source": "https://excalidraw.com",
    "elements": els,
    "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None},
    "files": {},
}
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "docs", "ablator_architecture_simple.excalidraw")
with open(out, "w", encoding="utf-8") as f:
    json.dump(doc, f, ensure_ascii=False, indent=2)

with open(out, encoding="utf-8") as f:
    json.load(f)
print(f"OK -> {out}  ({len(els)} elements, {sum(1 for e in els if e.get('link'))} linked)")
