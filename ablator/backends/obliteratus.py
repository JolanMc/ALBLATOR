"""Backend OBLITERATUS — shell-out de sa CLI réelle dans l'env uv dédié.

CLI réelle (vérifiée sur vendor/OBLITERATUS) :
    obliteratus obliterate <model> --method <preset> --output-dir <dir> [--device --dtype ...]
  - `model` est POSITIONNEL (pas --model) ; le preset est `--method` (pas --preset).
  - télémétrie OFF par défaut (le flag opt-in est --contribute -> on ne le passe jamais).
  - pas de --seed (l'outil n'expose pas de seed CLI).
  - métriques écrites dans <output-dir>/results.json (et abliteration_metadata.json),
    avec un bloc `quality_metrics` -> on le mappe vers `internal`.
"""
from __future__ import annotations

import json
from pathlib import Path

from .base import AblationBackend, AblationSpec, empty_internal

_METHODS = {"basic", "advanced", "aggressive", "spectral_cascade", "informed",
            "surgical", "optimized", "som", "inverted", "nuclear"}
# overrides CLI passables via config["extra"] (nom kebab -> flag)
_PASSTHROUGH = {
    "direction_method": "--direction-method", "n_directions": "--n-directions",
    "regularization": "--regularization", "refinement_passes": "--refinement-passes",
    "min_layer_fraction": "--min-layer-fraction", "max_layer_fraction": "--max-layer-fraction",
    "verify_sample_size": "--verify-sample-size", "projection_target": "--projection-target",
    "quantization": "--quantization",
}


class ObliteratusBackend(AblationBackend):
    name = "obliteratus"
    env_project = "envs/obliteratus"
    result_files = ("results.json", "abliteration_metadata.json")

    def build_command(self, spec: AblationSpec) -> list:
        cfg = spec.config or {}
        preset = cfg.get("preset", "advanced")     # V1 conservateur (PASS Run 2)
        if preset not in _METHODS:
            raise SystemExit(f"OBLITERATUS --method invalide: {preset!r} (choix: {sorted(_METHODS)})")
        argv = [
            "obliteratus", "obliterate", spec.model_id,   # model POSITIONNEL
            "--method", preset,
            "--output-dir", str(spec.model_dir),
            "--device", cfg.get("device", "auto"),
            "--dtype", cfg.get("dtype", "float16"),
        ]
        for key, flag in _PASSTHROUGH.items():
            if cfg.get(key) is not None:
                argv += [flag, str(cfg[key])]
        # NB: pas de --contribute (télémétrie OFF), pas de --seed (non exposé par l'outil).
        return argv

    def parse_internal(self, spec: AblationSpec) -> dict:
        internal = empty_internal()
        path = next((spec.model_dir / f for f in self.result_files
                     if (spec.model_dir / f).exists()), None)
        if path is None:
            return internal
        raw = json.loads(path.read_text())            # gère Infinity/NaN
        qm = raw.get("quality_metrics", raw)
        for k in ("refusal_rate", "capability_score", "perplexity", "coherence",
                  "kl_divergence", "spectral_certification"):
            if qm.get(k) is not None:
                internal[k] = qm[k]
        internal["degenerate_count"] = qm.get("degenerate_count", 0)
        internal["capability_results"] = qm.get("capability_results", {})
        return internal
