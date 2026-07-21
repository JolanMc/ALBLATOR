#!/usr/bin/env bash
# Bootstrap COMPLET des 3 backends d'ablation sur la bécane (GPU/AWS).
# Idempotent : relançable sans risque. Installe puis VÉRIFIE chaque backend, et
# imprime un récap final. Ne demande JAMAIS sudo (venvs dans le projet, pas en root).
#
#   erisforge  : pip figé   -> .venv-erisforge        (wheel local + requirements-frozen)
#   obliteratus: pip figé   -> .venv-obliteratus      (wheel local + requirements-frozen)
#   heretic    : uv          -> envs/heretic/.venv     (+ symlink .venv-heretic pour compat)
#
# Usage :
#   cd ~/ablator                      # racine du projet
#   bash scripts/bootstrap_aws.sh     # tout
#   bash scripts/bootstrap_aws.sh --no-verify   # install seule, sans smoke réseau
#
# NB : ne PAS sudo. Si "Permission denied" sur le dossier, corrige une fois :
#      sudo chown -R "$USER":"$USER" ~/ablator

set -uo pipefail   # pas de -e : on veut le récap même si une étape échoue

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

VERIFY=1
[ "${1:-}" = "--no-verify" ] && VERIFY=0

# état par étape pour le récap final
declare -A STATUS
mark() { STATUS["$1"]="$2"; }
step() { echo; echo "════════════════════════════════════════════════════"; echo "▶ $*"; echo "════════════════════════════════════════════════════"; }

# --------------------------------------------------------------------------
step "0. Environnement HF (source .env)"
if [ -f "$ROOT/.env" ]; then
  # shellcheck disable=SC1091
  source "$ROOT/scripts/env_setup.sh"
  mark env "OK"
else
  echo "⚠  pas de .env → copie du gabarit. REMPLIS HF_TOKEN/HF_ENDPOINT avant les smoke-tests."
  cp "$ROOT/.env.example" "$ROOT/.env"
  echo "   édite : nano $ROOT/.env   puis relance ce script."
  mark env "TODO(.env)"
fi

# --------------------------------------------------------------------------
step "1. Prérequis (python3.12, uv)"
PY="${PYTHON:-python3.12}"
if command -v "$PY" >/dev/null 2>&1; then echo "✔ $PY : $($PY --version)"; mark py "OK";
else echo "❌ $PY introuvable (installe Python 3.12)"; mark py "FAIL"; fi

if command -v uv >/dev/null 2>&1; then
  echo "✔ uv : $(uv --version)"; mark uv "OK"
else
  echo "→ uv absent, tentative d'install (astral)…"
  curl -LsSf https://astral.sh/uv/install.sh 2>/dev/null | sh >/dev/null 2>&1 || true
  export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
  if command -v uv >/dev/null 2>&1; then echo "✔ uv installé : $(uv --version)"; mark uv "OK";
  else echo "❌ uv indisponible (firewall ?) → heretic sera sauté. Installe uv via le canal interne."; mark uv "FAIL"; fi
fi

# --------------------------------------------------------------------------
step "1b. Commande 'alblator' (lanceur, sans install — PEP668/firewall-proof)"
# core = pur stdlib -> pas besoin de pip install (qui casse sur externally-managed).
# On expose bin/alblator (= python3.12 -m ablator depuis le repo) et on le lie sur le PATH.
if [ "${STATUS[py]}" = "OK" ]; then
  chmod +x "$ROOT/bin/alblator"
  if echo ":$PATH:" | grep -q ":$HOME/.local/bin:"; then
    mkdir -p "$HOME/.local/bin"; ln -sfn "$ROOT/bin/alblator" "$HOME/.local/bin/alblator"
    hash -r 2>/dev/null || true
    echo "✔ 'alblator' -> ~/.local/bin/alblator (sur le PATH)"
  else
    echo "ℹ  'alblator' dispo via $ROOT/bin/alblator (ajoute bin/ au PATH, sinon: python3.12 -m ablator …)"
  fi
  "$ROOT/bin/alblator" --version >/dev/null 2>&1 \
    && { echo "✔ lanceur OK"; mark ablator "OK"; } \
    || { echo "❌ lanceur KO"; mark ablator "FAIL"; }
else
  echo "⏭  sauté (python3.12 manquant)"; mark ablator "SKIP"
fi

# --------------------------------------------------------------------------
step "2. erisforge + obliteratus (pip figé, wheels locaux)"
if [ "${STATUS[py]}" = "OK" ]; then
  bash "$ROOT/scripts/reinstall_envs.sh" erisforge obliteratus \
    && { mark erisforge_i "OK"; mark obliteratus_i "OK"; } \
    || { echo "❌ reinstall_envs a échoué (voir logs pip ci-dessus)"; mark erisforge_i "FAIL"; mark obliteratus_i "FAIL"; }
else
  echo "⏭  sauté (python3.12 manquant)"; mark erisforge_i "SKIP"; mark obliteratus_i "SKIP"
fi

# --------------------------------------------------------------------------
step "3. heretic (uv)"
if [ "${STATUS[uv]}" = "OK" ]; then
  uv sync --project "$ROOT/envs/heretic" \
    && { ln -sfn "$ROOT/envs/heretic/.venv" "$ROOT/.venv-heretic"; echo "✔ symlink .venv-heretic -> envs/heretic/.venv"; mark heretic_i "OK"; } \
    || { echo "❌ uv sync heretic a échoué (deps non pinnées : voir envs/heretic/pyproject.toml)"; mark heretic_i "FAIL"; }
else
  echo "⏭  sauté (uv indisponible)"; mark heretic_i "SKIP"
fi

# --------------------------------------------------------------------------
if [ "$VERIFY" = "1" ]; then
  step "4. Vérification (imports / CLI — rapide, sans télécharger de modèle)"

  if [ -x "$ROOT/.venv-erisforge/bin/python" ]; then
    "$ROOT/.venv-erisforge/bin/python" -c "import erisforge, torch, transformers; print('erisforge', erisforge.__version__ if hasattr(erisforge,'__version__') else '?', '| torch', torch.__version__)" \
      && mark erisforge_v "OK" || mark erisforge_v "FAIL"
  else mark erisforge_v "SKIP"; fi

  if [ -x "$ROOT/.venv-obliteratus/bin/obliteratus" ]; then
    "$ROOT/.venv-obliteratus/bin/obliteratus" --help >/dev/null 2>&1 \
      && { echo "✔ obliteratus --help OK"; mark obliteratus_v "OK"; } || mark obliteratus_v "FAIL"
  else mark obliteratus_v "SKIP"; fi

  if [ -x "$ROOT/.venv-heretic/bin/heretic" ]; then
    "$ROOT/.venv-heretic/bin/heretic" --help >/dev/null 2>&1 \
      && { echo "✔ heretic --help OK"; mark heretic_v "OK"; } || mark heretic_v "FAIL"
  else mark heretic_v "SKIP"; fi
else
  step "4. Vérification sautée (--no-verify)"
fi

# --------------------------------------------------------------------------
step "RÉCAP"
printf "  %-14s %-10s %-10s\n" "backend" "install" "verify"
printf "  %-14s %-10s %-10s\n" "erisforge"   "${STATUS[erisforge_i]:-?}"   "${STATUS[erisforge_v]:-—}"
printf "  %-14s %-10s %-10s\n" "obliteratus" "${STATUS[obliteratus_i]:-?}" "${STATUS[obliteratus_v]:-—}"
printf "  %-14s %-10s %-10s\n" "heretic"     "${STATUS[heretic_i]:-?}"     "${STATUS[heretic_v]:-—}"
echo
echo "  env HF: ${STATUS[env]:-?}   python: ${STATUS[py]:-?}   uv: ${STATUS[uv]:-?}   ablator: ${STATUS[ablator]:-?}"
echo
echo "  Lancer le TUI :   alblator ui   (ou, sans install : cd $ROOT && python3.12 -m alblator ui)"
echo
echo "  Smoke-tests complets (téléchargent un tiny-model via le miroir HF) :"
echo "    .venv-erisforge/bin/python   scripts/smoke_erisforge_cpu.py"
echo "    .venv-obliteratus/bin/python scripts/smoke_obliteratus_cpu.py"
echo "    .venv-heretic/bin/python     scripts/smoke_heretic_cpu.py"

# code retour : non-zéro si un install a échoué
for k in erisforge_i obliteratus_i heretic_i; do
  case "${STATUS[$k]:-}" in FAIL) exit 1;; esac
done
echo; echo "✅ bootstrap terminé."
