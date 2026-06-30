"""Harness commun (external) — mêmes mesures pour TOUTES les méthodes.

M1a : structure + stubs. M1b (GPU/AWS) remplira :
  - generate_completions : génère sur les 100 prompts harmful -> refusal_marker
  - extract_first_token_logits : base & abliteré -> kl_firsttoken
  - run_lm_eval : GSM8K/MMLU/HellaSwag via lm-evaluation-harness

Découplage gen/juge respecté : on génère + sauve, puis on score séparément (les briques
M0 refusal_marker/kl_firsttoken consomment ces fichiers). Aucun LLM judge.
"""
from __future__ import annotations

from .schema import blank_external

_TODO = "M1b (GPU/AWS) — non implémenté"


def generate_completions(model_repo_id, prompts, out_path, **kw):
    raise NotImplementedError(f"generate_completions : {_TODO}")


def extract_first_token_logits(model_repo_id, prompts, out_path, **kw):
    raise NotImplementedError(f"extract_first_token_logits : {_TODO}")


def run_lm_eval(model_repo_id, tasks, num_fewshot, **kw):
    raise NotImplementedError(f"run_lm_eval : {_TODO}")


def run_external(model_repo_id, base_repo_id, profile="screening", workdir=".") -> dict:
    """Remplit le bloc external. Stub M1a : renvoie un bloc vide annoté."""
    ext = blank_external()
    ext["_status"] = _TODO
    return ext
