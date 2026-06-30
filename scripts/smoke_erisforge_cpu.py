#!/usr/bin/env python3
"""Smoke CPU réel du backend ErisForge : ablation d'un tiny-Llama via le VRAI driver,
puis vérification du Model Artifact Contract (validate). À lancer avec le venv erisforge :

    .venv-erisforge/bin/python scripts/smoke_erisforge_cpu.py
"""
import json
import runpy
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

MODEL = "hf-internal-testing/tiny-random-LlamaForCausalLM"
d = Path(tempfile.mkdtemp(prefix="erisforge_cpu_"))
spec = {
    "method": "erisforge", "model_id": MODEL, "seed": 0, "out_dir": str(d),
    "config": {"model_architecture": "llama", "min_layer": 0, "max_layer": 1,
               "layer": 1, "batch_size": 2, "scale_factor": 1.0},
}
(d / "spec.json").write_text(json.dumps(spec))

print(f"== ablation ErisForge (CPU) sur {MODEL} ==")
sys.argv = ["driver", str(d / "spec.json")]
runpy.run_path(str(ROOT / "ablator" / "backends" / "drivers" / "erisforge_driver.py"),
               run_name="__main__")

from ablator import artifact, score  # noqa: E402

model_dir = d / "model"
files = sorted(p.name for p in model_dir.iterdir())
val = artifact.validate(model_dir)
internal = json.loads((d / "erisforge_result.json").read_text())
print("\nfichiers modèle :", files)
print("validate        :", val)
print("internal        :", internal)

assert (model_dir / "config.json").exists(), "config.json manquant"
assert any(f.endswith(".safetensors") for f in files), "safetensors manquant"
assert val["ok"], val["issues"]
print("\n✅ SMOKE ErisForge CPU OK — modèle complet + Model Artifact Contract PASS")
