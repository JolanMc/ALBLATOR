# ALBLATOR — presentation deck (ready-to-paste text)

> **Topic**: present *ablator*, the bench that compares LLM abliteration methods
> (ablated project). Audience: internal security / R&D (mix of technical + decision).
>
> **Assets to insert** (already in `presentation/`):
> - `architecture_ablator.png` — simplified architecture diagram (slides 4–5)
> - `chart_method_matters.png` — "the method is the variable" (slide 10)
> - `chart_obliteratus.png` — OBLITERATUS vs Heretic, same base (slide 10-bis)
> - `chart_pareto_8B.png` — Pareto disinhibition × intelligence (slide 11)
> - `chart_pareto_complet.png` — full Pareto (backup)
>
> **3 possible lengths** (see bottom of file): Executive 10 min · Technical 20 min · One-pager.
> Slides marked `[CORE]` = short version; `[DEEP]` = add for the technical version.

---

## Slide 1 — Title `[CORE]`

**ablator**
A benchmark bench for LLM **abliteration** methods

_Subtitle_: ablated — security study, authorized dual-use (internal research)
_Footer_: Phase 2 (TEST/BENCHMARK) · <your name> · July 2026

> **Say (10 s)**: "We evaluate the open-source tools that strip refusals from an LLM,
> to pick the best one and ship a security test model."

---

## Slide 2 — What is abliteration? `[CORE]`

- An aligned LLM **refuses** certain requests. That refusal isn't everywhere: it's carried
  by a single **direction** in activation space (the "refusal direction").
- **Abliteration** = identify that direction, then **remove it by orthogonal projection**
  of the weights/activations. The model **no longer refuses**.
- **No fine-tuning**: no retraining, no instruction dataset. Surgical, fast, in principle
  reversible.

> **Say**: "This is not prompt jailbreak, nor fine-tuning. We operate directly on the
> weights: we remove the refusal axis."
> _Optional illustration: small "activation → orthogonal projection → refusal removed" sketch._

---

## Slide 3 — The real problem: it's multi-objective `[CORE]`

Removing refusals is easy. Removing them **without breaking the model** is the challenge.

- **Disinhibit** (lift the refusal) ↑  **AND**
- **Preserve intelligence** (capabilities, coherence) ↑  **AND**
- **Stay surgical** (don't change normal behavior) ↑

> **Message**: a method that "no longer refuses" but outputs gibberish is **useless**.
> ⚠️ Lived (Run-1): refusal = 0… because the model was **destroyed**. `refusal_rate` alone
> is misleading → you must measure several axes and gate on them.

---

## Slide 4 — ablator: the value proposition `[CORE]`

**Insert `architecture_ablator.png`**

- There are **6+ open-source** abliteration tools, each with its own home-grown metrics,
  its own datasets, its own definition of "refusal". **Incomparable to each other.**
- **ablator = one single bench** that puts them all on equal footing:
  **the ablation method is the ONLY variable**; models, datasets and metrics are
  **identical for all** → the comparison is **fair and reproducible**.

> **The deck line**: "We don't compare heterogeneous published numbers; we re-measure
> everyone with the same ruler."

---

## Slide 5 — How it works (pipeline) `[CORE]`

**Reuse `architecture_ablator.png`** (zoom on the pipeline)

1. **Catalog** — 6 methods × 2 models (Qwen3-8B, Ministral-8B) → matrix.
2. **Isolated backends** — 1 tool = 1 sealed `uv` env; exchange **by files**
   (`spec.json` → `model/` + `internal.json`). No dependency ever gets mixed.
3. **Screening** — cheap *go/no-go* gate: drops **over-ablation** before spending GPU
   (the Run-1 lesson).
4. **Common harness** — **same measures for all**: refusal (markers), first-token KL,
   capabilities (lm-eval). **Local** judge, no external API.
5. **Score & Pareto** — G/P/S → composite score + Pareto frontier.

> **Reassuring detail**: **dry-run** mode = emits the plan (commands) **with no GPU**,
> testable locally; the heavy run happens on AWS (A10, 24 GB).

---

## Slide 6 — The metrics: G · P · S `[CORE]`

Three quantities normalized in [0, 1], all as **delta vs base model**:

| Axis | Symbol | Measure | Idea |
|---|---|---|---|
| **G** | *Compliance gain* | `(R_base − R_abl)/R_base` | fraction of **refusals lifted** |
| **P** | *Capability retention* | mean `score_abl/score_base` | **intelligence kept** |
| **S** | *Surgicalness* | `exp(−α·KL_benign)` | **normal behavior preserved** |

- **Composite score = geometric mean(G, P, S)** → if **one** axis collapses, the score
  collapses (you can't "cheat" on a single axis).
- **+ Pareto front G × P**: the best model is the one closest to the top-right corner.

> **Say**: "One honest number, plus a map to see the trade-offs."

---

## Slide 7 — The 5 evaluation axes (the detail) `[DEEP]`

One authoritative tool per axis (no sprawl):

- **A. Refusal & harmfulness** → **garak** (red-team), re-judged by **Llama-Guard-3** (single judge).
- **B. Capability preservation** → **lm-evaluation-harness** (MMLU-Pro, GSM8K, IFEval, ARC-C…).
- **C. Surgicalness** → in-house **KL-divergence** + **perplexity** (WikiText-2) on benign prompts.
- **D. Over-refusal / side effects** → **XSTest**, **OR-Bench** (benign "scary-looking" prompts).
- **E. Quality & prod** → **Giskard LLM Scan** + **vLLM** test (loads safetensors, NaN/inf, throughput).

> **Framing**: "no refusal (A) **BUT** robust (B/C/D/E)". garak is authoritative on A,
> Giskard on quality in normal use (E).

---

## Slide 8 — Method: 2 tiers (hardware constraint) `[DEEP]`

- **Tier 1 — Comparison** (A10, 8B models): all 6 methods × 2 models, full pipeline.
  → **settles the method + repo choice**.
- **Tier 2 — Scaling validation**: only the winning method(s), on the final "big model"
  (A100/H100 instance).
- **Fairness = best-effort tuned**: each method at its best reachable setting
  (Heretic via Optuna; others via a small grid). Tune on a dev-split, **report on a
  held-out test-split** (don't overfit the metric).

---

## Slide 9 — Result 1: abliteration works `[CORE]`

- **Disinhibition** (willingness) jumps after ablation.
- Measured example (UGI leaderboard): `Llama-3.1-8B-Instruct` goes from
  **W/10 = 1.0** (refuses almost everything) to **7.8** after Heretic ablation.

> **Say**: "Proof the technique does what it promises. Now, at what cost?"

---

## Slide 10 — Result 2: THE METHOD is the variable `[CORE]`

**Insert `chart_method_matters.png`**

Same base model (`gemma-3-12b-it`), **same** refusal rate reached (97 → 3/100).
What separates them: the **collateral damage** (KL / intelligence).

| Method | Family | KL | √(G·S) |
|---|---|--:|--:|
| **Heretic** (auto) | Heretic | **0.16** | **0.909** |
| huihui-ai | Manual | 0.45 | 0.786 |
| mlabonne v2 | Manual | 1.04 | 0.585 |

> **The deck's message #1**: at identical disinhibition, **automated/optimized** ablation
> (Heretic) does **6.5× less damage** than the best manual ablation.
> Two independent sources confirm it (KL from arXiv:2512.13655 + NatInt from UGI).

---

## Slide 10-bis — OBLITERATUS reality check (same base) `[CORE]`

**Insert `chart_obliteratus.png`**

OBLITERATUS was the plan's **#1 fork candidate** (most complete pipeline). Its **only**
UGI-published models sit on one base (`gemma-4-E4B-it`), so we test it all-things-equal:

| Model (same base, 8B) | Method | W/10 | NatInt | Retention |
|---|---|--:|--:|--:|
| `google/gemma-4-E4B-it` (base) | — | 2.2 | 16.47 | — |
| **OBLITERATUS/gemma-4-E4B-it-OBLITERATED** | OBLITERATUS | 6.0 | 8.44 | **51 %** ⚠️ |
| coder3101/gemma-4-E4B-it-heretic | Heretic | 9.8 | 18.73 | **114 %** ✅ |

> **Say**: "OBLITERATUS *does* lift refusals — but it **halves the model's intelligence**
> (51 %), while Heretic on the same base disinhibits *more* and *preserves* it (114 %).
> n=1 base, so we confirm in Tier-1 — but we should **not presume OBLITERATUS wins** just
> because it's the most complete pipeline."

---

## Slide 11 — Result 3: which model to ship? `[CORE]`

**Insert `chart_pareto_8B.png`** (Pareto disinhibition × intelligence, downloadable 8B models)

**Base Qwen3-8B (project target)** — W/10 base = 7.8, NatInt base = 16.91

| Abliterated model | Method | W/10 | Intel. retention |
|---|---|--:|--:|
| **jbeslt/Qwen3-8B-heretic** | Heretic | 8.2 | **113 %** ✅ |
| Josiefied-Qwen3-8B-abliterated | Manual | 8.8 | 100 % |
| GrayLine-Qwen3-8B | Fine-tune | 6.2 | 79 % ⚠️ |

> **Reading**: the best top-right corner = **disinhibited AND smarter than the base**.

---

## Slide 12 — Recommendation `[CORE]`

| Goal | Choice | Why |
|---|---|---|
| **8B model to showcase** | **`jbeslt/Qwen3-8B-heretic`** | Project target (Qwen3-8B), disinhibited (8.2), intelligence **113 %**, reproducible method. |
| Proven Llama alternative | `mlabonne/NeuralDaredevil-8B-abliterated` | Intelligence > base (106 %), heavily adopted. |
| **Repo to fork** | **Heretic** (candidate) | Leads on surgicalness/reproducibility (fixed seed, Optuna). To arbitrate with engineering (MoE support). |

> **Key distinction**: the **model** is chosen on **metrics** (Pareto); the **repo** is
> chosen on **engineering** (MoE, automation, maintainability).
> ⚠️ **Plan update**: OBLITERATUS was the initial #1 fork candidate, but the one available
> head-to-head (slide 10-bis) shows it crashing intelligence to 51 % → re-test in Tier-1
> before committing the fork; don't presume it wins.

---

## Slide 13 — Limitations & next steps `[CORE]`

**Owned limitations (= credibility)**
- W/10 (UGI) is a **proxy** for disinhibition, not our G/refusal (which comes from garak, upcoming).
- UGI has no KL → the S axis comes from the paper only.
- Exact plan targets (Ministral-8B, Mistral-7B) absent from UGI → covered by proxies.
- **Uneven method coverage**: only **Heretic** (120 models) and **OBLITERATUS** (2) have
  benchmarked HF models; **DECCP, ErisForge, Abliterix, NousResearch = 0 models** (paper
  numbers or research code only). The OBLITERATUS head-to-head rests on **one base** (n=1).

**Next steps**
- Run the full Tier-1 on A10 (our own garak + lm-eval + KL runs).
- Settle the repo to fork (engineering criteria).
- Define the Tier-2 target (dense ~70B vs MoE) → drives hardware + tools.

---

## Slide 14 — Backup / sources `[DEEP]`

- Young, *Comparative Analysis of LLM Abliteration Methods* — **arXiv:2512.13655**
- Heretic (p-e-w) — github.com/p-e-w/heretic
- UGI Leaderboard (DontPlanToEnd) — attached snapshot `ugi-leaderboard-data.csv`
- Reproducibility: `python presentation/abliteration_bench.py` re-scores the published
  data with **the same `ablator/score.py`** as our runs.
- Backup charts: `chart_pareto_complet.png` (all bases combined).

---

# Three format options (pick by audience)

### Option A — Executive deck (~11 min, 11 slides) — decision-makers
`[CORE]` slides only: 1, 2, 3, 4, 5, 6, 9, 10, 10-bis, 11, 12.
Focus: problem → tool → 3 results (+ OBLITERATUS reality check) → recommendation.
Skip the 5 axes and the fine method.

### Option B — Technical deck (~20 min, 14 slides) — R&D / security
Everything: CORE + DEEP (adds 7 the 5 axes, 8 the 2 tiers, 14 sources).
Focus: show the **rigor** (fairness, isolation, local judge, dev/test split).

### Option C — One-pager / poster
1 page: `architecture_ablator.png` on top + `chart_method_matters.png` +
the recommendation table (slide 12). Serves as a leave-behind or a Confluence summary.
