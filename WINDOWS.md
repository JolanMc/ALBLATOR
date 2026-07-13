# Installation sur PC Windows (sans GPU, backends en CPU, firewall interne)

Équivalent Windows des scripts `scripts/*.sh`. Cible : PC Windows qui a cloné le repo,
**sans GPU** (torch CPU), derrière le **firewall / miroir PyPI-HF interne**.

## 0. Prérequis (à installer une fois)
- **Python 3.12** — [python.org](https://www.python.org/downloads/) → cocher **« Add python.exe to PATH »**
  (le lanceur `py -3.12` doit répondre dans un `cmd`).
- **Git** (pour cloner) — déjà fait si le repo est là.
- `uv` : **optionnel**, seulement pour Heretic. Les `.bat` tentent de l'installer
  (winget / installeur officiel) ; sinon Heretic est sauté proprement.

## 1. Configurer l'accès réseau interne (`.env`)
```bat
copy .env.example .env
notepad .env
```
Remplir au minimum (réseau d'entreprise) :
- `HF_TOKEN=` … (modèles gated)
- `HF_ENDPOINT=` … (miroir HF Artifactory) + `REQUESTS_CA_BUNDLE=` / `SSL_CERT_FILE=` (CA maison)
- `UV_DEFAULT_INDEX=` … (miroir **PyPI** interne — sinon pip/uv tapent PyPI public → firewall)

`scripts\env_setup.bat` auto-détecte l'index de `pip config` s'il n'est pas dans `.env`.

## 2. Tout installer (une commande)
Depuis la racine du repo, dans un `cmd` :
```bat
scripts\bootstrap_windows.bat
```
Installe et **vérifie** : core (`.venv-core` + `windows-curses` pour la TUI),
`.venv-erisforge`, `.venv-obliteratus` (pip figé, CPU), `envs\heretic\.venv` (uv, CPU),
puis imprime un **RECAP** install/verify par backend.

Installer un seul backend :
```bat
scripts\install_backend.bat obliteratus
scripts\reinstall_envs.bat erisforge          REM erisforge + obliteratus si sans argument
```

## 3. Lancer la TUI
```bat
bin\ablator.bat ui
```
(ou `.venv-core\Scripts\python.exe -m ablator ui`). Ajouter `bin\` au PATH pour taper `ablator ui`.

## Adaptation CPU / Windows (ce que font les `.bat`)
Les venvs Windows **ne peuvent pas** utiliser `requirements-frozen/<m>.txt` tel quel : ils
pinnent des wheels **Linux-only**. `reinstall_envs.bat` génère à la volée un
`requirements-frozen/<m>.windows.txt` **sans** :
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
> ce backend s'affiche **FAIL** dans le RECAP — signale-le pour relâcher ce pin.
>
> **CPU = lent.** Suffisant pour les smoke-tests / petits modèles ; l'ablation 8B
> réelle reste destinée à l'instance GPU (AWS).
