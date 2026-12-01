"""Top-k membership with ties broken at random, recall at k, and paired comparisons."""
import numpy as np
from scipy.stats import binomtest


def topk_probability(scores, k, items):
    """Probability that each listed item is in the top k (higher score first) when tied scores are ordered at random."""
    scores = np.asarray(scores, dtype=float)
    if np.isnan(scores).any():
        raise ValueError("NaN score")
    s_sorted = np.sort(scores)
    s = scores[np.asarray(items)]
    above = len(scores) - np.searchsorted(s_sorted, s, side="right")
    tied = np.searchsorted(s_sorted, s, side="right") - np.searchsorted(s_sorted, s, side="left")
    return np.clip((k - above) / tied, 0.0, 1.0)


def rank_counts(scores, items):
    """For each listed item: how many units score strictly higher, and how many share its score (itself included)."""
    scores = np.asarray(scores, dtype=float)
    if np.isnan(scores).any():
        raise ValueError("NaN score")
    s_sorted = np.sort(scores)
    s = scores[np.asarray(items)]
    right = np.searchsorted(s_sorted, s, side="right")
    return len(scores) - right, right - np.searchsorted(s_sorted, s, side="left")


def top_threshold(scores, k):
    """The k highest scores, highest first, and how many units share the k-th highest score."""
    scores = np.asarray(scores, dtype=float)
    k = min(int(k), len(scores))
    if k == 0:
        return np.zeros(0), 0
    top = np.sort(np.partition(scores, len(scores) - k)[len(scores) - k:])[::-1]
    return top, int(np.sum(scores == top[-1]))


def rank_against(reference, s, k):
    """Probability that a unit scoring s would enter the top k if it were added to the reference scores."""
    ref = np.sort(np.asarray(reference, dtype=float))
    s = np.asarray(s, dtype=float)
    above = len(ref) - np.searchsorted(ref, s, side="right")
    tied = np.searchsorted(ref, s, side="right") - np.searchsorted(ref, s, side="left") + 1
    return np.clip((k - above) / tied, 0.0, 1.0)


def mcnemar_exact(found_a, found_b):
    """Discordant counts and the two-sided exact p-value; inputs are boolean arrays over the same items."""
    found_a = np.asarray(found_a, dtype=bool)
    found_b = np.asarray(found_b, dtype=bool)
    only_a = int(np.sum(found_a & ~found_b))
    only_b = int(np.sum(found_b & ~found_a))
    n = only_a + only_b
    p = 1.0 if n == 0 else float(binomtest(min(only_a, only_b), n, 0.5).pvalue)
    return {"only_first": only_a, "only_second": only_b, "discordant": n, "p_exact": p}


def top_indices(scores, k):
    """Indices of the k highest scores, ties broken by index (for descriptive diagnostics only)."""
    order = np.lexsort((np.arange(len(scores)), -np.asarray(scores, dtype=float)))
    return order[:k]
