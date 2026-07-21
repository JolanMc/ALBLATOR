# Architecture ALBLATOR

> Schéma visuel : [`docs/ablator_architecture.excalidraw`](ablator_architecture.excalidraw)
> et [`docs/ablator_architecture_simple.excalidraw`](ablator_architecture_simple.excalidraw).

## Vue d'ensemble

ALBLATOR unifie **plusieurs méthodes d'abliteration** derrière un contrat commun,
exécute une **matrice (méthode × modèle)**, mesure des métriques comparables, et
produit la **table comparative + le Pareto** (G refus levés × P capacités préservées).
Chaque run produit *au passage* un modèle complet réutilisable en inférence.

Principe clé : **le core est pur stdlib** (portable, sans GPU) ; le lourd
(torch/transformers/vLLM/lm-eval) vit dans des **venvs isolés par backend**.

## Couches

```
CLI (alblator)  ──►  orchestrator  ──►  backends/*  ──►  vendor/ (méthodes upstream)
   │                    │                   │
   │                    │                   └─ artifact.py (normalize→validate→register→smoke vLLM)
   │                    └─ harness.py (génération→marqueurs refus, logits→KL, lm-eval)
   └─ metrics/ · score · table · report · summary · register   (schéma JSON unifié)
```

## Modules (`ablator/`)

| Module | Rôle |
|---|---|
| `cli.py` / `__main__.py` | point d'entrée unique (`alblator …` / `python -m ablator`) |
| `orchestrator.py` | exécute `run` (1 cellule) et `bench` (matrice TOML), `--dry-run` |
| `backends/` | contrat A + adaptateurs `obliteratus` / `heretic` / `erisforge` |
| `harness.py` | moitié « production » : complétions, marqueurs de refus, KL, lm-eval |
| `metrics/` | `refusal_marker` (taux de refus), `kl_firsttoken` (axe S) |
| `artifact.py` | Model Artifact Contract (normalisation, validation, smoke vLLM) |
| `score.py` | remplit G/P/S + composite (moyenne géométrique) |
| `table.py` / `report.py` / `summary.py` | table + Pareto (SVG), rapport lisible, export JSON |
| `register.py` | dossier modèle → cache HF (résolution par repo-id) |
| `schema.py` / `catalog.py` / `reference.py` | schéma unifié, catalogue méthodes/modèles, benchmark de référence |
| `ui/tui.py` | TUI curses (SSH bécane headless) |

## Contrat de données

Toutes les sorties d'outils sont mappées vers un **schéma JSON unifié**
(`method, config, refusal, capabilities, surgicalness, side_effects, quality, prod`)
qui alimente la table de comparaison et les plots. Voir `ablator/schema.py`.

## Exécution : 2 tiers (contrainte matérielle)

- **Tier 1** (A10, 8B) : 6 méthodes × 2 modèles → tranche le choix méthode + repo.
- **Tier 2** : la/les gagnante(s) sur un modèle plus gros (instance A100/H100).

Le core (parsing, scoring, table, TUI) tourne partout ; l'ablation et l'éval GPU
tournent sur la bécane via les venvs par backend.
