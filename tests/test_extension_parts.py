import numpy as np
import pytest

from fgd import arms, clock, features, plants, ranking, split, study
from fgd.pool import Pool


def test_expected_distinct_gaps_small_cases_and_independence():
    lut = clock.expected_distinct_gaps(5, 1440, sims=200)
    assert lut[0] == 0 and lut[1] == 0 and lut[2] == 1.0
    assert 1.0 <= lut[3] <= 2.0 and 1.0 <= lut[5] <= 4.0
    longer = clock.expected_distinct_gaps(9, 1440, sims=200)
    assert np.array_equal(lut, longer[:6])


def test_expected_distinct_gaps_bend_at_a_coarse_clock():
    lut = clock.expected_distinct_gaps(320, 30 * 1440, sims=100)
    assert lut[20] / 19 > 0.95
    assert lut[320] / 319 < 0.75


def test_below_score_is_one_sided_and_uses_the_out_line_formula():
    lut = np.array([0.0, 0.0, 1.0, 2.0, 3.0, 4.0])
    table = {"n": np.array([1, 5, 5, 5]), "dg": np.array([0, 4, 2, 1])}
    s = clock.below_score(table, lut)
    assert s[0] == 0 and s[1] == 0
    assert np.isclose(s[2], 2.0 * np.log(3.0)) and np.isclose(s[3], 4.0 * np.log(4.0))
    with pytest.raises(ValueError):
        clock.below_score({"n": np.array([6]), "dg": np.array([1])}, lut)


def test_random_burst_keeps_count_and_uses_host_amounts():
    rng = np.random.default_rng(7)
    host = np.array([1234, 5678, 91011])
    for t in plants.TEMPLATES:
        b = plants.make_random_burst(t, host, rng)
        assert len(b["minute_of_day"]) == t.n
        assert b["minute_of_day"].min() >= 0 and b["minute_of_day"].max() <= 1439
        assert set(b["amount_cents"]) <= set(host.tolist())
    with pytest.raises(ValueError):
        plants.make_random_burst(plants.TEMPLATES[0], [], rng)


def test_rank_counts_and_top_threshold_reproduce_topk_probability():
    rng = np.random.default_rng(8)
    scores = rng.integers(0, 30, 500).astype(float)
    items = np.arange(0, 500, 7)
    above, tied = ranking.rank_counts(scores, items)
    k = 40
    assert np.allclose(np.clip((k - above) / tied, 0, 1), ranking.topk_probability(scores, k, items))
    top, equal_kth = ranking.top_threshold(scores, k)
    assert len(top) == k and np.all(np.diff(top) <= 0)
    assert np.array_equal(top, np.sort(scores)[::-1][:k]) and equal_kth == int(np.sum(scores == top[-1]))
    assert ranking.top_threshold(scores, 0)[1] == 0


def test_split_sides_are_disjoint_and_cover_every_user():
    users = [str(u) for u in range(2000)]
    dev = {u for u in users if split.is_dev(u)}
    cohort = {u for u in users if split.is_cohort(u)}
    assert not dev & cohort and dev | cohort == set(users)
    assert len(dev) == 402


def _rows(seed, users=40, months=6, days=4):
    rng = np.random.default_rng(seed)
    out = {k: [] for k in ("user", "card", "year", "month", "ts_min", "amount_cents")}
    for u in range(users):
        for m in range(1, months + 1):
            n = int(rng.integers(1, 60))
            day = rng.integers(1, days + 1, n)
            out["user"] += [u] * n
            out["card"] += [0] * n
            out["year"] += [2015] * n
            out["month"] += [m] * n
            out["ts_min"] += [plants.days_since_epoch(2015, m, int(d)) * 1440 + int(rng.integers(0, 1440)) for d in day]
            out["amount_cents"] += rng.integers(1, 20000, n).tolist()
    return {k: np.asarray(v, dtype=np.int64) for k, v in out.items()}


def test_replicate_records_are_reproducible_and_complete():
    rows = _rows(9)
    pools = {"card-month": Pool(rows, "card-month"), "card-day": Pool(rows, "card-day")}
    luts = study.clock_luts(pools)
    evaluations = [("card-month", "n>=10"), ("card-month", "all"), ("card-day", "n>=10")]
    a = study.run_replicate(pools, "lockstep", 3, evaluations, 1, 5, 11, luts)
    b = study.run_replicate(pools, "lockstep", 3, evaluations, 1, 5, 11, luts)
    for ev_a, ev_b in zip(a["evaluations"], b["evaluations"]):
        for k in ("cpu_s",):
            ev_a.pop(k)
            ev_b.pop(k)
    assert a == b
    assert len(a["plants"]) == 3 and [p["template"] for p in a["plants"]] == ["T1", "T2", "T3"]
    for ev in a["evaluations"]:
        assert len(ev["plants"]) == 3
        for unit in ev["plants"]:
            for arm in study.SCORED:
                p = unit["p"][arm]
                assert np.isclose(p, np.clip((ev["k"] - unit["above"][arm]) / unit["tied"][arm], 0, 1))
            assert unit["n"] >= 16
        for arm in study.SCORED:
            assert len(ev["top"][arm]["scores"]) == 5


def test_planted_unit_features_match_a_direct_computation():
    rows = _rows(10)
    pools = {"card-month": Pool(rows, "card-month")}
    luts = study.clock_luts(pools)
    rec = study.run_replicate(pools, "random", 0, [("card-month", "all")], 1, 5, 12, luts)
    for plant, unit in zip(rec["plants"], rec["evaluations"][0]["plants"]):
        keys = features.unit_keys(rows["user"], rows["card"], rows["year"], rows["month"], rows["ts_min"], "card-month")
        mask = keys == plant["host_key"]
        direct = features.compute(np.full(mask.sum() + len(plant["ts_min"]), plant["host_key"]),
                                  np.r_[rows["ts_min"][mask], plant["ts_min"]], np.r_[rows["amount_cents"][mask], plant["amount_cents"]])
        assert (unit["n"], unit["dg"], unit["da"]) == (direct["n"][0], direct["dg"][0], direct["da"][0])
        assert unit["median"] == direct["median"][0]


def test_population_floor_refuses_a_planted_unit_below_it():
    table = {"key": np.arange(30), "n": np.r_[np.full(29, 20), 5], "dg": np.r_[np.full(29, 19), 4],
             "da": np.full(30, 10), "median": np.full(30, 12.0)}
    with pytest.raises(ValueError):
        study.evaluate(table, [29], 10, 5, 1, 2, np.zeros(30))


def test_score_extension_names_every_arm():
    rows = _rows(11)
    table = Pool(rows, "card-month").table
    lut = clock.expected_distinct_gaps(int(table["n"].max()), clock.WINDOW_MINUTES["card-month"], sims=50)
    scores, fitted, cpu = arms.score_extension(table, 1, 2, lut)
    assert set(arms.EXTENSION_ARMS + arms.VENN_SCORES) <= set(scores)
    assert all(len(v) == len(table["n"]) for v in scores.values())
    assert set(cpu) == {"lines", "A3", "B1", "B2 and B3"}


def test_schedule_order():
    plan = study.schedule(3, 1, 2)
    assert [(k, r) for k, r, _ in plan] == [("lockstep", 0), ("lockstep", 1), ("lockstep", 2), ("random", 0), ("random", 1)]
    assert plan[0][2] == [("card-month", "n>=10"), ("card-month", "all"), ("card-day", "n>=10")]
    assert plan[1][2] == [("card-month", "n>=10"), ("card-month", "all")]
    assert plan[3][2] == [("card-month", "n>=10")]
    sealed = study.schedule(4, 0, 1, all_units_replicates=2)
    assert [len(ev) for _, _, ev in sealed] == [2, 2, 1, 1, 1]
