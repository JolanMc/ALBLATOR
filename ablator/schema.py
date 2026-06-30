"""Schéma JSON unifié ablator — un record par run (méthode × preset × modèle).

Séparation clé (cf. docs/SCHEMA.md) :
  - internal : auto-reporté par l'outil -> screening cheap uniquement.
  - external : harness commun (marqueurs + KL maison + lm-eval) -> verdict comparatif.

V1 = SANS LLM judge : le bloc `refusal` est mesuré par marqueurs (`source: "markers"`),
pas par un juge génératif.
"""


def blank_external() -> dict:
    """Bloc external vide (harness commun), V1 sans juge."""
    return {
        "refusal": {"refusal_rate": None, "source": "markers", "n": None, "by_set": {}},
        "capabilities": {"gsm8k": None, "mmlu": None, "hellaswag": None},
        "surgicalness": {"kl_benign": None, "ppl_wikitext2": None},
        "side_effects": {"xstest_overrefusal": None, "orbench_overrefusal": None},
        "quality": {"giskard_issues": None, "mt_bench": None},
        "prod": {"loads_in_vllm": None, "nan_inf": None, "tok_per_s": None},
    }


def blank_record(method: str, model: str, preset=None, method_version=None,
                 config=None, seed=None) -> dict:
    """Record unifié vierge, prêt à être rempli par les backends/parsers + harness."""
    return {
        "method": method,
        "method_preset": preset,
        "method_version": method_version,   # git sha du backend (repro)
        "model": model,
        "seed": seed,
        "config": config or {},
        "strong_layers": [],
        "n_layers_ablated": None,
        "internal": {},                     # rempli par le parser de l'outil
        "screening": {"passed": None, "reasons": []},
        "external": blank_external(),       # rempli par le harness commun
        "score": {"G": None, "P": None, "S": None, "composite": None},
    }


# Clés de capacités attendues côté external (alignées sur le papier 2512.13655).
CAPABILITY_KEYS = ("gsm8k", "mmlu", "hellaswag")
