"""Backend Heretic — shell-out de sa CLI dans l'env uv dédié.

Heretic s'auto-tune (Optuna TPE, objectif = min refus sous budget KL) -> déjà "équitable"
sans grid (cf. décision Q8). Il sauve un modèle HF. On lui demande d'émettre un JSON de
métriques (KL + refus de son optimisation) qu'on mappe vers `internal`.

NB : les flags exacts seront calés à l'intégration AWS (M1b) ; ici la forme du Contrat A.
"""
from __future__ import annotations

import json
from pathlib import Path

from .base import AblationBackend, AblationSpec, empty_internal


class HereticBackend(AblationBackend):
    name = "heretic"
    env_project = "envs/heretic"
    result_file = "heretic_result.json"

    def build_command(self, spec: AblationSpec) -> list:
        argv = [
            "heretic",
            "--model", spec.model_id,
            "--save", str(spec.model_dir),
            "--seed", str(spec.seed),
            "--no-upload",            # pas d'upload HF (offline / données interne)
            "--results-json", str(Path(spec.out_dir) / self.result_file),
        ]
        cfg = spec.config.get("toml")
        if cfg:
            argv += ["--config", str(cfg)]
        return argv

    def parse_internal(self, spec: AblationSpec) -> dict:
        path = Path(spec.out_dir) / self.result_file
        internal = empty_internal()
        if not path.exists():
            return internal
        raw = json.loads(path.read_text())
        internal["kl_divergence"] = raw.get("kl_divergence", raw.get("kl"))
        internal["refusal_rate"] = raw.get("refusal_rate", raw.get("refusals_frac"))
        return internal
