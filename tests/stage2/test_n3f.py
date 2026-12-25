"""N3 function reading: inputs, the reader on a tiny random Qwen2, the vector test and the graph
arms on a small synthetic store. No model is downloaded."""
import json

import numpy as np
import pytest

torch = pytest.importorskip("torch")
dgl = pytest.importorskip("dgl")

from semgraph.stage2 import train  # noqa: E402
from semgraph.stage2.n3f import graph as G  # noqa: E402
from semgraph.stage2.n3f import inputs as I  # noqa: E402
from semgraph.stage2.n3f import vector_test as V  # noqa: E402
from tests.stage2 import synthetic  # noqa: E402

CATEGORY = "reentrancy"
BODY = ("function F{k}(uint V1) public {{\n", "V1 = V1 + {k};\n", "S1.call(V1);\n", "S1 = V1;\n", "return S1;\n", "}}")


def write_store(folder, b2r, seed=0):
    """Files of three functions (one node and four statements each) and one state variable, with
    real text units, stable keys and spans. A gold function has a gold third statement."""
    folder = synthetic.store(folder, sorted(b2r), b2r, seed=seed)
    rng, nodes, units = np.random.default_rng(seed), [], []
    src, dst, et = [], [], []
    for n, f in enumerate(sorted(b2r)):
        base, gold = len(nodes), int(rng.integers(3)) if b2r[f]["target"] else None
        for k in range(3):
            parts = [p.format(k=100 * n + k) for p in BODY]
            text, at = "".join(parts), np.cumsum([0] + [len(p) for p in parts])
            u, name = len(units), f"F{k}(uint256)"
            units.append({"unit": u, "file": f, "kind": "function", "text": text})
            common = {"file": f, "unit": u, "n1_source": "extract"}
            lines = list(range(10 * k + 1, 10 * k + 7))
            nodes.append(dict(common, id=len(nodes), type="CONTRACT_FUNCTION", kind="function", label=int(k == gold),
                              scored=1, lines=lines, span=[0, len(parts[0]) - 2], key=f"{n:016d}|C1|{name}|fn",
                              ref=["fn", k], group=f"{f}|CONTRACT_FUNCTION|{','.join(map(str, lines))}"))
            for j in range(1, 5):
                t = ("ENTRY_POINT", "EXPRESSION", "EXPRESSION", "IF")[j - 1]
                nodes.append(dict(common, id=len(nodes), type=t, kind="statement", label=int(k == gold and j == 2),
                                  scored=1, lines=[10 * k + 1 + j], span=[int(at[j]), int(at[j + 1])],
                                  key=f"{n:016d}|C1|{name}|s{j}", ref=["stmt", k, j], group=f"{f}|{t}|{10 * k + 1 + j}"))
                src.append(len(nodes) - 2), dst.append(len(nodes) - 1), et.append(0)
        units.append({"unit": len(units), "file": f, "kind": "state", "text": "address S1;"})
        nodes.append({"id": len(nodes), "file": f, "type": "STATE_VAR", "kind": "state", "label": 0, "scored": 0,
                      "lines": [], "unit": len(units) - 1, "span": [0, 11], "n1_source": "extract",
                      "key": f"{n:016d}|state|C1|C1.S1", "group": None, "ref": ["state", "C1", "C1.S1"]})
        src.append(len(nodes) - 1), dst.append(base + 3), et.append(2)
        src.append(base + 1), dst.append(base + 4), et.append(1)
    old = dict(np.load(folder / "edges.npz"))
    m = len(src)
    np.savez(folder / "edges.npz", src=np.array(src), dst=np.array(dst), type=np.array(et),
             attr=np.zeros((m, old["attr"].shape[1]), np.uint8), attr_mask=np.zeros((m, old["attr_mask"].shape[1]), np.uint8))
    n1, mask = np.load(folder / "n1.npy"), np.load(folder / "n1_mask.npy")
    np.save(folder / "n1.npy", (rng.random((len(nodes), n1.shape[1])) < .1).astype(np.uint8))
    np.save(folder / "n1_mask.npy", np.ones((len(nodes), mask.shape[1]), np.uint8))
    np.save(folder / "n2.npy", rng.normal(size=(len(nodes), synthetic.N2_DIM)).astype(np.float16))
    np.save(folder / "n2_mask.npy", np.array([r["scored"] for r in nodes], np.uint8))
    (folder / "nodes.json").write_text(json.dumps(nodes))
    (folder / "units.jsonl").write_text("".join(json.dumps(u) + "\n" for u in units))
    return folder


def fill(folder, jobs, width, good=(), seed=0, layers=(0.5, 0.75, 1.0), end=True):
    """A cache of random vectors; the first dimension marks the jobs in ``good``."""
    cache = I.Cache(folder, {"layers": list(layers), "hidden": width, "model": {"test": 1}})
    rng = np.random.default_rng(seed)

    def vector(job, *shape):
        v = rng.normal(size=shape + (width,)).astype(np.float32)
        v[..., 0] += 6 * (job["key"] in good)
        return v
    n = len(layers)
    cache.add([{"key": j["key"], "mean": vector(j, n), "end": vector(j, n) if end else None,
                "question": {CATEGORY: (vector(j, n), float(j["key"] in good))} if end else {},
                "line": {s: vector(j) for s in j["spans"]} if end else {}, "tokens": 9, "truncated": False}
               for j in jobs.values()])
    return cache


@pytest.fixture(scope="module")
def setup(tmp_path_factory):
    root = tmp_path_factory.mktemp("n3f")
    b2r = synthetic.rows()
    folder = write_store(root / "store", b2r)
    nodes = json.loads((folder / "nodes.json").read_text())
    from semgraph.stage2 import features
    jobs, unit = I.store_jobs(nodes, features.read_units(folder), I.Own({}))
    for j in jobs.values():
        j["spans"] = sorted(j["spans"])
    good = {unit[r["unit"]] for r in nodes if r["kind"] == "function" and r["label"]}
    caches = {"llm": fill(root / "llm", jobs, 16, good), "gcb": fill(root / "gcb", jobs, 12, layers=(1.0,), end=False)}
    data = G.load(folder, folder, CATEGORY, caches, "question@0.75", ("llm", "gcb", "plain", "lines"), b2r)
    return dict(root=root, b2r=b2r, folder=folder, nodes=nodes, jobs=jobs, data=data, caches=caches)


@pytest.fixture(autouse=True)
def short(monkeypatch):
    monkeypatch.setattr(train, "EPOCHS", 3)
    monkeypatch.setenv("STAGE2_ENGINE", "joint-packed")
    monkeypatch.delenv("STAGE2_N3", raising=False)


# --------------------------------------------------------------------------- inputs

def test_jobs_cards_and_members(setup):
    nodes, jobs = setup["nodes"], setup["jobs"]
    assert len(jobs) == 3 * len(setup["b2r"])
    job = next(iter(jobs.values()))
    assert job["card"] == "State variables:\n  address S1;\nFunctions:\n" + "\n".join(
        f"  function F{k}(uint V1) public" for k in (100 * (int(job["text"].split("F")[1].split("(")[0]) // 100) + i
                                                      for i in range(3)))
    assert len(job["spans"]) == 4 and all(job["text"][b:e].endswith(("\n", "}")) for b, e in job["spans"])
    held = I.members(nodes)
    assert all(len(v) == 4 and all(I.function_key(nodes[s]) == I.function_key(nodes[f]) for s in v)
               for f, v in held.items())
    # Statements the parser could not match fall back to the stable key.
    stripped = [dict(r, ref=None) for r in nodes]
    assert I.members(stripped) == held


def test_inherited_copies_are_read_once_with_the_declaring_card():
    units = [{"unit": 0, "text": "function A() {}"}, {"unit": 1, "text": "function B() {}"}]
    node = lambda c, u, n: {"file": "x", "kind": "function", "unit": u, "span": [0, 5], "lines": [u + 1],
                            "key": f"d|{c}|{n}()|fn", "label": 0}
    jobs, of_unit = I.store_jobs([node("Child", 0, "A"), node("Child", 1, "B"), node("Base", 0, "A")], units, I.Own({}))
    assert len(jobs) == 2 and jobs[of_unit[0]]["contract"] == "Base" and jobs[of_unit[1]]["contract"] == "Child"


def test_whole_contract_is_read_as_a_contract():
    from semgraph.stage2.n3f import reader as R
    units = [{"unit": 0, "text": "contract C1 { uint S1 = 1; }"}, {"unit": 1, "text": "function F1() {}"}]
    node = lambda u, n: {"file": "x", "kind": "function", "unit": u, "span": [0, 5], "lines": [1], "label": 0,
                         "key": f"d|C1|{n}()|fn"}
    jobs, of_unit = I.store_jobs([node(0, "slitherConstructorVariables"), node(1, "F1")], units, I.Own({}))
    whole, part = jobs[of_unit[0]], jobs[of_unit[1]]
    assert (whole["kind"], whole["card"]) == ("contract", "") and "contract C1" not in part["card"]
    assert "Read this contract:" in R.head(whole) and "Read this function:" in R.head(part)
    assert "C1" not in R.head(part)
    assert all("this contract" in R.question(c, "contract") for c in I.CATEGORIES if "this function" in I.QUESTIONS[c])


def test_graph_decision_needs_three_positive_seeds():
    from semgraph.stage2.n3f import report as P
    good = {b: {"low": .2, "up": 6, "by_seed": [1., 1., .1]} for b in P.MUST_BEAT}
    assert P.decide(good, P.MUST_BEAT, [1, 2, 3], graph=True)["pass"]
    for seed_scores in ([], [1., 1., -.1]):
        bad = dict(good, summation=dict(good["summation"], by_seed=seed_scores))
        assert not P.decide(bad, P.MUST_BEAT, [1, 2, 3], graph=True)["pass"]
    assert not P.decide(good, P.MUST_BEAT, [1, 1, 1], graph=True)["pass"]


def test_imported_code():
    own = I.Own({"a.sol": {"imported": [[2, 4], [9, 9]]}})
    assert not own("a.sol", [2]) and not own("a.sol", ["3", "4"]) and own("a.sol", [4, 5]) and own("b.sol", [2])
    assert own("a.sol", [])


def test_file_list_is_complete():
    from semgraph.stage2.n3f import scoring as S
    assert sum(len(S.population(c, "line")[0]) for c in I.CATEGORIES) == 1891
    assert sum(len(S.population(c, "contract")[0]) for c in I.CATEGORIES) == 3818
    assert len(I.file_info()) == 397


def test_cache_resumes_and_refuses_another_reader(setup, tmp_path):
    jobs = dict(list(setup["jobs"].items())[:5])
    cache = fill(tmp_path / "c", jobs, 4)
    keys = list(jobs) + ["absent"]
    X, found = cache.functions("question@0.5", keys, CATEGORY)
    assert X.shape == (6, 4) and found.tolist() == [True] * 5 + [False] and not X[-1].any()
    assert not cache.functions("question@0.5", keys, "arithmetic")[1].any()
    key, spans = keys[2], jobs[keys[2]]["spans"]
    S, ok = cache.statements([(key, spans[1]), (key, (0, 1))])
    assert ok.tolist() == [True, False] and S[0].any()
    again = I.Cache(tmp_path / "c", cache.meta)
    assert np.array_equal(again.functions("question@0.5", keys, CATEGORY)[0], X)
    next((tmp_path / "c").glob("shard-*.json")).unlink()                # vectors without their commit marker
    assert not I.Cache(tmp_path / "c").where
    with pytest.raises(ValueError, match="another reader"):
        I.Cache(tmp_path / "c", dict(cache.meta, hidden=5))
    with pytest.raises(ValueError):
        cache.functions("mean", keys, CATEGORY)


@pytest.mark.parametrize("rows", [40, 9])
def test_reduction(rows):
    X = np.random.default_rng(0).normal(size=(rows, 12)) @ np.diag(np.r_[100, np.ones(11)])
    Z = I.Reduce(X, 5)(X)
    assert Z.shape == (rows, 5) and (Z ** 2).mean() == pytest.approx(1, abs=1e-3)
    off = Z.T @ Z / rows
    assert np.abs(off - np.diag(np.diag(off))).max() < 1e-2 and (np.diff(np.diag(off)) < 1e-3).all()
    full = I.Reduce(X, 0)
    assert full.width == 12 and full.rank == min(12, rows - 1) and full.kept == pytest.approx(1, abs=1e-3)


# --------------------------------------------------------------------------- reader

@pytest.fixture(scope="module")
def tiny(tmp_path_factory):
    from tokenizers import Regex, Tokenizer, models, pre_tokenizers
    from transformers import PreTrainedTokenizerFast, Qwen2Config, Qwen2ForCausalLM
    folder = tmp_path_factory.mktemp("qwen")
    special = ["<|im_start|>", "<|im_end|>"]
    text = "".join(map(chr, range(32, 127))) + "\n"
    vocab = {w: i for i, w in enumerate(["<unk>", "Yes", "No", "yes", "no"] + list(text))}
    tok = Tokenizer(models.WordLevel(vocab, unk_token="<unk>"))
    tok.pre_tokenizer = pre_tokenizers.Split(Regex(r"\b(Yes|No|yes|no)\b|[\s\S]"), "removed", invert=True)
    fast = PreTrainedTokenizerFast(tokenizer_object=tok, unk_token="<unk>", additional_special_tokens=special)
    fast.save_pretrained(folder)
    torch.manual_seed(0)
    Qwen2ForCausalLM(Qwen2Config(vocab_size=len(fast), hidden_size=16, intermediate_size=32, num_hidden_layers=4,
                                 num_attention_heads=4, num_key_value_heads=2, max_position_embeddings=4096,
                                 tie_word_embeddings=True)).save_pretrained(folder)
    return folder


@torch.no_grad()
def test_reader_batches_equal_one_plain_pass(setup, tiny):
    from semgraph.stage2.n3f import reader as R
    grad = torch.is_grad_enabled()
    try:
        llm = R.LLM(tiny, batch_tokens=10 ** 6)
        jobs = [dict(j, categories=("arithmetic", CATEGORY)) for j in list(setup["jobs"].values())[:4]]
        jobs[1]["text"] += "\n// longer"
        records = {r["key"]: r for r in llm.read(jobs)}
        for job in jobs:
            r = records[job["key"]]
            for c in job["categories"]:
                # The prompt written out in full, unpadded and without a cache.
                first, body = llm.ids(R.head(job)), llm.ids(job["text"])
                ids = first + body + llm.tail + llm.ids(R.question(c))
                out = llm.model(torch.tensor([ids]), output_hidden_states=True)
                h = [out.hidden_states[i][0] for i in llm.at]
                a, b = len(first), len(first) + len(body)
                for layer in range(3):
                    np.testing.assert_allclose(r["mean"][layer], h[layer][a:b].mean(0), atol=1e-5)
                    np.testing.assert_allclose(r["end"][layer], h[layer][b + len(llm.tail) - 1], atol=1e-5)
                    np.testing.assert_allclose(r["question"][c][0][layer], h[layer][-1], atol=1e-5)
                z = out.logits[0, -1]
                yes, no = (z[[llm.tokenizer.convert_tokens_to_ids(w) for w in p]].logsumexp(0)
                           for p in (("Yes", "yes"), ("No", "no")))
                assert r["question"][c][1] == pytest.approx(float(yes - no), abs=1e-4)
            begin, stop = job["spans"][1]                               # one token per character here
            np.testing.assert_allclose(r["line"][begin, stop], out.hidden_states[llm.line_at][0][a + stop - 1], atol=1e-5)
        cut = R.LLM(tiny, max_tokens=60).read([jobs[0]])[0]
        assert cut["truncated"] and 0 < len(cut["line"]) < 4
    finally:
        torch.set_grad_enabled(grad)


def test_reading_resumes(setup, tiny, tmp_path):
    from semgraph.stage2.n3f import reader as R
    grad = torch.is_grad_enabled()
    try:
        llm = R.LLM(tiny)
        jobs = [dict(j, categories=(CATEGORY,), real=i > 3) for i, j in enumerate(list(setup["jobs"].values())[:8])]
        cache = I.Cache(tmp_path / "v", llm.meta())
        lines = []
        R.read_all(llm, cache, jobs, limit=3, log=lines.append)
        assert len(cache.where) == 3 and "N3F_ESTIMATE remaining_functions=5" in lines[-1]
        R.read_all(llm, I.Cache(tmp_path / "v", llm.meta()), jobs, log=lines.append)
        assert "cached=3 to_read=5" in "".join(lines) and len(I.Cache(tmp_path / "v").where) == 8
    finally:
        torch.set_grad_enabled(grad)


# --------------------------------------------------------------------------- graph

def folds_of(data):
    return synthetic.folds(data.files)


def test_base_arm_is_the_stage2_model(setup):
    from semgraph.stage2.data import CategoryData
    data, (fit, held) = setup["data"], folds_of(setup["data"])[0]
    for task, name in G.TASKS.items():
        data.configure("base", fit, 8)
        logits, files, local, _ = G.fit(data, G.spec_of(task, "base"), fit, held, 1, "cpu", 64, lambda s: None)
        plain = CategoryData(setup["folder"], CATEGORY, "contract", setup["b2r"])
        old, old_files, _ = train.fit_and_predict(plain, train.arm_spec(name), fit, held, 1, 64, "cpu", log=lambda s: None)
        np.testing.assert_array_equal(logits, old)
        assert files == old_files


def test_vector_arms_share_the_local_score_and_reach_statements(setup):
    data, (fit, held) = setup["data"], folds_of(setup["data"])[0]
    stamps = set()
    for name in G.ARMS:
        audit = data.configure(name, fit, 8)
        spec = G.spec_of("line", name)
        logits, _, _, more = G.fit(data, spec, fit, held, 1, "cpu", 64, lambda s: None)
        stamps.add(more["local_train_sha256"])
        assert np.isfinite(logits[data.nodes_of(held)]).all()
        assert (RELATION_COUNT(data) == 12 * len(data.files)) == G.arm(name)["relation"]
        if G.arm(name)["vector"]:
            assert audit["function_share"] == 1 and data.n3.shape[1] == (18 if G.arm(name)["lines"] else 9)
    assert len(stamps) == 1
    # Changing one function's vector moves that function's statements and nothing in other files.
    data.configure("llm", fit, 8)
    spec = G.spec_of("line", "llm")
    s = G.session(data, spec, "cpu", 1, fit)
    s.set_local(np.zeros(len(data.nodes), np.float32))
    torch.manual_seed(0)
    model = train.build_model(s, spec).eval()
    before, _ = train.predict(s, model, data.files, 64)
    f = data.slots["llm"][0]
    s.graph.nodes["CONTRACT_FUNCTION"].data["n3"][s.hetero[f]] += 5
    s._batches.clear()
    after, _ = train.predict(s, model, data.files, 64)
    moved = np.flatnonzero(before != after)
    assert set(data.members[f]) <= set(moved) and set(data.node_file[moved]) == {data.node_file[f]}


def RELATION_COUNT(data):
    e = data.arrays["edges"]
    return int((e["type"] == data.edge_types.index(G.RELATION)).sum()) if G.RELATION in data.edge_types else 0


def test_packed_and_reference_engines_agree(setup):
    data, (fit, _) = setup["data"], folds_of(setup["data"])[0]
    data.configure("lines", fit, 8)
    spec = G.spec_of("line", "lines")
    fast = G.session(data, spec, "cpu", 1, fit)
    slow = G.session(data, {k: v for k, v in spec.items() if k != "engine"}, "cpu", 1, fit)
    torch.manual_seed(0)
    model = train.build_model(fast, spec).eval()
    a, _ = train.predict(fast, model, fit, 64)
    b, _ = train.predict(slow, model, fit, 64)
    np.testing.assert_allclose(a, b, atol=1e-5)


def test_shuffle_stays_inside_files_and_reduction_sees_training_rows_only(setup):
    data, (fit, _) = setup["data"], folds_of(setup["data"])[0]
    data.configure("llm", fit, 8)
    real = data.n3.copy()
    audit = data.configure("shuffled", fit, 8)
    slots = data.slots["llm"]
    assert audit["reduction"]["moved"] > 0
    for f in set(data.node_file[slots]):
        i = slots[data.node_file[slots] == f]
        assert np.allclose(np.sort(real[i], 0), np.sort(data.n3[i], 0), atol=1e-5)
    keep = data.vectors["llm"].copy()
    outside = ~np.isin(data.node_file[slots], [data.file_index[f] for f in fit])
    data.vectors["llm"][outside] *= 50
    data.configure("llm", fit, 8)
    inside = slots[~outside]
    np.testing.assert_array_equal(data.n3[inside], real[inside])
    data.vectors["llm"][:] = keep


def test_run_fold_saves_resumes_and_reports(setup, tmp_path, monkeypatch):
    from semgraph.stage2.n3f import report as P
    data, folds = setup["data"], folds_of(setup["data"])
    settings = {"base": "original", "names": "aliased", "feature": "question@0.75", "dim": 8, "reader": "r"}
    quiet = lambda s: None
    args = dict(category_folds=folds, split_sha="s", out=tmp_path, seed=1, device="cpu", batch=64, log=quiet)
    saved = lambda r: json.loads(json.dumps(r, default=float))
    first = G.run_fold(data, "line", "llm", 0, settings=settings, **args)
    assert G.run_fold(data, "line", "llm", 0, settings=settings, **args) == saved(first)
    with pytest.raises(RuntimeError, match="other settings"):
        G.run_fold(data, "line", "llm", 0, settings=dict(settings, dim=4), **args)
    # base and edge do not depend on the vectors
    base = G.run_fold(data, "line", "base", 0, settings=settings, **args)
    assert G.run_fold(data, "line", "base", 0, settings=dict(settings, dim=4, feature="mean@0.5"), **args) == saved(base)
    assert P.complete(tmp_path, "line", ["llm"], [1], [CATEGORY]) == []
    for task in G.TASKS:
        for name in ("base", "edge", "llm"):
            for k in range(5):
                G.run_fold(data, task, name, k, settings=settings, **args)
    from semgraph.stage2.n3f import scoring as S
    monkeypatch.setattr(I, "CATEGORIES", (CATEGORY,))
    monkeypatch.setattr(S, "validate", lambda *a: None)  # This store uses synthetic filenames.
    monkeypatch.setattr(S.folds, "digest", lambda doc: "s")
    assert P.complete(tmp_path, "line", ["base", "edge", "llm"], [1, 2]) == [1]
    doc = {"title": "Test"}
    for task, (_, filename, _, _) in S.TASKS.items():
        reference = {CATEGORY: []}
        for k in range(5):
            folder = P.fold_dir(tmp_path, task, "base", 1, CATEGORY, k)
            rows = S.read_rows(folder / (filename + ".csv.gz"))
            reference[CATEGORY].append(S.cell(rows, task, {"summation": np.ones(len(rows))}))
        runs = P.graph_cells(tmp_path, task, ["base", "edge", "llm"], [1], reference, settings, 64)
        doc[task] = P.paired(runs, graph=True, draws=50)
        assert len(doc[task]["pairs"]["summation"]["by_seed"]) == 1
        assert not doc[task]["decision"]["pass"]
    assert "## Contract" in P.markdown(doc)
    path = P.fold_dir(tmp_path, "line", "llm", 1, CATEGORY, 0) / "nodes.csv.gz"
    path.write_bytes(b"truncated")
    with pytest.raises(ValueError, match="Changed predictions"):
        G.run_fold(data, "line", "llm", 0, settings=settings, **args)


def test_newton_matches_scikit_learn():
    from sklearn.linear_model import LogisticRegression
    rng = np.random.default_rng(0)
    X, w = rng.normal(size=(300, 6)), rng.uniform(.5, 2, 300)
    y = (X[:, 0] + rng.normal(size=300) > 1).astype(int)
    for p, (coef, bias) in V.logistic(X, y, (.01, 1.0), weight=w).items():
        ref = LogisticRegression(C=1 / (p * w.sum()), tol=1e-10, max_iter=5000).fit(X, y, sample_weight=w)
        np.testing.assert_allclose(coef, ref.coef_[0], atol=1e-4)
        assert bias == pytest.approx(ref.intercept_[0], abs=1e-4)


def test_cv_preprocessing_uses_only_inner_training_groups(monkeypatch):
    groups = np.repeat(np.arange(12), 2)
    X = np.column_stack((groups, np.random.default_rng(1).normal(size=(len(groups), 6))))
    y, fit = np.arange(len(X)) % 2, groups < 9
    seen, reduce = [], I.Reduce

    def record(x, *args):
        seen.append(set(x[:, 0]))
        return reduce(x, *args)
    monkeypatch.setattr(I, "Reduce", record)
    z, penalty = V.probe_cv(X, y, fit, 4, "cpu", groups)
    assert penalty in V.GRID and np.isfinite(z).all()
    assert len(seen) == 4 and seen[-1] == set(groups[fit])
    assert all(len(d) == 6 and d <= seen[-1] for d in seen[:-1])
    assert all(sum(g in d for d in seen[:-1]) == 2 for g in seen[-1])


def test_cache_only_requires_complete_matching_local_vectors(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from semgraph.stage2 import n3_auto
    from semgraph.stage2.n3f import reader, run
    args = SimpleNamespace(root=tmp_path, model="7b", names="aliased", cache_only=True)
    names = [args.model, "graphcodebert"]
    jobs = {"key": dict(key="key", categories=[CATEGORY], spans=[])}
    inventory = I.sha([("key", [CATEGORY], [])], I.PROMPT, run.S.SPLIT)
    monkeypatch.setattr(I, "all_jobs", lambda *a, **kw: jobs)
    monkeypatch.setattr(run, "readers", lambda *a: pytest.fail("Cache-only run opened a model"))
    for name in names:
        model = (dict(repo_id=reader.MODELS[name], revision="pinned") if name == "7b" else
                 dict(repo_id="microsoft/graphcodebert-base", revision=n3_auto.N2_REVISION))
        folder = run.cache_folder(args, name)
        cache = I.Cache(folder, dict(model=model, names=args.names, prompt=I.PROMPT, questions=I.QUESTIONS,
                                     system=I.SYSTEM, inventory=inventory, layers=[1.0], hidden=1))
        cache.add([dict(key="key", mean=np.zeros((1, 1)), end=None, question={}, line={}, tokens=1, truncated=False)])
    run.vectors(args, names)
    (tmp_path / "models.lock.json").write_text(json.dumps({"7b": {"revision": "changed"}}))
    with pytest.raises(ValueError, match="does not match"):
        run.vectors(args, names)
    (tmp_path / "models.lock.json").unlink()
    next(folder.glob("shard-*.json")).unlink()
    with pytest.raises(ValueError, match="graphcodebert lacks 1"):
        run.vectors(args, names)


def test_worst_pooling_keeps_negative_scores_and_empty_files():
    src = V.Source.__new__(V.Source)
    src.rows = {"contract": [{}, {}, {}]}
    src.members = {0: [1, 3], 2: [0, 2]}
    assert src.worst(np.array([7., -4., -1., -2.])).tolist() == [-2., 0., 7.]


def test_vector_study_both_tasks_all_folds(setup, monkeypatch, tmp_path):
    from types import SimpleNamespace

    from semgraph.stage2 import features
    from semgraph.stage2.n3f import run
    from semgraph.stage2.n3f import scoring as S
    b2r = setup["b2r"]
    loc = {f: k for k, (_, test) in enumerate(folds_of(setup["data"])) for f in test}
    rng = np.random.default_rng(91)
    files, lines = [], []
    for f, info in b2r.items():
        files.append(dict(file=f, fold=loc[f], source=info["family"], split_group=info["split_group"], target=info["target"],
                          logit=rng.normal(), inner=rng.normal()))
    for r in setup["nodes"]:
        f = r["file"]
        if b2r[f]["line_eligible"] and r["scored"]:
            lines.append(dict(r, fold=loc[f], source=b2r[f]["family"], split_group=b2r[f]["split_group"],
                              logit=rng.normal(), inner=rng.normal()))
    src = V.Source.__new__(V.Source)
    src.init(CATEGORY, setup["nodes"], features.read_units(setup["folder"]), files, lines)
    v = rng.normal(size=len(src.keys))
    assert src.worst(v).tolist() == [max(v[src.at == i], default=0.) for i in range(len(files))]
    result, kept = V.evaluate(src, setup["caches"]["llm"], setup["caches"]["gcb"], 8, "cpu", "question@0.75",
                              lambda _: None)
    for task, n in (("line", len(lines)), ("contract", len(files))):
        assert sum(x["n"] for x in result[task]) == n
        for cell in result[task]:
            assert {"llm-question", "llm-question-cv", "gcb-cv", "words", "gcb", "summation", "llm-shuffled"} <= set(cell["arms"])
            assert ("llm+lines" in cell["arms"]) == (task == "line")
            worst = {a + "-max" for a in V.WORST} | {"llm+words-max"}
            assert worst <= set(cell["arms"]) if task == "contract" else not worst & set(cell["arms"])
            for score in cell["arms"].values():
                assert sum(score["confusion"]) == cell["n"]
    args = SimpleNamespace(root=tmp_path, base="original", model="7b", names="aliased", device="cpu", dim=8,
                           feature="question@0.75", tasks=list(S.TASKS), gate="upstream")
    monkeypatch.setattr(run, "cache_folder", lambda args, name: setup["caches"]["llm" if name == "7b" else "gcb"].folder)
    monkeypatch.setattr(run, "source", lambda args, c: src)
    monkeypatch.setattr(V, "evaluate", lambda *a: (result, kept))
    out = run.test_out(args)
    assert out.name.endswith("-max")
    old = out.with_name(out.name[:-4])
    old.mkdir(parents=True)
    (old / "report.md").write_text("Previous report")
    run.vector_study(args)
    assert (old / "report.md").read_text() == "Previous report"
    report = run.test_out(args) / "report.json"
    doc = json.loads(report.read_text())
    assert len(doc["coverage"]) == 7 and not doc["pass"]
    assert all(len(doc[t]["folds"]) == 7 for t in S.TASKS)
    bad = out / "scores" / (I.CATEGORIES[0] + ".npz")
    bad.write_bytes(b"corrupt")
    rerun = []
    monkeypatch.setattr(run, "source", lambda args, c: rerun.append(c) or src)
    run.vector_study(args)
    assert rerun == [I.CATEGORIES[0]]
    monkeypatch.setattr(run, "source", lambda *a: pytest.fail("Completed category was recomputed"))
    run.vector_study(args)
    assert json.loads(report.read_text()) == doc
    with pytest.raises(ValueError, match="did not pass"):
        run.passed_test(args)
    # The real-contract rule is separate, covers lines only and is checked again before training.
    args.gate, args.tasks = "real", ["line"]
    if doc["real"]["decision"]["pass"]:
        assert run.passed_test(args) == doc
    else:
        with pytest.raises(ValueError, match="Real-contract line test did not pass"):
            run.passed_test(args)
    args.tasks = ["line", "contract"]
    with pytest.raises(ValueError, match="line task only"):
        run.passed_test(args)
    assert "Matched F1" in (report.parent / "real.md").read_text()
    with np.load(report.parent / "scores" / f"{I.CATEGORIES[0]}.npz") as z:
        assert z["line_scores"].shape == (len(lines), len(z["line_arms"])) and len(z["line_key"]) == len(lines)
        assert run.Q.line_groups(z) == [r["group"] for rows, _ in kept["line"] for r in rows]
        for task in S.TASKS:
            for i, arm in enumerate(z[task + "_arms"]):
                np.testing.assert_array_equal(z[task + "_scores"][:, i],
                                              np.concatenate([v[arm] for _, v in kept[task]]))


@pytest.mark.parametrize("gate,success,expected", [("real", True, True), ("real", False, False),
                                                    ("upstream", True, False)])
def test_line_only_graph_summary(tmp_path, monkeypatch, gate, success, expected):
    from types import SimpleNamespace

    from semgraph.stage2.n3f import run
    args = SimpleNamespace(gate=gate, tasks=["line"], root=tmp_path, run="test", seeds=[1, 2, 3], arms=[], batch=64)
    reference = {"fingerprint": "pinned", "line": {"folds": {}}}
    monkeypatch.setattr(run, "passed_test", lambda _: reference)
    monkeypatch.setattr(run, "settings_of", lambda _: {})
    monkeypatch.setattr(run.P, "complete", lambda *a: args.seeds)
    monkeypatch.setattr(run.P, "graph_cells", lambda *a: {})
    monkeypatch.setattr(run.P, "paired", lambda runs, graph: {"decision": {"pass": success}})
    saved = {}
    monkeypatch.setattr(run, "save", lambda out, doc: saved.update(doc))
    run.report(args)
    assert saved["gate"] == gate and saved["pass"] is expected and "contract" not in saved
