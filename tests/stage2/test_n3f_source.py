"""The function-vector study: what each version changes, what it keeps, its rule and the whole study."""
import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("dgl")

from semgraph.stage2 import n3f_context as X  # noqa: E402
from semgraph.stage2 import n3f_locate as L  # noqa: E402
from semgraph.stage2 import n3f_source as V  # noqa: E402
from semgraph.stage2 import packed  # noqa: E402
from semgraph.stage2.n3f import graph as G  # noqa: E402
from semgraph.stage2.n3f import inputs as I  # noqa: E402
from semgraph.stage2.n3f import scoring as S  # noqa: E402
from tests.stage2.test_n3f import CATEGORY, folds_of, setup, short, tiny  # noqa: E402,F401
from tests.stage2.test_n3f_context import study  # noqa: E402,F401
from tests.stage2.test_n3f_locate import SETTINGS, functions, no_mocked_folds_left_behind, quiet  # noqa: E402,F401

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def one_category(monkeypatch):
    monkeypatch.setattr(I, "CATEGORIES", (CATEGORY,))


def inputs(data, version, fold=0, seed=1):
    fit = folds_of(data)[fold][0]
    audit = V.configure(data, version, fit, SETTINGS, "cpu", seed, fold)
    return fit, None if data.n3 is None else data.n3.copy(), audit


def test_donors_never_come_from_the_own_group():
    rng = np.random.default_rng(0)
    for groups in ([0, 1], [0, 0, 1, 1], list(rng.integers(0, 9, 200)), [0] * 50 + list(range(1, 51))):
        order = V.donors(groups, rng)
        assert sorted(order) == list(range(len(groups))) and (np.array(groups)[order] != np.array(groups)).all()
    with pytest.raises(ValueError, match="more than half"):
        V.donors([0, 0, 0, 1], rng)


def test_each_version_changes_only_the_function_vector(setup):  # noqa: F811
    data = setup["data"]
    slots, files = data.slots["llm"], np.array(data.files)
    group = np.array([data.rows[f]["split_group"] for f in files[data.node_file[slots]]])
    fit, own, _ = inputs(data, "present")
    data.configure("llm", fit, 8)
    np.testing.assert_array_equal(own, data.n3)                          # the reference's inputs
    _, moved, audit = inputs(data, "swapped")
    assert moved.shape == own.shape and audit["swapped"]["functions"] == len(slots)
    np.testing.assert_array_equal(moved[:, -1], own[:, -1])              # same has-vector flag
    outside = np.setdiff1d(np.arange(len(own)), slots)
    assert not own[outside].any() and not moved[outside].any()
    at = {v.tobytes(): i for i, v in enumerate(own[slots])}
    assert len(at) == len(slots)
    source = np.array([at[v.tobytes()] for v in moved[slots]])
    inside = np.isin(files[data.node_file[slots]], fit)
    assert (group[source] != group).all()                                # never this contract or a copy of it
    assert inside[source].all()                                          # held-out vectors reach nobody
    assert sorted(source[inside]) == np.flatnonzero(inside).tolist()     # each training vector once
    np.testing.assert_array_equal(inputs(data, "swapped")[1], moved)     # repeatable, and seeds differ
    assert not np.array_equal(inputs(data, "swapped", seed=2)[1], moved)
    _, shuffled, _ = inputs(data, "shuffled")
    for f in data.files[:4]:                                             # the contract keeps its own vectors
        m = slots[files[data.node_file[slots]] == f]
        assert sorted(map(bytes, shuffled[m])) == sorted(map(bytes, own[m]))
    _, other, _ = inputs(data, "gcb")
    np.testing.assert_array_equal(other[:, -1], own[:, -1])
    assert inputs(data, "none")[1] is None
    for v in V.VERSIONS:
        assert inputs(data, v)[2]["relation_edges"] == sum(map(len, data.members.values()))


def test_copies_on_both_sides_of_a_fold(setup, monkeypatch):  # noqa: F811
    """A held-out contract whose split group is also in training must not receive a copy's vector."""
    data, (fit, test) = setup["data"], folds_of(setup["data"])[0]
    shared = data.rows[fit[0]]["split_group"]
    monkeypatch.setitem(data.rows, test[0], dict(data.rows[test[0]], split_group=shared))
    slots, files = data.slots["llm"], np.array(data.files)
    data.configure("llm", fit, 8)
    at = {v.tobytes(): i for i, v in enumerate(data.n3[slots])}
    group = np.array([data.rows[f]["split_group"] for f in files[data.node_file[slots]]])
    for seed in range(20):
        data.configure("llm", fit, 8)
        V.swap(data, fit, np.random.default_rng(seed))
        source = np.array([at[v.tobytes()] for v in data.n3[slots]])
        assert (group[source] != group).all()


def test_present_average_by_hand(setup):  # noqa: F811
    """The layer's input equals the mean over relations with a message, and the patch leaves no trace."""
    data, (fit, _) = setup["data"], folds_of(setup["data"])[0]
    data.configure("edge", fit, 8)
    spec = G.spec_of("line", "edge")
    original = packed.Plan.__init__
    with V.averaging("present") as seen:
        s = G.session(data, spec, "cpu", 1, fit)
        g = s.subgraph(fit[:4])
    assert packed.Plan.__init__ is original and seen["present"] < seen["all"]
    from semgraph.stage2 import train
    torch.manual_seed(0)
    layer = train.build_model(s, spec).layers[0].eval()
    h = {nt: torch.randn(g.num_nodes(nt), layer.dim) for nt in g.ntypes}
    with torch.no_grad():
        got = g._stage2_plan.aggregate(layer, h)
        with g.local_scope():
            messages = layer.relation_messages(g, h)
    checked = 0
    for nt in g.ntypes:
        total, count = torch.zeros_like(h[nt]), torch.zeros(len(h[nt]), 1)
        for key, (m, there) in messages.items():
            if key[2] == nt:
                total, count = total + m * there[:, None], count + there[:, None]
        torch.testing.assert_close(got[nt], total / count.clamp(min=1), atol=1e-5, rtol=1e-4)
        checked += int((count > 1).sum())
    assert checked
    with V.averaging(None):
        plain = G.session(data, spec, "cpu", 1, fit).subgraph(fit[:4])
    assert plain._stage2_plan.den.sum() > g._stage2_plan.den.sum()
    with pytest.raises(RuntimeError), V.averaging("present"):
        raise RuntimeError
    assert packed.Plan.__init__ is original


def test_same_network_as_the_reference(setup, functions, tmp_path, monkeypatch):  # noqa: F811
    """With Qwen's own vectors and today's average, this module reproduces the finished attention fits."""
    data, folds = setup["data"], folds_of(setup["data"])
    monkeypatch.setitem(V.VERSIONS, "present", dict(arm="llm"))
    V.run_fold(data, functions, "present", 0, folds, "s", tmp_path / "new", 1, SETTINGS, "cpu", 16)
    L.run_fold(data, functions, "attention", 0, folds, "s", tmp_path / "old", 1, SETTINGS, "cpu", 16, quiet)
    new, old = V.fold_dir(tmp_path / "new", "present", 1, CATEGORY, 0), L.fold_dir(tmp_path / "old", "attention", 1, CATEGORY, 0)
    for t in ("nodes", "files", "functions"):
        assert S.read_rows(new / f"{t}.csv.gz") == S.read_rows(old / f"{t}.csv.gz")


def test_present_average_changes_the_fit_and_is_recorded(setup, functions, tmp_path):  # noqa: F811
    data, folds = setup["data"], folds_of(setup["data"])
    r = V.run_fold(data, functions, "present", 0, folds, "s", tmp_path, 1, SETTINGS, "cpu", 16)
    assert 1 <= r["audit"]["relations_averaged"]["after"] < r["audit"]["relations_averaged"]["before"]
    L.run_fold(data, functions, "attention", 0, folds, "s", tmp_path / "old", 1, SETTINGS, "cpu", 16, quiet)
    a = S.read_rows(V.fold_dir(tmp_path, "present", 1, CATEGORY, 0) / "files.csv.gz")
    b = S.read_rows(L.fold_dir(tmp_path / "old", "attention", 1, CATEGORY, 0) / "files.csv.gz")
    assert [r["file"] for r in a] == [r["file"] for r in b] and [r["logit"] for r in a] != [r["logit"] for r in b]


def rule(gcb, swapped, versions=("gcb", "swapped", "none")):
    pairs = {f"attention - {b}": {"pairs": {b: {"mean": m, "low": low, "high": m + 1}}} for b, (m, low) in
             (("gcb", gcb), ("swapped", swapped))}
    return V.verdict({"versions": list(versions), "contract": {"comparisons": pairs}})["result"]


def test_the_rule_is_fixed():
    assert rule((2, .1), (2, .1)) == "PASS" and rule((2, 0), (2, .1)) == "UNCLEAR" and rule((1, .1), (3, -1)) == "UNCLEAR"
    assert rule((.99, .5), (4, 3)) == "STOP" and rule((4, 3), (-1, -2)) == "STOP"
    assert rule((2, .1), (2, .1), ("none",)) == "NONE"
    doc = lambda c, l: {"versions": ["present"], **{t: {"comparisons": {"attention - present": {"pairs": {"present": {"mean": -m}}}}}
                                                    for t, m in (("contract", c), ("line", l))}}
    assert V.average_verdict(doc(.1, -.5))["result"] == "PASS"
    assert V.average_verdict(doc(0, 1))["result"] == V.average_verdict(doc(1, -.6))["result"] == "STOP"
    assert V.average_verdict({"versions": ["gcb"]}) is None


def test_study_end_to_end(study, monkeypatch):  # noqa: F811
    args, log = study.args, []
    path = X.R.cache_folder(args, "graphcodebert") / "meta.json"
    with pytest.raises(ValueError, match="another reader"):
        V.gcb_cache(args)
    path.write_text(json.dumps(dict(json.loads(path.read_text()), names="aliased",
                                    model={"repo_id": "microsoft/graphcodebert-base"})))
    args.locate, args.out, args.versions = args.root / "locate" / "main", args.root / "source" / "main", list(V.VERSIONS)
    args.seeds = [1]
    with pytest.raises(ValueError, match="Missing the finished attention fit"):
        V.check(args, quiet)
    old = V.reference_args(args)
    old.seeds = [1, 2]
    L.train_all(old, quiet)                                              # the finished reference
    V.check(args, log.append)
    assert any("finished=0/25" in s for s in log) and any("SWAP_OK" in s for s in log)
    V.train_all(args, log.append)
    assert sum("N3F_SOURCE_FIT" in s for s in log) == 5 * len(V.VERSIONS)
    doc = V.report(args, log.append)
    args.seeds = [1, 2]
    V.train_all(args, log.append)                                        # finished fits are kept
    assert sum("N3F_SOURCE_FIT" in s for s in log) == 2 * 5 * len(V.VERSIONS)
    doc = V.report(args, log.append)
    assert doc["decision"]["result"] in ("PASS", "STOP", "UNCLEAR") and doc["local_scores_changed"] == 0
    arms = ["attention"] + args.versions
    for t in S.TASKS:
        mean = doc[t]["comparisons"]["attention - gcb"]["summary"]["mean"]
        assert set(mean) == set(arms)
        for b in args.versions:
            assert V.pair(doc, t, b)["mean"] == pytest.approx(mean["attention"]["buggy_upstream"] - mean[b]["buggy_upstream"])
    with np.load(args.out / "scores-source-seeds-1-2-gcb-swapped-none-shuffled-present" / f"{CATEGORY}.npz") as z:
        names = z["contract_arms"].tolist()
        assert set(names) == set(z["line_arms"]) == {f"{a}/{s}" for a in arms for s in (1, 2)}
        for a, folder in (("attention", L.fold_dir(args.locate, "attention", 2, CATEGORY, 3)),
                          ("swapped", V.fold_dir(args.out, "swapped", 2, CATEGORY, 3))):
            saved = dict(zip(z["contract_file"].tolist(), z["contract_scores"][:, names.index(f"{a}/2")]))
            for r in S.read_rows(folder / "files.csv.gz"):
                assert saved[r["file"]] == pytest.approx(float(r["logit"]))
    text = (args.out / "source-seeds-1-2-gcb-swapped-none-shuffled-present.md").read_text()
    assert "Averaging over present relations" in text and "Rule, fixed before the fits" in text
    (V.fold_dir(args.out, "gcb", 1, CATEGORY, 0) / "nodes.csv.gz").write_bytes(b"x")
    with pytest.raises(ValueError, match="Changed predictions"):
        V.report(args, quiet)


def test_gpu_schedule_retries_and_resumes(tmp_path, monkeypatch):
    """The CUDA branch with a fake pool: measured profile, memory back-off, finished fits kept."""
    import contextlib
    from concurrent.futures import Future
    from types import SimpleNamespace

    from semgraph.stage2 import device, n3_tuning, pilot_auto
    from semgraph.stage2 import n3f_trained_tune as tune
    from semgraph.stage2.n3v2 import fit_tune as old
    args = SimpleNamespace(out=tmp_path / "source", root=tmp_path, locate=tmp_path / "locate" / "x-main", seeds=[1],
                           versions=["gcb", "none"], device="auto", workers="auto", batch=256)
    rows, log, widths, roots, backed = [dict(workers=n, threads=1) for n in (1, 2, 3)], [], [], [], []
    monkeypatch.setattr(V.R, "settings_of", lambda a: {})
    monkeypatch.setattr(device, "resolve", lambda *a, **k: "cuda:0")
    monkeypatch.setattr(pilot_auto, "hardware", lambda d: {"dev": d})
    monkeypatch.setattr(n3_tuning, "available", lambda hw: hw)
    monkeypatch.setattr(n3_tuning, "graph_backoff", lambda path, n: backed.append(n))
    monkeypatch.setattr(tune, "_plan", lambda a, root, c, hw, n, l: roots.append(root) or (rows, Path("p.json")))
    monkeypatch.setattr(old, "_choose", lambda r, hw, n: max(r, key=lambda x: x["workers"]))

    class Pool:
        def submit(self, f, a, c, dev, threads, job):
            assert f is V._one and dev == "cuda:0"
            done = Future()
            if widths[-1] == 3 and job[3] == 2:
                done.set_result(None)                                    # out of GPU memory
            else:
                folder = V.fold_dir(*job[:3], c, job[3])
                folder.mkdir(parents=True)
                (folder / "result.json").write_text("{}")
                done.set_result(1.)
            return done

    @contextlib.contextmanager
    def pool(hw, width, threads):
        widths.append(width)
        yield Pool()
    monkeypatch.setattr(old, "_pool", pool)
    V.train_all(args, log.append)
    assert widths == [3, 2] and backed == [2] and roots == [tmp_path / "trained" / "x-main"]
    assert len(list(args.out.rglob("result.json"))) == 10 and "complete=10/10" in [s for s in log if "FIT" in s][-1]
    V.train_all(args, log.append)
    assert "fits=0 of 10" in log[-1] and widths == [3, 2]


@pytest.mark.parametrize("bad", (["--seeds", "4"], ["--seeds", "1,1"], ["--versions", "judge"], ["--versions", "gcb,gcb"],
                                 ["--out", "a/b"], ["--workers", "0"]))
def test_command_line_refuses(bad, tmp_path):
    base = ["check"] + [x for n in ("normalized", "original", "predictions", "root") for x in ("--" + n, str(tmp_path))]
    with pytest.raises(SystemExit):
        V.main(base + bad)


def test_installer(tmp_path, monkeypatch):
    """Offline: previous folders on disk, the two new files from a fake GitHub."""
    def module(name):
        spec = importlib.util.spec_from_file_location(name, ROOT / "docker" / f"{name}.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m
    api = module("n3f_source_api")
    old, context = module("n3f_trained_api"), module("n3f_context_api")
    assert hashlib.sha256((ROOT / "docker/n3f_trained_api.py").read_bytes()).hexdigest() == api.TRAINED_SHA256
    for rel, sha in api.EXTRA.items():
        assert context.git_blob((ROOT / rel).read_bytes()) == sha, f"Refresh the pin of {rel}"
    source = tmp_path / "n3f-trained"
    for rel in dict(context.PINS, **old.EXTRA):
        (source / rel).parent.mkdir(parents=True, exist_ok=True)
        (source / rel).write_bytes((ROOT / rel).read_bytes())
    (source / "verify.py").write_bytes((ROOT / "docker/n3f_trained_api.py").read_bytes())
    (source / "context_api.py").write_bytes((ROOT / "docker/n3f_context_api.py").read_bytes())
    with pytest.raises(SystemExit, match="Missing token"):
        api.install(tmp_path, "")
    remote, asked = {sha: (ROOT / rel).read_bytes() for rel, sha in api.EXTRA.items()}, []
    real = api.pins

    def pins(*a):
        want, client, *rest = real(*a)
        return want, dict(client, download=lambda sha, token: asked.append(sha) or remote[sha]), *rest
    monkeypatch.setattr(api, "pins", pins)
    api.install(tmp_path, "mock")
    api.install(tmp_path, "mock")
    dest = tmp_path / "n3f-source"
    assert sorted(asked) == sorted(remote) and not list(tmp_path.glob(".source-install-*"))
    for f in ("run.sh", "docker/stage2_n3f_source.sh"):
        subprocess.run(["bash", "-n", dest / f], check=True)
    subprocess.run(["python3", "-IB", dest / "verify.py", "--verify"], check=True)
    launcher = dest / "docker/stage2_n3f_source.sh"                      # run.sh hands its mode to the launcher
    saved = launcher.read_bytes()
    (dest / "verify.py").write_text("")
    launcher.write_text('echo "GOT $# $1 $SEEDS $VERSIONS"\n')
    for mode in ("check", "train", "report", "run"):
        out = subprocess.run(["bash", dest / "run.sh", mode], check=True, capture_output=True, text=True).stdout
        assert f"GOT 1 {mode} 1 gcb,swapped,none" in out
    launcher.write_bytes(saved)
    (dest / "verify.py").write_bytes((ROOT / "docker/n3f_source_api.py").read_bytes())
    api.verify(dest)
    (dest / "semgraph/stage2/n3f_source.py").write_text("# changed")
    with pytest.raises(SystemExit, match="changed file"):
        api.verify(dest)
