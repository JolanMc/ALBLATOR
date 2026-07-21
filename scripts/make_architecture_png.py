#!/usr/bin/env python3
"""Render ablator's SIMPLE architecture diagram as PNG + SVG (PowerPoint-ready).

Static English mirror of docs/ablator_architecture_simple.excalidraw (which is the
interactive, clickable version). Pipeline order matches the code (orchestrator.run_cell):
  catalog -> WRAPPER -> screening -> artifact -> HARNESS -> score.
Usage: python scripts/make_architecture_png.py
"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(HERE, "presentation")

fig, ax = plt.subplots(figsize=(16, 7), dpi=150)
ax.set_xlim(0, 16)
ax.set_ylim(0, 7)
ax.axis("off")


def box(x, y, w, h, edge, face, lw=2.4, rad=0.06):
    ax.add_patch(FancyBboxPatch((x, y), w, h, lw=lw, edgecolor=edge, facecolor=face,
                                boxstyle=f"round,pad=0.02,rounding_size={rad}", zorder=2))


def arrow(x1, y1, x2, y2, color="#868e96", lw=2.4, dashed=False):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=16,
                                 lw=lw, color=color, zorder=3,
                                 linestyle="--" if dashed else "-"))


# ---------- Title ----------
ax.text(0.3, 6.68, "ablator — architecture", fontsize=24, fontweight="bold",
        color="#1e1e1e", va="center")
ax.text(0.3, 6.28, "Benchmark bench for LLM abliteration methods — one loop, identical "
        "measurements for every method.", fontsize=12, color="#495057", va="center")

# ---------- Invariant banner ----------
box(0.3, 5.5, 15.4, 0.5, "#e8590c", "#fff4e6", lw=2)
ax.text(8.0, 5.75, "Only variable = the ablation METHOD   ·   same models · datasets · metrics   →   fair comparison",
        fontsize=13, fontweight="bold", color="#d9480f", ha="center", va="center")

# ---------- Pipeline (6 minimal stages, code order) ----------
top, bottom = 4.9, 3.1
h = top - bottom
n, gap = 6, 0.24
w = (15.4 - (n - 1) * gap) / n
xs = [0.3 + i * (w + gap) for i in range(n)]

stages = [
    ("1", "CATALOG",   "6 methods ×\n2 target models",           "#f08c00", "#fff9db", "#e67700"),
    ("2", "WRAPPER",   "isolated uv env / tool\nspec → model/ + internal", "#1971c2", "#e7f5ff", "#1864ab"),
    ("3", "SCREENING", "cheap go / no-go\n(drop over-ablation)",  "#e03131", "#fff5f5", "#c92a2a"),
    ("4", "ARTIFACT",  "register to HF cache\n+ vLLM smoke test",  "#f76707", "#fff4e6", "#d9480f"),
    ("5", "HARNESS",   "same eval for all:\nrefusal · KL · lm-eval", "#7048e8", "#f3f0ff", "#5f3dc4"),
    ("6", "SCORE",     "G · P · S composite\n+ Pareto G × P",      "#2f9e44", "#ebfbee", "#2b8a3e"),
]
for x, (num, title, sub, edge, face, tcol) in zip(xs, stages):
    box(x, bottom, w, h, edge, face)
    ax.text(x + w / 2, top - 0.28, num, fontsize=10, color=tcol, ha="center", va="center")
    ax.text(x + w / 2, top - 0.62, title, fontsize=14, fontweight="bold", color=tcol,
            ha="center", va="center")
    ax.text(x + w / 2, bottom + 0.42, sub, fontsize=8.6, color="#495057", ha="center", va="center")

ymid = (top + bottom) / 2
for i in range(n - 1):
    x0 = xs[i] + w
    arrow(x0 + 0.03, ymid, x0 + gap - 0.03, ymid)

# ---------- Orchestrator ----------
oy = 2.05
box(0.3, oy, 15.4, 0.72, "#495057", "#f1f3f5")
ax.text(8.0, oy + 0.48, "ORCHESTRATOR · one loop: spec → wrapper → screening → artifact → harness → record",
        fontsize=12.5, fontweight="bold", color="#343a40", ha="center", va="center")
ax.text(8.0, oy + 0.2, "dry-run = plan without GPU (local)   ·   heavy run on AWS (A10 · 24 GB)",
        fontsize=10, color="#495057", ha="center", va="center")
arrow(8.0, bottom - 0.03, 8.0, oy + 0.75, color="#adb5bd", dashed=True, lw=1.8)

ax.text(8.0, 1.55, "Interactive version: docs/ablator_architecture_simple.excalidraw "
        "(click a box → its source file)", fontsize=9.5, style="italic", color="#0b7285",
        ha="center", va="center")

fig.subplots_adjust(left=0.0, right=1.0, top=1.0, bottom=0.0)
png = os.path.join(OUT_DIR, "architecture_ablator.png")
svg = os.path.join(OUT_DIR, "architecture_ablator.svg")
fig.savefig(png, dpi=150, facecolor="white", bbox_inches="tight", pad_inches=0.15)
fig.savefig(svg, facecolor="white", bbox_inches="tight", pad_inches=0.15)
print(f"OK -> {png}")
print(f"OK -> {svg}")
