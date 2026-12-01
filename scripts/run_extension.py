"""The sealed extension run on the evaluation cohort (PROTOCOL.md, Methods).

    python scripts/run_extension.py --npz work/extension-cohort.npz \\
        --cohort-summary results/extension/cohort-001/cohort.json --out results/extension/run-001

Refuses to start unless the seal holds and covers this script, src/fgd and the lockfile, and unless
the arrays match the cohort summary and hold cohort users only. Writes replicates.jsonl, one line per
replicate as it finishes (the raw output and the progress record), then extension.json; both are
created in exclusive mode. Settings default to src/fgd/protocol.py, and any other value is recorded
as a deviation from the protocol.
"""
import argparse
import json
import os
import sys
import time

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))

from fgd import cohort, features, protocol, seal, split, study  # noqa: E402
from fgd.pool import Pool  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz", required=True)
    ap.add_argument("--cohort-summary", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=protocol.SEED)
    ap.add_argument("--k", type=int, default=protocol.K)
    ap.add_argument("--per-template", type=int, default=protocol.PER_TEMPLATE)
    ap.add_argument("--replicates", type=int, default=protocol.REPLICATES)
    ap.add_argument("--all-units-replicates", type=int, default=protocol.ALL_UNITS_REPLICATES)
    ap.add_argument("--card-day-replicates", type=int, default=protocol.CARD_DAY_REPLICATES)
    ap.add_argument("--random-replicates", type=int, default=protocol.RANDOM_REPLICATES)
    args = ap.parse_args()
    os.chdir(PKG)
    sealed = seal.require(PKG, must_cover=seal.runner_files(PKG, "scripts/run_extension.py"))
    jsonl = os.path.join(args.out, "replicates.jsonl")
    result_path = os.path.join(args.out, "extension.json")
    seal.refuse_existing(jsonl, result_path)
    started = time.time()
    rows, summary = cohort.load(args.npz, args.cohort_summary, split.is_cohort)
    settings = {"seed": args.seed, "k": args.k, "per_template": args.per_template, "replicates": args.replicates,
                "all_units_replicates": args.all_units_replicates, "card_day_replicates": args.card_day_replicates,
                "random_replicates": args.random_replicates}
    charges = features.charges_only(rows)
    pools = {"card-month": Pool(charges, "card-month")}
    if args.card_day_replicates:
        pools["card-day"] = Pool(charges, "card-day")
    luts = study.clock_luts(pools)
    setup_s = time.time() - started
    plan = study.schedule(args.replicates, args.card_day_replicates, args.random_replicates, args.all_units_replicates)
    with seal.new_file(jsonl) as f:
        for kind, r, evaluations in plan:
            t0 = time.time()
            rec = study.run_replicate(pools, kind, r, evaluations, args.per_template, args.k, args.seed, luts)
            rec["wall_s"] = round(time.time() - t0, 3)
            f.write(json.dumps(rec) + "\n")
            f.flush()
            print(f"{kind} replicate {r} done in {rec['wall_s']} s ({time.time() - started:.0f} s elapsed)", flush=True)
    result = {
        "label": "actual local execution on the evaluation cohort", "sealed": sealed, "settings": settings,
        "deviations_from_protocol": protocol.deviations(settings),
        "cohort_summary": args.cohort_summary, "cohort_arrays_sha256": summary["arrays_sha256"],
        "units": {w: len(p) for w, p in pools.items()}, "plan": [[kind, r, ev] for kind, r, ev in plan],
        "clock_lut": {w: [float(v) for v in lut] for w, lut in luts.items()},
        "replicates_file": jsonl, "replicates_sha256": seal.sha256(jsonl),
        "setup_s": round(setup_s, 1), "seconds": round(time.time() - started, 1)}
    with seal.new_file(result_path) as f:
        json.dump(result, f, indent=1)
        f.write("\n")
    print(f"done: {len(plan)} replicates in {result['seconds']} s; deviations: {result['deviations_from_protocol'] or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
