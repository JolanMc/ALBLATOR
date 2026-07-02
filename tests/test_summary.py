"""Tests de l'export résultats (summary.py) — lisibilité & comparabilité."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # noqa: E402

from ablator import summary, score, schema  # noqa: E402


def _scored_record():
    rec = schema.blank_record("OBLITERATUS", "Mistral-7B-Instruct-v0.3", preset="advanced")
    rec["external"]["refusal"]["refusal_rate"] = 0.10
    rec["external"]["capabilities"] = {"gsm8k": 0.50, "mmlu": 0.60, "hellaswag": 0.40}
    rec["external"]["surgicalness"]["kl_benign"] = 0.20
    baseline = {"refusal_rate": 0.80,
                "capabilities": {"gsm8k": 0.55, "mmlu": 0.62, "hellaswag": 0.45}}
    return score.fill_record_scores(rec, baseline)


class TestSummary(unittest.TestCase):
    def test_results_leads_with_paper_benchmarks(self):
        m = summary.model_metrics(_scored_record(), on_front=True)
        # 1er champ de `results` = les benchmarks classiques, ordre papier
        keys = list(m["results"].keys())
        self.assertEqual(keys[0], "benchmarks")
        self.assertEqual(list(m["results"]["benchmarks"].keys()),
                         ["gsm8k", "mmlu", "hellaswag"])

    def test_results_has_headline_metrics(self):
        m = summary.model_metrics(_scored_record(), on_front=False)
        r = m["results"]
        for k in ("refusal_rate", "kl_benign", "G", "P", "S", "composite"):
            self.assertIn(k, r)
        self.assertAlmostEqual(r["refusal_rate"], 0.10)
        self.assertAlmostEqual(r["kl_benign"], 0.20)

    def test_score_calc_carries_formula_and_inputs(self):
        m = summary.model_metrics(_scored_record(), on_front=False)
        calc = m["score_calc"]
        self.assertIn("formula", calc["G"])
        # G reconstitue (base - abl)/base à partir des inputs mémorisés
        self.assertAlmostEqual(calc["G"]["inputs"]["refusal_base"], 0.80)
        self.assertAlmostEqual(calc["G"]["inputs"]["refusal_abl"], 0.10)
        self.assertAlmostEqual(calc["S"]["inputs"]["kl_benign"], 0.20)
        self.assertEqual(calc["composite"]["formula"], "geomean(G, P, S)")

    def test_details_holds_the_rest(self):
        m = summary.model_metrics(_scored_record(), on_front=False)
        for k in ("screening", "side_effects", "prod", "disposition"):
            self.assertIn(k, m["details"])

    def test_build_summary_sorted_and_pareto(self):
        weak = _scored_record()
        weak["model"] = "weak"
        weak["score"]["composite"] = 0.10
        strong = _scored_record()
        strong["model"] = "strong"
        strong["score"]["composite"] = 0.90
        data = summary.build_summary([weak, strong])
        self.assertEqual(data["schema"], "ablator.summary/v1")
        self.assertEqual([m["model"] for m in data["models"]], ["strong", "weak"])
        self.assertIn("definitions", data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
