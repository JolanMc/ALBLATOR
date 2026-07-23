# Changelog

Format inspiré de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/).
Ce projet suit un versionnage sémantique.

## [Non publié]

### Ajouté
- Gouvernance repo : `LICENSE` (propriétaire), `SECURITY.md`, `CONTRIBUTING.md`,
  `CODE_OF_CONDUCT.md`, `CODEOWNERS`, `THIRD_PARTY_LICENSES.md`, `docs/ARCHITECTURE.md`.
- CI GitHub Actions (lint ruff + tests unittest, Python 3.9→3.12), `.pre-commit-config.yaml`.
- Templates issue/PR sous `.github/`.

### Modifié
- Rebrand produit → **ALBLATOR** ; commande CLI renommée `ablator` → **`alblator`**
  (le package Python importable reste `ablator`).

### Corrigé
- Install backend Linux/macOS **auto GPU/CPU** (`reinstall_envs.sh`) : sur un PC sans GPU,
  torch est installé en **CPU** (index PyTorch CPU) et les paquets `nvidia-*`/`triton` (CUDA)
  sont retirés — l'install ne tente plus la stack CUDA (plusieurs Go) vouée à l'échec hors
  bécane. Parité avec le `.bat` Windows ; bécane GPU inchangée. Forçage : `ABLATOR_CPU=1` /
  `ABLATOR_GPU=1`. Vérifié de bout en bout (torch 2.5.1+cpu + ablation erisforge réelle).

## [0.0.1] — 2026

### Ajouté
- Core portable (pur stdlib) : `parse-obliteratus`, `metrics refusal`, `metrics kl`,
  `score` (G/P/S + composite), `table` (Pareto + SVG), `register` (cache HF).
- Orchestration M1a (backends obliteratus/heretic/erisforge, contrat d'artefact, `run`/`bench`).
- TUI curses ALBLATOR (pensée SSH bécane headless).
- Étude comparative par axes + benchmarks visuels (`analysis/`).
