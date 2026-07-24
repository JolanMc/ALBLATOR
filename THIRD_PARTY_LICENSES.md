# Third-party licenses

ALBLATOR is licensed under **Apache-2.0** (see [`LICENSE`](LICENSE) and
[`NOTICE`](NOTICE)). It **orchestrates** third-party abliteration methods: each
runs in its **own isolated virtual environment** and is invoked as a **separate
program** (subprocess). ALBLATOR does not incorporate their source into its own —
this is *mere aggregation*, not a derivative work.

## Abliteration methods (vendored and/or fetched)

| Project | Source | Role in ALBLATOR | License |
|---|---|---|---|
| **ErisForge** | github.com/Tsadoq/ErisForge | wheel `wheels/ErisForge-1.1.0-py3-none-any.whl` | **MIT** ✅ redistributable |
| **OBLITERATUS** | github.com/elder-plinius/OBLITERATUS | wheel `wheels/obliteratus-0.1.2-py3-none-any.whl` | **AGPL-3.0-or-later** ⚠️ copyleft |
| **Heretic** | github.com/p-e-w/heretic | **not vendored** — cloned/installed from upstream at install time | see upstream |

### ErisForge — MIT
Redistributed as an unmodified wheel under `wheels/`. MIT permits redistribution
provided the copyright and permission notice are preserved; attribution is given
in [`NOTICE`](NOTICE). Author: Matteo Villosio.

### OBLITERATUS — AGPL-3.0-or-later
Redistributed as an **unmodified wheel** under `wheels/` (a `py3-none-any` wheel
that contains the original Python source). The full license text is provided at
[`wheels/OBLITERATUS-LICENSE.txt`](wheels/OBLITERATUS-LICENSE.txt).

> **AGPL note.** The AGPL applies to OBLITERATUS itself. ALBLATOR invokes it as a
> **separate program** (subprocess, isolated venv) and is therefore *not* a
> derivative work of it; ALBLATOR stays Apache-2.0. If you **modify OBLITERATUS**
> or expose it over a network, the AGPL's obligations (including the network/§13
> source-offer clause) apply to *that* component. Organizations that prohibit AGPL
> can simply not install the OBLITERATUS backend (delete the wheel and skip that
> method); ErisForge and Heretic remain available.

### Heretic
Not redistributed here — pulled from its upstream repository at install time into
its own venv (`vendor/heretic`, git-ignored). Its license applies as published
upstream; verify it before redistributing anything you build from it.

## Evaluation dependencies (referenced, not vendored)

garak · lm-evaluation-harness · Llama-Guard-3 · Giskard · vLLM · transformers ·
torch — each under its own license (Apache-2.0 / MIT / etc.), resolved by the
per-backend virtual environments and never redistributed by this repository.
