#!/usr/bin/env python3
"""Convertit un dossier plat de modèle abliteré en entrée de cache HF (repo-id résoluble).

Beaucoup d'outils (vLLM, garak, lm-eval, jorak) résolvent un modèle **par repo-id via le
cache HF**, pas par chemin. Le cache attend :

    <cache>/models--ORG--NAME/
        blobs/<sha256>
        snapshots/<commit>/<file> -> ../../blobs/<sha256>   # symlinks
        refs/main = <commit>

Hardlink par défaut (0 octet en plus si même FS), sinon copie ; --move pour déplacer.
Étape finale du "Model Artifact Contract". Pur stdlib.

    python -m ablator.register --src <dossier> --repo-id ablated/Qwen3-8B-obliteratus-advanced
"""
import argparse
import hashlib
import os
import secrets
import shutil
import sys
from pathlib import Path

SKIP = {".git", ".cache", ".huggingface"}


def cache_root(explicit):
    if explicit:
        return Path(explicit).expanduser()
    if os.environ.get("HF_HUB_CACHE"):
        return Path(os.environ["HF_HUB_CACHE"]).expanduser()
    if os.environ.get("HF_HOME"):
        return Path(os.environ["HF_HOME"]).expanduser() / "hub"
    return Path.home() / ".cache" / "huggingface" / "hub"


def sha256(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(chunk), b""):
            h.update(blk)
    return h.hexdigest()


def materialize_blob(src: Path, blob: Path, move: bool) -> None:
    if blob.exists():
        if move:
            src.unlink()
        return
    blob.parent.mkdir(parents=True, exist_ok=True)
    if move:
        shutil.move(str(src), str(blob))
        return
    try:
        os.link(src, blob)            # hardlink
    except OSError:
        shutil.copy2(src, blob)       # cross-device -> copie


def iter_files(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        for name in filenames:
            yield Path(dirpath) / name


def register(src, repo_id, cache_dir=None, revision=None, branch="main",
             repo_type="model", move=False) -> Path:
    src = Path(src).expanduser().resolve()
    if not src.is_dir():
        raise SystemExit(f"src introuvable: {src}")
    if "/" not in repo_id:
        raise SystemExit("--repo-id doit être ORG/NAME")

    prefix = "models" if repo_type == "model" else "datasets"
    dir_name = f"{prefix}--" + repo_id.replace("/", "--")
    commit = revision or secrets.token_hex(20)

    repo_dir = cache_root(cache_dir) / dir_name
    blobs, snap, refs = repo_dir / "blobs", repo_dir / "snapshots" / commit, repo_dir / "refs"
    for d in (blobs, snap, refs):
        d.mkdir(parents=True, exist_ok=True)

    n = 0
    for f in iter_files(src):
        rel = f.relative_to(src)
        digest = sha256(f)
        blob = blobs / digest
        materialize_blob(f, blob, move)
        link = snap / rel
        link.parent.mkdir(parents=True, exist_ok=True)
        if link.is_symlink() or link.exists():
            link.unlink()
        target = os.path.relpath(blob.resolve(), start=link.parent.resolve())
        try:
            os.symlink(target, link)
        except OSError:
            # Windows sans Developer Mode : symlink interdit -> hardlink (0 octet), sinon copie.
            try:
                os.link(blob, link)
            except OSError:
                shutil.copy2(blob, link)
        n += 1
    (refs / branch).write_text(commit)
    return repo_dir


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", required=True)
    ap.add_argument("--repo-id", required=True, help="ORG/NAME")
    ap.add_argument("--cache-dir")
    ap.add_argument("--revision")
    ap.add_argument("--branch", default="main")
    ap.add_argument("--repo-type", default="model", choices=["model", "dataset"])
    ap.add_argument("--move", action="store_true")
    args = ap.parse_args(argv)
    repo_dir = register(args.src, args.repo_id, args.cache_dir, args.revision,
                        args.branch, args.repo_type, args.move)
    print(f"✓ enregistré -> {repo_dir}")
    print(f"  from_pretrained(\"{args.repo_id}\")  /  vllm serve {args.repo_id}")
    print(f"  (HF_HUB_OFFLINE=1 recommandé : modèle absent du hub)")


if __name__ == "__main__":
    main()
