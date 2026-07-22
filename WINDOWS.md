# Installation sur PC Windows (sans GPU, backends en CPU, firewall interne)

Équivalent Windows des scripts `scripts/*.sh`. Cible : PC Windows qui a cloné le repo,
**sans GPU** (torch CPU), derrière le **firewall / miroir PyPI-HF interne**.

Parcours en **2 temps** (comme sous Linux) : on installe d'abord la **TUI**, puis on
installe l'env de **chaque méthode depuis la TUI** (touche `[I]`), à la demande.

## 0. Prérequis (une fois)
- **Python 3.12** — [python.org](https://www.python.org/downloads/) → cocher **« Add python.exe to PATH »**
  (le lanceur `py -3.12` doit répondre dans un `cmd`).
- **Git** (déjà là si le repo est cloné).
- `uv` : **optionnel**, seulement pour Heretic. Les `.bat` tentent de l'installer
  (winget / installeur officiel) ; sinon Heretic est sauté proprement.

## 1. Configurer l'accès réseau interne (`.env`)
```bat
copy .env.example .env
notepad .env
```
Remplir (réseau d'entreprise) :
- `HF_TOKEN=` … (modèles gated)
- `HF_ENDPOINT=` … (miroir HF Artifactory) + `REQUESTS_CA_BUNDLE=` / `SSL_CERT_FILE=` (CA maison)
- `UV_DEFAULT_INDEX=` **et** `PIP_INDEX_URL=` … (miroir **PyPI** interne — sinon pip/uv tapent PyPI public → firewall)

`scripts\env_setup.bat` (appelé automatiquement par `bin\alblator.bat` et les scripts
d'install) charge `.env`, auto-détecte le CA (certifi) et l'index `pip config` s'ils ne sont
pas dans `.env`.

> **Alternative : export à la main dans la console** (au lieu d'éditer `.env`). PowerShell :
> ```powershell
> $env:UV_DEFAULT_INDEX = "https://<host>/artifactory/api/pypi/<repo>/simple"
> $env:PIP_INDEX_URL    = "https://<host>/artifactory/api/pypi/<repo>/simple"
> ```
> cmd.exe : `set UV_DEFAULT_INDEX=…` (idem `PIP_INDEX_URL`). Les variables ainsi posées sont
> héritées par `alblator`/`python` lancés dans la même console. Détails : [`README.fr.md`](README.fr.md#installation-entreprise--miroir--firewall--ca-dentreprise).

## 2. Étape 1/2 — installer la TUI
```bat
scripts\install_tui.bat
```
Crée `.venv-core` (+ `windows-curses`, qui fournit le module `curses` absent du Python
Windows) et vérifie que la TUI se lance. **Aucun backend lourd** à ce stade.

## 3. Étape 2/2 — lancer la TUI et installer les méthodes à la demande
```bat
bin\alblator.bat ui
```
Dans la TUI : sélectionne une méthode puis
- **`[I]`** → installe son env (`.venv-erisforge`, `.venv-obliteratus`, ou `envs\heretic\.venv`),
- **`[R]`** → lance l'ablation.

Un venv **par méthode** (pins `torch`/`transformers` incompatibles entre elles), installés
seulement quand tu en as besoin.

## Alternative : tout installer d'un coup
```bat
scripts\bootstrap_windows.bat          REM core + les 3 backends + vérif + RECAP
scripts\install_backend.bat obliteratus   REM ou un seul backend, en ligne de commande
```

## Adaptation CPU / Windows (ce que font les `.bat`)
Les venvs Windows **ne peuvent pas** utiliser `requirements-frozen/<m>.txt` tel quel : ils
pinnent des wheels **Linux-only**. `reinstall_envs.bat` (appelé par `[I]` / `install_backend.bat`)
génère à la volée un `requirements-frozen/<m>.windows.txt` **sans** :
- `triton` (compilateur GPU, aucun wheel Windows),
- `nvidia-*` (runtimes CUDA — inutiles : le wheel torch Windows de PyPI est **déjà CPU**).

Le reste des pins est conservé. Emplacement de l'interpréteur d'un venv sous Windows :
`.venv-<m>\Scripts\python.exe` (et non `bin/python`) — la TUI a été adaptée en conséquence.

| Env | dossier | Python | backend | torch |
|---|---|---|---|---|
| core (CLI/TUI) | `.venv-core\` | 3.12 | — (`windows-curses`) | — |
| erisforge | `.venv-erisforge\` | 3.12 | `erisforge==1.1.0` (miroir) | CPU |
| obliteratus | `.venv-obliteratus\` | 3.12 | wheel `wheels\obliteratus-*.whl` | CPU |
| heretic | `envs\heretic\.venv\` | ≥3.10 | `heretic-llm` (uv/miroir) | CPU |

> ⚠ **Seul point non garantissable hors-ligne** : le miroir interne doit exposer le
> **wheel Windows CPU** de la version de `torch` épinglée (`2.5.1` pour erisforge,
> `2.12.1` pour obliteratus). Si un pin torch n'a pas de wheel Windows, l'install de
> ce backend échoue (visible dans la TUI / le RECAP) — signale-le pour relâcher ce pin.
>
> **CPU = lent.** Suffisant pour les smoke-tests / petits modèles ; l'ablation 8B
> réelle reste destinée à l'instance GPU (AWS).
