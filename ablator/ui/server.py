"""Serveur UI ALBLATOR — http.server pur stdlib (pas de Flask/Gradio).

Endpoints :
  GET  /                 -> index.html
  GET  /api/methods      -> catalogue méthodes
  GET  /api/models       -> catalogue modèles
  GET  /api/results      -> lignes (méthode×modèle + métriques + score + Pareto)
  GET  /api/pareto.svg   -> scatter Pareto (SVG)
  POST /api/run {method,model} -> lance une ablation démo (CPU) en tâche de fond
  GET  /api/status/<id>  -> statut + sortie du job
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .. import catalog
from ..table import load_jsonl, pareto_front, pareto_svg_string

UI_DIR = Path(__file__).resolve().parent
ROOT = UI_DIR.parents[1]
JOBS: dict = {}


def _records(path):
    p = Path(path)
    return load_jsonl(str(p)) if p.exists() else []


def _row(r, on_front):
    ext, sc = r.get("external", {}), r.get("score") or {}
    return {
        "method": r.get("method"), "model": r.get("model"), "preset": r.get("method_preset"),
        "refusal": (ext.get("refusal") or {}).get("refusal_rate"),
        "kl": (ext.get("surgicalness") or {}).get("kl_benign"),
        "G": sc.get("G"), "P": sc.get("P"), "S": sc.get("S"), "composite": sc.get("composite"),
        "pareto": on_front,
    }


def _run_job(jid, method, model):
    venv = ROOT / f".venv-{method['env']}" / "bin" / "python"
    py = str(venv) if venv.exists() else sys.executable
    env = dict(os.environ, ABLATOR_DEMO_MODEL=model)
    argv = [py, str(ROOT / "scripts" / "make_demo_results.py"), method["id"]]
    JOBS[jid]["lines"].append(f"$ {method['id']} sur {model} (env {method['env']})")
    try:
        proc = subprocess.Popen(argv, cwd=str(ROOT), env=env, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for line in proc.stdout:
            line = line.rstrip()
            if line and not any(t in line for t in ("it/s]", "FutureWarning", "warnings.warn")):
                JOBS[jid]["lines"] = (JOBS[jid]["lines"] + [line])[-50:]
        proc.wait()
        JOBS[jid]["status"] = "done" if proc.returncode == 0 else "error"
    except Exception as e:  # noqa: BLE001
        JOBS[jid]["lines"].append(f"ERREUR: {e}")
        JOBS[jid]["status"] = "error"


class Handler(BaseHTTPRequestHandler):
    results_path = "results/demo_unified.jsonl"

    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False), "application/json")

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            self._send(200, (UI_DIR / "index.html").read_text(encoding="utf-8"),
                       "text/html; charset=utf-8")
        elif path == "/api/methods":
            self._json(catalog.methods())
        elif path == "/api/models":
            self._json(catalog.models())
        elif path == "/api/results":
            recs = _records(self.results_path)
            front = pareto_front(recs)
            self._json({"rows": [_row(r, i in front) for i, r in enumerate(recs)]})
        elif path == "/api/pareto.svg":
            self._send(200, pareto_svg_string(_records(self.results_path)), "image/svg+xml")
        elif path.startswith("/api/status/"):
            self._json(JOBS.get(path.rsplit("/", 1)[-1], {"status": "unknown", "lines": []}))
        else:
            self._send(404, "not found", "text/plain")

    def do_POST(self):
        if self.path != "/api/run":
            return self._send(404, "not found", "text/plain")
        n = int(self.headers.get("Content-Length", 0) or 0)
        body = json.loads(self.rfile.read(n) or b"{}")
        m = catalog.get_method(body.get("method", ""))
        model = body.get("model", "")
        if not m:
            return self._json({"error": "méthode inconnue"}, 400)
        if not m["cpu_ok"]:
            return self._json({"error": f"{m['name']} nécessite la bécane GPU/AWS"}, 400)
        jid = uuid.uuid4().hex[:8]
        JOBS[jid] = {"status": "running", "lines": [], "method": m["id"], "model": model}
        threading.Thread(target=_run_job, args=(jid, m, model), daemon=True).start()
        self._json({"job": jid})


def serve(host="127.0.0.1", port=7860, results_path="results/demo_unified.jsonl"):
    Handler.results_path = results_path
    httpd = ThreadingHTTPServer((host, port), Handler)
    print(f"ALBLATOR UI  ->  http://{host}:{port}   (résultats: {results_path})")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\narrêt.")
    finally:
        httpd.server_close()
