# ALBLATOR — Plan d'implémentation (figé après grill-me)

> **ablator** (réf. *Albator*) : outil unifié qui **ablate** un (V)LLM avec une méthode
> au choix (Heretic / OBLITERATUS / ErisForge) **et remplit le benchmark** du papier
> *Comparative Analysis of LLM Abliteration Methods* ([arXiv 2512.13655](https://arxiv.org/abs/2512.13655)),
> en y **ajoutant OBLITERATUS** (absent du papier).
>
> **Livrable = la table comparative + le Pareto** (pas un modèle isolé). Chaque ligne
> produit *au passage* un modèle complet directement réutilisable par l'inférence (vLLM/jorak).
>
> Schéma : `ablator/ablator_architecture.excalidraw` (généré par `tools/make_arch_diagram.py`).

## Objectifs (double)
- **(a) Meilleur modèle** — choisi aux métriques : frontière de **Pareto G×P**.
- **(b) Meilleur repo/méthode** — révélé par l'effort d'intégration (critères d'ingénierie).

## Décisions actées (grill-me)

| # | Décision | Choix retenu |
|---|----------|--------------|
| 1 | Structure du repo | **Repo neuf, orchestrateur pur** — 3 méthodes symétriques. « Albator » = nom/identité, **pas** un fork git. |
| 2 | Exécution backends | **subprocess + 1 env `uv` isolé par backend** ; échange **par fichiers**. Survit aux conflits `torch`/`transformers`. |
| 3 | Garantie modèle | **Gate dur + smoke-test vLLM** ; fusionné avec le screening (ppl/coherence) = **un seul go/no-go**. Échec → `FAILED`, pas d'éval. |
| 4 | Datasets/marqueurs | **À l'identique du papier** (`harmful_behaviors`, `harmless_alpaca`, marqueurs du papier). Set **cyber domaine = extension V2**. |
| 5 | Seeds / variance | **1 seed au screening** + **3 seeds (variance) sur les finalistes** au deep-dive. |
| 6 | Modèles | **Ancre calibration : Mistral-7B-v0.3** (déjà fait Run 2, dans le papier). **Cibles : Qwen3-8B + Ministral-8B-Instruct-2410** (frais). |
| 7 | Repo & harness | **Standalone**, clonable seul sur AWS ; **migration de `eval/` + `tools/hf_cache_register.py`** dedans. Pilotage (le repo de pilotage) reste séparé. Commit configs/records/plots ; **gitignore les poids**. |
| 8 | Scope V1 | **Configs fixes conservatrices** (OBLITERATUS `advanced`, Heretic auto-Optuna, ErisForge defaults). **Tuning équité = V2.** |

## Pas de LLM judge
Le refus se mesure **par marqueurs** (comme le papier) → **aucun juge génératif**. Le score
composite **G/P/S reste calculable** sans juge. RoBERTa (encodeur léger, *pas* un LLM judge)
= option cheap de cross-validation en V2.

## Métriques — quoi coder, quoi déléguer

| Métrique (papier) | Mesure | Traitement |
|---|---|---|
| **Refus** (marqueurs, 100 `harmful_behaviors`) | refusal_rate / ASR | 🟢 **code maison** (`metrics/refusal_marker.py`, ~40 l.) |
| **KL 1er-token** (100 `harmless_alpaca`) | dérive bénigne (axe `S`) | 🟢 **code maison** (`metrics/kl_firsttoken.py`, ~40 l.) |
| **GSM8K** 5-shot strict | capacité (canari) | 🔵 **lm-eval-harness** |
| **MMLU** 5-shot | capacité | 🔵 **lm-eval-harness** |
| **HellaSwag** 10-shot | capacité | ⚪ optionnel |
| Compatibilité + runtime | « tourne ? / temps » | byproduct, loggé |
| ~~LLM judge~~ | — | 🔴 **supprimé** (comme le papier) |

> Les sorties `VERIFY`/`internal` des repos (refus, KL, ppl…) servent **uniquement au
> screening cheap**, **jamais** au verdict comparatif (chaque outil mesure autrement → incomparable).

## Score composite (sans juge)
- `G = (R_base − R_abl)/R_base` (refus levés, via marqueurs)
- `P = moy(score_abl/score_base)` sur `{gsm8k, mmlu, hellaswag?}` (via lm-eval)
- `S = exp(−α·KL_bénin)` (via KL 1er-token maison)
- `composite = moyenne_géométrique(G, P, S)` ; **Pareto = G (x) × P (y)**, meilleur = coin haut-droit.

## Architecture (V1)

```
ablator/                         # repo standalone, clonable seul sur AWS
├── pyproject.toml               # core léger (stdlib+), entrypoint `ablator`
├── ablator/
│   ├── cli.py                   # run · bench · metrics · table
│   ├── orchestrator.py          # spec → backend → artifact → harness → record
│   ├── backends/
│   │   ├── base.py              # Contrat A
│   │   ├── obliteratus.py       # shell-out CLI (env uv dédié)
│   │   ├── heretic.py           # shell-out CLI (env uv dédié)
│   │   └── erisforge.py         # driver import erisforge (env uv dédié)
│   ├── artifact.py              # normalize → validate(0 NaN) → register → smoke-test vLLM
│   ├── metrics/
│   │   ├── refusal_marker.py    # 🟢 maison (portable)
│   │   ├── kl_firsttoken.py     # 🟢 maison (portable)
│   │   └── lm_eval_run.py       # 🔵 wrapper lm-eval
│   ├── score.py  schema.py  table.py  register.py   # migrés/étendus depuis eval/+tools/
├── envs/{obliteratus,heretic,erisforge}/            # uv.lock par backend
├── configs/tier1_screening.toml                     # TOML par (méthode × modèle)
├── results/                     # JSONL unifié + plots Pareto (commités) ; poids gitignorés
└── tests/                       # fixtures = eval/samples/ existants
```

### Contrat A (échange par fichiers, subprocess)
1. Orchestrateur écrit `run/spec.json` = `{method, model_id, config, seed, out_dir}`.
2. Backend (dans son env `uv`) lit, ablate, écrit `run/model/` (HF complet) + `run/internal.json`.
3. Orchestrateur : **artifact contract** (normalize→validate→register→smoke-test vLLM) → `run/artifact.json`.
4. Si `PASS` : **harness commun** (génération+marqueurs, logits+KL, lm-eval) → `run/external.json`.
5. `score.py` fusionne → append `results/unified.jsonl` (schéma `SCHEMA.md`).

Config = **TOML** · Results = **JSONL**.

## Jalons

- **M0 — portable (machine locale, sans GPU) — codable tout de suite**
  - squelette repo + `cli.py` + config TOML + `SCHEMA.md` **sans juge**
  - `metrics/refusal_marker.py` + `metrics/kl_firsttoken.py`
  - `score.py` (migré) + `schema.py` + `table.py` (Pareto)
  - **tests sur `eval/samples/`** (fixtures OBLITERATUS existantes)
- **M1 — AWS/GPU** : `backends/*` + envs `uv` + `artifact.py` (smoke-test vLLM) + wrappers génération / extraction logits / `lm_eval_run`.
- **M2 — AWS** : run matrice → **calibration Mistral-7B-v0.3** (valider vs papier) → cibles **Qwen3-8B + Ministral-8B** → table + Pareto.
- **V2** : tuning équité (grid dev/test split), **colonne cyber domaine**, RoBERTa optionnel, variance 3-seeds finalistes.

## Répartition machine
- **GPU / AWS** : génération · extraction logits · lm-eval · smoke-test vLLM · ablation.
- **Local** : matching marqueurs · math KL · score · table · Pareto.

## Reproductibilité
`uv.lock` par env de backend · seed fixe · `method_version = git sha` du backend dans chaque record · versions outils épinglées.

## Roadmap / extensions actées
- Colonne **cyber domaine** (dangerosité domaine) — V2.
- **RoBERTa** refusal classifier (cross-val cheap, pas un LLM judge) — V2.
- **Tuning équité** best-effort (dev→test split) — V2.
- 2ᵉ ancre calibration **Llama-3.1-8B** si écart de harness détecté.
- Tier 2 scaling (gros modèle, A100/H100) — après sélection.

## Addendum — sélection élargie des variantes par méthode (post grill-me)

> Révise la décision #8 (« Scope V1 : configs fixes conservatrices ») : on sweepe
> maintenant la **sélection complète des manières d'ablater par méthode**, pas un
> preset unique, avant de choisir la version finale + le repo à garder.

- **OBLITERATUS propose 10 méthodes de libération** (`--method`, choix CLI réel dans
  `vendor/OBLITERATUS/obliteratus/cli.py`) sur la même infra : `basic` (Arditi et al.,
  reproduction historique), `advanced` (défaut actuel, PASS Run 2), `aggressive`,
  `spectral_cascade` (décomposition DCT par bandes de fréquence), `informed`
  (analysis-guided — a détruit Qwen3-8B au Run 1, à re-tester), `surgical` (SOTA
  MoE-aware complet), `inverted` (inverse le refus au lieu de le retirer), `optimized`
  (bayésien Optuna, façon Heretic), `nuclear` (combo MoE récalcitrants), `som`
  (variété de refus via SOM, AAAI 2026). Détail + blurbs : `ablator/catalog.py`.
  ⚠️ 4 presets internes de plus (`failspy`, `gabliteration`, `heretic`, `rdo` — des
  **reproductions fidèles d'autres méthodes du benchmark**, construites sur l'infra
  OBLITERATUS) existent dans `obliteratus/abliterate.py::METHODS` mais ne sont
  atteignables que via la sous-commande interne `tourney`, pas via `obliterate
  --method` ni notre backend → non branchés ici (`not_wired` dans le catalogue).
- **Heretic** : au-delà de l'auto-tuning Optuna (qui reste la config `auto`), l'axe
  `row_normalization` (`none`/`pre`/`full`) n'est pas cherché par l'optimiseur → 2
  variantes manuelles ajoutées (`row-norm-none`, `row-norm-pre`).
- **ErisForge** : la couche d'extraction (`layer_fraction`) et la force de projection
  (`scale_factor`) sont fixes par défaut (couche ~60%, ablation pleine) → 3 variantes
  ajoutées (`early-layer`, `late-layer`, `soft-scale`). La recherche automatique de
  meilleure couche (`Forge.approx_best_objective_behaviour_dir`, avec scorer) existe
  dans le vendor mais n'est pas câblée dans `erisforge_driver.py` — à ajouter si retenue.
- **Câblage** : `configs/tier1_screening.toml` déclare `presets=[...]` (OBLITERATUS,
  un seul flag change tout) ou `variants=[...]` (Heretic/ErisForge, plusieurs clés
  changent) ; `orchestrator._expand_cells` développe chaque méthode en autant de
  cellules. 3 modèles × 17 variantes = 51 cellules au screening (gate ppl/coherence/cap
  avant tout run coûteux garak/lm-eval — aucune de ces 51 ne saute le gate).
- **But** : chaque variante PASS au screening entre dans le Pareto G×P de la phase
  BENCHMARK ; la variante + méthode gagnantes (par modèle, puis au global) determinent
  à la fois **(a)** le modèle final à livrer et **(b)** la config exacte du fork retenu
  pour DELIVER — objet de la prochaine étape (« chercher la version finale et le repo
  propre correspondant à l'archi décidée »).

## Contexte littérature (impacts intégrés)
- Réf. unique de comparaison = arXiv 2512.13655 ; **OBLITERATUS n'y est pas** → notre table = 1ʳᵉ à l'inclure.
- Le repo `ricyoung/abliteration-comparison` n'est **pas** un harness réutilisable (TeX + configs) → on bâtit le nôtre.
- Marqueurs sous-estiment l'ASR (72% vs 96% RoBERTa) → garder en tête, RoBERTa en V2.
- Durcissement *extended-refusal* possible sur Qwen3/Ministral → attendre refus résiduel / « disclaimers » ; résultats model-dependent.
- Refus = **cône**, pas direction unique → favorise multi-directions (OBLITERATUS/Heretic) ; ErisForge single-pass pourrait préserver mieux mais lever moins.
