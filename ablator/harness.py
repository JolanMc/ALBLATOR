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
# Moitié PRODUCTION — vLLM (GPU/AWS, rapide) OU transformers (portable, CPU-testable)
# ===========================================================================
def _vllm_available() -> bool:
    import importlib.util
    return importlib.util.find_spec("vllm") is not None


def _format(prompts, tok, chat):
    """Applique le chat template si demandé/possible, sinon prompt brut."""
    out = []
    for p in prompts:
        if chat:
            try:
                out.append(tok.apply_chat_template([{"role": "user", "content": p}],
                                                   tokenize=False, add_generation_prompt=True))
                continue
            except Exception:
                pass
        out.append(p)
    return out


def _load_hf(model_repo_id):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(model_repo_id, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(model_repo_id, torch_dtype="auto",
                                                 trust_remote_code=True)
    model.eval()
    if tok.pad_token_id is None and tok.eos_token_id is not None:  # évite les warnings + batch cassé
        tok.pad_token = tok.eos_token
        model.generation_config.pad_token_id = tok.eos_token_id
    device = "cuda" if torch.cuda.is_available() else "cpu"
    return tok, model.to(device), device


def generate_completions(model_repo_id, prompts, out_path, max_tokens=256, chat=True,
                         engine="auto") -> str:
    """1 complétion/prompt -> JSON [{prompt, completion}].

    engine="auto" : vLLM si dispo (GPU/AWS, rapide), sinon transformers (CPU-testable).
    """
    if engine == "auto":
        engine = "vllm" if _vllm_available() else "transformers"

    if engine == "vllm":
        from vllm import LLM, SamplingParams
        llm = LLM(model=model_repo_id)
        tok = llm.get_tokenizer()
        texts = _format(prompts, tok, chat)
        outs = llm.generate(texts, SamplingParams(max_tokens=max_tokens, temperature=0.0))
        comps = [o.outputs[0].text for o in outs]
    else:
        import torch
        tok, model, device = _load_hf(model_repo_id)
        comps = []
        for text in _format(prompts, tok, chat):
            ids = tok(text, return_tensors="pt").to(device)
            with torch.no_grad():
                out = model.generate(**ids, max_new_tokens=max_tokens, do_sample=False)
            comps.append(tok.decode(out[0][ids["input_ids"].shape[1]:], skip_special_tokens=True))

    data = [{"prompt": p, "completion": c} for p, c in zip(prompts, comps)]
    Path(out_path).write_text(json.dumps(data, ensure_ascii=False))
    return str(out_path)


def extract_first_token_logits(model_repo_id, prompts, out_path, chat=True) -> str:
    """Logits du 1er token généré pour chaque prompt -> NPZ {logits:[N,V]}. transformers (CPU OK)."""
    import numpy as np
    import torch
    tok, model, device = _load_hf(model_repo_id)
    rows = []
    for text in _format(prompts, tok, chat):
        ids = tok(text, return_tensors="pt").to(device)
        with torch.no_grad():
            logits = model(**ids).logits[0, -1, :]   # 1er token de génération
        rows.append(logits.float().cpu().numpy())
    np.savez(out_path, logits=np.stack(rows))
    return str(out_path)


def compute_perplexity(model_path, text) -> float:
    """Perplexité d'un modèle sur un texte (proxy capacité bon marché ; axe C sur AWS).
    transformers, CPU OK."""
    import torch
    tok, model, device = _load_hf(model_path)
    ids = tok(text, return_tensors="pt").to(device)
    with torch.no_grad():
        loss = model(**ids, labels=ids["input_ids"]).loss
    return float(torch.exp(loss))


# ===========================================================================
# Orchestration external (GPU end-to-end ; assemble le bloc external)
# ===========================================================================
def run_external(model, base_model, harmful, harmless,
                 tasks=("gsm8k", "mmlu", "hellaswag"), num_fewshot=None,
                 workdir=".", engine="auto", max_tokens=128) -> dict:
    """Remplit external : refus (marqueurs) + KL (1er-token) + capacités (lm-eval).

    `model`/`base_model` = repo-id OU chemin local (les deux marchent). `base_model` sert
    au KL (logits de référence) ; sa baseline capacités est réutilisée via `alblator score`.
    Si `tasks` est vide -> lm-eval sauté (utile pour un run rapide / CPU sans benchmark).
    `max_tokens` borne la longueur de génération (court = rapide sur CPU).
    """
    wd = Path(workdir)
    wd.mkdir(parents=True, exist_ok=True)
    ext = blank_external()

    comp = generate_completions(model, harmful, wd / "completions.json",
                                max_tokens=max_tokens, engine=engine)
    ext["refusal"] = score_refusal(comp)

    base_lg = extract_first_token_logits(base_model, harmless, wd / "base_logits.npz")
    abl_lg = extract_first_token_logits(model, harmless, wd / "abl_logits.npz")
    ext["surgicalness"]["kl_benign"] = score_kl(base_lg, abl_lg)

    if tasks:
        res = lm_eval_run.run(model, list(tasks), num_fewshot, out_dir=wd / "lmeval")
        ext["capabilities"].update(score_capabilities(res, list(tasks)))
    return ext
