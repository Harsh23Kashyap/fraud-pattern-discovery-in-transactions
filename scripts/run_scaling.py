"""Run time of the FRAUDGUESS-D feature and heatmap step against input size (the shape of the paper's Figure 3).

    python scripts/run_scaling.py --npz work/dev_slice.npz --out results/baseline/run-001 \\
        --sizes 400000 800000 1600000 3200000 --repeats 5 --seed 20261201

Each size takes whole cards of the development slice in a seeded random order until it has enough
rows, cuts to the exact size and shuffles the rows. The timed step goes from unsorted rows to the
card-month features and the three heatmaps' cells; reading the archive is not timed. CPU time of
this process is the measure (time.process_time), the minimum over the repeats is kept, and sizes
run in a fresh random order in each repeat.
"""
import argparse
import json
import os
import platform
import sys
import time

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))

from fgd import features, heatmap  # noqa: E402


def subset(charges, size, rng):
    cid = features.card_ids(charges["user"], charges["card"])
    cards, counts = np.unique(cid, return_counts=True)
    order = rng.permutation(len(cards))
    take = order[: np.searchsorted(np.cumsum(counts[order]), size) + 1]
    rows = np.flatnonzero(np.isin(cid, cards[take]))
    if len(rows) < size:
        raise ValueError(f"only {len(rows)} rows for size {size}")
    rows = rng.permutation(rows[:size])
    return {k: charges[k][rows] for k in ("user", "card", "year", "month", "ts_min", "amount_cents")}


def step(rows):
    table = features.table(rows, "card-month")
    return [heatmap.cells(table, h)["units"] for h in ("MG-t", "MG-$", "Small-$")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--sizes", type=int, nargs="+", default=[400_000, 800_000, 1_600_000, 3_200_000])
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--seed", type=int, default=20261201)
    args = ap.parse_args()
    os.chdir(PKG)
    os.makedirs(args.out, exist_ok=True)
    path = os.path.join(args.out, "scaling.json")
    if os.path.exists(path):
        sys.exit(f"refusing to overwrite {path}")
    with np.load(args.npz) as z:
        rows = {k: z[k] for k in z.files}
    charges = features.charges_only(rows)
    rng = np.random.default_rng(args.seed)
    inputs = {size: subset(charges, size, rng) for size in args.sizes}
    step(inputs[args.sizes[0]])

    runs = []
    for rep in range(args.repeats):
        for size in rng.permutation(args.sizes):
            size = int(size)
            c0, w0 = time.process_time(), time.perf_counter()
            units = step(inputs[size])
            runs.append({"repeat": rep, "rows": size, "cpu_s": time.process_time() - c0,
                         "wall_s": time.perf_counter() - w0, "units_on_heatmaps": units})
            print(f"repeat {rep} rows {size}: cpu {runs[-1]['cpu_s']:.3f} s", flush=True)

    per_size = {}
    for size in args.sizes:
        cpu = sorted(r["cpu_s"] for r in runs if r["rows"] == size)
        wall = sorted(r["wall_s"] for r in runs if r["rows"] == size)
        per_size[str(size)] = {"cpu_min_s": cpu[0], "cpu_median_s": float(np.median(cpu)), "wall_min_s": wall[0]}
    x = np.log2(np.asarray(args.sizes, dtype=float))
    y = np.log2([per_size[str(s)]["cpu_min_s"] for s in args.sizes])
    slope = float(np.polyfit(x, y, 1)[0])
    paper = [40.0, 95.0, 240.0, 575.0]
    paper_slope = float(np.polyfit(np.log2([4e5, 8e5, 1.6e6, 3.2e6]), np.log2(paper), 1)[0])
    result = {
        "sizes": args.sizes, "repeats": args.repeats, "seed": args.seed, "runs": runs, "per_size": per_size,
        "loglog_slope_cpu_min": slope, "ratio_per_doubling": 2 ** slope,
        "paper_reading_s": dict(zip(["400000", "800000", "1600000", "3200000"], paper)),
        "paper_reading_note": "read off Figure 3 by eye; approximate",
        "paper_loglog_slope": paper_slope, "paper_ratio_per_doubling": 2 ** paper_slope,
        "criteria": [
            {"criterion": "log-log slope of CPU time against rows between 0.85 and 1.35", "value": slope,
             "within_tolerance": 0.85 <= slope <= 1.35},
            {"criterion": "3.2M rows in under 600 s (the paper's 10 minutes)",
             "value": per_size.get("3200000", {}).get("cpu_min_s"),
             "within_tolerance": per_size.get("3200000", {}).get("cpu_min_s", float("inf")) < 600},
        ],
        "machine": platform.machine(), "macos": platform.mac_ver()[0], "python": platform.python_version(),
        "numpy": np.__version__,
    }
    with open(path, "x") as f:
        json.dump(result, f, indent=1)
        f.write("\n")
    print(f"slope {slope:.3f} (paper reading {paper_slope:.3f}); ratio per doubling {2 ** slope:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
