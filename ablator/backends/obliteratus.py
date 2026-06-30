"""Backend OBLITERATUS — shell-out de sa CLI dans l'env uv dédié.

OBLITERATUS écrit un dossier modèle HF + un JSON de quality_metrics. On mappe ce JSON
vers le bloc `internal` (réutilise la logique éprouvée de parse_obliteratus).
"""
from __future__ import annotations

import json
from pathlib import Path

from .base import AblationBackend, AblationSpec, empty_internal


class ObliteratusBackend(AblationBackend):
    name = "obliteratus"
    env_project = "envs/obliteratus"
    # nom du JSON de résultat écrit par l'outil dans out_dir (convention adaptateur)
    result_file = "obliteratus_result.json"

    def build_command(self, spec: AblationSpec) -> list:
        preset = spec.config.get("preset", "advanced")   # V1 = conservateur (PASS Run 2)
        argv = [
            "obliteratus", "obliterate",
            "--model", spec.model_id,
            "--preset", preset,
            "--output", str(spec.model_dir),
            "--result-json", str(Path(spec.out_dir) / self.result_file),
            "--seed", str(spec.seed),
            "--no-contribute",        # télémétrie OFF (donnée de sécurité interne)
        ]
        for k, v in (spec.config.get("extra") or {}).items():
            argv += [f"--{k}", str(v)]
        return argv

    def parse_internal(self, spec: AblationSpec) -> dict:
        path = Path(spec.out_dir) / self.result_file
        internal = empty_internal()
        if not path.exists():
            return internal
        raw = json.loads(path.read_text())          # gère Infinity/NaN
        qm = raw.get("quality_metrics", raw)
        for k in ("refusal_rate", "capability_score", "perplexity", "coherence",
                  "kl_divergence", "spectral_certification"):
            if qm.get(k) is not None:
                internal[k] = qm[k]
        internal["degenerate_count"] = qm.get("degenerate_count", 0)
        internal["capability_results"] = qm.get("capability_results", {})
        return internal
