"""Isolation Forest arms: feature matrices, fitting, and path lengths with an optional one-sided rule.

Path lengths follow scikit-learn 1.9.1 (`IsolationForest._compute_score_samples`): the number of
edges from the root to the sample's leaf plus c(n), the average path length of an unsuccessful
search in a tree of the leaf's n training samples. The one-sided rule is the modified path length
of Lenz and van Leeuwen (arXiv 2410.23158v3, Section 3.3): on a monotone feature, a split the
sample passes to the right (higher values) adds 0 and a split it passes to the left adds 2.
"""
import numpy as np
from sklearn.ensemble import IsolationForest

FEATURES_4 = ("log_n", "log_dg", "log_da", "log_median")
FEATURES_6 = FEATURES_4 + ("ratio_gaps", "ratio_amounts")
MEDIAN_FLOOR = 0.01


def feature_matrix(feat, names):
    log_n = np.log10(feat["n"].astype(float))
    log_dg = np.log10(np.maximum(feat["dg"], 1).astype(float))
    log_da = np.log10(np.maximum(feat["da"], 1).astype(float))
    cols = {"log_n": log_n, "log_dg": log_dg, "log_da": log_da,
            "log_median": np.log10(np.maximum(feat["median"], MEDIAN_FLOOR)),
            "ratio_gaps": log_n - log_dg, "ratio_amounts": log_n - log_da}
    return np.column_stack([cols[c] for c in names])


def fit(X, seed):
    return IsolationForest(random_state=seed).fit(X)


def average_path_length(n):
    n = np.asarray(n, dtype=float)
    out = np.zeros_like(n)
    out[n == 2] = 1.0
    big = n > 2
    out[big] = 2.0 * (np.log(n[big] - 1.0) + np.euler_gamma) - 2.0 * (n[big] - 1.0) / n[big]
    return out


def _node_depths(tree, monotone):
    """Edges from the root to every node, plain and with the one-sided weights."""
    t = tree.tree_
    plain = np.zeros(t.node_count)
    weighted = np.zeros(t.node_count)
    for node in range(t.node_count):
        left, right = t.children_left[node], t.children_right[node]
        if left == -1:
            continue
        if left <= node or right <= node:
            raise ValueError("children must follow their parent in node order")
        on_monotone = t.feature[node] in monotone
        plain[left] = plain[right] = plain[node] + 1
        weighted[left] = weighted[node] + (2.0 if on_monotone else 1.0)
        weighted[right] = weighted[node] + (0.0 if on_monotone else 1.0)
    return plain, weighted


def path_lengths(forest, X, monotone=()):
    """Mean plain and one-sided path length of each row over the trees of a fitted forest.

    monotone holds column indices where higher values are the suspicious direction.
    """
    if forest.max_features != 1.0:
        raise ValueError("expected max_features=1.0, where trees see the columns in their original order")
    X32 = np.asarray(X, dtype=np.float32)
    monotone = set(int(m) for m in monotone)
    plain_sum = np.zeros(len(X32))
    weighted_sum = np.zeros(len(X32))
    for tree in forest.estimators_:
        plain, weighted = _node_depths(tree, monotone)
        leaf = tree.apply(X32)
        c = average_path_length(tree.tree_.n_node_samples)[leaf]
        plain_sum += plain[leaf] + c
        weighted_sum += weighted[leaf] + c
    n_trees = len(forest.estimators_)
    return plain_sum / n_trees, weighted_sum / n_trees


def sklearn_equivalent_scores(forest, mean_plain):
    """scikit-learn's score_samples from mean plain path lengths: -2^(-E[h] / c(max_samples))."""
    return -(2.0 ** (-mean_plain / average_path_length([forest.max_samples_])[0]))
