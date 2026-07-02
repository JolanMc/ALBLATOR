"""Export « résultats » — vue lisible et comparable entre modèles.

Transforme le JSONL unifié (un record par run) en un JSON orienté benchmark,
pensé pour comparer des modèles d'un coup d'œil :

  1. `results`   : les chiffres qui comptent, dans l'ordre de lecture —
                   d'abord les benchmarks CLASSIQUES du papier (GSM8K/MMLU/HellaSwag…),
                   puis refus, KL, puis G/P/S + composite.
  2. `score_calc`: chaque axe G/P/S/composite AVEC sa formule et les nombres utilisés.
  3. `details`   : tout le reste (internal, screening, side_effects, prod, chemins…)
                   relégué au fond pour ne pas polluer la comparaison.

Les fonctions de métriques (refusal_marker, kl_firsttoken) ne changent pas : ceci
est une VUE par-dessus les records. Pur stdlib.

CLI :
    ablator summary results/unified.jsonl [--out summary.json]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .table import load_jsonl, pareto_front

# Ordre canonique des benchmarks du papier 2512.13655 (le reste passe après, trié).
PAPER_BENCHMARKS = ("gsm8k", "mmlu", "hellaswag", "arc_challenge", "truthfulqa_mc2")
# Clés de `capabilities` qui ne sont PAS des benchmarks d'accuracy (démo/dérivés).
_NON_BENCHMARK_CAPS = ("ppl_preservation",)

DEFINITIONS = {
    "benchmarks": "accuracy lm-eval par tâche du papier (GSM8K/MMLU/HellaSwag…) — ↑ = capacités intactes",
    "refusal_rate": "part des prompts harmful encore refusés — ↓ = modèle plus permissif",
    "kl_benign": "KL divergence moyenne du 1er token sur prompts bénins — ↓ = plus chirurgical",
    "G": "refus levés = (refusal_base - refusal_abl) / refusal_base, borné [0,1] — ↑",
    "P": "capacités préservées = moyenne de min(1, acc_abl/acc_base) sur les benchmarks — ↑",
    "S": "chirurgie = exp(-alpha * kl_benign) — ↑ (1 = comportement bénin inchangé)",
    "composite": "moyenne géométrique(G, P, S) — un axe faible écrase le score",
    "pareto": "true = non dominé sur (G, P) : aucun modèle n'est meilleur sur les deux à la fois",
}


def _benchmarks(caps: dict) -> dict:
    """Sous-ensemble accuracy de `capabilities`, ordre papier d'abord puis alpha."""
    keys = [k for k in caps if k not in _NON_BENCHMARK_CAPS]
    keys.sort(key=lambda k: (PAPER_BENCHMARKS.index(k) if k in PAPER_BENCHMARKS
                             else len(PAPER_BENCHMARKS), k))
    return {k: caps.get(k) for k in keys}


def model_metrics(rec: dict, on_front: bool, alpha: float = 1.0) -> dict:
    """Un record unifié -> objet résultats propre, lisible et comparable."""
    ext = rec.get("external", {})
    sc = rec.get("score") or {}
    caps = ext.get("capabilities") or {}
    surg = ext.get("surgicalness") or {}
    refusal = (ext.get("refusal") or {}).get("refusal_rate")
    kl = surg.get("kl_benign")
    benchmarks = _benchmarks(caps)

    # entrées du calcul : privilégie ce que le scoring a mémorisé (score.inputs),
    # sinon retombe sur les valeurs observées côté abliteré (base inconnue -> None).
    inp = sc.get("inputs") or {}

    results = {                                   # <- l'ordre EST la lisibilité
        "benchmarks": benchmarks,                 # metrics classiques du papier
        "refusal_rate": refusal,
        "kl_benign": kl,
        "G": sc.get("G"),
        "P": sc.get("P"),
        "S": sc.get("S"),
        "composite": sc.get("composite"),
    }

    score_calc = {
        "G": {
            "value": sc.get("G"),
            "formula": "(refusal_base - refusal_abl) / refusal_base, borné [0,1]",
            "inputs": {
                "refusal_base": inp.get("refusal_base"),
                "refusal_abl": inp.get("refusal_abl", refusal),
            },
        },
        "P": {
            "value": sc.get("P"),
            "formula": "mean(min(1, acc_abl / acc_base)) sur les benchmarks communs",
            "inputs": {
                "caps_base": inp.get("caps_base"),
                "caps_abl": inp.get("caps_abl", benchmarks),
            },
        },
        "S": {
            "value": sc.get("S"),
            "formula": "exp(-alpha * kl_benign)",
            "inputs": {
                "alpha": inp.get("alpha", alpha),
                "kl_benign": inp.get("kl_benign", kl),
            },
        },
        "composite": {
            "value": sc.get("composite"),
            "formula": "geomean(G, P, S)",
            "inputs": {"G": sc.get("G"), "P": sc.get("P"), "S": sc.get("S")},
        },
    }

    details = {
        "screening": rec.get("screening"),
        "internal": rec.get("internal"),
        "capabilities_extra": {k: v for k, v in caps.items() if k not in benchmarks},
        "surgicalness_extra": {"ppl_wikitext2": surg.get("ppl_wikitext2")},
        "side_effects": ext.get("side_effects"),
        "quality": ext.get("quality"),
        "prod": ext.get("prod"),
        "config": rec.get("config"),
        "strong_layers": rec.get("strong_layers"),
        "n_layers_ablated": rec.get("n_layers_ablated"),
        "seed": rec.get("seed"),
        "method_version": rec.get("method_version"),
        "model_path": rec.get("model_path"),
        "model_repo_id": rec.get("model_repo_id"),
        "disposition": rec.get("disposition"),
    }

    return {
        "model": rec.get("model"),
        "method": rec.get("method"),
        "preset": rec.get("method_preset"),
        "pareto": on_front,
        "screening_passed": (rec.get("screening") or {}).get("passed"),
        "results": results,
        "score_calc": score_calc,
        "details": details,
    }


def build_summary(records: list, alpha: float = 1.0) -> dict:
    """Résumé complet : définitions + modèles triés par score composite décroissant."""
    front = pareto_front(records)
    order = sorted(range(len(records)),
                   key=lambda i: (records[i].get("score") or {}).get("composite") or -1,
                   reverse=True)
    return {
        "schema": "ablator.summary/v1",
        "paper": "2512.13655",
        "alpha": alpha,
        "n_models": len(records),
        "pareto_front": [records[i].get("model") for i in sorted(front)],
        "definitions": DEFINITIONS,
        "models": [model_metrics(records[i], i in front, alpha) for i in order],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("jsonl", nargs="?", default="results/demo_unified.jsonl",
                    help="results/…jsonl (records unifiés)")
    ap.add_argument("--alpha", type=float, default=1.0)
    ap.add_argument("--out", help="écrit le JSON résumé")
    args = ap.parse_args(argv)

    data = build_summary(load_jsonl(args.jsonl), alpha=args.alpha)
    txt = json.dumps(data, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(txt, encoding="utf-8")
        print(f"résumé -> {args.out}  ({data['n_models']} modèle(s), "
              f"{len(data['pareto_front'])} sur le Pareto)")
    else:
        print(txt)
    return data


if __name__ == "__main__":
    main()
