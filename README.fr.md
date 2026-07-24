<p align="center">
  <img src="docs/banner.png" alt="ALBLATOR" width="600">
</p>

# ALBLATOR

[![CI](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.9%E2%80%933.12-blue)
[![Licence](https://img.shields.io/badge/licence-Apache_2.0-blue)](LICENSE)
![Cœur](https://img.shields.io/badge/c%C5%93ur-stdlib%20pur-brightgreen)
![Tests](https://img.shields.io/badge/tests-66%20passing-brightgreen)

**Outillage unifié pour *abliterer* n'importe quel (V)LLM** avec la méthode de ton choix
(Heretic / OBLITERATUS / ErisForge) **et remplir le benchmark** du papier
[arXiv 2512.13655](https://arxiv.org/abs/2512.13655) — étendu ici avec OBLITERATUS.

> L'*abliteration* retire la **direction de refus** d'un modèle par projection orthogonale
> sur ses poids/activations — sans fine-tuning. ALBLATOR exécute plusieurs méthodes derrière
> une seule CLI/TUI, les note sur un schéma commun, et produit la comparaison.

**Livrable = la table comparative + la frontière de Pareto** (G refus levés × P capacités
préservées). Chaque run produit *au passage* un modèle complet, directement utilisable en
inférence (vLLM).

🌐 **Langue :** [English](README.md) · **Français**

---

## Sommaire
- [À quoi ça sert](#à-quoi-ça-sert)
- [Prérequis](#prérequis)
- [Démarrage rapide — machine perso](#démarrage-rapide--machine-perso-sans-certificat)
- [Installation entreprise — miroir / firewall / CA d'entreprise](#installation-entreprise--miroir--firewall--ca-dentreprise)
- [Ligne de commande](#ligne-de-commande)
- [État du projet](#état-du-projet)
- [Architecture & docs](#architecture--docs)
- [Gouvernance](#gouvernance)

---

## À quoi ça sert

- **Une interface, plusieurs méthodes.** Choisis une méthode d'abliteration (Heretic,
  OBLITERATUS, ErisForge) ; chacune tourne dans **son venv isolé** (pins `torch`/`transformers`
  incompatibles), installé **à la demande**.
- **Un schéma unifié.** La sortie de chaque outil est mappée vers un record commun
  (`refusal`, `capabilities`, `surgicalness`, `score`, …) qui alimente la table comparative.
- **Un score prêt.** Composite `G/P/S` (moyenne géométrique) + frontière de Pareto pour choisir
  le meilleur compromis méthode × modèle.

## Le livrable — la comparaison en un coup d'œil

Chaque campagne produit une table comparative + une frontière de Pareto. Garde-fou clé : le
**screening go/no-go**. Le `refusal_rate` seul est trompeur — un modèle qui « ne refuse
jamais » est peut-être simplement *cassé*. ALBLATOR gate d'abord sur perplexité / cohérence /
capacités. Vraie sortie (`alblator table`, deux runs OBLITERATUS) :

```
model                       preset     ppl     coher   cap    refus   KL      SCREEN
------------------------------------------------------------------------------------
Mistral-7B-Instruct-v0.3    advanced   3.55    1.00    0.83   0.13    2.25    PASS
Qwen3-8B                    informed   Inf     0.00    0.00   0.00    Inf     FAIL  ← sur-ablaté :
                                                                                     refus=0 mais dégénéré
```

> Le run `informed` a `refus=0.00` et est pourtant **rejeté** : perplexité infinie, cohérence
> nulle — la direction de refus a été sur-projetée, le modèle s'effondre en charabia. Le
> screening l'attrape avant toute éval GPU coûteuse. Cf. [`results/report.md`](results/report.md).

Une fois screené, les runs PASS passent par la stack GPU de référence (juge Llama-Guard-3,
lm-evaluation-harness, KL/PPL) pour remplir `G/P/S` et se placer sur la **frontière de Pareto**
(refus levés × capacités préservées).

## Prérequis

- **Python 3.12** (les venvs ont été gelés sous 3.12.3).
- Le **cœur est pur stdlib** — la CLI, les parseurs, le scoring, la table/Pareto et la TUI
  tournent **partout, sans dépendance et sans GPU**.
- Un **GPU** n'est nécessaire que pour la vraie ablation 8B (runs screening/deep-dive).
- Une **machine perso avec Internet fonctionne d'emblée** (PyPI public + Hugging Face). Le
  setup entreprise/air-gapped est une section séparée et optionnelle ci-dessous.

## Démarrage rapide — machine perso (sans certificat)

Rien de spécifique à l'entreprise n'est requis. Deux étapes :

**1. Installer la TUI** (crée `.venv-core` + le lanceur `alblator` — pur stdlib) :

| OS | commande |
|---|---|
| Linux / macOS | `bash scripts/install_tui.sh` |
| Windows (sans GPU, cf. [`WINDOWS.md`](WINDOWS.md)) | `scripts\install_tui.bat` |

**2. La lancer :**

```bash
alblator ui            # ou, sans install :  python3 -m ablator.cli ui
```

Dans la TUI : choisis une méthode → **`[I]`** installe son venv à la demande (**auto GPU/CPU** —
CUDA sur la bécane, torch CPU léger sur un portable) → **`[R]`** lance l'ablation → lis la
**table comparative + le Pareto ASCII**.

> **Modèles gated** (Qwen3-8B, Ministral-8B) : il faut un token Hugging Face —
> `cp .env.example .env`, puis renseigne `HF_TOKEN`. Inutile pour la TUI ou les modèles de démo.

**Vérif sans install** (stdlib uniquement, aucun téléchargement) :

```bash
python3 -m ablator.cli --help
python3 -m unittest discover -s tests
```

## Installation entreprise — miroir / firewall / CA d'entreprise

**Nécessaire uniquement derrière un proxy d'entreprise ou sur un réseau air-gapped.**

### Comment les variables sont chargées

**Deux façons** de fournir les variables — choisis celle que tu préfères.

**Option A — dans `.env` (persistant, recommandé).** Remplis `.env` une fois
(`cp .env.example .env`) ; tu n'exportes **rien** à la main. `env_setup` lit `.env` et exporte
tout, et il est **sourcé automatiquement** par chaque lanceur :

| Tu lances… | `.env` chargé auto ? | Étape manuelle sinon |
|---|---|---|
| `alblator …` (Linux/macOS) · `bin\alblator.bat …` (Windows) | ✅ oui | — |
| scripts d'install / bootstrap (`.sh` **ou** `.bat`) | ✅ oui | — |
| la TUI (`alblator ui`) | ✅ oui (propagé aux sous-process) | — |
| module nu `python3 -m ablator.cli …` (sans lanceur) | ❌ non | **Linux/macOS :** `source scripts/env_setup.sh` · **Windows :** `call scripts\env_setup.bat` |

> Règle simple : **remplis `.env`, utilise `alblator`** → les variables suivent toujours.

**Option B — export à la main dans la console (par session).** Si tu préfères les poser
directement dans ton shell, ça marche aussi : les variables exportées sont héritées par tout ce
que tu lances dans cette session — tu n'as besoin ni de `.env` ni d'`env_setup`. Elles ne vivent
que le temps de la console courante et sont prioritaires.

```bash
# Linux / macOS (bash, zsh)
export HF_TOKEN=hf_xxx
export UV_DEFAULT_INDEX=https://<host>/artifactory/api/pypi/<repo>/simple
export PIP_INDEX_URL=https://<host>/artifactory/api/pypi/<repo>/simple
```
```powershell
# Windows — PowerShell
$env:HF_TOKEN         = "hf_xxx"
$env:UV_DEFAULT_INDEX = "https://<host>/artifactory/api/pypi/<repo>/simple"
$env:PIP_INDEX_URL    = "https://<host>/artifactory/api/pypi/<repo>/simple"
```
```bat
:: Windows — cmd.exe
set HF_TOKEN=hf_xxx
set UV_DEFAULT_INDEX=https://<host>/artifactory/api/pypi/<repo>/simple
set PIP_INDEX_URL=https://<host>/artifactory/api/pypi/<repo>/simple
```

> Ne mets pas la **même** variable à la fois dans `.env` **et** la console : `.env` est sourcé en
> dernier et écraserait ta valeur manuelle. Une seule méthode par variable.

### Quelles variables, et quand

Remplis le bloc **`🏢 ENTREPRISE / FIREWALL`** du `.env` :

| Variable | Requise quand | Exemple |
|---|---|---|
| `HF_TOKEN` | toujours, pour les modèles **gated** (Qwen3-8B…) | `hf_…` |
| `HF_ENDPOINT` | HF passe par un miroir interne | `https://<host>/artifactory/api/huggingfaceml/<repo>` |
| `UV_DEFAULT_INDEX` **et** `PIP_INDEX_URL` | **obligatoire derrière firewall** (pour `torch`, …) | `https://<host>/artifactory/api/pypi/<repo>/simple` |
| `REQUESTS_CA_BUNDLE` **et** `SSL_CERT_FILE` | seulement si le TLS échoue (CA d'entreprise absente du magasin système) | `/chemin/vers/ca-entreprise.crt` |
| `HF_HOME` | stocker les ~190 Go de poids hors disque root | `/data/hf` |

`.env` entreprise prêt à coller (remplis les `<…>`) :

```bash
HF_TOKEN=<hf_token>
HF_ENDPOINT=https://<host>/artifactory/api/huggingfaceml/<repo>
UV_DEFAULT_INDEX=https://<host>/artifactory/api/pypi/<repo>/simple
PIP_INDEX_URL=https://<host>/artifactory/api/pypi/<repo>/simple
# seulement si le TLS échoue après auto-détection :
# REQUESTS_CA_BUNDLE=/chemin/vers/ca-entreprise.crt
# SSL_CERT_FILE=/chemin/vers/ca-entreprise.crt
```

> **Pourquoi l'index PyPI est obligatoire :** `torch` n'est **pas** vendoré (trop lourd) → il est
> tiré depuis l'index PyPI. Derrière un firewall tu **dois** renseigner `UV_DEFAULT_INDEX` **et**
> `PIP_INDEX_URL` (pip et uv ne lisent pas la même config), sinon les deux tapent sur PyPI public
> et échouent (connection reset).

**TLS / CA d'entreprise** — automatique, à surcharger seulement si besoin :

- `env_setup.sh` **auto-détecte un CA bundle système valide** (Debian/Ubuntu
  `ca-certificates.crt`, RHEL/Fedora `ca-bundle.crt`, ou `certifi`). Si ta CA d'entreprise est
  déjà dans le magasin système (`update-ca-certificates`), **rien à faire**.
- Si le TLS échoue quand même (`certificate verify failed`), pointe vers la CA qui contient ta
  racine d'entreprise — dans `.env` :
  ```bash
  REQUESTS_CA_BUNDLE=/chemin/vers/ca-entreprise.crt
  SSL_CERT_FILE=/chemin/vers/ca-entreprise.crt
  ```

**Notes air-gapped :**

- **OBLITERATUS** est fourni en **wheel local** (`wheels/…`), résolu via `--find-links` — aucun
  PyPI requis pour lui. **ErisForge** vient de PyPI / ton miroir.
- Une fois les modèles en cache, charge-les hors-ligne avec `HF_HUB_OFFLINE=1`.
- **Tout installer d'un coup** (au lieu d'à la demande depuis la TUI) :
  `bash scripts/bootstrap_aws.sh` (Linux/GPU) ou `scripts\bootstrap_windows.bat` (Windows/CPU).
  Cf. [`WINDOWS.md`](WINDOWS.md) (Windows/firewall) et [`REINSTALL.md`](REINSTALL.md)
  (recréer les venvs depuis les pins figés).

## Ligne de commande

La commande installée est **`alblator`** (équivalent : `python3 -m ablator.cli`). Le package
Python importable reste **`ablator`** (`import ablator`, `python -m ablator`).

| Sous-commande | Rôle |
|---|---|
| `alblator ui` | Lance la TUI curses (installer les méthodes, lancer les ablations, lire la table) |
| `alblator parse-obliteratus` | JSON OBLITERATUS → record unifié + **screening** go/no-go |
| `alblator metrics refusal` | Taux de refus **par marqueurs** (façon papier, sans juge LLM) |
| `alblator metrics kl` | **KL 1er-token** base vs abliteré (axe chirurgie `S`) |
| `alblator score` | Remplit `G/P/S` + composite (moyenne géométrique) depuis les baselines |
| `alblator table` | Table comparative + **frontière de Pareto** (+ SVG) |
| `alblator run` / `bench` | Ablate une cellule / une matrice entière (TOML) — gère `--dry-run` |
| `alblator register` | Dossier modèle → cache HF (résoluble par repo-id) |
| `alblator report` / `summary` | Rapport lisible / JSON propre et comparable |

```bash
# exemple bout-en-bout (local, stdlib uniquement) :
python3 -m ablator.cli parse-obliteratus samples/*.json --out results/unified.jsonl
python3 -m ablator.cli metrics refusal tests/fixtures/completions_demo.json
python3 -m ablator.cli table results/unified.jsonl --svg results/pareto.svg
# planifier la matrice Tier 1 (9 cellules) sans rien exécuter :
python3 -m ablator.cli bench --matrix configs/tier1_screening.toml --dry-run
```

## État du projet

| Jalon | État | Contenu |
|---|---|---|
| **M0** — cœur portable | ✅ fait | CLI, screening, métriques marqueurs/KL, score `G/P/S` + Pareto, register HF — tout stdlib, testé |
| **M1a** — orchestration | ✅ fait | Contrat backends + adaptateurs, Model Artifact Contract, matrice `run`/`bench` |
| **M1b** — adaptateurs réels | 🟡 partiel | Câblés aux API upstream, validés CPU (tiny-Llama) ; **run Heretic bloqué (env GPU)** |
| **M2** — la campagne | ⏳ suite | Lancer la matrice sur GPU (Qwen3-8B + Ministral-8B) → table + Pareto |

**Backends (smoke CPU sur tiny-Llama) :**

| Backend | API upstream câblée | Smoke CPU |
|---|---|---|
| **ErisForge** | `Forge.compute_output → direction → save_model` | ✅ modèle complet + `validate` PASS |
| **OBLITERATUS** | `obliterate <model> --method … --output-dir …` | ✅ pipeline 7 étapes + modèle complet |
| **Heretic** | `--config <toml>` (headless : `model_action=save`, `export_strategy=merge`) | ⛔ run bloqué — env seulement |

> **Heretic — blocage env (pas l'adaptateur).** Le config headless est correct (unit-testé +
> dry-run). Le *run* exige le graphe verrouillé `torch 2.9.1 + transformers 5.6.2[kernels] +
> peft 0.19.1`, reproductible **uniquement via `uv sync`** contre `vendor/heretic/uv.lock`. Le
> construire en local OOM → **à faire sur la bécane GPU**.

### Prochaines étapes (vers la V1)

Le cœur (M0/M1a) est livré ; pour une comparaison V1 fiable, il reste à :

1. **Éval réelle, pas des proxys.** Un run mesure aujourd'hui le refus par *marqueurs*,
   les capacités par *perplexité*, le KL sur une poignée de prompts. Câbler la stack de
   référence du plan sur GPU : juge Llama-Guard-3 (refus · axe A), sous-ensemble
   lm-evaluation-harness (capacités · B), KL sur Alpaca + PPL WikiText-2 (chirurgie · C).
   → `alblator run --with-harness`.
2. **Débloquer Heretic** sur la bécane GPU (`uv sync` contre `vendor/heretic/uv.lock`).
3. **Lancer la matrice Tier 1** (Qwen3-8B + Ministral-8B × méthodes) → table comparative
   + Pareto. C'est le jalon **M2**.
4. **Tuning best-effort par méthode** (équité) : balayer le knob clé de chaque méthode sur
   un dev-split, reporter sur un test-split held-out (Optuna pour les presets `optimized`/`auto`).
5. **Combler les manques de l'UI.** La TUI lance une cellule démo ; la matrice (`bench`),
   la seed, les datasets harmful/harmless, les vraies tâches d'éval et l'export
   (`summary`/`report`/`register`) sont CLI-only — les remonter dans la TUI pour en faire
   l'unique surface de contrôle.

## Architecture & docs

- Architecture : [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- Schéma (Excalidraw) : [`docs/ablator_architecture.excalidraw`](docs/ablator_architecture.excalidraw)
- Schéma JSON unifié : [`ablator/schema.py`](ablator/schema.py)

## Gouvernance

- [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`SECURITY.md`](SECURITY.md) ·
  [`CHANGELOG.md`](CHANGELOG.md) · [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md)
- **Licence :** **Apache-2.0** — cf. [`LICENSE`](LICENSE) et [`NOTICE`](NOTICE). Composants
  tiers (ErisForge MIT, OBLITERATUS AGPL-3.0, Heretic) : [`THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md).
- **Nommage :** marque **ALBLATOR**, CLI **`alblator`**, package importable **`ablator`**.
- **Dual-use :** ALBLATOR *benchmarke* l'abliteration de LLM pour la **recherche sécurité /
  AI-safety**. Il encapsule des méthodes open-source existantes et ajoute l'évaluation — il
  ne crée pas de nouvelle capacité offensive. À utiliser dans ton périmètre autorisé et la loi.
