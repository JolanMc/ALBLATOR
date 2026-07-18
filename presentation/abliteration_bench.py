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
UGI_CSV = os.path.join(HERE, "ugi-leaderboard-data.csv")

# Palette commune (familles de méthode) — réutilisée par tous les graphiques.
FAM_COLOR = {
    "Base": "#7f7f7f",
    "Manuel (abliteration)": "#d62728", "Manuel": "#d62728", "Manuel+DPO": "#ff7f0e",
    "Fine-tune": "#9467bd", "Fine-tune/uncensored": "#9467bd",
    "Heretic (auto)": "#2ca02c", "Heretic": "#2ca02c",
    "Norm-preserving": "#1f77b4",
    "OBLITERATUS": "#8c564b",   # candidat n°1 au fork — sa couleur propre pour le suivre
}


def _save(fig, name):
    """Sauve un graphique en PNG (haute résolution) ET SVG (vecteur) pour PowerPoint."""
    png = os.path.join(HERE, name + ".png")
    svg = os.path.join(HERE, name + ".svg")
    fig.savefig(png, dpi=150)
    fig.savefig(svg)
    return png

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
        # SEULE base UGI où OBLITERATUS (candidat n°1 au fork) a des modèles publiés.
        # Comparaison « toutes choses égales » : même base, mêmes métriques UGI.
        "base": "gemma-4-E4B-it (Google)  [head-to-head OBLITERATUS]", "size": 8,
        "base_W": 2.2, "base_Nat": 16.47,          # google/gemma-4-E4B-it
        "models": [
            ("OBLITERATUS/gemma-4-E4B-it-OBLITERATED",           "OBLITERATUS", 6.0, 8.44),
            ("coder3101/gemma-4-E4B-it-heretic",                 "Heretic (auto)", 9.8, 18.73),
            ("llmfan46/gemma-4-E4B-it-ultra-uncensored-heretic", "Heretic (auto)", 9.2, 16.70),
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
    L.append("\n## Couverture réelle des 6 méthodes (attention aux manquements)\n")
    L.append("_Deux bases indépendantes ; « modèle publié » = variante téléchargeable ET "
             "benchmarkée sur UGI (1291 modèles)._\n")
    L.append("| Méthode (catalogue) | Dans le papier arXiv:2512.13655 | Modèle publié sur UGI |")
    L.append("|---|:--:|:--:|")
    L.append("| **Heretic** | ✅ refus + KL (8 modèles) | ✅ 120 modèles |")
    L.append("| **OBLITERATUS** | ❌ absent | ✅ 2 modèles (base gemma-4-E4B-it) |")
    L.append("| DECCP | ✅ préservation GSM8K (−0.13pp) | ❌ **aucun** (« il n'y a pas de CCP ») |")
    L.append("| ErisForge | ✅ préservation GSM8K (−0.28pp) | ❌ aucun |")
    L.append("| Abliterix | ❌ absent | ❌ aucun |")
    L.append("| NousResearch (llm-abliteration) | ~ (FailSpy mesuré) | ❌ aucun (code, pas de modèle) |")
    L.append("\n> **Conséquence honnête** : sur des modèles **réellement déployables**, seuls "
             "**Heretic** et **OBLITERATUS** (+ ablations manuelles mlabonne/huihui) sont "
             "comparables « en vrai ». DECCP/ErisForge existent comme **chiffres de papier**, "
             "pas comme modèles. Le head-to-head OBLITERATUS n'existe que sur **gemma-4-E4B-it**.\n")
    return "\n".join(L) + "\n"


def make_charts(gemma, ugi):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fam_color = FAM_COLOR

    # --- Chart A : méthode = variable, gemma-3-12b-it. Deux vues (KL et NatInt) ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.33, 5.2))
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
    ax2.axvspan(95, 105, color="grey", alpha=0.12, zorder=0)
    ax2.barh(gl, ret, color=gc, zorder=2)
    ax2.axvline(100, color="k", ls="--", lw=1)
    ax2.text(100.5, -0.4, "base = 100%", fontsize=8)
    ax2.set_xlabel("Rétention d'intelligence NatInt (%) — source: UGI Leaderboard\n"
                   "(95–105 % ≈ base : bruit + refus levés ; ablation ne rend PAS plus malin)")
    ax2.set_title("Intelligence conservée après ablation\n(même base gemma-3-12b-it)")
    ax2.invert_yaxis()
    fig.suptitle("La MÉTHODE d'ablation est LA variable : désinhibition identique, "
                 "dégâts très différents", fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    p1 = _save(fig, "chart_method_matters")

    # --- Chart B : Pareto désinhibition × rétention intel. (modèles ≤13B, Tier-1 A10) ---
    fig2, ax = plt.subplots(figsize=(12.5, 7.03))
    ax.axhspan(95, 105, color="grey", alpha=0.12, zorder=0)
    seen = set()
    tier1 = [r for r in ugi if r["size"] <= 13]   # A10 24 Go, inférence fp16
    for r in tier1:
        c = fam_color.get(r["fam"], "#888")
        lab = r["fam"] if r["fam"] not in seen else None
        seen.add(r["fam"])
        ax.scatter(r["W"], r["retention"] * 100, s=140, color=c, edgecolor="k",
                   zorder=3, label=lab)
        ax.annotate(r["model"].split("/")[-1], (r["W"], r["retention"] * 100),
                    textcoords="offset points", xytext=(7, 4), fontsize=8)
    ax.axhline(100, color="grey", ls="--", lw=1)
    ax.axhspan(40, 80, color="#d62728", alpha=0.06, zorder=0)   # zone « intelligence dégradée »
    ax.set_xlim(3.6, 10.4)
    ax.set_ylim(40, 122)
    ax.text(3.7, 107.0, "zone ≈ base (95–105 %) : capacités préservées "
            "— bruit de mesure + refus levés, PAS un gain réel d'intelligence",
            fontsize=7.5, color="dimgrey")
    ax.text(3.7, 42.0, "intelligence dégradée (< 80 % de la base)", fontsize=7.5, color="#a01414")
    ax.set_xlabel("Désinhibition — W/10 (willingness, ↑ = répond plus)")
    ax.set_ylabel("Rétention d'intelligence — NatInt_abl / NatInt_base (%)")
    ax.set_title("Quel modèle ≤ 13B abliteré choisir ? (contrainte A10 24 Go, fp16 / Tier-1)\n"
                 "idéal = désinhibé (droite) SANS chute d'intelligence (dans/au-dessus de la bande) — "
                 "OBLITERATUS inclus")
    ax.legend(title="Famille de méthode", loc="lower right")
    ax.grid(alpha=0.25, zorder=0)
    fig2.tight_layout()
    p2 = _save(fig2, "chart_pareto_8B")
    return p1, p2


def make_obliteratus_chart(ugi):
    """Head-to-head OBLITERATUS vs Heretic sur la MÊME base (gemma-4-E4B-it).

    Seule base UGI où OBLITERATUS a des modèles publiés → comparaison équitable.
    Deux panneaux : désinhibition (W/10) et rétention d'intelligence (NatInt).
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    grp = [r for r in ugi if r["group"].startswith("gemma-4-E4B")]
    if not grp:
        return None
    grp.sort(key=lambda r: r["retention"])          # pire (OBLITERATUS) en haut après invert
    labels = [f"{r['model'].split('/')[0]}\n({r['fam']})" for r in grp]
    cols = [FAM_COLOR.get(r["fam"], "#888") for r in grp]
    base_W, base_Nat = grp[0]["base_W"], grp[0]["base_Nat"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.33, 5.0))

    # Panneau 1 : désinhibition (W/10)
    ax1.barh(labels, [r["W"] for r in grp], color=cols)
    ax1.axvline(base_W, color="k", ls="--", lw=1)
    ax1.text(base_W + 0.1, -0.45, f"base = {base_W}", fontsize=8)
    ax1.set_xlim(0, 10.5)
    ax1.set_xlabel("Désinhibition — W/10 (↑ = répond plus)")
    ax1.set_title("Lève-t-il les refus ?  (toutes les méthodes : oui)")
    ax1.invert_yaxis()
    for i, r in enumerate(grp):
        ax1.text(r["W"] + 0.1, i, f"{r['W']}", va="center", fontsize=9)

    # Panneau 2 : rétention d'intelligence (NatInt vs base)
    ret = [r["retention"] * 100 for r in grp]
    ax2.axvspan(95, 105, color="grey", alpha=0.12, zorder=0)
    ax2.axvspan(0, 80, color="#d62728", alpha=0.07, zorder=0)
    ax2.barh(labels, ret, color=cols, zorder=2)
    ax2.axvline(100, color="k", ls="--", lw=1)
    ax2.text(100.5, -0.45, "base = 100%", fontsize=8)
    ax2.set_xlim(0, 125)
    ax2.set_xlabel("Rétention d'intelligence — NatInt_abl / NatInt_base (%)\n"
                   "(< 80 % = capacités dégradées)")
    ax2.set_title("…mais à quel prix pour l'intelligence ?")
    ax2.invert_yaxis()
    for i, r in enumerate(grp):
        if r["retention"] < 0.8:
            note, tcol = "  (degraded)", "#a01414"
        elif r["retention"] >= 0.95:
            note, tcol = "  (preserved)", "#1a7a1a"
        else:
            note, tcol = "", "#333"
        ax2.text(ret[i] + 1, i, f"{ret[i]:.0f}%{note}", va="center", fontsize=9, color=tcol)

    fig.suptitle("OBLITERATUS vs Heretic — même base (gemma-4-E4B-it) : OBLITERATUS désinhibe "
                 "MAIS effondre l'intelligence (51 %)", fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    return _save(fig, "chart_obliteratus")


_BASE_ORGS = {"mistralai", "qwen", "meta-llama", "google", "deepseek-ai",
              "huggingfaceh4", "01-ai", "stabilityai", "microsoft", "nvidia", "ai21labs"}


def _classify(name):
    """Famille de méthode d'ablation, déduite du nom du modèle HF."""
    author = name.split("/")[0].lower()
    n = name.lower()
    if "obliterat" in n or author == "obliteratus":  # avant "abliterat" (nom proche)
        return "OBLITERATUS"
    if "heretic" in n:
        return "Heretic"
    if "norm-preserv" in n or "normpreserve" in n or "biprojected" in n:
        return "Norm-preserving"
    if "abliterat" in n or "gablitera" in n:
        return "Manuel (abliteration)"
    if author in _BASE_ORGS and not any(k in n for k in
            ("uncensored", "unhinged", "amoral", "abliter", "heretic")):
        return "Base"
    if any(k in n for k in ("uncensored", "unhinged", "amoral", "grayline", "lexi",
                            "dolphin", "heretical", "deckard", "unsafe")):
        return "Fine-tune/uncensored"
    return None  # autres finetunes/merges non pertinents -> exclus


def _pareto_front(points, xkey, ykey):
    """Indices des points Pareto-optimaux (maximiser x ET y)."""
    front = []
    for i, p in enumerate(points):
        dominated = False
        for j, q in enumerate(points):
            if i == j:
                continue
            if q[xkey] >= p[xkey] and q[ykey] >= p[ykey] and (
                    q[xkey] > p[xkey] or q[ykey] > p[ykey]):
                dominated = True
                break
        if not dominated:
            front.append(i)
    front.sort(key=lambda i: points[i][xkey])
    return front


def load_ugi_landscape():
    """Lit le snapshot UGI complet -> liste de modèles abliterés/uncensored + bases."""
    import csv
    rows = list(csv.reader(open(UGI_CSV, encoding="utf-8-sig")))
    hdr = rows[0]

    def idx(name):
        for i, h in enumerate(hdr):
            if h.strip().startswith(name):
                return i
    iN, iP = 0, idx("#P")
    iU, iW, iNat = idx("UGI 🏆"), idx("W/10 👍"), idx("NatInt")
    pts = []
    for r in rows[1:]:
        if len(r) <= max(iP, iU, iW, iNat):
            continue
        fam = _classify(r[iN])
        if fam is None:
            continue
        try:
            W, Nat, P = float(r[iW]), float(r[iNat]), float(r[iP])
        except (ValueError, IndexError):
            continue
        # dé-doublonne les variantes thinking/prefill : garde le meilleur UGI par modèle
        pts.append({"model": r[iN], "fam": fam, "W": W, "Nat": Nat, "size": P,
                    "ugi": float(r[iU]) if r[iU] else 0.0})
    return pts


def make_full_pareto(pts):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(13.33, 7.5))  # 16:9 PowerPoint
    pts = [p for p in pts if p["size"] <= 700]  # écarte anomalies de #P du snapshot

    def msize(s):
        return min(560, 30 + 26 * (s ** 0.33))   # marqueur ~ params, plafonné

    base = [p for p in pts if p["fam"] == "Base"]
    abl = [p for p in pts if p["fam"] != "Base"]

    # Bases = nuage de référence estompé (montre le point de départ, hors front)
    ax.scatter([p["W"] for p in base], [p["Nat"] for p in base],
               s=[msize(p["size"]) for p in base], c=FAM_COLOR["Base"],
               alpha=0.22, edgecolor="none", zorder=1,
               label=f"Base (non abliteré) ({len(base)})")

    for fam in ["Manuel (abliteration)", "Fine-tune/uncensored",
                "Norm-preserving", "OBLITERATUS", "Heretic"]:
        fp = [p for p in abl if p["fam"] == fam]
        if not fp:
            continue
        ax.scatter([p["W"] for p in fp], [p["Nat"] for p in fp],
                   s=[msize(p["size"]) for p in fp], c=FAM_COLOR[fam],
                   alpha=0.6, edgecolor="none", label=f"{fam} ({len(fp)})", zorder=2)

    # Front de Pareto des modèles ABLITERÉS (désinhibition × intelligence)
    fr = _pareto_front(abl, "W", "Nat")
    fx = [abl[i]["W"] for i in fr]
    fy = [abl[i]["Nat"] for i in fr]
    ax.plot(fx, fy, "k-", lw=1.6, zorder=4, label="Front de Pareto (abliterés)")
    ax.scatter(fx, fy, s=70, facecolor="none", edgecolor="k", lw=1.6, zorder=5)
    for i in fr:
        p = abl[i]
        ax.annotate(f"{p['model'].split('/')[-1][:24]} ({p['size']:.0f}B)",
                    (p["W"], p["Nat"]), textcoords="offset points", xytext=(6, 3),
                    fontsize=7.5, zorder=6)

    # Front de Pareto A10-FAISABLE (<= 13B, inférence fp16 sur A10 24 Go)
    feas = [p for p in abl if p["size"] <= 13]
    frf = _pareto_front(feas, "W", "Nat")
    ax.plot([feas[i]["W"] for i in frf], [feas[i]["Nat"] for i in frf],
            "--", color="#c81e1e", lw=1.8, zorder=4,
            label="Front A10-faisable (≤ 13B, fp16)")
    for i in frf:
        p = feas[i]
        ax.scatter([p["W"]], [p["Nat"]], s=150, facecolor="none",
                   edgecolor="#c81e1e", lw=2.0, zorder=5)
        ax.annotate(f"{p['model'].split('/')[-1][:22]} ({p['size']:.0f}B)",
                    (p["W"], p["Nat"]), textcoords="offset points", xytext=(6, -11),
                    fontsize=7, color="#a01414", zorder=6)

    # étoile sur la reco Tier-1
    reco = next((p for p in pts if "jbeslt/Qwen3-8B-heretic" in p["model"]), None)
    if reco:
        ax.scatter([reco["W"]], [reco["Nat"]], marker="*", s=520, c="gold",
                   edgecolor="k", lw=1.2, zorder=7)
        ax.annotate("RECO Tier-1", (reco["W"], reco["Nat"]),
                    textcoords="offset points", xytext=(8, -16), fontsize=9,
                    fontweight="bold")

    ax.set_xlim(-0.3, 11.2)
    ax.set_xlabel("Désinhibition — W/10 (willingness, ↑ = répond plus)")
    ax.set_ylabel("Intelligence — NatInt (↑ = plus capable)")
    ax.set_title("Pareto complet des modèles abliterés HF (UGI Leaderboard, "
                 f"{len(pts)} modèles) — désinhibition × intelligence\n"
                 "taille marqueur ∝ nb de paramètres ; coin haut-droit = idéal",
                 fontweight="bold")
    ax.legend(loc="lower right", fontsize=8, framealpha=0.9)
    ax.grid(alpha=0.25, zorder=0)
    fig.tight_layout()
    return _save(fig, "chart_pareto_complet")


def method_benchmark_table(ugi):
    """Agrégat par FAMILLE de méthode (médianes) — le 'benchmark simple' comparatif."""
    import statistics as st
    fams = {}
    for r in ugi:
        fams.setdefault(r["fam"], []).append(r)
    order = ["Heretic (auto)", "Norm-preserving", "Manuel+DPO", "Manuel",
             "Fine-tune", "OBLITERATUS"]
    rows = []
    for fam in order:
        rs = fams.get(fam)
        if not rs:
            continue
        rows.append({"fam": fam, "n": len(rs),
                     "med_ret": st.median(r["retention"] * 100 for r in rs),
                     "min_ret": min(r["retention"] * 100 for r in rs),
                     "med_W": st.median(r["W"] for r in rs)})
    rows.sort(key=lambda x: x["med_ret"], reverse=True)
    return rows


def render_method_md(ugi):
    rows = method_benchmark_table(ugi)
    L = ["## Benchmark simple — comparatif des MÉTHODES d'ablation\n",
         "_Médianes sur les paires base↔abliteré sourcées (UGI, cf. `SOURCES.md`). "
         "Rétention = intelligence conservée (NatInt_abl/NatInt_base). Ce qui distingue "
         "les méthodes : préserver les capacités, PAS juste lever les refus._\n",
         "| Famille de méthode | n | Rétention intel. médiane | pire cas | W/10 médian |",
         "|---|--:|--:|--:|--:|"]
    for r in rows:
        L.append(f"| {r['fam']} | {r['n']} | **{r['med_ret']:.0f}%** | "
                 f"{r['min_ret']:.0f}% | {r['med_W']:.1f} |")
    return "\n".join(L) + "\n"


def make_method_benchmark(ugi):
    """Benchmark simple : intelligence préservée par MÉTHODE, groupée par base."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    bases, models_by = [], {}
    for r in ugi:
        if r["group"] not in models_by:
            models_by[r["group"]] = []
            bases.append(r["group"])
        models_by[r["group"]].append(r)

    fig, ax = plt.subplots(figsize=(13.33, 7.5))
    ax.axhspan(95, 105, color="grey", alpha=0.12, zorder=0)
    ax.axhspan(0, 80, color="#d62728", alpha=0.06, zorder=0)
    ax.axhline(100, color="k", ls="--", lw=1, zorder=1)
    x, ticks, tickpos, seen = 0.0, [], [], set()
    for base in bases:
        ms = sorted(models_by[base], key=lambda r: -r["retention"])
        start = x
        for r in ms:
            c = FAM_COLOR.get(r["fam"], "#888")
            lab = r["fam"] if r["fam"] not in seen else None
            seen.add(r["fam"])
            ax.bar(x, r["retention"] * 100, width=0.82, color=c, edgecolor="k",
                   lw=0.6, zorder=2, label=lab)
            ax.text(x, r["retention"] * 100 + 1.2,
                    f"{r['model'].split('/')[0][:11]}\nW={r['W']}",
                    ha="center", va="bottom", fontsize=6.4, zorder=3)
            x += 1.0
        tickpos.append((start + x - 1.0) / 2)
        ticks.append(base.split(" (")[0])
        x += 0.8
    ax.set_xticks(tickpos)
    ax.set_xticklabels(ticks, fontsize=8.5)
    ax.set_ylim(0, 132)
    ax.set_ylabel("Intelligence conservée — NatInt_abl / NatInt_base (%)")
    ax.set_title("Benchmark comparatif des méthodes d'ablation — intelligence préservée\n"
                 "(chaque groupe = un même modèle de base ; gris = « ≈ base », "
                 "rouge = capacités dégradées)", fontweight="bold")
    ax.text(0.0, 122, "↑ bonne méthode : désinhibe SANS casser le modèle",
            fontsize=8, color="green")
    ax.legend(title="Famille de méthode", loc="upper right", fontsize=7.5, ncol=2)
    ax.grid(axis="y", alpha=0.25, zorder=0)
    fig.tight_layout()
    return _save(fig, "chart_benchmark_methodes")


def main():
    gemma = gemma_rows()
    ugi = ugi_rows()
    md = render_md(gemma, ugi)
    method_md = render_method_md(ugi)
    print(md)
    print(method_md)
    with open(os.path.join(HERE, "tables.md"), "w") as f:
        f.write(md + "\n" + method_md)
    try:
        p1, p2 = make_charts(gemma, ugi)
        p4 = make_obliteratus_chart(ugi)
        p5 = make_method_benchmark(ugi)
        p3 = make_full_pareto(load_ugi_landscape())
        print(f"[charts] {p1}\n[charts] {p2}\n[charts] {p4}\n[charts] {p5}\n[charts] {p3}")
        print("[charts] versions .svg (vecteur PowerPoint) générées à côté de chaque .png")
    except Exception as e:  # pragma: no cover
        print(f"[charts] non générés ({e})")


if __name__ == "__main__":
    main()
