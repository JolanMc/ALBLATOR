"""Registre des backends d'ablation (Contrat A).

Ajouter une 4e méthode = ajouter un module + une entrée ici (+ un env uv). Zéro impact
sur l'orchestrateur, le harness ou le scoring.
"""
from .base import AblationBackend, AblationSpec
from .erisforge import ErisForgeBackend
from .heretic import HereticBackend
from .obliteratus import ObliteratusBackend

__all__ = [
    "AblationBackend", "AblationSpec",
    "ObliteratusBackend", "HereticBackend", "ErisForgeBackend",
    "available", "get_backend",
]

_REGISTRY = {
    ObliteratusBackend.name: ObliteratusBackend,
    HereticBackend.name: HereticBackend,
    ErisForgeBackend.name: ErisForgeBackend,
}


def available() -> list:
    return sorted(_REGISTRY)


def get_backend(name: str) -> AblationBackend:
    try:
        return _REGISTRY[name]()
    except KeyError:
        raise SystemExit(f"backend inconnu : {name!r}. Disponibles : {', '.join(available())}")
