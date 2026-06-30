"""Tests UI/catalogue — serveur stdlib sur port éphémère, sans GPU."""
import json
import sys
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ablator import catalog                 # noqa: E402
from ablator.ui.server import Handler       # noqa: E402


class TestCatalog(unittest.TestCase):
    def test_methods(self):
        self.assertEqual({m["id"] for m in catalog.methods()},
                         {"erisforge", "obliteratus", "heretic"})

    def test_models_and_getters(self):
        self.assertTrue(catalog.models(tier="cpu"))
        self.assertTrue(catalog.models(tier="gpu"))
        self.assertFalse(catalog.get_method("heretic")["cpu_ok"])
        self.assertIsNone(catalog.get_method("nope"))


class TestUIServer(unittest.TestCase):
    def setUp(self):
        Handler.results_path = "results/_does_not_exist.jsonl"   # API robuste si vide
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def tearDown(self):
        self.httpd.shutdown()

    def _get(self, path):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}") as r:
            return r.read()

    def test_index(self):
        self.assertIn(b"ALBLATOR", self._get("/"))

    def test_methods_api(self):
        self.assertEqual(len(json.loads(self._get("/api/methods"))), 3)

    def test_results_empty(self):
        self.assertEqual(json.loads(self._get("/api/results"))["rows"], [])

    def test_pareto_svg(self):
        self.assertIn(b"<svg", self._get("/api/pareto.svg"))

    def test_run_rejects_gpu(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/run", method="POST",
            data=json.dumps({"method": "heretic", "model": "x"}).encode(),
            headers={"Content-Type": "application/json"})
        try:
            urllib.request.urlopen(req)
            self.fail("devrait renvoyer 400")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 400)


if __name__ == "__main__":
    unittest.main(verbosity=2)
