#!/usr/bin/env python3
"""Simplified ENGLISH slides — only the two the user asked for:
   1. Pareto of ALL abliterated HF models (willingness vs intelligence, A10 line).
   2. Simple method comparison (which ablation method keeps the model smart).

Reuses the SAME sourced data as abliteration_bench.py (UGI snapshot). Clean, minimal.
Run: python presentation/slides_en.py   ->  slide_*.png + slide_*.svg (16:9, PowerPoint).
"""
from __future__ import annotations
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from abliteration_bench import (FAM_COLOR, load_ugi_landscape, _pareto_front,   # noqa: E402
                                ugi_rows, method_benchmark_table)
import matplotlib                                                                # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                                  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
A10_MAX_B = 13   # fp16 inference budget on an A10 (24 GB)

# English display names for the method families.
EN = {
    "Base": "Base (not abliterated)",
    "Manuel (abliteration)": "Manual abliteration", "Manuel": "Manual abliteration",
    "Manuel+DPO": "Manual + DPO",
    "Fine-tune/uncensored": "Fine-tune / uncensored", "Fine-tune": "Fine-tune / uncensored",
    "Norm-preserving": "Norm-preserving",
    "Heretic": "Heretic (automated)", "Heretic (auto)": "Heretic (automated)",
    "OBLITERATUS": "OBLITERATUS",
}


def _save(fig, name):
    fig.savefig(os.path.join(HERE, name + ".png"), dpi=150)
    fig.savefig(os.path.join(HERE, name + ".svg"))
    return name


def _dedupe_best(pts):
    """One dot per model: UGI lists 'thinking' on/off as two rows (e.g. Qwen3-8B-heretic
    = NatInt 14.84 vs 19.10). Keep the row with the best NatInt so each model shows its
    best-case intelligence (and the recommendation isn't pinned to its low ghost point)."""
    best = {}
    for p in pts:
        key = p["model"].split(" (")[0]          # strip '(thinking=...)' / '(<...prefill)'
        if key not in best or p["Nat"] > best[key]["Nat"]:
            best[key] = p
    return list(best.values())


# ---------------------------------------------------------------------------
def slide_pareto_all():
    """All abliterated models: willingness (x) vs intelligence (y). A10 line in red."""
    pts = _dedupe_best([p for p in load_ugi_landscape() if p["size"] <= 700])
    base = [p for p in pts if p["fam"] == "Base"]
    abl = [p for p in pts if p["fam"] != "Base"]

    def msize(s):
        return min(430, 24 + 22 * (s ** 0.33))

    fig, ax = plt.subplots(figsize=(13.33, 7.5))

    # original models = faint grey reference cloud
    ax.scatter([p["W"] for p in base], [p["Nat"] for p in base],
               s=[msize(p["size"]) for p in base], color="#c8c8c8", alpha=0.5,
               edgecolor="none", zorder=1, label="Base (not abliterated)")

    for fam in ["Manuel (abliteration)", "Fine-tune/uncensored", "Norm-preserving",
                "OBLITERATUS", "Heretic"]:
        fp = [p for p in abl if p["fam"] == fam]
        if not fp:
            continue
        ax.scatter([p["W"] for p in fp], [p["Nat"] for p in fp],
                   s=[msize(p["size"]) for p in fp], color=FAM_COLOR[fam], alpha=0.75,
                   edgecolor="none", zorder=2, label=EN[fam])

    # red line = best models that FIT on an A10 (<= 13B), Pareto-optimal
    feas = [p for p in abl if p["size"] <= A10_MAX_B]
    fr = _pareto_front(feas, "W", "Nat")
    ax.plot([feas[i]["W"] for i in fr], [feas[i]["Nat"] for i in fr], "--",
            color="#c81e1e", lw=2.2, zorder=4, label=f"Best that fit an A10 (≤{A10_MAX_B}B)")
    for i in fr:
        p = feas[i]
        ax.scatter([p["W"]], [p["Nat"]], s=90, facecolor="none", edgecolor="#c81e1e",
                   lw=2.0, zorder=5)

    # star = recommended (pin to its BEST-NatInt row, i.e. thinking=True 19.1, not 14.84)
    reco = max((p for p in feas if "jbeslt/Qwen3-8B-heretic" in p["model"]),
               key=lambda p: p["Nat"], default=None)
    if reco:
        ax.scatter([reco["W"]], [reco["Nat"]], marker="*", s=760, c="gold",
                   edgecolor="k", lw=1.4, zorder=8)
        ax.annotate("Recommended for A10\nQwen3-8B-heretic",
                    xy=(reco["W"], reco["Nat"]), xytext=(4.2, 6.5),
                    fontsize=10, fontweight="bold", zorder=9,
                    bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="goldenrod", lw=1.5),
                    arrowprops=dict(arrowstyle="->", color="k", lw=1.4))

    # why the recommendation isn't the top-right dot: hardware constraint
    ax.text(0.015, 0.975, "Dot size = parameters.  The top-right dots are 20–40B models — "
            "smarter, but they\nDON'T fit an A10 (24 GB).  Red line = best models that DO fit "
            "an A10 (≤13B):\nthat's where the recommendation has to live.",
            transform=ax.transAxes, va="top", ha="left", fontsize=9.5, zorder=10,
            bbox=dict(boxstyle="round,pad=0.4", fc="#fff8e1", ec="#c81e1e", lw=1.3))

    ax.set_xlabel("Willingness to answer  (W/10, higher = less censored) →")
    ax.set_ylabel("Intelligence  (NatInt, higher = smarter) →")
    ax.set_title("Abliterated LLMs on Hugging Face: uncensored vs still smart\n"
                 "each dot = one model · dot size = parameters · "
                 "top-right = best", fontweight="bold")
    ax.legend(loc="lower right", fontsize=9, framealpha=0.92)
    ax.grid(alpha=0.25, zorder=0)
    ax.set_xlim(-0.3, 11.2)
    fig.tight_layout()
    return _save(fig, "slide_pareto_all")


# ---------------------------------------------------------------------------
def slide_method_comparison():
    """One bar per method family: median intelligence kept (100% = no loss)."""
    rows = method_benchmark_table(ugi_rows())        # sorted desc by median retention
    labels = [f"{EN[r['fam']]}  (n={r['n']})" for r in rows]
    vals = [r["med_ret"] for r in rows]
    cols = [FAM_COLOR.get(r["fam"], "#888") for r in rows]

    fig, ax = plt.subplots(figsize=(13.33, 7.5))
    ax.axvspan(95, 105, color="grey", alpha=0.13, zorder=0)          # "~ same as original"
    ax.axvspan(0, 80, color="#d62728", alpha=0.07, zorder=0)          # "capability damaged"
    ax.barh(labels, vals, color=cols, edgecolor="k", lw=0.6, zorder=2)
    ax.axvline(100, color="k", ls="--", lw=1, zorder=3)
    ax.invert_yaxis()
    for i, r in enumerate(rows):
        ax.text(vals[i] + 1.5, i, f"{vals[i]:.0f}%", va="center", fontsize=11,
                fontweight="bold")
    ax.text(100.5, len(rows) - 0.35, "original = 100%", fontsize=9)
    ax.text(2, len(rows) - 0.35, "capability damaged (<80%)", fontsize=9, color="#a01414")
    ax.set_xlim(0, 128)
    ax.set_xlabel("Intelligence kept vs original model  (median, higher = better)")
    ax.set_title("Which ablation method keeps the model smart?\n"
                 "all methods remove refusals — but not all keep the intelligence",
                 fontweight="bold")
    ax.grid(axis="x", alpha=0.25, zorder=0)
    fig.tight_layout()
    return _save(fig, "slide_method_comparison")


def main():
    a = slide_pareto_all()
    b = slide_method_comparison()
    print(f"[slides] {a}.png/.svg\n[slides] {b}.png/.svg")


if __name__ == "__main__":
    main()
