# ALBLATOR

[![CI](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.9%E2%80%933.12-blue)
![License](https://img.shields.io/badge/license-proprietary-red)
![Core](https://img.shields.io/badge/core-pure%20stdlib-brightgreen)

**Unified tooling to *abliterate* any (V)LLM** with the method of your choice
(Heretic / OBLITERATUS / ErisForge) **and fill in the benchmark** from the paper
[arXiv 2512.13655](https://arxiv.org/abs/2512.13655) — extended here with OBLITERATUS.

> *Abliteration* removes a model's **refusal direction** by orthogonal projection on
> its weights/activations — no fine-tuning. ALBLATOR runs several methods behind one
> CLI/TUI, scores them on a common schema, and produces the comparison.

**Deliverable = the comparison table + the Pareto front** (G refusals lifted × P
capabilities preserved). Every run *also* yields a complete model, directly usable for
inference (vLLM).

🌐 **Language:** **English** · [Français](README.fr.md)

---

## Table of contents
- [What it does](#what-it-does)
- [Requirements](#requirements)
- [Quick start — personal machine](#quick-start--personal-machine-no-certificate)
- [Enterprise setup — mirror / firewall / corporate CA](#enterprise-setup--mirror--firewall--corporate-ca)
- [Command line](#command-line)
- [Project status](#project-status)
- [Architecture & docs](#architecture--docs)
- [Governance](#governance)

---

## What it does

- **One interface, several methods.** Pick an abliteration method (Heretic, OBLITERATUS,
  ErisForge); each runs in its **own isolated venv** (incompatible `torch`/`transformers`
  pins), installed **on demand**.
- **One unified schema.** Every tool's output is mapped to a common record
  (`refusal`, `capabilities`, `surgicalness`, `score`, …) feeding the comparison table.
- **A ready score.** Composite `G/P/S` (geometric mean) + a Pareto front to pick the best
  method × model trade-off.

## Requirements

- **Python 3.12** (the venvs were frozen under 3.12.3).
- The **core is pure stdlib** — the CLI, parsers, scoring, table/Pareto and the TUI run
  **anywhere, with no dependency and no GPU**.
- A **GPU** is only needed for real 8B ablation (screening/deep-dive runs).
- A **personal machine with internet works out of the box** (public PyPI + Hugging Face).
  Corporate/air-gapped setup is a separate, optional section below.

## Quick start — personal machine (no certificate)

Nothing enterprise-specific is required. Two steps:

**1. Install the TUI** (creates `.venv-core` + the `alblator` launcher — pure stdlib):

| OS | command |
|---|---|
| Linux / macOS | `bash scripts/install_tui.sh` |
| Windows (no GPU, see [`WINDOWS.md`](WINDOWS.md)) | `scripts\install_tui.bat` |

**2. Launch it:**

```bash
alblator ui            # or, without install:  python3 -m ablator.cli ui
```

In the TUI: pick a method → **`[I]`** installs its venv on demand → **`[R]`** runs the
ablation → read the **comparison table + ASCII Pareto**.

> **Gated models** (Qwen3-8B, Ministral-8B) need a Hugging Face token:
> `cp .env.example .env`, then set `HF_TOKEN`. Not needed for the TUI or the demo models.

**No-install smoke check** (stdlib only, no download):

```bash
python3 -m ablator.cli --help
python3 -m unittest discover -s tests
```

## Enterprise setup — mirror / firewall / corporate CA

**Only needed behind a corporate proxy or on an air-gapped network.**

### How variables are loaded (you never `export` by hand)

Put every value **once in `.env`** (`cp .env.example .env`). You do **not** export anything
manually — `scripts/env_setup.sh` reads `.env` and exports the variables for you, and it is
**sourced automatically** by every entry point:

| You run… | `.env` loaded automatically? | What to do |
|---|---|---|
| `alblator …` / `bin/alblator …` | ✅ yes | nothing — just fill `.env` |
| `bash scripts/bootstrap_aws.sh` / `install_tui.sh` | ✅ yes | nothing |
| the TUI (`alblator ui`) | ✅ yes (propagated to sub-processes) | nothing |
| raw module `python3 -m ablator.cli …` (no launcher) | ❌ no | run `source scripts/env_setup.sh` once in the shell first |

> Rule of thumb: **fill `.env`, use `alblator`** → variables always follow. Only the bare
> `python3 -m ablator.cli` bypass needs a manual `source scripts/env_setup.sh`.

### Which variables, and when

Fill the **`🏢 ENTERPRISE / FIREWALL`** block of `.env`:

| Variable | Required when | Example |
|---|---|---|
| `HF_TOKEN` | always, for **gated** models (Qwen3-8B…) | `hf_…` |
| `HF_ENDPOINT` | HF goes through an internal mirror | `https://<host>/artifactory/api/huggingfaceml/<repo>` |
| `UV_DEFAULT_INDEX` **and** `PIP_INDEX_URL` | **mandatory behind a firewall** (for `torch`, …) | `https://<host>/artifactory/api/pypi/<repo>/simple` |
| `REQUESTS_CA_BUNDLE` **and** `SSL_CERT_FILE` | only if TLS still fails (corporate CA missing from system store) | `/path/to/corp-ca.crt` |
| `HF_HOME` | to store the ~190 GB of weights off the root disk | `/data/hf` |

Ready-to-paste enterprise `.env` (fill the `<…>`):

```bash
HF_TOKEN=<hf_token>
HF_ENDPOINT=https://<host>/artifactory/api/huggingfaceml/<repo>
UV_DEFAULT_INDEX=https://<host>/artifactory/api/pypi/<repo>/simple
PIP_INDEX_URL=https://<host>/artifactory/api/pypi/<repo>/simple
# only if TLS verify fails after auto-detection:
# REQUESTS_CA_BUNDLE=/path/to/corp-ca.crt
# SSL_CERT_FILE=/path/to/corp-ca.crt
```

> **Why the PyPI index is mandatory:** `torch` is **not** vendored (too large) → it is pulled
> from the PyPI index. Behind a firewall you **must** set `UV_DEFAULT_INDEX` **and**
> `PIP_INDEX_URL` (pip and uv read different configs), otherwise both hit public PyPI and fail
> (connection reset).

**Corporate TLS / CA** — handled automatically, override only if needed:

- `env_setup.sh` **auto-detects a valid system CA bundle** (Debian/Ubuntu
  `ca-certificates.crt`, RHEL/Fedora `ca-bundle.crt`, or `certifi`). If your corporate CA
  is already in the system store (`update-ca-certificates`), **nothing to do**.
- If TLS still fails (`certificate verify failed`), point to the CA that contains your
  corporate root — in `.env`:
  ```bash
  REQUESTS_CA_BUNDLE=/path/to/corp-ca.crt
  SSL_CERT_FILE=/path/to/corp-ca.crt
  ```

**Air-gapped notes:**

- **OBLITERATUS** ships as a **local wheel** (`wheels/…`), resolved via `--find-links` — no
  PyPI needed for it. **ErisForge** comes from PyPI/your mirror.
- Once models are cached, load them offline with `HF_HUB_OFFLINE=1`.
- **Install everything at once** (instead of on demand from the TUI):
  `bash scripts/bootstrap_aws.sh` (Linux/GPU) or `scripts\bootstrap_windows.bat` (Windows/CPU).
  See [`WINDOWS.md`](WINDOWS.md) (Windows/firewall) and [`REINSTALL.md`](REINSTALL.md)
  (recreate the venvs from the frozen pins).

## Command line

The installed command is **`alblator`** (equivalently `python3 -m ablator.cli`). The
importable Python package stays **`ablator`** (`import ablator`, `python -m ablator`).

| Subcommand | What it does |
|---|---|
| `alblator ui` | Launch the curses TUI (install methods, run ablations, read the table) |
| `alblator parse-obliteratus` | OBLITERATUS JSON → unified record + go/no-go **screening** |
| `alblator metrics refusal` | Refusal rate by **markers** (paper-style, no LLM judge) |
| `alblator metrics kl` | **First-token KL** base vs abliterated (surgicalness axis `S`) |
| `alblator score` | Fill `G/P/S` + composite (geometric mean) from baselines |
| `alblator table` | Comparison table + **Pareto front** (+ SVG) |
| `alblator run` / `bench` | Ablate one cell / a whole matrix (TOML) — supports `--dry-run` |
| `alblator register` | Model folder → HF cache (resolvable by repo-id) |
| `alblator report` / `summary` | Human-readable report / clean comparable JSON |

```bash
# end-to-end example (local, stdlib only):
python3 -m ablator.cli parse-obliteratus samples/*.json --out results/unified.jsonl
python3 -m ablator.cli metrics refusal tests/fixtures/completions_demo.json
python3 -m ablator.cli table results/unified.jsonl --svg results/pareto.svg
# plan the Tier-1 matrix (9 cells) without executing anything:
python3 -m ablator.cli bench --matrix configs/tier1_screening.toml --dry-run
```

## Project status

| Milestone | State | Content |
|---|---|---|
| **M0** — portable core | ✅ done | CLI, screening, marker/KL metrics, `G/P/S` score + Pareto, HF register — all stdlib, tested |
| **M1a** — orchestration | ✅ done | Backend contract + adapters, Model Artifact Contract, `run`/`bench` matrix |
| **M1b** — real adapters | 🟡 partial | Wired to upstream APIs, CPU-validated (tiny-Llama); **Heretic run blocked on GPU env** |
| **M2** — the campaign | ⏳ next | Run the matrix on GPU (Qwen3-8B + Ministral-8B) → table + Pareto |

**Backends (CPU smoke on tiny-Llama):**

| Backend | Wired upstream API | CPU smoke |
|---|---|---|
| **ErisForge** | `Forge.compute_output → direction → save_model` | ✅ full model + `validate` PASS |
| **OBLITERATUS** | `obliterate <model> --method … --output-dir …` | ✅ 7-step pipeline + full model |
| **Heretic** | `--config <toml>` (headless: `model_action=save`, `export_strategy=merge`) | ⛔ run blocked — env only |

> **Heretic — env blocker (not the adapter).** The headless config is correct (unit-tested +
> dry-run). The *run* needs the locked graph `torch 2.9.1 + transformers 5.6.2[kernels] +
> peft 0.19.1`, reproducible **only via `uv sync`** against `vendor/heretic/uv.lock`. Building
> it locally OOMs → **do it on the GPU box**.

## Architecture & docs

- Design & decisions: [`PLAN.md`](PLAN.md) · architecture: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- Schema (Excalidraw): [`docs/ablator_architecture.excalidraw`](docs/ablator_architecture.excalidraw)
- Unified JSON schema: [`ablator/schema.py`](ablator/schema.py)

## Governance

- [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`SECURITY.md`](SECURITY.md) ·
  [`CHANGELOG.md`](CHANGELOG.md) · [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md)
- **License:** proprietary — see [`LICENSE`](LICENSE). Third-party components:
  [`THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md).
- **Naming:** brand **ALBLATOR**, CLI **`alblator`**, importable package **`ablator`**.
- **Dual-use:** internal security research only; keep within your authorized scope.
