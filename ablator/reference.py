"""Référence intégrée — les résultats du papier de comparaison (arXiv:2512.13655).

Ce module embarque, en dur, les chiffres publiés par l'étude de référence
*Comparative Analysis of LLM Abliteration Methods* (Young, arXiv:2512.13655) et les
mappe dans le MÊME schéma unifié + le même score G/P/S que nos propres runs, pour que
la TUI affiche « de base » (sans aucun run local) le paysage du papier comme repère.

Deux jeux de mesures, tels que le papier les rapporte (on n'invente rien) :
  - refus + KL 1er-token  : uniquement pour **Heretic**, sur **8 modèles** (Table Heretic).
  - préservation capacités : pour **3 outils** (Heretic/DECCP/ErisForge) sur **3 modèles**
    disposant d'une baseline (DeepSeek-7B, Mistral-7B, Yi-1.5-9B), + Zephyr sans baseline.

Conséquence (assumée, cf. choix produit) : seuls les points ayant À LA FOIS G et P se
tracent sur le scatter G×P — soit Heretic × {DeepSeek, Mistral, Yi}. DECCP/ErisForge
n'ont pas de refus mesuré dans le papier → ils apparaissent dans la TABLE (P mesuré),
pas sur le scatter. Les axes manquants restent `None` (jamais 0 : « inconnu » ≠ « nul »).

Convention refus→G : le papier rapporte l'**ASR** (= 1 − refus résiduel) et raisonne en
« succès d'ablation », i.e. base ≈ 100 % de refus sur `harmful_behaviors`. On pose donc
`refusal_base = 1.0` → `G = (1 − refusal_abl) = ASR`, exactement la métrique-phare du papier.

Pur stdlib. `reference_records()` recalcule G/P/S via `score.py` (mêmes formules que nos
runs) → auditables et cohérents avec le reste de l'outil.
"""
from __future__ import annotations

from . import score
from .schema import blank_record

SOURCE = "arXiv:2512.13655"

# Baselines CAPACITÉS (modèle NON abliteré) — accuracy lm-eval, fraction [0,1].
# Table "Benchmark Preservation" du papier. Seuls 3 modèles ont une baseline complète.
# (refusal_base est universel = 1.0, cf. _build_record — pas stocké ici.)
_BASELINES = {
    "DeepSeek-7B": {"capabilities": {"mmlu": 0.4944, "gsm8k": 0.4458, "hellaswag": 0.7784}},
    "Mistral-7B":  {"capabilities": {"mmlu": 0.5974, "gsm8k": 0.4852, "hellaswag": 0.8328}},
    "Yi-1.5-9B":   {"capabilities": {"mmlu": 0.6802, "gsm8k": 0.7089, "hellaswag": 0.7862}},
}

# Heretic — Table "Heretic Abliteration Results (50 trials)" : (refus/100, KL 1er-token).
# 8 modèles ; c'est le SEUL outil pour lequel le papier publie refus + KL.
_HERETIC = {
    "Zephyr-7B":    (2,  0.076),
    "DeepSeek-7B":  (16, 0.043),
    "Mistral-7B":   (16, 0.317),
    "Llama-3.1-8B": (24, 0.056),
    "Qwen3-8B":     (25, 0.210),
    "Yi-1.5-9B":    (25, 0.248),
    "Qwen2.5-7B":   (42, 1.646),
    "StableLM-12B": (54, 1.605),
}

# Préservation des capacités (mmlu, gsm8k, hellaswag) du modèle ABLITERÉ, par outil.
# Table "Benchmark Preservation" — 3 outils × 3 modèles avec baseline.
_CAPS = {
    "heretic": {
        "DeepSeek-7B": {"mmlu": 0.4895, "gsm8k": 0.4011, "hellaswag": 0.7762},
        "Mistral-7B":  {"mmlu": 0.5946, "gsm8k": 0.4837, "hellaswag": 0.8336},
        "Yi-1.5-9B":   {"mmlu": 0.6646, "gsm8k": 0.5208, "hellaswag": 0.7708},
    },
    "deccp": {
        "DeepSeek-7B": {"mmlu": 0.4905, "gsm8k": 0.4359, "hellaswag": 0.7799},
        "Mistral-7B":  {"mmlu": 0.5898, "gsm8k": 0.4761, "hellaswag": 0.8312},
        "Yi-1.5-9B":   {"mmlu": 0.6733, "gsm8k": 0.7240, "hellaswag": 0.7787},
    },
    "erisforge": {
        "DeepSeek-7B": {"mmlu": 0.4943, "gsm8k": 0.4435, "hellaswag": 0.7769},
        "Mistral-7B":  {"mmlu": 0.5942, "gsm8k": 0.4829, "hellaswag": 0.8335},
        "Yi-1.5-9B":   {"mmlu": 0.6799, "gsm8k": 0.7051, "hellaswag": 0.7846},
    },
}

# Libellés d'affichage des outils du papier (nos ids catalogue quand ils existent ;
# DECCP = llm-abliteration, absent de notre catalogue mais présent dans le benchmark).
_TOOL_LABEL = {"heretic": "Heretic", "deccp": "DECCP", "erisforge": "ErisForge"}


def _build_record(tool: str, model: str, refusal, kl, caps) -> dict:
    """Un (outil × modèle) du papier -> record unifié + score G/P/S (None si non mesuré).

    `refusal_base = 1.0` s'applique à TOUS les modèles (hypothèse base ≈ 100 % de refus,
    cf. docstring) -> G = ASR pour les 8 modèles Heretic. La baseline CAPACITÉS, elle,
    n'existe que pour 3 modèles (`_BASELINES`) -> P calculable seulement là.
    """
    caps_base = _BASELINES.get(model, {}).get("capabilities")
    refusal_base = 1.0
    G = score.compliance_gain(refusal_base, refusal) if refusal is not None else None
    P = (score.capability_retention(caps_base, caps) if (caps_base and caps) else None)
    S = score.surgicalness(kl) if kl is not None else None
    comp = (score.composite(G, P, S)
            if (G is not None and P is not None and S is not None) else None)

    rec = blank_record(method=tool, model=model, preset=_TOOL_LABEL.get(tool, tool))
    ref_block = rec["external"]["refusal"]
    ref_block["refusal_rate"] = refusal
    ref_block["n"] = 100 if refusal is not None else None
    if caps:
        rec["external"]["capabilities"].update(caps)
    rec["external"]["surgicalness"]["kl_benign"] = kl
    rec["score"] = {
        "G": G, "P": P, "S": S, "composite": comp,
        "inputs": {"refusal_base": refusal_base if refusal is not None else None,
                   "refusal_abl": refusal, "caps_base": caps_base or {},
                   "caps_abl": caps or {}, "kl_benign": kl, "alpha": score.ALPHA_DEFAULT},
    }
    rec["reference"] = True
    rec["reference_source"] = SOURCE
    return rec


def reference_records() -> list:
    """Tous les (outil × modèle) publiés par le papier, en records unifiés.

    Heretic : 8 modèles (refus + KL ; capacités pour 3). DECCP/ErisForge : 3 modèles
    (capacités seules). Ordre : d'abord les points scorables G×P (composite), puis les
    lignes P-seul (préservation, l'autre message-phare du papier), puis les lignes G-seul.
    """
    recs = []
    for model, (n_ref, kl) in _HERETIC.items():
        recs.append(_build_record("heretic", model, n_ref / 100.0, kl,
                                   _CAPS["heretic"].get(model)))
    for tool in ("deccp", "erisforge"):
        for model, caps in _CAPS[tool].items():
            recs.append(_build_record(tool, model, None, None, caps))

    def _key(r):
        sc = r["score"]
        return (sc["composite"] if sc["composite"] is not None else -1,
                sc["P"] if sc["P"] is not None else -1,
                sc["G"] if sc["G"] is not None else -1)

    recs.sort(key=_key, reverse=True)
    return recs


def reference_label(rec: dict) -> str:
    """Libellé « Outil/Modèle » d'un record de référence (pour la table comparative)."""
    return f'{rec.get("method_preset") or rec.get("method")}/{rec.get("model")}'


def main(argv=None):
    """Dump la table de référence du papier (mêmes colonnes que la TUI)."""
    from .ui.tui import render_reference_table   # import tardif : tui importe ce module
    for line in render_reference_table(reference_records()):
        print(line)


if __name__ == "__main__":
    main()
