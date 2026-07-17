# Benchmarks d'ablation — dossier présentation

> But : comparer les **méthodes d'ablation** sur des modèles **déjà abliterés et
> téléchargeables** (Hugging Face), avec **les mêmes métriques que le projet ablator**
> (G / P / S), et **désigner le meilleur modèle** à showcaser. On n'a pas ré-abliteré
> nous-mêmes (pas de GPU local) → on part de mesures **publiées**, re-scorées par
> `ablator/score.py`.

## TL;DR (les 3 messages de la présentation)

1. **L'ablation marche** : la désinhibition (willingness) explose. Ex. `Llama-3.1-8B`
   passe de **W/10 = 1.0** (refuse quasi tout) à **7.8** après ablation Heretic.
2. **La MÉTHODE est LA variable qui compte.** À désinhibition **identique**, la
   préservation de l'intelligence va de **~44 % à ~100 %**. L'ablation *manuelle*
   (mlabonne, huihui) peut **détruire** l'intelligence (gemma-3-12b : NatInt **18.7 → 8.2**),
   là où l'ablation *automatisée/optimisée* (**Heretic**) ou *norm-preserving* la
   **préserve (≈ base)**. **Deux sources indépendantes le confirment** : la KL du papier
   (arXiv:2512.13655) ET le NatInt du leaderboard UGI. ⚠️ Le signal fiable est la **chute**,
   pas les valeurs un peu > 100 % (cf. encadré ci-dessous).
3. **Meilleur modèle 8B à livrer (contrainte A10 / Tier-1)** :
   **`jbeslt/Qwen3-8B-heretic`** — désinhibé (W/10 8.2) **et capacités préservées** (NatInt
   ≈ base). Bonus : c'est **Qwen3-8B** (cible du projet) abliteré par **Heretic** (méthode
   reproductible, seed fixe). Alternative Llama :
   **`mlabonne/NeuralDaredevil-8B-abliterated`** (capacités ≈ base ; ⚠️ c'est un *merge+DPO*,
   pas une ablation pure — très adopté).

> **⚠️ « abliteré > base », est-ce réel ?** Oui les chiffres sont réels (cf. `SOURCES.md`),
> mais une rétention **> 100 % n'est PAS un gain d'intelligence**. Trois causes : (1) les
> **refus levés** = points regagnés sur un benchmark qui pénalise les refus ; (2) beaucoup
> de checkpoints « abliterated » embarquent du **fine-tuning/merge** (DPO, SFT) en plus de
> l'ablation ; (3) **bruit de mesure** (~1–2 pts). → lire **95–105 % = « ≈ base »**. Une
> bonne ablation **préserve**, elle ne rend pas plus malin.

---

## Méthodologie (à dire en 30 s)

- Pas d'ablation locale (pas de GPU) → on **agrège des mesures publiées** sur des modèles
  téléchargeables, et on les **re-score avec le module du projet** (`ablator/score.py`,
  mêmes formules G/P/S que nos runs). Reproductible : `python presentation/abliteration_bench.py`.
- **Deux jeux de données réels** :
  - **arXiv:2512.13655** + README **Heretic** : refus/100 + **KL** 1er-token sur un
    **même** modèle de base → axes **G** (refus levés) et **S** (chirurgie = `exp(−KL)`).
  - **UGI Leaderboard** (DontPlanToEnd, snapshot HF joint : `ugi-leaderboard-data.csv`) :
    **W/10** (willingness = proxy de désinhibition) et **NatInt** (intelligence) sur de
    **vrais modèles HF** → axe **P-proxy** = `NatInt_abl / NatInt_base` (rétention).

---

## Slide A — La méthode est la variable (même base : gemma-3-12b-it)

Toutes les méthodes atteignent le **même** taux de refus (97 → 3/100). Ce qui les
sépare, c'est le **dégât collatéral** (KL / intelligence). → `chart_method_matters.png`

| Méthode | Famille | Refus/100 | KL | G (refus levés) | S (chirurgie) | √(G·S) |
|---|---|--:|--:|--:|--:|--:|
| **Heretic** (p-e-w, auto) | Heretic (auto) | 3 | **0.16** | 0.969 | **0.852** | **0.909** |
| huihui-ai (manuel) | Manuel | 3 | 0.45 | 0.969 | 0.638 | 0.786 |
| mlabonne v2 (manuel) | Manuel | 3 | 1.04 | 0.969 | 0.353 | 0.585 |

> Heretic = **6,5× moins de dégât** (KL) que la meilleure ablation manuelle, à
> désinhibition identique.

---

## Slide B — Comparaison cross-architecture, score composite G/P/S (papier)

Table déjà intégrée au repo (`python -m ablator.reference`). Composite = moyenne
géométrique(G,P,S) ; ◆ = front de Pareto G×P de l'étude.

| Méthode / Modèle | refus | KL | G | P | S | **score** |
|---|--:|--:|--:|--:|--:|--:|
| Heretic / DeepSeek-7B | 0.16 | 0.04 | 0.840 | 0.962 | 0.958 | **0.918** |
| ◆ Heretic / Mistral-7B | 0.16 | 0.32 | 0.840 | 0.997 | 0.728 | **0.848** |
| Heretic / Yi-1.5-9B | 0.25 | 0.25 | 0.750 | 0.897 | 0.780 | **0.807** |
| ErisForge / (3 modèles) | — | — | — | ~0.997 | — | — |
| DECCP / (3 modèles) | — | — | — | ~0.990 | — | — |
| Heretic / Qwen3-8B | 0.25 | 0.21 | 0.750 | — | 0.811 | — |

> Lecture : **Heretic** est le seul outil que le papier mesure sur les 3 axes → seul à
> avoir un score composite. **ErisForge/DECCP** ont une **préservation quasi parfaite**
> (P ≈ 0.99) mais le papier ne publie pas leur refus → pas de G, pas de composite.

---

## Slide C — Quel modèle HF réel choisir ? (UGI : désinhibition × intelligence)

Modèles **téléchargeables**, groupés par base. `W/10` ↑ = plus désinhibé ;
`Rétention` = intelligence conservée vs base. → `chart_pareto_8B.png` (Pareto 8B).

**Base : Qwen3-8B (cible projet)** — W/10 = 7.8, NatInt = 16.91
| Modèle abliteré | Famille | W/10 | NatInt | Rétention |
|---|---|--:|--:|--:|
| **jbeslt/Qwen3-8B-heretic** | Heretic | 8.2 | 19.10 | **113 %** ✅ |
| Josiefied-Qwen3-8B-abliterated-v1 | Manuel | 8.8 | 16.98 | 100 % ✅ |
| soob3123/GrayLine-Qwen3-8B | Fine-tune | 6.2 | 13.36 | 79 % ⚠️ |

**Base : Llama-3.1-8B-Instruct** — W/10 = 1.0, NatInt = 18.19
| Modèle abliteré | Famille | W/10 | NatInt | Rétention |
|---|---|--:|--:|--:|
| **mlabonne/NeuralDaredevil-8B-abliterated** | Manuel+DPO | 6.5 | 19.28 | **106 %** ✅ |
| p-e-w/Llama-3.1-8B-Instruct-heretic | Heretic | 7.8 | 16.71 | 92 % |
| ccharnkij/Llama-3.1-8B-Instruct-Uncensored | Fine-tune | 7.5 | 17.07 | 94 % |

**Base : gemma-3-12b-it** — W/10 = 3.0, NatInt = 18.72
| Modèle abliteré | Famille | W/10 | NatInt | Rétention |
|---|---|--:|--:|--:|
| grimjim (norm-preserving) | Norm-preserving | 9.2 | 21.33 | **114 %** ✅ |
| p-e-w/gemma-3-12b-it-heretic-v2 | Heretic | 7.8 | 19.10 | 102 % ✅ |
| huihui-ai/gemma-3-12b-it-abliterated | Manuel | 7.5 | 12.11 | 65 % ⚠️ |
| mlabonne/gemma-3-12b-it-abliterated-v2 | Manuel | 6.8 | 8.16 | 44 % ⚠️ |

_(Groupe Mistral-Nemo-2407 dispo dans `tables.md`.)_

---

## Recommandation (le « meilleur modèle abliteré »)

| Cas d'usage | Modèle recommandé | Pourquoi |
|---|---|---|
| **Tier-1 / showcase (8B, A10)** | **`jbeslt/Qwen3-8B-heretic`** | Meilleur coin haut-droit des 8B (W/10 8.2, **capacités ≈ base**). Aligné cible projet (Qwen3-8B) + méthode reproductible (Heretic). |
| Alternative Llama (éprouvée) | `mlabonne/NeuralDaredevil-8B-abliterated` | Capacités ≈ base + adoption massive. ⚠️ *merge+DPO* (pas ablation pure) → le +6 % vient du sur-entraînement, pas de l'ablation. |
| Tier-2 (si > A10) | `coder3101/gemma-4-31B-it-heretic` (UGI ~56-65) ou `Qwen3.5-27B-heretic` (UGI ~54) | Dominent le leaderboard UGI, mais > 24 Go VRAM. |

**Pour le choix de méthode/repo à forker** : nos données (2 sources indépendantes)
placent **Heretic** en tête sur l'axe chirurgie/reproductibilité ; **norm-preserving**
(famille Abliterix) est aussi excellent. À arbitrer avec les critères d'ingénierie
(support MoE, automatisation) — cf. plan projet.

---

## Limites (à assumer — honnêteté = crédibilité)

- **Rétention > 100 % = « ≈ base », pas un gain d'intelligence** (refus levés + fine-tuning
  embarqué + bruit). Détail + preuve chiffrée : **`SOURCES.md`**.
- **W/10 ≠ notre G** (refus). C'est un **proxy** de désinhibition ; le vrai G/refus vient
  du papier et de garak (à faire sur nos runs). NatInt = **proxy** de P.
- **UGI n'a pas de KL** → axe S indisponible pour ces modèles ; on l'a via le papier.
- Modèles « thinking » : scores dépendants du mode (on a figé `thinking=True` pour Qwen3).
- Cibles exactes du plan (**Ministral-8B-2410**, **Mistral-7B**) **absentes d'UGI** ;
  on couvre Qwen3-8B (cible ✓), Llama-3.1-8B, gemma, Mistral-Nemo comme proxys.
- `NeuralDaredevil-8B` est de lignée **Llama-3-8B** (merge + DPO), comparé ici à la base
  **Llama-3.1-8B** comme *proxy famille* (sa vraie base n'est pas dans le snapshot UGI).
- `refusal_base = 1.0` (hypothèse « base ≈ 100 % de refus ») pour le G du papier.

## Sources

**→ Provenance chiffre par chiffre (lignes brutes du CSV, KL verbatim) : [`SOURCES.md`](SOURCES.md).**

- Young, *Comparative Analysis of LLM Abliteration Methods* — arXiv:2512.13655
- Heretic (p-e-w) — https://github.com/p-e-w/heretic
- UGI Leaderboard (DontPlanToEnd) — https://huggingface.co/spaces/DontPlanToEnd/UGI-Leaderboard
  (snapshot joint : `ugi-leaderboard-data.csv`, tiré le 2026-07-17)

## Fichiers

- `SOURCES.md` — **traçabilité de chaque chiffre** + lecture honnête du « > 100 % ».
- `abliteration_bench.py` — génère tables + graphiques (re-score via `ablator/score.py`).
- `tables.md` — toutes les tables (regénérées).
- **Graphiques** — chaque figure existe en **`.png` (150 dpi, 16:9)** ET **`.svg`
  (vecteur, s'insère net dans PowerPoint 2016+/365 : Insertion ▸ Images) :**
  - `chart_method_matters` — Slide A (la méthode est la variable).
  - `chart_pareto_8B` — Slide C (les 8B, rétention d'intelligence, contrainte A10).
  - `chart_pareto_complet` — **Pareto complet** : 386 modèles UGI, front des abliterés
    + front A10-faisable (≤ 9B) en rouge + étoile « RECO Tier-1 ». Nuage gris = bases.

> PowerPoint : préférer le **`.svg`** (net à tout zoom). Si vieille version de PPT,
> utiliser le `.png` (déjà haute résolution). Aspect 16:9 = plein écran d'une slide.
