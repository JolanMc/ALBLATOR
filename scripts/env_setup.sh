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

# 3. Secrets additionnels (optionnel) : sourcés SI lisibles par l'utilisateur courant.
#    NB : `sudo source fichier` s'exécute dans un shell root -> n'exporte rien ici.
#    Il faut donc que le fichier soit lisible sans sudo (chmod/ACL), sinon on saute.
if [ -n "${ABLATOR_EXTRA_SECRETS:-}" ]; then
  if [ -r "$ABLATOR_EXTRA_SECRETS" ]; then
    set -a; . "$ABLATOR_EXTRA_SECRETS"; set +a
    echo "✔ secrets additionnels chargés ($ABLATOR_EXTRA_SECRETS)"
  else
    echo "⚠  $ABLATOR_EXTRA_SECRETS non lisible (sudo ?) — non chargé"
  fi
fi

# 4. Miroir interne : vérifier que le CA est présent, sinon le TLS échouera.
if [ -n "${HF_ENDPOINT:-}" ]; then
  echo "✔ HF_ENDPOINT=$HF_ENDPOINT (miroir interne)"
  _ca="${REQUESTS_CA_BUNDLE:-${SSL_CERT_FILE:-}}"
  if [ -n "$_ca" ] && [ ! -r "$_ca" ]; then
    echo "❌ CA bundle introuvable/illisible : $_ca → SSL verify va échouer."
  elif [ -z "$_ca" ]; then
    echo "⚠  pas de REQUESTS_CA_BUNDLE/SSL_CERT_FILE — TLS possible seulement si CA système suffit."
  fi
  unset _ca
fi

# 5. Index PyPI interne pour uv (heretic). uv N'utilise PAS pip.conf -> sinon il tape
#    sur pythonhosted.org (firewall -> Connection reset). On lui repointe le miroir de pip.
if [ -z "${UV_DEFAULT_INDEX:-}${UV_INDEX_URL:-}" ]; then
  _idx="${PIP_INDEX_URL:-}"
  [ -z "$_idx" ] && _idx="$(python3.12 -m pip config get global.index-url 2>/dev/null || true)"
  [ -z "$_idx" ] && _idx="$(pip config get global.index-url 2>/dev/null || true)"
  if [ -n "$_idx" ]; then
    export UV_DEFAULT_INDEX="$_idx" UV_INDEX_URL="$_idx" PIP_INDEX_URL="$_idx"
    echo "✔ uv/pip -> miroir interne ($_idx)"
  else
    echo "⚠  aucun index PyPI interne détecté → uv ira sur PyPI public (firewall probable)."
    echo "   Renseigne UV_DEFAULT_INDEX dans .env (URL du miroir Artifactory PyPI)."
  fi
  unset _idx
fi
export UV_NATIVE_TLS=1   # uv lit le magasin de certifs système (CA d'entreprise)

# 6. Récap des chemins de cache (utile pour vérifier qu'on écrit sur le bon volume).
echo "   HF_HOME=${HF_HOME:-~/.cache/huggingface (défaut)}   HF_HUB_OFFLINE=${HF_HUB_OFFLINE:-0}"

unset _src _ROOT
