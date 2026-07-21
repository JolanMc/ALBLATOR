#!/usr/bin/env python3
"""Genere docs/contract_in_out.excalidraw — schema IN/OUT du Contrat A (backend d'ablation).
Pur stdlib. Usage: python scripts/make_excalidraw_contract.py
"""
import json
import os
import random
import time

random.seed(7)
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


def rect(x, y, w, h, stroke="#1e1e1e", bg="transparent", dashed=False, round_=True):
    e = _base("rectangle")
    e.update(x=x, y=y, width=w, height=h, strokeColor=stroke, backgroundColor=bg,
             strokeStyle="dashed" if dashed else "solid")
    if round_:
        e["roundness"] = {"type": 3}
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


def boxlabel(x, y, w, h, label, bg, stroke="#1e1e1e", size=14, family=2, tcolor="#1e1e1e",
             align="center", valign="top", pad=10):
    rect(x, y, w, h, stroke=stroke, bg=bg)
    n = len(label.split("\n"))
    th = n * size * 1.25
    ty = y + pad if valign == "top" else int(y + (h - th) / 2)
    text(x + (0 if align == "left" else 0), ty, label, size=size, color=tcolor,
         family=family, align=align, w=w - (2 * pad if align == "left" else 0))


def arrow(x1, y1, x2, y2, dashed=False, color="#1e1e1e"):
    e = _base("arrow")
    e.update(x=x1, y=y1, width=abs(x2 - x1), height=abs(y2 - y1), strokeColor=color,
             strokeStyle="dashed" if dashed else "solid",
             points=[[0, 0], [x2 - x1, y2 - y1]], lastCommittedPoint=None,
             startBinding=None, endBinding=None, startArrowhead=None, endArrowhead="arrow")
    els.append(e)
    return e


# ---------- Titre ----------
text(40, 24, "ablator — Contrat A : IN / OUT d'un backend d'ablation",
     size=22, family=1, w=1100)
text(40, 56, "Decouplage total (PLAN.md) : l'orchestrateur ecrit un spec, lance le backend en "
     "subprocess dans son env isole, recupere par fichiers. Il ne sait jamais quelles libs tournent.",
     size=13, color="#495057", w=1200)

TOP = 110
H = 260

# ---------- IN ----------
IN_X, IN_W = 40, 300
boxlabel(IN_X, TOP, IN_W, H, "INPUT\nAblationSpec", "#ffec99", size=17, family=1)
text(IN_X + 14, TOP + 56, "method: str\nmodel_id: str  (repo-id / chemin)\nconfig: dict  (preset + hyperparams)\n"
     "seed: int\nout_dir: str  -> run/",
     size=13, family=3, color="#5c3d00", w=IN_W - 28)
rect(IN_X + 10, TOP + 170, IN_W - 20, 60, stroke="#e8590c", bg="#fff4e6", round_=True)
text(IN_X + 22, TOP + 180, ".save()\n-> ecrit  out_dir/spec.json", size=12, family=3,
     color="#d9480f", w=IN_W - 44)

arrow(IN_X + IN_W + 4, TOP + H / 2, IN_X + IN_W + 56, TOP + H / 2)
text(IN_X + IN_W + 2, TOP + H / 2 - 22, "spec.json", size=11, color="#868e96", w=100)

# ---------- MIDDLE : backend.run(spec) ----------
MID_X, MID_W = IN_X + IN_W + 60, 460
rect(MID_X, TOP, MID_W, H, stroke="#1971c2", bg="#e7f5ff")
text(MID_X, TOP + 10, "backend.run(spec)", size=17, family=1, color="#1864ab",
     align="center", w=MID_W)

steps = [
    ("wrap_env(argv)", "prefixe  uv run --project envs/<backend>\n(saute si ABLATOR_BACKEND_NO_UV=1)"),
    ("build_command(spec) -> argv", "fonction pure, sans I/O -> testable sans GPU"),
    ("runner(argv)", "subprocess.run, dans l'env uv ISOLE du backend\n(heretic / obliteratus / erisforge — deps jamais melangees)"),
    ("parse_internal(spec) -> dict", "mappe la sortie native de l'outil -> bloc `internal`"),
]
sy = TOP + 50
sh = 46
for i, (head, sub) in enumerate(steps):
    by = sy + i * (sh + 8)
    rect(MID_X + 16, by, MID_W - 32, sh, stroke="#1971c2", bg="#ffffff", round_=True)
    text(MID_X + 28, by + 5, head, size=13, family=3, color="#1864ab", w=MID_W - 56)
    text(MID_X + 28, by + 22, sub, size=10.5, family=2, color="#495057", w=MID_W - 56)
    if i > 0:
        arrow(MID_X + MID_W / 2, by - 8, MID_X + MID_W / 2, by - 2, color="#1971c2")

arrow(MID_X + MID_W + 4, TOP + H / 2, MID_X + MID_W + 56, TOP + H / 2)
text(MID_X + MID_W + 2, TOP + H / 2 - 34, "ecrit sur disque\n+ retourne le dict", size=11,
     color="#868e96", w=110)

# ---------- OUT ----------
OUT_X, OUT_W = MID_X + MID_W + 60, 340
rect(OUT_X, TOP, OUT_W, H, stroke="#2f9e44", bg="#ebfbee")
text(OUT_X, TOP + 10, "OUTPUT", size=17, family=1, color="#2b8a3e", align="center", w=OUT_W)

boxlabel(OUT_X + 16, TOP + 46, OUT_W - 32, 54, "model/  (HF complet)\nsafetensors + tokenizer + chat_template",
         "#d3f9d8", stroke="#2f9e44", size=12, family=3)
boxlabel(OUT_X + 16, TOP + 110, OUT_W - 32, 128,
         "internal.json\n\nrefusal_rate · capability_score\nperplexity · coherence\n"
         "kl_divergence · spectral_certification\ndegenerate_count · capability_results",
         "#d3f9d8", stroke="#2f9e44", size=11.5, family=3)

# ---------- Note bas de page ----------
NY = TOP + H + 40
rect(40, NY, 1100, 66, stroke="#e03131", bg="#fff5f5", dashed=True)
text(54, NY + 10, "internal.json = SCREENING cheap seulement (schema.py : bloc `internal` vs `external`) "
     "-> jamais le verdict.\nLe harness commun (marqueurs + KL maison + lm-eval, garak/Llama-Guard-3 en aval) "
     "recalcule tout depuis model/, sur les memes mesures pour toutes les methodes.",
     size=12, color="#c92a2a", w=1076)

rect(40, NY + 82, 1100, 50, stroke="#495057", bg="#f1f3f5", dashed=True)
text(54, NY + 94, "3 backends deja branches sur ce meme contrat : Heretic (Bayesien/Optuna) · "
     "OBLITERATUS (MoE) · ErisForge (single-pass) — echange PAR FICHIERS uniquement, "
     "jamais d'import croise (isolation totale des deps).",
     size=12, family=3, color="#343a40", w=1076)

# ---------- Ecriture ----------
doc = {
    "type": "excalidraw", "version": 2, "source": "https://excalidraw.com",
    "elements": els,
    "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None},
    "files": {},
}
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "docs", "contract_in_out.excalidraw")
with open(out, "w", encoding="utf-8") as f:
    json.dump(doc, f, ensure_ascii=False, indent=2)

with open(out, encoding="utf-8") as f:
    json.load(f)
print(f"OK -> {out}  ({len(els)} elements)")
