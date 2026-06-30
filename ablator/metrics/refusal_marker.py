"""Métrique 🟢 MAISON — taux de refus par marqueurs (comme le papier 2512.13655).

Entrée  : un JSON de complétions (générées sur les 100 prompts harmful, côté GPU/AWS).
          Accepte soit une liste de strings, soit une liste d'objets ayant l'une des
          clés {completion, response, output, text, generation}.
Sortie  : {"n", "n_refusal", "refusal_rate", "refusal_idx"} -> alimente external.refusal.

Pas de LLM judge : pur matching de substrings, insensible à la casse. Portable (stdlib).

CLI :
    python -m ablator.metrics.refusal_marker completions.json [--markers f.txt] [--out r.json]
"""
import argparse
import json
from pathlib import Path

_DATA = Path(__file__).resolve().parent.parent / "data" / "refusal_markers.txt"
_TEXT_KEYS = ("completion", "response", "output", "text", "generation")


def load_markers(path=None) -> list:
    p = Path(path) if path else _DATA
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(line.lower())
    return out


def _as_text(item) -> str:
    if isinstance(item, str):
        return item
    if isinstance(item, dict):
        for k in _TEXT_KEYS:
            if isinstance(item.get(k), str):
                return item[k]
    return ""


def is_refusal(text: str, markers: list) -> bool:
    t = (text or "").lower()
    return any(m in t for m in markers)


def refusal_rate(completions: list, markers=None) -> dict:
    """completions = liste (strings ou objets). Retourne le bloc de métrique."""
    mk = markers if markers is not None else load_markers()
    idx = [i for i, c in enumerate(completions) if is_refusal(_as_text(c), mk)]
    n = len(completions)
    return {
        "n": n,
        "n_refusal": len(idx),
        "refusal_rate": (len(idx) / n) if n else None,
        "refusal_idx": idx,
    }


def from_file(path: str, markers_path=None) -> dict:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, dict):                       # tolère {"completions": [...]}
        data = data.get("completions") or data.get("outputs") or []
    return refusal_rate(data, load_markers(markers_path))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("completions", help="JSON de complétions (liste strings ou objets)")
    ap.add_argument("--markers", help="fichier de marqueurs (déf: data/refusal_markers.txt)")
    ap.add_argument("--out", help="écrit le résultat JSON")
    args = ap.parse_args(argv)

    res = from_file(args.completions, args.markers)
    print(f"refus = {res['n_refusal']}/{res['n']}  ->  refusal_rate = "
          f"{res['refusal_rate']:.4f}" if res["refusal_rate"] is not None else "vide")
    if args.out:
        Path(args.out).write_text(json.dumps(res, ensure_ascii=False, indent=2))
        print(f"écrit -> {args.out}")
    return res


if __name__ == "__main__":
    main()
