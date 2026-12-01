"""FRAUDGUESS-D on the development slice, checked against the tolerances in BASELINE_FIDELITY.md.

    python scripts/run_baseline.py --npz work/dev_slice.npz --summary results/baseline/run-001/dev-slice.json \\
        --out results/baseline/run-001 --plants-per-template 100 --seed 20261201

Computes the four features per card-month (primary) and per card-day, plus two sensitivity variants
(refunds kept with their sign; zero gaps dropped), draws the three heatmaps, evaluates the shape
criteria, fits the heatmap lines, and places bursts built from the paper's three case cards on random
host card-months to see where they land and which Venn label they get. Each burst is ranked against
the natural units only, as the paper's single-card examples are.
"""
import argparse
import json
import os
import sys
import time

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))

from fgd import arms, features, heatmap, plants, venn  # noqa: E402
from fgd.pool import Pool  # noqa: E402

TOTAL_CARD_MONTHS = 590_698
PAPER_LABEL = {"T1": "Double Machine-gun", "T2": "Penny Hunter", "T3": "Bursty Poster"}


def dev_budget(summary):
    """The development slice's analogue of a top-100 budget on the rest of the archive (same share of card-months)."""
    n_dev = summary["card_months_all_rows"]
    return max(1, round(100 * n_dev / (TOTAL_CARD_MONTHS - n_dev)))


def q(values, qs=(0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99)):
    values = np.asarray(values, dtype=float)
    return {f"p{round(x * 100)}": float(np.quantile(values, x)) for x in qs} if len(values) else {}


def shape(table):
    n = table["n"]
    big = n >= 10
    if not big.any():
        return {"units": int(len(n)), "units_n_ge_10": 0, "n_quantiles": q(n)}, []
    r_g = table["dg"][big] / (n[big] - 1)
    r_a = table["da"][big] / n[big]
    med = table["median"][big]
    q25, q75 = (float(v) for v in np.quantile(med, [0.25, 0.75]))
    metrics = {
        "units": int(len(n)), "units_n_ge_10": int(big.sum()),
        "n_quantiles": q(n),
        "MG-t": {"median_ratio": float(np.median(r_g)), "share_ratio_le_0.2": float(np.mean(r_g <= 0.2)),
                 "ratio_quantiles": q(r_g)},
        "MG-$": {"median_ratio": float(np.median(r_a)), "share_ratio_le_0.1": float(np.mean(r_a <= 0.1)),
                 "ratio_quantiles": q(r_a)},
        "Small-$": {"median_q25": q25, "median_q75": q75, "share_median_lt_1": float(np.mean(med < 1.0)),
                    "median_quantiles": q(med)},
    }
    criteria = [
        ("MG-t band: median of dg/(n-1) at least 0.80", metrics["MG-t"]["median_ratio"] >= 0.80),
        ("MG-t sparse top-left: share with dg <= (n-1)/5 at most 1%", metrics["MG-t"]["share_ratio_le_0.2"] <= 0.01),
        ("MG-$ band: median of da/n at least 0.50", metrics["MG-$"]["median_ratio"] >= 0.50),
        ("MG-$ sparse top-left: share with da <= n/10 at most 1%", metrics["MG-$"]["share_ratio_le_0.1"] <= 0.01),
        ("Small-$ band: middle half of medians within $1 to $1,000", q25 >= 1.0 and q75 <= 1000.0),
        ("Small-$ sparse top-left: share with median below $1 at most 1%", metrics["Small-$"]["share_median_lt_1"] <= 0.01),
    ]
    return metrics, [{"criterion": c, "within_tolerance": bool(ok)} for c, ok in criteria]


def one(unit):
    return {k: np.asarray([v]) for k, v in unit.items()}


def rank_excluding(sorted_ref, excluded, s, k):
    above = len(sorted_ref) - np.searchsorted(sorted_ref, s, side="right")
    tied = np.searchsorted(sorted_ref, s, side="right") - np.searchsorted(sorted_ref, s, side="left")
    if excluded is not None:
        above -= int(excluded > s)
        tied -= int(excluded == s)
    return float(np.clip((k - above) / (tied + 1), 0.0, 1.0))


def busiest(table, scores, count=10):
    top = np.argsort(-table["n"], kind="stable")[:count]
    out = []
    for i in top:
        out.append({"n": int(table["n"][i]), "dg": int(table["dg"][i]), "da": int(table["da"][i]),
                    "median": float(table["median"][i]),
                    "below_MG-t_line": bool(scores["MG-t"][i] > 0), "below_MG-$_line": bool(scores["MG-$"][i] > 0),
                    "below_Small-$_line": bool(scores["Small-$"][i] > 0)})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--plants-per-template", type=int, default=100)
    ap.add_argument("--seed", type=int, default=20261201)
    args = ap.parse_args()
    os.chdir(PKG)
    os.makedirs(args.out, exist_ok=True)
    result_path = os.path.join(args.out, "baseline.json")
    if os.path.exists(result_path):
        sys.exit(f"refusing to overwrite {result_path}")
    started = time.time()
    summary = json.load(open(args.summary))
    k_venn = dev_budget(summary)
    with np.load(args.npz) as z:
        rows = {k: z[k] for k in z.files}
    charges = features.charges_only(rows)

    pools = {"card-month": Pool(charges, "card-month"), "card-day": Pool(charges, "card-day")}
    variants = {
        "card-month, charges only (primary)": pools["card-month"].table,
        "card-month, refunds kept with their sign": features.table(rows, "card-month"),
        "card-month, zero gaps dropped": features.table(charges, "card-month", drop_zero_gaps=True),
        "card-day, charges only": pools["card-day"].table,
    }
    shapes = {}
    for name, table in variants.items():
        metrics, criteria = shape(table)
        shapes[name] = {"metrics": metrics, "criteria": criteria}

    fitted = {w: arms.fit_lines(p.table) for w, p in pools.items()}
    nat_scores = {w: {h: arms.heatmap_score(p.table, h, fitted[w][h]) for h in arms.HEATMAPS} for w, p in pools.items()}
    nat_sorted = {w: {h: np.sort(s) for h, s in d.items()} for w, d in nat_scores.items()}

    rng = np.random.default_rng(args.seed)
    placement = {}
    marks = {h: {"x": [], "y": []} for h in arms.HEATMAPS}
    cm = pools["card-month"]
    for template in plants.TEMPLATES:
        hosts = rng.choice(len(cm), size=args.plants_per_template, replace=False)
        per_window = {w: [] for w in pools}
        draws = []
        for count, host in enumerate(hosts):
            burst = plants.make_burst(template, rng)
            draws.append(burst["draws"])
            placed = plants.place_on_host(burst, cm.table["key"][host], rng)
            units = {"card-month": (int(host), cm.unit_with(cm.table["key"][host], placed["ts_min"], placed["amount_cents"])[1])}
            j, unit_cd = pools["card-day"].unit_with(placed["card_day_key"], placed["ts_min"], placed["amount_cents"])
            units["card-day"] = (j, unit_cd)
            for w, (idx, unit) in units.items():
                t1 = one(unit)
                rec = {"n": int(unit["n"]), "dg": int(unit["dg"]), "da": int(unit["da"]), "median": float(unit["median"])}
                for h in arms.HEATMAPS:
                    s = float(arms.heatmap_score(t1, h, fitted[w][h])[0])
                    excluded = float(nat_scores[w][h][idx]) if idx >= 0 else None
                    rec[h] = {"score": s, "below_line": s > 0,
                              "p_top_venn": rank_excluding(nat_sorted[w][h], excluded, s, k_venn),
                              "p_top_100": rank_excluding(nat_sorted[w][h], excluded, s, 100)}
                per_window[w].append(rec)
                if w == "card-month" and count < 10:
                    marks["MG-t"]["x"].append(rec["dg"]); marks["MG-t"]["y"].append(rec["n"])
                    marks["MG-$"]["x"].append(rec["da"]); marks["MG-$"]["y"].append(rec["n"])
                    marks["Small-$"]["x"].append(max(rec["median"], 0.01)); marks["Small-$"]["y"].append(rec["n"])
        placement[template.name] = {"paper_card": template.paper_card, "paper_label": template.paper_label,
                                    "source": template.source, "plants": int(len(hosts)),
                                    "burst_draws_mean": float(np.mean(draws)), "windows": {}}
        for w, recs in per_window.items():
            out = {"n": q([r["n"] for r in recs]), "dg": q([r["dg"] for r in recs]),
                   "da": q([r["da"] for r in recs]), "median": q([r["median"] for r in recs])}
            for budget in ("p_top_venn", "p_top_100"):
                s1, s2, s3 = (np.array([r[h][budget] >= 0.5 for r in recs]) for h in arms.HEATMAPS)
                lab = venn.labels(s1, s2, s3)
                ok = lab[PAPER_LABEL[template.name]]
                combos = {}
                for a, b, c in zip(s1, s2, s3):
                    key = "".join(x for x, on in zip(("MG-t ", "MG-$ ", "Small-$ "), (a, b, c)) if on).strip() or "none"
                    combos[key] = combos.get(key, 0) + 1
                out[budget] = {"share_paper_label": float(np.mean(ok)),
                               "share_marked": {h: float(np.mean(s)) for h, s in zip(arms.HEATMAPS, (s1, s2, s3))},
                               "marked_on": combos}
            out["share_below_line"] = {h: float(np.mean([r[h]["below_line"] for r in recs])) for h in arms.HEATMAPS}
            placement[template.name]["windows"][w] = out

    placement_criteria = [{"criterion": f"{t}: paper's label ({PAPER_LABEL[t]}) for at least 80% of plants, card-month, budget {k_venn}",
                           "share": placement[t]["windows"]["card-month"]["p_top_venn"]["share_paper_label"],
                           "within_tolerance": placement[t]["windows"]["card-month"]["p_top_venn"]["share_paper_label"] >= 0.80}
                          for t in PAPER_LABEL]

    for w, p in pools.items():
        png = os.path.join(args.out, f"heatmaps-{w}.png")
        if os.path.exists(png):
            sys.exit(f"refusing to overwrite {png}")
        heatmap.render(png, p.table, f"FRAUDGUESS-D features, development slice, {w} (charges only)",
                       lines_fitted=fitted[w], marks=dict(marks, label="planted bursts (first 10 per template)") if w == "card-month" else None)
        cells = {h: {k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in heatmap.cells(p.table, h).items()} for h in arms.HEATMAPS}
        with open(os.path.join(args.out, f"heatmap-cells-{w}.json"), "x") as f:
            json.dump(cells, f)

    result = {
        "budget_venn_dev": k_venn,
        "budget_rule": "round(100 * dev card-months / (590,698 - dev card-months)); 590,698 is the scout's whole-archive count",
        "seed": args.seed, "plants_per_template": args.plants_per_template,
        "shapes": shapes, "lines": fitted,
        "busiest_card_months": busiest(cm.table, nat_scores["card-month"]),
        "placement": placement, "placement_criteria": placement_criteria,
        "seconds": round(time.time() - started, 1),
    }
    with open(result_path, "x") as f:
        json.dump(result, f, indent=1)
        f.write("\n")
    for name, s in shapes.items():
        for c in s["criteria"]:
            print(f"[{name}] {'within' if c['within_tolerance'] else 'OUTSIDE'}: {c['criterion']}")
    for c in placement_criteria:
        print(f"{'within' if c['within_tolerance'] else 'OUTSIDE'}: {c['criterion']} (share {c['share']:.2f})")
    print(f"done in {result['seconds']} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
