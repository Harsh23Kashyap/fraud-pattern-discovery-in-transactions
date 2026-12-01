import numpy as np
from sklearn.ensemble import IsolationForest

from fgd import iforest


def test_plain_path_length_reproduces_score_samples():
    rng = np.random.default_rng(2)
    X = np.vstack([rng.normal(size=(3000, 6)), rng.normal(4, 1, size=(30, 6))])
    forest = IsolationForest(random_state=11).fit(X)
    plain, onesided = iforest.path_lengths(forest, X, monotone=())
    ours = iforest.sklearn_equivalent_scores(forest, plain)
    assert np.max(np.abs(ours - forest.score_samples(X))) < 1e-12
    assert np.array_equal(plain, onesided)


def test_one_sided_weights_on_a_single_split():
    X = np.array([[0.0], [1.0], [2.0], [3.0]])
    forest = IsolationForest(n_estimators=1, max_samples=4, random_state=0).fit(X)
    t = forest.estimators_[0].tree_
    plain, weighted = iforest._node_depths(forest.estimators_[0], {0})
    root_left, root_right = t.children_left[0], t.children_right[0]
    assert plain[root_left] == 1 and plain[root_right] == 1
    assert weighted[root_left] == 2 and weighted[root_right] == 0


def test_one_sided_rule_favours_high_values_of_the_monotone_column():
    rng = np.random.default_rng(3)
    X = rng.normal(size=(4000, 2))
    X[:20, 0] = 6.0
    X[20:40, 0] = -6.0
    forest = IsolationForest(random_state=5).fit(X)
    plain, onesided = iforest.path_lengths(forest, X, monotone=(0,))
    high, low = slice(0, 20), slice(20, 40)
    assert abs(plain[high].mean() - plain[low].mean()) < 1.0
    assert onesided[high].mean() < onesided[low].mean() - 1.0


def test_feature_matrix_floors_and_ratios():
    feat = {"n": np.array([1, 100]), "dg": np.array([0, 10]), "da": np.array([1, 100]), "median": np.array([-3.0, 25.0])}
    X = iforest.feature_matrix(feat, iforest.FEATURES_6)
    assert np.allclose(X[0], [0, 0, 0, -2, 0, 0])
    assert np.allclose(X[1], [2, 1, 2, np.log10(25.0), 1, 0])


def test_average_path_length_matches_definition():
    c = iforest.average_path_length([1, 2, 256])
    assert c[0] == 0 and c[1] == 1
    assert abs(c[2] - (2 * (np.log(255) + np.euler_gamma) - 2 * 255 / 256)) < 1e-12
