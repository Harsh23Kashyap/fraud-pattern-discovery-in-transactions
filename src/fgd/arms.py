"""The scoring arms of IDEAS.md and PROTOCOL.md, and the one-sided heatmap scores behind the Venn labels.

A1: OddBall out-line on the MG-t pair (distinct gaps against the number of gaps), below the line only.
A2: the same out-line on both sides. A3: the same formula below the random-timing curve of clock.py
in place of the fitted line. B1: Isolation Forest on four log features.
B2: Isolation Forest on six features (the four plus two log ratios). B3: B2's forest scored with the
one-sided path length on the two ratio features. Higher scores are more suspicious for every arm.
"""
import time

import numpy as np

from . import clock, iforest, lines

ARMS = ("A1", "A2", "B1", "B2", "B3")
EXTENSION_ARMS = ("A1", "A2", "A3", "B1", "B2", "B3")
VENN_SCORES = ("V-MG-$", "V-Small-$")
HEATMAPS = ("MG-t", "MG-$", "Small-$")
RATIO_COLUMNS = (4, 5)


def heatmap_xy(table, heatmap):
    """x, y of a heatmap in the line-fit orientation, and which units can be placed on it."""
    n = table["n"]
    if heatmap == "MG-t":
        return n - 1, table["dg"], n >= 2
    if heatmap == "MG-$":
        return n, table["da"], np.ones(len(n), dtype=bool)
    if heatmap == "Small-$":
        return n, np.maximum(table["median"], iforest.MEDIAN_FLOOR), np.ones(len(n), dtype=bool)
    raise ValueError(heatmap)


def fit_lines(table, fit_mask=None):
    fitted = {}
    for h in HEATMAPS:
        x, y, ok = heatmap_xy(table, h)
        use = ok if fit_mask is None else ok & fit_mask
        fitted[h] = lines.fit(x[use], y[use])
    return fitted


def heatmap_score(table, heatmap, line, side="below"):
    x, y, ok = heatmap_xy(table, heatmap)
    score = np.zeros(len(x))
    score[ok] = lines.out_line(x[ok], y[ok], line, side)
    return score


def above_line(table, line):
    """Units above the MG-t line: busier and more varied in their gaps than units of their size usually are."""
    x, y, ok = heatmap_xy(table, "MG-t")
    out = np.zeros(len(x), dtype=bool)
    out[ok] = y[ok] > line["C"] * x[ok].astype(float) ** line["theta"]
    return out


def score_all(table, seed_b1, seed_b2, check_sklearn=False):
    fitted = fit_lines(table)
    scores = {
        "A1": heatmap_score(table, "MG-t", fitted["MG-t"], "below"),
        "A2": heatmap_score(table, "MG-t", fitted["MG-t"], "both"),
        "V-MG-$": heatmap_score(table, "MG-$", fitted["MG-$"], "below"),
        "V-Small-$": heatmap_score(table, "Small-$", fitted["Small-$"], "below"),
    }
    checks = {}
    X4 = iforest.feature_matrix(table, iforest.FEATURES_4)
    forest4 = iforest.fit(X4, seed_b1)
    plain4, _ = iforest.path_lengths(forest4, X4)
    scores["B1"] = -plain4
    X6 = iforest.feature_matrix(table, iforest.FEATURES_6)
    forest6 = iforest.fit(X6, seed_b2)
    plain6, onesided6 = iforest.path_lengths(forest6, X6, monotone=RATIO_COLUMNS)
    scores["B2"] = -plain6
    scores["B3"] = -onesided6
    if check_sklearn:
        for name, forest, X, plain in (("B1", forest4, X4, plain4), ("B2", forest6, X6, plain6)):
            ours = iforest.sklearn_equivalent_scores(forest, plain)
            checks[f"{name}_max_abs_diff_vs_score_samples"] = float(np.max(np.abs(ours - forest.score_samples(X))))
    return scores, fitted, checks


def score_extension(table, seed_b1, seed_b2, clock_lut):
    """Every arm of PROTOCOL.md on one table, with the process CPU seconds each part took."""
    cpu = {}
    t = time.process_time()
    fitted = fit_lines(table)
    scores = {
        "A1": heatmap_score(table, "MG-t", fitted["MG-t"], "below"),
        "A2": heatmap_score(table, "MG-t", fitted["MG-t"], "both"),
        "V-MG-$": heatmap_score(table, "MG-$", fitted["MG-$"], "below"),
        "V-Small-$": heatmap_score(table, "Small-$", fitted["Small-$"], "below"),
    }
    cpu["lines"] = time.process_time() - t
    t = time.process_time()
    scores["A3"] = clock.below_score(table, clock_lut)
    cpu["A3"] = time.process_time() - t
    t = time.process_time()
    X4 = iforest.feature_matrix(table, iforest.FEATURES_4)
    plain4, _ = iforest.path_lengths(iforest.fit(X4, seed_b1), X4)
    scores["B1"] = -plain4
    cpu["B1"] = time.process_time() - t
    t = time.process_time()
    X6 = iforest.feature_matrix(table, iforest.FEATURES_6)
    plain6, onesided6 = iforest.path_lengths(iforest.fit(X6, seed_b2), X6, monotone=RATIO_COLUMNS)
    scores["B2"] = -plain6
    scores["B3"] = -onesided6
    cpu["B2 and B3"] = time.process_time() - t
    return scores, fitted, cpu
