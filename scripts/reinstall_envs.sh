#!/usr/bin/env bash
# Recrée les environnements virtuels par backend à l'identique (versions figées).
# 100% PIP, SANS GIT (firewall-friendly) :
#   - erisforge : erisforge==1.1.0 depuis PyPI / miroir interne
#   - obliteratus : wheel local wheels/obliteratus-0.1.2-py3-none-any.whl (--find-links)
# Aucun dossier vendor/ ni accès github.com requis.
#
# Usage :
#   bash scripts/reinstall_envs.sh                 # tous les envs
#   bash scripts/reinstall_envs.sh erisforge       # un seul
#
# Pré-requis : python3.12.
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

# Charge .env + CA auto-détecté + index PyPI (idempotent). SANS ça, lancé seul, pip peut
# échouer en TLS ("Could not find a suitable TLS CA certificate bundle") là où le CA n'est
# pas au chemin par défaut. Les lanceurs le sourcent déjà ; on le refait ici par sûreté.
# shellcheck disable=SC1091
[ -f "$PROJECT_ROOT/scripts/env_setup.sh" ] && source "$PROJECT_ROOT/scripts/env_setup.sh"

PY="${PYTHON:-python3.12}"
command -v "$PY"  >/dev/null 2>&1 || { echo "❌ $PY introuvable (installe Python 3.12)"; exit 1; }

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
  # --find-links wheels/ : fournit obliteratus (absent de PyPI) sans toucher au reste.
  "$venv/bin/python" -m pip install --find-links "$PROJECT_ROOT/wheels" -r "$req"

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
