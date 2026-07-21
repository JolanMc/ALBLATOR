# Réinstaller les environnements (après zip / transfert AWS)

> **Nouveau parcours recommandé** : installe d'abord la TUI (`bash scripts/install_tui.sh`,
> ou `scripts\install_tui.bat` sous Windows) puis installe l'env de **chaque méthode depuis
> la TUI** (touche `[I]`). Ce document décrit la voie « manuelle / tout d'un coup » ci-dessous.
> Détails Windows/CPU/firewall : [`WINDOWS.md`](WINDOWS.md).

Les venvs (`.venv-erisforge`, `.venv-obliteratus`) et les poids de sortie
(`results/ablator/models/`) **ne sont pas dans le zip** (trop lourds, régénérables).
Tout le reste — code, `vendor/`, versions figées — l'est.

## 1. Prérequis
- Python **3.12** (`python3.12`) — les venvs ont été gelés sous 3.12.3.

> **100 % pip, sans git (firewall-friendly).** Aucun accès github.com requis :
> - `erisforge==1.1.0` vient de **PyPI / ton miroir interne** ;
> - `obliteratus==0.1.2` (absent de PyPI) est fourni en **wheel local** dans
>   `wheels/obliteratus-0.1.2-py3-none-any.whl`, résolu via `--find-links wheels/`.
>
> Pas de dossier `vendor/` nécessaire. (`vendor/` ne sert que pour Heretic :
> `bash scripts/fetch_vendor.sh`.)

## 2. Recréer les venvs (versions à l'identique)
```bash
bash scripts/reinstall_envs.sh              # erisforge + obliteratus
# ou un seul :
bash scripts/reinstall_envs.sh erisforge
```
Le script relit `requirements-frozen/<env>.txt` (gel du 2026-07-03) avec
`--find-links wheels/`. Équivalent manuel :
```bash
python3.12 -m venv .venv-erisforge
.venv-erisforge/bin/pip install -U pip wheel
.venv-erisforge/bin/pip install --find-links wheels/ -r requirements-frozen/erisforge.txt
```

| Env | Python | torch | CUDA | paquet backend |
|---|---|---|---|---|
| `.venv-erisforge` | 3.12 | 2.5.1 | cu12 (12.4) | `erisforge==1.1.0` (PyPI) |
| `.venv-obliteratus` | 3.12 | 2.12.1 | cu13 | wheel `wheels/obliteratus-0.1.2-*.whl` |

> Si `pip` ne trouve pas la build torch attendue, ajouter l'index dédié, p.ex.
> `--index-url https://download.pytorch.org/whl/cu124` (erisforge) /
> `.../whl/cu130` (obliteratus).

## 3. Heretic (GPU only, sur AWS)
Non géré par le script : exige `uv` et le lock verrouillé.
```bash
cd vendor/heretic && uv sync                # crée vendor/heretic/.venv
```

## 4. Modèles de base (cache HF)
Re-téléchargés automatiquement à la 1re exécution (`~/.cache/huggingface`).

## 5. Poids de sortie ablation
Régénérés en relançant ALBLATOR (`alblator run …` / `scripts/run_cpu_ablation.py`).
