"""Look into the baseline items that fell outside tolerance, on the development slice only.

    python scripts/investigate_fidelity.py --npz work/dev_slice.npz --summary results/baseline/run-001/dev-slice.json \\
        --dev-check results/dev/run-001/dev-check.json --out results/baseline/investigation-001

Four parts, all descriptive:
  run_time      CPU time of each part of the feature and heatmap step, and of plain numpy sorts of random
                integers, at 0.2M to 4.4M rows, to see where the slope above linear comes from;
  clock         distinct gaps per card-month under random timing at a one-minute clock, against the slice;
  marking       the case-card labels under two changes to the stand-in rules (Small-$ marked only among
                units with at least 10 transactions; amounts that use each printed value once first);
  arm_tops      the units each arm puts in its top k in the first replicate of the dev check, rebuilt with
                the same random draws and checked against the plants recorded there.
"""
import argparse
import json
import os
import sys
import time

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))

from fgd import arms, features, heatmap, plants, ranking, venn  # noqa: E402
from fgd.pool import Pool  # noqa: E402

TOTAL_CARD_MONTHS = 590_698
PAPER_LABEL = {"T1": "Double Machine-gun", "T2": "Penny Hunter", "T3": "Bursty Poster"}


def dev_budget(summary):
    n_dev = summary["card_months_all_rows"]
    return max(1, round(100 * n_dev / (TOTAL_CARD_MONTHS - n_dev)))


def cpu(fn, repeats):
    best = float("inf")
    for _ in range(repeats):
        c0 = time.process_time()
        fn()
        best = min(best, time.process_time() - c0)
    return best


def slope(sizes, times):
    return float(np.polyfit(np.log2(sizes), np.log2(times), 1)[0])


def run_time(charges, sizes, repeats, rng):
    cid = features.card_ids(charges["user"], charges["card"])
    cards, counts = np.unique(cid, return_counts=True)
    order = rng.permutation(len(cards))
    out = {"sizes": sizes, "parts": {}}
    parts = {k: [] for k in ("keys", "sort_rows", "gaps_amounts_median", "cells", "whole_step",
                             "numpy_argsort_random", "numpy_lexsort_random_pair")}
    for size in sizes:
        take = order[: np.searchsorted(np.cumsum(counts[order]), size) + 1]
        idx = rng.permutation(np.flatnonzero(np.isin(cid, cards[take]))[:size])
        r = {k: charges[k][idx] for k in ("user", "card", "year", "month", "ts_min", "amount_cents")}
        keys = features.unit_keys(r["user"], r["card"], r["year"], r["month"], r["ts_min"], "card-month")
        table = features.compute(keys, r["ts_min"], r["amount_cents"])
        parts["keys"].append(cpu(lambda: features.unit_keys(r["user"], r["card"], r["year"], r["month"], r["ts_min"], "card-month"), repeats))
        parts["sort_rows"].append(cpu(lambda: np.lexsort((r["ts_min"], keys)), repeats))
        whole_compute = cpu(lambda: features.compute(keys, r["ts_min"], r["amount_cents"]), repeats)
        parts["gaps_amounts_median"].append(max(whole_compute - parts["sort_rows"][-1], 0.0))
        parts["cells"].append(cpu(lambda: [heatmap.cells(table, h) for h in ("MG-t", "MG-$", "Small-$")], repeats))
        parts["whole_step"].append(cpu(lambda: [heatmap.cells(features.table(r, "card-month"), h) for h in ("MG-t", "MG-$", "Small-$")], repeats))
        a = rng.integers(0, 2 ** 62, size)
        b = rng.integers(0, 2 ** 62, size)
        parts["numpy_argsort_random"].append(cpu(lambda: np.argsort(a, kind="stable"), repeats))
        parts["numpy_lexsort_random_pair"].append(cpu(lambda: np.lexsort((a, b)), repeats))
        print(f"run_time rows {size}: whole step {parts['whole_step'][-1]:.3f} s", flush=True)
    core = [i for i, s in enumerate(sizes) if 400_000 <= s <= 3_200_000]
    for k, v in parts.items():
        out["parts"][k] = {"cpu_min_s": v, "slope_0.4M_to_3.2M": slope([sizes[i] for i in core], [v[i] for i in core]),
                           "slope_all_sizes": slope(sizes, v)}
    return out


def clock(table, minute_weights, rng, sims=400):
    """Median dg/(n-1) for n random times in a 30-day month at a one-minute clock, uniform or with the slice's time-of-day mix."""
    rows = []
    ratio = np.where(table["n"] >= 2, table["dg"] / np.maximum(table["n"] - 1, 1), np.nan)
    for n in (10, 20, 40, 80, 120, 160, 240, 320, 400):
        sim = {}
        for name, weights in (("uniform", None), ("slice time of day", minute_weights)):
            vals = []
            for _ in range(sims):
                day = rng.integers(0, 30, n)
                minute = rng.choice(1440, size=n, p=weights) if weights is not None else rng.integers(0, 1440, n)
                ts = np.sort(day * 1440 + minute)
                vals.append(len(np.unique(np.diff(ts))) / (n - 1))
            sim[name] = float(np.median(vals))
        near = (table["n"] >= n * 0.9) & (table["n"] <= n * 1.1)
        rows.append({"n": n, "simulated_median_ratio": sim, "slice_units": int(near.sum()),
                     "slice_median_ratio": float(np.nanmedian(ratio[near])) if near.any() else None})
    return rows


def rank_excluding(sorted_ref, excluded, s, k):
    """As ranking.rank_against, with the host's own natural unit taken out of the reference."""
    above = len(sorted_ref) - np.searchsorted(sorted_ref, s, side="right")
    tied = np.searchsorted(sorted_ref, s, side="right") - np.searchsorted(sorted_ref, s, side="left")
    if excluded is not None:
        above -= int(excluded > s)
        tied -= int(excluded == s)
    return float(np.clip((k - above) / (tied + 1), 0.0, 1.0))


def marking(pools, fitted, k, plants_per_template, seed):
    out = {}
    for variant, small_min_n, draw in (("as in the baseline", 1, "with-replacement"),
                                       ("Small-$ marked only among units with n >= 10", 10, "with-replacement"),
                                       ("amounts use each printed value once first", 1, "printed-first"),
                                       ("both changes", 10, "printed-first")):
        rng = np.random.default_rng(seed)
        nat, nat_sorted = {}, {}
        for w, p in pools.items():
            nat[w], nat_sorted[w] = {}, {}
            for h in arms.HEATMAPS:
                s = arms.heatmap_score(p.table, h, fitted[w][h])
                if h == "Small-$":
                    s = np.where(p.table["n"] >= small_min_n, s, 0.0)
                nat[w][h] = s
                nat_sorted[w][h] = np.sort(s)
        cm = pools["card-month"]
        res = {}
        for template in plants.TEMPLATES:
            hosts = rng.choice(len(cm), size=plants_per_template, replace=False)
            marks = {w: [] for w in pools}
            for host in hosts:
                burst = plants.make_burst(template, rng, amount_draw=draw)
                placed = plants.place_on_host(burst, cm.table["key"][host], rng)
                units = {"card-month": (int(host), cm.unit_with(cm.table["key"][host], placed["ts_min"], placed["amount_cents"])[1]),
                         "card-day": pools["card-day"].unit_with(placed["card_day_key"], placed["ts_min"], placed["amount_cents"])}
                for w, (idx, unit) in units.items():
                    one = {kk: np.asarray([v]) for kk, v in unit.items()}
                    flags = []
                    for h in arms.HEATMAPS:
                        s = float(arms.heatmap_score(one, h, fitted[w][h])[0])
                        if h == "Small-$" and unit["n"] < small_min_n:
                            s = 0.0
                        excluded = float(nat[w][h][idx]) if idx >= 0 else None
                        flags.append(rank_excluding(nat_sorted[w][h], excluded, s, k) >= 0.5)
                    marks[w].append(flags)
            res[template.name] = {}
            for w, f in marks.items():
                f = np.asarray(f)
                lab = venn.labels(f[:, 0], f[:, 1], f[:, 2])
                res[template.name][w] = {"share_paper_label": float(np.mean(lab[PAPER_LABEL[template.name]])),
                                         "share_marked": {h: float(np.mean(f[:, i])) for i, h in enumerate(arms.HEATMAPS)}}
        out[variant] = res
        print(f"marking [{variant}]", {t: round(r["card-month"]["share_paper_label"], 2) for t, r in res.items()}, flush=True)
    return out


def arm_tops(pools, k, dev_check):
    seed, per_template = dev_check["seed"], dev_check["per_template"]
    rng = np.random.default_rng([seed, 0])
    gen = np.random.default_rng([seed, 0, 1])
    seed_b1, seed_b2 = int(gen.integers(2 ** 31)), int(gen.integers(2 ** 31))
    cm = pools["card-month"]
    order = [t for t in plants.TEMPLATES for _ in range(per_template)]
    hosts = rng.choice(len(cm), size=len(order), replace=False)
    repl = {w: [] for w in pools}
    for template, host in zip(order, hosts):
        burst = plants.make_burst(template, rng)
        placed = plants.place_on_host(burst, cm.table["key"][host], rng)
        repl["card-month"].append(cm.unit_with(cm.table["key"][host], placed["ts_min"], placed["amount_cents"]))
        repl["card-day"].append(pools["card-day"].unit_with(placed["card_day_key"], placed["ts_min"], placed["amount_cents"]))
    out = {}
    for w, pool in pools.items():
        table, idx = pool.with_units(repl[w])
        recorded = [p for p in dev_check["plants"] if p["replicate"] == 0 and p["window"] == w]
        same = all(int(table["n"][i]) == p["n"] and int(table["dg"][i]) == p["dg"] and int(table["da"][i]) == p["da"]
                   for i, p in zip(idx, recorded))
        scores, fitted, _ = arms.score_all(table, seed_b1, seed_b2)
        planted = np.zeros(len(table["n"]), dtype=bool)
        planted[idx] = True
        p99 = float(np.quantile(table["n"], 0.99))
        w_out = {"matches_recorded_replicate_0": bool(same), "n_p99": p99, "arms": {}}
        for a in arms.ARMS:
            top = ranking.top_indices(scores[a], k)
            nat = top[~planted[top]]
            w_out["arms"][a] = {
                "planted_in_top": int(planted[top].sum()),
                "natural_units": [{"n": int(table["n"][i]), "dg": int(table["dg"][i]), "da": int(table["da"][i]),
                                   "median": float(table["median"][i])} for i in nat],
                "natural_n_median": float(np.median(table["n"][nat])) if len(nat) else None,
                "natural_median_amount_median": float(np.median(table["median"][nat])) if len(nat) else None,
                "natural_share_n_ge_p99": float(np.mean(table["n"][nat] >= p99)) if len(nat) else None,
                "natural_share_n_le_3": float(np.mean(table["n"][nat] <= 3)) if len(nat) else None,
            }
        out[w] = w_out
        print(f"arm_tops {w}: replicate 0 rebuilt {'exactly' if same else 'WITH DIFFERENCES'}", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--dev-check", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=20261203)
    args = ap.parse_args()
    os.chdir(PKG)
    os.makedirs(args.out, exist_ok=True)
    path = os.path.join(args.out, "investigation.json")
    if os.path.exists(path):
        sys.exit(f"refusing to overwrite {path}")
    started = time.time()
    summary = json.load(open(args.summary))
    dev_check = json.load(open(args.dev_check))
    k = dev_budget(summary)
    with np.load(args.npz) as z:
        rows = {kk: z[kk] for kk in z.files}
    charges = features.charges_only(rows)
    rng = np.random.default_rng(args.seed)
    result = {"budget": k, "seed": args.seed}
    result["run_time"] = run_time(charges, [200_000, 400_000, 800_000, 1_600_000, 3_200_000, 4_400_000], 5, rng)
    pools = {"card-month": Pool(charges, "card-month"), "card-day": Pool(charges, "card-day")}
    minute_counts = np.bincount(charges["minute"], minlength=1440).astype(float)
    result["clock"] = clock(pools["card-month"].table, minute_counts / minute_counts.sum(), rng)
    fitted = {w: arms.fit_lines(p.table) for w, p in pools.items()}
    result["marking"] = marking(pools, fitted, k, 100, args.seed)
    result["arm_tops"] = arm_tops(pools, k, dev_check)
    result["seconds"] = round(time.time() - started, 1)
    with open(path, "x") as f:
        json.dump(result, f, indent=1)
        f.write("\n")
    for part, v in result["run_time"]["parts"].items():
        print(f"slope {part}: {v['slope_0.4M_to_3.2M']:.3f} (0.4M to 3.2M), {v['slope_all_sizes']:.3f} (all sizes)")
    for r in result["clock"]:
        print("clock", r)
    print(f"done in {result['seconds']} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
