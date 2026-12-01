import numpy as np
import pytest

from fgd import stats


def _result(delta, lo, hi, discordant=100, p=0.001):
    return {"delta_points": delta, "ci95": [lo, hi], "discordant": discordant, "p_sign_flip": p}


def test_classify_follows_the_decision_table():
    assert stats.classify(_result(12, 6, 18)) == stats.FIRST
    assert stats.classify(_result(4, 1, 7)) == stats.INCONCLUSIVE
    assert stats.classify(_result(1, -3, 4.9)) == stats.TIE
    assert stats.classify(_result(1, -3, 5.0)) == stats.INCONCLUSIVE
    assert stats.classify(_result(-9, -14, -4)) == stats.SECOND
    assert stats.classify(_result(2, -6, 10)) == stats.INCONCLUSIVE
    assert stats.classify(_result(12, 6, 18, discordant=19)) == stats.TOO_FEW
    assert stats.classify(_result(12, 6, 18, p=0.2)) == stats.INCONCLUSIVE
    assert stats.classify(_result(12, 6, 18), p_value=0.06) == stats.INCONCLUSIVE


def test_mechanism_reading():
    assert stats.mechanism(stats.FIRST, stats.FIRST) == "one-sided reading"
    assert stats.mechanism(stats.FIRST, stats.TIE) == "line, not side"
    assert stats.mechanism(stats.FIRST, stats.INCONCLUSIVE) == "no mechanism claim"
    assert stats.mechanism(stats.TIE, stats.FIRST) == "Isolation Forest adequate"
    assert stats.mechanism(stats.SECOND, stats.TIE) == "negative finding"
    assert stats.mechanism(stats.TOO_FEW, stats.TIE) == "inconclusive"


def test_holm_adjustment():
    adj = stats.holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert np.isclose(adj["a"], 0.03) and np.isclose(adj["c"], 0.06) and np.isclose(adj["b"], 0.06)
    assert stats.holm({"x": 0.6, "y": 0.7}) == {"x": 1.0, "y": 1.0}


def test_paired_uses_replicate_means_and_is_deterministic():
    rng = np.random.default_rng(1)
    reps = np.repeat(np.arange(30), 10)
    a = rng.random(300)
    b = np.clip(a - 0.1 + rng.normal(0, 0.05, 300), 0, 1)
    r1 = stats.paired(reps, a, b, 5)
    r2 = stats.paired(reps, a, b, 5)
    assert r1 == r2
    assert np.isclose(r1["delta_points"], 100 * (a - b).mean())
    lo, hi = r1["ci95"]
    assert lo < r1["delta_points"] < hi and r1["p_sign_flip"] < 0.001


def test_sign_flip_p_is_one_for_a_zero_difference_and_counts_the_observed_flip():
    assert stats.sign_flip_p(np.zeros(10), 1, flips=1000) == 1.0
    p = stats.sign_flip_p(np.full(12, 2.0), 1, flips=20_000)
    assert 1 / 20_001 <= p < 0.002


def test_unequal_replicates_are_refused():
    with pytest.raises(ValueError):
        stats.replicate_means([0, 0, 1], [1.0, 1.0, 1.0])


def test_variance_components_recover_a_replicate_effect():
    rng = np.random.default_rng(2)
    reps = np.repeat(np.arange(400), 20)
    values = rng.normal(0, 2.0, 400)[reps] + rng.normal(0, 3.0, len(reps))
    vc = stats.variance_components(reps, values)
    assert abs(vc["between"] - 4.0) < 0.8 and abs(vc["within"] - 9.0) < 0.5
