"""Write public/data.json from validated results only.

Refuses to write if the separate validation did not pass, if a file it reads changed since the validation hashed it,
or if the clean rerun did not match. Run from anywhere: python3 website/build/project_data.py
"""
import hashlib
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")

PACKAGE_VERSION = "1.0.0"
REPLICATES = "results/extension/run-001/replicates.jsonl"
ANALYSIS = "results/extension/run-001/analysis.json"
EXTENSION = "results/extension/run-001/extension.json"
COHORT = "results/extension/cohort-001/cohort.json"
VALIDATION = "results/extension-validation.json"
RERUN = "results/rerun.json"
READS = [REPLICATES, ANALYSIS, EXTENSION, COHORT]

POPULATION = "n>=10"
ARMS = ["A1", "A2", "A3", "B1", "B2", "B3"]
OUTCOMES = ["both", "A1 only", "B2 only", "neither"]
PER_GROUP = 3
TEMPLATES = {
    "T1": {"paper_card": "93522", "paper_label": "Double Machine-gun", "paper_figure": "Figure 1b"},
    "T2": {"paper_card": "6269035", "paper_label": "Penny Hunter", "paper_figure": "Figure 4b"},
    "T3": {"paper_card": "5653936", "paper_label": "Bursty Poster", "paper_figure": "Figure 5b"},
}
SELECTION_RULE = ("For each of the three printed cards and each of the four outcomes of A1 against B2, the first three "
                  "planted card-months in replicate order, from the lockstep replicates on card-months with at least 10 charges.")
CLAIMS_FOR_PACKET = ["C3", "C4", "C5", "C7", "C8", "C10", "C43"]


def sha256(rel):
    h = hashlib.sha256()
    with open(os.path.join(PKG, rel), "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def outcome(p):
    a1, b2 = p["A1"] >= 0.5, p["B2"] >= 0.5
    return "both" if a1 and b2 else "A1 only" if a1 else "B2 only" if b2 else "neither"


def decode_host(host_key):
    card_id, months = divmod(host_key, 10000)
    user, card = divmod(card_id, 16)
    return {"user": user, "card": card, "year": 1900 + months // 12, "month": months % 12 + 1}


def burst_view(ts_min):
    gaps = [b - a for a, b in zip(ts_min, ts_min[1:])]
    seen, running = set(), []
    for g in gaps:
        seen.add(g)
        running.append(len(seen))
    return {"start_minute_of_day": ts_min[0] % 1440, "offsets": [t - ts_min[0] for t in ts_min], "gaps": gaps,
            "distinct_running": running}


def check_inputs():
    val = json.load(open(os.path.join(PKG, VALIDATION)))
    assert val["passed"] is True, "the separate validation did not pass"
    assert val["corruption_tests"] and all(t["rejected"] for t in val["corruption_tests"]), "a planted corruption was not rejected"
    for rel in READS:
        assert val["inputs"].get(rel) == sha256(rel), f"{rel} changed after the validation hashed it"
    # The public copy of PROTOCOL.md has local paths replaced, so inputs this script does not read are only reported.
    skipped = [rel for rel in val["inputs"] if rel not in READS]
    rerun = json.load(open(os.path.join(PKG, RERUN)))
    assert rerun["matched"] is True, "the clean rerun did not match"
    return val, rerun, skipped


def select_cases():
    groups = {(t, o): [] for t in TEMPLATES for o in OUTCOMES}
    contexts = {}
    with open(os.path.join(PKG, REPLICATES)) as f:
        for line in f:
            rec = json.loads(line)
            if rec["kind"] != "lockstep":
                continue
            ev = next(e for e in rec["evaluations"] if e["window"] == "card-month" and e["population"] == POPULATION)
            used = False
            for i, (plant, rec_eval) in enumerate(zip(rec["plants"], ev["plants"])):
                group = groups[(plant["template"], outcome(rec_eval["p"]))]
                if len(group) < PER_GROUP:
                    group.append(make_case(rec["replicate"], i, plant, rec_eval))
                    used = True
            if used:
                contexts[str(rec["replicate"])] = {
                    "units": ev["units"], "k": ev["k"], "n_p99": ev["n_p99"],
                    "mgt_line": {"C": ev["lines"]["MG-t"]["C"], "theta": ev["lines"]["MG-t"]["theta"]},
                    "kth_score": {a: ev["top"][a]["scores"][-1] for a in ARMS},
                    "plants": [[pe["n"], pe["dg"]] for pe in ev["plants"]],
                }
            if all(len(g) == PER_GROUP for g in groups.values()):
                break
    cases = [c for t in TEMPLATES for o in OUTCOMES for c in groups[(t, o)]]
    assert len(cases) == len(TEMPLATES) * len(OUTCOMES) * PER_GROUP, "a group has fewer than three cases"
    return cases, contexts


def make_case(replicate, index, plant, ev):
    assert ev["n"] == plant["host_n"] + len(plant["ts_min"]), "card-month size differs from host plus burst"
    return {
        "id": f"r{replicate}p{index}", "replicate": replicate, "plant": index, "template": plant["template"],
        "outcome": outcome(ev["p"]), "host_key": plant["host_key"], "host": decode_host(plant["host_key"]),
        "host_n": plant["host_n"], "day": plant["day"], "n": ev["n"], "dg": ev["dg"], "da": ev["da"], "median": ev["median"],
        "burst": {"ts_min": plant["ts_min"], "amount_cents": plant["amount_cents"], **burst_view(plant["ts_min"])},
        "arms": {a: {"score": ev["score"][a], "above": ev["above"][a], "tied": ev["tied"][a], "p": ev["p"][a]} for a in ARMS},
        "venn_labels": ev["venn_labels"],
    }


def main():
    val, rerun, skipped = check_inputs()
    claims = json.load(open(os.path.join(PKG, "claims.json")))["claims"]
    analysis = json.load(open(os.path.join(PKG, ANALYSIS)))
    cases, contexts = select_cases()
    desc = analysis["descriptive"]["lockstep, card-month, n>=10"]
    data = {
        "schema": 1,
        "package_version": PACKAGE_VERSION,
        "claims": [{k: c[k] for k in ("id", "text", "label", "evidence", "display_values")} for c in claims],
        "sources": {
            "replicates": {"path": REPLICATES, "sha256": sha256(REPLICATES)},
            "analysis": {"path": ANALYSIS, "sha256": sha256(ANALYSIS)},
            "validation": {"path": VALIDATION, "sha256": sha256(VALIDATION), "passed": val["passed"],
                           "checks": len(val["checks"]), "corruptions_rejected": len(val["corruption_tests"])},
            "rerun": {"path": RERUN, "sha256": sha256(RERUN), "matched": rerun["matched"]},
        },
        "settings": {"k": analysis["settings"]["k"], "population": POPULATION, "replicates": analysis["settings"]["replicates"],
                     "planted_units": analysis["primary"]["planted_units"]},
        "recall_points": {a: desc["recall_points"][a]["recall_points"] for a in ARMS},
        "templates": TEMPLATES,
        "selection_rule": SELECTION_RULE,
        "packet_claims": CLAIMS_FOR_PACKET,
        "contexts": contexts,
        "cases": cases,
    }
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, separators=(",", ":"))
    print(f"wrote {os.path.relpath(OUT, PKG)}: {len(cases)} cases from {len(contexts)} replicates, data_sha256 {data['data_sha256']}")
    if skipped:
        print("validation inputs this script does not read, not re-hashed:", ", ".join(skipped))


if __name__ == "__main__":
    main()
