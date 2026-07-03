#!/usr/bin/env bash
# Réinstalle les environnements virtuels par backend à l'identique (versions figées).
#
# Usage :
#   bash scripts/reinstall_envs.sh                 # tous les envs disponibles
#   bash scripts/reinstall_envs.sh erisforge       # un seul
#
# Pré-requis : python3.12 + le dossier vendor/ (inclus dans le projet).
# Les versions exactes viennent de requirements-frozen/<env>.txt (gel du 2026-07-03).
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

PY="${PYTHON:-python3.12}"
command -v "$PY" >/dev/null 2>&1 || { echo "❌ $PY introuvable (installe Python 3.12)"; exit 1; }

# vendor/ est gitignoré -> absent d'un git clone / zip git-aware. On le récupère au besoin.
if [ ! -d "vendor/ErisForge" ] || [ ! -d "vendor/OBLITERATUS" ]; then
  echo "ℹ vendor/ incomplet -> récupération des sources upstream…"
  bash "$PROJECT_ROOT/scripts/fetch_vendor.sh"
fi

# Chemin absolu d'origine du gel, à réécrire vers le PROJECT_ROOT courant (portabilité AWS).
FROZEN_ORIGIN="/home/jolan-m/ablator"

reinstall_env() {
  local name="$1"                       # erisforge | obliteratus
  local venv=".venv-${name}"
  local req="requirements-frozen/${name}.txt"

  [ -f "$req" ] || { echo "⏭  $name : $req absent, ignoré"; return 0; }

  echo "=== [$name] (re)création de $venv avec $PY ==="
  rm -rf "$venv"
  "$PY" -m venv "$venv"
  "$venv/bin/python" -m pip install --upgrade pip wheel >/dev/null

  # Réécrit les refs locales 'file:///.../vendor' vers le chemin réel de ce projet.
  local tmp
  tmp="$(mktemp)"
  sed "s|file://${FROZEN_ORIGIN}/vendor|file://${PROJECT_ROOT}/vendor|g" "$req" > "$tmp"

  echo "=== [$name] pip install (versions figées, ~quelques min / plusieurs Go CUDA) ==="
  "$venv/bin/python" -m pip install -r "$tmp"
  rm -f "$tmp"

  echo "✅ [$name] prêt -> $venv/bin/python"
  echo
}

targets=("$@")
if [ ${#targets[@]} -eq 0 ]; then
  targets=(erisforge obliteratus)
fi

for t in "${targets[@]}"; do
  reinstall_env "$t"
done

cat <<'EOF'
────────────────────────────────────────────────────────────
Heretic (env GPU-only) : non géré ici — il exige uv + le graphe
verrouillé de vendor/heretic/uv.lock (torch 2.9.1 / transformers 5.6.2 …).
Sur la bécane AWS :
    cd vendor/heretic && uv sync         # crée vendor/heretic/.venv
────────────────────────────────────────────────────────────
EOF
echo "Terminé."
