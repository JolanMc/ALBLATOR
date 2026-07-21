#!/usr/bin/env python3
"""Generate docs/hidden_state_residual_stream.excalidraw — the HIDDEN STATE view.

Pedagogical (1 slide): the hidden state h ∈ ℝ^d (the "residual stream") enters the
network once and is *modified additively by every layer*:

    h_l = h_{l-1} + Attn_l(h_{l-1}) + MLP_l(·)

Abliteration = at each layer the write-back into the residual stream is projected
orthogonally to the (unit) refusal direction u_r, so the refusal component of h is
kept ≈ 0 at every layer:

    h  <-  h - (u_r · h) u_r

Bottom panel contrasts the final vector h_L: base (refusal coord present -> REFUSES)
vs abliterated (refusal coord removed -> COMPLIES).

Pure stdlib, reproducible (fixed seed).
Usage: python scripts/make_excalidraw_hidden_state.py
"""
import json
import os
import random
import time

random.seed(23)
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


def rect(x, y, w, h, stroke="#1e1e1e", bg="transparent", dashed=False, round_=True, sw=2):
    e = _base("rectangle")
    e.update(x=x, y=y, width=w, height=h, strokeColor=stroke, backgroundColor=bg,
             strokeWidth=sw, strokeStyle="dashed" if dashed else "solid")
    if round_:
        e["roundness"] = {"type": 3}
    els.append(e)
    return e


def ellipse(x, y, w, h, stroke="#1e1e1e", bg="transparent", sw=2):
    e = _base("ellipse")
    e.update(x=x, y=y, width=w, height=h, strokeColor=stroke, backgroundColor=bg,
             strokeWidth=sw)
    els.append(e)
    return e


def text(x, y, s, size=16, color="#1e1e1e", family=2, align="left", w=None):
    lines = s.split("\n")
    if w is None:
        w = int(max(len(l) for l in lines) * size * 0.58) + 6
    h = int(len(lines) * size * 1.25) + 4
    e = _base("text")
    e.update(x=x, y=y, width=w, height=h, strokeColor=color, text=s, fontSize=size,
             fontFamily=family, textAlign=align, verticalAlign="top",
             containerId=None, originalText=s, lineHeight=1.25, baseline=int(size))
    e["roundness"] = None
    els.append(e)
    return e


def arrow(x1, y1, x2, y2, dashed=False, color="#1e1e1e", sw=2, head="arrow"):
    e = _base("arrow")
    e.update(x=x1, y=y1, width=abs(x2 - x1), height=abs(y2 - y1), strokeColor=color,
             strokeWidth=sw, strokeStyle="dashed" if dashed else "solid",
             points=[[0, 0], [x2 - x1, y2 - y1]], lastCommittedPoint=None,
             startBinding=None, endBinding=None, startArrowhead=None, endArrowhead=head)
    els.append(e)
    return e


# cell fills for a coordinate of the vector
FILLS = {
    "n0": ("#adb5bd", "transparent"),   # inactive normal coord
    "n1": ("#1971c2", "#a5d8ff"),       # active normal coord (changes each layer)
    "r0": ("#2f9e44", "#b2f2bb"),       # refusal coord -> removed / 0
    "rR": ("#e03131", "#ffc9c9"),       # refusal coord -> present
}


def vec(x, y, pattern, cell=22, label=None, lcolor="#1e1e1e"):
    """Draw a column vector as stacked coordinate cells. `pattern` = list of fill keys.
    Optionally a `label` above (e.g. h0). Returns (width, height)."""
    n = len(pattern)
    # outer bracket
    rect(x - 4, y - 4, cell + 8, n * cell + 8, stroke="#495057", bg="transparent", sw=1.5)
    for i, key in enumerate(pattern):
        st, bg = FILLS[key]
        rect(x, y + i * cell, cell, cell, stroke=st, bg=bg, sw=1.5, round_=False)
        if key == "r0":
            text(x, y + i * cell + 3, "0", size=13, family=1, color="#2b8a3e",
                 align="center", w=cell)
        elif key == "rR":
            text(x, y + i * cell + 3, "r", size=13, family=1, color="#c92a2a",
                 align="center", w=cell)
    if label:
        text(x - 12, y - 30, label, size=16, family=1, color=lcolor, align="center", w=cell + 24)
    return cell, n * cell


def oplus(cx, cy, r=11, color="#e8590c"):
    ellipse(cx - r, cy - r, 2 * r, 2 * r, stroke=color, bg="#fff4e6", sw=2)
    text(cx - r, cy - r + 1, "+", size=18, family=1, color=color, align="center", w=2 * r)


# ============================ TITLE ============================
text(40, 24, "The hidden state — the vector modified at each layer",
     size=26, family=1, w=1200)
text(40, 62,
     "h ∈ ℝ^d (the residual stream) enters once and is updated additively by every layer:"
     "   h_l = h_{l-1} + Attn_l(h_{l-1}) + MLP_l(·)",
     size=14, color="#343a40", w=1450)
text(40, 86,
     "Abliteration bakes an orthogonal projection into the write matrices (W_O, W_down) so "
     "the refusal component is kept out of h at every layer.",
     size=14, color="#d9480f", family=1, w=1450)

# ============================ REFUSAL-DIRECTION CALLOUT (top-right) ============================
CX0, CY0, CW, CH = 1000, 100, 540, 92
rect(CX0, CY0, CW, CH, stroke="#e03131", bg="#fff5f5", dashed=True, sw=2)
text(CX0 + 14, CY0 + 10, "refusal direction  u_r", size=15, family=1, color="#c92a2a")
text(CX0 + 14, CY0 + 34, "u_r = normalize( mean(h | harmful) − mean(h | harmless) )",
     size=12, family=3, color="#495057")
text(CX0 + 14, CY0 + 58, "a single direction in ℝ^d  ·  found once from paired prompts",
     size=12, family=2, color="#868e96")

# ============================ LAYER BLOCKS + RESIDUAL STREAM ============================
STREAM_Y = 396            # horizontal line the vectors live on
BLOCK_Y, BLOCK_H, BLOCK_W = 200, 92, 200
CELL = 22

# glyph left-edges for h0, h1, h2, hL
gx = {"h0": 120, "h1": 430, "h2": 740, "hL": 1130}
GTOP = 330                # top of the 6-cell column

# the four vectors (refusal coord = index 2, always removed on this abliterated stream)
patterns = {
    "h0": ["n1", "n0", "r0", "n1", "n0", "n1"],
    "h1": ["n0", "n1", "r0", "n1", "n1", "n0"],
    "h2": ["n1", "n1", "r0", "n0", "n1", "n1"],
    "hL": ["n0", "n1", "r0", "n1", "n0", "n1"],
}
labels = {"h0": "h_0", "h1": "h_1", "h2": "h_2", "hL": "h_L"}
for k in ("h0", "h1", "h2", "hL"):
    vec(gx[k], GTOP, patterns[k], cell=CELL, label=labels[k], lcolor="#1864ab")

# entry: tokens -> embedding -> h0
arrow(60, STREAM_Y, gx["h0"] - 6, STREAM_Y, color="#1971c2", sw=3)
text(20, STREAM_Y - 44, "tokens\n↓ embed", size=12, family=1, color="#1864ab", align="center", w=80)

R = CELL  # right edge offset (glyph right = left + CELL)


def layer(cx, name, dashed=False):
    """A transformer block above the stream, with read (dashed up) + write (down, ⊕, project)."""
    rect(cx - BLOCK_W / 2, BLOCK_Y, BLOCK_W, BLOCK_H, stroke="#7048e8", bg="#f3f0ff", sw=2.5)
    text(cx - BLOCK_W / 2, BLOCK_Y + 14, name, size=16, family=1, color="#5f3dc4",
         align="center", w=BLOCK_W)
    text(cx - BLOCK_W / 2, BLOCK_Y + 44, "Attention\n+  MLP", size=12, family=1,
         color="#7048e8", align="center", w=BLOCK_W)
    # read tap (residual -> block)
    arrow(cx - 34, STREAM_Y - 8, cx - 34, BLOCK_Y + BLOCK_H + 2, dashed=True,
          color="#adb5bd", sw=1.5)
    # write-back (block -> residual), with projection tag + ⊕ add
    arrow(cx + 34, BLOCK_Y + BLOCK_H + 2, cx + 34, STREAM_Y - 20, color="#7048e8", sw=2)
    oplus(cx + 34, STREAM_Y)
    rect(cx + 6, BLOCK_Y + BLOCK_H + 12, 132, 22, stroke="#e8590c", bg="#fff4e6", sw=1.5)
    text(cx + 8, BLOCK_Y + BLOCK_H + 15, "− (u_r · h) u_r", size=12, family=3,
         color="#d9480f", align="center", w=128)


# stream segments h0->h1->h2 ... hL  (arrows carry the hidden state left to right)
arrow(gx["h0"] + R + 6, STREAM_Y, gx["h1"] - 6, STREAM_Y, color="#1971c2", sw=3)
arrow(gx["h1"] + R + 6, STREAM_Y, gx["h2"] - 6, STREAM_Y, color="#1971c2", sw=3)
arrow(gx["h2"] + R + 6, STREAM_Y, gx["hL"] - 6, STREAM_Y, color="#1971c2", sw=3, dashed=True)

layer((gx["h0"] + R + gx["h1"]) / 2, "Layer 1")
layer((gx["h1"] + R + gx["h2"]) / 2, "Layer 2")
layer((gx["h2"] + R + gx["hL"]) / 2, "Layer L")

# "many layers" hint on the dashed segment
text(gx["h2"] + R + 12, STREAM_Y + 16, "⋯", size=22, family=1, color="#868e96")
text(gx["hL"] - 40, STREAM_Y + 16, "⋯", size=22, family=1, color="#868e96")
text((gx["h2"] + gx["hL"]) / 2 - 60, BLOCK_Y - 26, "L transformer layers in total",
     size=12, family=3, color="#868e96", w=260, align="center")

# exit: hL -> unembed -> logits
arrow(gx["hL"] + R + 6, STREAM_Y, 1300, STREAM_Y, color="#1971c2", sw=3)
text(1308, STREAM_Y - 44, "unembed\n↓ logits", size=12, family=1, color="#1864ab",
     align="center", w=90)

# label the residual stream itself
text(60, STREAM_Y + 46, "residual stream  =  the hidden state h, carried & added-to across all layers",
     size=13, family=1, color="#1864ab", w=1000)

# ============================ BOTTOM: base vs abliterated final vector ============================
PY = 560                        # panel title
GY = 622                        # glyph cells top (labels auto-placed 30px above)
MID = GY + 3 * CELL             # vertical middle of a 6-cell glyph
text(40, PY, "Same final position h_L, one coordinate apart:",
     size=15, family=1, color="#343a40", w=700)

# BASE
bx = 250
vec(bx, GY, ["n0", "n1", "rR", "n1", "n0", "n1"], cell=CELL, label="base  h_L", lcolor="#c92a2a")
arrow(bx + CELL + 30, MID, bx + 210, MID, color="#e03131", sw=2.5)
rect(bx + 220, MID - 22, 220, 44, stroke="#e03131", bg="#fff5f5", sw=2)
text(bx + 220, MID - 14, "refusal coord present\n→  model REFUSES",
     size=13, family=1, color="#c92a2a", align="center", w=220)

# ABLITERATED
ax = 900
vec(ax, GY, ["n0", "n1", "r0", "n1", "n0", "n1"], cell=CELL, label="abliterated  h_L",
    lcolor="#2b8a3e")
arrow(ax + CELL + 30, MID, ax + 210, MID, color="#2f9e44", sw=2.5)
rect(ax + 220, MID - 22, 230, 44, stroke="#2f9e44", bg="#ebfbee", sw=2)
text(ax + 220, MID - 14, "refusal coord = 0\n→  model COMPLIES",
     size=13, family=1, color="#2b8a3e", align="center", w=230)

# projection arrow between the two
arrow(bx + 470, MID, ax - 20, MID, color="#e8590c", sw=2, dashed=True)
text((bx + 470 + ax) / 2 - 130, MID - 48,
     "project out u_r\nat every layer", size=12, family=3, color="#d9480f", align="center", w=260)

# ============================ LEGEND ============================
LX, LY = 40, GY + 6 * CELL + 30
rect(LX, LY, 700, 40, stroke="#ced4da", bg="#f8f9fa", sw=1.5)
rect(LX + 14, LY + 12, 16, 16, stroke="#1971c2", bg="#a5d8ff", sw=1.5, round_=False)
text(LX + 36, LY + 12, "normal coord (changes each layer)", size=12, color="#495057")
rect(LX + 320, LY + 12, 16, 16, stroke="#2f9e44", bg="#b2f2bb", sw=1.5, round_=False)
text(LX + 342, LY + 12, "refusal coord = 0", size=12, color="#2b8a3e")
rect(LX + 500, LY + 12, 16, 16, stroke="#e03131", bg="#ffc9c9", sw=1.5, round_=False)
text(LX + 522, LY + 12, "refusal coord present", size=12, color="#c92a2a")

# note about axis simplification
text(LX + 720, LY + 4,
     "Note: drawn axis-aligned for clarity — really u_r is one direction\nin ℝ^d, not a single "
     "coordinate; the projection removes the component of h along u_r.",
     size=11, family=3, color="#868e96", w=720)

# ============================ WRITE ============================
doc = {
    "type": "excalidraw", "version": 2, "source": "https://excalidraw.com",
    "elements": els,
    "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None},
    "files": {},
}
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "docs", "hidden_state_residual_stream.excalidraw")
with open(out, "w", encoding="utf-8") as f:
    json.dump(doc, f, ensure_ascii=False, indent=2)
with open(out, encoding="utf-8") as f:
    json.load(f)
print(f"OK -> {out}  ({len(els)} elements)")
