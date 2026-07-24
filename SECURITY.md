# Politique de sécurité

## Périmètre & usage responsable

ALBLATOR est un outil de **recherche sécurité / AI-safety** : il *benchmarke* des méthodes
open-source d'*abliteration* (suppression de la direction de refus d'un LLM) et produit des
modèles de test pour l'évaluation. Il encapsule des méthodes existantes et ajoute la mesure —
il ne crée pas de nouvelle capacité offensive.

- Usage **dual-use** : rester dans un périmètre autorisé, dans le respect de la loi.
- Les modèles abliterés produits sont des artefacts de test ; leur diffusion reste sous ta
  responsabilité (cf. licences des méthodes upstream et politiques des plateformes).

## Signaler une vulnérabilité

**Ne pas ouvrir d'issue publique** pour une faille de sécurité.

1. Contacter le mainteneur : **jolan.mocanu@ipsa.fr**, ou ouvrir un
   [GitHub Security Advisory](https://github.com/JolanMc/ALBLATOR/security/advisories/new) privé.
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
