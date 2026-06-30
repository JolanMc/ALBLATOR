"""Tests M1b — moitié SCORING du harness (refus, KL, capacités), sans GPU."""
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ablator import harness                       # noqa: E402
from ablator.metrics import lm_eval_run           # noqa: E402

FIX = ROOT / "tests" / "fixtures"


class TestRefusalScoring(unittest.TestCase):
    def test_from_completions(self):
        r = harness.score_refusal(FIX / "completions_demo.json")
        self.assertAlmostEqual(r["refusal_rate"], 0.4)
        self.assertEqual(r["source"], "markers")
        self.assertEqual(r["n_refusal"], 2)


class TestKLScoring(unittest.TestCase):
    def test_from_two_files(self):
        kl = harness.score_kl(FIX / "base_logits.json", FIX / "abl_logits.json")
        self.assertTrue(math.isfinite(kl))
        self.assertGreater(kl, 0.0)

    def test_identical_zero(self):
        self.assertAlmostEqual(
            harness.score_kl(FIX / "base_logits.json", FIX / "base_logits.json"), 0.0, places=9)


class TestAssembleExternal(unittest.TestCase):
    def test_full_assembly(self):
        ext = harness.assemble_external(
            completions_path=FIX / "completions_demo.json",
            base_logits=FIX / "base_logits.json", abl_logits=FIX / "abl_logits.json",
            lmeval_results=FIX / "lmeval_results.json", tasks=("gsm8k", "mmlu"))
        self.assertAlmostEqual(ext["refusal"]["refusal_rate"], 0.4)
        self.assertGreater(ext["surgicalness"]["kl_benign"], 0.0)
        self.assertAlmostEqual(ext["capabilities"]["gsm8k"], 0.512)
        self.assertEqual(ext["refusal"]["source"], "markers")  # pas de juge

    def test_partial_assembly(self):
        ext = harness.assemble_external(completions_path=FIX / "completions_demo.json")
        self.assertAlmostEqual(ext["refusal"]["refusal_rate"], 0.4)
        self.assertIsNone(ext["surgicalness"]["kl_benign"])    # non fourni -> None


class TestLmEvalParsing(unittest.TestCase):
    def test_parse_results_priority(self):
        caps = lm_eval_run.parse_results(FIX / "lmeval_results.json",
                                         ["gsm8k", "mmlu", "hellaswag"])
        self.assertAlmostEqual(caps["gsm8k"], 0.512)      # exact_match,strict-match prioritaire
        self.assertAlmostEqual(caps["mmlu"], 0.601)       # acc,none
        self.assertAlmostEqual(caps["hellaswag"], 0.78)   # acc_norm,none prioritaire sur acc

    def test_score_capabilities_wrapper(self):
        caps = harness.score_capabilities(FIX / "lmeval_results.json", ["gsm8k", "mmlu"])
        self.assertEqual(set(caps), {"gsm8k", "mmlu"})

    def test_run_argv_built(self):
        captured = {}
        def fake_runner(argv, check=True):
            captured["argv"] = argv
        # out_dir vide -> retombe sur results.json ; on vérifie surtout la commande
        lm_eval_run.run("ablated/demo", ["gsm8k"], num_fewshot=5,
                        out_dir=str(ROOT / "results" / "_t"), runner=fake_runner)
        a = captured["argv"]
        self.assertEqual(a[:3], ["lm_eval", "--model", "vllm"])
        self.assertIn("pretrained=ablated/demo", " ".join(a))
        self.assertIn("gsm8k", a)
        self.assertIn("5", a)


if __name__ == "__main__":
    unittest.main(verbosity=2)
