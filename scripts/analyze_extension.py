"""The Analysis plan of PROTOCOL.md applied to one extension run.

    python scripts/analyze_extension.py --run results/extension/run-001

Refuses to start unless the seal holds and replicates.jsonl still has the sha256 that extension.json
recorded. Writes analysis.json in exclusive mode: the primary comparison and its category, the
secondary comparisons with Holm-adjusted p-values, the mechanism reading, every arm's recall with an
interval, per-template recall, Venn shares, top-k composition, the random-timing bursts, the card-day
window, the structural A1 and A2 check, and CPU cost per arm.
"""
import argparse
import json
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))

from fgd import arms, plants, protocol, seal, stats, study  # noqa: E402

EVALUATIONS = (("lockstep", "card-month", "n>=10"), ("lockstep", "card-month", "all"),
               ("lockstep", "card-day", "n>=10"), ("random", "card-month", "n>=10"))


def comparison(records, spec, seed):
    rows = study.planted_rows(records, spec["kind"], spec["window"], spec["population"])
    res = stats.paired([r["replicate"] for r in rows], [r["p"][spec["first"]] for r in rows],
                       [r["p"][spec["second"]] for r in rows], seed)
    return {**spec, **res}


def describe(records, kind, window, population, seed):
    rows = study.planted_rows(records, kind, window, population)
    if not rows:
        return None
    reps = [r["replicate"] for r in rows]
    out = {"planted_units": len(rows), "replicates": len(set(reps)), "recall_points": {}, "recall_by_template_points": {}}
    for a in arms.EXTENSION_ARMS:
        out["recall_points"][a] = stats.recall(reps, [r["p"][a] for r in rows], seed)
        out["recall_by_template_points"][a] = {
            t.name: float(100 * np.mean([r["p"][a] for r in rows if r["template"] == t.name])) for t in plants.TEMPLATES}
    out["share_below_MG-t_line"] = float(np.mean([r["score"]["A1"] > 0 for r in rows]))
    out["venn"] = {t.name: {
        "paper_label_share": float(np.mean([study.PAPER_LABEL[t.name] in r["venn_labels"] for r in rows if r["template"] == t.name])),
        "marked_share": {h: float(np.mean([r["venn_marks"][i] for r in rows if r["template"] == t.name]))
                         for i, h in enumerate(arms.HEATMAPS)}} for t in plants.TEMPLATES}
    evs = [e for rec in records if rec["kind"] == kind for e in rec["evaluations"]
           if e["window"] == window and e["population"] == population]
    out["units_mean"] = float(np.mean([e["units"] for e in evs]))
    out["composition_mean"] = {a: {c: float(np.mean([e["composition"][a][c] for e in evs])) for c in evs[0]["composition"][a]}
                               for a in arms.EXTENSION_ARMS}
    out["cpu_s_mean"] = {part: float(np.mean([e["cpu_s"][part] for e in evs])) for part in evs[0]["cpu_s"]}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--seed", type=int, default=protocol.ANALYSIS_SEED)
    args = ap.parse_args()
    os.chdir(PKG)
    sealed = seal.require(PKG, must_cover=seal.runner_files(PKG, "scripts/analyze_extension.py"))
    out_path = os.path.join(args.run, "analysis.json")
    seal.refuse_existing(out_path)
    with open(os.path.join(args.run, "extension.json")) as f:
        run = json.load(f)
    jsonl = os.path.join(args.run, "replicates.jsonl")
    if seal.sha256(jsonl) != run["replicates_sha256"]:
        sys.exit(f"{jsonl} changed after the run wrote it")
    with open(jsonl) as f:
        records = [json.loads(line) for line in f if line.strip()]
    expected = [[kind, r] for kind, r, _ in run["plan"]]
    if [[rec["kind"], rec["replicate"]] for rec in records] != expected:
        sys.exit("replicates.jsonl does not hold the planned replicates in order")

    primary = comparison(records, protocol.PRIMARY, args.seed)
    primary["category"] = stats.classify(primary)
    secondary = {spec["name"]: comparison(records, spec, args.seed) for spec in protocol.SECONDARY}
    adjusted = stats.holm({name: res["p_sign_flip"] for name, res in secondary.items()})
    for name, res in secondary.items():
        res["p_holm"] = adjusted[name]
        res["category"] = stats.classify(res, p_value=adjusted[name])
    reading = stats.mechanism(primary["category"], secondary[protocol.ONE_SIDED_CHECK]["category"])

    descriptive = {f"{k}, {w}, {p}": describe(records, k, w, p, args.seed) for k, w, p in EVALUATIONS}
    structural = comparison(records, {"name": "A1 vs A2", "first": "A1", "second": "A2", "kind": "lockstep",
                                      "window": "card-month", "population": "n>=10"}, args.seed)
    card_day = None
    if descriptive["lockstep, card-day, n>=10"]:
        card_day = comparison(records, {"name": "A1 vs B2, card-day", "first": "A1", "second": "B2", "kind": "lockstep",
                                        "window": "card-day", "population": "n>=10"}, args.seed)
        card_day["category_descriptive"] = stats.classify(card_day)
    walls = {kind: [rec["wall_s"] for rec in records if rec["kind"] == kind] for kind in ("lockstep", "random")}
    result = {
        "label": "analysis of an actual local execution on the evaluation cohort", "sealed": sealed,
        "run": args.run, "replicates_sha256": run["replicates_sha256"], "settings": run["settings"],
        "deviations_from_protocol": run["deviations_from_protocol"],
        "decision_rule": {"margin_points": stats.MARGIN, "discordant_floor": stats.DISCORDANT_FLOOR, "alpha": stats.ALPHA,
                          "bootstrap_draws": stats.BOOTSTRAP, "sign_flips": stats.SIGN_FLIPS, "seed": args.seed},
        "primary": primary, "secondary": secondary, "mechanism_reading": reading,
        "a1_vs_a2_structural": structural, "card_day_a1_vs_b2": card_day, "descriptive": descriptive,
        "wall_s_per_replicate_mean": {kind: float(np.mean(v)) for kind, v in walls.items() if v}}
    with seal.new_file(out_path) as f:
        json.dump(result, f, indent=1)
        f.write("\n")
    print(f"primary {primary['name']}: delta {primary['delta_points']:.2f} points, 95% CI "
          f"[{primary['ci95'][0]:.2f}, {primary['ci95'][1]:.2f}], p {primary['p_sign_flip']:.2g}, "
          f"discordant {primary['discordant']}: {primary['category']}; reading: {reading}")
    for name, res in secondary.items():
        print(f"  {name}: {res['delta_points']:.2f} [{res['ci95'][0]:.2f}, {res['ci95'][1]:.2f}], Holm p {res['p_holm']:.2g}: {res['category']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
