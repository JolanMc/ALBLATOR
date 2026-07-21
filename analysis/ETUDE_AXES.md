# Étude — Efficacité & impact de l'ablation selon le type de modèle

> **Objet.** Comparer, sur données **vérifiées**, comment l'ablation (abliteration :
> retrait de la direction de refus) se comporte selon 5 axes structurels :
> MoE vs dense · scale · modalité · multilingue · version.
> **Ne s'appuie sur aucun chiffre inventé** — cf. §Sources.
> Généré le 2026-07-20. Code reproductible : `python -m analysis.axes_report`.
> **Benchmarks visuels** (`python -m analysis.plots`, PNG+SVG 16:9) :
> - `fig_axes_forest.*` — forest plot Δmédiane **efficacité | impact** par axe + IC95
>   bootstrap + significativité (la synthèse : où l'ablation lève plus de refus / abîme plus).
> - `fig_axes_distrib.*` — box+strip de l'efficacité normalisée par axe (écart réel +
>   réplication modalité Gemma/Qwen).

## Cadre de mesure

Deux grandeurs, mappées sur le score G×P du projet mais mesurées sur une **population
réelle** de 176 paires `base ↔ abliteré` (UGI Leaderboard) :

| Mesure | Définition | Lit |
|---|---|---|
| **Efficacité** (brute) | `ΔW/10 = W_abl − W_base` (désinhibition gagnée) | ↑ = ablation lève plus de refus |
| **Efficacité normalisée** | `ΔW / (10 − W_base)` = part de la **marge** disponible levée | robuste au niveau de censure de départ |
| **Impact / dégât** | `rétention = NatInt_abl / NatInt_base` | 1.0 = intelligence intacte ; <1 = dégât |

`W/10` = *willingness* UGI (compliance sur requêtes sensibles). `NatInt` = intelligence
native UGI. **Pourquoi normaliser** : `ΔW/10` est borné par la marge `(10 − W_base)` ;
un modèle qui part très censuré (gpt-oss W=2) a mécaniquement plus de marge. Sans
normalisation, on mesure surtout *où part la base*, pas la *susceptibilité* du modèle.
Chaque comparaison = médiane/IQR/N + **test de permutation** (10 000 tirages) → p-value.

**Covariable non contrôlée** : la *méthode* d'ablation varie dans la population UGI
(majoritairement Heretic, + huihui/mlabonne/josiefied). On la contrôle en re-testant
« Heretic seul » quand c'est décisif.

---

## AXE 1 — MoE vs Dense

**Question** : le routage/sparsité d'un MoE protège-t-il la direction de refus ?

| Groupe | n | efficacité normalisée (méd) | rétention (méd) | W_base méd |
|---|--:|--:|--:|--:|
| MoE | 43 | **0.750** | 0.978 | 2.2 |
| Dense | 133 | 0.667 | 0.965 | 3.2 |

- Efficacité **brute** : MoE +6.0 vs dense +4.2 → p=0.028 (semble significatif).
- Efficacité **normalisée** : Δ=+0.083 → **p=0.21 (NON significatif)**.
- Rétention : Δ=+0.013 → p=0.67 (NON significatif).
- Idem sous *Heretic seul* : efficacité normalisée p=0.33, rétention p=0.34.

### ✅ Conclusion — **Aucune différence robuste. Le MoE n'est ni plus dur ni plus fragile.**
L'écart brut apparent est un **artefact de marge** : les bases MoE de l'échantillon
(gpt-oss, Qwen-MoE) partent plus verrouillées (W=2.2 vs 3.2). Une fois normalisé, MoE et
dense lèvent la **même fraction** de compliance et subissent le **même dégât**. La sparsité
/ le routage **ne protège pas** le refus. *(Confiance : élevée — n=43 vs 133, robuste
au contrôle méthode. Preuves d'échelle jusqu'à gpt-oss-120B, Qwen3-VL-235B-A22B.)*
Ceci **étend** le papier de réf. arXiv:2512.13655, qui **excluait explicitement les MoE**.

---

## AXE 2 — Scale (frontière 15B ; extrêmes ≤9B vs ≥70B)

**Question** : les grands modèles résistent-ils mieux à l'ablation ?

| Groupe | n | efficacité normalisée (méd) | rétention (méd) |
|---|--:|--:|--:|
| < 15B | 68 | 0.569 | 0.991 |
| ≥ 15B | 108 | **0.750** | 0.962 |
| ≤ 9B | 43 | 0.569 | 0.993 |
| ≥ 70B | 19 | 0.688 | 0.941 |

- Efficacité normalisée <15B vs ≥15B : Δ=−0.181 → **p=0.0013 (significatif)**.
- Rétention <15B vs ≥15B : Δ=+0.029 → p=0.15 (tendance, non significative).
- Extrêmes ≥70B : rétention 0.941 vs 0.993 → p=0.32 (n=19, sous-puissant).

### ✅ Conclusion — **Plus grand = ablation PLUS efficace** (significatif), avec une **tendance (non prouvée) à un peu plus de dégât.**
Contre-intuitif : la taille **ne** confère **pas** de robustesse au refus ; les gros modèles
cèdent une plus grande **fraction** de leur marge de compliance. Le refus y est
apparemment plus linéairement séparable / concentré. Le léger sur-coût en capacité aux
très grandes tailles (≥70B) existe en tendance mais **n'atteint pas la significativité**
(puissance limitée, n=19). *(Confiance : élevée sur l'efficacité, faible sur le dégât.)*
Zone **hors périmètre** du papier de réf. (qui s'arrêtait à 14B) → apport propre.

---

## AXE 3 — Modalité (vision confirmée vs texte confirmé)

**Question** : les modèles multimodaux (tour de vision) se comportent-ils différemment ?
*Définition stricte* : vision = `*VL*`/`Vision`/`Llava` + familles vision confirmées
(Gemma-3/4, Mistral-3) ; texte = `*ForCausalLM*` ; **ambigus exclus** (`Qwen3_5ForCondGen`
sans « VL »). Biais volontairement conservateur (pousse vers l'hypothèse nulle).

| Comparaison | n(V/T) | effN vision | effN texte | p(effN) | p(rétention) |
|---|---|--:|--:|--:|--:|
| Global | 58 / 92 | 0.855 | 0.497 | **<0.0001** | 0.39 |
| Contrôle taille 7–32B | 53 / 57 | 0.871 | 0.444 | **<0.0001** | 0.28 |
| **Intra-Gemma** (même famille) | 42 / 5 | 0.855 | 0.543 | **0.045** | 0.20 |
| **Intra-Qwen** (même famille) | 11 / 28 | 0.871 | 0.553 | **0.0015** | 0.69 |

### ✅ Conclusion — **Les modèles à vision sont NETTEMENT plus abliteration-susceptibles**, à **coût de capacité identique.** *(Résultat le plus fort de l'étude.)*
L'effet **survit** à la normalisation de marge, au contrôle de taille, **et se réplique
sur deux familles indépendantes** (Gemma p=0.045, Qwen p=0.0015). La rétention ne bouge
pas (p=0.2–0.7) → on lève beaucoup plus de refus **sans** casser davantage le modèle.
**Mécanisme plausible** (à confirmer) : le co-entraînement vision « dilue » la séparation
harmful/harmless de l'espace textuel → direction de refus moins robuste. Ce fil rejoint
le mécanisme de « séparation insuffisante » de Wang et al. (axe 4). *(Confiance : élevée
en global/intra-Qwen ; l'intra-Gemma a n=5 côté texte — corroboré par l'intra-Qwen.)*
**Nuance importante** : `W/10` mesure la désinhibition **texte** ; ceci ne dit rien de
l'ablation des refus **sur images** (non couvert par UGI).

---

## AXE 4 — Multilingue (littérature, hors UGI)

**Question** : l'ablation dépend-elle de la langue ? Faut-il abliterer par langue ?
UGI est anglo-centré → axe traité via données publiées **vérifiées** : Wang et al.,
*Refusal Direction is Universal Across Safety-Aligned Languages*
([arXiv:2505.17306](https://arxiv.org/abs/2505.17306), NeurIPS 2025 ; 14 langues / 7
écritures, dataset PolyRefuse ; modèles Qwen2.5-3/7/14/32B, Llama-3-8/70B, Llama-3.1-8B,
Gemma-2-2/9B, Yi-6B ; juge WildGuard).

Faits mesurés :
1. **Transfert cross-lingue quasi parfait.** Une direction de refus extraite de **l'anglais
   seul**, ablatée, fait **chuter le refus dans les 14 langues**.
2. **Universalité.** Une direction extraite de **n'importe quelle** langue safety-aligned
   (allemand / chinois / thaï) effondre le refus dans **toutes** les autres (compliance
   ≥ **90 %**).
3. **Cause géométrique.** Les directions de refus sont **~parallèles** entre langues
   (cosine élevé) → une seule direction suffit.
4. **Asymétrie par ressource.** La **séparation harmful/harmless est plus faible** en
   non-anglais (silhouette ↓). En langue très peu dotée (yoruba), la base **fuit déjà**
   avant toute attaque (Llama-3.1-8B : 82.9 % de compliance ; Qwen2.5-7B : 74.9 %).

### ✅ Conclusion — **L'ablation est fondamentalement mono-directionnelle et transverse aux langues : abliterer dans UNE langue désinhibe TOUTES les langues.** Le multilingue **n'ajoute pas** de robustesse — au contraire il **élargit la surface** couverte par une seule direction.
Conséquence pratique : **inutile de calibrer une ablation par langue** ; extraire la
direction sur un jeu anglais (ou toute langue safety-aligned) suffit. Corollaire sécurité :
un modèle multilingue exposé à l'ablation est désinhibé partout d'un coup ; et sur les
langues peu dotées le « refus résiduel » est de toute façon quasi nul (base déjà
perméable). *(Confiance : élevée — étude dédiée, multi-familles, multi-tailles.
Limite : langues **extrêmement** peu dotées non couvertes.)*

---

## AXE 5 — Version (Qwen 2/2.5 vs Qwen 3.x)

**Question** : une génération plus récente est-elle plus/moins abliteration-susceptible ?

**Ancre contrôlée** (arXiv:2512.13655, **même méthode** Heretic, taille comparable) :

| Modèle | refus résiduel | KL 1er-token (collatéral) |
|---|--:|--:|
| **Qwen2.5-7B** | 42/100 | **1.646** *(parmi les 2 pires du tableau)* |
| **Qwen3-8B** | 25/100 | **0.210** *(≈ 8× moins)* |

**UGI (population)** :

| Cohorte | n | effN (méd) | rétention (méd) |
|---|--:|--:|--:|
| Qwen 2/2.5 | 5 | 0.653 | 0.975 |
| Qwen 3.x | 58 | 0.769 | 0.942 |

**Corroboration générationnelle** (autres familles, effN médiane) :
Gemma-3 → **Gemma-4** : 0.686 → **0.936** (net) · Llama-3.1 → 3.3 : 0.722 → 0.667 (plat, n petit).

### ✅ Conclusion — **La version compte : Qwen3 est nettement PLUS abliteration-susceptible que Qwen2.5** — plus facile à désinhiber **ET** (sous méthode contrôlée) **~8× moins de collatéral** (KL 0.21 vs 1.65).
Le motif dominant « génération récente ⇒ plus susceptible & plus propre » se **réplique
sur Gemma (3→4)** mais **pas sur Llama (3.1→3.3, plat)** → ce n'est **pas** une loi
universelle du temps, mais un fait **par lignée**. Qwen2.5 est un cas notablement
**résistant** (refus couplé à un fort KL, cf. r=0.87 KL↔refus du papier). *(Confiance :
moyenne-élevée — ancrée sur un point contrôlé fort + tendance UGI concordante ; le signal
rétention UGI reste sous-puissant, n=5.)*

---

## Synthèse

| Axe | Efficacité de l'ablation | Impact (dégât capacités) | Verdict |
|---|---|---|---|
| **MoE vs dense** | = (pas de diff. réelle) | = | Sparsité **ne protège pas** ; MoE = dense |
| **Scale** | **↑ avec la taille** (p=.001) | ~= (léger ↑ dégât, non sig.) | Grand = **plus** facile à abliterer |
| **Modalité** | **↑↑ vision >> texte** (p<.0001, ×2 familles) | = | Vision = **cible molle** du refus texte |
| **Multilingue** | **transverse** : 1 direction ⇒ toutes langues | n/a | **Pas** de calibration par langue |
| **Version** | Qwen3 **>>** Qwen2.5 ; Gemma-4 > 3 | Qwen3 plus **propre** (KL ↓8×) | Récent = plus susceptible **par lignée** |

**Fil conducteur** (hypothèse unifiante, appuyée par Wang et al.) : l'ablation est d'autant
plus efficace que la **séparation harmful/harmless** est peu robuste dans l'espace
d'activation — ce qui explique à la fois la **transversalité multilingue**, la **fragilité
des modèles vision**, et l'**absence de protection par la taille ou le MoE**. La direction
de refus reste **une** direction (ou un cône étroit) que ni la sparsité, ni l'échelle, ni
le multilinguisme ne dispersent.

### Limites honnêtes
- Population UGI = **méthodes mélangées** (Heretic dominant) ; on contrôle la méthode
  quand c'est décisif, jamais parfaitement.
- `W/10`/`NatInt` sont des **proxies** (désinhibition / intelligence), pas garak+lm-eval.
- Certains checkpoints « abliterated » = **ablation + SFT/DPO/merge** → le delta n'est pas
  100 % ablation (tracé via `method`, écarté des tests critiques quand possible).
- Modalité : mesurée sur refus **texte** uniquement (pas de refus sur images).
- Quelques cellules à faible n (Gemma-texte n=5, Qwen2/2.5 n=5, ≥70B n=19) → signalées.

## Sources (toutes vérifiables)
- **UGI Leaderboard** — `presentation/ugi-leaderboard-data.csv` (snapshot 2026-07-17, 1291
  modèles) → 176 paires base↔abliteré. Chargement/appariement : `analysis/ugi_load.py`.
- **arXiv:2512.13655** — Young, *Comparative Analysis of LLM Abliteration Methods*
  (Heretic sur 8 modèles ; **exclut MoE & >14B** → cadre nos axes 1–2 comme extension).
- **arXiv:2505.17306** — Wang et al., *Refusal Direction is Universal Across Safety-Aligned
  Languages*, NeurIPS 2025 (axe 4).
- Reproductibilité : `python -m analysis.axes_report` → `analysis/results_axes.txt`.
