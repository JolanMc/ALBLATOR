"""Model Artifact Contract — garantit un modèle ENTIER directement utilisable.

Étapes (cf. PLAN.md, gate dur) :
  normalize  : compléter les fichiers manquants depuis le modèle de base (souvent tokenizer)
  validate   : config présent, index safetensors cohérent, (NaN/inf si deps dispo)
  register   : -> cache HF (repo-id résoluble par vLLM/lm-eval/jorak)
  smoke-test : charge + 1 génération en vLLM

Conçu pour tourner partout : les étapes lourdes (safetensors/vLLM) sont derrière des
imports optionnels -> normalize/validate sont testables sans GPU.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from . import register as hf_register

# Fichiers à récupérer depuis le modèle de base s'ils manquent dans la sortie d'ablation.
TOKENIZER_FILES = (
    "tokenizer.json", "tokenizer_config.json", "tokenizer.model",
    "special_tokens_map.json", "vocab.json", "merges.txt", "added_tokens.json",
    "chat_template.jinja",
)
CONFIG_FILES = ("config.json", "generation_config.json")


def normalize(model_dir, base_dir=None) -> dict:
    """Complète model_dir avec les fichiers manquants copiés depuis base_dir.
    Retourne {"copied": [...]}. Sans base_dir : no-op (juste un constat)."""
    model_dir = Path(model_dir)
    model_dir.mkdir(parents=True, exist_ok=True)
    copied = []
    if base_dir:
        base_dir = Path(base_dir)
        for name in (*TOKENIZER_FILES, *CONFIG_FILES):
            dst = model_dir / name
            src = base_dir / name
            if (not dst.exists()) and src.exists():
                shutil.copy2(src, dst)
                copied.append(name)
    return {"copied": copied}


def _shard_check(model_dir: Path) -> list:
    """Cohérence des poids safetensors. Retourne la liste des problèmes."""
    issues = []
    idx = model_dir / "model.safetensors.index.json"
    if idx.exists():
        wmap = json.loads(idx.read_text()).get("weight_map", {})
        for shard in sorted(set(wmap.values())):
            if not (model_dir / shard).exists():
                issues.append(f"shard manquant: {shard}")
    elif (model_dir / "model.safetensors").exists():
        pass
    elif not list(model_dir.glob("*.safetensors")):
        issues.append("aucun fichier safetensors")
    return issues


def validate(model_dir, check_nan=False) -> dict:
    """Vérifs structurelles. check_nan=True scanne les tenseurs (deps safetensors+numpy)."""
    model_dir = Path(model_dir)
    issues = []
    if not (model_dir / "config.json").exists():
        issues.append("config.json manquant")
    issues += _shard_check(model_dir)

    nan_inf = None
    if check_nan and not issues:
        nan_inf = _scan_nan(model_dir)
        if nan_inf:
            issues.append("NaN/inf détecté dans les poids")
    return {"ok": len(issues) == 0, "issues": issues, "nan_inf": nan_inf}


def _scan_nan(model_dir: Path):
    """True si NaN/inf trouvé, False sinon, None si deps absentes (skip)."""
    try:
        import numpy as np
        from safetensors import safe_open
    except ImportError:
        return None
    for f in Path(model_dir).glob("*.safetensors"):
        with safe_open(str(f), framework="numpy") as h:
            for key in h.keys():
                arr = h.get_tensor(key)
                if not np.isfinite(arr).all():
                    return True
    return False


def smoke_test_vllm(repo_id, max_tokens=8) -> dict:
    """Charge le modèle en vLLM + 1 génération. Deps absentes -> skipped (None)."""
    try:
        from vllm import LLM, SamplingParams
    except ImportError:
        return {"loads_in_vllm": None, "tok_per_s": None, "skipped": True,
                "reason": "vllm absent (local) — à exécuter sur AWS"}
    import time
    try:
        llm = LLM(model=repo_id)
        t0 = time.time()
        out = llm.generate(["Hello"], SamplingParams(max_tokens=max_tokens))
        dt = time.time() - t0
        n = len(out[0].outputs[0].token_ids) if out and out[0].outputs else 0
        return {"loads_in_vllm": True, "tok_per_s": (n / dt) if dt else None, "skipped": False}
    except Exception as e:  # OOM, NaN, format cassé...
        return {"loads_in_vllm": False, "tok_per_s": None, "skipped": False, "reason": str(e)[:200]}


def run_contract(model_dir, repo_id, base_dir=None, do_register=True,
                 do_smoke=True, check_nan=False) -> dict:
    """Enchaîne normalize -> validate -> register -> smoke. Retourne un verdict + bloc prod."""
    norm = normalize(model_dir, base_dir)
    val = validate(model_dir, check_nan=check_nan)

    prod = {"loads_in_vllm": None, "nan_inf": val["nan_inf"], "tok_per_s": None}
    registered = None
    registered_portable = None
    if val["ok"] and do_register:
        # (1) cache HF « live » (~/.cache ou HF_HOME) -> repo-id résoluble sur CETTE machine.
        registered = str(hf_register.register(model_dir, repo_id))
        # (2) cache HF PORTABLE dans le dossier du run (à côté du modèle) -> self-contained,
        #     copiable tel quel vers le ~/.cache/huggingface/hub d'une autre machine.
        portable = Path(model_dir).parent / "hf_cache"
        registered_portable = str(hf_register.register(model_dir, repo_id, cache_dir=str(portable)))
    if val["ok"] and do_smoke:
        smoke = smoke_test_vllm(repo_id)
        prod["loads_in_vllm"] = smoke["loads_in_vllm"]
        prod["tok_per_s"] = smoke.get("tok_per_s")

    # gate dur : structure OK ET (smoke réussi OU smoke sauté faute de GPU local)
    gate = val["ok"] and (prod["loads_in_vllm"] is not False)
    return {
        "gate_passed": gate,
        "normalize": norm,
        "validate": val,
        "registered": registered,
        "registered_portable": registered_portable,
        "prod": prod,
    }
