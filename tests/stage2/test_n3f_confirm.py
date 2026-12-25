"""Follow-ups: source-wise F1, the trained-line report and the contract seeds."""
import copy
import json
from types import SimpleNamespace

import numpy as np
import pytest

from semgraph.stage2 import n3f_confirm as N
from semgraph.stage2.n3f import graph as G
from semgraph.stage2.n3f import inputs as I
from semgraph.stage2.n3f import scoring as S
from tests.stage2.test_n3f import CATEGORY, folds_of, setup, short  # noqa: F401


def test_f1_matches_scikit_learn_and_pairs_seeds():
    m = pytest.importorskip("sklearn.metrics")
    rng, cells = np.random.default_rng(0), {}
    for c in I.CATEGORIES:
        y = np.r_[1, 0, rng.integers(0, 2, 80)]
        noise = rng.normal(size=(2, 82))
        cells[c] = [f"g{i // 3}" for i in range(82)], y, {"bad": list(noise), "good": list(noise + 3 * y - 1)}
    doc = N.f1_table(cells, "good")
    for a in ("bad", "good"):
        want = np.mean([m.f1_score(y, z > 0) for _, y, arms in cells.values() for z in arms[a]])
        assert doc["f1"][a] == pytest.approx(100 * want)
    d = doc["pairs"]["bad"]
    assert 0 < d["low"] < d["mean"] < d["high"] and d["up"] == 7


def test_inner_folds_leave_out_the_calibration_and_test_folds():
    files = [f"f{i}" for i in range(20)]
    tests = [files[k::5] for k in range(5)]
    folds = [([f for f in files if f not in t], t) for t in tests]
    for k, (fit, held) in enumerate(N.inner_folds(folds)):
        assert held == sorted(tests[(k + 1) % 5]) and len(fit) == 12 and not set(fit) & (set(held) | set(tests[k]))


SETTINGS = {"base": "original", "names": "aliased", "feature": "question@0.75", "dim": 8, "reader": "r"}


def test_trained_lines(setup, tmp_path, monkeypatch):
    data, folds = setup["data"], folds_of(setup["data"])
    args = SimpleNamespace(root=tmp_path, run="r", arms=["base", "llm"], seeds=[1, 2], batch=64, model="7b",
                           base="original", names="aliased", feature="question@0.75", dim=8)
    monkeypatch.setattr(I, "CATEGORIES", (CATEGORY,))
    monkeypatch.setattr(S, "validate", lambda *a: None)
    monkeypatch.setattr(N.Q, "MIN_CLASS", 1)
    split = S.folds.digest(S.folds.category_split(CATEGORY, "contract"))
    for a in args.arms:
        for s in args.seeds:
            for k in range(5):
                G.run_fold(data, "line", a, k, folds, split, N.R.run_out(args), s, SETTINGS, "cpu", 64, lambda s: None)

    # Build a complete vector and graph report using the original report generator.
    from semgraph.stage2 import train
    study = N.R.test_out(args)
    run = N.R.run_out(args)
    rows = [S.read_rows(N.P.fold_dir(run, "line", "base", 1, CATEGORY, k) / "nodes.csv.gz") for k in S.KF]
    vals = [{"summation": np.ones(len(r)), "llm-question": -np.ones(len(r))} for r in rows]
    ref = [S.cell(r, "line", v) for r, v in zip(rows, vals)]
    z = study / "scores" / f"{CATEGORY}.npz"
    N.Q.save_scores(z, {"line": list(zip(rows, vals))})
    N.R.write(study / "parts" / f"{CATEGORY}.json", json.dumps(dict(
        category=CATEGORY, fingerprint="id", scores_sha256=S.digest_file(z), result={"line": ref})))
    meta = dict(protocol=S.PROTOCOL, split=S.SPLIT, archive=S.ARCHIVE, upstream=S.UPSTREAM, settings=SETTINGS)
    N.R.write(study / "report.json", json.dumps(dict(meta, real={"version": N.Q.VERSION}, fingerprint="id",
              line=dict(folds={CATEGORY: ref}, seeds=[1]), contract={"seeds": [1]})))
    runs = N.P.graph_cells(run, "line", args.arms, args.seeds, {CATEGORY: ref}, SETTINGS, args.batch)
    scored = dict(N.P.paired(runs, graph=True), folds=runs)
    N.R.write(run / "run.json", json.dumps(dict(test="id", batch=64, settings=SETTINGS)))
    N.R.write(run / "report.json", json.dumps(dict(meta, line=scored, tasks=["line"], gate="real", test="id")))
    # A seed with a different CSV ordering must still export scores in the first seed's order.
    different = N.P.fold_dir(run, "line", "base", 2, CATEGORY, 0)
    path = different / "nodes.csv.gz"
    recs = S.read_rows(path)
    train.write_csv(path, train.NODE_HEADER, [[r[n] for n in train.NODE_HEADER] for r in reversed(recs)])
    info = json.loads((different / "result.json").read_text())
    info["prediction_sha256"]["nodes"] = S.digest_file(path)
    (different / "result.json").write_text(json.dumps(info))
    family = {r["source"] for k in range(5) for r in S.read_rows(
        N.P.fold_dir(N.R.run_out(args), "line", "base", 1, CATEGORY, k) / "nodes.csv.gz")}
    if not any(N.Q.family(f) for f in family):
        monkeypatch.setattr(N.Q, "family", lambda source: "DAppSCAN")
        monkeypatch.setitem(N.PANELS, "Real", tuple(family))
    doc = N.trained_lines(args, lambda s: None, I.Own({}))
    assert set(doc["arms"]) == {"base", "llm", "summation", "llm-question (untrained)"} and "base" in doc["ap"]["Real"]["pairs"]
    out = tmp_path / "confirm" / "lines-r"
    assert (out / "complete.json").is_file() and doc["mando"]["summary"]["mean"]["llm"] == scored["summary"]["mean"]["llm"]
    assert "Trained llm against each arm, Buggy-F1, Real" in (out / "report.md").read_text()
    with np.load(out / "scores" / f"{CATEGORY}.npz", allow_pickle=False) as z:
        assert set(z["line_arms"]) == {"base/1", "base/2", "llm/1", "llm/2", "summation/1", "llm-question (untrained)/1"}
        rows = [r for k in range(5) for r in S.read_rows(
            N.P.fold_dir(N.R.run_out(args), "line", "llm", 2, CATEGORY, k) / "nodes.csv.gz")]
        np.testing.assert_allclose(z["line_scores"][:, list(z["line_arms"]).index("llm/2")],
                                   [float(r["logit"]) for r in rows], rtol=1e-6)
    path = N.P.fold_dir(N.R.run_out(args), "line", "llm", 1, CATEGORY, 0) / "nodes.csv.gz"
    path.write_bytes(b"truncated")
    with pytest.raises(ValueError, match="Changed fit"):
        N.trained_lines(args, lambda s: None, I.Own({}))


def test_seed_fits_match_the_archived_design(setup, tmp_path, monkeypatch):
    from semgraph.stage2 import train
    data, folds = setup["data"], folds_of(setup["data"])
    args = SimpleNamespace(settings=SETTINGS, batch=64, seeds=[1, 2], original=tmp_path, normalized=tmp_path,
                           base="original", names="aliased", feature="question@0.75")
    monkeypatch.setattr(G, "load", lambda *a: data)
    from semgraph.stage2 import data as D
    monkeypatch.setattr(D, "folds", lambda *a: ({"files": data.files}, folds))
    def refit():
        tables, _ = N.fit_category(args, CATEGORY, tmp_path, "cpu", 1, lambda s: None)
        return [tables[2][a] for a in ("outer", "inner")]
    outer, inner = refit()
    assert set(outer) == set(inner) == set(data.files)
    # One outer and one inner fold against the Stage 2 trainer that made the archive.
    plan = N.inner_folds(folds)
    for table, (fit, held) in ((outer, folds[3]), (inner, plan[3])):
        data.configure("base", fit, 8)
        _, files, _ = train.fit_and_predict(data, train.arm_spec("C"), fit, held, 2, 64, "cpu", log=lambda s: None)
        for f in held:
            assert table[f] == pytest.approx(files[f], abs=1e-5)
    monkeypatch.setattr(G, "fit", lambda *a: pytest.fail("Retrained a completed fold"))
    again = refit()
    assert again == [outer, inner]


def test_contract_report_uses_the_worst_function_arm(tmp_path):
    rng, runs, folds = np.random.default_rng(5), {}, {}
    y = {c: rng.permutation(np.arange(100) % 2) for c in I.CATEGORIES}
    for s in (1, 2, 3):
        runs[s], folds[s] = {}, {}
        for c in I.CATEGORIES:
            parts = []
            for k in range(5):
                t = y[c][20 * k:20 * k + 20]
                rows = [dict(file=f"{c}{k}{i}", fold=k, split_group=f"{k}-{i}", target=int(v),
                             source=("DAppSCAN", "LLMAV-clean")[i % 4 > 1]) for i, v in enumerate(t)]
                noise = rng.normal(size=20)
                parts.append((rows, {a: noise + (5 * t - 2.5 if a == N.PRIMARY else 0) for a in N.SHOWN}))
            folds[s][c] = parts
            runs[s][c] = [S.cell(rows, "contract", raw) for rows, raw in parts]
    doc = N.contract_report(tmp_path, runs, folds, lambda s: None)
    assert doc["decision"]["pass"] and set(doc["f1"]) == {"Real", "DAppSCAN", "LLMAV"}
    assert set(doc["pairs"]) == set(N.SHOWN) - {N.PRIMARY} and len(doc["pairs"]["words"]["by_seed"]) == 3
    direct = S.summary(runs[1])
    for a in N.SHOWN:
        assert doc["per_seed"][1]["mean"][a] == direct["mean"][a]
    text = (tmp_path / "report.md").read_text()
    assert "**PASS**" in text and json.loads((tmp_path / "report.json").read_text())["primary"] == N.PRIMARY
    one = N.contract_report(tmp_path, {1: runs[1]}, folds, lambda s: None)
    assert not one["decision"]["pass"]


def test_contract_seeds_end_to_end(setup, tmp_path, monkeypatch):
    from semgraph.stage2 import data as D
    from semgraph.stage2 import features
    from semgraph.stage2.n3f import vector_test as V
    data, b2r = setup["data"], setup["b2r"]
    plan = folds_of(data)
    loc = {f: k for k, (_, test) in enumerate(plan) for f in test}
    rng = np.random.default_rng(3)
    row = lambda f: dict(file=f, fold=loc[f], source=b2r[f]["family"], split_group=b2r[f]["split_group"],
                         logit=rng.normal(), inner=rng.normal())
    files = [dict(row(f), target=info["target"]) for f, info in b2r.items()]
    lines = [dict(r, **row(r["file"])) for r in setup["nodes"] if b2r[r["file"]]["line_eligible"] and r["scored"]]
    src = V.Source.__new__(V.Source)
    src.init(CATEGORY, setup["nodes"], features.read_units(setup["folder"]), files, lines)
    archive = [src.outer["contract"].copy(), src.inner["contract"].copy()]
    # All seven categories use the same small test data.
    monkeypatch.setattr(S, "verify_archive", lambda *a: None)

    def fresh(args, c):
        out = copy.copy(src)
        out.outer, out.inner = dict(src.outer), dict(src.inner)
        return out
    monkeypatch.setattr(N.R, "source", fresh)
    monkeypatch.setattr(N.R, "settings_of", lambda args: SETTINGS)
    monkeypatch.setattr(N.R, "cache_folder", lambda args, name: setup["caches"]["llm" if name == "7b" else "gcb"].folder)
    def load(folder, text, category, *args):
        copy_data = copy.copy(data)
        copy_data.category = category
        return copy_data
    monkeypatch.setattr(G, "load", load)
    monkeypatch.setattr(D, "folds", lambda c, level: ({"files": list(data.files)}, plan))
    monkeypatch.setattr("mandohgt.b2r_folds.digest", lambda doc: "s")
    args = SimpleNamespace(root=tmp_path, original=tmp_path, normalized=tmp_path, base="original", names="aliased",
                           predictions=None, model="7b", device="cpu",
                           feature="question@0.75", dim=8, batch=64, seeds=[1, 2, 3])
    # Compare every retained arm with the original full vector evaluation before retraining.
    llm, gcb = setup["caches"]["llm"], setup["caches"]["gcb"]
    result, raw = V.evaluate(src, llm, gcb, 8, "cpu", args.feature, lambda s: None)
    original = raw["contract"]
    factors = N.evidence(src, llm, gcb, args, "cpu")
    cells, kept = N.contract_cells(src, factors, archive[0], archive[1])
    for k in S.KF:
        for arm in N.SHOWN:
            np.testing.assert_allclose(kept[k][1][arm], original[k][1][arm], atol=1e-9)
            assert cells[k]["arms"][arm] == result["contract"][k]["arms"][arm]
    study = N.R.test_out(args)
    for c in I.CATEGORIES:
        path = study / "scores" / f"{c}.npz"
        N.Q.save_scores(path, raw)
        N.R.write(study / "parts" / f"{c}.json", json.dumps(dict(category=c, fingerprint="id",
                  scores_sha256=S.digest_file(path), result=result)))
    N.R.write(study / "report.json", json.dumps(dict(
        protocol=S.PROTOCOL, split=S.SPLIT, archive=S.ARCHIVE, upstream=S.UPSTREAM, settings=SETTINGS,
        real={"version": N.Q.VERSION}, fingerprint="id", line=dict(seeds=[1]),
        contract=dict(folds={c: result["contract"] for c in I.CATEGORIES}, seeds=[1]))))
    monkeypatch.setattr(N.R, "fingerprint", lambda args: "id")
    monkeypatch.setattr(N.R, "vectors", lambda args, names: S.require(args.cache_only, "reader invoked"))
    monkeypatch.setattr(V, "evaluate", lambda *a: pytest.fail("Repeated unrelated probes"))
    doc = N.contract_seeds(args, lambda s: None)
    assert doc["primary"] == N.PRIMARY and len(doc["pairs"]["archived"]["by_seed"]) == 3
    with np.load(tmp_path / "confirm" / "contract-seeds" / "scores" / f"{CATEGORY}.npz", allow_pickle=False) as z:
        arms, names = list(z["contract_arms"]), z["contract_file"].tolist()
        assert set(arms) == {f"{a}/{s}" for a in N.SHOWN for s in (1, 2, 3)}
        order = {r["file"]: i for i, r in enumerate(files)}
        got = z["contract_scores"][:, arms.index("archived/1")]
        np.testing.assert_allclose(got, archive[0][[order[f] for f in names]])
        for s in (2, 3):
            want = {r["file"]: float(r["logit"]) for k in range(5) for r in S.read_rows(N.P.fold_dir(
                tmp_path / "confirm" / "contract-seeds" / "outer", "contract", "base", s, CATEGORY, k) / "files.csv.gz")}
            np.testing.assert_allclose(z["contract_scores"][:, arms.index(f"archived/{s}")], [want[f] for f in names])


def test_alignment_matches_ids_and_checks_truth():
    rows = [dict(file="a.sol", key=i, label=i, group="4", type="if", fold=1, split_group="g", source="LLMAV")
            for i in range(2)]
    index = N.order_for(rows, "line")
    assert N.align(index, rows[::-1], "line").tolist() == [1, 0]
    for field in ("key", "file", "group", "type", "fold", "label", "split_group", "source"):
        with pytest.raises(ValueError, match="mismatched"):
            N.align(index, [rows[0], dict(rows[1], **{field: "bad"})], "line")
    with pytest.raises(ValueError, match="Duplicate"):
        N.order_for([rows[0], rows[0]], "line")


def test_check_stores_guards_the_old_training_configuration(tmp_path, monkeypatch):
    from semgraph.stage2 import train
    args = SimpleNamespace(base="original", names="original", normalized=tmp_path, original=tmp_path,
                           predictions=tmp_path, batch=256)
    monkeypatch.setattr(I, "CATEGORIES", (CATEGORY,))
    folder = N.R.base_folder(args, CATEGORY)
    folder.mkdir(parents=True)
    for name in N.R.GRAPH_FILES:
        (folder / name).write_text("{}")
    config = train.config(train.arm_spec("C"), CATEGORY, 0, 1, 256, {}, "split", True)
    path = args.predictions / "C" / CATEGORY / "fold-0" / "result.json"
    N.R.write(path, json.dumps(dict(config=config, config_sha256=train.digest(config))))
    N.check_stores(args)
    args.batch = 64
    with pytest.raises(ValueError, match="differs from seed 1"):
        N.check_stores(args)
