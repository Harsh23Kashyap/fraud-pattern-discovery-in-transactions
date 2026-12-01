"""Check every pinned input and the run environment before any feature is computed.

    python scripts/preflight.py --inputs environment/inputs.json --out results/preflight/run-001

Run inside the sandbox: the probes at the end test the sandbox the experiments use. Reads parquet
metadata (schema and row counts) of the CardHistory-Fraud files, never their rows. Exits 1 if any
check fails.
"""
import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import pwd
import shutil
import sys
import urllib.request

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))

from fgd import tabformer  # noqa: E402

PACKAGES = ("numpy", "scipy", "scikit-learn", "matplotlib", "pyarrow", "pytest")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def check(name, ok, detail):
    return {"name": name, "ok": bool(ok), "detail": detail}


def sandbox_probes():
    out = []
    try:
        urllib.request.urlopen("https://pypi.org/simple/", timeout=5)
        out.append(check("network is off", False, "a request to pypi.org succeeded"))
    except Exception as exc:
        out.append(check("network is off", True, f"request failed with {type(exc).__name__}"))
    probe = "/private/tmp/fgd-preflight-probe"
    try:
        with open(probe, "w") as f:
            f.write("x")
        os.remove(probe)
        out.append(check("writes outside the package refused", False, "wrote to /private/tmp"))
    except OSError as exc:
        out.append(check("writes outside the package refused", True, f"/private/tmp write failed with {type(exc).__name__}"))
    home = pwd.getpwuid(os.getuid()).pw_dir
    hidden = [e for e in os.listdir(home) if e.startswith(".")]
    readable = 0
    for entry in hidden:
        path = os.path.join(home, entry)
        try:
            if os.path.isdir(path):
                os.listdir(path)
            else:
                with open(path, "rb") as f:
                    f.read(1)
            readable += 1
        except OSError:
            pass
    out.append(check("hidden files and folders in the home folder unreadable", readable == 0,
                     f"{readable} of {len(hidden)} readable"))
    cred_vars = [k for k in os.environ if any(s in k.upper() for s in ("AWS", "TOKEN", "SECRET", "KEY", "PASSWORD"))]
    out.append(check("no credential variables", not cred_vars, f"variables seen: {sorted(os.environ)}"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", default="environment/inputs.json")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.chdir(PKG)
    os.makedirs(args.out, exist_ok=False)
    spec = json.load(open(args.inputs))
    checks = []

    t = spec["tabformer"]
    digest = sha256(t["path"])
    checks.append(check("TabFormer archive sha256", digest == t["sha256"], digest))
    checks.append(check("TabFormer archive size", os.path.getsize(t["path"]) == t["bytes"], os.path.getsize(t["path"])))
    name, size, member_digest, newlines = tabformer.member_sha256(t["path"])
    checks.append(check("CSV member name", name == t["member"], name))
    checks.append(check("CSV member size", size == t["member_bytes"], size))
    checks.append(check("CSV member rows (newlines minus header)", newlines - 1 == t["member_rows_expected"], newlines - 1))
    checks.append(check("CSV member sha256 equals CardHistory-Fraud's sha256_ibm_csv",
                        member_digest == t["member_sha256_expected"], member_digest))

    c = spec["cardhistory_fraud"]
    import pyarrow.parquet as pq
    data_rows = 0
    schemas = {}
    for rel, f in sorted(c["files"].items()):
        path = os.path.join(c["root"], rel)
        if not os.path.exists(path):
            checks.append(check(f"CardHistory-Fraud {rel} present", False, "missing; run scripts/fetch_inputs.py"))
            continue
        d = sha256(path)
        checks.append(check(f"CardHistory-Fraud {rel} sha256", d == f["sha256"] and os.path.getsize(path) == f["bytes"], d))
        meta = pq.ParquetFile(path).metadata
        names = tuple(pq.ParquetFile(path).schema_arrow.names)
        schemas.setdefault(" ".join(names), []).append(rel)
        if rel.startswith("data/"):
            data_rows += meta.num_rows
    checks.append(check("CardHistory-Fraud data rows from parquet metadata", data_rows == c["rows_total_expected"], data_rows))

    versions = {p: importlib.metadata.version(p) for p in PACKAGES}
    checks += sandbox_probes()
    free = shutil.disk_usage(PKG).free
    checks.append(check("free disk above 10 GB", free > 10 * 1024 ** 3, f"{free / 1024 ** 3:.1f} GB"))

    record = {"checks": checks, "passed": all(x["ok"] for x in checks),
              "python": platform.python_version(), "packages": versions,
              "uv_lock_sha256": sha256("environment/uv.lock"), "sandbox_profile_sha256": sha256("environment/sandbox.sb"),
              "cardhistory_schemas": schemas, "macos": platform.mac_ver()[0], "machine": platform.machine()}
    with open(os.path.join(args.out, "preflight.json"), "x") as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    for x in checks:
        print(f"{'ok  ' if x['ok'] else 'FAIL'} {x['name']}: {x['detail']}")
    print("preflight", "passed" if record["passed"] else "FAILED")
    return 0 if record["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
