"""The check every runner makes before it starts, and write-once outputs.

The seal, results/freeze.json, is written by the toolkit's `python3 -m prt seal`. check() repeats
prt.integrity.check_seal (every listed file present with its recorded sha256) so the package runs
without the toolkit, and also fails when a file the runner depends on is not listed at all.
"""
import hashlib
import json
import os

SEAL = "results/freeze.json"
LOCKFILE = "environment/uv.lock"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def runner_files(pkg, script):
    """What a runner depends on: its own script, every module of src/fgd and the lockfile."""
    modules = sorted(f"src/fgd/{name}" for name in os.listdir(os.path.join(pkg, "src", "fgd")) if name.endswith(".py"))
    return [script, *modules, LOCKFILE]


def check(pkg, must_cover=(), seal_path=SEAL):
    full = os.path.join(pkg, seal_path)
    if not os.path.exists(full):
        return [f"no seal at {seal_path}"]
    with open(full) as f:
        files = json.load(f).get("files", {})
    problems = [f"not sealed: {rel}" for rel in ("PROTOCOL.md", *must_cover) if rel not in files]
    for rel, digest in sorted(files.items()):
        path = os.path.join(pkg, rel)
        if not os.path.exists(path):
            problems.append(f"missing: {rel}")
        elif sha256(path) != digest:
            problems.append(f"changed: {rel}")
    return problems


def require(pkg, must_cover=()):
    problems = check(pkg, must_cover)
    if problems:
        raise SystemExit("seal check failed, refusing to start:\n  " + "\n  ".join(problems))
    return {"seal": SEAL, "seal_sha256": sha256(os.path.join(pkg, SEAL)),
            "protocol_sha256": sha256(os.path.join(pkg, "PROTOCOL.md")), "files_checked": len(must_cover)}


def refuse_existing(*paths):
    for p in paths:
        if os.path.exists(p):
            raise SystemExit(f"refusing to overwrite {p}")


def new_file(path, binary=False):
    """Open an output that must not exist yet, so a first result is never overwritten."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    return open(path, "xb" if binary else "x")
