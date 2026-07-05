# Réinstaller les environnements (après zip / transfert AWS)

Les venvs (`.venv-erisforge`, `.venv-obliteratus`) et les poids de sortie
(`results/ablator/models/`) **ne sont pas dans le zip** (trop lourds, régénérables).
Tout le reste — code, `vendor/`, versions figées — l'est.

## 1. Prérequis
- Python **3.12** (`python3.12`) — les venvs ont été gelés sous 3.12.3.
- `git` (les requirements tirent ErisForge/OBLITERATUS depuis GitHub).

> **Autonome, sans `vendor/`.** `requirements-frozen/{erisforge,obliteratus}.txt`
> installent ErisForge et OBLITERATUS via `git+https` aux commits épinglés.
> Un `git clone` du repo + les commandes ci-dessous suffisent.
> (`vendor/` n'est utile que pour Heretic ou du dev éditable : `bash scripts/fetch_vendor.sh`.)

## 2. Recréer les venvs (versions à l'identique)
```bash
bash scripts/reinstall_envs.sh              # erisforge + obliteratus
# ou un seul :
bash scripts/reinstall_envs.sh erisforge
```
Le script relit `requirements-frozen/<env>.txt` (gel du 2026-07-03) ; tout est
pinné, y compris ErisForge/OBLITERATUS tirés depuis GitHub aux commits épinglés.

| Env | Python | torch | CUDA | paquet backend (git+https) |
|---|---|---|---|---|
| `.venv-erisforge` | 3.12 | 2.5.1 | cu12 (12.4) | `Tsadoq/ErisForge@0d9e0de` |
| `.venv-obliteratus` | 3.12 | 2.12.1 | cu13 | `elder-plinius/OBLITERATUS@a5a1ffa` |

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
