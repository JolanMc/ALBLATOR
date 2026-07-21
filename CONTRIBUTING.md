# Contribuer à ALBLATOR

Merci de contribuer. Ce guide décrit le workflow attendu pour garder le repo « pro ».

## Prérequis

- **Python 3.12** (le core est pur stdlib ; les backends GPU vivent dans des venvs isolés).
- Cloner, puis installer la TUI : `bash scripts/install_tui.sh`.

## Workflow

1. **Brancher** depuis `main` : `git checkout -b feat/ma-fonction` (jamais de push direct sur `main`).
2. Développer par **commits incrémentaux** (un commit = une couture qui tient et passe les tests).
3. **Ouvrir une PR** ; la CI (lint + tests) doit être verte et un `CODEOWNERS` doit approuver.

## Style de commit (Conventional Commits)

```
feat: … | fix: … | chore: … | docs: … | test: … | refactor: …
```

Terminer les messages de commit par la ligne de co-auteur si généré par un agent.

## Qualité locale (avant de pousser)

```bash
pip install pre-commit ruff        # une fois
pre-commit install                 # installe les hooks git
ruff check . && ruff format --check .
python3 -m unittest discover -s tests
```

## Règles produit

- **Nommage** : marque = **ALBLATOR**, commande CLI = **`alblator`**, mais le package
  Python importable reste **`ablator`** (ne pas renommer les imports).
- **Pas de poids** dans git (safetensors/bin/gguf/npz ignorés).
- **Pas de secret** dans git (voir `SECURITY.md`).
- Langue du projet : français (termes techniques en anglais).
