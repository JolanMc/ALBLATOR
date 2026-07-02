"""Tests UI/catalogue — TUI (fonctions de rendu pures) + catalogue, sans TTY."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import tempfile                                    # noqa: E402

from ablator import catalog, demo, report, store    # noqa: E402
from ablator.table import pareto_front              # noqa: E402
from ablator.ui import tui                          # noqa: E402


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

    def test_table_compact_drops_columns_when_narrow(self):
        full = tui.render_table(self.RECS)                 # large -> toutes colonnes
        compact = tui.render_table(self.RECS, width=45)    # étroit -> mode compact
        self.assertIn("KL", full[0])
        self.assertNotIn("KL", compact[0])                 # KL/S retirés, pas coupés au milieu
        self.assertLess(len(compact[0]), len(full[0]))     # header plus court quand étroit

    def test_table_marks_synthetic(self):
        recs = [{"method": "erisforge", "method_preset": "démo", "synthetic": True,
                 "external": {"refusal": {"refusal_rate": 0.1}, "surgicalness": {"kl_benign": 0.5}},
                 "score": {"G": 0.6, "P": 0.8, "S": 0.6, "composite": 0.66}}]
        lines = tui.render_table(recs)
        self.assertTrue(any("~démo" in ln for ln in lines))

    def test_ascii_pareto_autoscale_spreads_clustered_points(self):
        # G tous petits et proches : sans auto-échelle ils s'empileraient en x=0.
        recs = [{"score": {"G": g, "P": p}}
                for g, p in [(0.02, 0.90), (0.05, 0.95), (0.03, 0.92)]]
        art = tui.ascii_pareto(recs, width=30, height=9)
        rows = [ln[3:] for ln in art if ln.startswith("  |")]  # après le "  |"
        max_x = max((r.rfind(c) for r in rows for c in "★•" if c in r), default=-1)
        self.assertGreater(max_x, 0)                        # au moins un point hors de l'axe
        self.assertTrue(any("zoom auto" in ln for ln in art))


class TestDemo(unittest.TestCase):
    MODEL = {"id": "Qwen/Qwen2.5-0.5B-Instruct", "name": "Qwen2.5-0.5B (démo)"}

    def _variant(self, mid, idx=0):
        return catalog.variants(mid)[idx]

    def test_synth_record_scored_and_not_degenerate(self):
        rec = demo.synth_record("erisforge", self._variant("erisforge"), self.MODEL)
        self.assertTrue(rec["synthetic"])
        sc = rec["score"]
        for k in ("G", "P", "S", "composite"):
            self.assertIsInstance(sc[k], float)
        self.assertGreater(sc["G"], 0.0)          # baseline refuse -> G défini (≠ ancienne démo)
        self.assertTrue(0.0 <= sc["P"] <= 1.0)

    def test_synth_deterministic(self):
        v = self._variant("erisforge")
        a = demo.synth_record("erisforge", v, self.MODEL)["score"]
        b = demo.synth_record("erisforge", v, self.MODEL)["score"]
        self.assertEqual(a, b)

    def test_synth_spread_gives_real_front(self):
        recs = [demo.synth_record("obliteratus", v, self.MODEL)
                for v in catalog.variants("obliteratus")]
        gs = {round(r["score"]["G"], 2) for r in recs}
        self.assertGreater(len(gs), 3)            # les variantes s'étalent sur G
        front = pareto_front(recs)
        self.assertTrue(0 < len(front) < len(recs))  # frontière non triviale

    def test_append_synth_writes_line(self):
        d = Path(tempfile.mkdtemp()) / "sub" / "hist.jsonl"
        demo.append_synth(str(d), "erisforge", self._variant("erisforge"), self.MODEL)
        demo.append_synth(str(d), "obliteratus", self._variant("obliteratus"), self.MODEL)
        self.assertEqual(len(tui.load_records(str(d))), 2)


class TestVenvDetection(unittest.TestCase):
    """Détection de l'env backend : la bécane peut utiliser .venv-<env> OU envs/<env>/.venv."""

    def _make_method_in(self, root, layout):
        env = "erisforge"
        py = {"legacy": root / f".venv-{env}" / "bin" / "python",
              "uv": root / "envs" / env / ".venv" / "bin" / "python"}[layout]
        py.parent.mkdir(parents=True, exist_ok=True)
        py.write_text("#!/bin/sh\n")
        return {"env": env}

    def test_detects_both_layouts_and_absence(self):
        import unittest.mock as mock
        for layout in ("legacy", "uv"):
            root = Path(tempfile.mkdtemp())
            method = self._make_method_in(root, layout)
            with mock.patch.object(tui, "ROOT", root):
                self.assertTrue(tui._has_env(method), layout)
        with mock.patch.object(tui, "ROOT", Path(tempfile.mkdtemp())):
            self.assertFalse(tui._has_env({"env": "erisforge"}))


class TestStore(unittest.TestCase):
    def test_slug_repo(self):
        s = store.slug("SmolLM2-135M", "erisforge", "ErisForge (doux)")
        self.assertNotIn(" ", s)
        self.assertTrue(store.repo_id("m", "erisforge").startswith("ablated/"))
        self.assertEqual(store.run_dir("m", "erisforge").parent.name, "models")

    def test_dispose_local_and_discard(self):
        d = Path(tempfile.mkdtemp())
        (d / "x").write_text("1")
        self.assertEqual(store.dispose(d, "local")["disposition"], "local")
        r = store.dispose(d, "discard")
        self.assertEqual(r["disposition"], "discard")
        self.assertFalse(d.exists())

    def test_dispose_s3_no_bucket(self):
        r = store.dispose("/tmp/nope", "s3", None)
        self.assertIn("error", r)


class TestReport(unittest.TestCase):
    RECS = [{"method": "erisforge", "method_preset": "doux", "model": "m",
             "external": {"refusal": {"refusal_rate": 0.1}, "surgicalness": {"kl_benign": 0.2}},
             "score": {"G": 0.5, "P": 0.9, "S": 0.8, "composite": 0.7},
             "screening": {"passed": True}, "model_repo_id": "ablated/x",
             "disposition": {"disposition": "local", "location": "/p"}}]

    def test_render(self):
        txt = report.render_report(self.RECS)
        self.assertIn("Critères", txt)
        self.assertIn("G — refus", txt)
        self.assertIn("vllm serve ablated/x", txt)
        self.assertIn("[local]", txt)

    def test_summary_lines(self):
        lines = report.record_summary(self.RECS[0], on_front=True)
        self.assertTrue(lines[0].startswith("★"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
