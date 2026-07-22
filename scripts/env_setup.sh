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
  echo "ℹ  HF_TOKEN absent → OK sauf pour les modèles gated (Qwen3-8B/Ministral-8B) : cp .env.example .env."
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

# 4. CA bundle : GARANTIR un chemin VALIDE, sinon pip ET uv échouent en TLS
#    ("Could not find a suitable TLS CA certificate bundle" / "No CA certificates loaded").
#    Priorité : valeur fournie (.env) si lisible -> sinon auto-détection PORTABLE
#    (Debian/Ubuntu, RHEL/Fedora, certifi). Le chemin RHEL /etc/ssl/certs/ca-bundle.crt
#    n'existe PAS sous Debian/Ubuntu (là : /etc/ssl/certs/ca-certificates.crt).
#    NB : ceci ne fait qu'assurer un bundle valide ; si le miroir interne présente une
#    CA maison, celle-ci doit être présente dans ce bundle système (update-ca-certificates).
[ -n "${HF_ENDPOINT:-}" ] && echo "✔ HF_ENDPOINT=$HF_ENDPOINT (miroir interne)"
_ca="${REQUESTS_CA_BUNDLE:-${SSL_CERT_FILE:-}}"
if [ -z "$_ca" ] || [ ! -r "$_ca" ]; then
  [ -n "$_ca" ] && echo "⚠  CA configurée introuvable ($_ca) — auto-détection…"
  for _cand in \
      /etc/ssl/certs/ca-certificates.crt \
      /etc/pki/tls/certs/ca-bundle.crt \
      /etc/ssl/ca-bundle.pem \
      "$(python3.12 -c 'import certifi;print(certifi.where())' 2>/dev/null)"; do
    if [ -n "$_cand" ] && [ -r "$_cand" ]; then _ca="$_cand"; break; fi
  done
fi
if [ -n "$_ca" ] && [ -r "$_ca" ]; then
  export REQUESTS_CA_BUNDLE="$_ca" SSL_CERT_FILE="$_ca" CURL_CA_BUNDLE="$_ca"
  echo "✔ CA bundle : $_ca"
else
  echo "❌ aucun CA bundle lisible trouvé → SSL verify échouera (pip/uv). Installe les certifs système."
fi
unset _ca _cand

# 5. Index PyPI interne pour uv (heretic). uv N'utilise PAS pip.conf -> sinon il tape
#    sur pythonhosted.org (firewall -> Connection reset). On lui repointe le miroir de pip.
if [ -z "${UV_DEFAULT_INDEX:-}${UV_INDEX_URL:-}" ]; then
  _idx="${PIP_INDEX_URL:-}"
  [ -z "$_idx" ] && _idx="$(python3.12 -m pip config get global.index-url 2>/dev/null || true)"
  [ -z "$_idx" ] && _idx="$(pip config get global.index-url 2>/dev/null || true)"
  if [ -n "$_idx" ]; then
    export UV_DEFAULT_INDEX="$_idx" UV_INDEX_URL="$_idx" PIP_INDEX_URL="$_idx"
    echo "✔ uv/pip -> miroir interne ($_idx)"
  elif [ -n "${HF_ENDPOINT:-}" ]; then
    # miroir HF configuré => contexte entreprise : l'absence d'index PyPI est un vrai souci.
    echo "⚠  miroir HF configuré mais aucun index PyPI interne → torch échouera derrière firewall."
    echo "   Renseigne UV_DEFAULT_INDEX / PIP_INDEX_URL dans .env (URL du miroir Artifactory PyPI)."
  else
    # pas de miroir HF => machine perso : PyPI public est le comportement voulu.
    echo "ℹ  PyPI public (machine perso). Pour un miroir interne : renseigne UV_DEFAULT_INDEX dans .env."
  fi
  unset _idx
fi
export UV_SYSTEM_CERTS=1   # uv lit le magasin de certifs système (CA d'entreprise)
export UV_NATIVE_TLS=1     # rétro-compat versions d'uv < 0.5 (déprécié mais inoffensif)

# 6. Récap des chemins de cache (utile pour vérifier qu'on écrit sur le bon volume).
echo "   HF_HOME=${HF_HOME:-~/.cache/huggingface (défaut)}   HF_HUB_OFFLINE=${HF_HUB_OFFLINE:-0}"

unset _src _ROOT
