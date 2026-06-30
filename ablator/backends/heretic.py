"""Backend Heretic — CLI réelle, pilotée en NON-INTERACTIF via config.toml.

CLI réelle (vérifiée sur vendor/heretic) : `heretic --config <toml>` (+ --model).
Heretic s'auto-tune (Optuna TPE) -> déjà "équitable" sans grid (décision Q8).

Les prompts interactifs (sélection de trial, export, save) sont court-circuités en
fixant ces champs Settings dans le config.toml :
    model_action="save", save_directory=..., export_strategy="merge",
    trial_index=0 (meilleur de la frontière Pareto), checkpoint_action="restart".
-> exécution headless. Surcharges via config["settings"] (n_trials, seed, batch_size...).
"""
from __future__ import annotations

import json
from pathlib import Path

from .base import AblationBackend, AblationSpec, empty_internal


def _toml_val(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"'


class HereticBackend(AblationBackend):
    name = "heretic"
    env_project = "envs/heretic"
    result_file = "heretic_result.json"
    headless_ready = True

    def _write_config(self, spec: AblationSpec) -> Path:
        cfg = spec.config or {}
        settings = {
            "model": spec.model_id,
            "seed": spec.seed,
            # --- non-interactif : court-circuite tous les prompts ---
            "model_action": "save",
            "save_directory": str(spec.model_dir),
            "export_strategy": "merge",
            "trial_index": 0,                 # meilleur trial de la frontière Pareto
            "checkpoint_action": "restart",
        }
        settings.update(cfg.get("settings", {}))   # surcharges user (n_trials, batch_size…)
        lines = [f"{k} = {_toml_val(v)}" for k, v in settings.items()]
        Path(spec.out_dir).mkdir(parents=True, exist_ok=True)
        path = Path(spec.out_dir) / "heretic.toml"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return path

    def build_command(self, spec: AblationSpec) -> list:
        config_path = self._write_config(spec)
        return ["heretic", "--config", str(config_path)]

    def parse_internal(self, spec: AblationSpec) -> dict:
        # Heretic n'écrit pas de métriques dans un fichier standard -> internal vide
        # (le screening passe la main à l'artifact/harness). Best-effort si présent :
        path = Path(spec.out_dir) / self.result_file
        internal = empty_internal()
        if path.exists():
            raw = json.loads(path.read_text())
            internal["kl_divergence"] = raw.get("kl_divergence", raw.get("kl"))
            internal["refusal_rate"] = raw.get("refusal_rate")
        return internal
