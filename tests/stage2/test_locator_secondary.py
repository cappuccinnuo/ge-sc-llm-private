"""Secondary locator metrics: containment, most specific line score, tie-aware Top-k."""
from itertools import permutations

import numpy as np

from semgraph.stage2 import locator_secondary as S


def test_enclosing_uses_strict_line_containment():
    pos = {"fn": [10, 11, 12, 13], "endif": [11, 12], "if": [11], "x": [12], "y": [13], "z": [13],
           "marker": [0], "wide": [20, 21]}
    assert S.enclosing(pos) == {"fn", "endif"}         # equal spans (y, z) and lone wide nodes stay


def test_specific_line_score_prefers_the_narrowest_node():
    pos = {"fn": [1, 2, 3], "a": [2], "b": [2], "c": [3, 4]}
    y, s, lines = S.specific_line_scores(["fn", "a", "b", "c"], [5.0, -1.0, 0.5, 2.0], pos, {2})
    assert lines == [1, 2, 3, 4]
    assert s.tolist() == [5.0, 0.5, 2.0, 2.0]          # line 1 only fn; 2 -> max(a, b); 3 -> c (2 lines < 3)
    assert y.tolist() == [0, 1, 0, 0]


def brute(target, scores, k):
    """Exact expectation over every order of tied items."""
    target, scores = np.asarray(target), np.asarray(scores)
    hits, total = 0, 0
    for perm in permutations(range(len(scores))):
        order = sorted(perm, key=lambda i: -scores[i])     # stable: ties keep the permuted order
        hits += int(target[order[:k]].sum() > 0)
        total += 1
    return hits / total


def test_expected_topk_matches_enumeration():
    rng = np.random.default_rng(0)
    for _ in range(40):
        n = int(rng.integers(2, 7))
        scores = rng.integers(0, 3, n).astype(float)
        target = rng.integers(0, 2, n)
        for k in (1, 3):
            assert abs(S.expected_topk(target, scores, k) - brute(target, scores, k)) < 1e-12
    assert S.expected_topk([0, 0], [1.0, 1.0], 1) == 0.0


def test_file_values_and_scores():
    keys = ["fn", "a", "b", "c"]
    pos = {"fn": [1, 2, 3], "a": [1], "b": [2], "c": [3]}
    y = np.array([1, 0, 1, 0])
    z = np.array([9.0, 1.0, 2.0, 0.0])
    per, target, scores = S.file_values(y, z, keys, pos, {2})
    assert per["stmt_node_ap"] == 1.0 and per["spec_line_ap"] == 1.0
    assert per["spec_top1"] == 1.0 and target.tolist() == [0, 1, 0]
    table = {"f": (y, None, z, keys)}
    out = S.scores(table, {"f": pos}, {"f": {2}})
    assert out["stmt_node_rankable"] == 1 and out["spec_line_top3"] == 1.0
    # The primary rule gives every line the function's 9.0: all tied, Top-1 by line number.
    from semgraph.stage2 import n3_pilot_metrics as pilot
    t, s, _ = pilot.line_scores(keys, z, pos, {2})
    assert s.tolist() == [9.0, 9.0, 9.0] and abs(S.expected_topk(t, s, 1) - 1 / 3) < 1e-12
