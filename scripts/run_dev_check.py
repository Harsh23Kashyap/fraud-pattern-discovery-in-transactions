"""Pre-seal discriminating-power check of the IDEAS.md design, on the development slice only.

    python scripts/run_dev_check.py --npz work/dev_slice.npz --summary results/baseline/run-001/dev-slice.json \\
        --out results/dev/run-001 --replicates 20 --per-template 3 --seed 20261202

Each replicate plants per-template bursts of each of the three templates on distinct random host
card-months, scores every unit with the five arms in both windows (card-month and card-day), and
records for each planted unit the probability of being in each arm's top k (ties at random). The
budget k scales the design's top 100 to the slice's size; 50 and 100 are reported as well.
"""
import argparse
import json
import os
import sys
import time

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))

from fgd import arms, features, plants, ranking, venn  # noqa: E402
from fgd.pool import Pool  # noqa: E402

TOTAL_CARD_MONTHS = 590_698
COHORT_PLANTED_UNITS = 900
PAIRS = (("A1", "B2"), ("A1", "A2"), ("B3", "B2"), ("B1", "B2"), ("A1", "B1"))
PAPER_LABEL = {"T1": "Double Machine-gun", "T2": "Penny Hunter", "T3": "Bursty Poster"}


def dev_budget(summary):
    n_dev = summary["card_months_all_rows"]
    return max(1, round(100 * n_dev / (TOTAL_CARD_MONTHS - n_dev)))


def seeds_for(seed, rep):
    gen = np.random.default_rng([seed, rep, 1])
    return int(gen.integers(2 ** 31)), int(gen.integers(2 ** 31))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--replicates", type=int, default=20)
    ap.add_argument("--per-template", type=int, default=3)
    ap.add_argument("--seed", type=int, default=20261202)
    args = ap.parse_args()
    os.chdir(PKG)
    os.makedirs(args.out, exist_ok=True)
    result_path = os.path.join(args.out, "dev-check.json")
    progress_path = os.path.join(args.out, "progress.jsonl")
    for p in (result_path, progress_path):
        if os.path.exists(p):
            sys.exit(f"refusing to overwrite {p}")
    open(progress_path, "x").close()
    started = time.time()
    summary = json.load(open(args.summary))
    k_dev = dev_budget(summary)
    budgets = sorted({k_dev, 50, 100})
    with np.load(args.npz) as z:
        rows = {k: z[k] for k in z.files}
    charges = features.charges_only(rows)
    pools = {"card-month": Pool(charges, "card-month"), "card-day": Pool(charges, "card-day")}
    cm = pools["card-month"]

    plant_records = []
    diagnostics = []
    for rep in range(args.replicates):
        rng = np.random.default_rng([args.seed, rep])
        seed_b1, seed_b2 = seeds_for(args.seed, rep)
        order = [t for t in plants.TEMPLATES for _ in range(args.per_template)]
        hosts = rng.choice(len(cm), size=len(order), replace=False)
        repl = {w: [] for w in pools}
        meta = []
        for template, host in zip(order, hosts):
            burst = plants.make_burst(template, rng)
            placed = plants.place_on_host(burst, cm.table["key"][host], rng)
            repl["card-month"].append(cm.unit_with(cm.table["key"][host], placed["ts_min"], placed["amount_cents"]))
            repl["card-day"].append(pools["card-day"].unit_with(placed["card_day_key"], placed["ts_min"], placed["amount_cents"]))
            meta.append({"template": template.name, "host_n": int(cm.table["n"][host]), "day": placed["day"]})
        for w, pool in pools.items():
            table, idx = pool.with_units(repl[w])
            scores, fitted, checks = arms.score_all(table, seed_b1, seed_b2, check_sklearn=(rep == 0))
            above = arms.above_line(table, fitted["MG-t"])
            is_plant = np.zeros(len(table["n"]), dtype=bool)
            is_plant[idx] = True
            probs = {k: {a: ranking.topk_probability(scores[a], k, idx) for a in arms.ARMS + ("V-MG-$", "V-Small-$")}
                     for k in budgets}
            for j, m in enumerate(meta):
                rec = {"replicate": rep, "window": w, **m, "n": int(table["n"][idx[j]]), "dg": int(table["dg"][idx[j]]),
                       "da": int(table["da"][idx[j]]), "median": float(table["median"][idx[j]]),
                       "below_MG-t_line": bool(scores["A1"][idx[j]] > 0)}
                for k in budgets:
                    rec[f"p_top{k}"] = {a: float(probs[k][a][j]) for a in probs[k]}
                plant_records.append(rec)
            diag = {"replicate": rep, "window": w, "units": int(len(table["n"])), "checks": checks,
                    "seeds": {"B1": seed_b1, "B2": seed_b2}, "lines": {h: {"C": fitted[h]["C"], "theta": fitted[h]["theta"]} for h in fitted}}
            for a in arms.ARMS:
                top = ranking.top_indices(scores[a], k_dev)
                diag[a] = {"share_top_above_MG-t_line": float(np.mean(above[top])),
                           "share_top_planted": float(np.mean(is_plant[top])),
                           "share_top_n_ge_p99": float(np.mean(table["n"][top] >= np.quantile(table["n"], 0.99)))}
            diagnostics.append(diag)
        with open(progress_path, "a") as f:
            f.write(json.dumps({"replicate": rep, "elapsed_s": round(time.time() - started, 1)}) + "\n")
        print(f"replicate {rep} done at {time.time() - started:.1f} s", flush=True)

    aggregate = {}
    for w in pools:
        recs = [r for r in plant_records if r["window"] == w]
        out = {"planted_units": len(recs), "recall": {}, "recall_by_template": {}, "paired": {}, "venn": {}}
        for k in budgets:
            key = f"p_top{k}"
            out["recall"][str(k)] = {a: float(np.mean([r[key][a] for r in recs])) for a in arms.ARMS}
            out["recall_by_template"][str(k)] = {
                t.name: {a: float(np.mean([r[key][a] for r in recs if r["template"] == t.name])) for a in arms.ARMS}
                for t in plants.TEMPLATES}
        key = f"p_top{k_dev}"
        for a, b in PAIRS:
            res = ranking.mcnemar_exact([r[key][a] >= 0.5 for r in recs], [r[key][b] >= 0.5 for r in recs])
            res["discordant_rate"] = res["discordant"] / len(recs)
            res["projected_discordant_at_900"] = res["discordant_rate"] * COHORT_PLANTED_UNITS
            out["paired"][f"{a} vs {b}"] = res
        for t in plants.TEMPLATES:
            sub = [r for r in recs if r["template"] == t.name]
            s1, s2, s3 = (np.array([r[key][a] >= 0.5 for r in sub]) for a in ("A1", "V-MG-$", "V-Small-$"))
            out["venn"][t.name] = float(np.mean(venn.labels(s1, s2, s3)[PAPER_LABEL[t.name]]))
        out["share_planted_below_MG-t_line"] = float(np.mean([r["below_MG-t_line"] for r in recs]))
        rec_k = out["recall"][str(k_dev)]
        a1_t = out["recall_by_template"][str(k_dev)]
        out["criteria"] = [
            {"criterion": "no ceiling: not every arm finds at least 95% of planted units",
             "ok": not all(v >= 0.95 for v in rec_k.values())},
            {"criterion": "no floor: at least one arm finds 5% or more", "ok": any(v >= 0.05 for v in rec_k.values())},
            {"criterion": "A1 and B2 disagree on enough units: projected discordant pairs at 900 planted units at least 20",
             "ok": out["paired"]["A1 vs B2"]["projected_discordant_at_900"] >= 20},
            {"criterion": "planted units sit below the MG-t line (top-left) in at least 90% of cases",
             "ok": out["share_planted_below_MG-t_line"] >= 0.90},
            {"criterion": "paper's ordering under A1: T1 and T2 recalled at least as often as T3",
             "ok": a1_t["T1"]["A1"] >= a1_t["T3"]["A1"] and a1_t["T2"]["A1"] >= a1_t["T3"]["A1"]},
        ]
        aggregate[w] = out

    result = {"budget_dev": k_dev, "budgets": budgets, "replicates": args.replicates, "per_template": args.per_template,
              "seed": args.seed, "aggregate": aggregate, "diagnostics": diagnostics, "plants": plant_records,
              "seconds": round(time.time() - started, 1)}
    with open(result_path, "x") as f:
        json.dump(result, f, indent=1)
        f.write("\n")
    for w, out in aggregate.items():
        print(w, "recall at", k_dev, json.dumps({a: round(v, 3) for a, v in out["recall"][str(k_dev)].items()}))
        for c in out["criteria"]:
            print(f"  [{'ok' if c['ok'] else 'FAIL'}] {c['criterion']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
