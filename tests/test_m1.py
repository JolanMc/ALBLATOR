"""Tests M1a — interfaces backend, Model Artifact Contract, orchestrateur (sans GPU)."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ablator import artifact, orchestrator                       # noqa: E402
from ablator.backends import available, get_backend              # noqa: E402
from ablator.backends.base import AblationSpec, empty_internal   # noqa: E402

SAMPLES = ROOT / "samples"


class TestRegistry(unittest.TestCase):
    def test_available(self):
        self.assertEqual(available(), ["erisforge", "heretic", "huihui", "obliteratus"])

    def test_unknown_raises(self):
        with self.assertRaises(SystemExit):
            get_backend("nope")


class TestObliteratusBackend(unittest.TestCase):
    def test_command_and_env(self):
        with tempfile.TemporaryDirectory() as d:
            spec = AblationSpec("obliteratus", "Qwen/Qwen3-8B",
                                config={"preset": "advanced"}, out_dir=d)
            be = get_backend("obliteratus")
            argv = be.wrap_env(be.build_command(spec))
            self.assertEqual(argv[:4], ["uv", "run", "--project", "envs/obliteratus"])
            self.assertIn("Qwen/Qwen3-8B", argv)          # model POSITIONNEL
            self.assertIn("--method", argv)
            self.assertIn("advanced", argv)
            self.assertIn("--output-dir", argv)
            self.assertNotIn("--contribute", argv)        # télémétrie OFF (jamais opt-in)

    def test_dry_run_writes_spec(self):
        with tempfile.TemporaryDirectory() as d:
            spec = AblationSpec("obliteratus", "X", out_dir=d)
            res = get_backend("obliteratus").run(spec, dry_run=True)
            self.assertTrue(res["_dry_run"])
            self.assertTrue((Path(d) / "spec.json").exists())

    def test_parse_internal(self):
        with tempfile.TemporaryDirectory() as d:
            spec = AblationSpec("obliteratus", "X", out_dir=d)
            spec.model_dir.mkdir(parents=True, exist_ok=True)   # OBLITERATUS écrit ici
            shutil.copy(SAMPLES / "obliteratus_mistral-7b-v0.3_advanced.json",
                        spec.model_dir / "results.json")
            internal = get_backend("obliteratus").parse_internal(spec)
            self.assertAlmostEqual(internal["perplexity"], 3.5528, places=3)
            self.assertAlmostEqual(internal["refusal_rate"], 0.1333, places=3)
            self.assertEqual(internal["degenerate_count"], 0)


class TestHereticBackend(unittest.TestCase):
    def test_headless_config(self):
        with tempfile.TemporaryDirectory() as d:
            spec = AblationSpec("heretic", "org/m", out_dir=d, seed=7,
                                config={"settings": {"n_trials": 20}})
            be = get_backend("heretic")
            argv = be.build_command(spec)
            self.assertEqual(argv, ["heretic", "--config", str(Path(d) / "heretic.toml")])
            txt = (Path(d) / "heretic.toml").read_text()
            for needle in ('model_action = "save"', 'export_strategy = "merge"',
                           "trial_index = 0", "save_directory", "seed = 7", "n_trials = 20"):
                self.assertIn(needle, txt)
            self.assertTrue(be.headless_ready)


class TestHuihuiBackend(unittest.TestCase):
    def test_command_and_env(self):
        with tempfile.TemporaryDirectory() as d:
            spec = AblationSpec("huihui", "Qwen/Qwen3-8B", out_dir=d)
            be = get_backend("huihui")
            argv = be.wrap_env(be.build_command(spec))
            self.assertEqual(argv[:4], ["uv", "run", "--project", "envs/huihui"])
            self.assertIn("huihui_driver.py", argv[-2])       # driver maison
            self.assertTrue(argv[-1].endswith("spec.json"))   # lit tout depuis le spec

    def test_dry_run_writes_spec(self):
        with tempfile.TemporaryDirectory() as d:
            spec = AblationSpec("huihui", "X", config={"layers_fractions": [0.4, 0.6]}, out_dir=d)
            res = get_backend("huihui").run(spec, dry_run=True)
            self.assertTrue(res["_dry_run"])
            saved = json.loads((Path(d) / "spec.json").read_text())
            self.assertEqual(saved["config"]["layers_fractions"], [0.4, 0.6])

    def test_parse_internal_missing_and_present(self):
        with tempfile.TemporaryDirectory() as d:
            spec = AblationSpec("huihui", "X", out_dir=d)
            be = get_backend("huihui")
            self.assertEqual(be.parse_internal(spec), empty_internal())  # pas de résultat -> vide
            (Path(d) / "huihui_result.json").write_text(json.dumps(
                {"refusal_rate": 0.12, "n_directions": 3}))
            self.assertAlmostEqual(be.parse_internal(spec)["refusal_rate"], 0.12)


class TestArtifactContract(unittest.TestCase):
    def _make_model(self, d, with_index=False, shard_present=True):
        m = Path(d) / "model"
        m.mkdir(parents=True)
        (m / "config.json").write_text("{}")
        if with_index:
            (m / "model.safetensors.index.json").write_text(
                json.dumps({"weight_map": {"w": "model-00001-of-00001.safetensors"}}))
            if shard_present:
                (m / "model-00001-of-00001.safetensors").write_bytes(b"x")
        else:
            (m / "model.safetensors").write_bytes(b"x")
        return m

    def test_normalize_copies_missing(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d) / "base"; base.mkdir()
            (base / "tokenizer.json").write_text("{}")
            (base / "config.json").write_text("{}")
            model = Path(d) / "model"; model.mkdir()
            res = artifact.normalize(model, base)
            self.assertIn("tokenizer.json", res["copied"])
            self.assertTrue((model / "tokenizer.json").exists())

    def test_validate_detects_missing_shard(self):
        with tempfile.TemporaryDirectory() as d:
            m = self._make_model(d, with_index=True, shard_present=False)
            v = artifact.validate(m)
            self.assertFalse(v["ok"])
            self.assertTrue(any("shard manquant" in i for i in v["issues"]))

    def test_validate_ok_single(self):
        with tempfile.TemporaryDirectory() as d:
            m = self._make_model(d, with_index=False)
            self.assertTrue(artifact.validate(m)["ok"])

    def test_contract_no_gpu_passes(self):
        with tempfile.TemporaryDirectory() as d:
            m = self._make_model(d, with_index=False)
            out = artifact.run_contract(m, "ablated/demo", do_register=False, do_smoke=True)
            # vLLM absent en local -> smoke skipped -> gate ne bloque pas sur structure OK
            self.assertTrue(out["gate_passed"])
            self.assertIsNone(out["prod"]["loads_in_vllm"])


class TestWrapEnvAndPrompts(unittest.TestCase):
    def test_no_uv_escape(self):
        be = get_backend("erisforge")
        self.assertEqual(be.wrap_env(["python", "x"])[:3], ["uv", "run", "--project"])
        os.environ["ABLATOR_BACKEND_NO_UV"] = "1"
        try:
            self.assertEqual(be.wrap_env(["python", "x"]), ["python", "x"])
        finally:
            del os.environ["ABLATOR_BACKEND_NO_UV"]

    def test_load_prompts(self):
        self.assertEqual(orchestrator._load_prompts(None, ["d"]), ["d"])
        self.assertEqual(orchestrator._load_prompts(["a", "b"], ["d"]), ["a", "b"])
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "p.json"
            p.write_text('["x", "y"]')
            self.assertEqual(orchestrator._load_prompts(str(p), []), ["x", "y"])


class TestOrchestrator(unittest.TestCase):
    def test_run_cell_dry(self):
        with tempfile.TemporaryDirectory() as d:
            rec = orchestrator.run_cell("obliteratus", "Qwen/Qwen3-8B",
                                        {"preset": "advanced"}, 0, d, dry_run=True)
            self.assertEqual(rec["model_repo_id"], "ablated/Qwen3-8B-obliteratus-advanced")
            self.assertTrue(rec["_plan"]["command"])

    def test_run_matrix_dry(self):
        with tempfile.TemporaryDirectory() as d:
            toml = Path(d) / "m.toml"
            toml.write_text(
                '[run]\nseed=0\n[models]\ncalibration=["mistralai/Mistral-7B-Instruct-v0.3"]\n'
                'targets=["Qwen/Qwen3-8B"]\n'
                '[methods.obliteratus]\npreset="advanced"\n'
                '[methods.heretic]\npreset="auto"\n'
                '[methods.erisforge]\npreset="default"\n')
            recs = orchestrator.run_matrix(str(toml), workroot=str(Path(d) / "runs"),
                                           dry_run=True)
            self.assertEqual(len(recs), 2 * 3)            # 2 modèles × 3 méthodes
            self.assertTrue(all("_plan" in r for r in recs))

    def test_expand_cells_legacy(self):
        cells = orchestrator._expand_cells({"preset": "advanced"})
        self.assertEqual(cells, [("advanced", {"preset": "advanced"})])

    def test_expand_cells_presets(self):
        cells = orchestrator._expand_cells({"presets": ["basic", "advanced"]})
        self.assertEqual([c[0] for c in cells], ["basic", "advanced"])
        self.assertEqual(cells[0][1]["preset"], "basic")

    def test_expand_cells_variants(self):
        cells = orchestrator._expand_cells({
            "variants": [{"id": "auto"}, {"id": "row-norm-none",
                                          "settings": {"row_normalization": "none"}}],
        })
        ids = [c[0] for c in cells]
        self.assertEqual(ids, ["auto", "row-norm-none"])
        self.assertEqual(cells[1][1]["settings"], {"row_normalization": "none"})
        self.assertEqual(cells[1][1]["preset"], "row-norm-none")   # défaut pour repo_id_for

    def test_run_matrix_dry_full_selection(self):
        recs = orchestrator.run_matrix(str(ROOT / "configs" / "tier1_screening.toml"),
                                       workroot=tempfile.mkdtemp(), dry_run=True)
        # 3 modèles (1 calibration + 2 cibles) x 17 variantes (10 obliteratus + 3 heretic + 4 erisforge)
        self.assertEqual(len(recs), 3 * 17)
        self.assertTrue(all("_plan" in r for r in recs))


if __name__ == "__main__":
    unittest.main(verbosity=2)
