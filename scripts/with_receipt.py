"""Run one expensive step in the package sandbox and keep a gzip receipt and a log of it.

    python scripts/with_receipt.py --stage baseline --name build-dev-slice-001 \\
        [--input PATH ...] [--output DIR ...] [--no-sandbox] -- python scripts/build_dev_slice.py ...

Paths are relative to the package root, which becomes the working directory. A leading "python"
in the command means the environment's interpreter. Inside the sandbox (environment/sandbox.sb)
the network is off, writes outside the package are refused, credential folders in the home
directory cannot be read, and the process sees only the variables built in sandbox_env().
The receipt and the log are created in exclusive mode, so a step name can be used once.
"""
import argparse
import datetime
import gzip
import hashlib
import json
import os
import platform
import resource
import subprocess
import sys
import threading
import time

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PYTHON = "environment/.venv/bin/python"
PROFILE = "environment/sandbox.sb"
CODE_DIRS = ("src", "scripts")
CODE_FILES = ("environment/uv.lock", "environment/pyproject.toml", PROFILE)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def sandbox_env():
    work = os.path.join(PKG, "work")
    return {"PATH": "/usr/bin:/bin", "HOME": os.path.join(work, "home"), "TMPDIR": os.path.join(work, "tmp"),
            "MPLCONFIGDIR": os.path.join(work, "mplconfig"), "PYTHONPATH": "src", "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONHASHSEED": "0", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "LC_ALL": "en_US.UTF-8"}


def tree_hashes(roots):
    out = {}
    for root in roots:
        if os.path.isfile(root):
            out[root] = sha256(root)
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
            for name in sorted(filenames):
                rel = os.path.join(dirpath, name)
                out[rel] = sha256(rel)
    return out


def pump(stream, sink, lock, logf, prefix, echo):
    for line in stream:
        with lock:
            sink.append(line)
            logf.write(prefix + line)
            logf.flush()
            echo.write(line)
            echo.flush()


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def main():
    argv = sys.argv[1:]
    if "--" not in argv:
        sys.exit("usage: with_receipt.py [options] -- command ...")
    cut = argv.index("--")
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--input", action="append", default=[])
    ap.add_argument("--output", action="append", default=[])
    ap.add_argument("--no-sandbox", action="store_true")
    ap.add_argument("--root", default="results", help="folder that holds <stage>/receipts and <stage>/logs")
    args = ap.parse_args(argv[:cut])
    cmd = argv[cut + 1:]
    os.chdir(PKG)

    receipt_path = f"{args.root}/{args.stage}/receipts/{args.name}.json.gz"
    log_path = f"{args.root}/{args.stage}/logs/{args.name}.log"
    for p in (receipt_path, log_path):
        if os.path.exists(p):
            sys.exit(f"refusing to overwrite {p}")
        os.makedirs(os.path.dirname(p), exist_ok=True)

    run = [PYTHON if cmd[0] == "python" else cmd[0]] + cmd[1:]
    sandbox = None
    if args.no_sandbox:
        full, env = run, os.environ.copy()
    else:
        env_vars = sandbox_env()
        for key in ("HOME", "TMPDIR", "MPLCONFIGDIR"):
            os.makedirs(env_vars[key], exist_ok=True)
        full = ["/usr/bin/sandbox-exec", "-f", PROFILE, "-D", f"PKG={PKG}", "/usr/bin/env", "-i",
                *[f"{k}={v}" for k, v in env_vars.items()], *run]
        env = {}
        sandbox = {"profile": PROFILE, "profile_sha256": sha256(PROFILE),
                   "env": {k: v.replace(PKG, "<package>") for k, v in env_vars.items()}}

    inputs = {p: sha256(p) for p in args.input}
    code = tree_hashes(CODE_DIRS + CODE_FILES)
    started, started_at = time.time(), now()
    out_lines, err_lines, lock = [], [], threading.Lock()
    with open(log_path, "x") as logf:
        logf.write(f"# {args.name} started {started_at}\n# cmd: {' '.join(run)}\n")
        proc = subprocess.Popen(full, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
        threads = [threading.Thread(target=pump, args=(proc.stdout, out_lines, lock, logf, "", sys.stdout)),
                   threading.Thread(target=pump, args=(proc.stderr, err_lines, lock, logf, "[stderr] ", sys.stderr))]
        for t in threads:
            t.start()
        rc = proc.wait()
        for t in threads:
            t.join()
        ended_at = now()
        logf.write(f"# exit {rc} at {ended_at}\n")

    receipt = {
        "name": args.name, "stage": args.stage, "cmd": run, "cwd": "package root", "sandbox": sandbox,
        "returncode": rc, "seconds": round(time.time() - started, 3), "started_at": started_at,
        "ended_at": ended_at, "input_sha256": inputs, "code_sha256": code,
        "output_sha256": tree_hashes([d for d in args.output if os.path.exists(d)]),
        "child_max_rss_bytes": resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss * (1 if sys.platform == "darwin" else 1024),
        "stdout": "".join(out_lines), "stderr": "".join(err_lines), "log": log_path,
        "host": {"machine": platform.machine(), "macos": platform.mac_ver()[0], "python_wrapper": platform.python_version()},
    }
    with open(receipt_path, "xb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
        gz.write(json.dumps(receipt, indent=1).encode())
    print(f"receipt {receipt_path} exit {rc} in {receipt['seconds']} s")
    return rc


if __name__ == "__main__":
    sys.exit(main())
