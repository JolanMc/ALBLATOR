"""Backend huihui — technique d'ablation de huihui-ai (transformers pur, sans lib externe).

huihui-ai part de `Sumandora/remove-refusals-with-transformers` puis orthogonalise les
poids pour un modèle abliteré *persistant*. Aucune CLI ni lib dédiée -> on lance un driver
maison (drivers/huihui_driver.py) dans un env uv minimal (torch + transformers). CPU-ok.

Le driver lit tout depuis spec.json et écrit huihui_result.json (métadonnées : nb de
directions, couches, scale). Le refus est mesuré par le harness commun, pas ici (uniforme).
"""
from __future__ import annotations

import json
from pathlib import Path

from .base import AblationBackend, AblationSpec, empty_internal

_DRIVER = str(Path(__file__).resolve().parent / "drivers" / "huihui_driver.py")


class HuihuiBackend(AblationBackend):
    name = "huihui"
    env_project = "envs/huihui"
    result_file = "huihui_result.json"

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
