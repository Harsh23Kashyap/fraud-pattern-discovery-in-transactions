"""Write a small archive in TabFormer's layout, for running every script end to end without the real data.

    python tests/synthetic_archive.py --out work/smoke/synthetic.tgz --users 200 --seed 0

Values are random and carry no information about TabFormer.
"""
import argparse
import calendar
import io
import os
import sys
import tarfile

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from fgd.tabformer import HEADER  # noqa: E402


def rows(users, seed):
    rng = np.random.default_rng(seed)
    out = []
    for user in range(users):
        for card in range(int(rng.integers(1, 4))):
            for year in (2017, 2018):
                for month in range(1, 13):
                    days = calendar.monthrange(year, month)[1]
                    n = int(rng.integers(1, 60))
                    stamps = sorted((int(rng.integers(1, days + 1)), int(rng.integers(0, 1440))) for _ in range(n))
                    for day, minute in stamps:
                        cents = int(rng.lognormal(3.5, 1.0) * 100) * (-1 if rng.random() < 0.05 else 1)
                        sign = "-" if cents < 0 else ""
                        errors = '"Bad PIN,Technical Glitch"' if rng.random() < 0.01 else ""
                        out.append(f"{user},{card},{year},{month},{day},{minute // 60:02d}:{minute % 60:02d},"
                                   f"${sign}{abs(cents) // 100}.{abs(cents) % 100:02d},Swipe Transaction,"
                                   f"{int(rng.integers(-2**62, 2**62))},Town,CA,90000.0,{int(rng.integers(1000, 9999))},{errors},No")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--users", type=int, default=200)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    payload = ("\n".join([",".join(HEADER)] + rows(args.users, args.seed)) + "\n").encode()
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with tarfile.open(args.out, "x:gz") as tar:
        info = tarfile.TarInfo("card_transaction.v1.csv")
        info.size = len(payload)
        tar.addfile(info, io.BytesIO(payload))
    print(f"{args.out}: {payload.count(b'\n') - 1} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
