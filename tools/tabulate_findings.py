"""Counts that FINDINGS.md cites and analysis.json does not store, tabulated from the raw replicate records.

Post-hoc: written at the findings stage, after the results were seen. It decides nothing and imports no producer code.
Usage, from the package root:
  python3 tools/tabulate_findings.py results/extension/run-001 results/rerun/run-001 results/findings/tables.json
"""
import hashlib
import json
import os
import statistics
import sys

ARMS = ("A1", "A2", "A3", "B1", "B2", "B3")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def tabulate(run_dir):
    found = {a: 0 for a in ARMS}
    non_binary = {a: 0 for a in ARMS}
    cells = {"both": 0, "only_A1": 0, "only_B2": 0, "neither": 0}
    ratio = {"lockstep": [], "random": []}
    random_da_within_host_n = random_plants = 0
    with open(os.path.join(run_dir, "replicates.jsonl")) as f:
        for line in f:
            rec = json.loads(line)
            host_n = [p["host_n"] for p in rec["plants"]]
            for ev in rec["evaluations"]:
                if ev["window"] != "card-month" or ev["population"] != "n>=10":
                    continue
                for i, plant in enumerate(ev["plants"]):
                    p = plant["p"]
                    ratio[rec["kind"]].append(plant["n"] / max(plant["da"], 1))
                    if rec["kind"] == "random":
                        random_plants += 1
                        random_da_within_host_n += plant["da"] <= host_n[i]
                        continue
                    for a in ARMS:
                        found[a] += p[a] >= 0.5
                        non_binary[a] += p[a] not in (0.0, 1.0)
                    a1, b2 = p["A1"] >= 0.5, p["B2"] >= 0.5
                    key = "both" if a1 and b2 else "only_A1" if a1 else "only_B2" if b2 else "neither"
                    cells[key] += 1
    return {
        "lockstep_primary": {
            "planted": sum(cells.values()),
            "A1_vs_B2_found": cells,
            "found_at_p_0.5": found,
            "probabilities_not_0_or_1": non_binary,
        },
        "random_primary": {
            "planted": random_plants,
            "da_at_most_host_n": random_da_within_host_n,
        },
        "median_n_over_da": {kind: statistics.median(v) for kind, v in ratio.items()},
    }


def cardhistory_shares(run_dir):
    ch = json.load(open(os.path.join(run_dir, "cardhistory.json")))
    out = {}
    for pop, block in ch["populations"].items():
        out[pop] = {k: v / block["units"] for k, v in block["units_with"].items()}
    return out


def main(first_dir, rerun_dir, out_path):
    first, rerun = tabulate(first_dir), tabulate(rerun_dir)
    record = {
        "label": "actual local execution; post-hoc tabulation of recorded outcomes, written after the results were seen",
        "script": "tools/tabulate_findings.py",
        "inputs": {
            os.path.join(d, name): sha256(os.path.join(d, name))
            for d in (first_dir, rerun_dir) for name in ("replicates.jsonl", "cardhistory.json")
        },
        "first_run": first,
        "cardhistory_unit_shares": cardhistory_shares(first_dir),
        "rerun_equal": first == rerun and cardhistory_shares(first_dir) == cardhistory_shares(rerun_dir),
    }
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "x") as f:
        json.dump(record, f, indent=1)
    print(json.dumps(record["first_run"]["lockstep_primary"]["A1_vs_B2_found"]), "rerun_equal", record["rerun_equal"])


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
