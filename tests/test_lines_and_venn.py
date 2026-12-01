import itertools
import math

import numpy as np

from fgd import lines, venn


def test_fit_recovers_power_law():
    rng = np.random.default_rng(1)
    x = rng.integers(1, 500, 20_000).astype(float)
    y = 0.8 * x ** 0.9 * np.exp(rng.normal(0, 0.05, len(x)))
    line = lines.fit(x, y)
    assert abs(line["theta"] - 0.9) < 0.02
    assert abs(line["C"] - 0.8) < 0.05


def test_out_line_matches_oddball_formula():
    line = {"C": 1.0, "theta": 1.0}
    x, y = np.array([10.0]), np.array([2.0])
    expected = (10 / 2) * math.log(abs(2 - 10) + 1)
    assert math.isclose(lines.out_line(x, y, line, "below")[0], expected)
    assert math.isclose(lines.out_line(x, y, line, "both")[0], expected)


def test_one_sided_scores_zero_on_and_above_the_line():
    line = {"C": 1.0, "theta": 1.0}
    x = np.array([10.0, 10.0, 10.0])
    y = np.array([12.0, 10.0, 4.0])
    below = lines.out_line(x, y, line, "below")
    both = lines.out_line(x, y, line, "both")
    assert below[0] == 0 and below[1] == 0 and below[2] > 0
    assert both[0] > 0 and both[1] == 0


def test_venn_truth_table():
    combos = list(itertools.product([False, True], repeat=3))
    s1, s2, s3 = (np.array(c) for c in zip(*combos))
    lab = venn.labels(s1, s2, s3)
    for i, (a, b, c) in enumerate(combos):
        assert lab["Double Machine-gun"][i] == (a and b)
        assert lab["Penny Hunter"][i] == (a and c)
        assert lab["Bursty Poster"][i] == (a and not b and not c)
        if not a:
            assert not any(lab[k][i] for k in lab)
    triple = combos.index((True, True, True))
    assert lab["Double Machine-gun"][triple] and lab["Penny Hunter"][triple]
