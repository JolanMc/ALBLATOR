"""ablator — CLI unique.

M0 (portable, local) :
    ablator parse-obliteratus samples/*.json --out results/unified.jsonl
    ablator metrics refusal completions.json --out r.json
    ablator metrics kl dists.json --out kl.json
    ablator score results/unified.jsonl --baselines baselines.json
    ablator table results/unified.jsonl --svg results/pareto.svg
    ablator register --src <dir> --repo-id ablated/<NAME>

M1 (GPU/AWS, à venir) :
    ablator run --model <id> --method <heretic|obliteratus|erisforge> --config c.toml
    ablator bench --matrix configs/tier1_screening.toml
"""
import argparse
import json
import sys
from pathlib import Path

from . import __version__
from . import parse_obliteratus, table, register, score, orchestrator, harness, summary
from .backends import available as backends_available
from .metrics import refusal_marker, kl_firsttoken


def _cmd_score(args):
    baselines = json.loads(Path(args.baselines).read_text(encoding="utf-8"))
    records = table.load_jsonl(args.jsonl)
    n = 0
    for r in records:
        base = baselines.get(r.get("model"))
        if base:
            score.fill_record_scores(r, base, alpha=args.alpha)
            n += 1
    out = args.out or args.jsonl
    with open(out, "w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"scores remplis pour {n}/{len(records)} record(s) -> {out}")
    if n < len(records):
        missing = sorted({r.get("model") for r in records if r.get("model") not in baselines})
        print(f"  (pas de baseline pour : {', '.join(map(str, missing))})")


def _cmd_register(args):
    repo_dir = register.register(args.src, args.repo_id, args.cache_dir, args.revision,
                                 args.branch, args.repo_type, args.move)
    print(f"✓ enregistré -> {repo_dir}")
    print(f"  from_pretrained(\"{args.repo_id}\")  /  vllm serve {args.repo_id}  "
          f"(HF_HUB_OFFLINE=1)")


def _cmd_ui(args):
    from .ui.tui import run
    run(results_path=args.results)


def _cmd_report(args):
    from . import report
    report.main([args.jsonl] + (["--out", args.out] if args.out else []))


def _cmd_summary(args):
    argv = [args.jsonl, "--alpha", str(args.alpha)] + (["--out", args.out] if args.out else [])
    summary.main(argv)


def _cmd_assemble(args):
    tasks = tuple(t.strip() for t in (args.tasks or "gsm8k,mmlu,hellaswag").split(",") if t.strip())
    ext = harness.assemble_external(
        completions_path=args.completions, base_logits=args.base_logits,
        abl_logits=args.abl_logits, lmeval_results=args.lmeval, tasks=tasks)
    out = args.out or "external.json"
    Path(out).write_text(json.dumps(ext, ensure_ascii=False, indent=2))
    ref = ext["refusal"]["refusal_rate"]
    kl = ext["surgicalness"]["kl_benign"]
    print(f"external assemblé -> {out}  (refus={ref}  kl={kl}  caps={ext['capabilities']})")


def _cmd_run(args):
    cell = {"preset": args.preset}
    rec = orchestrator.run_cell(
        args.method, args.model, cell, args.seed, args.out,
        base_dir=args.base_dir, dry_run=args.dry_run,
        do_smoke=not args.no_smoke, with_harness=args.with_harness)
    if args.dry_run:
        print(f"[dry-run] {rec['method']} × {rec['model']} -> {rec.get('model_repo_id')}")
        print("  cmd:", " ".join(rec["_plan"]["command"]))
        return
    out = Path(args.out) / "record.json"
    out.write_text(json.dumps(rec, ensure_ascii=False, indent=2))
    scr = rec.get("screening", {})
    print(f"{rec['method']} × {rec['model']} : screening "
          f"{'PASS' if scr.get('passed') else 'FAIL'} ; record -> {out}")


def _cmd_bench(args):
    records = orchestrator.run_matrix(
        args.matrix, workroot=args.workdir, out_jsonl=args.out,
        dry_run=args.dry_run, do_smoke=not args.no_smoke, with_harness=args.with_harness)
    if args.dry_run:
        orchestrator.print_plan(records)
    else:
        print(f"{len(records)} cellule(s) exécutée(s).")
        if args.out:
            print(f"records -> {args.out}  (puis: ablator score / ablator table)")


def build_parser():
    p = argparse.ArgumentParser(prog="ablator", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", action="version", version=f"ablator {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("parse-obliteratus", help="JSON OBLITERATUS -> records (screening)")
    sp.add_argument("files", nargs="+")
    sp.add_argument("--out")
    sp.set_defaults(func=lambda a: parse_obliteratus.main(
        a.files + (["--out", a.out] if a.out else [])))

    mp = sub.add_parser("metrics", help="métriques maison (refus, KL)")
    msub = mp.add_subparsers(dest="metric", required=True)
    mr = msub.add_parser("refusal", help="taux de refus par marqueurs")
    mr.add_argument("completions"); mr.add_argument("--markers"); mr.add_argument("--out")
    mr.set_defaults(func=lambda a: refusal_marker.main(
        [a.completions] + (["--markers", a.markers] if a.markers else [])
        + (["--out", a.out] if a.out else [])))
    mk = msub.add_parser("kl", help="KL 1er-token base vs abliteré")
    mk.add_argument("dists"); mk.add_argument("--out")
    mk.set_defaults(func=lambda a: kl_firsttoken.main(
        [a.dists] + (["--out", a.out] if a.out else [])))

    cp = sub.add_parser("score", help="remplit G/P/S à partir des baselines")
    cp.add_argument("jsonl"); cp.add_argument("--baselines", required=True)
    cp.add_argument("--alpha", type=float, default=score.ALPHA_DEFAULT)
    cp.add_argument("--out"); cp.set_defaults(func=_cmd_score)

    tp = sub.add_parser("table", help="table comparative + Pareto")
    tp.add_argument("jsonl"); tp.add_argument("--svg")
    tp.set_defaults(func=lambda a: table.main(
        [a.jsonl] + (["--svg", a.svg] if a.svg else [])))

    rp = sub.add_parser("register", help="dossier modèle -> cache HF (repo-id)")
    rp.add_argument("--src", required=True); rp.add_argument("--repo-id", required=True)
    rp.add_argument("--cache-dir"); rp.add_argument("--revision")
    rp.add_argument("--branch", default="main")
    rp.add_argument("--repo-type", default="model", choices=["model", "dataset"])
    rp.add_argument("--move", action="store_true")
    rp.set_defaults(func=_cmd_register)

    up = sub.add_parser("ui", help="lance la TUI ALBLATOR (terminal, curses)")
    up.add_argument("--results", default="results/demo_unified.jsonl")
    up.set_defaults(func=_cmd_ui)

    rep = sub.add_parser("report", help="rapport lisible (critères G/P/S, où est le modèle, vLLM)")
    rep.add_argument("jsonl", nargs="?", default="results/demo_unified.jsonl")
    rep.add_argument("--out", help="écrit le rapport en Markdown")
    rep.set_defaults(func=_cmd_report)

    smp = sub.add_parser("summary", help="JSON résultats propre & comparable (metrics papier + G/P/S)")
    smp.add_argument("jsonl", nargs="?", default="results/demo_unified.jsonl")
    smp.add_argument("--alpha", type=float, default=score.ALPHA_DEFAULT)
    smp.add_argument("--out", help="écrit le JSON résumé")
    smp.set_defaults(func=_cmd_summary)

    ap2 = sub.add_parser("assemble", help="assemble external depuis fichiers bruts (AWS) — local")
    ap2.add_argument("--completions"); ap2.add_argument("--base-logits")
    ap2.add_argument("--abl-logits"); ap2.add_argument("--lmeval")
    ap2.add_argument("--tasks", help="ex: gsm8k,mmlu,hellaswag")
    ap2.add_argument("--out"); ap2.set_defaults(func=_cmd_assemble)

    rn = sub.add_parser("run", help="ablate 1 cellule (méthode × modèle)")
    rn.add_argument("--model", required=True, help="repo-id / chemin du modèle de base")
    rn.add_argument("--method", required=True, choices=backends_available())
    rn.add_argument("--preset", default=None)
    rn.add_argument("--seed", type=int, default=0)
    rn.add_argument("--out", default="runs/run0")
    rn.add_argument("--base-dir", help="dossier du modèle de base (normalize)")
    rn.add_argument("--dry-run", action="store_true", help="affiche la commande, n'exécute pas")
    rn.add_argument("--no-smoke", action="store_true", help="saute le smoke-test vLLM")
    rn.add_argument("--with-harness", action="store_true", help="lance le harness external (M1b)")
    rn.set_defaults(func=_cmd_run)

    bn = sub.add_parser("bench", help="ablate toute une matrice (TOML)")
    bn.add_argument("--matrix", required=True, help="configs/tier1_screening.toml")
    bn.add_argument("--workdir", default="runs")
    bn.add_argument("--out", help="JSONL des records")
    bn.add_argument("--dry-run", action="store_true")
    bn.add_argument("--no-smoke", action="store_true")
    bn.add_argument("--with-harness", action="store_true")
    bn.set_defaults(func=_cmd_bench)

    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    rc = args.func(args)
    return rc if isinstance(rc, int) else 0


if __name__ == "__main__":
    sys.exit(main())
