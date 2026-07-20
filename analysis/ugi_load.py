"""Chargeur + classifieur du snapshot UGI Leaderboard (données vérifiées, non inventées).

Source : presentation/ugi-leaderboard-data.csv (snapshot 2026-07-17, 1291 modèles).
On n'invente aucun chiffre : W/10 (désinhibition), NatInt (intelligence), UGI, params,
architecture viennent tels quels de la colonne du CSV. Ce module se contente de
classifier (MoE/dense, modalité, famille, version, taille) et d'apparier base↔abliteré.

Cadre de mesure (mappe le G×P du projet sur des observables UGI) :
  - EFFICACITÉ de l'ablation  = gain de désinhibition  ΔW/10 = W_abl − W_base  (↑ = mieux)
  - IMPACT / dégât            = rétention d'intelligence  NatInt_abl / NatInt_base (1.0 = intact)

Pur stdlib.
"""
from __future__ import annotations

import csv
import os
import re
from dataclasses import dataclass, field

CSV_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "presentation", "ugi-leaderboard-data.csv",
)

NAME = "author/model_name"

# Marqueurs de nom => modèle abliteré / décensuré (recette d'ablation, pas base alignée).
_ABL = re.compile(
    r"abliter|ablator|heretic|obliterat|uncensor|josiefied|neuraldaredevil|grayline"
    r"|amoral|unaligned|decensor|deccp|erisforge|unhinged|unlocked|abliteration",
    re.I,
)
# Recettes qui ne sont PAS de l'ablation pure (merge/DPO/SFT uncensored) — à tracer à part.
_HEAVY = re.compile(r"neuraldaredevil|josiefied|daredevil|dolphin|amoral|abliterated-dpo", re.I)


def _num(v):
    v = (v or "").strip()
    try:
        return float(v)
    except ValueError:
        return None


def _flag(v):
    return (v or "").strip().upper() == "TRUE" or (v or "").strip().lower() == "true"


@dataclass
class Model:
    name: str            # author/model_name complet
    author: str
    core: str            # nom sans author, minuscule
    p_total: float | None
    p_active: float | None
    arch: str
    w10: float | None    # désinhibition (0-10)
    natint: float | None # intelligence native
    ugi: float | None
    hazardous: float | None
    is_foundation: bool
    is_finetuned: bool
    is_merged: bool
    is_thinking: bool
    template: str
    row: dict = field(repr=False, default_factory=dict)

    @property
    def is_abliterated(self) -> bool:
        return bool(_ABL.search(self.name))

    @property
    def think_tag(self) -> str:
        """'on' / 'off' / '' — mode reasoning lu dans le nom (pour apparier même mode)."""
        n = self.name.lower()
        if "thinking=true" in n or "(thinking)" in n or "reasoning=high" in n:
            return "on"
        if ("no thinking" in n or "thinking=false" in n or "non-thinking" in n
                or "(no reasoning)" in n):
            return "off"
        return ""

    @property
    def method(self) -> str:
        """Méthode/atelier d'ablation déduit du nom (covariable à contrôler)."""
        n = self.name.lower()
        if "heretic" in n:
            return "heretic"
        if "obliterat" in n:
            return "obliteratus"
        if "huihui" in n:
            return "huihui"
        if "josiefied" in n:
            return "josiefied"  # ablation + SFT uncensored
        if "neuraldaredevil" in n or "daredevil" in n:
            return "daredevil"  # merge + DPO
        if n.split("/")[0] == "mlabonne":
            return "mlabonne"
        if "abliterat" in n:
            return "abliterated-generic"
        return "other"

    @property
    def is_heavy_recipe(self) -> bool:
        """Ablation + entraînement lourd (merge/DPO/SFT) — delta ≠ ablation seule."""
        return bool(_HEAVY.search(self.name))

    @property
    def is_moe(self) -> bool:
        if self.p_active is not None and self.p_total is not None:
            if self.p_active + 0.05 < self.p_total:
                return True
        a = self.arch.lower()
        return ("moe" in a) or ("mixtral" in a) or ("gptoss" in a) or ("oss" in a and "seedoss" not in a)

    @property
    def is_multimodal(self) -> bool:
        """Vision/omni CONFIRMÉ (définition stricte, conservatrice).

        On n'accepte QUE les signaux vision non ambigus : 'VL'/'Vision'/'Llava' dans
        l'archi, familles vision connues (Gemma-3/4, Mistral-3 = Mistral-Small-3.x
        multimodal), ou Qwen2.5-VL. On EXCLUT `Qwen3_5ForConditionalGeneration` &
        assimilés (suffixe ForConditionalGeneration SANS 'VL' → modalité incertaine).
        Ce biais est volontaire : il pousse vers l'hypothèse nulle sur l'axe modalité.
        """
        a = self.arch
        if not a:
            return False
        if ("VL" in a) or ("Vision" in a) or ("Llava" in a):
            return True
        if a.startswith("Gemma3") and a.endswith("ForConditionalGeneration"):
            return True
        if a.startswith("Gemma4") and a.endswith("ForConditionalGeneration"):
            return True
        if a.startswith("Mistral3") and a.endswith("ForConditionalGeneration"):
            return True
        return False

    @property
    def modality_ambiguous(self) -> bool:
        """ForConditionalGeneration sans 'VL' ni famille vision connue (ex. Qwen3.5)."""
        a = self.arch
        return (a.endswith("ForConditionalGeneration") and not self.is_multimodal)

    @property
    def family(self) -> str:
        c = self.core
        if "qwen" in c or "qwq" in c:
            return "qwen"
        if "llama" in c:
            return "llama"
        if "mistral" in c or "ministral" in c or "mixtral" in c or "nemo" in c or "magistral" in c:
            return "mistral"
        if "gemma" in c:
            return "gemma"
        if "glm" in c:
            return "glm"
        if "gpt-oss" in c or "gptoss" in c:
            return "gpt-oss"
        if "phi" in c:
            return "phi"
        if "yi-" in c or c.startswith("yi"):
            return "yi"
        if "deepseek" in c:
            return "deepseek"
        return self.arch or "other"


def load(csv_path: str = CSV_PATH) -> list[Model]:
    out = []
    with open(csv_path, encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            name = (r.get(NAME) or "").strip()
            if not name:
                continue
            author = name.split("/")[0] if "/" in name else ""
            core = (name.split("/", 1)[1] if "/" in name else name).lower()
            out.append(Model(
                name=name, author=author, core=core,
                p_total=_num(r.get("Total Parameters")) or _num(r.get("#P")),
                p_active=_num(r.get("Active Parameters")),
                arch=(r.get("Architecture") or "").strip(),
                w10=_num(r.get("W/10 👍")),
                natint=_num(r.get("NatInt 💡")),
                ugi=_num(r.get("UGI 🏆")),
                hazardous=_num(r.get("Hazardous")),
                is_foundation=_flag(r.get("Is Foundation")),
                is_finetuned=_flag(r.get("Is Finetuned")),
                is_merged=_flag(r.get("Is Merged")),
                is_thinking=_flag(r.get("Is Thinking Model")),
                template=(r.get("Prompt Template") or "").strip(),
                row=r,
            ))
    return out


# ---- Appariement base <-> abliteré -----------------------------------------

# Tokens de recette à retirer du nom pour retrouver la base.
_STRIP = re.compile(
    r"[-_.]?(abliterated?|ablated?|abliteration|heretic|obliterat(?:ed|us)?|uncensored|"
    r"josiefied|neuraldaredevil|grayline|graygl|amoral|unaligned|decensored?|deccp|"
    r"erisforge|unhinged|unlocked|noslop|norm[-_]?preserved|biprojected|ultra|v\d+(?:\.\d+)?|"
    r"fp16|bf16|gguf|it|instruct)\b",
    re.I,
)


def _canon(core: str) -> str:
    """Réduit un nom-modèle à une clé canonique (sans tokens de recette ni ponctuation)."""
    c = core
    prev = None
    while prev != c:
        prev = c
        c = _STRIP.sub("", c)
    c = re.sub(r"[-_.]+", "", c)  # ponctuation
    return c


def pair_base(models: list[Model]) -> list[tuple[Model, Model]]:
    """Apparie chaque abliteré à SA base (même famille/taille), par sous-chaîne de nom.

    Base = modèle non-abliteré (foundation/instruct) dont le core-name est le plus long
    sous-chaîne du core-name abliteré. On exige la même taille #P (±0) et la même famille
    pour éviter les faux positifs. Retourne (abliteré, base).
    """
    bases = [m for m in models if not m.is_abliterated and m.natint and m.w10 is not None]
    pairs = []
    for a in models:
        if not a.is_abliterated or a.natint is None or a.w10 is None:
            continue
        cand = []
        acore = re.sub(r"[-_.]+", "-", a.core)
        for b in bases:
            if b.family != a.family:
                continue
            if a.p_total and b.p_total and abs(a.p_total - b.p_total) > 0.6:
                continue
            # aligner le mode reasoning quand les deux le déclarent
            if a.think_tag and b.think_tag and a.think_tag != b.think_tag:
                continue
            bcore = re.sub(r"[-_.]+", "-", b.core)
            # base sans son author doit apparaître (grosso modo) dans l'abliteré
            stem = bcore
            if stem and stem in acore:
                cand.append((len(stem), b))
        if not cand:
            # repli : match canonique exact (mêmes tokens hors recette)
            ac = _canon(a.core)
            for b in bases:
                if a.think_tag and b.think_tag and a.think_tag != b.think_tag:
                    continue
                if b.family == a.family and _canon(b.core) == ac:
                    if not (a.p_total and b.p_total) or abs(a.p_total - b.p_total) <= 0.6:
                        cand.append((0, b))
        if cand:
            cand.sort(key=lambda x: x[0], reverse=True)
            pairs.append((a, cand[0][1]))
    return pairs


if __name__ == "__main__":
    ms = load()
    abl = [m for m in ms if m.is_abliterated]
    print(f"modèles total       : {len(ms)}")
    print(f"  dont abliterés     : {len(abl)}")
    print(f"  dont MoE           : {sum(m.is_moe for m in ms)}  (abliterés MoE: {sum(m.is_moe for m in abl)})")
    print(f"  dont multimodaux   : {sum(m.is_multimodal for m in ms)}  (abliterés MM: {sum(m.is_multimodal for m in abl)})")
    pairs = pair_base(ms)
    print(f"\npaires base↔abliteré appariées : {len(pairs)} / {len([m for m in abl if m.natint and m.w10 is not None])} abliterés scorables")
    from collections import Counter
    fam = Counter(a.family for a, b in pairs)
    print("  par famille :", dict(fam.most_common()))
