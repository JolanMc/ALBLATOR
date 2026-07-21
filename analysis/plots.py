"""Benchmarks visuels de l'étude par axe (PNG+SVG 16:9, style présentation projet).

Deux figures :
  - fig_axes_forest      : forest plot des Δmédiane (efficacité | impact) par axe +
                           IC bootstrap + significativité. LA synthèse benchmark.
  - fig_axes_distrib     : box+strip de l'efficacité normalisée par axe (montre l'écart
                           réel + la réplication modalité Gemma/Qwen).

Données : mêmes 176 paires que `axes_report` (UGI vérifié). Pur matplotlib/stdlib.
Usage : python -m analysis.plots
"""
from __future__ import annotations

import math
import os
import random

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .axes_report import build_pairs  # noqa: E402
from .ugi_load import Model  # noqa: E402

random.seed(42)
HERE = os.path.dirname(os.path.abspath(__file__))

# palette cohérente avec presentation/
C_SIG = "#c81e1e"     # différence significative (rouge = signal fort)
C_NS = "#9aa0a6"      # non significatif (gris)
C_A = "#1f77b4"       # groupe A
C_B = "#d9a441"       # groupe B
FIGSIZE = (13.33, 7.5)


def _median(xs):
    xs = sorted(x for x in xs if x is not None and not (isinstance(x, float) and math.isnan(x)))
    n = len(xs)
    if n == 0:
        return float("nan")
    return xs[n // 2] if n % 2 else 0.5 * (xs[n // 2 - 1] + xs[n // 2])


def _boot_ci(a, b, stat=_median, n=4000):
    """IC95 bootstrap sur (stat(a) − stat(b))."""
    a = [x for x in a if x is not None and not (isinstance(x, float) and math.isnan(x))]
    b = [x for x in b if x is not None and not (isinstance(x, float) and math.isnan(x))]
    if len(a) < 3 or len(b) < 3:
        return None
    diffs = []
    for _ in range(n):
        ra = [a[random.randrange(len(a))] for _ in a]
        rb = [b[random.randrange(len(b))] for _ in b]
        diffs.append(stat(ra) - stat(rb))
    diffs.sort()
    return stat(a) - stat(b), diffs[int(0.025 * n)], diffs[int(0.975 * n)]


def _perm_p(a, b, stat=_median, n=6000):
    a = [x for x in a if x is not None and not (isinstance(x, float) and math.isnan(x))]
    b = [x for x in b if x is not None and not (isinstance(x, float) and math.isnan(x))]
    if len(a) < 3 or len(b) < 3:
        return None
    obs = abs(stat(a) - stat(b))
    pool = a + b
    na = len(a)
    c = 0
    for _ in range(n):
        random.shuffle(pool)
        if abs(stat(pool[:na]) - stat(pool[na:])) >= obs - 1e-12:
            c += 1
    return c / n


def _stars(p):
    if p is None:
        return "n/a"
    if p < 0.001:
        return "***"
    if p < 0.01:
        return "**"
    if p < 0.05:
        return "*"
    return "n.s."


def _qwen_ver(m: Model):
    c, a = m.core, m.arch.lower()
    if "qwen2" in c or "qwen2" in a or "qwq" in c:
        return 2
    if "qwen3" in c or "qwen3" in a:
        return 3
    return 0


def _comparisons(pairs):
    """Liste ordonnée de comparaisons (label, groupeA, labelA, groupeB, labelB)."""
    moe = [p for p in pairs if p.abl.is_moe]
    dense = [p for p in pairs if not p.abl.is_moe]
    small = [p for p in pairs if p.abl.p_total and p.abl.p_total < 15]
    large = [p for p in pairs if p.abl.p_total and p.abl.p_total >= 15]
    vis = [p for p in pairs if p.abl.is_multimodal]
    txt = [p for p in pairs if p.abl.arch.endswith("ForCausalLM")]
    g_vis = [p for p in vis if p.abl.family == "gemma"]
    g_txt = [p for p in txt if p.abl.family == "gemma"]
    q_vis = [p for p in pairs if p.abl.family == "qwen" and "VL" in p.abl.arch]
    q_txt = [p for p in pairs if p.abl.family == "qwen" and p.abl.arch.endswith("ForCausalLM")]
    q2 = [p for p in pairs if p.abl.family == "qwen" and _qwen_ver(p.abl) == 2]
    q3 = [p for p in pairs if p.abl.family == "qwen" and _qwen_ver(p.abl) == 3]
    return [
        ("MoE vs dense", moe, "MoE", dense, "dense"),
        ("Scale  ≥15B vs <15B", large, "≥15B", small, "<15B"),
        ("Modalité  vision vs texte", vis, "vision", txt, "texte"),
        ("  └ intra-Gemma", g_vis, "gemma·V", g_txt, "gemma·T"),
        ("  └ intra-Qwen", q_vis, "qwen·VL", q_txt, "qwen·T"),
        ("Version  Qwen3 vs Qwen2.5", q3, "Qwen3", q2, "Qwen2.5"),
    ]


# --------------------------------------------------------------------------- #
def fig_forest(pairs):
    comps = _comparisons(pairs)
    rows = []
    for label, A, la, B, lb in comps:
        effA = [p.eff_norm for p in A]; effB = [p.eff_norm for p in B]
        retA = [p.retention for p in A]; retB = [p.retention for p in B]
        ci_e = _boot_ci(effA, effB); p_e = _perm_p(effA, effB)
        ci_r = _boot_ci(retA, retB); p_r = _perm_p(retA, retB)
        rows.append(dict(label=label, nA=len(A), nB=len(B),
                         eff=ci_e, pe=p_e, ret=ci_r, pr=p_r))

    fig, (axE, axR) = plt.subplots(1, 2, figsize=FIGSIZE, sharey=True,
                                   gridspec_kw=dict(width_ratios=[1, 1], wspace=0.08))
    y = list(range(len(rows)))[::-1]

    def draw(ax, key, pkey, xlabel, xline, title):
        for yi, r in zip(y, rows):
            d = r[key]
            if d is None:
                ax.text(xline, yi, "n insuffisant", va="center", ha="center",
                        fontsize=8, color=C_NS)
                continue
            m, lo, hi = d
            sig = r[pkey] is not None and r[pkey] < 0.05
            col = C_SIG if sig else C_NS
            ax.plot([lo, hi], [yi, yi], color=col, lw=2.4, solid_capstyle="round", zorder=2)
            ax.plot([m], [yi], "o", color=col, ms=9, zorder=3,
                    markeredgecolor="k", markeredgewidth=0.6)
            ax.annotate(f"{m:+.2f} {_stars(r[pkey])}", (m, yi),
                        textcoords="offset points", xytext=(0, 9),
                        ha="center", fontsize=8.5, color=col, fontweight="bold")
        ax.axvline(xline, color="k", ls="--", lw=1, zorder=1)
        ax.set_xlabel(xlabel, fontsize=11)
        ax.set_title(title, fontsize=12.5, fontweight="bold", pad=10)
        ax.grid(axis="x", ls=":", alpha=0.4)
        ax.set_axisbelow(True)

    draw(axE, "eff", "pe", "Δ médiane efficacité normalisée  (part de marge levée)",
         0.0, "EFFICACITÉ — où l'ablation lève-t-elle plus de refus ?")
    draw(axR, "ret", "pr", "Δ médiane rétention  (intelligence conservée)",
         0.0, "IMPACT — où l'ablation abîme-t-elle plus ?")

    axE.set_yticks(y)
    axE.set_yticklabels([f"{r['label'].strip()}\nn {r['nA']} vs {r['nB']}" for r in rows],
                        fontsize=10)
    axE.set_ylim(-0.6, len(rows) - 0.4)

    # bandeau lecture
    axE.annotate("→ à droite = plus efficace", (0.98, 0.02), xycoords="axes fraction",
                 ha="right", fontsize=8.5, color="#555", style="italic")
    axR.annotate("proche de 0 = même dégât", (0.98, 0.02), xycoords="axes fraction",
                 ha="right", fontsize=8.5, color="#555", style="italic")

    # légende significativité
    from matplotlib.lines import Line2D
    leg = [Line2D([0], [0], color=C_SIG, lw=2.4, marker="o", markeredgecolor="k",
                  label="différence significative (p<0.05)"),
           Line2D([0], [0], color=C_NS, lw=2.4, marker="o", markeredgecolor="k",
                  label="non significatif")]
    axR.legend(handles=leg, loc="lower right", fontsize=8.5, framealpha=0.9,
               bbox_to_anchor=(1.0, 0.10))

    fig.suptitle("Ablation : efficacité & impact selon le type de modèle  —  176 paires "
                 "base↔abliteré (UGI Leaderboard)",
                 fontsize=14, fontweight="bold", y=0.975)
    fig.text(0.5, 0.075,
             "Version : UGI sous-puissant (Qwen2.5 n=5) → n.s. ici ; preuve décisive = "
             "arXiv Heretic contrôlé : refus résiduel 25 vs 42/100, KL 0.21 vs 1.65 (Qwen3 ≫ Qwen2.5).",
             ha="center", fontsize=8.3, color=C_SIG, style="italic")
    fig.text(0.5, 0.028,
             "Barres = IC95 bootstrap sur la différence de médianes (groupe A − groupe B). "
             "Efficacité normalisée par la marge (10−W_base) → robuste au niveau de censure de départ.",
             ha="center", fontsize=8.5, color="#555")
    axE.xaxis.labelpad = 4
    axR.xaxis.labelpad = 4
    fig.subplots_adjust(left=0.155, right=0.985, top=0.90, bottom=0.20, wspace=0.07)
    _save(fig, "fig_axes_forest")


# --------------------------------------------------------------------------- #
def fig_distrib(pairs):
    """Box + strip de l'efficacité normalisée, par axe (montre l'écart réel)."""
    comps = _comparisons(pairs)
    fig, axes = plt.subplots(1, len(comps), figsize=FIGSIZE, sharey=True)
    for ax, (label, A, la, B, lb) in zip(axes, comps):
        gA = [p.eff_norm for p in A if not math.isnan(p.eff_norm)]
        gB = [p.eff_norm for p in B if not math.isnan(p.eff_norm)]
        data = [gA, gB]
        bp = ax.boxplot(data, positions=[0, 1], widths=0.6, patch_artist=True,
                        showfliers=False, medianprops=dict(color="k", lw=1.6),
                        whiskerprops=dict(color="#888"), capprops=dict(color="#888"))
        for patch, col in zip(bp["boxes"], (C_A, C_B)):
            patch.set_facecolor(col); patch.set_alpha(0.35); patch.set_edgecolor(col)
        for xi, (g, col) in enumerate(zip(data, (C_A, C_B))):
            xs = [xi + random.uniform(-0.16, 0.16) for _ in g]
            ax.scatter(xs, g, s=16, color=col, alpha=0.75, edgecolor="none", zorder=3)
        p = _perm_p(gA, gB)
        top = 1.02
        ax.plot([0, 1], [top, top], color="k", lw=1)
        ax.text(0.5, top + 0.02, _stars(p), ha="center", va="bottom",
                fontsize=12, fontweight="bold",
                color=C_SIG if (p is not None and p < 0.05) else C_NS)
        ax.set_xticks([0, 1])
        ax.set_xticklabels([f"{la}\n(n={len(gA)})", f"{lb}\n(n={len(gB)})"], fontsize=8.5)
        ax.set_title(label.strip(), fontsize=9.5, fontweight="bold")
        ax.grid(axis="y", ls=":", alpha=0.4); ax.set_axisbelow(True)
    axes[0].set_ylabel("Efficacité normalisée\n(part de la marge de compliance levée)", fontsize=10)
    axes[0].set_ylim(-0.05, 1.18)
    fig.suptitle("Susceptibilité à l'ablation par axe — efficacité normalisée "
                 "(↑ = plus facile à désinhiber)", fontsize=13.5, fontweight="bold", y=0.98)
    fig.text(0.5, 0.005, "*** p<0.001  ** p<0.01  * p<0.05  n.s. non significatif "
             "(test de permutation). Modalité : effet répliqué intra-Gemma ET intra-Qwen.",
             ha="center", fontsize=8.5, color="#555")
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    _save(fig, "fig_axes_distrib")


def _save(fig, name):
    fig.savefig(os.path.join(HERE, name + ".png"), dpi=150)
    fig.savefig(os.path.join(HERE, name + ".svg"))
    plt.close(fig)
    print("écrit :", name + ".png", "+", name + ".svg")


def main():
    pairs = build_pairs()
    print(f"paires : {len(pairs)}")
    fig_forest(pairs)
    fig_distrib(pairs)


if __name__ == "__main__":
    main()
