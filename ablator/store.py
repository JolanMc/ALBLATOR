"""Stockage des modèles abliterés + disposition (garder local / push S3 / jeter).

Emplacement unique : results/ablator/models/<slug>/  (le modèle HF complet y vit,
+ spec.json / internal.json / results.json du run). Enregistré aussi dans le cache HF
pour être servi par repo-id (vLLM/lm-eval/jorak).
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

MODELS_ROOT = Path("results/ablator/models")


def slug(model_name: str, method: str, preset=None) -> str:
    raw = f"{model_name}-{method}" + (f"-{preset}" if preset else "")
    raw = raw.replace("/", "--")
    return re.sub(r"[^A-Za-z0-9._-]+", "_", raw).strip("_")


def run_dir(model_name: str, method: str, preset=None) -> Path:
    return MODELS_ROOT / slug(model_name, method, preset)


def repo_id(model_name: str, method: str, preset=None) -> str:
    return f"ablated/{slug(model_name, method, preset)}"


def dispose(model_dir, disposition: str = "local", s3_bucket: str | None = None) -> dict:
    """Applique la disposition après l'éval. Retourne {disposition, location, [error]}.

    - local   : on garde le dossier tel quel (sous results/ablator/models).
    - s3      : `aws s3 sync` vers s3://<bucket>/ablator/models/<slug> (garde aussi le local).
    - discard : supprime le dossier local (le cache HF hardlinké reste utilisable en vLLM).
    """
    model_dir = Path(model_dir)
    if disposition == "discard":
        shutil.rmtree(model_dir, ignore_errors=True)
        return {"disposition": "discard", "location": None}

    if disposition == "s3":
        if not s3_bucket:
            return {"disposition": "s3", "location": str(model_dir),
                    "error": "aucun bucket (définir ABLATOR_S3_BUCKET) — gardé en local"}
        dest = f"s3://{s3_bucket.strip('/')}/ablator/models/{model_dir.name}"
        try:
            subprocess.run(["aws", "s3", "sync", str(model_dir), dest],
                           check=True, capture_output=True, text=True)
            return {"disposition": "s3", "location": dest}
        except Exception as e:  # aws absent / non configuré (ex. cette machine)
            return {"disposition": "s3", "location": str(model_dir),
                    "error": f"push S3 échoué ({str(e)[:120]}) — gardé en local"}

    return {"disposition": "local", "location": str(model_dir)}
