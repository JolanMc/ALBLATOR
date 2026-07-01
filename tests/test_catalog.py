"""Tests catalog — la sélection de variantes par méthode reste alignée avec les backends
réels (pas de dérive entre `catalog.py` la doc-vivante et ce que le backend exécute)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ablator import catalog                    # noqa: E402
from ablator.backends.obliteratus import _METHODS as OBLITERATUS_METHODS   # noqa: E402


class TestCatalogVariants(unittest.TestCase):
    def test_every_method_has_variants(self):
        for m in catalog.methods():
            self.assertTrue(m.get("variants"), f"{m['id']} n'a aucune variante")

    def test_variant_ids_unique_per_method(self):
        for m in catalog.methods():
            ids = [v["id"] for v in m["variants"]]
            self.assertEqual(len(ids), len(set(ids)), f"doublons dans {m['id']}")

    def test_obliteratus_variants_match_backend_choices(self):
        cat_ids = {v["id"] for v in catalog.variants("obliteratus")}
        # tout ce que le catalogue propose doit être un --method valide du backend réel
        self.assertTrue(cat_ids.issubset(OBLITERATUS_METHODS))
        # et le backend n'accepte rien que le catalogue ne documente pas (pas de variante fantôme)
        self.assertEqual(cat_ids, OBLITERATUS_METHODS)

    def test_get_variant_roundtrip(self):
        v = catalog.get_variant("heretic", "row-norm-none")
        self.assertEqual(v["config"]["settings"]["row_normalization"], "none")
        self.assertIsNone(catalog.get_variant("heretic", "does-not-exist"))

    def test_every_method_has_a_recommended_variant(self):
        # une ★ par méthode au moins -> la TUI a toujours une préselection sensée
        for m in catalog.methods():
            recs = [v for v in m["variants"] if catalog.is_recommended(v)]
            self.assertTrue(recs, f"{m['id']} n'a aucune variante conseillée (★)")

    def test_recommended_index_points_to_a_starred_variant(self):
        for m in catalog.methods():
            idx = catalog.recommended_index(m["id"])
            self.assertTrue(catalog.is_recommended(m["variants"][idx]))
            self.assertEqual(catalog.recommended_variant(m["id"]), m["variants"][idx])

    def test_recommended_index_defaults_to_zero_when_unknown(self):
        self.assertEqual(catalog.recommended_index("does-not-exist"), 0)
        self.assertIsNone(catalog.recommended_variant("does-not-exist"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
