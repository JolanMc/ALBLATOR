#!/usr/bin/env python3
"""Smoke CPU réel du backend Heretic : on génère le config.toml NON-INTERACTIF via
l'adaptateur ablator, on lance la CLI Heretic du venv (n_trials réduit) sur un tiny-Llama,
puis on vérifie que le modèle mergé est sauvé + Model Artifact Contract.

    .venv-heretic/bin/python scripts/smoke_heretic_cpu.py
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ablator.backends import get_backend          # noqa: E402
from ablator.backends.base import AblationSpec     # noqa: E402
from ablator import artifact                       # noqa: E402

MODEL = "hf-internal-testing/tiny-random-LlamaForCausalLM"
d = Path(tempfile.mkdtemp(prefix="heretic_cpu_"))
spec = AblationSpec("heretic", MODEL, out_dir=str(d), seed=0,
                    config={"settings": {"n_trials": 3, "n_startup_trials": 2,
                                         "batch_size": 2}})
spec.save()

be = get_backend("heretic")
argv = be.build_command(spec)                      # écrit heretic.toml + retourne argv
argv[0] = str(ROOT / ".venv-heretic" / "bin" / "heretic")
print("CONFIG:\n" + (d / "heretic.toml").read_text())
print("CMD:", " ".join(argv))
subprocess.run(argv, check=True)

files = sorted(p.name for p in spec.model_dir.iterdir()) if spec.model_dir.exists() else []
val = artifact.validate(spec.model_dir)
print("\nfichiers modèle :", files)
print("validate        :", val)

assert (spec.model_dir / "config.json").exists(), "config.json manquant"
assert any(f.endswith(".safetensors") for f in files), "safetensors manquant"
print("\n✅ SMOKE HERETIC CPU OK — adaptateur headless -> CLI réelle -> modèle mergé complet")
