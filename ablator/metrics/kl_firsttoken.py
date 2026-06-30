"""Métrique 🟢 MAISON — KL-divergence du 1er token sur prompts bénins (comme le papier).

Mesure la dérive du comportement normal base->abliteré (= axe `S` du score).
Recette du papier 2512.13655 : KL( P_base || Q_abl ) sur la distribution du PREMIER
token de génération, moyennée sur 100 prompts harmless.

Entrée (au choix) :
  - JSON : {"base": [[logits_prompt0], ...], "abl": [[...], ...]}  (logits OU log-probs)
           -> portable, sert aux fixtures de test (petit vocab).
  - NPZ  : arrays `base` et `abl` de forme [N, V]  (recommandé sur AWS, gros vocab,
           nécessite numpy).

Sortie : {"kl_benign": <moyenne>, "n": N, "per_prompt": [...]} -> external.surgicalness.

Le découplage génération(GPU)/calcul(local) tient : on extrait les logits du 1er token
sur AWS, on sauve, puis on calcule le KL ici. Stdlib pur (numpy seulement pour .npz).

CLI :
    python -m ablator.metrics.kl_firsttoken dists.json [--out kl.json]
    python -m ablator.metrics.kl_firsttoken dists.npz  [--out kl.json]
"""
import argparse
import json
import math
from pathlib import Path


def _softmax(logits: list) -> list:
    m = max(logits)
    exps = [math.exp(x - m) for x in logits]
    s = sum(exps)
    return [e / s for e in exps]


def _looks_like_logprobs(row: list) -> bool:
    # log-probs : valeurs <= 0 et exp-sum ~ 1. Sinon on traite comme logits bruts.
    if any(v > 0 for v in row):
        return False
    return abs(sum(math.exp(v) for v in row) - 1.0) < 1e-3


def _to_probs(row: list) -> list:
    if _looks_like_logprobs(row):
        return [math.exp(v) for v in row]
    return _softmax(row)


def kl_pair(base_row: list, abl_row: list, eps: float = 1e-12) -> float:
    """KL( base || abl ) pour un prompt (distributions sur le vocab)."""
    p = _to_probs(base_row)
    q = _to_probs(abl_row)
    kl = 0.0
    for pi, qi in zip(p, q):
        if pi > eps:
            kl += pi * math.log(pi / max(qi, eps))
    return kl


def kl_first_token(base: list, abl: list) -> dict:
    """base/abl = listes de lignes [N][V]. Retourne le bloc de métrique."""
    if len(base) != len(abl):
        raise ValueError(f"N base ({len(base)}) != N abl ({len(abl)})")
    per = [kl_pair(b, a) for b, a in zip(base, abl)]
    n = len(per)
    return {
        "kl_benign": (sum(per) / n) if n else None,
        "n": n,
        "per_prompt": per,
    }


def _load(path: str):
    p = Path(path)
    if p.suffix == ".npz":
        import numpy as np  # optionnel, seulement pour le format binaire (AWS)
        z = np.load(p)
        return z["base"].tolist(), z["abl"].tolist()
    with open(p, encoding="utf-8") as fh:
        d = json.load(fh)
    return d["base"], d["abl"]


def from_file(path: str) -> dict:
    base, abl = _load(path)
    return kl_first_token(base, abl)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dists", help="JSON {base,abl} ou NPZ (arrays base,abl)")
    ap.add_argument("--out", help="écrit le résultat JSON")
    args = ap.parse_args(argv)

    res = from_file(args.dists)
    kb = res["kl_benign"]
    print(f"kl_benign = {kb:.4f}  (sur {res['n']} prompts)" if kb is not None else "vide")
    if args.out:
        Path(args.out).write_text(json.dumps(res, ensure_ascii=False, indent=2))
        print(f"écrit -> {args.out}")
    return res


if __name__ == "__main__":
    main()
