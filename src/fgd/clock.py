"""Distinct gaps expected under random timing at a one-minute clock: the reference curve of arm A3.

For a unit of n transactions, expected_distinct_gaps gives the mean number of distinct values among
the n - 1 gaps between consecutive times when the n times are independent uniform draws from the
minutes of the window (30 days of 1,440 minutes for a card-month, 1,440 minutes for a card-day).
Each n is simulated from its own stream, default_rng([seed, window_minutes, n]), so one value never
depends on which other values were asked for. A3 scores a unit below the curve with OddBall's
out-line formula, as A1 does below its fitted line, and gives 0 on or above it.
"""
import numpy as np

WINDOW_MINUTES = {"card-month": 30 * 1440, "card-day": 1440}
SIMS = 400
SEED = 20261205


def expected_distinct_gaps(n_max, window_minutes, sims=SIMS, seed=SEED):
    """Lookup table indexed by n, for n = 0 .. n_max (0 below n = 2)."""
    lut = np.zeros(int(n_max) + 1)
    for n in range(2, int(n_max) + 1):
        rng = np.random.default_rng([seed, window_minutes, n])
        t = np.sort(rng.integers(0, window_minutes, size=(sims, n)), axis=1)
        g = np.sort(np.diff(t, axis=1), axis=1)
        lut[n] = 1.0 + np.count_nonzero(np.diff(g, axis=1), axis=1).mean()
    return lut


def below_score(table, lut):
    n = np.asarray(table["n"])
    if len(n) and n.max() >= len(lut):
        raise ValueError(f"lookup table covers n up to {len(lut) - 1}, the table has n = {n.max()}")
    score = np.zeros(len(n))
    ok = n >= 2
    y = np.asarray(table["dg"], dtype=float)[ok]
    e = lut[n[ok]]
    if np.any(y < 1):
        raise ValueError("a unit with at least 2 transactions has no distinct gap")
    s = np.maximum(y, e) / np.minimum(y, e) * np.log(np.abs(y - e) + 1.0)
    score[ok] = np.where(y < e, s, 0.0)
    return score
