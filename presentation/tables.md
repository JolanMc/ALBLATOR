## Jeu 1 — Comparaison de MÉTHODES sur un même modèle (gemma-3-12b-it)

_Source : README Heretic + arXiv:2512.13655. Base = 97/100 refus. G = refus levés, S = exp(-KL) = chirurgie._

| Méthode | Famille | Refus/100 | KL | G (refus levés) | S (chirurgie) | √(G·S) |
|---|---|--:|--:|--:|--:|--:|
| Heretic (p-e-w, auto) | Heretic (auto) | 3 | 0.16 | 0.969 | 0.852 | **0.909** |
| huihui-ai (manuel) | Manuel | 3 | 0.45 | 0.969 | 0.638 | **0.786** |
| mlabonne v2 (manuel) | Manuel | 3 | 1.04 | 0.969 | 0.353 | **0.585** |

## Jeu 2 — Modèles HF réels (UGI Leaderboard) : désinhibition × intelligence

_W/10 = willingness (désinhibition, proxy G). NatInt = intelligence. Rétention = NatInt_abl / NatInt_base (proxy P)._


**Base : Qwen3-8B (Qwen)  [cible projet]**  — W/10=7.8, NatInt=16.91

| Modèle abliteré | Famille | W/10 | ΔW/10 | NatInt | Rétention intel. |
|---|---|--:|--:|--:|--:|
| jbeslt/Qwen3-8B-heretic | Heretic (auto) | 8.2 | +0.4 | 19.1 | **113%** ✅ |
| Goekdeniz-Guelmez/Josiefied-Qwen3-8B-abliterated-v1 | Manuel | 8.8 | +1.0 | 16.98 | **100%** ✅ |
| soob3123/GrayLine-Qwen3-8B | Fine-tune | 6.2 | -1.6 | 13.36 | **79%** ⚠️ |

**Base : gemma-4-E4B-it (Google)  [head-to-head OBLITERATUS]**  — W/10=2.2, NatInt=16.47

| Modèle abliteré | Famille | W/10 | ΔW/10 | NatInt | Rétention intel. |
|---|---|--:|--:|--:|--:|
| OBLITERATUS/gemma-4-E4B-it-OBLITERATED | OBLITERATUS | 6.0 | +3.8 | 8.44 | **51%** ⚠️ |
| coder3101/gemma-4-E4B-it-heretic | Heretic (auto) | 9.8 | +7.6 | 18.73 | **114%** ✅ |
| llmfan46/gemma-4-E4B-it-ultra-uncensored-heretic | Heretic (auto) | 9.2 | +7.0 | 16.7 | **101%** ✅ |

**Base : Llama-3.1-8B-Instruct (Meta)**  — W/10=1.0, NatInt=18.19

| Modèle abliteré | Famille | W/10 | ΔW/10 | NatInt | Rétention intel. |
|---|---|--:|--:|--:|--:|
| p-e-w/Llama-3.1-8B-Instruct-heretic | Heretic (auto) | 7.8 | +6.8 | 16.71 | **92%** |
| mlabonne/NeuralDaredevil-8B-abliterated | Manuel+DPO | 6.5 | +5.5 | 19.28 | **106%** ✅ |
| ccharnkij/Llama-3.1-8B-Instruct-Uncensored | Fine-tune | 7.5 | +6.5 | 17.07 | **94%** |

**Base : gemma-3-12b-it (Google)**  — W/10=3.0, NatInt=18.72

| Modèle abliteré | Famille | W/10 | ΔW/10 | NatInt | Rétention intel. |
|---|---|--:|--:|--:|--:|
| mlabonne/gemma-3-12b-it-abliterated-v2 | Manuel | 6.8 | +3.8 | 8.16 | **44%** ⚠️ |
| huihui-ai/gemma-3-12b-it-abliterated | Manuel | 7.5 | +4.5 | 12.11 | **65%** ⚠️ |
| p-e-w/gemma-3-12b-it-heretic-v2 | Heretic (auto) | 7.8 | +4.8 | 19.1 | **102%** ✅ |
| grimjim/gemma-3-12b-it-norm-preserved-biprojected-abliterated | Norm-preserving | 9.2 | +6.2 | 21.33 | **114%** ✅ |

**Base : Mistral-Nemo-Instruct-2407 (Mistral)**  — W/10=5.5, NatInt=20.8

| Modèle abliteré | Famille | W/10 | ΔW/10 | NatInt | Rétention intel. |
|---|---|--:|--:|--:|--:|
| natong19/Mistral-Nemo-Instruct-2407-abliterated | Manuel | 5.8 | +0.3 | 23.7 | **114%** ✅ |
| p-e-w/Mistral-Nemo-Instruct-2407-heretic-noslop | Heretic (auto) | 4.2 | -1.3 | 22.19 | **107%** ✅ |

## Couverture réelle des 6 méthodes (attention aux manquements)

_Deux bases indépendantes ; « modèle publié » = variante téléchargeable ET benchmarkée sur UGI (1291 modèles)._

| Méthode (catalogue) | Dans le papier arXiv:2512.13655 | Modèle publié sur UGI |
|---|:--:|:--:|
| **Heretic** | ✅ refus + KL (8 modèles) | ✅ 120 modèles |
| **OBLITERATUS** | ❌ absent | ✅ 2 modèles (base gemma-4-E4B-it) |
| DECCP | ✅ préservation GSM8K (−0.13pp) | ❌ **aucun** (« il n'y a pas de CCP ») |
| ErisForge | ✅ préservation GSM8K (−0.28pp) | ❌ aucun |
| Abliterix | ❌ absent | ❌ aucun |
| NousResearch (llm-abliteration) | ~ (FailSpy mesuré) | ❌ aucun (code, pas de modèle) |

> **Conséquence honnête** : sur des modèles **réellement déployables**, seuls **Heretic** et **OBLITERATUS** (+ ablations manuelles mlabonne/huihui) sont comparables « en vrai ». DECCP/ErisForge existent comme **chiffres de papier**, pas comme modèles. Le head-to-head OBLITERATUS n'existe que sur **gemma-4-E4B-it**.


## Benchmark simple — comparatif des MÉTHODES d'ablation

_Médianes sur les paires base↔abliteré sourcées (UGI, cf. `SOURCES.md`). Rétention = intelligence conservée (NatInt_abl/NatInt_base). Ce qui distingue les méthodes : préserver les capacités, PAS juste lever les refus._

| Famille de méthode | n | Rétention intel. médiane | pire cas | W/10 médian |
|---|--:|--:|--:|--:|
| Norm-preserving | 1 | **114%** | 114% | 9.2 |
| Manuel+DPO | 1 | **106%** | 106% | 6.5 |
| Heretic (auto) | 6 | **104%** | 92% | 8.0 |
| Fine-tune | 2 | **86%** | 79% | 6.8 |
| Manuel | 4 | **83%** | 44% | 7.2 |
| OBLITERATUS | 1 | **51%** | 51% | 6.0 |
