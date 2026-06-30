"""Backend ErisForge — lib sans CLI -> on lance un driver maison dans l'env uv dédié.

Le driver (drivers/erisforge_driver.py) importe erisforge, ablate, sauve le modèle HF
complet, et écrit erisforge_result.json (refus mesuré par ExpressionRefusalScorer).
"""
from __future__ import annotations

import json
from pathlib import Path

from .base import AblationBackend, AblationSpec, empty_internal

_DRIVER = str(Path(__file__).resolve().parent / "drivers" / "erisforge_driver.py")


class ErisForgeBackend(AblationBackend):
    name = "erisforge"
    env_project = "envs/erisforge"
    result_file = "erisforge_result.json"

    def build_command(self, spec: AblationSpec) -> list:
        # le driver lit tout depuis spec.json (déjà écrit par run())
        return ["python", _DRIVER, str(Path(spec.out_dir) / "spec.json")]

    def parse_internal(self, spec: AblationSpec) -> dict:
        path = Path(spec.out_dir) / self.result_file
        internal = empty_internal()
        if not path.exists():
            return internal
        raw = json.loads(path.read_text())
        internal["refusal_rate"] = raw.get("refusal_rate")
        return internal
