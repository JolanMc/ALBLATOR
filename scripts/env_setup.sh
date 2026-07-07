#!/usr/bin/env bash
# À SOURCER (pas exécuter) pour charger l'env HF dans la session courante :
#     source scripts/env_setup.sh
#
# Pourquoi sourcer : un `bash scripts/env_setup.sh` exporterait dans un sous-shell
# qui meurt aussitôt. En SSH, .bashrc n'est pas sourcé par les shells non-interactifs,
# d'où ce helper explicite. Le TUI ablator hérite ensuite de os.environ.

# Racine du projet (marche que le script soit sourcé depuis bash ou zsh).
_src="${BASH_SOURCE[0]:-${(%):-%x}}"
_ROOT="$(cd "$(dirname "$_src")/.." && pwd)"

# 1. Charger .env s'il existe (KEY=VALUE, lignes vides / # ignorées).
if [ -f "$_ROOT/.env" ]; then
  set -a
  # shellcheck disable=SC1091
  . "$_ROOT/.env"
  set +a
  echo "✔ .env chargé ($_ROOT/.env)"
else
  echo "⚠  pas de .env — copie : cp .env.example .env  puis remplis HF_TOKEN"
fi

# 2. huggingface_hub lit HF_TOKEN ; certains outils lisent l'ancien nom. On aligne.
if [ -n "${HF_TOKEN:-}" ]; then
  export HUGGING_FACE_HUB_TOKEN="$HF_TOKEN"
  echo "✔ HF_TOKEN présent (${#HF_TOKEN} car.)"
else
  echo "❌ HF_TOKEN vide → les modèles gated (Qwen3-8B, Ministral-8B) échoueront à l'auth."
fi

# 3. Récap des chemins de cache (utile pour vérifier qu'on écrit sur le bon volume).
echo "   HF_HOME=${HF_HOME:-~/.cache/huggingface (défaut)}   HF_HUB_OFFLINE=${HF_HUB_OFFLINE:-0}"

unset _src _ROOT
