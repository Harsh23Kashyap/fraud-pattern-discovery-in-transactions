"""Check website/dist against its sources. Exit 1 on any difference.

python3 website/build/check_projection.py [path/to/data.json]

- data.json: its sha256, every claim against claims.json, every source hash against the file and the validation,
  every case field against the raw replicate record (the selection rule applied again, separately), the settings
  and recall figures against analysis.json;
- dist/index.html: every element marked data-claim holds that claim's sentence word for word;
- src/copy.ts: every number in the page's own interface text is a claim display value or an allowed structural number.
"""
import hashlib
import html
import json
import os
import re
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SITE = os.path.join(PKG, "website")
NUMBER = re.compile(r"(?<![\w.#-])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(%)?(?![\w-])")
problems = []


def fail(msg):
    problems.append(msg)


def file_sha(rel):
    with open(os.path.join(PKG, rel), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def tokens(text):
    return {f"{m.group(1).replace(',', '')}.{m.group(2)}" if m.group(2) else m.group(1).replace(",", "") for m in NUMBER.finditer(text)}


def check_data(data):
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    if digest != data.get("data_sha256"):
        fail(f"data_sha256 is {data.get('data_sha256')}, the body hashes to {digest}")

    claims = {c["id"]: c for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    seen = set()
    for c in data["claims"]:
        src = claims.get(c["id"])
        seen.add(c["id"])
        if not src:
            fail(f"claim {c['id']} is not in claims.json")
            continue
        for key in ("text", "label", "evidence", "display_values"):
            if c.get(key) != src.get(key):
                fail(f"claim {c['id']} {key} differs from claims.json")
    for cid in set(claims) - seen:
        fail(f"claim {cid} of claims.json is missing from data.json")
    for cid in data["packet_claims"]:
        if cid not in claims:
            fail(f"packet claim {cid} is not in claims.json")

    val = json.load(open(os.path.join(PKG, "results/extension-validation.json")))
    rerun = json.load(open(os.path.join(PKG, "results/rerun.json")))
    for name, src in data["sources"].items():
        if file_sha(src["path"]) != src["sha256"]:
            fail(f"source {name}: {src['path']} no longer has sha256 {src['sha256']}")
        if name in ("replicates", "analysis") and val["inputs"].get(src["path"]) != src["sha256"]:
            fail(f"source {name}: sha256 is not the one the validation checked")
    vs = data["sources"]["validation"]
    if (vs["passed"], vs["checks"], vs["corruptions_rejected"]) != (val["passed"] is True, len(val["checks"]), sum(bool(t["rejected"]) for t in val["corruption_tests"])):
        fail("validation summary differs from results/extension-validation.json")
    if data["sources"]["rerun"]["matched"] is not True or rerun["matched"] is not True:
        fail("the clean rerun is not recorded as matched")

    analysis = json.load(open(os.path.join(PKG, data["sources"]["analysis"]["path"])))
    s = data["settings"]
    if (s["k"], s["replicates"], s["planted_units"]) != (analysis["settings"]["k"], analysis["settings"]["replicates"], analysis["primary"]["planted_units"]):
        fail("settings differ from analysis.json")
    desc = analysis["descriptive"]["lockstep, card-month, n>=10"]["recall_points"]
    for arm, value in data["recall_points"].items():
        if desc.get(arm, {}).get("recall_points") != value:
            fail(f"recall_points {arm} differs from analysis.json")
    shown = {claims["C5"]["display_values"][0]: "A1", claims["C5"]["display_values"][3]: "B2", claims["C10"]["display_values"][0]: "B3",
             claims["C16"]["display_values"][0]: "B1", claims["C24"]["display_values"][4]: "A3"}
    for label, arm in shown.items():
        decimals = len(label.rstrip("%").split(".")[1])
        if f"{data['recall_points'][arm]:.{decimals}f}%" != label:
            fail(f"recall of {arm} rounds to something other than the claim's {label}")

    card_ids = set(claims["C40"]["display_values"])
    for t, info in data["templates"].items():
        if info["paper_card"] not in card_ids:
            fail(f"template {t} names card {info['paper_card']}, which C40 does not")
    check_cases(data)


def outcome_of(p):
    found = (p["A1"] >= 0.5, p["B2"] >= 0.5)
    return {(True, True): "both", (True, False): "A1 only", (False, True): "B2 only", (False, False): "neither"}[found]


def check_cases(data):
    rows = []
    with open(os.path.join(PKG, data["sources"]["replicates"]["path"])) as f:
        for line in f:
            rec = json.loads(line)
            if rec["kind"] != "lockstep":
                continue
            evs = [e for e in rec["evaluations"] if e["population"] == data["settings"]["population"] and e["window"] == "card-month"]
            if len(evs) != 1:
                fail(f"replicate {rec['replicate']}: {len(evs)} primary evaluations")
                continue
            ev = evs[0]
            for i, plant in enumerate(rec["plants"]):
                rows.append((rec["replicate"], i, plant, ev["plants"][i], ev))
    rows.sort(key=lambda r: (r[0], r[1]))
    expected = []
    for t in sorted(data["templates"]):
        for o in ("both", "A1 only", "B2 only", "neither"):
            expected += [r for r in rows if r[2]["template"] == t and outcome_of(r[3]["p"]) == o][:3]
    if [c["id"] for c in data["cases"]] != [f"r{r[0]}p{r[1]}" for r in expected]:
        fail("the cases are not the ones the selection rule picks")
        return
    used = {}
    for case, (rep, i, plant, pe, ev) in zip(data["cases"], expected):
        used[str(rep)] = ev
        want = {"replicate": rep, "plant": i, "template": plant["template"], "outcome": outcome_of(pe["p"]), "host_key": plant["host_key"],
                "host_n": plant["host_n"], "day": plant["day"], "n": pe["n"], "dg": pe["dg"], "da": pe["da"], "median": pe["median"],
                "venn_labels": pe["venn_labels"]}
        for key, value in want.items():
            if case[key] != value:
                fail(f"case {case['id']}: {key} is {case[key]!r}, the record says {value!r}")
        q, months = divmod(plant["host_key"], 10000)
        host = {"user": q // 16, "card": q % 16, "year": 1900 + months // 12, "month": months % 12 + 1}
        if case["host"] != host:
            fail(f"case {case['id']}: host decodes to {host}")
        b = case["burst"]
        ts = plant["ts_min"]
        if b["ts_min"] != ts or b["amount_cents"] != plant["amount_cents"]:
            fail(f"case {case['id']}: burst rows differ from the record")
        gaps = [ts[j + 1] - ts[j] for j in range(len(ts) - 1)]
        running = [len(set(gaps[: j + 1])) for j in range(len(gaps))]
        if b["gaps"] != gaps or b["distinct_running"] != running or b["offsets"] != [t - ts[0] for t in ts] or b["start_minute_of_day"] != ts[0] % 1440:
            fail(f"case {case['id']}: derived burst fields differ from a recomputation")
        if pe["n"] != plant["host_n"] + len(ts):
            fail(f"case {case['id']}: n is not host charges plus burst charges")
        for arm, got in case["arms"].items():
            rec_arm = {"score": pe["score"][arm], "above": pe["above"][arm], "tied": pe["tied"][arm], "p": pe["p"][arm]}
            if got != rec_arm:
                fail(f"case {case['id']} arm {arm}: {got} differs from the record {rec_arm}")
            k = ev["k"]
            expect_p = min(1.0, max(0.0, (k - rec_arm["above"]) / rec_arm["tied"]))
            if abs(expect_p - rec_arm["p"]) > 1e-12:
                fail(f"case {case['id']} arm {arm}: recorded p {rec_arm['p']} is not clip((k - above)/tied)")
    if set(data["contexts"]) != set(used):
        fail(f"contexts cover replicates {sorted(data['contexts'])}, the cases use {sorted(used)}")
    for rep, ev in used.items():
        ctx = data["contexts"].get(rep)
        if not ctx:
            continue
        want = {"units": ev["units"], "k": ev["k"], "n_p99": ev["n_p99"],
                "mgt_line": {"C": ev["lines"]["MG-t"]["C"], "theta": ev["lines"]["MG-t"]["theta"]},
                "kth_score": {a: ev["top"][a]["scores"][99] for a in ctx["kth_score"]},
                "plants": [[p["n"], p["dg"]] for p in ev["plants"]]}
        for key, value in want.items():
            if ctx[key] != value:
                fail(f"context of replicate {rep}: {key} differs from the record")


def check_html(data):
    path = os.path.join(SITE, "dist", "index.html")
    text = open(path, encoding="utf-8").read()
    claims = {c["id"]: c["text"] for c in data["claims"]}
    marked = re.findall(r'<(\w+)[^>]*\sdata-claim="(C\d+)"[^>]*>(.*?)</\1>', text, re.S)
    if not marked:
        fail("dist/index.html has no data-claim elements")
    for _, cid, inner in marked:
        shown = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", inner))).strip()
        if shown != claims.get(cid):
            fail(f"dist/index.html {cid} does not hold its claim sentence word for word")
    values = {c["id"]: c["display_values"] for c in data["claims"]}
    for _, cid, index, inner in re.findall(r'<(\w+)[^>]*\sdata-value="(C\d+):(\d+)"[^>]*>(.*?)</\1>', text, re.S):
        if html.unescape(inner).strip() != values[cid][int(index)]:
            fail(f"dist/index.html value {cid}:{index} is not that claim's display value")
    for cid, index, share in re.findall(r'data-share="(C\d+):(\d+)" style="--share: ([^"]+)"', text):
        if html.unescape(share) != values[cid][int(index)]:
            fail(f"dist/index.html bar {cid}:{index} is not drawn at that claim's display value")
    return len(marked)


def check_copy(data):
    backed = set()
    for c in data["claims"]:
        for v in c["display_values"]:
            backed |= tokens(v)
    allow_path = os.path.join(SITE, "claims-allow.txt")
    allowed = {line.strip() for line in open(allow_path) if line.strip() and not line.startswith("#")} if os.path.exists(allow_path) else set()
    src = open(os.path.join(SITE, "src", "copy.ts"), encoding="utf-8").read()
    literals = re.findall(r'"((?:[^"\\]|\\.)*)"|`((?:[^`\\]|\\.)*)`', src)
    count = 0
    for dq, bt in literals:
        text = re.sub(r"\$\{[^}]*\}", " ", dq or bt)
        for tok in tokens(text):
            count += 1
            if tok not in backed and tok not in allowed:
                fail(f"src/copy.ts: number {tok} in interface text is not a claim display value or allowed")
    return count


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SITE, "dist", "data.json")
    data = json.load(open(path))
    check_data(data)
    n_html = check_html(data) if os.path.exists(os.path.join(SITE, "dist", "index.html")) else 0
    n_copy = check_copy(data)
    for p in problems:
        print("FAIL", p)
    print(f"projection check {'FAIL' if problems else 'PASS'}: {len(data['cases'])} cases, {len(data['claims'])} claims, "
          f"{n_html} claim sentences in index.html, {n_copy} numbers in interface text, {len(problems)} problem(s)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
