"""The sealed runners on synthetic data, in a temporary copy of the package laid out as on this laptop.

The copy holds src/, scripts/, the environment files, a stand-in PROTOCOL.md and a synthetic archive and
CardHistory-Fraud parquet files under ../../cache, so every relative path the runners use resolves.
The chain test (run_extension_chain.sh through the sandbox) runs only with FGD_CHAIN_TEST=1, because
the chain's own test step runs this suite inside the sandbox, where a nested sandbox cannot start.
"""
import calendar
import gzip
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile

import numpy as np
import pytest

from fgd import cohort, split, stats
from fgd.tabformer import HEADER

REAL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REVISION = "synthetic"


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def write_archive(path, users=100, seed=0):
    rng = np.random.default_rng(seed)
    lines = [",".join(HEADER)]
    for user in range(users):
        for month in range(1, 7):
            n = int(rng.integers(5, 60))
            stamps = sorted((int(rng.integers(1, 5)), int(rng.integers(0, 1440))) for _ in range(n))
            for day, minute in stamps:
                cents = int(rng.lognormal(3.5, 1.0) * 100) * (-1 if rng.random() < 0.03 else 1)
                sign = "-" if cents < 0 else ""
                lines.append(f"{user},0,2016,{month},{day},{minute // 60:02d}:{minute % 60:02d},${sign}{abs(cents) // 100}."
                             f"{abs(cents) % 100:02d},Swipe Transaction,{int(rng.integers(1, 99))},Town,CA,90000.0,5411,,No")
    payload = ("\n".join(lines) + "\n").encode()
    with tarfile.open(path, "x:gz") as tar:
        info = tarfile.TarInfo("card_transaction.v1.csv")
        info.size = len(payload)
        tar.addfile(info, io.BytesIO(payload))


def write_cardhistory(folder, users=100, seed=1):
    import pyarrow as pa
    import pyarrow.parquet as pq

    rng = np.random.default_rng(seed)
    paths = []
    for part in range(2):
        cols = {k: [] for k in ("user", "card_index", "timestamp", "amount", "is_fraud", "scenario_id")}
        for user in range(part, users, 2):
            for month in range(1, 7):
                n = int(rng.integers(5, 50))
                base = np.datetime64(f"2016-{month:02d}-01T00:00:00", "ms").astype(np.int64)
                days = calendar.monthrange(2016, month)[1]
                ts = np.sort(base + rng.integers(0, days * 86_400, n) * 1000)
                scen = np.zeros(n, dtype=np.int8)
                if rng.random() < 0.2:
                    start = ts[0] + 3_600_000
                    probes = np.arange(5) * 180_000 + start
                    ts = np.r_[ts, probes]
                    scen = np.r_[scen, np.full(5, 3, dtype=np.int8)]
                scen[0] = rng.choice([0, 1, 2, 7])
                m = len(ts)
                cols["user"] += [user] * m
                cols["card_index"] += [0] * m
                cols["timestamp"] += ts.tolist()
                cols["amount"] += np.round(rng.lognormal(3.0, 1.0, m), 2).tolist()
                cols["is_fraud"] += ((scen == 1) | (scen == 3)).astype(int).tolist()
                cols["scenario_id"] += scen.tolist()
        table = pa.table({"user": pa.array(cols["user"], pa.int64()), "card_index": pa.array(cols["card_index"], pa.int8()),
                          "timestamp": pa.array(np.array(cols["timestamp"], dtype="datetime64[ms]")),
                          "amount": pa.array(cols["amount"], pa.float64()), "is_fraud": pa.array(cols["is_fraud"], pa.int8()),
                          "scenario_id": pa.array(cols["scenario_id"], pa.int8())})
        path = os.path.join(folder, "data", f"part-{part:02d}.parquet")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        pq.write_table(table, path)
        paths.append(path)
    return paths


@pytest.fixture(scope="module")
def layout(tmp_path_factory):
    root = tmp_path_factory.mktemp("layout")
    pkg = root / "projects" / "fgd-test"
    for sub in ("src", "scripts"):
        shutil.copytree(os.path.join(REAL, sub), pkg / sub, ignore=shutil.ignore_patterns("__pycache__"))
    os.makedirs(pkg / "environment")
    for name in ("uv.lock", "pyproject.toml", "sandbox.sb"):
        shutil.copy(os.path.join(REAL, "environment", name), pkg / "environment" / name)
    os.makedirs(pkg / "tests")
    for name in ("conftest.py", "test_features.py"):
        shutil.copy(os.path.join(REAL, "tests", name), pkg / "tests" / name)
    (pkg / "PROTOCOL.md").write_text("# Stand-in protocol for the runner tests\n")
    archive = root / "cache" / "tabformer" / "transactions.tgz"
    os.makedirs(archive.parent)
    write_archive(archive)
    ch_root = root / "cache" / "cardhistory-fraud" / REVISION
    parts = write_cardhistory(ch_root)
    inputs = {"tabformer": {"path": "../../cache/tabformer/transactions.tgz", "sha256": sha256(archive)},
              "cardhistory_fraud": {"revision": REVISION, "root": f"../../cache/cardhistory-fraud/{REVISION}",
                                    "files": {os.path.relpath(p, ch_root): {"sha256": sha256(p)} for p in parts}}}
    (pkg / "environment" / "inputs.json").write_text(json.dumps(inputs, indent=1))
    os.symlink(os.path.join(REAL, "environment", ".venv"), pkg / "environment" / ".venv")
    return {"root": root, "pkg": pkg, "archive": archive}


def seal_files(pkg):
    out = ["PROTOCOL.md", "environment/uv.lock", "environment/inputs.json", "environment/sandbox.sb"]
    for sub in ("src/fgd", "scripts", "tests"):
        out += sorted(f"{sub}/{name}" for name in os.listdir(pkg / sub) if name.endswith((".py", ".sh")))
    return out


def write_seal(pkg):
    record = {"label": "test", "files": {rel: sha256(pkg / rel) for rel in seal_files(pkg)}}
    os.makedirs(pkg / "results", exist_ok=True)
    (pkg / "results" / "freeze.json").write_text(json.dumps(record, indent=1))


def run(pkg, *args):
    env = {"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1", "HOME": str(pkg), "LC_ALL": "en_US.UTF-8"}
    return subprocess.run([sys.executable, *args], cwd=pkg, capture_output=True, text=True, env=env)


def small_run(pkg, out, npz, summary, **extra):
    args = ["scripts/run_extension.py", "--npz", str(npz), "--cohort-summary", str(summary), "--out", str(out),
            "--replicates", "3", "--all-units-replicates", "2", "--card-day-replicates", "2", "--random-replicates", "2",
            "--per-template", "1", "--k", "5"]
    for key, value in extra.items():
        args += [f"--{key.replace('_', '-')}", str(value)]
    return run(pkg, *args)


def test_runners_refuse_without_a_seal(layout):
    pkg = layout["pkg"]
    if (pkg / "results" / "freeze.json").exists():
        pytest.skip("the module's later tests already sealed the copy")
    res = run(pkg, "scripts/build_cohort.py", "--archive", str(layout["archive"]), "--npz", str(pkg / "work" / "c.npz"),
              "--out", str(pkg / "results" / "extension" / "cohort-001"))
    assert res.returncode != 0 and "seal check failed" in res.stderr
    assert not (pkg / "work" / "c.npz").exists()


def test_build_run_analyse_and_refusals(layout):
    pkg = layout["pkg"]
    write_seal(pkg)
    npz = pkg / "work" / "extension-cohort.npz"
    cohort_dir = pkg / "results" / "extension" / "cohort-001"
    res = run(pkg, "scripts/build_cohort.py", "--archive", str(layout["archive"]), "--npz", str(npz), "--out", str(cohort_dir))
    assert res.returncode == 0, res.stderr
    summary = json.loads((cohort_dir / "cohort.json").read_text())
    assert summary["dev_users_in_cohort"] == 0 and summary["cohort_users"] == sum(split.is_cohort(str(u)) for u in range(100))
    with np.load(npz) as z:
        assert cohort.arrays_sha256({k: z[k] for k in z.files}) == summary["arrays_sha256"]
    again = run(pkg, "scripts/build_cohort.py", "--archive", str(layout["archive"]), "--npz", str(npz), "--out", str(cohort_dir))
    assert again.returncode != 0 and "refusing to overwrite" in again.stderr

    out = pkg / "results" / "extension" / "run-001"
    res = small_run(pkg, out, npz, cohort_dir / "cohort.json")
    assert res.returncode == 0, res.stderr
    ext = json.loads((out / "extension.json").read_text())
    assert ext["deviations_from_protocol"]["replicates"] == {"protocol": ext["deviations_from_protocol"]["replicates"]["protocol"], "used": 3}
    records = [json.loads(line) for line in (out / "replicates.jsonl").read_text().splitlines()]
    assert [(r["kind"], r["replicate"]) for r in records] == [("lockstep", 0), ("lockstep", 1), ("lockstep", 2), ("random", 0), ("random", 1)]
    assert [len(r["evaluations"]) for r in records] == [3, 3, 1, 1, 1]
    again = small_run(pkg, out, npz, cohort_dir / "cohort.json")
    assert again.returncode != 0 and "refusing to overwrite" in again.stderr

    res = run(pkg, "scripts/analyze_extension.py", "--run", str(out))
    assert res.returncode == 0, res.stderr
    analysis = json.loads((out / "analysis.json").read_text())
    primary = analysis["primary"]
    rows = [u for r in records if r["kind"] == "lockstep" for e in r["evaluations"]
            if e["window"] == "card-month" and e["population"] == "n>=10" for u in e["plants"]]
    assert np.isclose(primary["delta_points"], 100 * np.mean([u["p"]["A1"] - u["p"]["B2"] for u in rows]))
    assert primary["category"] in (stats.FIRST, stats.SECOND, stats.TIE, stats.INCONCLUSIVE, stats.TOO_FEW)
    assert set(analysis["secondary"]) == {"B3 vs B2", "A1 vs B3", "A3 vs A1", "B2 vs B1", "A1 vs B2, all units"}
    assert analysis["secondary"]["A1 vs B2, all units"]["replicates"] == 2 and primary["replicates"] == 3
    assert analysis["card_day_a1_vs_b2"]["planted_units"] == 2 * 3
    again = run(pkg, "scripts/analyze_extension.py", "--run", str(out))
    assert again.returncode != 0 and "refusing to overwrite" in again.stderr

    tampered = pkg / "results" / "extension" / "run-tampered"
    shutil.copytree(out, tampered)
    os.remove(tampered / "analysis.json")
    lines = (tampered / "replicates.jsonl").read_text().splitlines()
    (tampered / "replicates.jsonl").write_text("\n".join(lines[::-1]) + "\n")
    res = run(pkg, "scripts/analyze_extension.py", "--run", str(tampered))
    assert res.returncode != 0 and "changed after the run" in res.stderr

    res = run(pkg, "scripts/run_cardhistory.py", "--inputs", "environment/inputs.json", "--out", str(out), "--seed-replicates", "2")
    assert res.returncode == 0, res.stderr
    ch = json.loads((out / "cardhistory.json").read_text())
    assert ch["read"]["users_kept"] == sum(split.is_cohort(str(u)) for u in range(100))
    for pop in ch["populations"].values():
        assert pop["units_with"]["burst"] > 0 and len(pop["per_seed"]) == 2
        for arm in pop["mean_over_seeds"].values():
            assert 0.0 <= arm["burst_share_at_k"] <= 1.0

    assert run(pkg, "scripts/check_seal.py").returncode == 0


def test_a_changed_sealed_file_stops_every_runner(layout):
    pkg = layout["pkg"]
    if not (pkg / "results" / "freeze.json").exists():
        write_seal(pkg)
    target = pkg / "src" / "fgd" / "stats.py"
    original = target.read_bytes()
    try:
        target.write_bytes(original + b"\n")
        res = small_run(pkg, pkg / "results" / "extension" / "run-changed", pkg / "work" / "x.npz", pkg / "x.json")
        assert res.returncode != 0 and "changed: src/fgd/stats.py" in res.stderr
        assert not (pkg / "results" / "extension" / "run-changed").exists()
        res = run(pkg, "scripts/check_seal.py")
        assert res.returncode == 1 and "changed: src/fgd/stats.py" in res.stdout
    finally:
        target.write_bytes(original)


def test_a_cohort_with_a_development_user_is_refused(layout, tmp_path):
    rows = {"user": np.array([1, 3]), "card": np.zeros(2, dtype=np.int64)}
    assert split.is_dev("1") and not split.is_dev("3")
    npz = tmp_path / "mixed.npz"
    np.savez(npz, **rows)
    summary = tmp_path / "mixed.json"
    summary.write_text(json.dumps({"arrays_sha256": cohort.arrays_sha256(rows)}))
    with pytest.raises(SystemExit):
        cohort.load(npz, summary, split.is_cohort)
    with np.load(npz) as z:
        loaded = {k: z[k] for k in z.files}
    loaded["user"] = np.array([3, 3])
    summary.write_text(json.dumps({"arrays_sha256": "0" * 64}))
    np.savez(npz, **loaded)
    with pytest.raises(SystemExit):
        cohort.load(npz, summary, split.is_cohort)


@pytest.mark.skipif(os.environ.get("FGD_CHAIN_TEST") != "1", reason="set FGD_CHAIN_TEST=1 to run the chain through the sandbox")
def test_chain_through_the_sandbox(layout):
    pkg = layout["pkg"]
    for leftover in ("results", "work"):
        shutil.rmtree(pkg / leftover, ignore_errors=True)
    write_seal(pkg)
    env = {"PATH": "/usr/bin:/bin", "HOME": str(pkg), "LC_ALL": "en_US.UTF-8"}
    small = ["--replicates", "3", "--all-units-replicates", "2", "--card-day-replicates", "2", "--random-replicates", "2",
             "--per-template", "1", "--k", "5"]
    res = subprocess.run(["/bin/bash", "scripts/run_extension_chain.sh", "901", "extension", *small],
                         cwd=pkg, capture_output=True, text=True, env=env)
    assert res.returncode == 0, res.stdout[-3000:] + res.stderr[-3000:]
    out = pkg / "results" / "extension" / "run-901"
    for name in ("replicates.jsonl", "extension.json", "analysis.json", "cardhistory.json"):
        assert (out / name).exists()
    for step in ("pytest", "build-cohort", "extension", "analysis", "cardhistory"):
        with gzip.open(pkg / "results" / "extension" / "receipts" / f"{step}-901.json.gz") as f:
            assert json.load(f)["returncode"] == 0
