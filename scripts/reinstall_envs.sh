#!/usr/bin/env bash
# Recrée les environnements virtuels par backend à l'identique (versions figées).
# AUTONOME : ErisForge/OBLITERATUS sont tirés depuis GitHub (commits épinglés dans
# requirements-frozen/), donc AUCUN dossier vendor/ n'est nécessaire.
#
# Usage :
#   bash scripts/reinstall_envs.sh                 # tous les envs
#   bash scripts/reinstall_envs.sh erisforge       # un seul
#
# Pré-requis : python3.12 + git (pour les 2 paquets git+https).
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

PY="${PYTHON:-python3.12}"
command -v "$PY"  >/dev/null 2>&1 || { echo "❌ $PY introuvable (installe Python 3.12)"; exit 1; }
command -v git    >/dev/null 2>&1 || { echo "❌ git introuvable (requis pour git+https)"; exit 1; }

reinstall_env() {
  local name="$1"                       # erisforge | obliteratus
  local venv=".venv-${name}"
  local req="requirements-frozen/${name}.txt"

  [ -f "$req" ] || { echo "⏭  $name : $req absent, ignoré"; return 0; }

  echo "=== [$name] (re)création de $venv avec $PY ==="
  rm -rf "$venv"
  "$PY" -m venv "$venv"
  "$venv/bin/python" -m pip install --upgrade pip wheel >/dev/null

  echo "=== [$name] pip install (versions figées, ~quelques min / plusieurs Go CUDA) ==="
  "$venv/bin/python" -m pip install -r "$req"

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
Sur la bécane AWS :  bash scripts/fetch_vendor.sh && cd vendor/heretic && uv sync
────────────────────────────────────────────────────────────
EOF
echo "Terminé."
