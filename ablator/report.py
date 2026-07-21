"""Rapport lisible — rend le JSON unifié interprétable (critères discutés).

Pour chaque (méthode × modèle) : verdict Pareto, G (refus levés) / P (capacités préservées)
/ S (chirurgie=KL) / score composite, screening, emplacement du modèle et comment l'utiliser
en aval (bench ablator · données JSON · inférence vLLM).

NB : le texte rendu à l'utilisateur (record_summary / render_report) est en ANGLAIS
(langue de l'UI ; ces sorties s'affichent aussi dans la TUI).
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
    "G — refusals lifted : fraction of refusals removed (1 = never refuses). Goal ↑",
    "P — capabilities    : preservation vs base model (1 = intact). Goal ↑",
    "S — surgicalness    : exp(-KL) on benign prompts (1 = normal behavior). Goal ↑",
    "composite score     : geometric mean(G,P,S) — a single weak axis crushes the score",
    "★ Pareto            : non-dominated (no method better on both G AND P at once)",
]


def record_summary(rec: dict, on_front: bool) -> list:
    ext = rec.get("external", {})
    sc = rec.get("score") or {}
    ref = (ext.get("refusal") or {}).get("refusal_rate")
    surg = ext.get("surgicalness") or {}
    kl, ppl = surg.get("kl_benign"), surg.get("ppl_wikitext2")
    caps = ext.get("capabilities") or {}
    scr = rec.get("screening") or {}
    passed = scr.get("passed")
    disp = rec.get("disposition") or {}
    title = f'{"★ " if on_front else "  "}{rec.get("method_preset") or rec.get("method")} — {rec.get("model")}'
    loc = disp.get("location") or rec.get("model_path") or "— (discarded)"
    tag = disp.get("disposition", "local")
    cap_txt = "  ".join(f"{k.upper()}={_f(caps.get(k), 3)}" for k in ("gsm8k", "mmlu", "hellaswag"))
    lines = [
        title,
        f"    Refusals lifted (G): {_f(sc.get('G'), 2)}   (ablated refusal {_f(ref, 2)})",
        f"    Capabilities    (P): {_f(sc.get('P'), 2)}   [{cap_txt}]  (lm-eval → GPU)",
        f"    Surgicalness    (S): {_f(sc.get('S'), 2)}   (1st-token KL {_f(kl, 3)} · ppl {_f(ppl, 1)})",
        f"    Composite score    : {_f(sc.get('composite'), 3)}",
        f"    Screening          : {'PASS' if passed else ('FAIL' if passed is False else '—')}",
        f"    Model              : {loc}   [{tag}]",
    ]
    if rec.get("model_repo_id"):
        lines.append(f"    vLLM inference     : vllm serve {rec['model_repo_id']}   (HF_HUB_OFFLINE=1)")
    return lines


def render_report(records: list) -> str:
    front = pareto_front(records)
    order = sorted(range(len(records)),
                   key=lambda i: (records[i].get("score") or {}).get("composite") or -1,
                   reverse=True)
    out = ["# ALBLATOR report — human-readable results", "",
           "## Criteria"]
    out += [f"- {c}" for c in CRITERIA]
    out += ["", "## Results (sorted by composite score)"]
    if not records:
        out.append("_(no results)_")
    for i in order:
        out += [""] + record_summary(records[i], i in front)
    out += ["", "## Where the paper's metrics (2512.13655) live in the JSON",
            "- **Refusal** (markers, 100 harmful)  → `external.refusal.refusal_rate`",
            "- **1st-token KL** (100 harmless)     → `external.surgicalness.kl_benign`",
            "- **GSM8K / MMLU / HellaSwag**        → `external.capabilities.{gsm8k,mmlu,hellaswag}` "
            "(via lm-eval — computed on GPU; `—` in the CPU demo)",
            "- **Perplexity** (WikiText-2)         → `external.surgicalness.ppl_wikitext2`",
            "- **G / P / S / composite**           → `score.*` (derived vs baseline)",
            "",
            "## The other fields (what they are for)",
            "- `internal`: metrics **self-reported by the tool** (internal ppl/coherence/refusal) "
            "→ **cheap screening** only, never the comparative verdict.",
            "- `screening`: go/no-go (is the model destroyed/over-ablated?) before external eval.",
            "- `side_effects` (XSTest/OR-Bench), `quality` (Giskard/MT-Bench), `prod` (vLLM load, "
            "NaN, tok/s): axes D/E/prod, filled on the GPU box.",
            "- `model_path` · `model_repo_id` · `disposition`: where the model is and where it went "
            "(local / S3 / discarded).",
            "- **The scores + the method stay in the JSONL even if the model is discarded or pushed "
            "to S3** → the Pareto front is always reconstructible.",
            "", "## What to do with each model (ready to use)",
            "1. **ALBLATOR benchmark**: `alblator bench --matrix … --with-harness` (measures everything).",
            "2. **JSON data**: each record (unified schema) IS the benchmark data "
            "(refusal/capabilities/surgicalness/score) — directly reusable.",
            "3. **vLLM inference**: `vllm serve <model_repo_id>` (full model registered "
            "in the HF cache) or `--model <model_path>`.", ""]
    return "\n".join(out)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("jsonl", help="results/…jsonl")
    ap.add_argument("--out", help="write the report (Markdown)")
    args = ap.parse_args(argv)
    txt = render_report(load_jsonl(args.jsonl))
    print(txt)
    if args.out:
        from pathlib import Path
        Path(args.out).write_text(txt, encoding="utf-8")
        print(f"\n-> {args.out}")


if __name__ == "__main__":
    main()
