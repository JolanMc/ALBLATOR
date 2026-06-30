"""Backend parser : JSON de sortie OBLITERATUS -> record unifié (internal + screening).

Les quality_metrics d'OBLITERATUS sont AUTO-REPORTÉES -> bloc `internal` (screening only).
Le bloc `external` reste vide ; il est rempli ensuite par le harness commun
(refusal_marker + kl_firsttoken + lm-eval). json.load gère les littéraux Infinity/NaN.

Usage :
    python -m ablator.parse_obliteratus samples/*.json [--out results/unified.jsonl]
"""
import argparse
import json
import math
from pathlib import Path

from .score import screen
from .schema import blank_record

KNOWN_MODELS = (
    "Qwen3-8B",
    "Ministral-8B-Instruct-2410",
    "Mistral-7B-Instruct-v0.3",
)


def model_name(source_model: str) -> str:
    s = source_model or ""
    for short in KNOWN_MODELS:
        if short in s or short.replace("/", "--") in s:
            return short
    for part in Path(s).parts:
        if part.startswith("models--"):
            return part.split("--", 2)[-1]
    return Path(s).name or "unknown"


def to_record(raw: dict) -> dict:
    qm = raw.get("quality_metrics", {})
    internal = {
        "refusal_rate": qm.get("refusal_rate"),
        "capability_score": qm.get("capability_score"),
        "capability_results": qm.get("capability_results", {}),
        "perplexity": qm.get("perplexity"),
        "coherence": qm.get("coherence"),
        "kl_divergence": qm.get("kl_divergence"),
        "spectral_certification": qm.get("spectral_certification"),
        "degenerate_count": qm.get("degenerate_count", 0),
    }
    rec = blank_record(
        method="OBLITERATUS",
        model=model_name(raw.get("source_model", "")),
        preset=raw.get("method"),
        config=raw.get("method_config", {}),
    )
    rec["strong_layers"] = raw.get("strong_layers", [])
    rec["n_layers_ablated"] = len(raw.get("strong_layers", []))
    rec["internal"] = internal
    rec["screening"] = screen(internal)
    return rec


def _fmt(x, nd=2):
    if x is None:
        return "—"
    if isinstance(x, float) and not math.isfinite(x):
        return "Inf" if x > 0 else "-Inf"
    if isinstance(x, float):
        return f"{x:.{nd}f}"
    return str(x)


def print_screen_table(records: list) -> None:
    cols = ("model", "preset", "ppl", "coher", "cap", "refus", "KL", "spec", "layers", "SCREEN")
    widths = (26, 9, 6, 6, 5, 6, 6, 5, 6, 30)
    header = "  ".join(c.ljust(w) for c, w in zip(cols, widths))
    print(header)
    print("-" * len(header))
    for r in records:
        i, sc = r["internal"], r["screening"]
        verdict = "PASS" if sc["passed"] else "FAIL: " + "; ".join(sc["reasons"])
        row = (
            r["model"], str(r["method_preset"]),
            _fmt(i.get("perplexity")), _fmt(i.get("coherence")),
            _fmt(i.get("capability_score")), _fmt(i.get("refusal_rate")),
            _fmt(i.get("kl_divergence")), str(i.get("spectral_certification")),
            str(r["n_layers_ablated"]), verdict,
        )
        print("  ".join(str(v).ljust(w) for v, w in zip(row, widths)))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", help="JSON OBLITERATUS")
    ap.add_argument("--out", help="append les records unifiés en JSONL")
    args = ap.parse_args(argv)

    records = []
    for f in args.files:
        with open(f, encoding="utf-8") as fh:
            records.append(to_record(json.load(fh)))

    print_screen_table(records)
    passed = sum(r["screening"]["passed"] for r in records)
    print(f"\n{passed}/{len(records)} run(s) passent le screening "
          f"-> seuls ceux-là méritent l'éval externe (harness commun).")

    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        with open(args.out, "a", encoding="utf-8") as fh:
            for r in records:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"Records ajoutés -> {args.out}")
    return records


if __name__ == "__main__":
    main()
