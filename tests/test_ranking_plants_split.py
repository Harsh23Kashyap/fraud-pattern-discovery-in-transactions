import numpy as np

from fgd import features, plants, ranking, split
from fgd.pool import Pool


def test_topk_probability_with_ties():
    scores = np.array([5.0, 4.0, 4.0, 4.0, 1.0])
    p = ranking.topk_probability(scores, 2, [0, 1, 2, 3, 4])
    assert np.allclose(p, [1.0, 1 / 3, 1 / 3, 1 / 3, 0.0])
    assert np.isclose(p.sum(), 2.0)


def test_rank_against_counts_the_new_unit_in_ties():
    ref = np.array([3.0, 2.0, 2.0])
    assert ranking.rank_against(ref, [2.0], 2)[0] == 1 / 3
    assert ranking.rank_against(ref, [9.0], 1)[0] == 1.0


def test_mcnemar_counts():
    res = ranking.mcnemar_exact([1, 1, 1, 0, 0], [1, 0, 0, 0, 1])
    assert res["only_first"] == 2 and res["only_second"] == 1 and res["discordant"] == 3
    assert 0 < res["p_exact"] <= 1


def test_templates_follow_the_printed_rows():
    t1, t2, t3 = plants.TEMPLATES
    assert (t1.n, t2.n, t3.n) == (66, 65, 16)
    for t in plants.TEMPLATES:
        assert len(t.gaps_s) == 13 and len(t.amounts_cents) == 14
    assert sum(t1.gaps_s) == 4630 and t2.gaps_s[8] == 13688 and max(t3.gaps_s) == 2


def test_bursts_fit_in_one_day_and_use_template_values():
    rng = np.random.default_rng(4)
    for t in plants.TEMPLATES:
        for _ in range(200):
            b = plants.make_burst(t, rng)
            assert len(b["minute_of_day"]) == t.n
            assert b["minute_of_day"].min() >= 0 and b["minute_of_day"].max() <= 1439
            assert np.all(np.diff(b["minute_of_day"]) >= 0)
            assert set(b["amount_cents"]) <= set(t.amounts_cents)


def test_place_on_host_keeps_the_month():
    key = features.unit_keys(np.array([7]), np.array([2]), np.array([2016]), np.array([2]), np.array([0]), "card-month")[0]
    rng = np.random.default_rng(5)
    burst = plants.make_burst(plants.TEMPLATES[2], rng)
    placed = plants.place_on_host(burst, key, rng)
    days = placed["ts_min"] // 1440
    assert len(set(days)) == 1
    user, card, d, _ = features.decode_key(np.int64(placed["card_day_key"]), "card-day")
    assert (int(user), int(card), int(d)) == (7, 2, int(days[0]))
    assert 1 <= placed["day"] <= 29


def test_pool_planting_matches_direct_computation():
    rng = np.random.default_rng(6)
    n = 3000
    rows = {"user": rng.integers(0, 5, n), "card": rng.integers(0, 2, n), "year": np.full(n, 2015),
            "month": rng.integers(1, 3, n), "amount_cents": rng.integers(0, 9000, n)}
    day = rng.integers(1, 28, n)
    rows["ts_min"] = (np.array([plants.days_since_epoch(2015, int(m), int(d)) for m, d in zip(rows["month"], day)]) * 1440
                      + rng.integers(0, 1440, n))
    pool = Pool(rows, "card-month")
    host = 3
    extra_ts = np.array([pool.ts[pool.lo[host]], pool.ts[pool.lo[host]] + 1])
    extra_am = np.array([99, 99])
    i, unit = pool.unit_with(pool.table["key"][host], extra_ts, extra_am)
    assert i == host
    mask = features.unit_keys(rows["user"], rows["card"], rows["year"], rows["month"], rows["ts_min"], "card-month") == pool.table["key"][host]
    direct = features.compute(np.full(mask.sum() + 2, pool.table["key"][host]),
                              np.r_[rows["ts_min"][mask], extra_ts], np.r_[rows["amount_cents"][mask], extra_am])
    for k in ("n", "dg", "da", "median"):
        assert unit[k] == direct[k][0]
    table, where = pool.with_units([(i, unit), (-1, dict(unit, key=-5))])
    assert where[0] == host and where[1] == len(pool)
    assert table["n"][host] == unit["n"] and len(table["n"]) == len(pool) + 1


def test_split_rule_is_fixed():
    users = [str(u) for u in range(2000)]
    dev = [u for u in users if split.is_dev(u)]
    assert 300 < len(dev) < 500
    assert all(0 <= split.bucket(u) < 100 for u in users)
    assert split.bucket("0") == split.bucket("0")
