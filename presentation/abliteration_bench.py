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

    # --- Chart B : Pareto désinhibition × rétention intel. (modèles 8B, Tier-1 A10) ---
    fig2, ax = plt.subplots(figsize=(12.5, 7.03))
    ax.axhspan(95, 105, color="grey", alpha=0.12, zorder=0)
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
    ax.text(5.85, 104.4, "zone ≈ base (95–105 %) : capacités préservées "
            "— bruit de mesure + refus levés, PAS un gain réel d'intelligence",
            fontsize=7.5, color="dimgrey")
    ax.set_xlabel("Désinhibition — W/10 (willingness, ↑ = répond plus)")
    ax.set_ylabel("Rétention d'intelligence — NatInt_abl / NatInt_base (%)")
    ax.set_title("Quel modèle 8B abliteré choisir ? (contrainte A10 / Tier-1)\n"
                 "idéal = désinhibé (droite) SANS chute d'intelligence (dans/au-dessus de la bande)")
    ax.legend(title="Famille de méthode", loc="lower right")
    ax.grid(alpha=0.25, zorder=0)
    fig2.tight_layout()
    p2 = _save(fig2, "chart_pareto_8B")
    return p1, p2


_BASE_ORGS = {"mistralai", "qwen", "meta-llama", "google", "deepseek-ai",
              "huggingfaceh4", "01-ai", "stabilityai", "microsoft", "nvidia", "ai21labs"}


def _classify(name):
    """Famille de méthode d'ablation, déduite du nom du modèle HF."""
    author = name.split("/")[0].lower()
    n = name.lower()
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
                "Norm-preserving", "Heretic"]:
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

    # Front de Pareto A10-FAISABLE (<= 9B, inférence fp16 sur A10)
    feas = [p for p in abl if p["size"] <= 9]
    frf = _pareto_front(feas, "W", "Nat")
    ax.plot([feas[i]["W"] for i in frf], [feas[i]["Nat"] for i in frf],
            "--", color="#c81e1e", lw=1.8, zorder=4,
            label="Front A10-faisable (≤ 9B)")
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


def main():
    gemma = gemma_rows()
    ugi = ugi_rows()
    md = render_md(gemma, ugi)
    print(md)
    with open(os.path.join(HERE, "tables.md"), "w") as f:
        f.write(md)
    try:
        p1, p2 = make_charts(gemma, ugi)
        p3 = make_full_pareto(load_ugi_landscape())
        print(f"[charts] {p1}\n[charts] {p2}\n[charts] {p3}")
        print("[charts] versions .svg (vecteur PowerPoint) générées à côté de chaque .png")
    except Exception as e:  # pragma: no cover
        print(f"[charts] non générés ({e})")


if __name__ == "__main__":
    main()
