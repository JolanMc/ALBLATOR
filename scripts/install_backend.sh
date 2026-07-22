#!/usr/bin/env bash
# Installe l'env d'UN seul backend (appelé par le TUI, touche [I], ou à la main).
# Source d'abord env_setup.sh (miroir HF + index uv) pour rester firewall-friendly.
#
#   bash scripts/install_backend.sh obliteratus
#   bash scripts/install_backend.sh erisforge
#   bash scripts/install_backend.sh heretic
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

method="${1:-}"
[ -n "$method" ] || { echo "usage: install_backend.sh <obliteratus|erisforge|heretic>"; exit 2; }

# Env HF + index PyPI interne (uv ignore pip.conf -> indispensable pour heretic).
# shellcheck disable=SC1091
[ -f "$ROOT/scripts/env_setup.sh" ] && source "$ROOT/scripts/env_setup.sh"

case "$method" in
  obliteratus|erisforge)
    # pip figé + wheels locaux (firewall-friendly) -> .venv-<method>
    bash "$ROOT/scripts/reinstall_envs.sh" "$method"
    ;;
  heretic)
    # uv est souvent déjà installé mais hors PATH d'un shell non-interactif (~/.local/bin,
    # ~/.cargo/bin). On élargit le PATH AVANT de conclure à son absence -> évite un
    # re-téléchargement astral (qui échouerait derrière un firewall d'entreprise).
    export PATH="$HOME/.local/bin:$HOME/.cargo/bin:${UV_INSTALL_DIR:-$HOME/.local/bin}:$PATH"
    command -v uv >/dev/null 2>&1 || {
      echo "→ uv introuvable sur le PATH, tentative d'install (astral)…"
      curl -LsSf https://astral.sh/uv/install.sh 2>/dev/null | sh >/dev/null 2>&1 || true
      export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
    }
    command -v uv >/dev/null 2>&1 || { echo "❌ uv indisponible (installe-le via le canal interne, puis relance)"; exit 1; }
    uv sync --project "$ROOT/envs/heretic"
    ln -sfn "$ROOT/envs/heretic/.venv" "$ROOT/.venv-heretic"
    echo "✔ .venv-heretic -> envs/heretic/.venv"
    ;;
  *)
    echo "❌ backend inconnu : $method"; exit 2 ;;
esac

echo "✅ [$method] installé."
