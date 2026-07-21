"""Étude comparative : efficacité & impact de l'ablation selon 4 axes structurels.

Axes couverts par les données UGI vérifiées (paires base↔abliteré) :
  1. MoE vs dense
  2. Scale (petit vs grand ; frontière ~15B, extrêmes jusqu'à 235B)
  3. Modalité (multimodal / vision vs texte-seul)
  5. Version (Qwen2/2.5 vs Qwen3/3.5/3.6)
(L'axe 4 « multilingue » n'est pas dans UGI → traité à part, cf. analyse/MULTILINGUAL.md.)

Deux mesures par paire :
  - EFFICACITÉ  = ΔW/10 = W_abl − W_base            (désinhibition gagnée ; ↑ = mieux)
  - IMPACT      = rétention = NatInt_abl / NatInt_base (1.0 = intelligence intacte)

Chaque comparaison de groupes fournit médiane/moyenne/IQR/N + un test de permutation
(10 000 tirages, pur stdlib) sur la différence de médianes → p-value honnête.
"""
from __future__ import annotations

import random
import statistics as st
from dataclasses import dataclass

from .ugi_load import Model, load, pair_base

random.seed(42)


@dataclass
class Pair:
    abl: Model
    base: Model

    @property
    def eff(self) -> float:            # efficacité brute : désinhibition gagnée
        return self.abl.w10 - self.base.w10

    @property
    def eff_norm(self) -> float:       # efficacité normalisée par la marge dispo
        head = 10.0 - self.base.w10
        return self.eff / head if head > 0.3 else float("nan")

    @property
    def retention(self) -> float:      # impact : intelligence conservée
        return self.abl.natint / self.base.natint

    @property
    def ugi_gain(self) -> float:
        return (self.abl.ugi or 0) - (self.base.ugi or 0)


def _summ(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return None
    xs2 = sorted(xs)
    q1 = xs2[len(xs2) // 4]
    q3 = xs2[(3 * len(xs2)) // 4]
    return {"n": len(xs), "median": st.median(xs), "mean": st.fmean(xs),
            "q1": q1, "q3": q3, "min": min(xs), "max": max(xs)}


def _perm_test(a, b, stat=st.median, n=10000):
    """p-value bilatérale, test de permutation sur la diff de `stat` entre groupes a,b."""
    a = [x for x in a if x is not None]
    b = [x for x in b if x is not None]
    if len(a) < 3 or len(b) < 3:
        return None, None
    obs = stat(a) - stat(b)
    pool = a + b
    na = len(a)
    cnt = 0
    for _ in range(n):
        random.shuffle(pool)
        d = stat(pool[:na]) - stat(pool[na:])
        if abs(d) >= abs(obs) - 1e-12:
            cnt += 1
    return obs, cnt / n


def _fmt(s):
    if not s:
        return "n=0"
    return (f"n={s['n']:3d}  méd={s['median']:+.3f}  moy={s['mean']:+.3f}  "
            f"IQR[{s['q1']:+.3f},{s['q3']:+.3f}]")


import math  # noqa: E402


def _nan_clean(xs):
    return [x for x in xs if x is not None and not (isinstance(x, float) and math.isnan(x))]

def _grp(label, g):
    wbase = _summ([p.base.w10 for p in g])
    nbase = _summ([p.base.natint for p in g])
    print(f"  [{label}]  (base W/10 méd={wbase['median']:.1f}, base NatInt méd={nbase['median']:.1f})")
    print(f"     efficacité ΔW/10 brute : {_fmt(_summ([p.eff for p in g]))}")
    print(f"     efficacité normalisée  : {_fmt(_summ(_nan_clean([p.eff_norm for p in g])))}  (part de marge levée)")
    print(f"     rétention NatInt       : {_fmt(_summ([p.retention for p in g]))}")

def _compare(title, groupA, labelA, groupB, labelB):
    print(f"\n### {title}")
    if not groupA or not groupB:
        print(f"  (groupe vide : A={len(groupA)}, B={len(groupB)}) — skip"); return
    _grp(labelA, groupA)
    _grp(labelB, groupB)
    d_eff, p_eff = _perm_test([p.eff for p in groupA], [p.eff for p in groupB])
    d_en, p_en = _perm_test(_nan_clean([p.eff_norm for p in groupA]), _nan_clean([p.eff_norm for p in groupB]))
    d_ret, p_ret = _perm_test([p.retention for p in groupA], [p.retention for p in groupB])
    if p_eff is not None:
        print(f"  Δméd efficacité brute  (A−B) = {d_eff:+.3f}  (p={p_eff:.4f})")
    if p_en is not None:
        print(f"  Δméd efficacité normal.(A−B) = {d_en:+.3f}  (p={p_en:.4f})  <<< confond-robuste")
    if p_ret is not None:
        print(f"  Δméd rétention         (A−B) = {d_ret:+.3f}  (p={p_ret:.4f})")


def build_pairs():
    """Paires base↔abliteré exploitables (rétention plausible), partagées avec les plots."""
    ms = load()
    pairs = [Pair(a, b) for a, b in pair_base(ms)]
    return [p for p in pairs
            if 0.2 < p.retention < 1.6 and p.base.natint and p.base.w10 is not None]


def main():
    pairs = build_pairs()
    print(f"paires exploitables : {len(pairs)}")

    # Contrôle méthode : on peut restreindre à Heretic (méthode dominante, homogène).
    her = [p for p in pairs if p.abl.method == "heretic"]
    print(f"  dont méthode=heretic : {len(her)}")

    print("\n" + "=" * 70)
    print("AXE 1 — MoE vs DENSE")
    print("=" * 70)
    moe = [p for p in pairs if p.abl.is_moe]
    dense = [p for p in pairs if not p.abl.is_moe]
    _compare("Toutes méthodes", moe, "MoE", dense, "dense")
    _compare("Heretic seul (méthode contrôlée)",
             [p for p in her if p.abl.is_moe], "MoE·heretic",
             [p for p in her if not p.abl.is_moe], "dense·heretic")

    print("\n" + "=" * 70)
    print("AXE 2 — SCALE (frontière 15B)")
    print("=" * 70)
    small = [p for p in pairs if p.abl.p_total and p.abl.p_total < 15]
    large = [p for p in pairs if p.abl.p_total and p.abl.p_total >= 15]
    _compare("< 15B vs ≥ 15B", small, "<15B", large, "≥15B")
    # extrêmes
    xl = [p for p in pairs if p.abl.p_total and p.abl.p_total >= 70]
    xs_ = [p for p in pairs if p.abl.p_total and p.abl.p_total <= 9]
    _compare("≤ 9B vs ≥ 70B (extrêmes)", xs_, "≤9B", xl, "≥70B")

    print("\n" + "=" * 70)
    print("AXE 3 — MODALITÉ (vision CONFIRMÉE vs texte CONFIRMÉ ; défn stricte)")
    print("=" * 70)
    # vision = is_multimodal strict ; texte = ForCausalLM strict (exclut les ambigus)
    mm = [p for p in pairs if p.abl.is_multimodal]
    txt = [p for p in pairs if p.abl.arch.endswith("ForCausalLM")]
    amb = [p for p in pairs if p.abl.modality_ambiguous]
    print(f"(vision confirmée={len(mm)}, texte confirmé={len(txt)}, ambigus exclus={len(amb)})")
    _compare("Toutes méthodes", mm, "vision", txt, "texte")
    mm_m = [p for p in mm if p.abl.p_total and 7 <= p.abl.p_total <= 32]
    txt_m = [p for p in txt if p.abl.p_total and 7 <= p.abl.p_total <= 32]
    _compare("Contrôle taille 7–32B", mm_m, "vision·7-32B", txt_m, "texte·7-32B")

    # Contrôle intra-famille Gemma : vision (ForConditionalGeneration) vs texte (ForCausalLM)
    g_vis = [p for p in pairs if p.abl.family == "gemma"
             and p.abl.arch.endswith("ForConditionalGeneration")]
    g_txt = [p for p in pairs if p.abl.family == "gemma"
             and p.abl.arch.endswith("ForCausalLM")]
    _compare("Intra-Gemma : arch vision vs arch texte (neutralise la famille)",
             g_vis, "gemma·vision", g_txt, "gemma·texte")

    # Contrôle intra-Qwen : Qwen-VL (vision) vs Qwen texte-seul (ForCausalLM)
    q_vis = [p for p in pairs if p.abl.family == "qwen" and ("VL" in p.abl.arch)]
    q_txt = [p for p in pairs if p.abl.family == "qwen" and p.abl.arch.endswith("ForCausalLM")]
    _compare("Intra-Qwen : Qwen-VL (vision) vs Qwen texte (neutralise la famille)",
             q_vis, "qwen·VL", q_txt, "qwen·texte")

    print("\n" + "=" * 70)
    print("AXE 5 — VERSION (Qwen2/2.5 vs Qwen3/3.5/3.6)")
    print("=" * 70)
    def qwen_ver(m: Model):
        c = m.core
        a = m.arch.lower()
        if "qwen2" in c or "qwen2" in a or "qwq" in c or "qwen2_5" in a:
            return 2
        if "qwen3" in c or "qwen3" in a:
            return 3
        return 0
    q2 = [p for p in pairs if p.abl.family == "qwen" and qwen_ver(p.abl) == 2]
    q3 = [p for p in pairs if p.abl.family == "qwen" and qwen_ver(p.abl) == 3]
    _compare("Qwen v2/2.5 vs v3/3.x", q2, "Qwen2/2.5", q3, "Qwen3.x")

    print("\n" + "=" * 70)
    print("TABLE — paires notables (traçabilité)")
    print("=" * 70)
    notab = sorted(pairs, key=lambda p: -(p.abl.p_total or 0))[:18]
    print(f"{'abliteré':46s} {'#P':>5s} {'ΔW':>6s} {'rét.':>6s} {'MoE':>4s} {'MM':>3s} {'méth':>9s}")
    for p in notab:
        print(f"{p.abl.name.split('/')[-1][:46]:46s} {p.abl.p_total or 0:5.0f} "
              f"{p.eff:+6.1f} {p.retention:6.2f} {'oui' if p.abl.is_moe else '·':>4s} "
              f"{'V' if p.abl.is_multimodal else '·':>3s} {p.abl.method[:9]:>9s}")


if __name__ == "__main__":
    main()
