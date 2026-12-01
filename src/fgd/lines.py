"""Power-law line and out-line score of OddBall (Akoglu, McGlohon, Faloutsos, PAKDD 2010, Section 3.3).

The line y = C x^theta is a least-squares fit, in log10-log10 space, through the median point of
each logarithmic bin on x. The out-line score of a point is
max(y, Cx^theta) / min(y, Cx^theta) * ln(|y - Cx^theta| + 1). OddBall adds LOF to this score;
the arms here do not.
"""
import numpy as np

BIN_WIDTH = 0.1
MIN_BIN_COUNT = 10


def fit(x, y, bin_width=BIN_WIDTH, min_count=MIN_BIN_COUNT):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if np.any(x <= 0) or np.any(y <= 0):
        raise ValueError("fit needs positive x and y")
    lx, ly = np.log10(x), np.log10(y)
    b = np.floor(lx / bin_width + 1e-9).astype(np.int64)
    order = np.argsort(b, kind="stable")
    b, lx, ly = b[order], lx[order], ly[order]
    starts = np.flatnonzero(np.r_[True, b[1:] != b[:-1]])
    ends = np.r_[starts[1:], len(b)]
    mx, my = [], []
    for s, e in zip(starts, ends):
        if e - s >= min_count:
            mx.append(np.median(lx[s:e]))
            my.append(np.median(ly[s:e]))
    if len(mx) < 2:
        raise ValueError("fewer than two populated bins")
    theta, intercept = np.polyfit(mx, my, 1)
    return {"C": float(10 ** intercept), "theta": float(theta), "bins_used": len(mx),
            "bin_medians": [[float(a), float(b_)] for a, b_ in zip(mx, my)]}


def out_line(x, y, line, side):
    """side 'below' scores only points under the line (others get 0); 'both' is OddBall's two-sided score."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    expected = line["C"] * x ** line["theta"]
    score = np.maximum(y, expected) / np.minimum(y, expected) * np.log(np.abs(y - expected) + 1.0)
    if side == "below":
        return np.where(y < expected, score, 0.0)
    if side == "both":
        return score
    raise ValueError(side)
