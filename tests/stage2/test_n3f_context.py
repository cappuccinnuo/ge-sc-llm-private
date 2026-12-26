"""How much surrounding code the LLM reads: links, texts, shared vectors and both comparisons."""
import copy
import json
from types import SimpleNamespace

import numpy as np
import pytest

from semgraph.stage2 import edges as E
from semgraph.stage2 import features
from semgraph.stage2 import n1 as N1
from semgraph.stage2 import n3f_context as X
from semgraph.stage2.n3f import graph as G
from semgraph.stage2.n3f import inputs as I
from semgraph.stage2.n3f import scoring as S
from tests.stage2.test_n3f import CATEGORY, folds_of, setup, short, tiny  # noqa: F401

TYPES = ["next", "call", "mod_enter"]
KINDS = dict(E.FIELDS)["call_kind"]


class Toy:
    """One contract: each function is (name, header, [(statement, N1 bits, node type)])."""

    def __init__(self):
        self.nodes, self.units, self.bits, self.edges, self.at = [], [], [], [], {}

    def add(self, name, header, statements, close="}"):
        text, spans = header + " {\n", []
        for code, _, _ in statements:
            spans.append([len(text), len(text) + len(code)])
            text += code + ";\n"
        u, k = len(self.units), len(self.at)
        self.units.append({"unit": u, "file": "a.sol", "text": text + close})
        self.at[name] = len(self.nodes)
        common = dict(file="a.sol", unit=u, lines=[k + 1], label=0, scored=1)
        self.nodes.append(dict(common, kind="function", type="CONTRACT_FUNCTION", ref=["fn", k], span=[0, len(header)],
                               key=f"d|C|{name}()|fn"))
        self.bits.append([])
        rows = [("ENTRY", (), "ENTRY_POINT")] + list(statements)
        for j, (_, bits, kind) in enumerate(rows):
            self.nodes.append(dict(common, kind="statement", type=kind, ref=["stmt", k, j], unit=u if j else None,
                                   span=spans[j - 1] if j else None, key=f"d|C|{name}()|s{j}"))
            self.bits.append(bits)

    def link(self, a, j, b, relation="call", kind="internal"):
        self.edges.append((self.at[a] + 1 + j, self.at[b] + 1, relation, kind))

    def around(self):
        n1 = np.zeros((len(self.nodes), len(N1.BITS)), np.uint8)
        for i, names in enumerate(self.bits):
            n1[i, [N1.INDEX[b] for b in names]] = 1
        attr = np.zeros((len(self.edges), E.WIDTH), np.uint8)
        for i, (_, _, t, kind) in enumerate(self.edges):
            if t == "call":
                attr[i, E.OFFSET["call_kind"] + KINDS.index(kind)] = 1
        edges = {"src": np.array([e[0] for e in self.edges]), "dst": np.array([e[1] for e in self.edges]),
                 "type": np.array([TYPES.index(e[2]) for e in self.edges]), "attr": attr}
        return X.Surroundings(self.nodes, self.units, n1, edges, TYPES)


@pytest.fixture
def toy():
    t = Toy()
    long = [(f"V{i} = V{i} * 2 + V{i + 1} * 3 + V{i + 2} * 4", ("writes_local",), "EXPRESSION") for i in range(12)]
    t.add("pay", "function F1(uint V1) external M1", [("F2(V1)", ("internal_call",), "EXPRESSION"),
                                                       ("C2(S1).ping()", ("high_level_call",), "EXPRESSION")])
    t.add("guard", "modifier M1()", [("F3()", ("internal_call",), "EXPRESSION"), ("_", (), "PLACEHOLDER")])
    t.add("send", "function F2(uint V1) internal", long + [
        ("require(S2[msg.sender] >= V1)", ("require",), "EXPRESSION"),
        ("msg.sender.call{value: V1}(\"\")", ("lowlevel_call",), "EXPRESSION"),
        ("S2[msg.sender] -= V1", ("writes_state",), "EXPRESSION"), ("F4()", ("internal_call",), "EXPRESSION")])
    t.add("check", "function F3() internal view", [("require(msg.sender == S3)", ("require",), "EXPRESSION")])
    t.add("raw", "function F4() internal", long + [("assembly { let x := call(gas(), 1, 2, 3, 4, 5, 6) }", (), "ASSEMBLY")])
    t.add("other", "function ping() external", [("S9 = 1", ("writes_state",), "EXPRESSION")])
    t.add("alone", "function F5() external", [("S4 = 1", ("writes_state",), "EXPRESSION")])
    t.link("pay", 0, "guard", "mod_enter")
    t.link("pay", 1, "send")
    t.link("pay", 2, "other", kind="external")
    t.link("guard", 1, "check")
    t.link("send", 16, "raw")
    return t


def test_only_modifiers_and_own_calls_are_followed(toy):
    a = toy.around()
    modifiers, called = a.around(toy.at["pay"])
    assert modifiers == [toy.at["guard"]]
    # The check that the modifier delegates is included. The other contract's code and deeper calls are not.
    assert called == [toy.at["send"], toy.at["check"]]
    assert a.around(toy.at["alone"]) == ([], []) and a.context(toy.at["alone"], "code") == ""


def test_summary_quotes_facts_in_order_and_names_assembly_calls(toy):
    a = toy.around()
    text = a.context(toy.at["pay"], "summary")
    assert "modifier M1() {\nF3();\n_;\n}" in text and "V3 * 2" not in text
    order = [text.index(x) for x in ("function F2(uint V1) internal\n", "  checks: require(S2[msg.sender] >= V1)",
                                     "  calls out: msg.sender.call{value: V1}(\"\")", "  changes state: S2[msg.sender] -= V1",
                                     "  also calls: F4", "function F3() internal view {")]
    assert order == sorted(order)
    assert "ping()" not in text.replace("C2(S1).ping()", "")
    assert "  inline assembly: uses call" in a.context(toy.at["send"], "summary")
    code = a.context(toy.at["pay"], "code")
    assert "V3 * 2" in code and "F4() internal" not in code


def test_unchanged_and_short_texts_share_keys(toy):
    a, own = toy.around(), I.Own({})
    base, today = I.store_jobs(toy.nodes, toy.units, own)
    keys = {v: X.version_jobs(a, own, v)[1] for v in X.VERSIONS}
    unit = lambda name: toy.nodes[toy.at[name]]["unit"]
    assert keys["function"] == today
    assert keys["summary"][unit("alone")] == keys["code"][unit("alone")] == today[unit("alone")]
    assert keys["summary"][unit("pay")] != keys["code"][unit("pay")]                  # a real summary
    guard = [keys[v][unit("guard")] for v in X.VERSIONS]
    assert guard[0] != guard[1] == guard[2]                                           # one short check, shown as code
    jobs = X.version_jobs(a, own, "summary")[0]
    job = jobs[keys["summary"][unit("pay")]]
    assert job["text"] == base[today[unit("pay")]]["text"] and job["card"].startswith(base[today[unit("pay")]]["card"])


def test_limits_are_counted(toy, monkeypatch):
    monkeypatch.setattr(X, "CALLEE_LINES", 1)
    monkeypatch.setattr(X, "CODE_CHARS", 300)
    a = toy.around()
    assert "(2 more)" in a.context(toy.at["pay"], "summary") and a.cut["summary lines"] == 2
    a.context(toy.at["pay"], "code")
    assert a.cut["called functions"] >= 1


def test_layers_fall_back_in_order(tmp_path):
    def cache(name, keys, value):
        c = I.Cache(tmp_path / name, {"layers": [1.0], "hidden": 2})
        c.add([dict(key=k, mean=np.full((1, 2), value), end=None, question={}, line={}, tokens=1, truncated=False)
               for k in keys])
        return c
    x = X.Layered([cache("new", ["a"], 1), cache("old", ["a", "b"], 2)], "summary")
    values, found = x.functions("mean@1.0", ["b", "a", "z", "b"], CATEGORY)
    assert values[:, 0].tolist() == [2, 1, 0, 2] and found.tolist() == [True, True, False, True]


def test_false_alarms_use_the_reference_number_of_flags():
    y = np.array([1, 0, 0, 0, 0, 0])
    function = np.array(["g", "g", "c1", "c1", "c2", "c3"])
    good, bad = np.array([5., 4., -1, -2, -3, -4]), np.array([1., -9, 2., -9, 3., -9])
    cells = {"x": (["p", "p", "p", "q", "q", "q"], y, function, np.zeros(6, int),
                   {"function": [bad], "summary": [good], "code": [bad]})}
    doc = X.alarms(cells, "summary", 50)
    # Three flags each: the good version puts two of them in the guilty function.
    assert doc["rate"]["function"] == pytest.approx(200 / 3) and doc["rate"]["summary"] == pytest.approx(100 / 3)
    assert doc["pairs"]["code"]["mean"] == pytest.approx(-100 / 3) and doc["pairs"]["code"]["up"] == 1
    # Negative nodes inside a positive function cannot supply a denominator for a clean-function rate.
    no_clean = (cells["x"][0], y, np.array(["g"] * len(y)), *cells["x"][3:])
    assert X.alarms({"none": no_clean}, "summary", 50)["rate"] == {}
    assert X.alarms(dict(cells, none=no_clean), "summary", 50) == doc


@pytest.fixture
def study(setup, tiny, tmp_path, monkeypatch):
    """The synthetic store with call links, a tiny Qwen2, a finished reading and three graph seeds."""
    import shutil

    from semgraph.stage2 import data as D
    from semgraph.stage2.n3f import reader as L
    from semgraph.stage2.n3f import vector_test as V
    folder, b2r = tmp_path / "store", setup["b2r"]
    shutil.copytree(setup["folder"], folder)
    manifest = json.loads((folder / "manifest.json").read_text())
    manifest["edge_types"] += ["call", "mod_enter"]
    (folder / "manifest.json").write_text(json.dumps(manifest))
    e, first = dict(np.load(folder / "edges.npz")), [i for i, r in enumerate(setup["nodes"]) if r["kind"] == "function"][::3]
    t = len(manifest["edge_types"]) - 2
    # In each file F0 calls F1, and F2 runs F0 as if it were its modifier.
    pairs = [(f + 2, f + 6, t) for f in first] + [(f + 11, f + 1, t + 1) for f in first]
    attr = np.zeros((len(pairs), E.WIDTH), np.uint8)
    attr[:len(first), E.OFFSET["call_kind"]] = 1
    new = dict(src=[p[0] for p in pairs], dst=[p[1] for p in pairs], type=[p[2] for p in pairs], attr=attr,
               attr_mask=np.ones((len(pairs), e["attr_mask"].shape[1]), np.uint8))
    np.savez(folder / "edges.npz", **{k: np.concatenate([v, np.asarray(new[k], dtype=v.dtype)]) for k, v in e.items()})
    args = SimpleNamespace(root=tmp_path / "work", out=tmp_path / "work" / "context", model="7b", names="aliased", base="original",
                           predictions=tmp_path, feature="question@0.75", dim=8, device="cpu", workers="1", batch=64,
                           seeds=[1, 2, 3], run="real-line-max")
    monkeypatch.setattr(I, "CATEGORIES", (CATEGORY,))
    monkeypatch.setattr(I, "file_info", lambda: {})
    for name in ("text_folder", "base_folder"):
        monkeypatch.setattr(X.R, name, lambda args, c: folder)
    identity = {"repo_id": L.MODELS[args.model], "revision": "tiny"}
    monkeypatch.setattr(X.R, "readers", lambda args, names: {names[0]: (identity, lambda dev: L.LLM(tiny))})
    monkeypatch.setattr(S, "verify_archive", lambda *a: None)
    monkeypatch.setattr(S.folds, "digest", lambda doc: "s")
    monkeypatch.setattr(X.Q, "MIN_CLASS", 1)
    monkeypatch.setattr(X.mp, "cpu_count", lambda: 1)
    # Today's reading, with the same tiny model.
    jobs = I.all_jobs(lambda c: folder, I.Own({}), I.CATEGORIES, lambda s: None)
    llm = L.LLM(tiny)
    digest = I.sha([(j["key"], j["categories"], j["spans"]) for j in jobs.values()], I.PROMPT, S.SPLIT)
    cache = I.Cache(X.R.cache_folder(args, "7b"), dict(llm.meta(), model=identity, names="aliased", inventory=digest))
    L.read_all(llm, cache, list(jobs.values()), log=lambda s: None)
    rng = np.random.default_rng(0)
    gcb = I.Cache(X.R.cache_folder(args, "graphcodebert"), {"layers": [1.0], "hidden": 6})
    gcb.add([dict(key=k, mean=rng.normal(size=(1, 6)), end=None, question={}, line={}, tokens=1, truncated=False) for k in jobs])
    # Archived scores of seed 1, saved scores of seeds 2 and 3.
    data = G.load(folder, folder, CATEGORY, {}, args.feature, (), b2r)
    plan = folds_of(data)
    metadata = {name: dict(row, origin=name) for name, row in b2r.items()}
    def population(c, task):
        keep = {n: r for n, r in metadata.items() if task == "contract" or r["line_eligible"]}
        return keep, [set(files) & keep.keys() for _, files in plan]
    monkeypatch.setattr(S, "population", population)
    monkeypatch.setattr(S, "compiled", lambda: {name: {"sha256": f"{i:016d}"} for i, name in enumerate(sorted(b2r))})
    loc = {f: k for k, (_, test) in enumerate(plan) for f in test}
    row = lambda f: dict(file=f, fold=loc[f], source=b2r[f]["source"], split_group=b2r[f]["split_group"],
                         logit=rng.normal(), inner=rng.normal())
    files = [dict(row(f), target=b2r[f]["target"]) for f in b2r]
    lines = [dict(r, **row(r["file"])) for r in setup["nodes"] if b2r[r["file"]]["line_eligible"] and r["scored"]]
    src = V.Source.__new__(V.Source)
    src.init(CATEGORY, setup["nodes"], features.read_units(folder), files, lines)
    monkeypatch.setattr(X.R, "source", lambda args, c: copy.copy(src))
    monkeypatch.setattr(D, "folds", lambda c, level: ({"files": list(data.files)}, plan))
    load = G.load
    monkeypatch.setattr(G, "load", lambda folder, text, c, caches, feature, need: load(folder, text, c, caches, feature, need, b2r))
    return SimpleNamespace(args=args, data=data, plan=plan, jobs=jobs, src=src)


def save_confirmation(study):
    """Create the same confirmation layout as production, including the held-out inner folds."""
    from semgraph.stage2 import n3f_confirm as N
    args, source = study.args, study.src
    folder = args.root / "confirm" / "contract-seeds"
    args.settings, args.test_id, args.hashes = X.R.settings_of(args), X.R.fingerprint(args), {}
    llm = I.Cache(X.R.cache_folder(args, "7b"))
    gcb = I.Cache(X.R.cache_folder(args, "graphcodebert"))
    factors = N.evidence(source, llm, gcb, args, "cpu")
    tables, _ = N.fit_category(args, CATEGORY, folder, "cpu", 1, lambda s: None)
    runs, kept = {}, {}
    for s in args.seeds:
        if s == 1:
            outer, inner = source.outer["contract"], source.inner["contract"]
        else:
            outer, inner = [np.array([tables[s][p][r["file"]] for r in source.rows["contract"]])
                            for p in ("outer", "inner")]
        cells, folds = N.contract_cells(source, factors, outer, inner)
        runs[s], kept[s] = {CATEGORY: cells}, {CATEGORY: folds}
    X.Q.save_scores(folder / "scores" / f"{CATEGORY}.npz", {"contract": [
        (rows, {f"{a}/{s}": kept[s][CATEGORY][k][1][a] for a in N.SHOWN for s in args.seeds})
        for k, (rows, _) in enumerate(kept[1][CATEGORY])]})
    N.contract_report(folder, runs, kept, lambda s: None, args)
    return folder


def test_contract_comparison_end_to_end(study, monkeypatch):
    from semgraph.stage2.n3f import reader as L
    from semgraph.stage2.n3f import vector_test as V
    args, log = study.args, []
    folder = save_confirmation(study)
    monkeypatch.setattr(G, "run_fold", lambda *a: pytest.fail("Repeated a completed graph fit"))
    X.check(args, log.append)
    assert "Read this function:" in "".join(log) and (args.out / "example-summary.txt").is_file()
    doc = X.contracts(args, log.append)
    assert len(doc["reproduced"]) == 4 and all(a == b for a, b in doc["reproduced"].values())
    n = len(study.jobs)
    # Two of three functions have links. F1 has none and keeps its finished vector.
    assert doc["text"]["summary"]["functions"] == n and doc["text"]["summary"]["changed"] == 2 * n // 3
    readers = X.caches(args)
    fresh = set(I.Cache(X.context_folder(args, "summary")).where)
    assert len(fresh) == 2 * n // 3 and not fresh & set(study.jobs)
    # The first version is the finished one: same scores as the vector test's worst-function arm.
    gcb = I.Cache(X.R.cache_folder(args, "graphcodebert"))
    base = readers["function"]
    from semgraph.stage2 import n3f_confirm as N
    factors = N.evidence(study.src, base, gcb, args, "cpu")
    _, kept = N.contract_cells(study.src, factors, study.src.outer["contract"], study.src.inner["contract"])
    with np.load(args.out / "scores" / f"contract-{CATEGORY}.npz") as z:
        arms = z["contract_arms"].tolist()
        for a, b in (("function", N.PRIMARY), ("words-max", "words-max"), ("gcb-max", "gcb-max"), ("archived", "archived")):
            np.testing.assert_allclose(z["contract_scores"][:, arms.index(a + "/1")],
                                       np.concatenate([raw[b] for _, raw in kept]), atol=1e-8)
        assert np.abs(z["contract_scores"][:, arms.index("summary/1")]
                      - z["contract_scores"][:, arms.index("function/1")]).max() > 1e-4
    assert set(doc["comparisons"]) == {"summary - function", "code - function", "summary - code"}
    d = doc["comparisons"]["summary - function"]
    mean = d["summary"]["mean"]
    assert d["pairs"]["function"]["mean"] == pytest.approx(mean["summary"]["buggy_upstream"] - mean["function"]["buggy_upstream"])
    assert "MANDO-HGT scoring" in (args.out / "contract.md").read_text()
    # Nothing is read twice, and a changed text needs a new folder.
    monkeypatch.setattr(L, "read_all", lambda *a: pytest.fail("Read finished functions again"))
    assert X.contracts(args, log.append)["comparisons"] == doc["comparisons"]
    before = folder / "scores" / f"{CATEGORY}.npz"
    with np.load(before) as ref, np.load(args.out / "scores" / f"contract-{CATEGORY}.npz") as new:
        for s in args.seeds:
            for a, b in (("archived", "archived"), ("function", N.PRIMARY), ("gcb-max", "gcb-max"),
                         ("words-max", "words-max")):
                np.testing.assert_array_equal(new["contract_scores"][:, new["contract_arms"].tolist().index(f"{a}/{s}")],
                                              ref["contract_scores"][:, ref["contract_arms"].tolist().index(f"{b}/{s}")])
    # The confirmation hash also covers the inner calibration data of each seed.
    fold = X.P.fold_dir(folder / "inner", "contract", "base", 2, CATEGORY, 0)
    (fold / "files.csv.gz").write_bytes(b"truncated")
    with pytest.raises(ValueError, match="Changed fit"):
        X.graph_scores(args, study.src, args.seeds, X._confirmation(args))
    before.write_bytes(b"truncated")
    with pytest.raises(ValueError, match="Changed confirmation"):
        X._confirmation(args)
    monkeypatch.setattr(X, "VERSION", "changed")
    with pytest.raises(ValueError, match="another version of the texts"):
        X.read(args, log=log.append)


def test_line_comparison_end_to_end(study, monkeypatch):
    args, quiet = study.args, lambda s: None
    with pytest.raises(ValueError, match="contracts step first"):
        X.lines(args, quiet)
    X.read(args, log=quiet)
    args.seeds = [1, 2]
    old = X.R.settings_of(args)
    # The finished fits: the graph alone, and today's reading.
    X._init(args, CATEGORY, "function", "cpu", 1, None)
    data = X._W["data"]
    for arm in ("base", "llm"):
        for s in args.seeds:
            for k in range(5):
                G.run_fold(data, "line", arm, k, study.plan, "s", args.root / "graph" / args.run, s, old, "cpu", 64, quiet)
    out, runs = X.R.run_out(args), {}
    for s in args.seeds:
        runs[s] = {CATEGORY: []}
        for k in S.KF:
            parts = {a: S.read_rows(X.P.fold_dir(out, "line", a, s, CATEGORY, k) / "nodes.csv.gz")
                     for a in ("base", "llm")}
            runs[s][CATEGORY].append(S.cell(parts["base"], "line",
                {a: [float(row["logit"]) for row in rows] for a, rows in parts.items()}))
    run = dict(test=X.R.fingerprint(args), batch=args.batch, settings=old)
    X.R.write(out / "run.json", json.dumps(run))
    X.R.write(out / "report.json", json.dumps(dict(test=run["test"], settings=old, protocol=S.PROTOCOL,
              upstream=S.UPSTREAM, split=S.SPLIT, line=dict(folds=runs, seeds=args.seeds))))
    doc = X.lines(args, quiet)
    assert set(doc["comparisons"]["code - function"]["summary"]["mean"]) == {"base", "function", "summary", "code"}
    assert doc["alarms"]["DAppSCAN"]["rate"]["function"] >= 0 and len(doc["comparisons"]["summary - code"]["pairs"]["code"]["by_seed"]) == 2
    with np.load(args.out / "scores" / f"line-{CATEGORY}.npz") as z:
        assert set(z["line_arms"]) == {f"{a}/{s}" for a in ("base", "function", "summary", "code") for s in (1, 2)}
    assert "Clean functions wrongly flagged" in (args.out / "line.md").read_text()
    # Reject changed old fits or settings before trying any new training.
    monkeypatch.setattr(X, "train_lines", lambda *a: pytest.fail("Launched training with invalid controls"))
    args.dim += 1
    with pytest.raises(ValueError, match="Changed line run"):
        X.lines(args, quiet)
    args.dim -= 1
    # A changed prediction file is refused.
    path = X.P.fold_dir(args.root / "graph" / args.run, "line", "llm", 1, CATEGORY, 0) / "nodes.csv.gz"
    path.write_bytes(b"x")
    with pytest.raises(ValueError, match="Changed fit"):
        X.lines(args, quiet)


def test_bench_resume_and_empty_code_layer(study, monkeypatch):
    """There is no V3 work if every callee is short. A partial bench must not start training."""
    args = study.args
    original = X.Surroundings.context
    monkeypatch.setattr(X.Surroundings, "context", lambda self, f, v: original(self, f, "code"))
    before = {p.name: S.digest_file(p) for p in X.R.cache_folder(args, args.model).iterdir()}
    X.read(args, limit=2, log=lambda s: None)
    assert len(I.Cache(X.context_folder(args, "summary")).where) == 2
    with pytest.raises(ValueError, match="Incomplete"):
        X.caches(args)
    X.read(args, log=lambda s: None)
    assert not I.Cache(X.context_folder(args, "code")).where
    readers = X.caches(args)
    assert readers["code"].where == readers["summary"].where
    assert before == {p.name: S.digest_file(p) for p in X.R.cache_folder(args, args.model).iterdir()}
    p = X.context_folder(args, "summary") / "meta.json"
    p.write_text(json.dumps(dict(json.loads(p.read_text()), hidden=99)))
    with pytest.raises(ValueError, match="Wrong summary reader"):
        X.caches(args)


def test_no_context_needs_no_weights(study, monkeypatch):
    args = study.args
    monkeypatch.setattr(X.Surroundings, "context", lambda *a: "")
    monkeypatch.setattr(X.R, "readers", lambda *a: pytest.fail("Opened model for unchanged texts"))
    X.read(args, log=lambda s: None)
    readers = X.caches(args)
    assert set(readers["function"].where) == readers["code"].where == readers["summary"].where
    out = []
    X.check(args, out.append)
    assert sum("example prompt" in row for row in out) == 3
    assert len({(args.out / f"example-{v}.txt").read_text() for v in X.VERSIONS}) == 1


def test_shared_text_keeps_union_of_questions(study, monkeypatch):
    from types import SimpleNamespace
    args = study.args
    monkeypatch.setattr(I, "CATEGORIES", ("arithmetic", "reentrancy"))
    monkeypatch.setattr(X, "_store", lambda args, c: SimpleNamespace(nodes=c, units=None, cut={}))
    monkeypatch.setattr(I, "store_jobs", lambda *a: ({"base": {"spans": set()}}, {0: "base"}))
    monkeypatch.setattr(X.R, "require_cached", lambda *a: None)

    def fake(store, own, version):
        key = "shared" if ((version == "summary") == (store.nodes == "arithmetic")) else "base"
        return {key: dict(card="x", text="y", files=set())}, {0: key}, [1]

    monkeypatch.setattr(X, "version_jobs", fake)
    plans, _, _, _ = X.inventory(args, lambda s: None)
    assert plans["summary"]["shared"]["categories"] == ("arithmetic", "reentrancy")
    assert plans["code"] == {}
