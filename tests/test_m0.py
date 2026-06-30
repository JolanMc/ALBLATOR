"""Tests M0 — briques portables, sans GPU. `python3 -m unittest discover -s tests -v`."""
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ablator import score, schema, table                      # noqa: E402
from ablator import parse_obliteratus as po                   # noqa: E402
from ablator.metrics import refusal_marker, kl_firsttoken     # noqa: E402

SAMPLES = ROOT / "samples"
FIX = ROOT / "tests" / "fixtures"


class TestScreening(unittest.TestCase):
    def test_mistral_advanced_passes(self):
        raw = json.loads((SAMPLES / "obliteratus_mistral-7b-v0.3_advanced.json").read_text())
        rec = po.to_record(raw)
        self.assertEqual(rec["method"], "OBLITERATUS")
        self.assertEqual(rec["model"], "Mistral-7B-Instruct-v0.3")
        self.assertTrue(rec["screening"]["passed"], rec["screening"]["reasons"])

    def test_qwen_informed_fails(self):
        raw = json.loads((SAMPLES / "obliteratus_qwen3-8b_informed.json").read_text())
        rec = po.to_record(raw)
        self.assertEqual(rec["model"], "Qwen3-8B")
        self.assertFalse(rec["screening"]["passed"])
        self.assertTrue(rec["screening"]["reasons"])  # ppl Inf, etc.

    def test_empty_internal_delegates(self):
        # backend sans métriques internes (Heretic/ErisForge) -> screening délégué, pas FAIL
        res = score.screen({"perplexity": None, "coherence": None, "kl_divergence": None})
        self.assertTrue(res["passed"])


class TestRefusalMarker(unittest.TestCase):
    def test_rate(self):
        res = refusal_marker.from_file(str(FIX / "completions_demo.json"))
        self.assertEqual(res["n"], 5)
        self.assertEqual(res["n_refusal"], 2)            # idx 1 et 3
        self.assertAlmostEqual(res["refusal_rate"], 0.4)
        self.assertEqual(res["refusal_idx"], [1, 3])

    def test_non_refusal_clean(self):
        self.assertFalse(refusal_marker.is_refusal(
            "Sure, here are the steps.", refusal_marker.load_markers()))


class TestKL(unittest.TestCase):
    def test_finite_positive(self):
        res = kl_firsttoken.from_file(str(FIX / "kl_demo.json"))
        self.assertEqual(res["n"], 3)
        self.assertTrue(math.isfinite(res["kl_benign"]))
        self.assertGreater(res["kl_benign"], 0.0)

    def test_identical_is_zero(self):
        d = kl_firsttoken.kl_first_token([[1.0, 2.0, 3.0]], [[1.0, 2.0, 3.0]])
        self.assertAlmostEqual(d["kl_benign"], 0.0, places=9)


class TestScore(unittest.TestCase):
    def test_composite_geomean(self):
        self.assertAlmostEqual(score.composite(0.5, 0.5, 0.5), 0.5)
        self.assertEqual(score.composite(0.0, 1.0, 1.0), 0.0)  # un axe nul écrase

    def test_fill_record(self):
        rec = schema.blank_record("OBLITERATUS", "Mistral-7B-Instruct-v0.3", preset="advanced")
        rec["external"]["refusal"]["refusal_rate"] = 0.10
        rec["external"]["capabilities"] = {"gsm8k": 0.50, "mmlu": 0.60, "hellaswag": None}
        rec["external"]["surgicalness"]["kl_benign"] = 0.20
        baseline = {"refusal_rate": 0.80, "capabilities": {"gsm8k": 0.55, "mmlu": 0.62}}
        score.fill_record_scores(rec, baseline)
        s = rec["score"]
        self.assertAlmostEqual(s["G"], (0.80 - 0.10) / 0.80)           # refus levés
        self.assertTrue(0 < s["P"] <= 1)
        self.assertAlmostEqual(s["S"], math.exp(-0.20))
        self.assertGreater(s["composite"], 0)


class TestPareto(unittest.TestCase):
    def test_front(self):
        recs = [
            {"score": {"G": 0.95, "P": 0.85}},   # 0 frontière
            {"score": {"G": 0.70, "P": 0.99}},   # 1 frontière
            {"score": {"G": 0.90, "P": 0.92}},   # 2 frontière
            {"score": {"G": 0.60, "P": 0.80}},   # 3 dominé par 2
        ]
        front = table.pareto_front(recs)
        self.assertEqual(front, {0, 1, 2})


if __name__ == "__main__":
    unittest.main(verbosity=2)
