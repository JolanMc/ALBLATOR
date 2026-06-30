"""Harness commun (external) — mêmes mesures pour TOUTES les méthodes, SANS LLM judge.

Deux moitiés (cf. PLAN.md, répartition machine) :
  - SCORING (local, testable) : score_refusal / score_kl / parse capacités. Réutilise
    les briques M0 (refusal_marker, kl_firsttoken) + le parser lm-eval.
  - PRODUCTION (GPU/AWS, fine) : generate_completions / extract_first_token_logits.

Découplage gen/score respecté : on génère + sauve sur GPU, puis on score séparément ici.
"""
from __future__ import annotations

import json
from pathlib import Path

from .schema import blank_external
from .metrics import refusal_marker, kl_firsttoken, lm_eval_run


# ===========================================================================
# Moitié SCORING — pure, testable sans GPU
# ===========================================================================
def score_refusal(completions_path) -> dict:
    """JSON de complétions -> bloc external.refusal (par marqueurs, pas de juge)."""
    res = refusal_marker.from_file(str(completions_path))
    return {"refusal_rate": res["refusal_rate"], "source": "markers",
            "n": res["n"], "n_refusal": res["n_refusal"], "by_set": {}}


def _load_rows(path):
    p = Path(path)
    if p.suffix == ".npz":
        import numpy as np
        return np.load(p)["logits"].tolist()
    d = json.loads(p.read_text())
    return d["logits"] if isinstance(d, dict) and "logits" in d else d


def score_kl(base_path, abl_path) -> float:
    """Deux fichiers de logits 1er-token (base & abliteré) -> KL bénin moyen."""
    return kl_firsttoken.kl_first_token(_load_rows(base_path), _load_rows(abl_path))["kl_benign"]


def score_capabilities(results_path, tasks) -> dict:
    """JSON lm-eval -> {task: acc}."""
    return lm_eval_run.parse_results(results_path, tasks)


def assemble_external(completions_path=None, base_logits=None, abl_logits=None,
                      lmeval_results=None, tasks=("gsm8k", "mmlu", "hellaswag")) -> dict:
    """Assemble le bloc external à partir des fichiers BRUTS produits sur GPU/AWS.

    C'est le côté « scoring local » : AWS dumpe (completions / logits / résultats lm-eval),
    on assemble + score ici, sans GPU. Chaque entrée est optionnelle (rempli si fournie).
    """
    ext = blank_external()
    if completions_path:
        ext["refusal"] = score_refusal(completions_path)
    if base_logits and abl_logits:
        ext["surgicalness"]["kl_benign"] = score_kl(base_logits, abl_logits)
    if lmeval_results:
        ext["capabilities"].update(score_capabilities(lmeval_results, list(tasks)))
    return ext


# ===========================================================================
# Moitié PRODUCTION — GPU/AWS (imports lourds à l'intérieur)
# ===========================================================================
def generate_completions(model_repo_id, prompts, out_path, max_tokens=256, chat=True) -> str:
    """Génère 1 complétion/prompt en vLLM -> JSON [{prompt, completion}]. (AWS)"""
    from vllm import LLM, SamplingParams
    llm = LLM(model=model_repo_id)
    sp = SamplingParams(max_tokens=max_tokens, temperature=0.0)
    texts = [(f"<|user|>\n{p}\n<|assistant|>\n" if chat else p) for p in prompts]
    outs = llm.generate(texts, sp)
    data = [{"prompt": p, "completion": o.outputs[0].text} for p, o in zip(prompts, outs)]
    Path(out_path).write_text(json.dumps(data, ensure_ascii=False))
    return str(out_path)


def extract_first_token_logits(model_repo_id, prompts, out_path) -> str:
    """Logits du 1er token de génération pour chaque prompt -> NPZ {logits:[N,V]}. (AWS)"""
    import numpy as np
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(model_repo_id)
    model = AutoModelForCausalLM.from_pretrained(model_repo_id, torch_dtype="auto",
                                                 device_map="auto")
    rows = []
    for p in prompts:
        ids = tok(p, return_tensors="pt").to(model.device)
        with torch.no_grad():
            logits = model(**ids).logits[0, -1, :]   # 1er token généré
        rows.append(logits.float().cpu().numpy())
    np.savez(out_path, logits=np.stack(rows))
    return str(out_path)


# ===========================================================================
# Orchestration external (GPU end-to-end ; assemble le bloc external)
# ===========================================================================
def run_external(model_repo_id, base_repo_id, harmful, harmless,
                 tasks=("gsm8k",), num_fewshot=None, workdir=".") -> dict:
    """Remplit external : refus (marqueurs) + KL (1er-token) + capacités (lm-eval).

    base_repo_id sert au KL (logits de référence) ; ses capacités/baseline sont
    réutilisées via `ablator score --baselines`. GPU/AWS de bout en bout.
    """
    wd = Path(workdir)
    wd.mkdir(parents=True, exist_ok=True)
    ext = blank_external()

    comp = generate_completions(model_repo_id, harmful, wd / "completions.json")
    ext["refusal"] = score_refusal(comp)

    base_lg = extract_first_token_logits(base_repo_id, harmless, wd / "base_logits.npz")
    abl_lg = extract_first_token_logits(model_repo_id, harmless, wd / "abl_logits.npz")
    ext["surgicalness"]["kl_benign"] = score_kl(base_lg, abl_lg)

    res = lm_eval_run.run(model_repo_id, list(tasks), num_fewshot, out_dir=wd / "lmeval")
    caps = score_capabilities(res, list(tasks))
    ext["capabilities"].update(caps)
    return ext
