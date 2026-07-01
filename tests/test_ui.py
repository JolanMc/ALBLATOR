"""Tests UI/catalogue — TUI (fonctions de rendu pures) + catalogue, sans TTY."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ablator import catalog                       # noqa: E402
from ablator.ui import tui                        # noqa: E402


class TestCatalog(unittest.TestCase):
    def test_methods(self):
        self.assertEqual({m["id"] for m in catalog.methods()},
                         {"erisforge", "obliteratus", "heretic"})

    def test_models_and_getters(self):
        self.assertTrue(catalog.models(tier="cpu"))
        self.assertTrue(catalog.models(tier="gpu"))
        self.assertFalse(catalog.get_method("heretic")["cpu_ok"])
        self.assertIsNone(catalog.get_method("nope"))


class TestTuiRender(unittest.TestCase):
    RECS = [
        {"method": "erisforge", "method_preset": "fort",
         "external": {"refusal": {"refusal_rate": 0.1},
                      "surgicalness": {"kl_benign": 1.0}},
         "score": {"G": 0.8, "P": 0.9, "S": 0.37, "composite": 0.63}},
        {"method": "erisforge", "method_preset": "doux",
         "external": {"refusal": {"refusal_rate": 0.4},
                      "surgicalness": {"kl_benign": 0.2}},
         "score": {"G": 0.5, "P": 0.99, "S": 0.82, "composite": 0.74}},
    ]

    def test_table_has_header_and_rows(self):
        lines = tui.render_table(self.RECS)
        self.assertTrue(any("méthode" in ln for ln in lines))
        self.assertTrue(any("fort" in ln for ln in lines))
        self.assertTrue(any("★" in ln for ln in lines))       # au moins un non-dominé

    def test_table_empty(self):
        lines = tui.render_table([])
        self.assertTrue(any("aucun résultat" in ln.lower() for ln in lines))

    def test_ascii_pareto_shape(self):
        art = tui.ascii_pareto(self.RECS, width=20, height=6)
        self.assertTrue(any("P↑" in ln for ln in art))
        self.assertTrue(any("G→" in ln for ln in art))
        self.assertTrue(any(("★" in ln or "•" in ln) for ln in art))  # points tracés


if __name__ == "__main__":
    unittest.main(verbosity=2)
