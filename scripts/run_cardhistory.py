"""The CardHistory-Fraud secondary test bed (PROTOCOL.md, Secondary measures), descriptive only.

    python scripts/run_cardhistory.py --inputs environment/inputs.json --out results/extension/run-001

Refuses to start unless the seal holds and every CardHistory-Fraud file matches its pinned sha256.
Reads the cohort users' charges (same split rule as TabFormer), builds card-month features at the
one-minute clock, and scores them with every arm in both populations over several forest seeds. Labels
are joined only to measure the rankings: for each arm, the expected share of its top k that holds a
card-testing burst, any fraud, IBM's original fraud, or a legit look-alike, and the R-precision of
burst card-months. Writes cardhistory.json in exclusive mode.
"""
import argparse
import json
import os
import sys
import time

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))

from fgd import arms, cardhistory, clock, features, protocol, ranking, seal, split, study  # noqa: E402

FLAGS = ("burst", "fraud", "ibm_fraud", "look_alike")


def expected_hits(scores, k, flagged):
    idx = np.flatnonzero(flagged)
    return float(ranking.topk_probability(scores, k, idx).sum()) if len(idx) else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=protocol.CARDHISTORY_SEED)
    ap.add_argument("--seed-replicates", type=int, default=protocol.CARDHISTORY_SEED_REPLICATES)
    ap.add_argument("--k", type=int, default=protocol.K)
    args = ap.parse_args()
    os.chdir(PKG)
    sealed = seal.require(PKG, must_cover=seal.runner_files(PKG, "scripts/run_cardhistory.py"))
    out_path = os.path.join(args.out, "cardhistory.json")
    seal.refuse_existing(out_path)
    with open(args.inputs) as f:
        spec = json.load(f)["cardhistory_fraud"]
    parts = sorted(p for p in spec["files"] if p.startswith("data/part-"))
    paths = [os.path.join(spec["root"], p) for p in parts]
    for rel, path in zip(parts, paths):
        if seal.sha256(path) != spec["files"][rel]["sha256"]:
            sys.exit(f"{path}: sha256 does not match {args.inputs}")
    started = time.time()
    rows, labels, read_stats = cardhistory.read(paths, split.is_cohort)
    rows, labels = cardhistory.charges_only(rows, labels)
    table = features.table(rows, "card-month")
    flags = cardhistory.unit_flags(rows, labels, table, "card-month")
    lut = clock.expected_distinct_gaps(int(table["n"].max()), clock.WINDOW_MINUTES["card-month"])
    result = {"label": "actual local execution, CardHistory-Fraud cohort users, descriptive", "sealed": sealed,
              "revision": spec["revision"], "read": read_stats, "charge_rows": int(len(rows["ts_min"])),
              "card_months": int(len(table["key"])), "k": args.k, "seed": args.seed,
              "seed_replicates": args.seed_replicates, "populations": {}}
    for population, min_n in study.POPULATIONS.items():
        eligible = table["n"] >= min_n
        sub = {name: v[eligible] for name, v in table.items()}
        f_sub = {name: v[eligible] for name, v in flags.items()}
        positives = int(f_sub["burst"].sum())
        pop = {"units": int(eligible.sum()), "units_with": {name: int(v.sum()) for name, v in f_sub.items()},
               "per_seed": []}
        for s in range(args.seed_replicates):
            seed_b1, seed_b2 = study.forest_seeds(args.seed, "cardhistory", s)
            scores, fitted, cpu = arms.score_extension(sub, seed_b1, seed_b2, lut)
            one = {"seeds": {"B1": seed_b1, "B2": seed_b2}, "cpu_s": cpu, "arms": {}}
            for a in arms.EXTENSION_ARMS:
                m = {f"{name}_share_at_k": expected_hits(scores[a], args.k, f_sub[name]) / args.k for name in FLAGS}
                m["burst_r_precision"] = expected_hits(scores[a], positives, f_sub["burst"]) / positives if positives else None
                one["arms"][a] = m
            pop["per_seed"].append(one)
            print(f"{population} seed replicate {s} done ({time.time() - started:.0f} s)", flush=True)
        pop["mean_over_seeds"] = {a: {metric: float(np.mean([one["arms"][a][metric] for one in pop["per_seed"]]))
                                      for metric in pop["per_seed"][0]["arms"][a] if pop["per_seed"][0]["arms"][a][metric] is not None}
                                  for a in arms.EXTENSION_ARMS}
        result["populations"][population] = pop
    result["seconds"] = round(time.time() - started, 1)
    with seal.new_file(out_path) as f:
        json.dump(result, f, indent=1)
        f.write("\n")
    for population, pop in result["populations"].items():
        print(population, json.dumps({a: round(v["burst_share_at_k"], 3) for a, v in pop["mean_over_seeds"].items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
