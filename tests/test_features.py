import numpy as np

from fgd import features


def test_counts_gaps_amounts_and_median():
    keys = np.array([5, 5, 5, 5, 9, 9, 9])
    ts = np.array([100, 103, 103, 110, 0, 50, 51])
    cents = np.array([99, 99, 250, 99, 1000, 2000, 3001])
    t = features.compute(keys, ts, cents)
    assert list(t["key"]) == [5, 9]
    assert list(t["n"]) == [4, 3]
    # key 5: gaps 3, 0, 7 -> three distinct; key 9: gaps 50, 1
    assert list(t["dg"]) == [3, 2]
    assert list(t["da"]) == [2, 3]
    assert t["median"][0] == 0.99
    assert t["median"][1] == 20.00


def test_input_order_does_not_matter():
    rng = np.random.default_rng(0)
    keys = rng.integers(0, 50, 2000)
    ts = rng.integers(0, 10_000, 2000)
    cents = rng.integers(0, 500, 2000)
    a = features.compute(keys, ts, cents)
    p = rng.permutation(2000)
    b = features.compute(keys[p], ts[p], cents[p])
    for k in a:
        assert np.array_equal(a[k], b[k])


def test_zero_gaps_counted_or_dropped():
    keys = np.zeros(5, dtype=np.int64)
    ts = np.array([10, 10, 10, 11, 11])
    cents = np.ones(5, dtype=np.int64)
    assert features.compute(keys, ts, cents)["dg"][0] == 2
    assert features.compute(keys, ts, cents, drop_zero_gaps=True)["dg"][0] == 1


def test_single_transaction_has_no_gap():
    t = features.compute(np.array([1]), np.array([7]), np.array([500]))
    assert t["n"][0] == 1 and t["dg"][0] == 0 and t["da"][0] == 1 and t["median"][0] == 5.0


def test_even_count_median_is_mean_of_middle_pair():
    t = features.compute(np.zeros(4), np.arange(4), np.array([100, 300, 200, 1000]))
    assert t["median"][0] == 2.5


def test_units_and_key_round_trip():
    user = np.array([0, 0, 1999])
    card = np.array([0, 3, 8])
    year = np.array([1991, 2020, 2005])
    month = np.array([1, 12, 6])
    ts = np.array([0, 1440 * 3 + 5, 1440 * 13_000])
    cm = features.unit_keys(user, card, year, month, ts, "card-month")
    u, c, y, m = features.decode_key(cm, "card-month")
    assert list(u) == [0, 0, 1999] and list(c) == [0, 3, 8] and list(y) == [1991, 2020, 2005] and list(m) == [1, 12, 6]
    cd = features.unit_keys(user, card, year, month, ts, "card-day")
    u, c, d, _ = features.decode_key(cd, "card-day")
    assert list(d) == [0, 3, 13_000]


def test_charges_only_drops_refunds():
    rows = {"amount_cents": np.array([-500, 0, 700]), "ts_min": np.array([1, 2, 3])}
    out = features.charges_only(rows)
    assert list(out["amount_cents"]) == [0, 700] and list(out["ts_min"]) == [2, 3]
