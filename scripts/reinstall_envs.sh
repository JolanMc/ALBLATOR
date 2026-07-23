#!/usr/bin/env bash
# Recrée les environnements virtuels par backend à l'identique (versions figées).
# 100% PIP, SANS GIT (firewall-friendly) :
#   - erisforge : erisforge==1.1.0 depuis PyPI / miroir interne
#   - obliteratus : wheel local wheels/obliteratus-0.1.2-py3-none-any.whl (--find-links)
# Aucun dossier vendor/ ni accès github.com requis.
#
# GPU vs CPU AUTO (une seule commande partout) :
#   - bécane avec GPU NVIDIA (nvidia-smi) -> stack CUDA figée (comme avant).
#   - PC Linux/macOS sans GPU            -> retire nvidia-*/triton + torch CPU (léger).
#   Forcer : ABLATOR_CPU=1  ou  ABLATOR_GPU=1.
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

# --- Mode CPU vs GPU (auto) -------------------------------------------------
if [ "${ABLATOR_CPU:-0}" = "1" ]; then MODE=cpu
elif [ "${ABLATOR_GPU:-0}" = "1" ]; then MODE=gpu
elif command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi >/dev/null 2>&1; then MODE=gpu
else MODE=cpu
fi
echo "→ install mode : $MODE   (force via ABLATOR_CPU=1 / ABLATOR_GPU=1)"

reinstall_env() {
  local name="$1"                       # erisforge | obliteratus
  local venv=".venv-${name}"
  local req="requirements-frozen/${name}.txt"

  [ -f "$req" ] || { echo "⏭  $name : $req absent, ignoré"; return 0; }

  echo "=== [$name] (re)création de $venv avec $PY ==="
  rm -rf "$venv"
  "$PY" -m venv "$venv"
  "$venv/bin/python" -m pip install --upgrade pip wheel >/dev/null

  # --find-links wheels/ : fournit obliteratus (absent de PyPI) sans toucher au reste.
  if [ "$MODE" = "gpu" ]; then
    echo "=== [$name] pip install GPU/CUDA (versions figées, plusieurs Go) ==="
    "$venv/bin/python" -m pip install --find-links "$PROJECT_ROOT/wheels" -r "$req"
  else
    echo "=== [$name] pip install CPU (sans CUDA ; léger, quelques minutes) ==="
    local torch_req rest_req torch_index=""
    torch_req="$(mktemp)"; rest_req="$(mktemp)"
    # torch/vision/audio : sur Linux le wheel PyPI par défaut est CUDA -> forcer l'index CPU
    # officiel, SAUF si un miroir interne (entreprise) est configuré (il sert torch lui-même).
    [ -z "${PIP_INDEX_URL:-}" ] && torch_index="--index-url https://download.pytorch.org/whl/cpu"
    grep -iE  '^(torch|torchvision|torchaudio)==' "$req" > "$torch_req" || true
    grep -viE '^(torch|torchvision|torchaudio|nvidia-[a-z0-9_.-]+|triton)==' "$req" > "$rest_req"
    if [ -s "$torch_req" ]; then
      # shellcheck disable=SC2086
      "$venv/bin/python" -m pip install $torch_index -r "$torch_req"
    fi
    "$venv/bin/python" -m pip install --find-links "$PROJECT_ROOT/wheels" -r "$rest_req"
    rm -f "$torch_req" "$rest_req"
  fi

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
