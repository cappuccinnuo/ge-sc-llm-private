"""Pilot reporting must preserve the pairwise populations, ties and bootstrap RNG sequence."""
import csv
import gzip
import json

import numpy as np

from semgraph.stage2 import metrics as m

ARMS = ("P0", "P1", "P2", "P3", "P1-local")
CATS = ("denial_of_service", "arithmetic")


def example(root, n=40):
    rng = np.random.default_rng(25)
    (root / "execution.json").write_text("{}")
    for cat in CATS:
        for fold in range(5):
            for arm in ARMS:
                folder = root / arm / cat / f"fold-{fold}"
                folder.mkdir(parents=True, exist_ok=True)
                e = dict(config={"arm": {"name": arm}, "category": cat, "fold": fold},
                         quick=dict(node_f1_all_sources=.2))
                (folder / "result.json").write_text(json.dumps(e))
                for file in ("inner_nodes", "nodes"):
                    with gzip.open(folder / (file + ".csv.gz"), "wt", newline="") as f:
                        w = csv.writer(f)
                        w.writerow("key label logit file split_group type group source exposed local".split())
                        for i in rng.permutation(n):
                            j = i // 4
                            y = int(i % 13 == 1 or (fold == 1 and i % 5 == 0))
                            if file == "inner_nodes" and fold == 2 and arm == "P2":
                                y = 0
                            score = float(rng.integers(-2, 3)) + y
                            w.writerow((i, y, score, f"{fold}-{j}", f"{fold}-{j // 2}", f"t{i%5}", i // 2,
                                        m.SOURCES[j%3], int(j%4 == 1), score if arm == "P1-local" else ""))


def test_pilot_equals_pairwise(tmp_path):
    example(tmp_path)
    old = m.report(tmp_path, ARMS, CATS, m.CONTRASTS["pilot"], bootstrap=17)
    new = m.report(tmp_path, ARMS, CATS, "pilot", bootstrap=17)
    assert len(new["comparisons"]) == 560
    assert new == old
    assert m.markdown(new, CATS) == m.markdown(old, CATS)


def test_changed_exposure_uses_intersection(tmp_path):
    example(tmp_path, 20)
    path = tmp_path / "P1" / CATS[0] / "fold-0" / "nodes.csv.gz"
    with gzip.open(path, "rt") as f:
        lines = list(csv.reader(f))
    lines[1][-2] = str(1-int(lines[1][-2]))
    with gzip.open(path, "wt", newline="") as f:
        csv.writer(f).writerows(lines)
    _, state = m._pilot_prepare(tmp_path, ["P0", "P1"], CATS[:1], 1)
    assert state is None
