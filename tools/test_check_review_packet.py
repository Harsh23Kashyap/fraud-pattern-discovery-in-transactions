"""Show that tools/check_review_packet.py accepts true packets and rejects planted errors. Exit 1 if it does not.

From the package root: python3 tools/test_check_review_packet.py
Packets are built from the site's data.json the way the case desk builds them, one per outcome.
"""
import copy
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_review_packet as checker  # noqa: E402

DATA = checker.default_data()


def packet_for(data, case):
    ctx = data["contexts"][str(case["replicate"])]
    arms = {a: {"rank": r["above"] + 1, "tied": r["tied"], "p": r["p"], "in_top_k": r["p"] >= 0.5, "score": r["score"]}
            for a, r in case["arms"].items()}
    return {
        "schema": 1, "package_version": data["package_version"], "data_sha256": data["data_sha256"],
        "claim_ids": data["packet_claims"], "exported_at": "2026-12-01T00:00:00.000Z", "kind": "review packet",
        "source": {"replicates": data["sources"]["replicates"]},
        "case": {"id": case["id"], "replicate": case["replicate"], "plant": case["plant"], "template": case["template"],
                 "paper_card": data["templates"][case["template"]]["paper_card"], "outcome": case["outcome"],
                 "host_key": case["host_key"], "host_n": case["host_n"], "day": case["day"], "n": case["n"], "dg": case["dg"],
                 "da": case["da"], "median": case["median"],
                 "burst": {"ts_min": case["burst"]["ts_min"], "amount_cents": case["burst"]["amount_cents"]}},
        "decisions": {"k": ctx["k"], "units": ctx["units"], "population": data["settings"]["population"], "arms": arms},
        "note": "checked by the test",
    }


def plant(name, packet, change):
    bad = copy.deepcopy(packet)
    change(bad)
    return name, bad


def main():
    data = json.load(open(DATA))
    failures = 0
    firsts = {}
    for c in data["cases"]:
        firsts.setdefault(c["outcome"], c)
    for outcome, case in firsts.items():
        problems = checker.check(packet_for(data, case), DATA)
        print(("ok  " if not problems else "FAIL") + f" true packet {case['id']} ({outcome}) accepted" + (f": {problems}" if problems else ""))
        failures += bool(problems)

    base = packet_for(data, firsts["A1 only"])
    planted = [
        plant("rank of B2 moved up by one", base, lambda p: p["decisions"]["arms"]["B2"].update(rank=p["decisions"]["arms"]["B2"]["rank"] - 1)),
        plant("B2 decision flipped to in the top k", base, lambda p: p["decisions"]["arms"]["B2"].update(in_top_k=True)),
        plant("A1 score changed in the ninth digit", base, lambda p: p["decisions"]["arms"]["A1"].update(score=p["decisions"]["arms"]["A1"]["score"] + 1e-9)),
        plant("data_sha256 of another build", base, lambda p: p.update(data_sha256="0" * 64)),
        plant("a claim id that does not exist", base, lambda p: p["claim_ids"].append("C99")),
        plant("one planted charge moved by a minute", base, lambda p: p["case"]["burst"]["ts_min"].__setitem__(3, p["case"]["burst"]["ts_min"][3] + 1)),
        plant("one amount changed by a cent", base, lambda p: p["case"]["burst"]["amount_cents"].__setitem__(0, p["case"]["burst"]["amount_cents"][0] + 1)),
        plant("outcome relabelled", base, lambda p: p["case"].update(outcome="both")),
        plant("replicate off by one", base, lambda p: p["case"].update(replicate=p["case"]["replicate"] + 1)),
        plant("number of ranked card-months changed", base, lambda p: p["decisions"].update(units=p["decisions"]["units"] - 1)),
        plant("distinct gaps changed", base, lambda p: p["case"].update(dg=p["case"]["dg"] + 1)),
        plant("replicate file hash changed", base, lambda p: p["source"]["replicates"].update(sha256="f" * 64)),
        plant("a note over 280 characters", base, lambda p: p.update(note="x" * 281)),
        plant("B3 decision removed", base, lambda p: p["decisions"]["arms"].pop("B3")),
    ]
    for name, bad in planted:
        problems = checker.check(bad, DATA)
        print(("ok  " if problems else "FAIL") + f" planted error rejected: {name}" + (f" ({problems[0]})" if problems else ""))
        failures += not problems
    print(f"{'FAIL' if failures else 'PASS'} review packet checker test: {len(firsts)} true packets, {len(planted)} planted errors, {failures} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
