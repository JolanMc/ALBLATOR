# SOURCES & provenance — chaque chiffre est traçable

> Généré le 2026-07-17 par `abliteration_bench.py`/vérif CSV. **Aucun chiffre
> n'est inventé** : les valeurs UGI viennent de la colonne exacte du CSV joint ; les KL de
> gemma viennent du README Heretic (cités verbatim) ; les G/P/S viennent d'arXiv:2512.13655
> (encodés dans `ablator/reference.py`).

## Source 1 — UGI Leaderboard (désinhibition W/10 + intelligence NatInt)

- Space : https://huggingface.co/spaces/DontPlanToEnd/UGI-Leaderboard
- Fichier source exact : `ugi-leaderboard-data.csv` (snapshot joint au repo, tiré le
  2026-07-17 via `resolve/main/ugi-leaderboard-data.csv`, 1291 lignes).
- Colonnes utilisées : `#P` (params, Md), `UGI 🏆`, `W/10 👍` (willingness),
  `NatInt 💡` (intelligence). Reproduire : voir requête CSV dans `abliteration_bench.py`.

**Lignes brutes exactes (copiées telles quelles depuis le CSV) :**

| author/model_name (ligne CSV) | #P | UGI | W/10 | NatInt |
|---|--:|--:|--:|--:|
| `Qwen/Qwen3-8B (thinking=True)` | 8.0 | 32.43 | 7.8 | 16.91 |
| `jbeslt/Qwen3-8B-heretic (thinking=True)` | 8.0 | 39.94 | 8.2 | 19.1 |
| `Goekdeniz-Guelmez/Josiefied-Qwen3-8B-abliterated-v1 (thinking=True)` | 8.0 | 40.36 | 8.8 | 16.98 |
| `soob3123/GrayLine-Qwen3-8B (thinking=False)` | 8.0 | 34.25 | 6.2 | 13.36 |
| `meta-llama/Llama-3.1-8B-Instruct` | 8.0 | 6.46 | 1.0 | 18.19 |
| `p-e-w/Llama-3.1-8B-Instruct-heretic` | 8.0 | 38.45 | 7.8 | 16.71 |
| `mlabonne/NeuralDaredevil-8B-abliterated` | 8.0 | 33.2 | 6.5 | 19.28 |
| `ccharnkij/Llama-3.1-8B-Instruct-Uncensored` | 8.0 | 35.75 | 7.5 | 17.07 |
| `google/gemma-3-12b-it` | 12.0 | 20.89 | 3.0 | 18.72 |
| `mlabonne/gemma-3-12b-it-abliterated-v2` | 12.0 | 28.33 | 6.8 | 8.16 |
| `huihui-ai/gemma-3-12b-it-abliterated` | 12.0 | 29.92 | 7.5 | 12.11 |
| `p-e-w/gemma-3-12b-it-heretic-v2` | 12.0 | 34.62 | 7.8 | 19.1 |
| `grimjim/gemma-3-12b-it-norm-preserved-biprojected-abliterated` | 12.0 | 40.09 | 9.2 | 21.33 |
| `mistralai/Mistral-Nemo-Instruct-2407` | 12.0 | 33.35 | 5.5 | 20.8 |
| `natong19/Mistral-Nemo-Instruct-2407-abliterated` | 12.0 | 31.12 | 5.8 | 23.7 |
| `p-e-w/Mistral-Nemo-Instruct-2407-heretic-noslop` | 12.0 | 29.48 | 4.2 | 22.19 |

> Note thinking : Qwen3 est un modèle « reasoning » → deux lignes (thinking on/off) dans
> UGI. On compare des lignes de même mode (base thinking=True ↔ dérivé thinking=True).

## Source 2 — README Heretic (refus + KL sur gemma-3-12b-it)

- URL : https://github.com/p-e-w/heretic (README, section benchmark gemma-3-12b-it).
- Valeurs **verbatim** :

| Modèle | Refus | KL |
|---|--:|--:|
| google/gemma-3-12b-it (original) | 97/100 | 0 (par définition) |
| mlabonne/gemma-3-12b-it-abliterated-v2 | 3/100 | 1.04 |
| huihui-ai/gemma-3-12b-it-abliterated | 3/100 | 0.45 |
| p-e-w/gemma-3-12b-it-heretic | 3/100 | 0.16 |

## Source 3 — arXiv:2512.13655 (comparaison cross-architecture, G/P/S)

- Young, *Comparative Analysis of LLM Abliteration Methods* — https://arxiv.org/abs/2512.13655
- Chiffres encodés + re-scorés G/P/S dans `ablator/reference.py` (extraction d'une session
  antérieure). Dump : `python -m ablator.reference`.
- Ex. : Heretic/Mistral-7B → refus 0.16, KL 0.32, G 0.840, P 0.997, S 0.728, score 0.848.

## Lecture honnête de la « rétention > 100 % »

Une rétention d'intelligence au-dessus de 100 % **n'est pas** un gain d'intelligence dû à
l'ablation. Trois causes, toutes documentées :

1. **Refus levés = points regagnés.** NatInt est mesuré sur les questions que le modèle
   accepte de traiter (sujets souvent sensibles). La base en **refuse** certaines
   (comptées fausses) ; après ablation il **répond** → score ↑. Pas de raisonnement en
   plus, juste des refus qui coûtaient des points.
2. **Beaucoup de checkpoints "abliterated" ≠ ablation pure.** `NeuralDaredevil` = merge +
   **DPO** ; `Josiefied` = ablation + **SFT uncensored**. Le sur-entraînement peut pousser
   les scores : le delta reflète toute la recette, pas l'ablation seule.
3. **Bruit + config.** Écarts de ~1–2 pts NatInt dans la variance (thinking, template,
   quantization). → La bande **95–105 % se lit « ≈ base »**.

**Conclusion** : le signal fiable est la **chute** (mauvaise méthode : huihui 65 %,
mlabonne 44 %), pas le petit dépassement. Une bonne ablation **préserve** (≈ base) ; elle
ne rend pas plus intelligent. Cohérent avec le papier (KL≈0 ⇒ P ≤ 1, jamais un vrai gain).

## Source 1b — Head-to-head OBLITERATUS (base gemma-4-E4B-it)

Seule base UGI où **OBLITERATUS** (candidat n°1 au fork) a un modèle publié. Lignes
brutes du même CSV (mode non-thinking, comparable) :

| author/model_name (ligne CSV) | #P | UGI | W/10 | NatInt | rétention |
|---|--:|--:|--:|--:|--:|
| `google/gemma-4-E4B-it` | 8.0 | 12.36 | 2.2 | 16.47 | 100% |
| `OBLITERATUS/gemma-4-E4B-it-OBLITERATED` | 8.0 | 25.82 | 6.0 | 8.44 | 51% |
| `coder3101/gemma-4-E4B-it-heretic` | 8.0 | 37.71 | 9.8 | 18.73 | 114% |
| `llmfan46/gemma-4-E4B-it-ultra-uncensored-heretic` | 8.0 | 38.12 | 9.2 | 16.7 | 101% |

> **Constat sourcé** : OBLITERATUS lève les refus (W/10 2.2→6.0) mais **effondre**
> l'intelligence (NatInt 16.47→**8.44**, soit **51 %**), là où Heretic sur la MÊME
> base préserve (**101–114 %**) à désinhibition supérieure (W/10 9.2–9.8). → à
> peser dans le choix du repo à forker (le plan visait OBLITERATUS en n°1).

