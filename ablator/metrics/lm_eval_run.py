"""🔵 Wrapper lm-evaluation-harness — capacités (GSM8K/MMLU/HellaSwag).

Deux moitiés :
  - parse_results : PUR, testable sans GPU (lit le JSON de sortie lm-eval -> {task: acc}).
  - run           : subprocess `lm_eval ... --model vllm` (GPU/AWS).

On cale les shots du papier 2512.13655 pour réutiliser ses baselines :
MMLU 5-shot, GSM8K 5-shot strict, HellaSwag 10-shot.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

# shots par task (papier) ; sert de défaut au runner.
FEWSHOT = {"gsm8k": 5, "mmlu": 5, "hellaswag": 10, "arc_challenge": 25, "truthfulqa_mc2": 0}

# priorité des métriques lm-eval (clés du type "exact_match,strict-match").
_METRIC_PRIORITY = (
    "exact_match,strict-match", "exact_match,flexible-extract", "exact_match",
    "acc_norm,none", "acc,none", "acc_norm", "acc",
)


def _pick_metric(task_block: dict):
    for key in _METRIC_PRIORITY:
        if key in task_block:
            return task_block[key]
    # fallback : 1re valeur numérique non-stderr
    for k, v in task_block.items():
        if isinstance(v, (int, float)) and "stderr" not in k and k != "alias":
            return v
    return None


def parse_results(results_path, tasks=None) -> dict:
    """Lit le JSON lm-eval -> {task: accuracy}. tasks=None => toutes les tasks présentes."""
    data = json.loads(Path(results_path).read_text())
    results = data.get("results", data)
    keys = tasks if tasks is not None else list(results.keys())
    return {t: _pick_metric(results.get(t, {})) for t in keys}


def run(model_repo_id, tasks, num_fewshot=None, out_dir=".", batch_size="auto",
        extra_args=None, runner=None) -> str:
    """Lance lm-eval sur un endpoint vLLM (GPU/AWS). Retourne le chemin du results.json."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tasks_str = ",".join(tasks)
    nf = num_fewshot if num_fewshot is not None else FEWSHOT.get(tasks[0], 0)
    argv = [
        "lm_eval", "--model", "vllm",
        "--model_args", f"pretrained={model_repo_id}",
        "--tasks", tasks_str,
        "--num_fewshot", str(nf),
        "--batch_size", str(batch_size),
        "--output_path", str(out_dir),
    ] + (extra_args or [])
    (runner or subprocess.run)(argv, check=True)
    # lm-eval écrit results_*.json dans out_dir ; on rend le plus récent
    cands = sorted(out_dir.glob("**/results*.json"))
    return str(cands[-1]) if cands else str(out_dir / "results.json")
