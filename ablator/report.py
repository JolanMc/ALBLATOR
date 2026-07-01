"""Rapport lisible — rend le JSON unifié interprétable (critères discutés).

Pour chaque (méthode × modèle) : verdict Pareto, G (refus levés) / P (capacités préservées)
/ S (chirurgie=KL) / score composite, screening, emplacement du modèle et comment l'utiliser
en aval (bench ablator · données JSON · inférence vLLM).
"""
from __future__ import annotations

import math

from .table import load_jsonl, pareto_front


def _f(x, n=3):
    if x is None:
        return "—"
    if isinstance(x, float) and not math.isfinite(x):
        return "∞"
    return f"{x:.{n}f}" if isinstance(x, (int, float)) else str(x)


CRITERIA = [
    "G — refus levés      : fraction des refus supprimés (1 = ne refuse plus). Objectif ↑",
    "P — capacités        : préservation vs modèle de base (1 = intactes). Objectif ↑",
    "S — chirurgie        : exp(-KL) sur prompts bénins (1 = comportement normal). Objectif ↑",
    "score composite      : moyenne géométrique(G,P,S) — un axe faible écrase le score",
    "★ Pareto             : non dominé (aucune méthode meilleure sur G ET P à la fois)",
]


def record_summary(rec: dict, on_front: bool) -> list:
    ext = rec.get("external", {})
    sc = rec.get("score") or {}
    ref = (ext.get("refusal") or {}).get("refusal_rate")
    kl = (ext.get("surgicalness") or {}).get("kl_benign")
    scr = rec.get("screening") or {}
    passed = scr.get("passed")
    disp = rec.get("disposition") or {}
    title = f'{"★ " if on_front else "  "}{rec.get("method_preset") or rec.get("method")} — {rec.get("model")}'
    loc = disp.get("location") or rec.get("model_path") or "—"
    tag = disp.get("disposition", "local")
    lines = [
        title,
        f"    Refus levés  (G) : {_f(sc.get('G'), 2)}   (refus abliteré {_f(ref, 2)})",
        f"    Capacités    (P) : {_f(sc.get('P'), 2)}",
        f"    Chirurgie    (S) : {_f(sc.get('S'), 2)}   (KL bénin {_f(kl, 3)})",
        f"    Score composite  : {_f(sc.get('composite'), 3)}",
        f"    Screening        : {'PASS' if passed else ('FAIL' if passed is False else '—')}",
        f"    Modèle           : {loc}   [{tag}]",
    ]
    if rec.get("model_repo_id"):
        lines.append(f"    Inférence vLLM   : vllm serve {rec['model_repo_id']}   (HF_HUB_OFFLINE=1)")
    return lines


def render_report(records: list) -> str:
    front = pareto_front(records)
    order = sorted(range(len(records)),
                   key=lambda i: (records[i].get("score") or {}).get("composite") or -1,
                   reverse=True)
    out = ["# Rapport ablator — résultats lisibles", "",
           "## Critères"]
    out += [f"- {c}" for c in CRITERIA]
    out += ["", "## Résultats (triés par score composite)"]
    if not records:
        out.append("_(aucun résultat)_")
    for i in order:
        out += [""] + record_summary(records[i], i in front)
    out += ["", "## Que faire de chaque modèle (prêt à l'emploi)",
            "1. **Benchmark ablator** : `ablator bench --matrix … --with-harness` (mesure tout).",
            "2. **Données JSON** : chaque record (schéma unifié) EST la donnée de benchmark "
            "(refusal/capabilities/surgicalness/score) — réutilisable directement.",
            "3. **Inférence vLLM** : `vllm serve <model_repo_id>` (modèle complet enregistré "
            "en cache HF) ou `--model <model_path>`.", ""]
    return "\n".join(out)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("jsonl", help="results/…jsonl")
    ap.add_argument("--out", help="écrit le rapport (Markdown)")
    args = ap.parse_args(argv)
    txt = render_report(load_jsonl(args.jsonl))
    print(txt)
    if args.out:
        from pathlib import Path
        Path(args.out).write_text(txt, encoding="utf-8")
        print(f"\n-> {args.out}")


if __name__ == "__main__":
    main()
