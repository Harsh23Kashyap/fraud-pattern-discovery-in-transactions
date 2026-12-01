"""Profile the IBM TabFormer card-transaction archive as a stream, without extracting it.

Used at paper selection to check that the inputs FRAUDGUESS needs (card, merchant,
amount, timestamp) exist at million scale, and at what time resolution.
Only aggregate counts are written; no per-card features or method outputs.

    python3 scripts/scout_profile_tabformer.py <transactions.tgz> results/scout/tabformer-profile.json
"""
import argparse
import csv
import hashlib
import json
import os
import re
import sys
import tarfile
import time
from collections import Counter

HHMM = re.compile(r"^\d{2}:\d{2}$")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def quantiles(counts, qs):
    values = sorted(counts)
    return {f"p{int(q * 100)}": values[min(len(values) - 1, int(q * len(values)))] for q in qs}


def profile(archive):
    rows = fraud_rows = hhmm_rows = negative_amount_rows = 0
    users, cards, merchants, fraud_cards, fraud_card_months = set(), set(), set(), set(), set()
    per_card_month = Counter()
    years = set()
    with tarfile.open(archive, "r|gz") as tar:
        member = next(m for m in tar if m.isfile() and m.name.endswith(".csv") and not os.path.basename(m.name).startswith("._"))
        # Stream-mode tar members are not seekable, so TextIOWrapper cannot wrap them.
        reader = csv.reader(line.decode("utf-8") for line in tar.extractfile(member))
        header = next(reader)
        col = {name: i for i, name in enumerate(header)}
        for row in reader:
            rows += 1
            card = (row[col["User"]], row[col["Card"]])
            month = (row[col["Year"]], row[col["Month"]])
            users.add(card[0])
            cards.add(card)
            merchants.add(row[col["Merchant Name"]])
            years.add(int(month[0]))
            per_card_month[card + month] += 1
            if HHMM.match(row[col["Time"]]):
                hhmm_rows += 1
            if row[col["Amount"]].lstrip("$").startswith("-"):
                negative_amount_rows += 1
            if row[col["Is Fraud?"]] == "Yes":
                fraud_rows += 1
                fraud_cards.add(card)
                fraud_card_months.add(card + month)
    return {
        "member": member.name,
        "member_bytes": member.size,
        "header": header,
        "rows": rows,
        "users": len(users),
        "cards": len(cards),
        "merchants": len(merchants),
        "year_min": min(years),
        "year_max": max(years),
        "time_hhmm_rows": hhmm_rows,
        "negative_amount_rows": negative_amount_rows,
        "fraud_rows": fraud_rows,
        "fraud_cards": len(fraud_cards),
        "card_months": len(per_card_month),
        "fraud_card_months": len(fraud_card_months),
        "txns_per_card_month": quantiles(per_card_month.values(), (0.5, 0.9, 0.99, 1.0)),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("archive")
    ap.add_argument("out")
    args = ap.parse_args()
    started = time.time()
    record = {"archive": os.path.basename(args.archive), "archive_sha256": sha256_file(args.archive)}
    record.update(profile(args.archive))
    record["seconds"] = round(time.time() - started, 1)
    record["python"] = sys.version.split()[0]
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "x") as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    print(json.dumps(record, indent=1))


if __name__ == "__main__":
    main()
