#!/usr/bin/env bash
# ============================================================================
#  install_tui.sh — installe UNIQUEMENT la TUI ALBLATOR (core pur stdlib).
#  Étape 1/2 du parcours d'install. Étape 2 = DANS la TUI, touche [I] pour
#  installer l'env de chaque méthode (erisforge / obliteratus / heretic) à la
#  demande — chacune a ses pins torch/transformers, donc un venv isolé.
#
#      bash scripts/install_tui.sh
#      alblator ui          # puis [I] sur une méthode, puis [R]
#
#  (Version Windows équivalente : scripts\install_tui.bat)
# ============================================================================
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# 1. Env HF + index PyPI interne (idempotent ; firewall-friendly).
# shellcheck disable=SC1091
[ -f "$ROOT/scripts/env_setup.sh" ] && source "$ROOT/scripts/env_setup.sh"

# 2. Python 3.12.
PY="${PYTHON:-python3.12}"
command -v "$PY" >/dev/null 2>&1 || { echo "❌ $PY introuvable — installe Python 3.12."; exit 1; }
echo "✔ $PY : $($PY --version)"

# 3. venv core (.venv-core) = la maison de la TUI. curses est dans la stdlib Linux.
echo "=== (re)création de .venv-core (TUI) ==="
rm -rf "$ROOT/.venv-core"
"$PY" -m venv "$ROOT/.venv-core"
# maj pip = best-effort : la TUI est pur stdlib (aucun paquet requis sous Linux),
# donc un échec (miroir/CA d'entreprise) reste sans effet sur la TUI.
"$ROOT/.venv-core/bin/python" -m pip install --upgrade pip >/dev/null 2>&1 \
  || echo "ℹ  maj pip ignorée (miroir/CA ?) — sans effet sur la TUI (stdlib)."

# 4. Lanceur 'alblator' sur le PATH (best-effort, sans sudo).
chmod +x "$ROOT/bin/alblator"
if echo ":$PATH:" | grep -q ":$HOME/.local/bin:"; then
  mkdir -p "$HOME/.local/bin"
  ln -sfn "$ROOT/bin/alblator" "$HOME/.local/bin/alblator"
  echo "✔ 'alblator' → ~/.local/bin/alblator (sur le PATH)"
else
  echo "ℹ  'alblator' via $ROOT/bin/alblator (ajoute bin/ au PATH pour taper juste 'alblator')."
fi

# 5. Vérif : la TUI se lance-t-elle ? (core = stdlib, aucun téléchargement)
if "$ROOT/.venv-core/bin/python" -m ablator --version >/dev/null 2>&1; then
  echo "✔ TUI prête."
else
  echo "❌ 'python -m ablator' KO — vérifie que tu es à la racine du repo."; exit 1
fi

cat <<'EOF'

✅ TUI installée (étape 1/2).
   ▶ Lance-la :   alblator ui       (ou : bin/alblator ui)
   ▶ DANS la TUI : sélectionne une méthode puis
        [I] installe son env (.venv-<méthode>) — à la demande, pas tout d'un coup
        [R] lance l'ablation
     Méthodes : erisforge · obliteratus · heretic.

   (Tout installer d'un coup sans passer par la TUI : bash scripts/bootstrap_aws.sh)
EOF
