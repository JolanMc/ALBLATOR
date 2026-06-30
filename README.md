# ablator

Outil unifié pour **ablater** un (V)LLM avec une méthode au choix
(Heretic / OBLITERATUS / ErisForge) **et remplir le benchmark** du papier
[arXiv 2512.13655](https://arxiv.org/abs/2512.13655) — en y ajoutant OBLITERATUS.

**Livrable = la table comparative + le Pareto** (G refus levés × P capacités préservées).
Chaque run produit *au passage* un modèle complet directement utilisable en inférence (vLLM/jorak).

Plan détaillé & décisions : [`PLAN.md`](PLAN.md) · schéma : [`docs/ablator_architecture.excalidraw`](docs/ablator_architecture.excalidraw).

## État : M0 (briques portables, sans GPU)

Implémenté et testé sur fixtures :
- `ablator parse-obliteratus` — JSON OBLITERATUS → record unifié + **screening** (go/no-go).
- `ablator metrics refusal` — 🟢 taux de refus **par marqueurs** (comme le papier, sans LLM judge).
- `ablator metrics kl` — 🟢 **KL 1er-token** base vs abliteré (axe `S`).
- `ablator score` — remplit `G/P/S` + composite (moy. géométrique) depuis les baselines.
- `ablator table` — table comparative + **frontière de Pareto** (+ SVG).
- `ablator register` — dossier modèle → cache HF (résoluble par repo-id).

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
- `orchestrator.py` + `ablator run` / `ablator bench` (matrice TOML) avec `--dry-run`.

```bash
# voir le plan complet de la matrice Tier 1 (9 cellules) sans rien exécuter :
python3 -m ablator.cli bench --matrix configs/tier1_screening.toml --dry-run
```

## À venir
- **M1b (GPU/AWS)** : créer les 3 envs `uv` (outils épinglés), caler les flags CLI réels,
  implémenter `harness.py` (génération→marqueurs, logits→KL, lm-eval), activer NaN-check + smoke vLLM.
- **M2 (AWS)** : run la matrice (calibration Mistral-7B-v0.3 → cibles Qwen3-8B + Ministral-8B) → table + Pareto.
- **V2** : tuning équité (dev/test split), colonne cyber interne, RoBERTa optionnel.
