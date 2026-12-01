"""Check a review packet downloaded from the site's case desk. Exit 0 if every check passes, 1 otherwise.

From the package root: python3 tools/check_review_packet.py <packet.json> [--data website/dist/data.json]

The packet is checked against the site's data.json (its sha256 and the case it was built from), against claims.json
(the claim ids it cites) and against the raw replicate record named in it, whose sha256 must be the one the separate
validation checked. Every decision is recomputed from the record: rank = units above + 1, in the top k when the
top-k probability is at least 0.5. Standard library only; nothing from src/ or website/ is imported.
"""
import argparse
import hashlib
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASE_FIELDS = ("host_key", "host_n", "day")
EVAL_FIELDS = ("n", "dg", "da", "median")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def default_data():
    for rel in ("website/dist/data.json", "website/public/data.json"):
        if os.path.exists(os.path.join(PKG, rel)):
            return os.path.join(PKG, rel)
    return os.path.join(PKG, "website/public/data.json")


def find_record(path, replicate):
    with open(path) as f:
        for line in f:
            rec = json.loads(line)
            if rec.get("kind") == "lockstep" and rec.get("replicate") == replicate:
                return rec
    return None


def check(packet, data_path):
    problems = []
    bad = problems.append
    if packet.get("schema") != 1 or packet.get("kind") != "review packet":
        return ["not a review packet (schema 1, kind 'review packet')"]

    data = json.load(open(data_path))
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    if digest != data.get("data_sha256"):
        bad(f"{os.path.relpath(data_path, PKG)} does not hash to its own data_sha256")
    if packet.get("data_sha256") != data.get("data_sha256"):
        bad("the packet's data_sha256 is not the site's data_sha256")
    if packet.get("package_version") != data.get("package_version"):
        bad("the packet's package_version differs from the site's")

    claim_ids = {c["id"] for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    cited = packet.get("claim_ids") or []
    if not cited:
        bad("the packet cites no claim ids")
    for cid in cited:
        if cid not in claim_ids:
            bad(f"claim id {cid} is not in claims.json")

    src = (packet.get("source") or {}).get("replicates") or {}
    rel = src.get("path", "")
    path = os.path.join(PKG, rel)
    if not rel or not os.path.isfile(path):
        return problems + [f"replicate file {rel!r} not found"]
    actual = sha256_file(path)
    if src.get("sha256") != actual:
        bad("the packet's replicate sha256 is not the file's")
    validated = json.load(open(os.path.join(PKG, "results/extension-validation.json")))
    if validated.get("passed") is not True or validated["inputs"].get(rel) != actual:
        bad("the replicate file is not the one the separate validation passed")

    case = packet.get("case") or {}
    site_case = next((c for c in data.get("cases", []) if c.get("id") == case.get("id")), None)
    if site_case is None:
        bad(f"case {case.get('id')!r} is not one of the site's cases")
    elif (site_case["replicate"], site_case["plant"]) != (case.get("replicate"), case.get("plant")):
        bad("the case id does not match its replicate and plant")

    rec = find_record(path, case.get("replicate"))
    if rec is None:
        return problems + [f"no lockstep replicate {case.get('replicate')!r} in {rel}"]
    i = case.get("plant")
    if not isinstance(i, int) or not 0 <= i < len(rec["plants"]):
        return problems + [f"plant {i!r} is not in replicate {case.get('replicate')}"]
    plant = rec["plants"][i]
    decisions = packet.get("decisions") or {}
    evs = [e for e in rec["evaluations"] if e.get("window") == "card-month" and e.get("population") == decisions.get("population")]
    if len(evs) != 1:
        return problems + [f"no single card-month evaluation for population {decisions.get('population')!r}"]
    ev = evs[0]
    pe = ev["plants"][i]

    if case.get("template") != plant["template"]:
        bad("template differs from the record")
    templates = data.get("templates", {})
    if case.get("paper_card") != templates.get(plant["template"], {}).get("paper_card"):
        bad("paper card differs from the site's template")
    for key in CASE_FIELDS:
        if case.get(key) != plant[key]:
            bad(f"{key} differs from the record")
    burst = case.get("burst") or {}
    if burst.get("ts_min") != plant["ts_min"] or burst.get("amount_cents") != plant["amount_cents"]:
        bad("the burst's times or amounts differ from the record")
    for key in EVAL_FIELDS:
        if case.get(key) != pe[key]:
            bad(f"{key} differs from the record")
    if case.get("n") != plant["host_n"] + len(plant["ts_min"]):
        bad("n is not the host's charges plus the planted charges")

    if decisions.get("k") != ev["k"] or decisions.get("units") != ev["units"]:
        bad("k or the number of ranked card-months differs from the record")
    arms = decisions.get("arms") or {}
    if not {"A1", "B2", "B3"} <= set(arms):
        bad("the packet lacks a decision for A1, B2 or B3")
    for arm, got in arms.items():
        if arm not in pe["above"]:
            bad(f"arm {arm} is not in the record")
            continue
        above, tied, p = pe["above"][arm], pe["tied"][arm], pe["p"][arm]
        expect_p = min(1.0, max(0.0, (ev["k"] - above) / tied))
        if abs(expect_p - p) > 1e-12:
            bad(f"{arm}: the record's own top-k probability does not follow from its counts")
        if got.get("rank") != above + 1:
            bad(f"{arm}: rank {got.get('rank')} but the record gives {above + 1}")
        if got.get("tied") != tied or got.get("p") != p or got.get("score") != pe["score"][arm]:
            bad(f"{arm}: tied, p or score differs from the record")
        if got.get("in_top_k") is not (p >= 0.5):
            bad(f"{arm}: in_top_k is {got.get('in_top_k')} but p is {p}")
    a1, b2 = pe["p"]["A1"] >= 0.5, pe["p"]["B2"] >= 0.5
    outcome = "both" if a1 and b2 else "A1 only" if a1 else "B2 only" if b2 else "neither"
    if case.get("outcome") != outcome:
        bad(f"outcome {case.get('outcome')!r} but the record gives {outcome!r}")

    note = packet.get("note", "")
    if not isinstance(note, str) or len(note) > 280:
        bad("the note is not a string of at most 280 characters")
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("packet")
    ap.add_argument("--data", default=None, help="the site's data.json (default: website/dist, else website/public)")
    args = ap.parse_args()
    try:
        packet = json.load(open(args.packet))
    except (OSError, ValueError) as exc:
        print(f"FAIL review packet: cannot read {args.packet}: {exc}")
        return 1
    problems = check(packet, args.data or default_data())
    for p in problems:
        print("FAIL", p)
    case = packet.get("case", {})
    print(f"{'FAIL' if problems else 'PASS'} review packet {case.get('id')}: replicate {case.get('replicate')}, plant {case.get('plant')}, "
          f"{len(packet.get('decisions', {}).get('arms', {}))} decisions, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
