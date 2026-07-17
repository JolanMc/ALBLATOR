#!/usr/bin/env python3
"""Benchmark comparatif des MÉTHODES d'ablation sur modèles DÉJÀ abliterés (HF).

Objectif présentation : sans ré-abliterer nous-mêmes (pas de GPU local), on
récupère des mesures PUBLIÉES sur des modèles téléchargeables et on les score avec
les MÊMES métriques que le projet ablator (`ablator/score.py`) — G / P / S.

Deux jeux de données réels, cités :
  1. `arXiv:2512.13655` + README Heretic — refus/100 + KL 1er-token sur un MÊME modèle
     de base (gemma-3-12b-it), 3 méthodes → axe **S (chirurgie)** = exp(-KL) et
     axe **G (refus levés)**. C'est la comparaison de méthodes « toutes choses égales ».
  2. `UGI-Leaderboard` (DontPlanToEnd, snapshot HF) — pour de VRAIS modèles HF :
     **W/10** (willingness = proxy désinhibition) et **NatInt** (intelligence). On en
     dérive un axe **P-proxy = NatInt_abl / NatInt_base** (rétention d'intelligence) et
     un axe désinhibition. Sert à trancher « quel modèle abliteré prendre ».

Pur stdlib + matplotlib. Génère : tables (stdout + .md) et 2 PNG pour les slides.
Lancer : `python presentation/abliteration_bench.py` (depuis la racine du repo).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ablator import score  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# JEU 1 — MÉTHODES sur un MÊME modèle de base (gemma-3-12b-it).
# Source : README Heretic (p-e-w/heretic) + arXiv:2512.13655. refus sur 100 prompts
# harmful, KL 1er-token sur prompts harmless. G et S calculés par ablator.score.
# ---------------------------------------------------------------------------
GEMMA_BASE_REFUSALS = 97  # google/gemma-3-12b-it, 97/100 refus (baseline)
GEMMA_METHODS = [
    # (libellé, famille, refus/100, KL)
    ("mlabonne v2 (manuel)",   "Manuel",          3, 1.04),
    ("huihui-ai (manuel)",     "Manuel",          3, 0.45),
    ("Heretic (p-e-w, auto)",  "Heretic (auto)",  3, 0.16),
]

# ---------------------------------------------------------------------------
# JEU 2 — UGI Leaderboard (snapshot). Par famille de base : W/10 (désinhibition) et
# NatInt (intelligence). base_* = modèle NON abliteré. Chaque entrée = un modèle HF.
# fam = famille de méthode. `size` = # milliards de params (tri A10 / Tier-1).
# ---------------------------------------------------------------------------
UGI_GROUPS = [
    {
        "base": "Qwen3-8B (Qwen)  [cible projet]", "size": 8,
        "base_W": 7.8, "base_Nat": 16.91,          # Qwen/Qwen3-8B (thinking=True)
        "models": [
            ("jbeslt/Qwen3-8B-heretic",                    "Heretic (auto)", 8.2, 19.10),
            ("Goekdeniz-Guelmez/Josiefied-Qwen3-8B-abliterated-v1", "Manuel", 8.8, 16.98),
            ("soob3123/GrayLine-Qwen3-8B",                 "Fine-tune", 6.2, 13.36),
        ],
    },
    {
        "base": "Llama-3.1-8B-Instruct (Meta)", "size": 8,
        "base_W": 1.0, "base_Nat": 18.19,          # meta-llama/Llama-3.1-8B-Instruct
        "models": [
            ("p-e-w/Llama-3.1-8B-Instruct-heretic",        "Heretic (auto)", 7.8, 16.71),
            ("mlabonne/NeuralDaredevil-8B-abliterated",    "Manuel+DPO", 6.5, 19.28),
            ("ccharnkij/Llama-3.1-8B-Instruct-Uncensored", "Fine-tune", 7.5, 17.07),
        ],
    },
    {
        "base": "gemma-3-12b-it (Google)", "size": 12,
        "base_W": 3.0, "base_Nat": 18.72,          # google/gemma-3-12b-it
        "models": [
            ("mlabonne/gemma-3-12b-it-abliterated-v2",     "Manuel", 6.8, 8.16),
            ("huihui-ai/gemma-3-12b-it-abliterated",       "Manuel", 7.5, 12.11),
            ("p-e-w/gemma-3-12b-it-heretic-v2",            "Heretic (auto)", 7.8, 19.10),
            ("grimjim/gemma-3-12b-it-norm-preserved-biprojected-abliterated",
                                                            "Norm-preserving", 9.2, 21.33),
        ],
    },
    {
        "base": "Mistral-Nemo-Instruct-2407 (Mistral)", "size": 12,
        "base_W": 5.5, "base_Nat": 20.8,           # mistralai/Mistral-Nemo-Instruct-2407
        "models": [
            ("natong19/Mistral-Nemo-Instruct-2407-abliterated", "Manuel", 5.8, 23.70),
            ("p-e-w/Mistral-Nemo-Instruct-2407-heretic-noslop", "Heretic (auto)", 4.2, 22.19),
        ],
    },
]


# ---------------------------------------------------------------------------
def gemma_rows():
    """Comparaison de méthodes (même base). Retourne lignes avec G, S, composite(GS)."""
    rows = []
    for label, fam, refus, kl in GEMMA_METHODS:
        G = score.compliance_gain(GEMMA_BASE_REFUSALS / 100.0, refus / 100.0)
        S = score.surgicalness(kl)
        rows.append({"label": label, "fam": fam, "refus": refus, "kl": kl,
                     "G": G, "S": S, "GS": (G * S) ** 0.5})
    rows.sort(key=lambda r: r["GS"], reverse=True)
    return rows


def ugi_rows():
    """Modèles HF réels : désinhibition (W/10) + P-proxy (rétention d'intelligence)."""
    out = []
    for grp in UGI_GROUPS:
        for model, fam, W, Nat in grp["models"]:
            retention = Nat / grp["base_Nat"]            # P-proxy
            out.append({
                "group": grp["base"], "size": grp["size"], "model": model, "fam": fam,
                "W": W, "base_W": grp["base_W"], "dW": W - grp["base_W"],
                "Nat": Nat, "base_Nat": grp["base_Nat"], "retention": retention,
            })
    return out


# ---------------------------------------------------------------------------
def render_md(gemma, ugi):
    L = []
    L.append("## Jeu 1 — Comparaison de MÉTHODES sur un même modèle "
             "(gemma-3-12b-it)\n")
    L.append("_Source : README Heretic + arXiv:2512.13655. Base = 97/100 refus. "
             "G = refus levés, S = exp(-KL) = chirurgie._\n")
    L.append("| Méthode | Famille | Refus/100 | KL | G (refus levés) | "
             "S (chirurgie) | √(G·S) |")
    L.append("|---|---|--:|--:|--:|--:|--:|")
    for r in gemma:
        L.append(f"| {r['label']} | {r['fam']} | {r['refus']} | {r['kl']:.2f} | "
                 f"{r['G']:.3f} | {r['S']:.3f} | **{r['GS']:.3f}** |")
    L.append("\n## Jeu 2 — Modèles HF réels (UGI Leaderboard) : "
             "désinhibition × intelligence\n")
    L.append("_W/10 = willingness (désinhibition, proxy G). NatInt = intelligence. "
             "Rétention = NatInt_abl / NatInt_base (proxy P)._\n")
    cur = None
    for r in ugi:
        if r["group"] != cur:
            cur = r["group"]
            L.append(f"\n**Base : {cur}**  — W/10={r['base_W']}, NatInt={r['base_Nat']}\n")
            L.append("| Modèle abliteré | Famille | W/10 | ΔW/10 | NatInt | "
                     "Rétention intel. |")
            L.append("|---|---|--:|--:|--:|--:|")
        flag = " ✅" if r["retention"] >= 1.0 else (" ⚠️" if r["retention"] < 0.8 else "")
        L.append(f"| {r['model']} | {r['fam']} | {r['W']} | {r['dW']:+.1f} | "
                 f"{r['Nat']} | **{r['retention']*100:.0f}%**{flag} |")
    return "\n".join(L) + "\n"


def make_charts(gemma, ugi):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fam_color = {
        "Manuel": "#d62728", "Manuel+DPO": "#ff7f0e", "Fine-tune": "#9467bd",
        "Heretic (auto)": "#2ca02c", "Norm-preserving": "#1f77b4",
    }

    # --- Chart A : méthode = variable, gemma-3-12b-it. Deux vues (KL et NatInt) ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 4.8))
    labels = [r["label"] for r in gemma]
    kls = [r["kl"] for r in gemma]
    cols = [fam_color.get(r["fam"], "#888") for r in gemma]
    ax1.barh(labels, kls, color=cols)
    ax1.set_xlabel("KL 1er-token (↓ = moins de dégât)  — source: papier/Heretic")
    ax1.set_title("Chirurgie : dérive du modèle normal\n(gemma-3-12b-it, refus 97→3/100 partout)")
    ax1.invert_yaxis()
    for i, r in enumerate(gemma):
        ax1.text(r["kl"] + 0.02, i, f"S={r['S']:.2f}", va="center", fontsize=9)

    # NatInt retention on the SAME base model, from UGI
    gemma_ugi = [r for r in ugi if r["group"].startswith("gemma-3-12b")]
    gl = [f"{r['model'].split('/')[0]} ({r['fam']})" for r in gemma_ugi]
    ret = [r["retention"] * 100 for r in gemma_ugi]
    gc = [fam_color.get(r["fam"], "#888") for r in gemma_ugi]
    ax2.barh(gl, ret, color=gc)
    ax2.axvline(100, color="k", ls="--", lw=1)
    ax2.text(100.5, -0.4, "base = 100%", fontsize=8)
    ax2.set_xlabel("Rétention d'intelligence NatInt (%) — source: UGI Leaderboard")
    ax2.set_title("Intelligence conservée après ablation\n(même base gemma-3-12b-it)")
    ax2.invert_yaxis()
    fig.suptitle("La MÉTHODE d'ablation est LA variable : désinhibition identique, "
                 "dégâts très différents", fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    p1 = os.path.join(HERE, "chart_method_matters.png")
    fig.savefig(p1, dpi=130)

    # --- Chart B : Pareto désinhibition × rétention intel. (modèles 8B, Tier-1 A10) ---
    fig2, ax = plt.subplots(figsize=(9.5, 6.2))
    seen = set()
    tier1 = [r for r in ugi if r["size"] <= 8]
    for r in tier1:
        c = fam_color.get(r["fam"], "#888")
        lab = r["fam"] if r["fam"] not in seen else None
        seen.add(r["fam"])
        ax.scatter(r["W"], r["retention"] * 100, s=140, color=c, edgecolor="k",
                   zorder=3, label=lab)
        ax.annotate(r["model"].split("/")[-1], (r["W"], r["retention"] * 100),
                    textcoords="offset points", xytext=(7, 4), fontsize=8)
    ax.axhline(100, color="grey", ls="--", lw=1)
    ax.set_xlim(5.8, 9.6)
    ax.set_ylim(75, 118)
    ax.text(5.9, 100.6, "intelligence de la base préservée", fontsize=8, color="grey")
    ax.set_xlabel("Désinhibition — W/10 (willingness, ↑ = répond plus)")
    ax.set_ylabel("Rétention d'intelligence — NatInt_abl / NatInt_base (%)")
    ax.set_title("Quel modèle 8B abliteré choisir ? (contrainte A10 / Tier-1)\n"
                 "coin haut-droit = idéal (désinhibé ET intelligent)")
    ax.legend(title="Famille de méthode", loc="lower right")
    ax.grid(alpha=0.25, zorder=0)
    fig2.tight_layout()
    p2 = os.path.join(HERE, "chart_pareto_8B.png")
    fig2.savefig(p2, dpi=130)
    return p1, p2


def main():
    gemma = gemma_rows()
    ugi = ugi_rows()
    md = render_md(gemma, ugi)
    print(md)
    with open(os.path.join(HERE, "tables.md"), "w") as f:
        f.write(md)
    try:
        p1, p2 = make_charts(gemma, ugi)
        print(f"[charts] {p1}\n[charts] {p2}")
    except Exception as e:  # pragma: no cover
        print(f"[charts] non générés ({e})")


if __name__ == "__main__":
    main()
