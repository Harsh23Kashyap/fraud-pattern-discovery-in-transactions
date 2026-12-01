"""Keep the development slice's rows of the TabFormer archive as arrays.

    python scripts/build_dev_slice.py --archive ../../cache/tabformer/transactions.tgz \\
        --npz work/dev_slice.npz --out results/baseline/run-001

Users enter the slice by the hash rule in src/fgd/split.py. For every other user only the User
field of each line is read. The fraud label column is not read. Writes the arrays (regenerable,
kept out of results/) and a summary of counts over the slice.
"""
import argparse
import hashlib
import json
import os
import sys
import time

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))

from fgd import features, split, tabformer  # noqa: E402


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", required=True)
    ap.add_argument("--npz", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.chdir(PKG)
    os.makedirs(args.out, exist_ok=True)
    summary_path = os.path.join(args.out, "dev-slice.json")
    for p in (args.npz, summary_path):
        if os.path.exists(p):
            sys.exit(f"refusing to overwrite {p}")

    started = time.time()
    rows, stats = tabformer.read_users(args.archive, split.is_dev)
    parse_seconds = time.time() - started
    if any(stats["bad_format_rows_kept_users"].values()):
        sys.exit(f"rows with an unexpected amount or time format: {stats['bad_format_rows_kept_users']}")

    os.makedirs(os.path.dirname(args.npz), exist_ok=True)
    with open(args.npz, "xb") as f:
        np.savez_compressed(f, **rows)

    charges = features.charges_only(rows)
    cards = np.unique(features.card_ids(rows["user"], rows["card"]))
    cm_all = features.table(rows, "card-month")
    cm = features.table(charges, "card-month")
    cd = features.table(charges, "card-day")
    summary = {
        "rule": {"salt": split.SALT, "dev_buckets_of_100": split.DEV_BUCKETS},
        "archive": os.path.basename(args.archive), "archive_sha256": sha256(args.archive),
        "member": stats["member"], "member_bytes": stats["member_bytes"],
        "rows_in_file": stats["rows_total"], "users_in_file": stats["users_total"],
        "dev_users": stats["users_kept"], "dev_user_ids": sorted(int(u) for u in np.unique(rows["user"])),
        "dev_rows": stats["rows_kept"], "dev_cards": int(len(cards)),
        "dev_refund_rows": int(np.sum(rows["amount_cents"] < 0)),
        "dev_zero_amount_rows": int(np.sum(rows["amount_cents"] == 0)),
        "dev_charge_rows": int(len(charges["ts_min"])),
        "dev_year_min": int(rows["year"].min()), "dev_year_max": int(rows["year"].max()),
        "card_months_all_rows": int(len(cm_all["key"])), "card_months_charges": int(len(cm["key"])),
        "card_days_charges": int(len(cd["key"])),
        "npz": args.npz, "npz_sha256": sha256(args.npz), "parse_seconds": round(parse_seconds, 1),
        "columns": sorted(rows),
    }
    with open(summary_path, "x") as f:
        json.dump(summary, f, indent=1)
        f.write("\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "dev_user_ids"}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
