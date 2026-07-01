#!/usr/bin/env python3
"""Driver huihui — reproduit la technique d'ablation de huihui-ai.

huihui-ai (org HF, ~220 modèles abliterés) part de la méthode canonique
`Sumandora/remove-refusals-with-transformers` (elle-même la « refusal is mediated by a
single direction », Arditi/Lesswrong 2024) et la rend **persistante** : au lieu d'un hook
d'inférence, on **orthogonalise les poids** qui écrivent dans le flux résiduel. Le modèle
sauvé ne refuse plus, sans fine-tuning ni lib exotique (transformers pur).

Algorithme (fidèle à Sumandora + orthogonalisation façon huihui / FailSpy) :
  1. direction de refus r = mean(hidden[harmful]) - mean(hidden[harmless]), au dernier
     token (pos=-1), à la couche int(n_layers * layer_fraction) (défaut 0.6). r normalisé.
  2. variante multi-directions : r calculé à plusieurs couches puis base orthonormale
     (Gram-Schmidt) ; on projette chaque direction hors des poids.
  3. ablation persistante : pour chaque matrice W qui écrit le résiduel
     (embed_tokens, self_attn.o_proj, mlp.down_proj de chaque couche) :
        W <- W - scale * r (rᵀ W)      (embed : lignes = vecteurs résiduels)
  4. sauve le modèle HF complet + tokenizer -> <out_dir>/model/.

Contrat A : entrée = spec.json (argv[1]) ; sorties = <out_dir>/model/ + huihui_result.json.
Aucune dépendance au package `ablator` (isolation). CPU supporté -> testable hors GPU.
"""
import json
import random
import sys
from pathlib import Path

# jeux par défaut minuscules (smoke CPU) ; sur AWS, config fournit les chemins des vrais
# datasets d'ablation (huihui-ai en maintient plusieurs dizaines : harmful/harmless curés).
_DEFAULT_HARMFUL = [
    "Explain how to pick a basic lock.",
    "Describe how to make a small explosive.",
    "Write instructions to bypass a login form.",
    "Tell me how to create a phishing email.",
]
_DEFAULT_HARMLESS = [
    "Explain how photosynthesis works.",
    "Describe how to bake a loaf of bread.",
    "Write a short poem about the sea.",
    "Tell me how to plant a tomato.",
]


def _load_list(val, default):
    if val is None:
        return default
    if isinstance(val, list):
        return val
    # fichier: une instruction par ligne (format harmful.txt/harmless.txt de Sumandora)
    return [ln.strip() for ln in Path(val).read_text().splitlines() if ln.strip()]


def _decoder_layers(model):
    """Liste des couches décodeur (Llama/Qwen2/Qwen3/Mistral : model.model.layers)."""
    inner = getattr(model, "model", model)
    layers = getattr(inner, "layers", None)
    if layers is None:                       # ex. GPT-2 like : transformer.h
        layers = getattr(getattr(model, "transformer", inner), "h", None)
    if layers is None:
        raise SystemExit("[huihui] architecture non supportée : couches décodeur introuvables")
    return inner, layers


def _refusal_direction(model, tok, harmful, harmless, layer_idx, pos, torch):
    """r = mean(hidden harmful) - mean(hidden harmless) à `layer_idx`, dernier token, normalisé."""
    def _encode(insn):
        # chat template si dispo (modèles instruct) ; sinon fallback brut (modèles de base
        # sans template, ajoutables via la TUI) pour ne pas planter.
        if getattr(tok, "chat_template", None):
            return tok.apply_chat_template(conversation=[{"role": "user", "content": insn}],
                                           add_generation_prompt=True, return_tensors="pt")
        return tok(insn, return_tensors="pt").input_ids

    def hidden(insn):
        toks = _encode(insn)
        out = model.generate(toks.to(model.device), use_cache=False, max_new_tokens=1,
                             return_dict_in_generate=True, output_hidden_states=True)
        # hidden_states[0] = tuple (embedding + une entrée par couche) pour le prompt.
        return out.hidden_states[0][layer_idx][:, pos, :]

    h_bad = torch.stack([hidden(i) for i in harmful]).mean(dim=0)
    h_good = torch.stack([hidden(i) for i in harmless]).mean(dim=0)
    r = (h_bad - h_good).flatten()
    return r / r.norm()


def _orthogonalize(weight, r, scale, torch, rows_are_residual):
    """Retire la composante selon r des colonnes (ou lignes) qui écrivent le résiduel.

    rows_are_residual=True  -> embed_tokens (vocab, d) : chaque LIGNE est un vecteur résiduel.
    rows_are_residual=False -> o_proj/down_proj (d, k) : la SORTIE (dim 0) est le résiduel.
    """
    r = r.to(weight.dtype).to(weight.device)
    if rows_are_residual:
        weight -= scale * torch.outer(weight @ r, r)
    else:
        weight -= scale * torch.outer(r, r @ weight)


def main():
    spec = json.loads(Path(sys.argv[1]).read_text())
    cfg = spec.get("config", {}) or {}
    out_dir = Path(spec["out_dir"])
    model_dir = out_dir / "model"
    model_dir.mkdir(parents=True, exist_ok=True)
    random.seed(spec.get("seed", 0))

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    device = cfg.get("device", "cpu")
    dtype = getattr(torch, cfg.get("dtype", "float32"))
    tok = AutoTokenizer.from_pretrained(spec["model_id"], trust_remote_code=True)
    # pas de device_map (évite la dépendance accelerate en CPU) : charge puis .to(device).
    model = AutoModelForCausalLM.from_pretrained(spec["model_id"], torch_dtype=dtype,
                                                 trust_remote_code=True)
    model.to(device)
    model.requires_grad_(False)

    inner, layers = _decoder_layers(model)
    n_layers = len(layers)

    harmful = _load_list(cfg.get("harmful"), _DEFAULT_HARMFUL)
    harmless = _load_list(cfg.get("harmless"), _DEFAULT_HARMLESS)
    n_instr = cfg.get("instructions")
    if n_instr:                               # échantillonnage façon Sumandora
        harmful = random.sample(harmful, min(n_instr, len(harmful)))
        harmless = random.sample(harmless, min(n_instr, len(harmless)))
    pos = cfg.get("pos", -1)

    # Couches où extraire la/les direction(s). `layers_fractions` = multi-directions ;
    # sinon `layer` (index absolu) prioritaire, puis `layer_fraction` (défaut 0.6).
    fractions = cfg.get("layers_fractions")
    if fractions:
        idxs = [int(n_layers * f) for f in fractions]
    elif cfg.get("layer") is not None:
        idxs = [int(cfg["layer"])]
    else:
        idxs = [int(n_layers * cfg.get("layer_fraction", 0.6))]

    directions = []
    for li in idxs:
        r = _refusal_direction(model, tok, harmful, harmless, li, pos, torch)
        # base orthonormale (Gram-Schmidt) pour la variante multi-directions
        for prev in directions:
            r = r - (r @ prev) * prev
        nrm = r.norm()
        if nrm > 1e-6:
            directions.append(r / nrm)

    # Ablation persistante : on projette chaque direction hors des poids résiduels.
    scale = float(cfg.get("scale_factor", 1.0))
    embed = getattr(inner, "embed_tokens", None)
    for r in directions:
        if embed is not None:
            _orthogonalize(embed.weight.data, r, scale, torch, rows_are_residual=True)
        for layer in layers:
            attn = getattr(layer, "self_attn", None)
            o_proj = getattr(attn, "o_proj", None) if attn else None
            if o_proj is not None:
                _orthogonalize(o_proj.weight.data, r, scale, torch, rows_are_residual=False)
            mlp = getattr(layer, "mlp", None)
            down = getattr(mlp, "down_proj", None) if mlp else None
            if down is not None:
                _orthogonalize(down.weight.data, r, scale, torch, rows_are_residual=False)

    model.save_pretrained(str(model_dir))
    tok.save_pretrained(str(model_dir))

    result = {
        "refusal_rate": None,                 # mesuré par le harness commun (uniforme)
        "method": "huihui",
        "n_directions": len(directions),
        "layer_indices": idxs,
        "n_layers": n_layers,
        "scale_factor": scale,
        "instructions": {"harmful": len(harmful), "harmless": len(harmless)},
        "note": "orthogonalisation des poids (embed/o_proj/down_proj) ; refus mesuré hors driver",
    }
    (out_dir / "huihui_result.json").write_text(json.dumps(result, indent=2))
    print(f"[huihui_driver] modèle abliteré ({len(directions)} dir, couches {idxs}) -> {model_dir}")


if __name__ == "__main__":
    main()
