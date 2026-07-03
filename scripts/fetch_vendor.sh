#!/usr/bin/env bash
# Récupère les sources upstream dans vendor/ (gitignoré -> absent d'un git clone / zip git-aware).
# Commits épinglés = exactement ceux contre lesquels requirements-frozen/ a été gelé.
#
# Usage :  bash scripts/fetch_vendor.sh
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"
mkdir -p vendor

# nom  url  commit
clone_pin() {
  local name="$1" url="$2" commit="$3"
  local dir="vendor/${name}"
  if [ -d "$dir/.git" ] || [ -f "$dir/setup.py" ] || [ -f "$dir/pyproject.toml" ]; then
    echo "✔ vendor/${name} déjà présent — laissé tel quel"
    return 0
  fi
  echo "→ clone vendor/${name} @ ${commit}"
  git clone --quiet "$url" "$dir"
  git -C "$dir" checkout --quiet "$commit"
}

clone_pin ErisForge   https://github.com/Tsadoq/ErisForge          0d9e0de9980d61312cab0d2f0cc10e7cc27828b2
clone_pin OBLITERATUS https://github.com/elder-plinius/OBLITERATUS a5a1ffa5849b442cf188b3c03fd4de71ddf5bdcc
clone_pin heretic     https://github.com/p-e-w/heretic             680c43e1bf1dff28b67e4f20b255887def82e4f6

echo "✅ vendor/ prêt."
