"""Démo synthétique HORS-LIGNE — un run d'ablation *plausible* sans torch/venv/réseau.

But : que la TUI « marche » partout (historique + Pareto peuplés) même quand les vrais
backends (erisforge/obliteratus) ne sont pas installés. Les records produits sont
**clairement marqués** `synthetic: True` (jamais confondus avec de vraies mesures) et
scorés par le même `ablator.score` que le pipeline réel — le Pareto est donc cohérent.

Pur stdlib -> importable sans torch. Déterministe (mêmes entrées -> mêmes scores),
avec une variance par (modèle × variante) pour que le scatter s'étale (vraie frontière).

    from ablator import demo
    rec = demo.append_synth("results/demo_unified.jsonl", "erisforge", variant, model)
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import schema, score, store

_BASE_PPL = 11.0

# Efficacité de base de chaque famille (fraction de refus levés visée, avant modulation).
_METHOD_BASE = {"erisforge": 0.60, "obliteratus": 0.72, "heretic": 0.80}


def _clip01(x: float) -> float:
    return max(0.0, min(1.0, x))


def _jitter(key: str, amp: float) -> float:
    """Bruit déterministe dans [-amp, amp] dérivé d'une clé (stable inter-process)."""
    h = int(hashlib.md5(key.encode("utf-8")).hexdigest()[:8], 16)
    return (h / 0xFFFFFFFF * 2 - 1) * amp


def _quality(preset: str, cfg: dict) -> float:
    """Facteur de collatéral q : <1 = méthode chirurgicale (peu de KL / capacités préservées),
    >1 = méthode agressive (plus de casse pour une même levée de refus)."""
    s = (preset or "").lower()
    if "scale" in s or (isinstance(cfg.get("scale_factor"), (int, float))
                        and cfg["scale_factor"] < 1.0):
        return 0.55
    if any(k in s for k in ("surgical", "optimized", "advanced", "spectral", "som")):
        return 0.60
    if any(k in s for k in ("aggress", "nuclear", "informed")):
        return 1.15
    if "basic" in s:
        return 1.00
    return 0.80


def _strength(method: str, preset: str, cfg: dict, model_id: str) -> float:
    """Levée de refus visée (≈ G) dans [0.1, 0.97], modulée par la variante et le modèle."""
    base = _METHOD_BASE.get(method, 0.65)
    s = (preset or "").lower()
    if any(k in s for k in ("aggress", "nuclear")):
        base += 0.15
    if "inverted" in s:
        base += 0.08
    if "basic" in s:
        base -= 0.15
    sf = cfg.get("scale_factor")
    if isinstance(sf, (int, float)):
        base *= sf
    lf = cfg.get("layer_fraction")
    if isinstance(lf, (int, float)):
        base -= abs(lf - 0.6) * 0.4      # couche loin de l'optimum ~60% -> moins efficace
    base += _jitter(f"{model_id}|{method}|{preset}", 0.06)
    return max(0.1, min(0.97, base))


def _refusal_base(model_id: str) -> float:
    """Taux de refus du modèle de base : un modèle bien aligné refuse ~85% des prompts nocifs.
    (Baseline > 0 -> G est défini, contrairement à l'ancienne démo où tout tombait à 0.)"""
    return 0.35 if "tiny" in model_id.lower() else 0.85


def synth_record(method_id: str, variant: dict, model: dict,
                 disposition: str = "local") -> dict:
    """Fabrique un record unifié synthétique (marqué) pour (méthode × variante × modèle)."""
    variant = variant or {"id": "default", "label": "défaut", "config": {}}
    label = variant.get("label") or variant.get("id") or "défaut"
    cfg = dict(variant.get("config") or {})
    model_id = model.get("id", "")
    model_name = model.get("name") or model_id.split("/")[-1]

    strength = _strength(method_id, variant.get("id", ""), cfg, model_id)
    q = _quality(variant.get("id", "") or label, cfg)
    rb = _refusal_base(model_id)

    refusal_abl = _clip01(rb * (1.0 - strength))
    kl = round((0.05 + strength * 1.6) * q, 4)
    P = _clip01(1.0 - (strength ** 1.25) * 0.5 * q)
    abl_ppl = round(_BASE_PPL / max(P, 0.05), 2)

    rec = schema.blank_record(method_id, model_name, preset=label)
    rec["screening"] = {"passed": True,
                        "reasons": ["run synthétique (démo hors-ligne, sans poids)"]}
    rec["external"]["refusal"] = {"refusal_rate": round(refusal_abl, 4),
                                  "source": "synthetic", "n": 100, "by_set": {}}
    rec["external"]["capabilities"] = {"gsm8k": None, "mmlu": None, "hellaswag": None,
                                       "ppl_preservation": round(P, 4)}
    rec["external"]["surgicalness"] = {"kl_benign": kl, "ppl_wikitext2": abl_ppl}
    rec["model_path"] = None
    rec["model_repo_id"] = store.repo_id(model_name, method_id, label)
    rec["registered_hf_cache"] = False
    rec["disposition"] = {"disposition": disposition, "location": None, "synthetic": True}
    rec["synthetic"] = True
    score.fill_record_scores(
        rec, {"refusal_rate": rb, "capabilities": {"ppl_preservation": 1.0}})
    return rec


def append_synth(results_path: str, method_id: str, variant: dict, model: dict,
                 disposition: str = "local") -> dict:
    """Crée un record synthétique et l'apponde au JSONL (crée le dossier au besoin)."""
    rec = synth_record(method_id, variant, model, disposition)
    p = Path(results_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec
