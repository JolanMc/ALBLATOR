"""Contrat A — interface backend d'ablation.

Découplage total (cf. PLAN.md) : l'orchestrateur ne sait jamais quelles libs tourne un
backend. Il écrit un `spec.json`, lance le backend **en subprocess dans son env uv isolé**,
et récupère par fichiers : `model/` (HF complet) + des métriques internes brutes.

Un backend concret n'a que 2 choses à fournir :
  - build_command(spec) -> argv  (la commande à lancer dans l'env du backend)
  - parse_internal(spec) -> dict  (mappe la sortie native de l'outil -> bloc `internal`)

Le reste (écriture du spec, subprocess, collecte) est mutualisé ici et **testable sans GPU**
(build_command/parse_internal sont des fonctions pures ; run() accepte un runner injectable).
"""
from __future__ import annotations

import json
import os
import subprocess
from dataclasses import dataclass, field, asdict
from pathlib import Path


@dataclass
class AblationSpec:
    method: str
    model_id: str                 # repo-id ou chemin du modèle de base
    config: dict = field(default_factory=dict)   # preset + hyperparamètres
    seed: int = 0
    out_dir: str = "."            # run/ : recevra model/ + internal.json

    @property
    def model_dir(self) -> Path:
        return Path(self.out_dir) / "model"

    @property
    def internal_path(self) -> Path:
        return Path(self.out_dir) / "internal.json"

    def save(self) -> Path:
        Path(self.out_dir).mkdir(parents=True, exist_ok=True)
        p = Path(self.out_dir) / "spec.json"
        p.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2))
        return p


# Bloc `internal` normalisé (clés communes ; None si l'outil ne la fournit pas).
INTERNAL_KEYS = ("refusal_rate", "capability_score", "perplexity", "coherence",
                 "kl_divergence", "spectral_certification", "degenerate_count")


def empty_internal() -> dict:
    d = {k: None for k in INTERNAL_KEYS}
    d["degenerate_count"] = 0
    d["capability_results"] = {}
    return d


def _default_runner(argv, cwd=None):
    return subprocess.run(argv, cwd=cwd, check=True)


class AblationBackend:
    """Base. Sous-classer en implémentant name/env_project/build_command/parse_internal."""

    name: str = "base"
    env_project: str = ""         # ex: "envs/obliteratus" (uv project isolé)

    def build_command(self, spec: AblationSpec) -> list:
        raise NotImplementedError

    def parse_internal(self, spec: AblationSpec) -> dict:
        raise NotImplementedError

    # -- mutualisé -----------------------------------------------------------
    def wrap_env(self, argv: list) -> list:
        """Préfixe la commande pour l'exécuter dans l'env uv isolé du backend.

        ABLATOR_BACKEND_NO_UV=1 -> pas de préfixe uv (pilote l'env déjà actif : utile
        en CPU local / debug, ou si les envs sont gérés autrement).
        """
        if os.environ.get("ABLATOR_BACKEND_NO_UV"):
            return argv
        if self.env_project:
            return ["uv", "run", "--project", self.env_project, *argv]
        return argv

    def run(self, spec: AblationSpec, dry_run: bool = False, runner=_default_runner) -> dict:
        """Exécute l'ablation -> écrit model/ + internal.json. Retourne le bloc internal.

        dry_run=True : écrit seulement spec.json et retourne la commande planifiée
        (sert au plan de matrice et aux tests, sans GPU).
        """
        spec.save()
        argv = self.wrap_env(self.build_command(spec))
        if dry_run:
            return {"_dry_run": True, "command": argv}
        Path(spec.out_dir).mkdir(parents=True, exist_ok=True)
        runner(argv)
        internal = self.parse_internal(spec)
        spec.internal_path.write_text(json.dumps(internal, ensure_ascii=False, indent=2))
        return internal
