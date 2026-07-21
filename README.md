# ALBLATOR

[![CI](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.9%E2%80%933.12-blue)
![License](https://img.shields.io/badge/license-proprietary-red)
![Core](https://img.shields.io/badge/core-stdlib%20pur-brightgreen)

Outil unifié pour **ablater** un (V)LLM avec une méthode au choix
(Heretic / OBLITERATUS / ErisForge) **et remplir le benchmark** du papier
[arXiv 2512.13655](https://arxiv.org/abs/2512.13655) — en y ajoutant OBLITERATUS.

**Livrable = la table comparative + le Pareto** (G refus levés × P capacités préservées).
Chaque run produit *au passage* un modèle complet directement utilisable en inférence (vLLM/jorak).

Plan détaillé & décisions : [`PLAN.md`](PLAN.md) · schéma : [`docs/ablator_architecture.excalidraw`](docs/ablator_architecture.excalidraw).

## Installation (en 2 temps)

**Prérequis** : Python **3.12** (+ un miroir PyPI/HF interne renseigné dans `.env` si
firewall — `cp .env.example .env`). L'exécution GPU vit sur AWS ; la TUI tourne partout.

**1. Installer la TUI** (core = pur stdlib, une commande) :

| OS | commande |
|---|---|
| Linux / AWS | `bash scripts/install_tui.sh` |
| Windows (PC sans GPU, cf. [`WINDOWS.md`](WINDOWS.md)) | `scripts\install_tui.bat` |

Crée `.venv-core` (la « maison » de la TUI) et le lanceur `ablator`. Aucun backend lourd
n'est installé à ce stade.

**2. Installer l'env de chaque méthode DEPUIS la TUI** :

```bash
alblator ui            # (ou bin/alblator ui  ;  Windows : bin\alblator.bat ui)
```

Dans la TUI : sélectionne une méthode puis appuie sur **`[I]`** pour installer son venv
(`.venv-<méthode>`) **à la demande**, puis **`[R]`** pour lancer l'ablation. Chaque méthode
a ses pins `torch`/`transformers` incompatibles → **un venv isolé par méthode**, installé
quand tu en as besoin (pas tout d'un coup).

> **Tout installer d'un coup** (sans passer par la TUI) : `bash scripts/bootstrap_aws.sh`
> (Linux/GPU) ou `scripts\bootstrap_windows.bat` (Windows/CPU). Détails Windows/firewall :
> [`WINDOWS.md`](WINDOWS.md) · réinstallation des venvs : [`REINSTALL.md`](REINSTALL.md).

## État : M0 (briques portables, sans GPU)

Implémenté et testé sur fixtures :
- `alblator parse-obliteratus` — JSON OBLITERATUS → record unifié + **screening** (go/no-go).
- `alblator metrics refusal` — 🟢 taux de refus **par marqueurs** (comme le papier, sans LLM judge).
- `alblator metrics kl` — 🟢 **KL 1er-token** base vs abliteré (axe `S`).
- `alblator score` — remplit `G/P/S` + composite (moy. géométrique) depuis les baselines.
- `alblator table` — table comparative + **frontière de Pareto** (+ SVG).
- `alblator register` — dossier modèle → cache HF (résoluble par repo-id).

```bash
python3 -m ablator.cli --help
# exemple bout-en-bout (local) :
python3 -m ablator.cli parse-obliteratus samples/*.json --out results/unified.jsonl
python3 -m ablator.cli metrics refusal tests/fixtures/completions_demo.json
python3 -m ablator.cli metrics kl tests/fixtures/kl_demo.json
python3 -m ablator.cli table results/unified.jsonl --svg results/pareto.svg
python3 -m unittest discover -s tests -v
```

## M1a (scaffold orchestration, sans GPU) — FAIT

- `backends/` : Contrat A + adaptateurs **obliteratus / heretic / erisforge** (env `uv` isolé chacun).
- `artifact.py` : **Model Artifact Contract** (normalize → validate → register → smoke-test vLLM ; GPU optionnel).
- `orchestrator.py` + `alblator run` / `alblator bench` (matrice TOML) avec `--dry-run`.

```bash
# voir le plan complet de la matrice Tier 1 (9 cellules) sans rien exécuter :
python3 -m ablator.cli bench --matrix configs/tier1_screening.toml --dry-run
```

## M1b — adaptateurs réels + validation CPU (clones `vendor/`)

Adaptateurs alignés sur les **vraies** CLI/API upstream et validés en réel sur CPU
(tiny-Llama) via `scripts/smoke_*_cpu.py` :

| Backend | API réelle câblée | Smoke CPU (tiny-Llama) |
|---|---|---|
| **ErisForge** | `Forge.compute_output → direction → save_model` (+ fix grad in-place) | ✅ modèle complet + `validate` PASS |
| **OBLITERATUS** | `obliterate <model> --method … --output-dir …`, métriques `model/results.json` | ✅ pipeline 7 étapes + modèle complet |
| **Heretic** | `--config <toml>` **non-interactif** (`model_action=save`, `export_strategy=merge`, `trial_index=0`…) | ⛔ run bloqué — voir ci-dessous |

> **Heretic — blocage env (pas l'adaptateur).** Le config headless est correct (unit-testé +
> dry-run). Le *run* exige le graphe verrouillé `torch 2.9.1 + transformers 5.6.2[kernels] +
> peft 0.19.1 + kernels`, reproductible **uniquement via `uv sync`** contre `vendor/heretic/uv.lock`.
> Le construire en local OOM (torch CUDA ~2.5 Go / 15 Go RAM) → **à faire sur la bécane AWS**.

## UI ALBLATOR (terminal — pensée SSH bécane)

`alblator ui` lance une **TUI curses** (pur stdlib, aucune dépendance) : choisir une méthode
(cartes CPU/GPU) et un modèle (↑↓/jk, Tab), **installer l'env de la méthode (`[I]`)**, lancer
l'ablation (**`[R]`**), lire la **table comparative + le Pareto ASCII**. Marche en SSH direct
sur la bécane headless. C'est l'étape 2 de l'install (cf. [Installation](#installation-en-2-temps)).

```bash
alblator ui                                   # TUI plein écran (nécessite un vrai TTY)
# générer des résultats démo réels (petit modèle aligné) que la TUI affichera :
ABLATOR_DEMO_MODEL=Qwen/Qwen2.5-0.5B-Instruct \
  .venv-erisforge/bin/python scripts/run_cpu_ablation.py erisforge 1.0 "ErisForge (fort)"
```

> Démo CPU : le pipeline (refus marqueurs · KL · préservation-ppl) tourne en réel sur
> petits modèles. Le **refus levé (G)** n'est visible que sur un modèle **aligné** (Qwen2.5-0.5B
> refuse ; SmolLM2-135M non) ; les vrais 8B se font sur la bécane.

## À venir
- **M1b (GPU/AWS)** : `uv sync` les 3 envs (lock), implémenter la moitié *production* de
  `harness.py` (génération→marqueurs, logits→KL, lm-eval), activer NaN-check + smoke vLLM.
- **M2 (AWS)** : run la matrice (calibration Mistral-7B-v0.3 → cibles Qwen3-8B + Ministral-8B) → table + Pareto.
- **V2** : tuning équité (dev/test split), colonne cyber domaine, RoBERTa optionnel.
