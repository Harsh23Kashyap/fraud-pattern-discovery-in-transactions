"""One replicate of the extension: plant bursts, rebuild the planted units, score every arm in each population.

PROTOCOL.md (Methods and Analysis plan) is the specification. A replicate draws its host card-months
first (distinct, uniform over the card-month pool), then for each plant in template order its burst and
its day. Every evaluation (one window and one population) keeps, for each planted unit, its features and
each arm's score, rank counts and top-k probability (tied scores in random order), plus each arm's k
highest scores, so the probabilities can be checked from the record alone.
"""
import numpy as np

from . import arms, clock, plants, ranking, venn

KINDS = {"lockstep": 0, "random": 1, "cardhistory": 2}
POPULATIONS = {"n>=10": 10, "all": 1}
PAPER_LABEL = {"T1": "Double Machine-gun", "T2": "Penny Hunter", "T3": "Bursty Poster"}
SCORED = arms.EXTENSION_ARMS + arms.VENN_SCORES
VENN_HEATMAP_SCORES = ("A1", "V-MG-$", "V-Small-$")


def plant_rng(seed, kind, replicate):
    return np.random.default_rng([seed, KINDS[kind], replicate])


def forest_seeds(seed, kind, replicate):
    g = np.random.default_rng([seed, KINDS[kind], replicate, 1])
    return int(g.integers(2 ** 31)), int(g.integers(2 ** 31))


def schedule(replicates, card_day_replicates, random_replicates, all_units_replicates=None):
    """(kind, replicate, evaluations) in run order; all_units_replicates=None evaluates all units in every replicate."""
    plan = []
    for r in range(replicates):
        evaluations = [("card-month", "n>=10")]
        if all_units_replicates is None or r < all_units_replicates:
            evaluations.append(("card-month", "all"))
        if r < card_day_replicates:
            evaluations.append(("card-day", "n>=10"))
        plan.append(("lockstep", r, evaluations))
    for r in range(random_replicates):
        plan.append(("random", r, [("card-month", "n>=10")]))
    return plan


def clock_luts(pools):
    extra = max(t.n for t in plants.TEMPLATES)
    return {w: clock.expected_distinct_gaps(int(p.table["n"].max()) + extra, clock.WINDOW_MINUTES[w])
            for w, p in pools.items()}


def draw_plants(cm_pool, kind, per_template, rng):
    order = [t for t in plants.TEMPLATES for _ in range(per_template)]
    hosts = rng.choice(len(cm_pool), size=len(order), replace=False)
    out = []
    for template, host in zip(order, hosts):
        key = int(cm_pool.table["key"][host])
        if kind == "lockstep":
            burst = plants.make_burst(template, rng)
        elif kind == "random":
            burst = plants.make_random_burst(template, cm_pool.amount[cm_pool.lo[host]:cm_pool.hi[host]], rng)
        else:
            raise ValueError(kind)
        placed = plants.place_on_host(burst, key, rng)
        out.append({"template": template.name, "host_key": key, "host_n": int(cm_pool.table["n"][host]),
                    "day": int(placed["day"]), "card_day_key": int(placed["card_day_key"]),
                    "ts_min": [int(v) for v in placed["ts_min"]],
                    "amount_cents": [int(v) for v in placed["amount_cents"]]})
    return out


def planted_table(pool, window, plant_list):
    keys = [p["host_key"] if window == "card-month" else p["card_day_key"] for p in plant_list]
    if len(set(keys)) != len(keys):
        raise ValueError(f"two plants share a {window} unit")
    return pool.with_units([pool.unit_with(key, p["ts_min"], p["amount_cents"]) for key, p in zip(keys, plant_list)])


def evaluate(table, plant_idx, min_n, k, seed_b1, seed_b2, clock_lut):
    """Score the units with at least min_n transactions; lines and forests are fitted on those units only."""
    eligible = table["n"] >= min_n
    plant_idx = np.asarray(plant_idx)
    if not eligible[plant_idx].all():
        raise ValueError("a planted unit falls below the population's transaction floor")
    sub = {name: v[eligible] for name, v in table.items()}
    where = (np.cumsum(eligible) - 1)[plant_idx]
    scores, fitted, cpu = arms.score_extension(sub, seed_b1, seed_b2, clock_lut)
    planted = np.zeros(len(sub["n"]), dtype=bool)
    planted[where] = True
    record = {"units": int(len(sub["n"])), "k": int(k),
              "lines": {h: {"C": fitted[h]["C"], "theta": fitted[h]["theta"]} for h in fitted},
              "cpu_s": cpu, "top": {}, "composition": {}, "plants": []}
    above, tied, prob = {}, {}, {}
    for a in SCORED:
        above[a], tied[a] = ranking.rank_counts(scores[a], where)
        prob[a] = np.clip((k - above[a]) / tied[a], 0.0, 1.0)
        top, equal_kth = ranking.top_threshold(scores[a], k)
        record["top"][a] = {"scores": [float(v) for v in top], "count_equal_kth": equal_kth}
    over_line = arms.above_line(sub, fitted["MG-t"])
    n_p99 = float(np.quantile(sub["n"], 0.99))
    for a in arms.EXTENSION_ARMS:
        top_i = ranking.top_indices(scores[a], k)
        record["composition"][a] = {
            "planted": float(np.mean(planted[top_i])), "above_MG-t_line": float(np.mean(over_line[top_i])),
            "n_le_3": float(np.mean(sub["n"][top_i] <= 3)), "n_ge_p99": float(np.mean(sub["n"][top_i] >= n_p99)),
            "median_zero": float(np.mean(sub["median"][top_i] == 0))}
    record["n_p99"] = n_p99
    marks = [prob[a] >= 0.5 for a in VENN_HEATMAP_SCORES]
    labels = venn.labels(*marks)
    for j, i in enumerate(where):
        record["plants"].append({
            "n": int(sub["n"][i]), "dg": int(sub["dg"][i]), "da": int(sub["da"][i]), "median": float(sub["median"][i]),
            "score": {a: float(scores[a][i]) for a in SCORED},
            "above": {a: int(above[a][j]) for a in SCORED}, "tied": {a: int(tied[a][j]) for a in SCORED},
            "p": {a: float(prob[a][j]) for a in SCORED},
            "venn_marks": [bool(m[j]) for m in marks],
            "venn_labels": [name for name in venn.LABELS if labels[name][j]]})
    return record


def run_replicate(pools, kind, replicate, evaluations, per_template, k, seed, luts):
    rng = plant_rng(seed, kind, replicate)
    seed_b1, seed_b2 = forest_seeds(seed, kind, replicate)
    plant_list = draw_plants(pools["card-month"], kind, per_template, rng)
    record = {"kind": kind, "replicate": replicate, "seeds": {"B1": seed_b1, "B2": seed_b2},
              "plants": plant_list, "evaluations": []}
    tables = {}
    for window, population in evaluations:
        if window not in tables:
            tables[window] = planted_table(pools[window], window, plant_list)
        table, idx = tables[window]
        ev = evaluate(table, idx, POPULATIONS[population], k, seed_b1, seed_b2, luts[window])
        record["evaluations"].append({"window": window, "population": population, **ev})
    return record


def planted_rows(records, kind, window, population):
    """One row per planted unit of the matching evaluations: replicate, template and the evaluation's plant record."""
    rows = []
    for rec in records:
        if rec["kind"] != kind:
            continue
        for ev in rec["evaluations"]:
            if ev["window"] == window and ev["population"] == population:
                for plant, unit in zip(rec["plants"], ev["plants"]):
                    rows.append({"replicate": rec["replicate"], "template": plant["template"], **unit})
    return rows
