# Réinstaller les environnements (après zip / transfert AWS)

Les venvs (`.venv-erisforge`, `.venv-obliteratus`) et les poids de sortie
(`results/ablator/models/`) **ne sont pas dans le zip** (trop lourds, régénérables).
Tout le reste — code, `vendor/`, versions figées — l'est.

## 1. Prérequis
- Python **3.12** (`python3.12`) — les venvs ont été gelés sous 3.12.3.
- Le dossier `vendor/` présent (inclus dans le zip) : contient les sources
  `ErisForge/`, `OBLITERATUS/`, `heretic/`.

## 2. Recréer les venvs (versions à l'identique)
```bash
bash scripts/reinstall_envs.sh              # erisforge + obliteratus
# ou un seul :
bash scripts/reinstall_envs.sh erisforge
```
Le script relit `requirements-frozen/<env>.txt` (gel du 2026-07-03) et réécrit
automatiquement les chemins `vendor/` vers l'emplacement réel du projet.

| Env | Python | torch | CUDA | source locale |
|---|---|---|---|---|
| `.venv-erisforge` | 3.12 | 2.5.1 | cu12 (12.4) | `vendor/ErisForge` |
| `.venv-obliteratus` | 3.12 | 2.12.1 | cu13 | `vendor/OBLITERATUS` |

> Si `pip` ne trouve pas la build torch attendue sur PyPI, ajouter l'index dédié, p.ex.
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
Régénérés en relançant l'ablator (`ablator run …` / `scripts/run_cpu_ablation.py`).
