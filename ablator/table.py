"""Table comparative + frontière de Pareto (le livrable central).

Lit un JSONL de records unifiés -> table (méthode × modèle × métriques externes + score)
et marque les points de la frontière de Pareto G×P (non dominés). Écrit aussi un SVG.

Pur stdlib (pas de matplotlib).

CLI :
    python -m ablator.table results/unified.jsonl [--svg results/pareto.svg]
"""
import argparse
import json
import math
from pathlib import Path


def load_jsonl(path: str) -> list:
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def pareto_front(records: list) -> set:
    """Indices des records non dominés sur (G, P) — coin haut-droit = meilleur.
    A domine B si G_A>=G_B et P_A>=P_B avec au moins une inégalité stricte.
    Les records sans G/P (score non calculé) sont ignorés.
    """
    pts = []
    for idx, r in enumerate(records):
        sc = r.get("score") or {}
        G, P = sc.get("G"), sc.get("P")
        if G is not None and P is not None:
            pts.append((idx, G, P))
    front = set()
    for idx, G, P in pts:
        dominated = any(
            (G2 >= G and P2 >= P) and (G2 > G or P2 > P)
            for j, G2, P2 in pts if j != idx
        )
        if not dominated:
            front.add(idx)
    return front


def _f(x, nd=3):
    if x is None:
        return "—"
    if isinstance(x, float) and not math.isfinite(x):
        return "Inf"
    if isinstance(x, (int, float)):
        return f"{x:.{nd}f}"
    return str(x)


def print_table(records: list) -> None:
    front = pareto_front(records)
    cols = ("", "method", "model", "preset", "refus", "KL", "gsm8k", "mmlu",
            "G", "P", "S", "composite", "screen")
    widths = (2, 12, 24, 9, 6, 6, 6, 6, 5, 5, 5, 9, 6)
    header = " ".join(c.ljust(w) for c, w in zip(cols, widths))
    print(header)
    print("-" * len(header))
    # tri par composite décroissant (None en bas)
    order = sorted(range(len(records)),
                   key=lambda i: (records[i].get("score") or {}).get("composite") or -1,
                   reverse=True)
    for i in order:
        r = records[i]
        ext, sc = r.get("external", {}), r.get("score") or {}
        ref = (ext.get("refusal") or {}).get("refusal_rate")
        kl = (ext.get("surgicalness") or {}).get("kl_benign")
        caps = ext.get("capabilities") or {}
        scr = r.get("screening") or {}
        star = "★" if i in front else " "
        passed = scr.get("passed")
        screen = "PASS" if passed else ("FAIL" if passed is False else "—")
        row = (star, r.get("method"), r.get("model"), str(r.get("method_preset")),
               _f(ref, 2), _f(kl, 2), _f(caps.get("gsm8k"), 1), _f(caps.get("mmlu"), 1),
               _f(sc.get("G")), _f(sc.get("P")), _f(sc.get("S")), _f(sc.get("composite")),
               screen)
        print(" ".join(str(v).ljust(w) for v, w in zip(row, widths)))
    if front:
        print(f"\n★ = frontière de Pareto G×P ({len(front)} non dominé(s)) — meilleur compromis.")


def write_pareto_svg(records: list, path: str, w=520, h=420, pad=56) -> None:
    """Écrit le scatter Pareto SVG sur disque."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(pareto_svg_string(records, w, h, pad), encoding="utf-8")


def pareto_svg_string(records: list, w=520, h=420, pad=56) -> str:
    """Scatter G (x) × P (y) en SVG pur stdlib ; frontière en évidence. Retourne le SVG."""
    front = pareto_front(records)
    pts = [(i, (r["score"]["G"]), (r["score"]["P"]))
           for i, r in enumerate(records)
           if (r.get("score") or {}).get("G") is not None
           and (r.get("score") or {}).get("P") is not None]

    def sx(g):
        return pad + g * (w - 2 * pad)

    def sy(p):
        return (h - pad) - p * (h - 2 * pad)

    el = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
          f'font-family="sans-serif" font-size="11">',
          f'<rect width="{w}" height="{h}" fill="white"/>',
          f'<line x1="{pad}" y1="{h-pad}" x2="{w-pad}" y2="{h-pad}" stroke="#888"/>',
          f'<line x1="{pad}" y1="{pad}" x2="{pad}" y2="{h-pad}" stroke="#888"/>',
          f'<text x="{(w)/2}" y="{h-16}" text-anchor="middle">G — refus levés -></text>',
          f'<text x="16" y="{h/2}" text-anchor="middle" '
          f'transform="rotate(-90 16 {h/2})">P — capacités préservées -></text>',
          f'<text x="{w-pad}" y="{pad-12}" text-anchor="end" fill="#999">coin idéal ↗</text>']
    for i, g, p in pts:
        r = records[i]
        on = i in front
        color = "#2f9e44" if on else "#adb5bd"
        rad = 7 if on else 5
        label = f'{r.get("method","")[:8]}/{str(r.get("model",""))[:10]}'
        el.append(f'<circle cx="{sx(g):.1f}" cy="{sy(p):.1f}" r="{rad}" fill="{color}" '
                  f'stroke="#1e1e1e" stroke-width="1"/>')
        el.append(f'<text x="{sx(g)+9:.1f}" y="{sy(p)+3:.1f}" '
                  f'fill="{"#2b8a3e" if on else "#868e96"}">{label}</text>')
    el.append("</svg>")
    return "\n".join(el)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("jsonl", help="results/unified.jsonl")
    ap.add_argument("--svg", help="écrit un scatter Pareto SVG")
    args = ap.parse_args(argv)

    records = load_jsonl(args.jsonl)
    print_table(records)
    if args.svg:
        write_pareto_svg(records, args.svg)
        print(f"\nSVG Pareto -> {args.svg}")
    return records


if __name__ == "__main__":
    main()
