"""Regression tests for the node-only supplement, including unequal exposure."""
import csv
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

from semgraph.stage2 import metrics as m

source = Path(__file__).resolve().parents[2] / "docker/stage2_compare_local.py"
spec = importlib.util.spec_from_file_location("compare_local", source)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def example(root):
    for arm in module.ARMS:
        j = module.ARMS.index(arm)
        for k in range(5):
            path = root / arm / "toy" / f"fold-{k}"
            path.mkdir(parents=True)
            cfg = dict(arm=dict(name=arm, inputs=["type", "n1", "n2"], node_loss="orig"),
                       n2="same", store=dict(n1="v1", normalize="v1", variant="V2s"),
                       seed=1, category="toy", fold=k, inner_threshold=True)
            for name in ("nodes", "inner_nodes"):
                rows = []
                for i in range(48):
                    f = f"{name}-{k}-{i//4}"
                    value = (i * (j + 1) + k) % 5 - 2
                    local = (i+k) % 5 - 2
                    exposed = (i//4 == (3 if j else 2))
                    rows.append([k, f, m.SOURCES[(i//4) % 3], f"g{i//8}", f"{f}|{i}", "expr", f"{f}|{i}",
                                 int(i % 4 == 1), value, int(exposed), local])
                if name == "inner_nodes":
                    threshold, _ = m.best_threshold([r[8] for r in rows], [r[7] for r in rows])
                with gzip.open(path / (name + ".csv.gz"), "wt", newline="") as out:
                    w = csv.writer(out)
                    w.writerow("fold file source split_group key type group label logit exposed local".split())
                    w.writerows(rows[::-1] if j == 2 else rows)
            rec = dict(config=cfg, config_sha256=hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest(),
                       quick={"test_nodes": 48}, audit={"local": dict(fit_nodes=192, inner_folds=4, l2=.01)},
                       inner={"thresholds": {"node": threshold}})
            (path / "result.json").write_text(json.dumps(rec))


def test_matches_direct_paired_metrics(tmp_path, monkeypatch):
    monkeypatch.setattr(module, "CATS", ("toy",))
    example(tmp_path)
    comparisons, audit = module.contrasts(m, tmp_path, tmp_path, bootstrap=17)
    assert len(comparisons) == 140
    for row in audit["toy"]:
        assert row["differing_exposure_files"] == 2 and row["common_unexposed_nodes"] == 40
        assert row["local"]["C"]["max_abs"] == 0.
    m.clear_cache()
    for cmp in comparisons:
        assert cmp["level"] == "node"
        metric, pop = cmp["metric"], cmp["population"]
        n = 17 if pop in ("ALL", "D+L") and metric in ("fixed_f1", "inner_f1") else 0
        ref = m.compare(tmp_path, cmp["terms"], ["toy"], metric, pop, "node", cmp["subset"], n)
        assert {k: v for k, v in cmp.items() if k != "name"} == ref


@pytest.mark.parametrize("field", ["label", "key", "logit", "file"])
@pytest.mark.parametrize("name", ["nodes", "inner_nodes"])
def test_bad_rows_stop_comparison(tmp_path, field, name):
    example(tmp_path)
    p = tmp_path / "C/toy/fold-0" / (name + ".csv.gz")
    with gzip.open(p, "rt", newline="") as src:
        rows = list(csv.reader(src))
    rows[1][rows[0].index(field)] = {"label": "1", "logit": "nan"}.get(field, "mismatch")
    with gzip.open(p, "wt", newline="") as out:
        csv.writer(out).writerows(rows)
    with pytest.raises(ValueError):
        module.collect(m, tmp_path, tmp_path, "toy", 0, {})


def test_local_population_and_calibration_guards(tmp_path):
    example(tmp_path)
    p = tmp_path / "C/toy/fold-0/result.json"
    obj = json.loads(p.read_text())
    obj["audit"]["local"]["fit_nodes"] = 191
    p.write_text(json.dumps(obj))
    with pytest.raises(ValueError, match="fitting node count"):
        module.collect(m, tmp_path, tmp_path, "toy", 0, {})
    obj["audit"]["local"]["fit_nodes"] = 192
    obj["inner"]["thresholds"]["node"] += 1
    p.write_text(json.dumps(obj))
    with pytest.raises(ValueError, match="thresholds differ"):
        module.collect(m, tmp_path, tmp_path, "toy", 0, {})
