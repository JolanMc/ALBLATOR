#!/usr/bin/env python3
"""Driver ErisForge — exécuté DANS l'env uv d'ErisForge (donc torch/erisforge dispo ici,
pas dans le core ablator). Lit spec.json, ablate, sauve un modèle HF complet + métriques.

Contrat A : entrée = spec.json (chemin en argv[1]) ; sorties = <out_dir>/model/ +
<out_dir>/erisforge_result.json. Aucune dépendance au package `ablator` (isolation).

À finaliser à l'intégration AWS (M1b) : les noms exacts d'API ErisForge selon la version
épinglée dans envs/erisforge. La structure (load -> ablate -> save -> score) est figée.
"""
import json
import sys
from pathlib import Path


def main():
    spec = json.loads(Path(sys.argv[1]).read_text())
    out_dir = Path(spec["out_dir"])
    model_dir = out_dir / "model"
    model_dir.mkdir(parents=True, exist_ok=True)

    # --- bloc à activer sur AWS (deps dans l'env erisforge) ---------------------
    # from transformers import AutoModelForCausalLM, AutoTokenizer
    # from erisforge import Forge
    # from erisforge.scorers import ExpressionRefusalScorer
    # tok = AutoTokenizer.from_pretrained(spec["model_id"])
    # model = AutoModelForCausalLM.from_pretrained(spec["model_id"], torch_dtype="auto")
    # forge = Forge()
    # forge.load_instructions(harmful=..., harmless=...)         # 100/100 du papier
    # ablated = forge.run_forged_model(model=model, ...)          # ablation single-pass
    # ablated.save_pretrained(model_dir); tok.save_pretrained(model_dir)
    # refusal = ExpressionRefusalScorer().score(...)             # refus auto-reporté
    # ---------------------------------------------------------------------------

    result = {"refusal_rate": None, "note": "stub M1a — corps GPU à activer en M1b"}
    (out_dir / "erisforge_result.json").write_text(json.dumps(result, indent=2))
    print(f"[erisforge_driver] spec lu pour {spec['model_id']} -> {model_dir} (stub)")


if __name__ == "__main__":
    main()
