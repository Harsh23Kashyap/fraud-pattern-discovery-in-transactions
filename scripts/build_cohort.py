"""Keep the evaluation cohort's rows of the TabFormer archive as arrays (PROTOCOL.md, Evaluation cohort).

    python scripts/build_cohort.py --archive ../../cache/tabformer/transactions.tgz \\
        --npz work/extension-cohort.npz --out results/extension/cohort-001

Refuses to start unless the seal holds. Users enter the cohort by the hash rule in src/fgd/split.py
(bucket 20 to 99). Rows of development-slice users are skipped after their User field is decoded.
The fraud label column is not read. Writes the arrays (regenerable, outside results/) and a summary
with the arrays' content hash, which the extension runner checks before it uses them.
"""
import argparse
import json
import os
import sys
import time

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))

from fgd import cohort, features, seal, split, tabformer  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", required=True)
    ap.add_argument("--npz", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.chdir(PKG)
    sealed = seal.require(PKG, must_cover=seal.runner_files(PKG, "scripts/build_cohort.py"))
    summary_path = os.path.join(args.out, "cohort.json")
    seal.refuse_existing(args.npz, summary_path)
    with open("environment/inputs.json") as f:
        expected = json.load(f)["tabformer"]["sha256"]
    archive_sha = seal.sha256(args.archive)
    if archive_sha != expected:
        sys.exit(f"{args.archive}: sha256 {archive_sha} is not the pinned {expected}")

    started = time.time()
    rows, stats = tabformer.read_users(args.archive, split.is_cohort)
    parse_seconds = time.time() - started
    if any(stats["bad_format_rows_kept_users"].values()):
        sys.exit(f"rows with an unexpected amount or time format: {stats['bad_format_rows_kept_users']}")
    with seal.new_file(args.npz, binary=True) as f:
        np.savez_compressed(f, **rows)

    charges = features.charges_only(rows)
    users = np.unique(rows["user"])
    cm = features.table(charges, "card-month")
    cd = features.table(charges, "card-day")
    summary = {
        "sealed": sealed, "rule": {"salt": split.SALT, "cohort_buckets_of_100": f"{split.DEV_BUCKETS} to 99"},
        "archive_sha256": archive_sha, "member": stats["member"], "rows_in_file": stats["rows_total"],
        "users_in_file": stats["users_total"], "cohort_users": stats["users_kept"],
        "cohort_user_ids": [int(u) for u in users],
        "dev_users_in_cohort": int(sum(split.is_dev(str(int(u))) for u in users)),
        "cohort_rows": stats["rows_kept"], "cohort_cards": int(len(np.unique(features.card_ids(rows["user"], rows["card"])))),
        "refund_rows": int(np.sum(rows["amount_cents"] < 0)), "charge_rows": int(len(charges["ts_min"])),
        "card_months_all_rows": int(len(features.table(rows, "card-month")["key"])),
        "card_months_charges": int(len(cm["key"])), "card_months_charges_n_ge_10": int(np.sum(cm["n"] >= 10)),
        "card_days_charges": int(len(cd["key"])), "card_days_charges_n_ge_10": int(np.sum(cd["n"] >= 10)),
        "max_n": {"card-month": int(cm["n"].max()), "card-day": int(cd["n"].max())},
        "npz": args.npz, "arrays_sha256": cohort.arrays_sha256(rows), "columns": sorted(rows),
        "parse_seconds": round(parse_seconds, 1),
    }
    if summary["dev_users_in_cohort"]:
        sys.exit("a development-slice user entered the cohort")
    with seal.new_file(summary_path) as f:
        json.dump(summary, f, indent=1)
        f.write("\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "cohort_user_ids"}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
