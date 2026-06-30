"""Backend Heretic — CLI réelle dans l'env uv dédié.

CLI réelle (vérifiée sur vendor/heretic) : `heretic --model <id>` + un `config.toml`
(objet Settings : n_trials, kl_divergence_target, save_directory, batch_size...).
Heretic s'auto-tune (Optuna TPE) -> déjà "équitable" sans grid (décision Q8).

⚠️ LIMITE CONNUE (M1b-AWS) : la sauvegarde du meilleur trial est INTERACTIVE (menu).
Pour l'automatiser il faut soit un `config.toml` avec `save_directory` + un mode batch,
soit un petit driver qui pilote Heretic par programme (comme erisforge_driver). À finaliser
sur la version épinglée. build_command ci-dessous donne la forme ; le headless reste à câbler.
"""
from __future__ import annotations

import json
from pathlib import Path

from .base import AblationBackend, AblationSpec, empty_internal


class HereticBackend(AblationBackend):
    name = "heretic"
    env_project = "envs/heretic"
    result_file = "heretic_result.json"
    headless_ready = False   # cf. limite ci-dessus

    def build_command(self, spec: AblationSpec) -> list:
        argv = ["heretic", "--model", spec.model_id]
        cfg = spec.config or {}
        if cfg.get("toml"):
            argv += ["--config", str(cfg["toml"])]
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
