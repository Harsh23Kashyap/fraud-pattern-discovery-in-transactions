"""Run one validation step in the package sandbox and keep a gzip receipt and a log; outputs are never overwritten.

From the package root:
    environment/.venv/bin/python validate/receipt.py --name <name> [--input P ...] [--output P ...] -- <command ...>
"""
import argparse
import gzip
import hashlib
import json
import os
import resource
import subprocess
import sys
import time

RECEIPTS = "results/validation/receipts"
LOGS = "results/validation/logs"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--name", required=True)
    ap.add_argument("--input", action="append", default=[])
    ap.add_argument("--output", action="append", default=[])
    ap.add_argument("--no-sandbox", action="store_true")
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    cmd = a.cmd[1:] if a.cmd[:1] == ["--"] else a.cmd
    pkg = os.getcwd()
    receipt_path = os.path.join(RECEIPTS, f"{a.name}.json.gz")
    log_path = os.path.join(LOGS, f"{a.name}.log")
    for p in (receipt_path, log_path):
        if os.path.exists(p):
            sys.exit(f"refusing to overwrite {p}")
    os.makedirs(RECEIPTS, exist_ok=True)
    os.makedirs(LOGS, exist_ok=True)
    for d in ("work/home", "work/tmp"):
        os.makedirs(d, exist_ok=True)
    env = {"PATH": "/usr/bin:/bin", "HOME": os.path.join(pkg, "work/home"), "TMPDIR": os.path.join(pkg, "work/tmp"),
           "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1",
           "LC_ALL": "en_US.UTF-8"}
    full = cmd if a.no_sandbox else ["/usr/bin/sandbox-exec", "-D", f"PKG={pkg}", "-f", "environment/sandbox.sb", *cmd]
    inputs = {p: sha256(p) for p in a.input}
    started, wall = time.strftime("%Y-%m-%dT%H:%M:%S%z"), time.time()
    with open(log_path, "x") as log:
        proc = subprocess.run(full, cwd=pkg, env=env, stdout=log, stderr=subprocess.STDOUT)
    seconds = round(time.time() - wall, 3)
    with open(log_path) as log:
        text = log.read()
    receipt = {
        "name": a.name, "cmd": cmd, "cwd": "package root", "sandbox": None if a.no_sandbox else "environment/sandbox.sb",
        "sandbox_sha256": None if a.no_sandbox else sha256("environment/sandbox.sb"), "env": sorted(env),
        "returncode": proc.returncode, "seconds": seconds, "started_at": started, "ended_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "child_max_rss_bytes": resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
        "input_sha256": inputs, "output_sha256": {p: sha256(p) for p in a.output if os.path.isfile(p)},
        "log": log_path, "output_tail": text[-4000:],
    }
    with open(receipt_path, "xb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
        gz.write(json.dumps(receipt).encode())
    print(f"{a.name}: exit {proc.returncode} in {seconds} s; receipt {receipt_path}")
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
