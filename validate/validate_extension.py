"""Separate validation of the extension run (PROTOCOL.md, Validation scope). It never imports fgd.

Run from the package root with the environment's interpreter:
    environment/.venv/bin/python validate/validate_extension.py --out results/extension-validation.json
"""
import argparse
import copy
import hashlib
import json
import os
import platform
import sys
import time
from collections import Counter, defaultdict

import numpy as np
import pyarrow
import scipy
from scipy import stats as sps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vlib as V  # noqa: E402

PROTOCOL_SETTINGS = {"seed": 20261210, "k": 100, "per_template": 10, "replicates": 220, "all_units_replicates": 60,
                     "card_day_replicates": 0, "random_replicates": 40}
DECISION_RULE = {"margin_points": 5.0, "discordant_floor": 20, "alpha": 0.05, "bootstrap_draws": 10000,
                 "sign_flips": 100000, "seed": 20261211}
ARCHIVE_SHA256 = "e9f589a0958f40d60f81b1a2e8428db86e00c05755caf44fb055827976c0efa2"
MEMBER_SHA256 = "68c438319cf27614d5564b7b520814036f0d7e087b3a17d8c15081848e0f02de"
MEMBER_BYTES = 2_354_626_737
ROWS_IN_FILE = 24_386_900
USERS_IN_FILE = 2_000
PRIMARY = ("A1", "B2")
SECONDARY = (("B3 vs B2", "B3", "B2", "n>=10"), ("A1 vs B3", "A1", "B3", "n>=10"), ("A3 vs A1", "A3", "A1", "n>=10"),
             ("B2 vs B1", "B2", "B1", "n>=10"), ("A1 vs B2, all units", "A1", "B2", "all"))
BLOCKS = (("lockstep, card-month, n>=10", "lockstep", "n>=10"), ("lockstep, card-month, all", "lockstep", "all"),
          ("random, card-month, n>=10", "random", "n>=10"))
COMPOSITION_KEYS = ("planted", "above_MG-t_line", "n_le_3", "n_ge_p99", "median_zero")
TEMPLATE_ORDER = ["T1"] * 10 + ["T2"] * 10 + ["T3"] * 10
REL_TOL = 1e-9
ABS_TOL = 1e-9
DIST_ALPHA = 1e-6
CLOCK_SIMS = 2000
CLOCK_SEED = 7_000_001

RUN = "results/extension/run-001"
COHORT = "results/extension/cohort-001/cohort.json"
NPZ = "work/extension-cohort.npz"
RECEIPTS = "results/extension/receipts"
DEV = "results/baseline/run-001/dev-slice.json"
ARCHIVE = "../../cache/tabformer/transactions.tgz"
SEAL = "results/freeze.json"


def rel(a, b):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if a.shape != b.shape:
        return float("inf")
    if a.size == 0:
        return 0.0
    return float(np.max(np.abs(a - b) / np.maximum(np.abs(b), 1e-300)))


def absdiff(a, b):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if a.shape != b.shape:
        return float("inf")
    return float(np.max(np.abs(a - b))) if a.size else 0.0


def check(name, ok, detail, layer="content"):
    return {"name": name, "ok": bool(ok), "detail": detail, "layer": layer}


class Tally:
    def __init__(self):
        self.total, self.bad, self.notes = Counter(), Counter(), defaultdict(Counter)
        self.examples, self.maxdiff = defaultdict(list), defaultdict(float)

    def add(self, name, ok, example=""):
        self.total[name] += 1
        if not ok:
            self.bad[name] += 1
            if len(self.examples[name]) < 3:
                self.examples[name].append(example)

    def diff(self, name, value):
        self.maxdiff[name] = max(self.maxdiff[name], float(value))

    def note(self, name, label):
        self.notes[name][label] += 1

    def merge(self, other):
        self.total.update(other.total)
        self.bad.update(other.bad)
        for k, v in other.notes.items():
            self.notes[k].update(v)
        for k, v in other.examples.items():
            self.examples[k] = (self.examples[k] + v)[:3]
        for k, v in other.maxdiff.items():
            self.maxdiff[k] = max(self.maxdiff[k], v)


def load_templates(path):
    with open(path) as f:
        raw = json.load(f)["templates"]
    return {t: {"transactions": v["transactions"], "label": v["label"], "gaps_s": v["gaps_s"],
                "cents": [int(round(a * 100)) for a in v["amounts"]]} for t, v in raw.items()}


def load_inputs(pkg):
    def j(rel_path):
        with open(os.path.join(pkg, rel_path)) as f:
            return json.load(f)

    with open(os.path.join(pkg, RUN, "replicates.jsonl")) as f:
        records = [json.loads(line) for line in f]
    extension = j(f"{RUN}/extension.json")
    with np.load(os.path.join(pkg, NPZ)) as z:
        arrays = {k: z[k] for k in z.files}
    return {"records": records, "extension": extension, "analysis": j(f"{RUN}/analysis.json"), "cohort": j(COHORT),
            "dev": j(DEV), "arrays": arrays, "lut": np.asarray(extension["clock_lut"]["card-month"], dtype=float)}


def hash_layer(pkg):
    """Checks on the files as they are on disk: hashes against receipts, the seal and the protocol pins."""
    out, files = [], {}

    def h(rel_path):
        if rel_path not in files:
            files[rel_path] = V.sha256_file(os.path.join(pkg, rel_path))
        return files[rel_path]

    rc = {n: V.read_receipt(os.path.join(pkg, RECEIPTS, f"{n}.json.gz"))
          for n in ("pytest-001", "build-cohort-001", "extension-001", "analysis-001", "cardhistory-001")}
    bad = [n for n, r in rc.items() if r.get("returncode") != 0 or r.get("timed_out")]
    out.append(check("stage 9 receipts exited 0", not bad, f"5 receipts read; failed: {bad or 'none'}", "hash"))

    ext, an, co = (json.load(open(os.path.join(pkg, p))) for p in (f"{RUN}/extension.json", f"{RUN}/analysis.json", COHORT))
    rep, extp, anp = f"{RUN}/replicates.jsonl", f"{RUN}/extension.json", f"{RUN}/analysis.json"
    links = [
        ("replicates.jsonl", h(rep), [ext["replicates_sha256"], an["replicates_sha256"], rc["extension-001"]["output_sha256"][rep],
                                      rc["analysis-001"]["input_sha256"][rep]]),
        ("extension.json", h(extp), [rc["extension-001"]["output_sha256"][extp], rc["analysis-001"]["input_sha256"][extp]]),
        ("analysis.json", h(anp), [rc["analysis-001"]["output_sha256"][anp]]),
        ("cohort.json", h(COHORT), [rc["build-cohort-001"]["output_sha256"][COHORT], rc["extension-001"]["input_sha256"][COHORT]]),
        ("extension-cohort.npz", h(NPZ), [rc["extension-001"]["input_sha256"][NPZ]]),
    ]
    broken = [name for name, have, want in links if any(w != have for w in want)]
    out.append(check("file hashes match the receipts and records", not broken,
                     "; ".join(f"{name} {have[:12]}" for name, have, _ in links) + f"; mismatched: {broken or 'none'}", "hash"))

    archive_hash = V.sha256_file(os.path.join(pkg, ARCHIVE))
    with open(os.path.join(pkg, "environment/inputs.json")) as f:
        pin = json.load(f)["tabformer"]
    ok = archive_hash == ARCHIVE_SHA256 == pin["sha256"] == co["archive_sha256"] == \
        rc["build-cohort-001"]["input_sha256"][ARCHIVE] and pin["member_sha256_expected"] == MEMBER_SHA256
    out.append(check("archive equals the protocol's pin", ok, f"transactions.tgz sha256 {archive_hash}", "hash"))

    with open(os.path.join(pkg, SEAL)) as f:
        seal = json.load(f)
    changed = [p for p, d in seal["files"].items() if not os.path.exists(os.path.join(pkg, p)) or h(p) != d]
    seal_hash, proto_hash = h(SEAL), h("PROTOCOL.md")
    stamped = all(r["sealed"]["seal_sha256"] == seal_hash and r["sealed"]["protocol_sha256"] == proto_hash for r in (ext, an, co))
    ok = not changed and stamped and seal["files"].get("PROTOCOL.md") == proto_hash
    out.append(check("seal intact and named by every output", ok,
                     f"{len(seal['files'])} sealed files rehashed, changed: {changed or 'none'}; freeze.json {seal_hash[:12]}, "
                     f"PROTOCOL.md {proto_hash[:12]} in cohort.json, extension.json and analysis.json", "hash"))

    off = sorted({(n, p) for n, r in rc.items() for p, d in r.get("code_sha256", {}).items()
                  if p in seal["files"] and seal["files"][p] != d})
    covered = {p for r in rc.values() for p in r.get("code_sha256", {}) if p in seal["files"]}
    out.append(check("receipts ran the sealed code", not off,
                     f"{len(covered)} sealed paths appear in the receipts' code hashes; differing: {off or 'none'}", "hash"))

    same = co["arrays_sha256"] == ext["cohort_arrays_sha256"]
    out.append(check("cohort arrays hash is the same value in cohort.json and extension.json", same,
                     f"{co['arrays_sha256'][:12]}; its definition lives in producer code, so the value is not recomputed here; "
                     "the npz file hash above and the archive comparison below stand in for it", "hash"))
    return out, files


def array_context(arrays):
    amt = arrays["amount_cents"]
    charge = amt >= 0
    key = V.unit_key(arrays["user"], arrays["card"], arrays["year"], arrays["month"])
    ck, cts, camt = key[charge], arrays["ts_min"][charge], amt[charge]
    order = np.argsort(ck, kind="stable")
    return {"feats": V.unit_features(ck, cts, camt), "key_sorted": ck[order], "ts_sorted": cts[order],
            "amt_sorted": camt[order], "key_all": key, "charge": charge}


def context(inp, state):
    if "ctx" not in state:
        state["ctx"] = array_context(inp["arrays"])
    return state["ctx"]


def group_cohort(inp, state):
    parse, member_sha, member_bytes = state["archive"]
    arrays, co, dev = inp["arrays"], inp["cohort"], inp["dev"]
    ctx = context(inp, state)
    out = []
    users = np.unique(parse["user"])
    buckets = {int(u): V.bucket(int(u)) for u in users}
    cohort_users = sorted(u for u, b in buckets.items() if b >= V.COHORT_MIN_BUCKET)
    dev_users = sorted(u for u, b in buckets.items() if b < V.COHORT_MIN_BUCKET)
    ok = member_sha == MEMBER_SHA256 and member_bytes == MEMBER_BYTES and len(parse["user"]) == ROWS_IN_FILE
    out.append(check("archive member streamed and hashed", ok,
                     f"card_transaction.v1.csv: {member_bytes:,} bytes, {len(parse['user']):,} rows, sha256 {member_sha[:12]}"))
    ok = (len(users) == USERS_IN_FILE and cohort_users == sorted(co["cohort_user_ids"]) and co["cohort_user_ids"] == sorted(co["cohort_user_ids"])
          and dev_users == sorted(dev["dev_user_ids"]) and len(cohort_users) == co["cohort_users"])
    out.append(check("split rule recomputed for every user in the archive", ok,
                     f"{len(users):,} users; buckets 20 to 99 give {len(cohort_users):,} cohort users (cohort.json lists "
                     f"{len(co['cohort_user_ids']):,}), buckets 0 to 19 give {len(dev_users)} (dev-slice.json lists {len(dev['dev_user_ids'])})"))
    npz_users = np.unique(arrays["user"])
    overlap = set(co["cohort_user_ids"]) & set(dev_users)
    ok = not overlap and co["dev_users_in_cohort"] == 0 and npz_users.tolist() == cohort_users
    out.append(check("no development user in the cohort or its arrays", ok,
                     f"development users in cohort.json's list: {len(overlap)}; users in the npz: {len(npz_users):,}, "
                     f"equal to the recomputed cohort: {npz_users.tolist() == cohort_users}"))

    keep = np.isin(parse["user"], np.array(cohort_users))
    cols = sorted(arrays)
    differing = [c for c in cols if c != "ts_min" and not np.array_equal(parse[c][keep], arrays[c])]
    ts = V.days_since_epoch(arrays["year"], arrays["month"], arrays["day"]) * V.DAY_MINUTES + arrays["minute"]
    if not np.array_equal(ts, arrays["ts_min"]):
        differing.append("ts_min")
    ok = cols == sorted(co["columns"]) and not differing
    out.append(check("cohort arrays equal an independent parse of the archive", ok,
                     f"{int(keep.sum()):,} cohort rows in file order, {len(cols)} columns compared value by value "
                     f"(ts_min as minutes since 1970-01-01); differing: {differing or 'none'}"))
    dev_rows = int(np.isin(parse["user"], np.array(dev_users)).sum())
    out.append(check("development slice row count", dev_rows == dev["dev_rows"] and len(dev_users) == dev["dev_users"],
                     f"{dev_rows:,} rows of {len(dev_users)} development users; dev-slice.json says {dev['dev_rows']:,}"))

    amt, charge = arrays["amount_cents"], ctx["charge"]
    f = ctx["feats"]
    cid = V.card_id(arrays["user"], arrays["card"])
    day_key = cid[charge] * 1_000_000 + V.days_since_epoch(arrays["year"], arrays["month"], arrays["day"])[charge]
    _, day_n = np.unique(day_key, return_counts=True)
    counts = {
        "rows_in_file": len(parse["user"]), "users_in_file": len(users), "cohort_users": len(cohort_users),
        "dev_users_in_cohort": len(overlap), "cohort_rows": len(amt), "cohort_cards": len(np.unique(cid)),
        "refund_rows": int((amt < 0).sum()), "charge_rows": int(charge.sum()),
        "card_months_all_rows": len(np.unique(ctx["key_all"])), "card_months_charges": len(f["key"]),
        "card_months_charges_n_ge_10": int((f["n"] >= 10).sum()), "card_days_charges": len(day_n),
        "card_days_charges_n_ge_10": int((day_n >= 10).sum()),
        "max_n": {"card-month": int(f["n"].max()), "card-day": int(day_n.max())},
    }
    wrong = {k: (v, co.get(k)) for k, v in counts.items() if co.get(k) != v}
    out.append(check("cohort.json counts recomputed", not wrong,
                     f"{len(counts)} counts, e.g. {counts['cohort_rows']:,} rows, {counts['card_months_charges']:,} card-months, "
                     f"{counts['card_months_charges_n_ge_10']:,} with at least 10 charges; differing: {wrong or 'none'}"))
    state["counts"] = counts
    return out


def group_settings(inp, state):
    ext, an, co = inp["extension"], inp["analysis"], inp["cohort"]
    ok = (ext["settings"] == PROTOCOL_SETTINGS and an["settings"] == PROTOCOL_SETTINGS and an["decision_rule"] == DECISION_RULE
          and ext["deviations_from_protocol"] == {} and an["deviations_from_protocol"] == {})
    out = [check("settings equal PROTOCOL.md", ok, f"extension and analysis settings {PROTOCOL_SETTINGS}, decision rule "
                 f"{DECISION_RULE}, deviations recorded: {ext['deviations_from_protocol'] or 'none'}")]
    ok = (ext["units"] == {"card-month": co["card_months_charges"]} and ext["cohort_summary"] == COHORT
          and an["run"] == RUN and an["replicates_sha256"] == ext["replicates_sha256"] and ext["replicates_file"] == f"{RUN}/replicates.jsonl")
    out.append(check("extension.json and analysis.json name the same run and cohort", ok,
                     f"units {ext['units']}, cohort summary {ext['cohort_summary']}, run {an['run']}"))
    return out


def expected_plan():
    s = PROTOCOL_SETTINGS
    both, primary = [["card-month", "n>=10"], ["card-month", "all"]], [["card-month", "n>=10"]]
    return ([["lockstep", r, both if r < s["all_units_replicates"] else primary] for r in range(s["replicates"])]
            + [["random", r, primary] for r in range(s["random_replicates"])])


def group_plan(inp, state):
    recs, ext = inp["records"], inp["extension"]
    plan = expected_plan()
    got = [[r["kind"], r["replicate"], [[e["window"], e["population"]] for e in r["evaluations"]]] for r in recs]
    first = next((i for i, (a, b) in enumerate(zip(got, plan)) if a != b), None)
    out = [check("schedule equals PROTOCOL.md", ext["plan"] == plan,
                 "220 lockstep replicates, the first 60 also on all card-months, then 40 random-timing replicates")]
    out.append(check("replicates appear once each, in schedule order", got == plan,
                     f"{len(got)} records; first out of place: {first if first is not None else 'none'}"))
    plants = sum(len(r["plants"]) for r in recs)
    evals = sum(len(r["evaluations"]) for r in recs)
    pe = Counter((r["kind"], e["population"]) for r in recs for e in r["evaluations"] for _ in e["plants"])
    want = {("lockstep", "n>=10"): 6600, ("lockstep", "all"): 1800, ("random", "n>=10"): 1200}
    out.append(check("totals", plants == 7800 and evals == 320 and dict(pe) == want,
                     f"{plants:,} plants, {evals} evaluations, planted units per block {dict(pe)}"))
    return out


def check_record(rec, ctx, lut, tpl):
    t = Tally()
    data = {"kind": rec["kind"], "replicate": rec["replicate"], "wall_s": rec.get("wall_s"), "evals": {}}
    kind, r = rec["kind"], rec["replicate"]
    c = {"lockstep": 0, "random": 1}.get(kind, -1)
    want = None
    if c >= 0:
        s = np.random.default_rng([V.PLANT_SEED, c, r, 1]).integers(0, 2 ** 31, size=2)
        want = {"B1": int(s[0]), "B2": int(s[1])}
    t.add("forest seeds recomputed", want is not None and rec.get("seeds") == want, f"{kind} {r}")
    plants = rec["plants"]
    tags = [p["template"] for p in plants]
    t.add("plants per replicate and template order", tags == TEMPLATE_ORDER and len({p["host_key"] for p in plants}) == len(plants),
          f"{kind} {r}: {Counter(tags)}")
    F = ctx["feats"]
    rebuilt, host_amounts = [], []
    for j, p in enumerate(plants):
        where = f"{kind} {r} plant {j}"
        lo = np.searchsorted(ctx["key_sorted"], p["host_key"], "left")
        hi = np.searchsorted(ctx["key_sorted"], p["host_key"], "right")
        host_ts, host_amt = ctx["ts_sorted"][lo:hi], ctx["amt_sorted"][lo:hi]
        t.add("hosts exist with the recorded charge count", hi > lo and hi - lo == p["host_n"], where)
        cid, mindex = V.split_host_key(p["host_key"])
        cid2, day0 = V.split_card_day_key(p["card_day_key"])
        ts_b = np.asarray(p["ts_min"], dtype=np.int64)
        amt_b = np.asarray(p["amount_cents"], dtype=np.int64)
        y, m, dd = V.month_of_day(day0)
        t.add("keys, day and month agree", cid == cid2 and (y - 1900) * 12 + m - 1 == mindex and dd == p["day"]
              and len(ts_b) > 0 and ts_b[0] // V.DAY_MINUTES == day0, where)
        spec = tpl.get(p["template"])
        t.add("burst sizes match the templates", spec is not None and len(ts_b) == spec["transactions"] == len(amt_b), where)
        t.add("burst times in order and inside the burst's day", len(ts_b) > 1 and bool(np.all(np.diff(ts_b) >= 0))
              and ts_b[0] // V.DAY_MINUTES == day0 == ts_b[-1] // V.DAY_MINUTES, where)
        if kind == "lockstep" and spec is not None:
            t.add("lockstep amounts are printed amounts", set(amt_b.tolist()) <= set(spec["cents"]), where)
            t.add("lockstep minute gaps feasible from the printed gaps", V.lockstep_minutes_feasible(ts_b, spec["gaps_s"]), where)
        elif kind == "random":
            t.add("random-timing amounts come from the host's charges", set(amt_b.tolist()) <= set(host_amt.tolist()), where)
        rebuilt.append(V.one_unit_features(np.concatenate([host_ts, ts_b]), np.concatenate([host_amt, amt_b])))
        host_amounts.append(len(host_amt))
    host_idx = np.searchsorted(F["key"], [p["host_key"] for p in plants])
    host_idx = np.clip(host_idx, 0, len(F["key"]) - 1)
    found = F["key"][host_idx] == np.array([p["host_key"] for p in plants])
    t.add("host keys present in the unit table", bool(found.all()), f"{kind} {r}")
    data["host_n"] = [p["host_n"] for p in plants]
    data["templates"] = tags
    data["starts"] = [(int(p["ts_min"][0]) % V.DAY_MINUTES, int(p["ts_min"][-1] - p["ts_min"][0])) for p in plants if p["ts_min"]]
    data["days"] = [(p["day"], *V.month_of_day(V.split_card_day_key(p["card_day_key"])[1])[:2]) for p in plants]
    data["lockstep_amounts"] = [(p["template"], p["amount_cents"]) for p in plants] if kind == "lockstep" else []

    for e in rec["evaluations"]:
        pop = e["population"]
        wh = f"{kind} {r} {pop}"
        n, dg, da, med = F["n"].copy(), F["dg"].copy(), F["da"].copy(), F["median"].copy()
        for i, b in zip(host_idx, rebuilt):
            n[i], dg[i], da[i], med[i] = b["n"], b["dg"], b["da"], b["median"]
        sel = n >= 10 if pop == "n>=10" else np.ones(len(n), dtype=bool)
        idx = np.flatnonzero(sel)
        pos = np.clip(np.searchsorted(idx, host_idx), 0, len(idx) - 1)
        nn, gg, aa, mm = n[sel], dg[sel], da[sel], med[sel]
        t.add("population sizes", e["units"] == len(nn) and bool(np.all(idx[pos] == host_idx)) and e["k"] == V.K, wh)
        p99 = float(np.percentile(nn, 99))
        t.add("99th percentile of n", e["n_p99"] == p99, wh)
        for j, (rp, b) in enumerate(zip(e["plants"], rebuilt)):
            ok = rp["n"] == b["n"] and rp["dg"] == b["dg"] and rp["da"] == b["da"] and abs(rp["median"] - b["median"]) <= ABS_TOL
            t.add("planted features rebuilt from host charges and burst rows", ok, f"{wh} plant {j}")
        for name, x, y in (("MG-t", nn - 1, gg), ("MG-$", nn, aa), ("Small-$", nn, np.maximum(mm, 0.01))):
            cfit, th = V.fit_line(x, y)
            d = max(rel(cfit, e["lines"][name]["C"]), rel(th, e["lines"][name]["theta"]))
            t.diff("line fits recomputed from all units", d)
            t.add("line fits recomputed from all units", d <= REL_TOL, f"{wh} {name}")
        scores = V.line_arm_scores(nn, gg, aa, mm, e["lines"], lut)
        e_t = V.line_value(e["lines"]["MG-t"], nn - 1)
        p_re = {}
        for arm in V.LINE_ARMS:
            s = scores[arm]
            asc = np.sort(s)
            top = asc[::-1][:V.K]
            rec_top = e["top"][arm]
            d = rel(top, rec_top["scores"])
            kth = asc[len(asc) - V.K]
            t.diff("line-arm top 100 recomputed from all units", d)
            t.add("line-arm top 100 recomputed from all units",
                  d <= REL_TOL and int(np.count_nonzero(s == kth)) == rec_top["count_equal_kth"], f"{wh} {arm}")
            rec_scores = [pl["score"][arm] for pl in e["plants"]]
            d = rel(s[pos], rec_scores)
            t.diff("line-arm scores at planted units", d)
            t.add("line-arm scores at planted units", d <= REL_TOL, f"{wh} {arm}")
            above, tied = V.rank_counts(asc, s[pos])
            ok = above.tolist() == [pl["above"][arm] for pl in e["plants"]] and tied.tolist() == [pl["tied"][arm] for pl in e["plants"]]
            t.add("line-arm rank counts recomputed from all units", ok, f"{wh} {arm}")
            p_re[arm] = V.topk_probability(above, tied)
            if arm in V.ARMS:
                planted = np.zeros(len(nn), dtype=bool)
                planted[pos] = True
                masks = {"planted": planted, "above_MG-t_line": gg > e_t, "n_le_3": nn <= 3, "n_ge_p99": nn >= p99,
                         "median_zero": mm == 0}
                above_k, tied_k = s > kth, s == kth
                rc = e["composition"][arm]
                reading = V.makeup_readings({key: rc.get(key, np.nan) for key in COMPOSITION_KEYS},
                                            {key: int(np.count_nonzero(above_k & masks[key])) for key in COMPOSITION_KEYS},
                                            {key: masks[key][tied_k] for key in COMPOSITION_KEYS},
                                            V.K - int(np.count_nonzero(above_k)))
                t.add("top-100 make-up recomputed", reading is not None and sorted(rc) == sorted(COMPOSITION_KEYS), f"{wh} {arm}")
                t.note("top-100 make-up recomputed", reading or "no reading")
        for arm in V.FOREST_ARMS:
            L = np.asarray(e["top"][arm]["scores"], dtype=float)
            ceq = e["top"][arm]["count_equal_kth"]
            sk = L[-1] if len(L) else np.nan
            gt_k, eq_k = int(np.count_nonzero(L > sk)), int(np.count_nonzero(L == sk))
            ok = (len(L) == V.K and bool(np.all(np.diff(L) <= 0)) and bool(np.all(L <= 0)) and gt_k + eq_k == V.K and ceq >= eq_k)
            t.add("forest-arm top lists sorted and consistent", ok, f"{wh} {arm}")
            ab, ti = [], []
            for j, pl in enumerate(e["plants"]):
                s, a, tt = pl["score"][arm], pl["above"][arm], pl["tied"][arm]
                if s > sk:
                    ok = bool(np.any(L == s)) and a == int(np.count_nonzero(L > s)) and tt == int(np.count_nonzero(L == s))
                elif s == sk:
                    ok = a == gt_k and tt == ceq
                else:
                    ok = a >= gt_k + ceq and tt >= 1
                t.add("forest-arm plant records agree with the top lists", ok and s <= 0, f"{wh} {arm} plant {j}")
                ab.append(a)
                ti.append(max(tt, 1))
            p_re[arm] = V.topk_probability(ab, ti)
            scores_p = np.array([pl["score"][arm] for pl in e["plants"]])
            tied_planted = int(np.count_nonzero(scores_p == sk))
            reading = V.makeup_readings({"planted": e["composition"][arm].get("planted", np.nan)},
                                        {"planted": int(np.count_nonzero(scores_p > sk))},
                                        {"planted": np.arange(max(ceq, tied_planted)) < tied_planted}, V.K - gt_k)
            t.add("top-100 make-up recomputed", reading is not None, f"{wh} {arm} planted share")
            t.note("top-100 make-up recomputed", reading or "no reading")
        for arm in V.LINE_ARMS + V.FOREST_ARMS:
            d = absdiff(p_re[arm], [pl["p"][arm] for pl in e["plants"]])
            t.diff("top-100 probabilities recomputed", d)
            t.add("top-100 probabilities recomputed", d <= 1e-12, f"{wh} {arm}")
        marks, labels = [], []
        for j, pl in enumerate(e["plants"]):
            mk = [bool(p_re[V.MARK_ARM[h]][j] >= 0.5) for h in V.HEATMAPS]
            lb = V.venn_labels(mk)
            t.add("Venn marks and labels", pl["venn_marks"] == mk and set(pl["venn_labels"]) == lb
                  and len(pl["venn_labels"]) == len(lb), f"{wh} plant {j}")
            marks.append(mk)
            labels.append(lb)
        data["evals"][pop] = {
            "p": {arm: p_re[arm] for arm in V.ARMS}, "below": (gg[pos] < e_t[pos]).tolist(), "marks": marks, "labels": labels,
            "units": e["units"], "composition": e["composition"], "cpu_s": e["cpu_s"],
        }
    return t, data


def record_hash(rec):
    return hashlib.sha256(json.dumps(rec, sort_keys=True).encode()).hexdigest()


def group_records(inp, state):
    state["rec_data"] = None
    ctx = context(inp, state)
    cache = state.setdefault("record_cache", {})
    tally, rec_data = Tally(), []
    for rec in inp["records"]:
        h = record_hash(rec)
        if h not in cache:
            cache[h] = check_record(rec, ctx, inp["lut"], state["templates"])
        t, data = cache[h]
        tally.merge(t)
        rec_data.append(data)
    state["rec_data"] = rec_data
    out = []
    for name in tally.total:
        bad, total = tally.bad[name], tally.total[name]
        detail = f"{total - bad:,} of {total:,} pass"
        if name in tally.maxdiff:
            detail += f"; largest difference {tally.maxdiff[name]:.3g}"
        if name in tally.notes:
            detail += "; readings: " + ", ".join(f"{label} {count:,}" for label, count in sorted(tally.notes[name].items()))
        if bad:
            detail += f"; first failures: {tally.examples[name]}"
        out.append(check(name, bad == 0, detail))
    return out


def group_distributions(inp, state):
    """The generator's draws against PROTOCOL.md's description, pooled over plants, each at alpha 1e-6."""
    rec_data, tpl, co = state["rec_data"], state["templates"], inp["cohort"]
    out = []
    for name in ("T1", "T2", "T3"):
        cents = tpl[name]["cents"]
        values = sorted(set(cents))
        obs = Counter(a for d in rec_data for tag, amts in d["lockstep_amounts"] if tag == name for a in amts)
        total = sum(obs.values())
        expected = [total * cents.count(v) / len(cents) for v in values]
        observed = [obs.get(v, 0) for v in values]
        extra = total - sum(observed)
        p = float(sps.chisquare(observed, expected).pvalue) if total and extra == 0 and len(values) > 1 else 0.0
        out.append(check(f"lockstep {name} amounts drawn from the 14 printed rows", p > DIST_ALPHA and extra == 0,
                         f"{total:,} amounts; chi-square p {p:.3g} against the printed multiplicities; values outside the set: {extra}"))
    host_n = [h for d in rec_data for h in d["host_n"]]
    small = sum(1 for h in host_n if h < 10)
    share = (co["card_months_charges"] - co["card_months_charges_n_ge_10"]) / co["card_months_charges"]
    p = float(sps.binomtest(small, len(host_n), share).pvalue) if host_n else 0.0
    out.append(check("hosts drawn uniformly from all card-months", p > DIST_ALPHA,
                     f"{small} of {len(host_n):,} hosts have fewer than 10 charges, against {share:.4f} of card-months; binomial p {p:.3g}"))
    u = np.array([start / (V.DAY_MINUTES - span) for d in rec_data for start, span in d["starts"]])
    obs = np.histogram(np.clip(u, 0, 1 - 1e-12), bins=10, range=(0, 1))[0]
    p = float(sps.chisquare(obs).pvalue) if obs.sum() else 0.0
    out.append(check("burst start uniform over the starts that keep the burst in its day", p > DIST_ALPHA,
                     f"{obs.sum():,} bursts; start minute over (1440 minus span) in tenths {obs.tolist()}; chi-square p {p:.3g}. "
                     "PROTOCOL.md says 'a start second uniform on the day'; no recorded burst crosses midnight"))
    obs, exp = np.zeros(4), np.zeros(4)
    for d in rec_data:
        for day, y, m in d["days"]:
            dim = V.days_in_month(y, m)
            obs[(4 * (day - 1)) // dim] += 1
            for dd in range(1, dim + 1):
                exp[(4 * (dd - 1)) // dim] += 1 / dim
    p = float(sps.chisquare(obs, exp).pvalue) if obs.sum() else 0.0
    out.append(check("burst day uniform over the host's month", p > DIST_ALPHA,
                     f"quarters of the month {obs.astype(int).tolist()} against {np.round(exp, 1).tolist()}; chi-square p {p:.3g}"))
    return out


def stack(rec_data, kind, pop, arm):
    rows = [d["evals"][pop]["p"][arm] for d in rec_data if d["kind"] == kind and pop in d["evals"]]
    return np.array(rows, dtype=float)


def compare_result(mine, recorded, extra_keys=()):
    exact = ("replicates", "planted_units", "discordant", "only_first", "only_second") + tuple(extra_keys)
    close = ("delta_points", "recall_first_points", "recall_second_points", "sd_replicate_means_points")
    bad = [k for k in exact if mine.get(k) != recorded.get(k)]
    bad += [k for k in close if not abs(mine[k] - recorded[k]) <= ABS_TOL]
    if absdiff(mine["ci95"], recorded["ci95"]) > ABS_TOL:
        bad.append("ci95")
    if mine["p_sign_flip"] != recorded["p_sign_flip"]:
        bad.append("p_sign_flip")
    if rel(mine["p_mcnemar_exact"], recorded["p_mcnemar_exact"]) > REL_TOL and not (mine["p_mcnemar_exact"] == recorded["p_mcnemar_exact"] == 0):
        bad.append("p_mcnemar_exact")
    return bad


def public(res):
    return {k: v for k, v in res.items() if not k.startswith("_")}


def group_statistics(inp, state):
    an, rec_data = inp["analysis"], state["rec_data"]
    out, recomputed = [], {}
    prim = V.compare_arms(stack(rec_data, "lockstep", "n>=10", "A1"), stack(rec_data, "lockstep", "n>=10", "B2"))
    prim["category"] = V.category(prim["delta_points"], prim["ci95"], prim["p_sign_flip"], prim["discordant"])
    rp = an["primary"]
    labels_ok = (rp["first"], rp["second"], rp["kind"], rp["window"], rp["population"]) == ("A1", "B2", "lockstep", "card-month", "n>=10")
    bad = compare_result(prim, rp, ("category",)) + ([] if labels_ok else ["labels"])
    out.append(check("primary endpoint recomputed", not bad,
                     f"A1 minus B2 {prim['delta_points']:.4f} points over {prim['replicates']} replicates and {prim['planted_units']:,} "
                     f"planted card-months, 95% interval {prim['ci95'][0]:.4f} to {prim['ci95'][1]:.4f}, sign-flip p {prim['p_sign_flip']:.3g} "
                     f"({prim['flips_at_least_observed']} of 100,000 flips reached it), discordant {prim['discordant']} "
                     f"({prim['only_first']} A1 only, {prim['only_second']} B2 only), category '{prim['category']}'; differing: {bad or 'none'}"))
    recomputed["primary"] = public(prim)

    sec = {}
    for name, first, second, pop in SECONDARY:
        sec[name] = V.compare_arms(stack(rec_data, "lockstep", pop, first), stack(rec_data, "lockstep", pop, second))
    adjusted = V.holm([sec[name]["p_sign_flip"] for name, *_ in SECONDARY])
    rows, wrong = [], []
    for (name, first, second, pop), ph in zip(SECONDARY, adjusted):
        s = sec[name]
        s["p_holm"] = ph
        s["category"] = V.category(s["delta_points"], s["ci95"], ph, s["discordant"])
        rs = an["secondary"].get(name, {})
        bad = compare_result(s, rs, ("category",)) if rs else ["missing"]
        if rs and (abs(ph - rs["p_holm"]) > 1e-15 or (rs["first"], rs["second"], rs["population"]) != (first, second, pop)):
            bad.append("p_holm or labels")
        wrong += [f"{name}: {b}" for b in bad]
        rows.append(f"{name} {s['delta_points']:+.2f} ({s['ci95'][0]:.2f} to {s['ci95'][1]:.2f}) Holm p {ph:.3g} {s['category']}")
    out.append(check("secondary comparisons recomputed with Holm", not wrong and sorted(an["secondary"]) == sorted(n for n, *_ in SECONDARY),
                     "; ".join(rows) + f"; differing: {wrong or 'none'}"))
    recomputed["secondary"] = {k: public(v) for k, v in sec.items()}

    reading = V.mechanism(prim["category"], sec["B3 vs B2"]["category"])
    out.append(check("mechanism reading", reading == an["mechanism_reading"], f"primary '{prim['category']}' with S1 "
                     f"'{sec['B3 vs B2']['category']}' gives '{reading}'; analysis.json says '{an['mechanism_reading']}'"))
    recomputed["mechanism_reading"] = reading

    a12 = V.compare_arms(stack(rec_data, "lockstep", "n>=10", "A1"), stack(rec_data, "lockstep", "n>=10", "A2"))
    bad = compare_result(a12, an["a1_vs_a2_structural"])
    out.append(check("A1 against A2", not bad and a12["discordant"] == 0,
                     f"{a12['discordant']} discordant planted card-months, difference {a12['delta_points']}, p {a12['p_sign_flip']}; differing: {bad or 'none'}"))
    ok = an["card_day_a1_vs_b2"] is None and an["descriptive"].get("lockstep, card-day, n>=10", 0) is None
    out.append(check("card-day blocks empty, as the protocol dropped that window", ok, "card_day_a1_vs_b2 and the card-day block are null"))

    alt = {}
    for construction in ("choice", "uniform"):
        means = [prim["_means"]] + [sec[name]["_means"] for name, *_ in SECONDARY]
        alt[construction] = [V.sign_flip_count(m, construction) for m in means]
    same = all(v == [prim["flips_at_least_observed"]] + [sec[n]["flips_at_least_observed"] for n, *_ in SECONDARY] for v in alt.values())
    out.append(check("sign-flip p does not depend on how the signs are drawn", same,
                     f"PROTOCOL.md fixes the generator, not the call; flips reaching the observed mean with integers, choice and "
                     f"uniform draws: {[prim['flips_at_least_observed']] + [sec[n]['flips_at_least_observed'] for n, *_ in SECONDARY]}, "
                     f"{alt['choice']}, {alt['uniform']}"))

    wrong, notes = [], []
    for block, kind, pop in BLOCKS:
        rb = an["descriptive"].get(block)
        evs = [d["evals"][pop] for d in rec_data if d["kind"] == kind and pop in d["evals"]]
        tags = [d["templates"] for d in rec_data if d["kind"] == kind and pop in d["evals"]]
        if not rb or not evs:
            wrong.append(f"{block}: missing")
            continue
        R = len(evs)
        planted = R * len(evs[0]["below"])
        if (rb["replicates"], rb["planted_units"]) != (R, planted):
            wrong.append(f"{block}: counts")
        for arm in V.ARMS:
            P = stack(rec_data, kind, pop, arm)
            recall = P.mean(axis=1) * 100
            ra = rb["recall_points"][arm]
            if abs(recall.mean() - ra["recall_points"]) > ABS_TOL or absdiff(V.bootstrap_ci(recall), ra["ci95"]) > ABS_TOL \
                    or (ra["replicates"], ra["planted_units"]) != (R, planted):
                wrong.append(f"{block}: recall {arm}")
            for tname in ("T1", "T2", "T3"):
                mask = np.array([[g == tname for g in row] for row in tags])
                if abs(P[mask].mean() * 100 - rb["recall_by_template_points"][arm][tname]) > ABS_TOL:
                    wrong.append(f"{block}: template recall {arm} {tname}")
        below = np.array([e["below"] for e in evs], dtype=float)
        if abs(below.mean() - rb["share_below_MG-t_line"]) > ABS_TOL:
            wrong.append(f"{block}: share below line")
        for tname in ("T1", "T2", "T3"):
            label = state["templates"][tname]["label"]
            sel = [(e["labels"][j], e["marks"][j]) for e, row in zip(evs, tags) for j, g in enumerate(row) if g == tname]
            share = np.mean([label in lb for lb, _ in sel])
            marked = {h: float(np.mean([mk[i] for _, mk in sel])) for i, h in enumerate(V.HEATMAPS)}
            rv = rb["venn"][tname]
            if abs(share - rv["paper_label_share"]) > ABS_TOL or absdiff(list(marked.values()), [rv["marked_share"][h] for h in V.HEATMAPS]) > ABS_TOL:
                wrong.append(f"{block}: venn {tname}")
        if abs(np.mean([e["units"] for e in evs]) - rb["units_mean"]) > ABS_TOL:
            wrong.append(f"{block}: units mean")
        for arm in V.ARMS:
            for key in COMPOSITION_KEYS:
                if abs(np.mean([e["composition"][arm][key] for e in evs]) - rb["composition_mean"][arm][key]) > ABS_TOL:
                    wrong.append(f"{block}: composition {arm} {key}")
        for key in rb["cpu_s_mean"]:
            if abs(np.mean([e["cpu_s"][key] for e in evs]) - rb["cpu_s_mean"][key]) > ABS_TOL:
                wrong.append(f"{block}: cpu {key}")
        notes.append(f"{block}: {R} replicates, {planted:,} planted")
    walls = {kind: float(np.mean([d["wall_s"] for d in rec_data if d["kind"] == kind])) for kind in ("lockstep", "random")}
    if absdiff(list(walls.values()), [an["wall_s_per_replicate_mean"][k] for k in walls]) > ABS_TOL:
        wrong.append("wall time means")
    out.append(check("descriptive measures recomputed", not wrong,
                     "; ".join(notes) + "; recall with intervals, recall by template, share below the MG-t line, Venn shares, "
                     f"unit counts, top-100 make-up, CPU and wall-time means; differing: {wrong or 'none'}"))
    state["recomputed"] = recomputed
    return out


def group_clock(inp, state):
    lut = inp["lut"]
    max_planted = max((max(p["n"] for e in d["evaluations"] for p in e["plants"]) for d in inp["records"]), default=0)
    mean, sd = state["clock_sim"]
    m = min(len(lut), len(mean))
    se = sd[:m] * np.sqrt(1 / 400 + 1 / CLOCK_SIMS)
    z = np.where(se > 0, np.abs(lut[:m] - mean[:m]) / np.where(se > 0, se, 1), np.abs(lut[:m] - mean[:m]) * 1e9)
    ok = len(lut) > max_planted and lut[0] == 0 and lut[1] == 0 and lut[2] == 1 and float(z.max()) <= 5
    return [check("A3 curve plausible against a separate simulation", ok,
                  f"{len(lut)} values cover n up to {len(lut) - 1} (largest planted n {max_planted}); largest gap to {CLOCK_SIMS} "
                  f"simulations per n with another seed is {float(z.max()):.2f} standard errors (bound 5)")]


GROUPS = (
    ("cohort", {"arrays", "cohort", "dev"}, group_cohort),
    ("settings", {"extension", "analysis", "cohort"}, group_settings),
    ("plan", {"records", "extension"}, group_plan),
    ("records", {"records", "arrays", "lut"}, group_records),
    ("distributions", {"records", "arrays", "cohort"}, group_distributions),
    ("statistics", {"records", "arrays", "lut", "analysis"}, group_statistics),
    ("clock", {"lut", "records"}, group_clock),
)


def run_suite(inp, state, touched=None, clean=None):
    results = {}
    for name, needs, fn in GROUPS:
        if touched is not None and not needs & touched:
            results[name] = clean[name]
            continue
        try:
            results[name] = fn(inp, state)
        except Exception as exc:
            results[name] = [check(f"{name} checks ran", False, f"{type(exc).__name__}: {exc}")]
    return results


def first_found(records, test):
    for ri, rec in enumerate(records):
        for ei, e in enumerate(rec["evaluations"]):
            for j, p in enumerate(e["plants"]):
                if test(rec, e, p):
                    return ri, ei, j
    raise LookupError("no plant matches")


def corruptions(state):
    """Planted corruptions; each returns the input names it touched."""
    def reorder(inp):
        r = inp["records"]
        r[3], r[4] = r[4], r[3]
        return {"records"}

    def swap_contents(inp):
        a, b = inp["records"][10], inp["records"][11]
        for key in ("seeds", "plants", "evaluations", "wall_s"):
            a[key], b[key] = b[key], a[key]
        return {"records"}

    def a1_score(inp):
        ri, ei, j = first_found(inp["records"], lambda r, e, p: p["score"]["A1"] > 0)
        inp["records"][ri]["evaluations"][ei]["plants"][j]["score"]["A1"] *= 1 + 1e-6
        return {"records"}

    def b2_score(inp):
        ri, ei, j = first_found(inp["records"], lambda r, e, p: p["p"]["B2"] == 1.0)
        inp["records"][ri]["evaluations"][ei]["plants"][j]["score"]["B2"] += 1e-9
        return {"records"}

    def drop_plant(inp):
        rec = inp["records"][7]
        del rec["plants"][5]
        for e in rec["evaluations"]:
            del e["plants"][5]
        return {"records"}

    def swap_host(inp):
        ctx = state["ctx"]
        f = ctx["feats"]
        rec = inp["records"][20]
        p = rec["plants"][0]
        _, mindex = V.split_host_key(p["host_key"])
        same_n = (f["n"] == p["host_n"]) & (f["key"] != p["host_key"])
        cand = f["key"][same_n & (f["key"] % 10_000 == mindex)]
        if not len(cand):
            cand = f["key"][same_n]
        cid = int(cand[0]) // 10_000
        _, day0 = V.split_card_day_key(p["card_day_key"])
        p["host_key"], p["card_day_key"] = int(cand[0]), cid * 1_000_000 + day0
        return {"records"}

    def dev_user_in_cohort(inp):
        ids = inp["cohort"]["cohort_user_ids"]
        dev = inp["dev"]["dev_user_ids"][0]
        ids[ids.index(next(u for u in ids if u > dev))] = dev
        ids.sort()
        return {"cohort"}

    def flip_template(inp):
        inp["records"][12]["plants"][0]["template"] = "T2"
        return {"records"}

    def flip_probability(inp):
        ri, ei, j = first_found(inp["records"], lambda r, e, p: p["p"]["B2"] == 1.0)
        inp["records"][ri]["evaluations"][ei]["plants"][j]["p"]["B2"] = 0.0
        return {"records"}

    def flip_venn(inp):
        ri, ei, j = first_found(inp["records"], lambda r, e, p: bool(p["venn_labels"]))
        inp["records"][ri]["evaluations"][ei]["plants"][j]["venn_labels"] = []
        return {"records"}

    def flip_category(inp):
        inp["analysis"]["primary"]["category"] = "tie"
        return {"analysis"}

    def shift_delta(inp):
        inp["analysis"]["primary"]["delta_points"] += 0.01
        return {"analysis"}

    def unprinted_amount(inp):
        p = inp["records"][30]["plants"][0]
        p["amount_cents"][0] = 98 if p["amount_cents"][0] != 98 else 97
        return {"records"}

    def array_amount(inp):
        p = inp["records"][0]["plants"][0]
        ctx = state["ctx"]
        lo = int(np.searchsorted(ctx["key_sorted"], p["host_key"], "left"))
        row = int(np.flatnonzero(ctx["charge"])[np.argsort(ctx["key_all"][ctx["charge"]], kind="stable")[lo]])
        a = dict(inp["arrays"])
        a["amount_cents"] = a["amount_cents"].copy()
        a["amount_cents"][row] += 1
        inp["arrays"] = a
        return {"arrays"}

    def line_constant(inp):
        inp["records"][40]["evaluations"][0]["lines"]["MG-t"]["C"] *= 1.001
        return {"records"}

    def top_list_order(inp):
        L = inp["records"][50]["evaluations"][0]["top"]["B2"]["scores"]
        i = next(i for i in range(len(L) - 1) if L[i] != L[i + 1])
        L[i], L[i + 1] = L[i + 1], L[i]
        return {"records"}

    return [
        ("two replicate lines swapped (reorder)", reorder),
        ("two replicates' contents swapped, indices kept (reorder)", swap_contents),
        ("one A1 score changed by one part in a million (score change)", a1_score),
        ("one B2 score of a found plant changed by 1e-9 (score change)", b2_score),
        ("one plant dropped from a replicate (membership change)", drop_plant),
        ("one host swapped for another card-month of the same month and size (membership change)", swap_host),
        ("one development user put in the cohort list (membership change)", dev_user_in_cohort),
        ("one template label flipped from T1 to T2 (label flip)", flip_template),
        ("one Venn label removed (label flip)", flip_venn),
        ("primary category flipped to tie in analysis.json (label flip)", flip_category),
        ("one top-100 probability changed from 1 to 0", flip_probability),
        ("primary difference in analysis.json shifted by 0.01 points", shift_delta),
        ("one burst amount changed to an unprinted value", unprinted_amount),
        ("one host charge in the cohort arrays changed by one cent", array_amount),
        ("one recorded MG-t line constant changed by 0.1%", line_constant),
        ("two adjacent B2 top-100 scores swapped (reorder)", top_list_order),
    ]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pkg", default=".")
    ap.add_argument("--out", required=True)
    ap.add_argument("--skip-corruptions", action="store_true")
    a = ap.parse_args()
    pkg = os.path.abspath(a.pkg)
    out_path = os.path.join(pkg, a.out)
    if os.path.exists(out_path):
        sys.exit(f"refusing to overwrite {a.out}")
    started = time.time()
    own = {p: V.sha256_file(os.path.join(pkg, p)) for p in ("validate/validate_extension.py", "validate/vlib.py", "validate/templates.json")}
    steps = {}
    hash_checks, files = hash_layer(pkg)
    steps["hash layer"] = time.time() - started
    inp = load_inputs(pkg)
    state = {"templates": load_templates(os.path.join(pkg, "validate/templates.json"))}
    t0 = time.time()
    state["archive"] = V.read_archive_columns(os.path.join(pkg, ARCHIVE))
    steps["archive parse"] = time.time() - t0
    t0 = time.time()
    state["clock_sim"] = V.simulate_clock_curve(len(inp["lut"]) - 1, CLOCK_SIMS, CLOCK_SEED)
    steps["clock simulation"] = time.time() - t0
    t0 = time.time()
    clean = run_suite(inp, state)
    steps["content checks"] = time.time() - t0
    content = [c for g in clean.values() for c in g]
    clean_ok = all(c["ok"] for c in content)
    tests = []
    if not a.skip_corruptions:
        t0 = time.time()
        base = {"records": inp["records"], "extension": inp["extension"], "analysis": inp["analysis"],
                "cohort": inp["cohort"], "dev": inp["dev"]}
        for name, fn in corruptions(state):
            bad = copy.deepcopy(base)
            bad["arrays"], bad["lut"] = inp["arrays"], inp["lut"]
            touched = fn(bad)
            st = dict(state)
            if touched & {"arrays", "lut"}:
                st = {k: state[k] for k in ("templates", "archive", "clock_sim")}
            res = run_suite(bad, st, touched, clean)
            failed = [c["name"] for g in res.values() for c in g if not c["ok"]]
            tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed, "inputs_touched": sorted(touched)})
        steps["corruption tests"] = time.time() - t0
    read = [f"{RUN}/replicates.jsonl", f"{RUN}/extension.json", f"{RUN}/analysis.json", COHORT, NPZ, SEAL, "PROTOCOL.md",
            "environment/inputs.json"]
    inputs = {p: files[p] for p in read if p in files}
    for p in (DEV, ARCHIVE) + tuple(f"{RECEIPTS}/{n}.json.gz" for n in ("build-cohort-001", "extension-001", "analysis-001")):
        inputs[p] = V.sha256_file(os.path.join(pkg, p))
    with open(out_path, "x") as fh:
        rec = {
            "validator": "validate/validate_extension.py",
            "validator_sha256": own,
            "label": "separately implemented local validation",
            "independence": ("Written from PROTOCOL.md, the raw outputs of stage 9, the paper's Section 3.3 and Figures 1b, 2b, 4b "
                             "and 5b. It imports no producer module (fgd), and its author never read the code under src/fgd. Before "
                             "its code was frozen the author had read the README files of src/, scripts/ and tests/ and three sealed "
                             "orchestration scripts (run_extension_chain.sh, with_receipt.py, check_seal.py), and read the four "
                             "sealed runners and parts of tests/test_runners.py only after that. The author had also read "
                             "CONTINUATION.md, which quotes stage 9's headline numbers, so the validation is not blind to them. "
                             "Separate context, not independent replication."),
            "inputs": inputs,
            "passed": bool(clean_ok and all(c["ok"] for c in hash_checks) and all(t["rejected"] for t in tests) and tests),
            "checks": hash_checks + content,
            "corruption_tests": tests,
            "recomputed": {"primary_endpoint": state.get("recomputed", {}).get("primary", {}).get("delta_points"),
                           **state.get("recomputed", {})},
            "tolerances": {"relative, scores and lines": REL_TOL, "absolute, points and shares": ABS_TOL,
                           "absolute, probabilities": 1e-12, "distribution checks, alpha": DIST_ALPHA,
                           "counts, categories, ranks, seeds, sign-flip p": "exact"},
            "corruption_method": ("Each corruption changes a deep copy of the parsed inputs. Every content check group that reads a "
                                  "touched input runs again; groups that read none keep their clean result. A corruption counts as "
                                  "rejected when at least one content check fails; the on-disk hash checks are not used for it."),
            "not_checked": [
                "Isolation Forest path lengths: B1, B2 and B3 scores are taken as recorded (PROTOCOL.md, Validation scope); only their "
                "consistency with the top-100 lists, their probabilities and the statistics built on them are checked, so a changed "
                "forest score that stays below the 100th place and leaves its probability at 0 cannot be seen.",
                "The top-100 make-up of B1, B2 and B3 apart from the planted share, which needs every unit's forest score.",
                "The cohort arrays' content hash value, whose definition is in producer code; the npz file hash and the archive "
                "comparison stand in for it.",
                "cardhistory.json, outside the validation scope.",
                "Gap draws of random-timing bursts, which leave no constraint beyond order and the one-day span.",
            ],
            "environment": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
                            "pyarrow": pyarrow.__version__},
            "seconds": {k: round(v, 1) for k, v in steps.items()} | {"total": round(time.time() - started, 1)},
        }
        json.dump(rec, fh, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
        fh.write("\n")
    failed = [c["name"] for c in rec["checks"] if not c["ok"]]
    print(f"passed: {rec['passed']}; checks {len(rec['checks']) - len(failed)} of {len(rec['checks'])} ok; "
          f"corruptions rejected {sum(t['rejected'] for t in tests)} of {len(tests)}; failed: {failed or 'none'}")
    print(f"primary endpoint recomputed: {rec['recomputed']['primary_endpoint']} points")
    return 0 if rec["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
