# Licences tierces

ALBLATOR intègre (vendor/) et/ou dépend de projets tiers, chacun sous sa propre
licence. Ce document en assure la traçabilité. **Vérifier la compatibilité de chaque
licence avec l'usage/redistribution avant tout partage élargi.**

## Méthodes d'abliteration évaluées / vendorées

| Projet | Source | Rôle | Licence (à vérifier) |
|---|---|---|---|
| OBLITERATUS | github.com/elder-plinius/OBLITERATUS | méthode + wheel `wheels/obliteratus-0.1.2` | ⚠️ à confirmer |
| ErisForge   | github.com/Tsadoq/ErisForge          | méthode + wheel `wheels/ErisForge-1.1.0` | ⚠️ à confirmer |
| Heretic     | github.com/p-e-w/heretic             | méthode (clone `vendor/heretic`, uv)     | ⚠️ à confirmer |

> Les wheels binaires (`wheels/*.whl`) sont versionnés pour l'install hors-ligne
> (firewall-friendly). Consigner leur empreinte SHA256 et leur licence d'origine.

## Dépendances d'évaluation (référencées, non vendorées)

garak · lm-evaluation-harness · Llama-Guard-3 · Giskard · vLLM · transformers · torch —
chacune sous sa licence propre (Apache-2.0 / MIT / etc.), résolue via les envs par backend.

## Action requise

- [ ] Renseigner la licence exacte de chaque méthode ci-dessus.
- [ ] Ajouter les empreintes SHA256 des wheels vendorés.
- [ ] Valider juridiquement la redistribution interne de chaque composant.
