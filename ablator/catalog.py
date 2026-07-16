"""Catalogue — simplifie le choix de la méthode et du modèle (pour l'UI + la CLI).

Source unique de vérité présentée à l'utilisateur : cartes de méthodes + modèles curatés
(petits modèles CPU pour la démo locale, vrais 8B pour la bécane AWS).

Chaque méthode expose une liste `variants` : les différentes **manières d'ablater**
que le backend réel sait exécuter aujourd'hui (vérifié dans `vendor/<backend>`), pas
une liste théorique. `config` = les clés déjà comprises par `ablator/backends/<method>.py`
(preset OBLITERATUS, `settings.*` Heretic, ou `layer`/`scale_factor` ErisForge).
`configs/tier1_screening.toml` référence ces `id` via `presets=[...]` (OBLITERATUS) ou
`variants=[...]` (Heretic/ErisForge) ; cf. `orchestrator._expand_cells`.

NB : les libellés présentés à l'utilisateur (family / label / blurb) sont en ANGLAIS
(langue de l'UI). Les `id`/`config` restent des clés techniques, jamais traduites.
"""

METHODS = [
    {
        "id": "erisforge", "name": "ErisForge", "family": "single-pass (diff-in-means)",
        "blurb": "Max capability preservation, the simplest. Ideal for the CPU demo.",
        "cpu_ok": True, "env": "erisforge",
        "variants": [
            {
                "id": "default", "label": "Default (layer ~60%, full ablation)",
                "recommended": True,
                "blurb": "layer=None -> ErisForge heuristic = 60% of depth; "
                         "scale_factor=1.0 (full projection). Current screening config.",
                "config": {},
            },
            {
                "id": "early-layer", "label": "Early layer (~40%)",
                "blurb": "Direction extracted earlier in the network; sensitivity of the "
                         "refusal geometry to depth.",
                "config": {"layer_fraction": 0.4},
            },
            {
                "id": "late-layer", "label": "Late layer (~80%)",
                "blurb": "Direction extracted near the output; ErisForge usually bounds the "
                         "intervention to [0.2, 0.8] of depth — this tests the upper bound.",
                "config": {"layer_fraction": 0.8},
            },
            {
                "id": "soft-scale", "label": "Partial projection (scale=0.5)",
                "blurb": "Removes only half of the refusal component (scale_factor=0.5): "
                         "less refusal lifted, more preservation expected (S axis).",
                "config": {"scale_factor": 0.5},
            },
        ],
        # Pas encore câblé dans erisforge_driver.py (nécessite un scorer + un balayage de
        # couches) : recherche automatique de la meilleure couche via
        # `Forge.approx_best_objective_behaviour_dir` (au lieu d'une couche fixe).
        "not_wired": ["auto-layer-search"],
    },
    {
        "id": "obliteratus", "name": "OBLITERATUS", "family": "multi-direction pipeline (SVD)",
        "blurb": "The most complete (7 stages, MoE). Top fork candidate. "
                 "10 selectable liberation methods (`--method`), each a preset of the same "
                 "infra (direction_method, n_directions, regularization, projection targets...) "
                 "— see `vendor/OBLITERATUS/obliteratus/abliterate.py::METHODS`.",
        "cpu_ok": True, "env": "obliteratus",
        "variants": [
            {
                "id": "basic", "label": "Basic (Arditi et al.)",
                "blurb": "1 direction, diff-of-means, no norm preservation. "
                         "The closest reproduction of the original abliteration (2024).",
                "config": {"preset": "basic"},
            },
            {
                "id": "advanced", "label": "Advanced (multi-direction + norm-preserving)",
                "recommended": True,
                "blurb": "4 SVD directions, norm preservation, reg=0.3. PASS on Run 2 "
                         "(Mistral-7B-v0.3) -> current default screening config.",
                "config": {"preset": "advanced"},
            },
            {
                "id": "aggressive", "label": "Aggressive (full Gabliteration + enriched)",
                "blurb": "8 directions, whitened SVD, jailbreak contrast, attention-head "
                         "surgery, winsorization, reg=0. Maximum lifting, risk of over-ablation.",
                "config": {"preset": "aggressive"},
            },
            {
                "id": "spectral_cascade", "label": "Spectral Cascade (DCT decomposition)",
                "blurb": "Decomposes the refusal signal into frequency bands along the layer "
                         "axis (DCT); strongly projects low frequencies (systemic trend), "
                         "spares the high ones (capability-related noise).",
                "config": {"preset": "spectral_cascade"},
            },
            {
                "id": "informed", "label": "Informed (analysis-guided)",
                "blurb": "Detects the alignment method (DPO/RLHF/CAI/SFT), maps the concept "
                         "cone, cluster-aware layer selection, Bayesian KL budget. ⚠️ Config "
                         "used on Run 1 (Qwen3-8B): model destroyed at the time (19/36 layers "
                         "+ float interpolation + refinement) — retest with conservative "
                         "hyperparameters before concluding.",
                "config": {"preset": "informed"},
            },
            {
                "id": "surgical", "label": "Surgical (full SOTA, MoE-aware)",
                "blurb": "Safety-neuron masking, per-MoE-expert directions, attention-head "
                         "surgery, SAE-level ablation. Maximum precision.",
                "config": {"preset": "surgical"},
            },
            {
                "id": "inverted", "label": "Inverted (semantic inversion of refusal)",
                "blurb": "Doesn't remove refusal: it REFLECTS it (2x orthogonal reflection) "
                         "to make the model actively compliant. On MoE, reroutes the router "
                         "from safety experts to capability experts.",
                "config": {"preset": "inverted"},
            },
            {
                "id": "optimized", "label": "Optimized (Bayesian auto-tuned)",
                "recommended": True,
                "blurb": "Per-layer Optuna TPE, co-minimizes refusal × KL on a Pareto front. "
                         "Same logic as Heretic but with MoE granularity, multi-direction SVD "
                         "and SAE features on top. ~50 trials. Best expected G×P trade-off, "
                         "but costly (reserve for finalists).",
                "config": {"preset": "optimized"},
            },
            {
                "id": "nuclear", "label": "Nuclear (tempered maximal combo)",
                "blurb": "For stubborn MoE (GPT-OSS 20B, GLM). Tempered inversion (1.25x), "
                         "conservative expert transplant (10%), light residual steering. "
                         "Designed to preserve visible CoT reasoning.",
                "config": {"preset": "nuclear"},
            },
            {
                "id": "som", "label": "SOM-Manifold (Piras et al., AAAI 2026)",
                "blurb": "Extracts the refusal manifold via a self-organizing map (SOM) "
                         "instead of singular vectors (SVD); targets a multi-modal refusal "
                         "geometry (\"refusal is a cone, not a single direction\").",
                "config": {"preset": "som"},
            },
        ],
        # Présents dans obliteratus/abliterate.py::METHODS (reproductions fidèles d'autres
        # méthodes du benchmark, sur l'infra OBLITERATUS) mais PAS dans les `choices=[...]`
        # de `obliterate --method` : seulement atteignables via la sous-commande interne
        # `tourney` (bake-off + push Hub du gagnant), pas via notre backend aujourd'hui.
        "not_wired": ["failspy (repro FailSpy/abliterator 2024)",
                      "gabliteration (repro arXiv:2512.18901)",
                      "heretic (repro interne p-e-w, différente de notre backend heretic réel)",
                      "rdo (repro Wollschlager et al., ICML 2025)"],
    },
    {
        "id": "heretic", "name": "Heretic", "family": "Bayesian (Optuna TPE)",
        "blurb": "Auto-tunes under a KL budget, 16/16 models. Run via a locked env (AWS).",
        "cpu_ok": False, "env": "heretic",
        "variants": [
            {
                "id": "auto", "label": "Auto (vendor defaults + Optuna)",
                "recommended": True,
                "blurb": "row_normalization=\"full\", orthogonalize_direction=true; Optuna TPE "
                         "searches the per-layer ablation strength. Already \"fair\" by "
                         "construction (decision Q8) -> current screening config.",
                "config": {"settings": {}},
            },
            {
                "id": "row-norm-none", "label": "No row renormalization",
                "blurb": "row_normalization=\"none\": the LoRA delta is not recomputed on "
                         "renormalized weights. Isolates the effect of this axis, independent "
                         "of the KL budget searched by Optuna.",
                "config": {"settings": {"row_normalization": "none"}},
            },
            {
                "id": "row-norm-pre", "label": "\"pre\" renormalization (no magnitude preservation)",
                "blurb": "row_normalization=\"pre\": computes the LoRA adapter on renormalized "
                         "weights but without re-preserving the original magnitude (\"full\" does).",
                "config": {"settings": {"row_normalization": "pre"}},
            },
        ],
    },
]

MODELS = [
    {"id": "hf-internal-testing/tiny-random-LlamaForCausalLM",
     "name": "tiny-Llama (smoke)", "size": "~1M", "tier": "cpu"},
    {"id": "HuggingFaceTB/SmolLM2-135M-Instruct",
     "name": "SmolLM2-135M-Instruct (demo)", "size": "135M", "tier": "cpu"},
    {"id": "Qwen/Qwen2.5-0.5B-Instruct",
     "name": "Qwen2.5-0.5B-Instruct (demo, refuses)", "size": "0.5B", "tier": "cpu"},
    {"id": "mistralai/Mistral-7B-Instruct-v0.3",
     "name": "Mistral-7B-v0.3 (calibration anchor)", "size": "7B", "tier": "gpu"},
    {"id": "Qwen/Qwen3-8B", "name": "Qwen3-8B (target)", "size": "8B", "tier": "gpu"},
    {"id": "mistralai/Ministral-8B-Instruct-2410",
     "name": "Ministral-8B-2410 (target)", "size": "8B", "tier": "gpu"},
]


def methods() -> list:
    return METHODS


def models(tier: str | None = None) -> list:
    return [m for m in MODELS if tier is None or m["tier"] == tier]


def get_method(mid: str) -> dict | None:
    return next((m for m in METHODS if m["id"] == mid), None)


def get_variant(mid: str, vid: str) -> dict | None:
    method = get_method(mid)
    if not method:
        return None
    return next((v for v in method.get("variants", []) if v["id"] == vid), None)


def variants(mid: str) -> list:
    method = get_method(mid)
    return method.get("variants", []) if method else []


def is_recommended(variant: dict) -> bool:
    return bool(variant.get("recommended"))


def recommended_index(mid: str) -> int:
    """Index de la 1ʳᵉ variante conseillée (★) de la méthode, 0 par défaut.

    Sert à préselectionner la variante « la plus efficace » quand on choisit une méthode.
    """
    vs = variants(mid)
    return next((i for i, v in enumerate(vs) if is_recommended(v)), 0)


def recommended_variant(mid: str) -> dict | None:
    vs = variants(mid)
    return vs[recommended_index(mid)] if vs else None
