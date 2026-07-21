# envs/ — environnements isolés par backend (uv)

Chaque méthode d'ablation a ses propres pins `torch`/`transformers` **incompatibles** entre
elles → un env `uv` par backend. L'orchestrateur les appelle en **subprocess** :
`uv run --project envs/<méthode> ...` (cf. `ablator/backends/*`).

## Mise en place (sur AWS/GPU)

```bash
# 1. installer uv si besoin :  curl -LsSf https://astral.sh/uv/install.sh | sh
# 2. synchroniser chaque env (crée envs/<m>/.venv + envs/<m>/uv.lock) :
uv sync --project envs/obliteratus
uv sync --project envs/heretic
uv sync --project envs/erisforge
```

## Reproductibilité
- **Pinner** chaque dépendance (sha git pour OBLITERATUS, `==x.y.z` pour heretic-llm/erisforge)
  d'après la version réellement testée, puis **commiter les `uv.lock`** (suivis par git ;
  seuls les `.venv/` sont ignorés).
- `method_version` dans chaque record = sha du backend → traçabilité run ↔ version d'outil.

## Smoke
```bash
alblator bench --matrix configs/tier1_screening.toml --dry-run   # vérifie les commandes
```
