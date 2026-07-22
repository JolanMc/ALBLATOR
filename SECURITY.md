# Politique de sécurité

## Périmètre & usage autorisé

ALBLATOR est un outil de **recherche sécurité interne** : il compare des méthodes
d'*abliteration* (suppression de la direction de refus d'un LLM) et produit des
modèles de test. Son usage est réservé à un cadre **dual-use autorisé**, en interne,
dans le respect de la loi et du périmètre défini par l'organisation.

- Ne pas exposer publiquement les modèles abliterés produits.
- Ne pas utiliser hors du périmètre d'évaluation/recherche autorisé.

## Signaler une vulnérabilité

**Ne pas ouvrir d'issue publique** pour une faille de sécurité.

1. Contacter le mainteneur : **jolan.mocanu@ipsa.fr** (ou le canal sécurité interne).
2. Fournir : version/commit, description, impact, étapes de reproduction.
3. Délai de première réponse visé : **5 jours ouvrés**.

## Bonnes pratiques dans ce repo

- Aucun secret (token HF, clé API) ne doit être commité. `.env` est ignoré ;
  seul `.env.example` est versionné.
- Le scan de secrets (`gitleaks`) et l'audit de dépendances (`pip-audit`) tournent
  en CI. Toute alerte bloque la fusion.
- Les poids de modèles (safetensors/bin) ne vivent jamais dans git.

## Versions supportées

Seule la dernière version taguée (`main`) reçoit des correctifs de sécurité.
