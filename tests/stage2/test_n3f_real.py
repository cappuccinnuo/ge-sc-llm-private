"""The real-contract report: metrics, population, imports, budget and decision."""
import numpy as np
import pytest

from semgraph.stage2.n3f import inputs as I
from semgraph.stage2.n3f import real as Q


def test_metrics_match_scikit_learn_with_ties():
    m = pytest.importorskip("sklearn.metrics")
    rng = np.random.default_rng(0)
    for _ in range(20):
        y, z = np.r_[1, 0, rng.integers(0, 2, 60)], rng.integers(0, 9, 62) / 3
        assert Q.ap(y, z) == pytest.approx(m.average_precision_score(y, z))
        assert Q.auc(y, z) == pytest.approx(m.roc_auc_score(y, z))


def fold(files, seed, gain):
    """Each file: 10 nodes, one gold; the last node is imported code. ``gain`` lifts gold per arm."""
    rng, rows, scores = np.random.default_rng(seed), [], {a: [] for a in gain}
    for f, source in files:
        for i in range(10):
            rows.append(dict(file=f, source=source, split_group=f, label=str(int(i == 3)), group=f"{f}|T|{i + 1}"))
            noise = rng.normal()
            for a, g in gain.items():
                scores[a].append(noise + g * (i == 3) + 50 * (i == 9))
    return rows, scores


GAIN = {"archived": 0., "words": .5, "gcb": .5, "llm-question": 4.}


def cells(gain=GAIN):
    out = {}
    for j, c in enumerate(I.CATEGORIES):
        folds = [fold([(f"{c}-{k}-{i}", s) for i, s in enumerate(["DAppSCAN", "LLMAV", "SolidiFI"] * 4)], 9 * j + k, gain)
                 for k in range(5)]
        files = [([dict(source=s, target=t) for s in ("DAppSCAN", "LLMAV-clean", "LLMAV", "DAppSCAN-clean", "SolidiFI")
                   for t in (0, 1)], {a: np.arange(10.) for a in gain}) for _ in range(5)]
        out[c] = {"line": Q.lines(folds, I.Own({f"{c}-{k}-{i}": {"imported": [[10, 10]]}
                                               for k in range(5) for i in range(12)})), "contract": Q.contracts(files)}
    return out


def test_report_uses_real_files_and_ranks_imports_last():
    data = cells()
    one = data[I.CATEGORIES[0]]["line"]
    assert len(one["files"]) == 40 and {r["family"] for r in one["files"]} == {"DAppSCAN", "LLMAV"}
    assert all(b[1] == one["budget"]["archived"][1] and b[2] == 40 for b in one["budget"].values())
    doc = Q.report(data)
    assert doc["decision"]["pass"] and doc["line"]["Real"]["ap"]["llm-question"] > 95
    assert doc["line"]["Real, imports not moved"]["ap"]["llm-question"] < 55       # imported node on top
    assert doc["matched_f1"]["llm-question"] > doc["matched_f1"]["words"]
    assert set(doc["contract"]) == {"DAppSCAN", "LLMAV"} and "**PASS**" in Q.markdown(doc)
    same = Q.report(cells(dict(GAIN, words=4.)))
    assert not same["decision"]["pass"] and "interval against words reaches zero" in same["decision"]["reasons"]


def test_a_stricter_threshold_does_not_change_the_ranking_report():
    rows, raw = fold([(f"f{i}", "LLMAV") for i in range(30)], 1, {"archived": 2.})
    raw["cautious"] = [x - 3 for x in raw["archived"]]
    d = Q.lines([(rows, raw)], I.Own({}))
    assert all(r["ap"]["archived"] == pytest.approx(r["ap"]["cautious"]) for r in d["files"])
    assert d["budget"]["archived"] == d["budget"]["cautious"]


def test_real_gate_needs_both_controls_and_all_categories():
    pairs = {a: {"categories": 7, "low": .01, "up": 5} for a in Q.CONTROLS}
    assert Q.decide(pairs)["pass"]
    for a in Q.CONTROLS:
        for change in ({"low": 0.}, {"up": 4}):
            assert not Q.decide({**pairs, a: {**pairs[a], **change}})["pass"]
        with pytest.raises(ValueError, match="Incomplete real-file"):
            Q.decide({**pairs, a: {**pairs[a], "categories": 6}})
