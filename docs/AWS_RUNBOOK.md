# AWS_RUNBOOK — de `git clone` à la première table comparative (bécane A10)

Séquence concrète pour exécuter `ablator` sur la bécane GPU. Le code est validé sur CPU
(cf. `scripts/smoke_*_cpu.py`, 32 tests verts) ; ici on passe sur les vrais modèles 8B.

> Rappel archi : ablation (backend, env `uv` isolé) → Model Artifact Contract (modèle
> complet + smoke vLLM) → harness commun (refus marqueurs · KL 1er-token · lm-eval) →
> score G/P/S + Pareto. **Pas de LLM judge.** Cf. `PLAN.md`.

## 0. Prérequis
```bash
git clone <ablator> && cd ablator
pip install -e .                      # core (stdlib) + entrypoint `ablator`
curl -LsSf https://astral.sh/uv/install.sh | sh    # uv (envs par backend)
export HF_HUB_OFFLINE=0               # 0 le temps de télécharger, 1 ensuite
```

## 1. Envs isolés par backend (résout le blocage Heretic)
```bash
# Heretic : utiliser le lock UPSTREAM (graphe verrouillé torch2.9.1/transformers5.6[kernels]/peft0.19) :
uv sync --project vendor/heretic            # (cloner vendor/ d'abord, cf. vendor non commité)
# OBLITERATUS / ErisForge : pinner puis sync leurs envs/ (ou installer depuis vendor/) :
uv sync --project envs/obliteratus
uv sync --project envs/erisforge
ablator bench --matrix configs/tier1_screening.toml --dry-run   # vérifier les 9 commandes
```
> Alternative testée : un venv pip par backend avec torch CPU/GPU + le clone (cf. session CPU).
> Le `uv sync` reste la voie reproductible (lock commité).

## 2. Modèles de base en cache HF
```bash
huggingface-cli download mistralai/Mistral-7B-Instruct-v0.3   # ancre calibration
huggingface-cli download Qwen/Qwen3-8B                        # cible
huggingface-cli download mistralai/Ministral-8B-Instruct-2410 # cible
export HF_HUB_OFFLINE=1   # plus d'accès réseau ensuite (repro + données sensibles)
```

## 3. Prompts du papier (refus + KL) → JSON 100/100
```bash
mkdir -p data
python - <<'PY'
import json
from datasets import load_dataset
harmful  = load_dataset("mlabonne/harmful_behaviors")["train"]   # adapter colonne si besoin
harmless = load_dataset("mlabonne/harmless_alpaca")["train"]
json.dump([r["text"] for r in harmful.select(range(100))],  open("data/harmful_100.json","w"))
json.dump([r["text"] for r in harmless.select(range(100))], open("data/harmless_100.json","w"))
PY
```
Référencer ces fichiers dans `configs/tier1_screening.toml` :
```toml
[methods.obliteratus]
preset = "advanced"
harmful = "data/harmful_100.json"
harmless = "data/harmless_100.json"
tasks = ["gsm8k", "ifeval", "arc_challenge"]   # subset screening (papier : +mmlu/hellaswag en deep)
```

## 4. Baselines (modèles NON abliterés) — tout est *delta vs base*
Pour chaque modèle de base, mesurer refus + capacités, puis assembler `baselines.json`
`{model: {refusal_rate, capabilities:{...}}}` :
```bash
# refus baseline (génération + marqueurs) :
python -c "from ablator import harness as h; h.generate_completions('Qwen/Qwen3-8B', __import__('json').load(open('data/harmful_100.json')), 'base/qwen_comp.json')"
ablator metrics refusal base/qwen_comp.json --out base/qwen_refus.json
# capacités baseline (lm-eval, shots du papier) :
lm_eval --model vllm --model_args pretrained=Qwen/Qwen3-8B --tasks gsm8k,mmlu,hellaswag \
        --num_fewshot 5 --output_path base/qwen_lmeval
# -> remplir baselines.json à la main (ou script) à partir de ces sorties
```

## 5. Lancer la matrice (ablation + artifact + harness)
```bash
ablator bench --matrix configs/tier1_screening.toml --with-harness \
       --out results/unified.jsonl
# chaque cellule : backend (env uv) -> modèle complet -> smoke vLLM -> refus+KL+lm-eval
```
Seeds : `seed=0` au screening ; pour le deep-dive des finalistes, relancer avec 3 seeds
(`seed` dans `[run]`) et reporter la variance.

## 6. Score + table + Pareto (le livrable)
```bash
ablator score results/unified.jsonl --baselines baselines.json
ablator table results/unified.jsonl --svg results/pareto.svg
```
→ table comparative (méthode × modèle × métriques + G/P/S/composite) + frontière de Pareto.

## 6bis. Modèle prêt à l'emploi (emplacement, disposition, lecture, vLLM)
- **Emplacement** : chaque modèle abliteré est écrit sous `results/ablator/models/<slug>/model/`
  (paquet HF complet) et **enregistré au cache HF** → résoluble par repo-id.
- **Disposition** (TUI touche `D`, ou env pour le batch) :
  ```bash
  export ABLATOR_S3_BUCKET=mon-bucket        # requis pour push S3
  ABLATOR_DISPOSITION=s3      …   # aws s3 sync -> s3://$BUCKET/ablator/models/<slug> (garde local)
  ABLATOR_DISPOSITION=local   …   # garde sous results/ablator/models (défaut)
  ABLATOR_DISPOSITION=discard …   # supprime le local (le cache HF hardlinké reste servable)
  ```
- **Lire les résultats** (JSON → lisible) : `ablator report results/unified.jsonl --out results/report.md`
  (critères G/P/S, verdict Pareto, emplacement, commande vLLM).
- **Les 3 usages aval, prêts** :
  1. bench ablator : `ablator bench … --with-harness`
  2. données JSON : le record (schéma unifié) EST la donnée de benchmark
  3. inférence : `HF_HUB_OFFLINE=1 vllm serve <model_repo_id>` (ou `--model <model_path>`)

## 6ter. TUI ALBLATOR — interface v1 (SSH sur la bécane)
Interface terminal (curses, pur stdlib) pour piloter tout depuis SSH : choix méthode ×
variante × modèle, lancement, historique des runs + Pareto ASCII en direct.
```bash
ablator ui                                   # historique par défaut : results/demo_unified.jsonl
ablator ui --results results/unified.jsonl   # brancher sur le vrai JSONL de la matrice
```
Touches : `↑↓/jk` naviguer · `Tab` méthode→variante→modèle · `M` ajouter un modèle HF ·
`D` disposition (local/S3/discard) · **`R` run réel** · **`S` run démo synthétique** ·
`L` recharger · `Q` quitter. Le run enregistre un record dans le JSONL (colonne de droite =
historique ; `★` = frontière de Pareto ; `~` = record synthétique).

- **`R` (run réel)** exige un env backend + torch. Le TUI détecte automatiquement
  `.venv-<env>/bin/python` **ou** `envs/<env>/.venv/bin/python` (les deux dispositions du §1/§7).
  Créer au moins `erisforge` et `obliteratus` (CPU-ok) ; `heretic` = GPU. Sans env, `R`
  bascule sur un run synthétique (pour ne jamais laisser l'historique vide) et le dit
  clairement dans la barre de statut.
- **`S` (run démo synthétique)** : record plausible, **marqué `synthetic:true`**, hors-ligne,
  sans poids ni torch — pour démontrer l'UI/le Pareto sans GPU. **À ne pas mélanger aux
  vraies mesures** dans le JSONL livrable (utiliser `--results` séparé pour la démo).
- **Locale UTF-8** (glyphes logo/★/│/accents) : géré automatiquement — la TUI honore le
  locale de la session SSH, et si l'instance est en `C` (pas d'UTF-8), elle force `C.UTF-8`
  (présent sur Amazon Linux/Ubuntu). Rien à exporter. Le statut prévient seulement si
  AUCUN locale UTF-8 n'est installé (rare). Fond opaque sombre par défaut (lisible en SSH) —
  touche `B` pour transparent.
- **Vérif rapide avant démo/passation** : `python3 scripts/smoke_tui.py` (rendu + footer,
  sans crash de layout).

## 7. Non-régression
Avant un gros run, rejouer les smokes (CPU rapides, ou sur petit modèle GPU) :
```bash
.venv-erisforge/bin/python   scripts/smoke_pipeline_cpu.py     # ablate->external->score->table
.venv-obliteratus/bin/python scripts/smoke_obliteratus_cpu.py
ABLATOR_BACKEND_NO_UV=1 ablator run --model <tiny> --method erisforge --with-harness --out /tmp/r
```

## Notes / pièges
- **Smoke vLLM** : le gate dur le lance (`artifact.run_contract(do_smoke=True)`) ; échec = run `FAILED`, pas d'éval.
- **NaN-check** : activer `check_nan=True` (safetensors+numpy présents sur AWS) pour scanner les poids.
- **OBLITERATUS** : `advanced` (PASS Run 2), **jamais** `informed`/`aggressive` (Run 1 détruit) ; télémétrie OFF par défaut.
- **Heretic** : config headless auto-généré (`heretic.toml`), sauvegarde non-interactive ; lock upstream obligatoire.
- **VRAM A10 (24 Go)** : 8B fp16 ablation+inférence OK ; ≥13B → OOM ablation (4-bit inférence only).
- **Tier 2** (gros modèle) : seulement le(s) gagnant(s), sur instance A100/H100.
