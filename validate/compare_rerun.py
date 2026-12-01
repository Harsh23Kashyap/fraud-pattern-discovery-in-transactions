"""Compare the clean rerun with the first run under PROTOCOL.md (Rerun tolerance) and write results/rerun.json.

From the package root, after the rerun chain has finished:
    environment/.venv/bin/python validate/compare_rerun.py --out results/rerun.json
"""
import argparse
import gzip
import hashlib
import json
import math
import os
import sys

import numpy as np

TIMING = {"wall_s", "cpu_s", "seconds", "setup_s", "parse_seconds"}
OWN_FILE_FIELDS = {
    "cohort.json": {"npz"},
    "extension.json": {"cohort_summary", "replicates_file", "replicates_sha256"},
    "analysis.json": {"run", "replicates_sha256"},
}
TIMING_MEANS = {"analysis.json": {"cpu_s_mean", "wall_s_per_replicate_mean"}}
STEPS = ("pytest", "build-cohort", "extension", "analysis", "cardhistory")
ENV_DIR = "results/rerun-environment"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def same_value(a, b):
    if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
        return True
    return type(a) is type(b) and a == b


def diff(a, b, path, skip, out, counter):
    """Exact comparison of two JSON values; every leaf compared is counted, every difference listed."""
    if isinstance(a, dict) and isinstance(b, dict):
        for key in sorted(set(a) | set(b)):
            if key in skip:
                continue
            if key not in a or key not in b:
                out.append({"path": f"{path}/{key}", "first": a.get(key, "<missing>"), "rerun": b.get(key, "<missing>")})
                continue
            diff(a[key], b[key], f"{path}/{key}", skip, out, counter)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append({"path": path, "first": f"list of {len(a)}", "rerun": f"list of {len(b)}"})
            return
        for i, (x, y) in enumerate(zip(a, b)):
            diff(x, y, f"{path}/{i}", skip, out, counter)
    else:
        counter[0] += 1
        if not same_value(a, b):
            out.append({"path": path, "first": a, "rerun": b})


def load(path):
    with open(path) as f:
        return json.load(f)


def without_bytecode(files):
    return {p: v for p, v in files.items() if "__pycache__" not in p.split(os.sep) and not p.endswith(".pyc")}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--first", default="results/extension")
    ap.add_argument("--rerun", default="results/rerun")
    ap.add_argument("--attempt", default="001")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit(f"refusing to overwrite {a.out}")
    first_run, rerun_run = f"{a.first}/run-{a.attempt}", f"{a.rerun}/run-{a.attempt}"
    first_cohort, rerun_cohort = f"{a.first}/cohort-{a.attempt}/cohort.json", f"{a.rerun}/cohort-{a.attempt}/cohort.json"
    differences, compared, counts = [], [], {}

    for name, f1, f2 in (("cohort.json", first_cohort, rerun_cohort),
                         ("extension.json", f"{first_run}/extension.json", f"{rerun_run}/extension.json"),
                         ("analysis.json", f"{first_run}/analysis.json", f"{rerun_run}/analysis.json"),
                         ("cardhistory.json", f"{first_run}/cardhistory.json", f"{rerun_run}/cardhistory.json")):
        skip = TIMING | OWN_FILE_FIELDS.get(name, set()) | TIMING_MEANS.get(name, set())
        n = [0]
        diff(load(f1), load(f2), name, skip, differences, n)
        counts[name] = n[0]
        compared.append(f"{f2} against {f1}: {n[0]:,} values, every field except {sorted(skip)}")

    with open(f"{first_run}/replicates.jsonl") as f1, open(f"{rerun_run}/replicates.jsonl") as f2:
        r1, r2 = f1.readlines(), f2.readlines()
    n = [0]
    if len(r1) != len(r2):
        differences.append({"path": "replicates.jsonl", "first": f"{len(r1)} lines", "rerun": f"{len(r2)} lines"})
    for i, (x, y) in enumerate(zip(r1, r2)):
        diff(json.loads(x), json.loads(y), f"replicates.jsonl/{i}", TIMING, differences, n)
    counts["replicates.jsonl"] = n[0]
    compared.append(f"{rerun_run}/replicates.jsonl against {first_run}/replicates.jsonl: {len(r2)} records, {n[0]:,} values, "
                    f"every field except {sorted(TIMING & {'wall_s', 'cpu_s'})}")

    c1, c2 = load(first_cohort), load(rerun_cohort)
    with np.load(c1["npz"]) as z1, np.load(c2["npz"]) as z2:
        names = sorted(z1.files)
        if names != sorted(z2.files):
            differences.append({"path": "cohort arrays", "first": names, "rerun": sorted(z2.files)})
        unequal = [k for k in names if k in z2.files and not np.array_equal(z1[k], z2[k])]
        rows = len(z1[names[0]])
    for k in unequal:
        differences.append({"path": f"cohort arrays/{k}", "first": c1["npz"], "rerun": c2["npz"]})
    compared.append(f"{c2['npz']} against {c1['npz']}: {len(names)} arrays of {rows:,} rows, value by value")

    receipt_dirs = (f"{a.first}/receipts", f"{a.rerun}/receipts")
    steps = {}
    for step in STEPS:
        r1, r2 = (json.loads(gzip.open(f"{d}/{step}-{a.attempt}.json.gz").read()) for d in receipt_dirs)
        same = {"returncode": r1["returncode"] == r2["returncode"] == 0, "code_sha256": r1["code_sha256"] == r2["code_sha256"],
                "sandbox": (r1["sandbox"] or {}).get("profile_sha256") == (r2["sandbox"] or {}).get("profile_sha256")}
        if step == "pytest":
            same["test summary"] = r1["stdout"].strip().splitlines()[-1].split(" in ")[0] == r2["stdout"].strip().splitlines()[-1].split(" in ")[0]
        for key, ok in same.items():
            if not ok:
                differences.append({"path": f"receipts/{step}/{key}", "first": "see receipt", "rerun": "see receipt"})
        steps[step] = {"returncode": r2["returncode"], "seconds": r2["seconds"], "child_max_rss_bytes": r2["child_max_rss_bytes"],
                       "first_run_seconds": r1["seconds"]}
        if step == "pytest":
            steps[step]["summary"] = r2["stdout"].strip().splitlines()[-1]
    compared.append("receipts of the five steps: exit codes, the hashes of every code file run and the sandbox profile; "
                    "pytest's pass and skip counts")

    env = {}
    before, after = load(f"{ENV_DIR}/venv-first-run.json")["files"], load(f"{ENV_DIR}/venv-fresh.json")["files"]
    b, f_ = without_bytecode(before), without_bytecode(after)
    env_diff = sorted(p for p in set(b) | set(f_) if b.get(p) != f_.get(p))
    env["files_first_run"], env["files_fresh"] = len(before), len(after)
    env["bytecode_files_first_run"] = len(before) - len(b)
    env["bytecode_files_fresh"] = len(after) - len(f_)
    env["differing_files_outside_bytecode"] = env_diff[:50]
    if env_diff:
        differences.append({"path": "environment/.venv", "first": f"{len(b)} files", "rerun": f"{len(f_)} files, {len(env_diff)} differ"})
    compared.append(f"environment/.venv rebuilt against the first run's: {len(f_):,} files by sha256, bytecode caches left out")

    with open(f"{ENV_DIR}/commands.jsonl") as f:
        commands = [json.loads(line) for line in f if line.strip()]
    with open(f"results/chain/rerun-{a.attempt}.log") as f:
        seal_lines = [line for line in f if "seal" in line.lower()]
    rec = {
        "label": "clean rerun",
        "environment": ("fresh venv, caches disabled: environment/.venv was moved aside and rebuilt from environment/uv.lock with "
                        "UV_NO_CACHE=1 uv sync --frozen (every wheel downloaded again, no uv cache); the bytecode caches under "
                        "src/fgd and the matplotlib cache folder were moved aside; the cohort arrays were rebuilt from the archive "
                        "into work/rerun-cohort.npz; the chain ran in the package sandbox with PYTHONDONTWRITEBYTECODE=1 and "
                        "pytest's cache provider off"),
        "commands": commands,
        "compared": compared,
        "excluded_fields": [
            "timings, at any depth: " + ", ".join(sorted(TIMING)),
            "receipt times and memory",
            "paths of the rerun's own output files and their sha256: "
            + ", ".join(f"{name} {', '.join(sorted(keys))}" for name, keys in OWN_FILE_FIELDS.items()),
            "analysis.json " + " and ".join(sorted(TIMING_MEANS["analysis.json"])) + ", which are means of the timings",
        ],
        "tolerances": {"this machine, locked versions": "exact in every compared field (PROTOCOL.md, Rerun tolerance)",
                       "categories": "identical"},
        "matched": not differences,
        "differences": differences[:200],
        "values_compared": counts,
        "categories": {"first": None, "rerun": None},
        "steps": steps,
        "environment_check": env,
        "seal_checks_in_chain_log": [line.strip() for line in seal_lines],
        "files": {p: sha256(p) for p in (f"{rerun_run}/replicates.jsonl", f"{rerun_run}/extension.json",
                                          f"{rerun_run}/analysis.json", f"{rerun_run}/cardhistory.json", rerun_cohort, c2["npz"])},
    }
    an1, an2 = load(f"{first_run}/analysis.json"), load(f"{rerun_run}/analysis.json")
    for tag, an in (("first", an1), ("rerun", an2)):
        rec["categories"][tag] = {"primary": an["primary"]["category"], "mechanism_reading": an["mechanism_reading"],
                                  **{k: v["category"] for k, v in an["secondary"].items()}}
    if rec["categories"]["first"] != rec["categories"]["rerun"]:
        rec["matched"] = False
    with open(a.out, "x") as f:
        json.dump(rec, f, indent=1, default=str)
        f.write("\n")
    print(f"matched: {rec['matched']}; values compared {sum(counts.values()):,}; differences {len(differences)}")
    return 0 if rec["matched"] else 1


if __name__ == "__main__":
    sys.exit(main())
