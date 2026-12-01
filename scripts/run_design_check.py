"""Pre-seal design check of the protocol's design, on the development slice only.

    python scripts/run_design_check.py --npz work/dev_slice.npz --summary results/baseline/run-001/dev-slice.json \\
        --out results/dev/run-002 --replicates 40 --card-day-replicates 10 --random-replicates 20 \\
        --per-template 3 --seed 20261206

Runs the same replicate code as the sealed runner (src/fgd/study.py) at the slice's budget, then checks
the discriminating-power criteria on the primary evaluation and estimates what the cohort run needs:
the spread of replicate differences, the number of replicates for the stated precision, and run time.
It refuses any arrays other than the development slice's (file sha256 in the slice summary), so it
cannot touch the evaluation cohort.
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))

from fgd import arms, features, plants, seal, split, stats, study  # noqa: E402
from fgd.pool import Pool  # noqa: E402

TOTAL_CARD_MONTHS = 590_698
COHORT_PER_TEMPLATE = 10
COHORT_PLANTED_FLOOR = 900
Z_TWO_SIDED, Z_POWER_80 = 1.959964, 0.841621
Z_ONE_SIDED_80 = 1.281552


def dev_budget(summary):
    n_dev = summary["card_months_all_rows"]
    return max(1, round(100 * n_dev / (TOTAL_CARD_MONTHS - n_dev)))


def replicates_needed(between, within, units_per_replicate, z):
    """Replicates whose mean difference has a standard error of at most MARGIN / z."""
    var_rep = between + within / units_per_replicate
    return math.ceil(var_rep * (z / stats.MARGIN) ** 2)


def projection(rows, units_cohort):
    diff = [100 * (r["p"]["A1"] - r["p"]["B2"]) for r in rows]
    reps = [r["replicate"] for r in rows]
    vc = stats.variance_components(reps, diff)
    disc = np.mean([(r["p"]["A1"] >= 0.5) != (r["p"]["B2"] >= 0.5) for r in rows])
    within_null = 100 ** 2 * disc
    out = {"variance_components_points2": vc, "discordant_rate": float(disc),
           "within_variance_if_no_difference_points2": float(within_null)}
    for label, within in (("observed", vc["within"]), ("no difference, same discordance", max(vc["within"], within_null))):
        var30 = vc["between"] + within / units_cohort
        out[label] = {
            "sd_replicate_mean_at_cohort_points": math.sqrt(var30),
            "replicates_for_80pct_power_at_5_points": replicates_needed(vc["between"], within, units_cohort, Z_TWO_SIDED + Z_POWER_80),
            "replicates_for_80pct_chance_of_a_tie_when_equal": replicates_needed(vc["between"], within, units_cohort, Z_TWO_SIDED + Z_ONE_SIDED_80)}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--replicates", type=int, default=40)
    ap.add_argument("--card-day-replicates", type=int, default=10)
    ap.add_argument("--random-replicates", type=int, default=20)
    ap.add_argument("--per-template", type=int, default=3)
    ap.add_argument("--seed", type=int, default=20261206)
    args = ap.parse_args()
    os.chdir(PKG)
    jsonl = os.path.join(args.out, "replicates.jsonl")
    result_path = os.path.join(args.out, "design-check.json")
    seal.refuse_existing(jsonl, result_path)
    with open(args.summary) as f:
        summary = json.load(f)
    if seal.sha256(args.npz) != summary["npz_sha256"]:
        sys.exit(f"{args.npz} is not the development slice recorded in {args.summary}")
    started = time.time()
    with np.load(args.npz) as z:
        rows = {k: z[k] for k in z.files}
    if not all(split.is_dev(str(int(u))) for u in np.unique(rows["user"])):
        sys.exit("a user outside the development slice is in the arrays")
    k = dev_budget(summary)
    charges = features.charges_only(rows)
    pools = {"card-month": Pool(charges, "card-month"), "card-day": Pool(charges, "card-day")}
    luts = study.clock_luts(pools)
    setup_s = time.time() - started
    records = []
    with seal.new_file(jsonl) as f:
        for kind, r, evaluations in study.schedule(args.replicates, args.card_day_replicates, args.random_replicates):
            t0 = time.time()
            rec = study.run_replicate(pools, kind, r, evaluations, args.per_template, k, args.seed, luts)
            rec["wall_s"] = round(time.time() - t0, 3)
            f.write(json.dumps(rec) + "\n")
            f.flush()
            records.append(rec)
            print(f"{kind} {r} done in {rec['wall_s']} s", flush=True)

    result = {"label": "pre-seal design check, development slice only", "budget": k, "seed": args.seed,
              "replicates": args.replicates, "card_day_replicates": args.card_day_replicates,
              "random_replicates": args.random_replicates, "per_template": args.per_template,
              "units": {w: len(p) for w, p in pools.items()}, "setup_s": round(setup_s, 1), "evaluations": {}}
    cohort_units = 3 * COHORT_PER_TEMPLATE
    for kind, window, population in (("lockstep", "card-month", "n>=10"), ("lockstep", "card-month", "all"),
                                     ("lockstep", "card-day", "n>=10"), ("random", "card-month", "n>=10")):
        prow = study.planted_rows(records, kind, window, population)
        if not prow:
            continue
        reps = [r["replicate"] for r in prow]
        ev = {"planted_units": len(prow), "recall_points": {}, "recall_by_template_points": {}}
        for a in arms.EXTENSION_ARMS:
            ev["recall_points"][a] = stats.recall(reps, [r["p"][a] for r in prow], args.seed)
            ev["recall_by_template_points"][a] = {
                t.name: float(100 * np.mean([r["p"][a] for r in prow if r["template"] == t.name])) for t in plants.TEMPLATES}
        for first, second in (("A1", "B2"), ("B3", "B2"), ("A1", "B3"), ("A3", "A1"), ("B2", "B1"), ("A1", "A2")):
            res = stats.paired(reps, [r["p"][first] for r in prow], [r["p"][second] for r in prow], args.seed)
            res["category"] = stats.classify(res)
            ev[f"{first} vs {second}"] = res
        ev["share_below_MG-t_line"] = float(np.mean([r["score"]["A1"] > 0 for r in prow]))
        ev["venn_paper_label_share"] = {
            t.name: float(np.mean([study.PAPER_LABEL[t.name] in r["venn_labels"] for r in prow if r["template"] == t.name]))
            for t in plants.TEMPLATES}
        evs = [e for rec in records if rec["kind"] == kind for e in rec["evaluations"]
               if e["window"] == window and e["population"] == population]
        ev["units_mean"] = float(np.mean([e["units"] for e in evs]))
        ev["composition_mean"] = {a: {c: float(np.mean([e["composition"][a][c] for e in evs])) for c in evs[0]["composition"][a]}
                                  for a in arms.EXTENSION_ARMS}
        ev["cpu_s_mean"] = {part: float(np.mean([e["cpu_s"][part] for e in evs])) for part in evs[0]["cpu_s"]}
        if kind == "lockstep" and population == "n>=10":
            rec_k = {a: ev["recall_points"][a]["recall_points"] for a in arms.EXTENSION_ARMS}
            a1 = ev["recall_by_template_points"]["A1"]
            projected = ev["A1 vs B2"]["discordant"] / len(prow) * COHORT_PLANTED_FLOOR
            ev["criteria"] = [
                {"criterion": "no ceiling: not every arm finds at least 95% of planted units", "ok": not all(v >= 95 for v in rec_k.values())},
                {"criterion": "no floor: at least one arm finds 5% or more", "ok": any(v >= 5 for v in rec_k.values())},
                {"criterion": "A1 and B2 discordant units projected to 900 planted units at least 20",
                 "ok": projected >= stats.DISCORDANT_FLOOR, "projected": projected},
                {"criterion": "planted units below the MG-t line in at least 90% of cases", "ok": ev["share_below_MG-t_line"] >= 0.90},
                {"criterion": "paper's ordering under A1: T1 and T2 recalled at least as often as T3",
                 "ok": a1["T1"] >= a1["T3"] and a1["T2"] >= a1["T3"]}]
            if window == "card-month":
                ev["projection_to_cohort"] = projection(prow, cohort_units)
        result["evaluations"][f"{kind}, {window}, {population}"] = ev
    walls = {kind: [rec["wall_s"] for rec in records if rec["kind"] == kind] for kind in ("lockstep", "random")}
    result["wall_s_per_replicate_mean"] = {kind: float(np.mean(v)) for kind, v in walls.items() if v}
    result["seconds"] = round(time.time() - started, 1)
    with seal.new_file(result_path) as f:
        json.dump(result, f, indent=1)
        f.write("\n")
    primary = result["evaluations"]["lockstep, card-month, n>=10"]
    print("primary evaluation recall:", json.dumps({a: round(v["recall_points"], 1) for a, v in primary["recall_points"].items()}))
    for c in primary["criteria"]:
        print(f"  [{'ok' if c['ok'] else 'FAIL'}] {c['criterion']}")
    print(json.dumps(primary["projection_to_cohort"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
