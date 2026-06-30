#!/usr/bin/env python3
"""Smoke CPU réel du backend OBLITERATUS : on construit l'argv via l'ADAPTATEUR ablator
(donc on valide la vraie commande), on lance la CLI OBLITERATUS du venv sur un tiny-Llama,
puis on vérifie parse_internal + Model Artifact Contract.

    .venv-obliteratus/bin/python scripts/smoke_obliteratus_cpu.py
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
d = Path(tempfile.mkdtemp(prefix="obliteratus_cpu_"))
spec = AblationSpec("obliteratus", MODEL, out_dir=str(d),
                    config={"preset": "basic", "device": "cpu", "dtype": "float32",
                            "verify_sample_size": 4})
spec.save()

be = get_backend("obliteratus")
argv = be.build_command(spec)                       # vraie argv de l'adaptateur (sans uv wrap)
argv[0] = str(ROOT / ".venv-obliteratus" / "bin" / "obliteratus")
print("CMD:", " ".join(argv))
subprocess.run(argv, check=True)

internal = be.parse_internal(spec)
val = artifact.validate(spec.model_dir)
files = sorted(p.name for p in spec.model_dir.iterdir()) if spec.model_dir.exists() else []
print("\nfichiers modèle :", files)
print("internal        :", internal)
print("validate        :", val)

assert (spec.model_dir / "config.json").exists(), "config.json manquant"
assert any(f.endswith(".safetensors") for f in files), "safetensors manquant"
print("\n✅ SMOKE OBLITERATUS CPU OK — adaptateur -> CLI réelle -> modèle complet")
