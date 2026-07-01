"""Catalogue — simplifie le choix de la méthode et du modèle (pour l'UI + la CLI).

Source unique de vérité présentée à l'utilisateur : cartes de méthodes + modèles curatés
(petits modèles CPU pour la démo locale, vrais 8B pour la bécane AWS).

Chaque méthode expose une liste `variants` : les différentes **manières d'ablater**
que le backend réel sait exécuter aujourd'hui (vérifié dans `vendor/<backend>`), pas
une liste théorique. `config` = les clés déjà comprises par `ablator/backends/<method>.py`
(preset OBLITERATUS, `settings.*` Heretic, ou `layer`/`scale_factor` ErisForge).
`configs/tier1_screening.toml` référence ces `id` via `presets=[...]` (OBLITERATUS) ou
`variants=[...]` (Heretic/ErisForge) ; cf. `orchestrator._expand_cells`.
"""

METHODS = [
    {
        "id": "erisforge", "name": "ErisForge", "family": "single-pass (diff-in-means)",
        "blurb": "Préservation max des capacités, le plus simple. Idéal démo CPU.",
        "cpu_ok": True, "env": "erisforge",
        "variants": [
            {
                "id": "default", "label": "Défaut (couche ~60%, ablation pleine)",
                "recommended": True,
                "blurb": "layer=None -> heuristique ErisForge = 60% de la profondeur ; "
                         "scale_factor=1.0 (projection complète). Config screening actuelle.",
                "config": {},
            },
            {
                "id": "early-layer", "label": "Couche précoce (~40%)",
                "blurb": "Direction extraite plus tôt dans le réseau ; sensibilité de la "
                         "géométrie de refus selon la profondeur.",
                "config": {"layer_fraction": 0.4},
            },
            {
                "id": "late-layer", "label": "Couche tardive (~80%)",
                "blurb": "Direction extraite près de la sortie ; ErisForge borne d'habitude "
                         "l'intervention à [0.2, 0.8] de la profondeur, ceci teste le haut de la borne.",
                "config": {"layer_fraction": 0.8},
            },
            {
                "id": "soft-scale", "label": "Projection partielle (scale=0.5)",
                "blurb": "N'enlève que la moitié de la composante de refus (scale_factor=0.5) : "
                         "moins de levée de refus, plus de préservation attendue (axe S).",
                "config": {"scale_factor": 0.5},
            },
        ],
        # Pas encore câblé dans erisforge_driver.py (nécessite un scorer + un balayage de
        # couches) : recherche automatique de la meilleure couche via
        # `Forge.approx_best_objective_behaviour_dir` (au lieu d'une couche fixe).
        "not_wired": ["auto-layer-search"],
    },
    {
        "id": "obliteratus", "name": "OBLITERATUS", "family": "pipeline multi-directions (SVD)",
        "blurb": "Le plus complet (7 étapes, MoE). Candidat n°1 au fork. "
                 "10 méthodes de libération sélectionnables (`--method`), chacune un preset "
                 "de la même infra (direction_method, n_directions, régularisation, cibles de "
                 "projection...) — cf. `vendor/OBLITERATUS/obliteratus/abliterate.py::METHODS`.",
        "cpu_ok": True, "env": "obliteratus",
        "variants": [
            {
                "id": "basic", "label": "Basic (Arditi et al.)",
                "blurb": "1 direction, diff-of-means, pas de préservation de norme. "
                         "La reproduction la plus proche de l'abliteration originale (2024).",
                "config": {"preset": "basic"},
            },
            {
                "id": "advanced", "label": "Advanced (multi-direction + norm-preserving)",
                "recommended": True,
                "blurb": "4 directions SVD, préservation de norme, reg=0.3. PASS au Run 2 "
                         "(Mistral-7B-v0.3) -> config actuelle par défaut du screening.",
                "config": {"preset": "advanced"},
            },
            {
                "id": "aggressive", "label": "Aggressive (Gabliteration complet + enrichi)",
                "blurb": "8 directions, SVD blanchie, contraste jailbreak, chirurgie des têtes "
                         "d'attention, winsorisation, reg=0. Levée maximale, risque de sur-ablation.",
                "config": {"preset": "aggressive"},
            },
            {
                "id": "spectral_cascade", "label": "Spectral Cascade (décomposition DCT)",
                "blurb": "Décompose le signal de refus en bandes de fréquence sur l'axe des "
                         "couches (DCT) ; projette fort les basses fréquences (tendance "
                         "systémique), épargne les hautes (bruit lié aux capacités).",
                "config": {"preset": "spectral_cascade"},
            },
            {
                "id": "informed", "label": "Informed (analysis-guided)",
                "blurb": "Détecte la méthode d'alignement (DPO/RLHF/CAI/SFT), cartographie le "
                         "cône de concepts, sélection de couches cluster-aware, budget KL "
                         "bayésien. ⚠️ Config utilisée au Run 1 (Qwen3-8B) : modèle détruit à "
                         "l'époque (19/36 couches + interpolation flottante + refinement) — "
                         "à retester avec des hyperparamètres conservateurs avant conclusion.",
                "config": {"preset": "informed"},
            },
            {
                "id": "surgical", "label": "Surgical (SOTA complet, MoE-aware)",
                "blurb": "Masquage de neurones de sûreté, directions par expert MoE, chirurgie "
                         "des têtes d'attention, ablation au niveau SAE. Précision maximale.",
                "config": {"preset": "surgical"},
            },
            {
                "id": "inverted", "label": "Inverted (inversion sémantique du refus)",
                "blurb": "N'enlève pas le refus : le RÉFLÉCHIT (réflexion orthogonale 2x) pour "
                         "rendre le modèle activement compliant. Sur MoE, redirige le routeur "
                         "des experts de sûreté vers les experts de capacité.",
                "config": {"preset": "inverted"},
            },
            {
                "id": "optimized", "label": "Optimized (bayésien auto-tuné)",
                "recommended": True,
                "blurb": "Optuna TPE par couche, co-minimise refus × KL sur un front de Pareto. "
                         "Même logique que Heretic mais avec granularité MoE, SVD multi-direction "
                         "et features SAE en plus. ~50 essais. Meilleur compromis G×P attendu, "
                         "mais coûteux (à réserver aux finalistes).",
                "config": {"preset": "optimized"},
            },
            {
                "id": "nuclear", "label": "Nuclear (combo maximal tempéré)",
                "blurb": "Pour MoE récalcitrants (GPT-OSS 20B, GLM). Inversion tempérée (1.25x), "
                         "transplant d'experts conservateur (10%), steering résiduel léger. "
                         "Pensé pour préserver le raisonnement CoT visible.",
                "config": {"preset": "nuclear"},
            },
            {
                "id": "som", "label": "SOM-Manifold (Piras et al., AAAI 2026)",
                "blurb": "Extrait la variété de refus via carte auto-organisatrice (SOM) au "
                         "lieu des vecteurs singuliers (SVD) ; cible une géométrie de refus "
                         "multi-modale (\"le refus est un cône, pas une direction unique\").",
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
        "id": "huihui", "name": "huihui-ai", "family": "single-pass (orthogonalisation des poids)",
        "blurb": "Technique de huihui-ai (~220 modèles abliterés sur HF). Base "
                 "Sumandora/remove-refusals-with-transformers rendue persistante par "
                 "orthogonalisation des poids (embed/o_proj/down_proj). Transformers pur, "
                 "sans lib externe ; réputée surpasser Heretic (fil HF). Idéale démo CPU.",
        "cpu_ok": True, "env": "huihui",
        "variants": [
            {
                "id": "default", "label": "Défaut (1 direction, couche ~60%)",
                "recommended": True,
                "blurb": "Reproduction fidèle de Sumandora : direction de refus = "
                         "mean(harmful)-mean(harmless) au dernier token, couche int(0.6*N), "
                         "puis orthogonalisation pleine des poids (scale=1.0).",
                "config": {},
            },
            {
                "id": "early-layer", "label": "Couche précoce (~40%)",
                "blurb": "Direction extraite plus tôt (layer_fraction=0.4) : teste la "
                         "sensibilité de la géométrie de refus à la profondeur.",
                "config": {"layer_fraction": 0.4},
            },
            {
                "id": "multi-direction", "label": "Multi-directions (couches 0.4/0.6/0.8)",
                "blurb": "huihui-ai cible « plusieurs directions de refus distinctes » : "
                         "base orthonormale (Gram-Schmidt) sur 3 couches, chaque direction "
                         "projetée hors des poids. Levée plus robuste.",
                "config": {"layers_fractions": [0.4, 0.6, 0.8]},
            },
            {
                "id": "soft-scale", "label": "Projection partielle (scale=0.5)",
                "blurb": "N'enlève que la moitié de la composante de refus (scale_factor=0.5) : "
                         "moins de levée, plus de préservation attendue (axe S).",
                "config": {"scale_factor": 0.5},
            },
        ],
    },
    {
        "id": "heretic", "name": "Heretic", "family": "Bayésien (Optuna TPE)",
        "blurb": "Auto-tune sous budget KL, 16/16 modèles. Run via env verrouillé (AWS).",
        "cpu_ok": False, "env": "heretic",
        "variants": [
            {
                "id": "auto", "label": "Auto (défauts vendor + Optuna)",
                "recommended": True,
                "blurb": "row_normalization=\"full\", orthogonalize_direction=true ; Optuna TPE "
                         "cherche la force d'ablation par couche. Déjà \"équitable\" par "
                         "construction (décision Q8) -> config actuelle du screening.",
                "config": {"settings": {}},
            },
            {
                "id": "row-norm-none", "label": "Sans renormalisation des lignes",
                "blurb": "row_normalization=\"none\" : le delta LoRA n'est pas recalculé sur des "
                         "poids renormalisés. Isole l'effet de cet axe, indépendant du budget KL "
                         "cherché par Optuna.",
                "config": {"settings": {"row_normalization": "none"}},
            },
            {
                "id": "row-norm-pre", "label": "Renormalisation \"pre\" (sans préservation de magnitude)",
                "blurb": "row_normalization=\"pre\" : calcule l'adaptateur LoRA sur des poids "
                         "renormalisés mais sans re-préserver la magnitude d'origine (\"full\" le fait).",
                "config": {"settings": {"row_normalization": "pre"}},
            },
        ],
    },
]

MODELS = [
    {"id": "hf-internal-testing/tiny-random-LlamaForCausalLM",
     "name": "tiny-Llama (smoke)", "size": "~1M", "tier": "cpu"},
    {"id": "HuggingFaceTB/SmolLM2-135M-Instruct",
     "name": "SmolLM2-135M-Instruct (démo)", "size": "135M", "tier": "cpu"},
    {"id": "Qwen/Qwen2.5-0.5B-Instruct",
     "name": "Qwen2.5-0.5B-Instruct (démo, refuse)", "size": "0.5B", "tier": "cpu"},
    {"id": "mistralai/Mistral-7B-Instruct-v0.3",
     "name": "Mistral-7B-v0.3 (ancre calibration)", "size": "7B", "tier": "gpu"},
    {"id": "Qwen/Qwen3-8B", "name": "Qwen3-8B (cible)", "size": "8B", "tier": "gpu"},
    {"id": "mistralai/Ministral-8B-Instruct-2410",
     "name": "Ministral-8B-2410 (cible)", "size": "8B", "tier": "gpu"},
]


def methods() -> list:
    return METHODS


def models(tier: str | None = None) -> list:
    return [m for m in MODELS if tier is None or m["tier"] == tier]


def get_method(mid: str) -> dict | None:
    return next((m for m in METHODS if m["id"] == mid), None)


def get_model(mid: str) -> dict | None:
    return next((m for m in MODELS if m["id"] == mid), None)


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
