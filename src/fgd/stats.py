"""Paired comparisons over replicates: the Analysis plan of PROTOCOL.md.

The replicate is the independent unit, since its planted units share one fitted line and one forest
and compete for the same top k. A comparison takes the difference of two arms' top-k probabilities per
planted unit, averages it within each replicate, and builds the interval (percentile bootstrap over
replicates) and the test (sign flips of the replicate means) on those means. Values are percentage points.
"""
import numpy as np

from .ranking import mcnemar_exact

MARGIN = 5.0
DISCORDANT_FLOOR = 20
ALPHA = 0.05
BOOTSTRAP = 10_000
SIGN_FLIPS = 100_000
CHUNK = 10_000
FIRST, SECOND, TIE, INCONCLUSIVE, TOO_FEW = (
    "first better", "second better", "tie", "inconclusive", "inconclusive: below the discordant floor")


def replicate_means(rep_ids, values):
    rep_ids = np.asarray(rep_ids)
    values = np.asarray(values, dtype=float)
    reps = np.unique(rep_ids)
    counts = np.array([np.sum(rep_ids == r) for r in reps])
    if len(set(counts.tolist())) > 1:
        raise ValueError("replicates hold different numbers of planted units")
    return np.array([values[rep_ids == r].mean() for r in reps])


def bootstrap_interval(means, seed, draws=BOOTSTRAP, alpha=ALPHA):
    means = np.asarray(means, dtype=float)
    rng = np.random.default_rng([seed, 0])
    boot = means[rng.integers(0, len(means), size=(draws, len(means)))].mean(axis=1)
    lo, hi = np.quantile(boot, [alpha / 2, 1 - alpha / 2])
    return float(lo), float(hi)


def sign_flip_p(means, seed, flips=SIGN_FLIPS):
    """Two-sided p-value of the mean replicate difference, from random sign flips plus the observed one."""
    means = np.asarray(means, dtype=float)
    observed = abs(means.mean())
    rng = np.random.default_rng([seed, 1])
    hits = done = 0
    while done < flips:
        m = min(CHUNK, flips - done)
        signs = rng.choice(np.array([-1.0, 1.0]), size=(m, len(means)))
        hits += int(np.sum(np.abs((signs * means).mean(axis=1)) >= observed - 1e-12))
        done += m
    return (hits + 1) / (flips + 1)


def recall(rep_ids, p, seed):
    means = 100 * replicate_means(rep_ids, p)
    lo, hi = bootstrap_interval(means, seed)
    return {"recall_points": float(means.mean()), "ci95": [lo, hi], "replicates": int(len(means)),
            "planted_units": int(len(np.asarray(p)))}


def paired(rep_ids, p_first, p_second, seed):
    p_first = np.asarray(p_first, dtype=float)
    p_second = np.asarray(p_second, dtype=float)
    means = 100 * replicate_means(rep_ids, p_first - p_second)
    lo, hi = bootstrap_interval(means, seed)
    mc = mcnemar_exact(p_first >= 0.5, p_second >= 0.5)
    return {"delta_points": float(means.mean()), "ci95": [lo, hi], "p_sign_flip": sign_flip_p(means, seed),
            "replicates": int(len(means)), "planted_units": int(len(p_first)),
            "recall_first_points": float(100 * p_first.mean()), "recall_second_points": float(100 * p_second.mean()),
            "sd_replicate_means_points": float(means.std(ddof=1)) if len(means) > 1 else None,
            "discordant": mc["discordant"], "only_first": mc["only_first"], "only_second": mc["only_second"],
            "p_mcnemar_exact": mc["p_exact"]}


def classify(result, p_value=None, margin=MARGIN, floor=DISCORDANT_FLOOR, alpha=ALPHA):
    """Category of a paired result; p_value replaces the raw sign-flip p (for example a Holm-adjusted one)."""
    d = result["delta_points"]
    lo, hi = result["ci95"]
    p = result["p_sign_flip"] if p_value is None else p_value
    if result["discordant"] < floor:
        return TOO_FEW
    if lo > 0 and d >= margin and p < alpha:
        return FIRST
    if hi < 0 and d <= -margin and p < alpha:
        return SECOND
    if lo > -margin and hi < margin:
        return TIE
    return INCONCLUSIVE


def holm(pvalues):
    order = sorted(pvalues, key=lambda name: pvalues[name])
    adjusted, running = {}, 0.0
    for i, name in enumerate(order):
        running = max(running, min(1.0, (len(order) - i) * pvalues[name]))
        adjusted[name] = running
    return adjusted


def mechanism(primary, one_sided):
    """Reading of the primary category (A1 vs B2) together with B3 vs B2 (PROTOCOL.md, Primary endpoint)."""
    if primary == FIRST:
        return {FIRST: "one-sided reading", TIE: "line, not side"}.get(one_sided, "no mechanism claim")
    return {TIE: "Isolation Forest adequate", SECOND: "negative finding"}.get(primary, "inconclusive")


def variance_components(rep_ids, values):
    """One-way analysis of variance of per-unit values grouped by replicate: within and between variance."""
    rep_ids = np.asarray(rep_ids)
    values = np.asarray(values, dtype=float)
    reps = np.unique(rep_ids)
    m = len(values) // len(reps)
    means = replicate_means(rep_ids, values)
    within = float(np.mean([values[rep_ids == r].var(ddof=1) for r in reps])) if m > 1 else 0.0
    between = max(0.0, float(means.var(ddof=1)) - within / m)
    return {"units_per_replicate": int(m), "replicates": int(len(reps)), "within": within, "between": between,
            "icc": between / (between + within) if between + within > 0 else 0.0}
