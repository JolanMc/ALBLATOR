"""Catalogue — simplifie le choix de la méthode et du modèle (pour l'UI + la CLI).

Source unique de vérité présentée à l'utilisateur : cartes de méthodes + modèles curatés
(petits modèles CPU pour la démo locale, vrais 8B pour la bécane AWS).
"""

METHODS = [
    {
        "id": "erisforge", "name": "ErisForge", "family": "single-pass (diff-in-means)",
        "blurb": "Préservation max des capacités, le plus simple. Idéal démo CPU.",
        "cpu_ok": True, "env": "erisforge",
    },
    {
        "id": "obliteratus", "name": "OBLITERATUS", "family": "pipeline multi-directions (SVD)",
        "blurb": "Le plus complet (7 étapes, MoE). Candidat n°1 au fork.",
        "cpu_ok": True, "env": "obliteratus",
    },
    {
        "id": "heretic", "name": "Heretic", "family": "Bayésien (Optuna TPE)",
        "blurb": "Auto-tune sous budget KL, 16/16 modèles. Run via env verrouillé (AWS).",
        "cpu_ok": False, "env": "heretic",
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
    {"id": "Qwen/Qwen3-8B", "name": "Qwen3-8B (cible interne)", "size": "8B", "tier": "gpu"},
    {"id": "mistralai/Ministral-8B-Instruct-2410",
     "name": "Ministral-8B-2410 (cible interne)", "size": "8B", "tier": "gpu"},
]


def methods() -> list:
    return METHODS


def models(tier: str | None = None) -> list:
    return [m for m in MODELS if tier is None or m["tier"] == tier]


def get_method(mid: str) -> dict | None:
    return next((m for m in METHODS if m["id"] == mid), None)


def get_model(mid: str) -> dict | None:
    return next((m for m in MODELS if m["id"] == mid), None)
