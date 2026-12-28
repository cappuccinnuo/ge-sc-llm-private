"""Locate-then-Judge: candidate functions, the head, the unchanged line path and the whole study."""
import json

import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("dgl")

from semgraph.stage2 import n3f_context as X  # noqa: E402
from semgraph.stage2 import n3f_locate as L  # noqa: E402
from semgraph.stage2 import train  # noqa: E402
from semgraph.stage2.n3f import graph as G  # noqa: E402
from semgraph.stage2.n3f import inputs as I  # noqa: E402
from semgraph.stage2.n3f import scoring as S  # noqa: E402
from tests.stage2.test_n3f import CATEGORY, folds_of, setup, short, tiny  # noqa: E402,F401
from tests.stage2.test_n3f_context import save_confirmation, study  # noqa: E402,F401

SETTINGS = {"base": "original", "names": "aliased", "feature": "question@0.75", "dim": 8, "reader": "r"}


def quiet(_):
    pass


@pytest.fixture(autouse=True)
def no_mocked_folds_left_behind():
    """``study`` replaces the fold digest, and ``b2r_folds`` caches what it computes with it."""
    yield
    S.folds.inputs.cache_clear()
    S.folds.category_split.cache_clear()


@pytest.fixture
def functions(setup):  # noqa: F811
    return L.Functions(setup["data"], I.Own({}))


def test_candidates_guilt_and_moved_labels(setup, functions):  # noqa: F811
    data = setup["data"]
    assert len(functions.node) == 3 * len(data.files) and set(functions.pool.values()) == {0}
    for f in data.files:
        idx = functions.of_file[f]
        want = [bool(data.nodes[i]["label"]) and data.rows[f]["line_eligible"] for i in functions.node[idx]]
        assert functions.guilty[idx].tolist() == want                    # p0 has a target but no line labels
    files = [f for f in data.files if functions.guilty[functions.of_file[f]].any()]
    true, moved = functions.targets(data.files), functions.targets(data.files, np.random.default_rng(0))
    assert files and np.array_equal(true > 0, functions.guilty)
    assert not (moved * true).any() and moved.sum() == true.sum()        # never the guilty one, same count
    for f in files:
        assert moved[functions.of_file[f]].sum() == true[functions.of_file[f]].sum()


def test_artificial_and_imported_functions_are_not_suspects(setup):  # noqa: F811
    data = setup["data"]
    f = next(f for f in data.files if data.rows[f]["line_eligible"])
    mine = [i for i in data.members if data.nodes[i]["file"] == f]
    old = [data.nodes[i]["key"] for i in mine]
    try:
        data.nodes[mine[0]]["key"] = old[0].replace("F0(uint256)", X.ARTIFICIAL + "Variables()")
        assert L.Functions(data, I.Own({})).node.tolist().count(mine[0]) == 0
        imported = I.Own({f: {"imported": [(11, 16)]}})                  # the source lines of F1
        got = L.Functions(data, imported)
        assert got.node[got.of_file[f]].tolist() == mine[2:] and got.pool[f] == 0
        everything = I.Own({f: {"imported": [(1, 99)]}})                 # nothing of its own: next wider set
        got = L.Functions(data, everything)
        assert got.node[got.of_file[f]].tolist() == mine[1:] and got.pool[f] == 1
        for i, k in zip(mine, old):
            data.nodes[i]["key"] = k.replace("|C1|F", "|C1|" + X.ARTIFICIAL)
        got = L.Functions(data, I.Own({}))
        assert got.node[got.of_file[f]].tolist() == mine and got.pool[f] == 2
        kept, data.members = data.members, {i: m for i, m in data.members.items() if i not in mine}
        got = L.Functions(data, I.Own({}))
        assert got.pool[f] == 3 and len(got.of_file[f]) == sum(data.scored[data.by_file[f]])
        data.members = kept
    finally:
        for i, k in zip(mine, old):
            data.nodes[i]["key"] = k


def test_head_by_hand(setup, functions):  # noqa: F811
    """Attention sums to one per contract and the decision equals a plain loop over the contracts."""
    data = setup["data"]
    files = data.files[:5]
    pos = torch.tensor(np.random.default_rng(0).permutation(np.concatenate([data.by_file[f] for f in files])))
    h = torch.randn(len(pos), 16)
    b = L.Batch(functions, files, pos, functions.targets(files))
    row = {int(p): i for i, p in enumerate(pos)}
    for compare in (False, True):
        head = L.build_head(16, compare, 3).eval()
        logit, a, score = head(h, b)
        at = 0
        for n, f in enumerate(files):
            states = []
            for j in functions.of_file[f]:
                s = h[[row[i] for i in functions.statements[j]]]
                w = torch.softmax(head.statement(torch.tanh(s)).squeeze(-1), 0)
                states.append(torch.nn.functional.gelu(head.function(torch.cat([h[row[int(functions.node[j])]], w @ s]))))
            states = torch.stack(states)
            v = head.where[1](torch.relu(head.where[0](states))).squeeze(-1)
            p = torch.softmax(v, 0)
            suspect, rest = p @ states, ((1 - p) @ states) / (1 - p).sum()
            x = torch.cat([suspect, suspect - rest]) if compare else suspect
            want = head.decide[1](torch.relu(head.decide[0](x)))
            k = len(states)
            torch.testing.assert_close(a[at:at + k], p, atol=1e-5, rtol=1e-4)
            torch.testing.assert_close(score[at:at + k], v, atol=1e-5, rtol=1e-4)
            torch.testing.assert_close(logit[n:n + 1], want, atol=1e-4, rtol=1e-3)
            at += k


def test_one_function_has_no_rest_to_differ_from():
    head = L.build_head(4, True, 0).eval()
    b = type("B", (), dict(n=1, files=1, statement=torch.tensor([], dtype=torch.long), owner=None,
                           function=torch.tensor([0]), contract=torch.tensor([0])))
    f = torch.nn.functional.gelu(head.function(torch.cat([torch.ones(4), torch.zeros(4)])))
    x = torch.cat([f, torch.zeros(4)])
    torch.testing.assert_close(head(torch.ones(1, 4), b)[0], head.decide[1](torch.relu(head.decide[0](x))),
                               atol=1e-5, rtol=1e-4)


def fits(setup, functions, version, **change):  # noqa: F811
    data, (fit, test) = setup["data"], folds_of(setup["data"])[0]
    data.configure("llm", fit, 8)
    spec = G.spec_of("line", "llm")
    return data, fit, test, spec, L.fit(data, functions, version, spec, fit, test, 1, 0, "cpu", 16, quiet)


def test_line_path_is_todays_model_when_the_head_sends_nothing_back(setup, functions, monkeypatch):  # noqa: F811
    monkeypatch.setattr(L, "LAMBDA", 0.0)
    data, fit, test, spec, (logits, files, seen, local, audit) = fits(setup, functions, "judge")
    data.configure("llm", fit, 8)
    want, _, a, ref = G.fit(data, spec, fit, test, 1, "cpu", 16, quiet)
    np.testing.assert_array_equal(np.nan_to_num(logits), np.nan_to_num(want))
    np.testing.assert_array_equal(local, a)
    assert audit["local_train_sha256"] == ref["local_train_sha256"] and set(files) == set(test)


def test_limited_gradient_reaches_the_encoder_after_the_warmup(setup, functions, monkeypatch):  # noqa: F811
    monkeypatch.setattr(L, "WARMUP", 1)
    limited = fits(setup, functions, "judge")[4]
    monkeypatch.setattr(L, "WARMUP", 99)
    none = fits(setup, functions, "judge")[4]
    assert [t["encoder"] for t in limited[4]["losses"]] == [0.0, 0.1, 0.1]
    assert not np.allclose(np.nan_to_num(limited[0]), np.nan_to_num(none[0]))


def test_labels_of_test_files_do_not_matter(setup, functions):  # noqa: F811
    data, _, test, _, first = fits(setup, functions, "judge")
    guilty, label = functions.guilty.copy(), data.label.copy()
    rows = {f: dict(data.rows[f]) for f in test}
    try:
        for f in test:
            functions.guilty[functions.of_file[f]] ^= True
            data.label[data.by_file[f]] = 1 - data.label[data.by_file[f]]
            data.rows[f]["target"] = 1 - data.rows[f]["target"]
        again = fits(setup, functions, "judge")[4]
    finally:
        functions.guilty[:], data.label[:] = guilty, label
        data.rows.update(rows)
    assert again[1] == first[1] and again[2] == first[2]


def test_location_loss_finds_the_guilty_function(setup, functions, monkeypatch):  # noqa: F811
    """The LLM vector marks guilty functions. Taught attention must find them in unseen contracts."""
    monkeypatch.setattr(train, "EPOCHS", 40)
    hit = {}
    for version in ("judge", "wrong"):
        data, _, test, _, (_, files, seen, _, audit) = fits(setup, functions, version)
        good = [f for f in test if functions.guilty[functions.of_file[f]].any()]
        hit[version] = np.mean([functions.guilty[max(functions.of_file[f], key=lambda j: seen[j][0])] for f in good])
        assert audit["located_files"] > 0 and all(abs(sum(seen[j][0] for j in functions.of_file[f]) - 1) < 1e-4 for f in test)
    assert hit["judge"] == 1 and hit["wrong"] < .5


def test_fold_resumes_and_refuses_changes(setup, functions, tmp_path, monkeypatch):  # noqa: F811
    data = setup["data"]
    run = lambda version="judge", settings=SETTINGS: L.run_fold(
        data, functions, version, 0, folds_of(data), "s", tmp_path, 1, settings, "cpu", 16, quiet)
    first = run()
    folder = L.fold_dir(tmp_path, "judge", 1, CATEGORY, 0)
    rows = S.read_rows(folder / "functions.csv.gz")
    assert len(rows) == 3 * first["test_files"] and set(first["prediction_sha256"]) == {"nodes", "files", "functions"}
    monkeypatch.setattr(L, "fit", lambda *a: pytest.fail("Trained a finished fold again"))
    assert run() == json.loads((folder / "result.json").read_text())
    with pytest.raises(ValueError, match="other settings"):
        run(settings=dict(SETTINGS, dim=4))
    (folder / "files.csv.gz").write_bytes(b"x")
    with pytest.raises(ValueError, match="Changed predictions"):
        run()


def pairs(contract, wrong, line, seeds=(1,)):
    def table(**means):
        return {"comparisons": {f"judge - {b}": {"pairs": {b: {"mean": m}}, "decision": {"reasons": [] if m > 1 else ["weak"]}}
                                for b, m in means.items()}}
    return L.verdict({"contract": table(n3=contract, wrong=wrong), "line": table(n3=line)}, list(seeds))


def test_the_rule_is_fixed():
    assert pairs(.1, .1, -.5)["pass"] and pairs(.1, .1, -.5)["stage"] == "pilot"
    assert not pairs(0, .1, 1)["pass"] and not pairs(.1, -.1, 1)["pass"] and not pairs(2, 2, -.6)["pass"]
    assert not pairs(.1, 2, 0, (1, 2, 3))["pass"] and pairs(2, 2, 0, (1, 2, 3))["pass"]


def test_study_end_to_end(study, monkeypatch):  # noqa: F811
    args, log = study.args, []
    save_confirmation(study)
    args.out, args.versions = args.root / "locate" / "main", list(L.VERSIONS)
    settings = X.R.settings_of(args)
    L._init(args, CATEGORY, "cpu", 1, None)                              # the finished line fits
    for arm in ("base", "llm"):
        for s in args.seeds:
            for k in S.KF:
                G.run_fold(L._W["data"], "line", arm, k, study.plan, "s", X.R.run_out(args), s, settings, "cpu", 64, quiet)
    X.R.write(X.R.run_out(args) / "run.json", json.dumps(dict(test=X.R.fingerprint(args), batch=args.batch, settings=settings)))
    X.R.write(X.R.run_out(args) / "report.json", json.dumps(dict(
        test=X.R.fingerprint(args), settings=settings, protocol=S.PROTOCOL, upstream=S.UPSTREAM, split=S.SPLIT,
        line=dict(folds={}, seeds=args.seeds))))
    total = L.check(args, log.append)
    assert total["files_with_guilty"] == total["vulnerable"] - 1 and total["fallback"] == 0
    for seeds in ([1], [1, 2, 3]):
        args.seeds = seeds
        L.train_all(args, log.append)
        doc = L.report(args, log.append)
        assert doc["decision"]["stage"] == ("pilot" if seeds == [1] else "final")
    assert sum("N3F_LOCATE_FIT" in s for s in log) == 5 * 5 * 3          # seed 1 is not fitted twice
    arms = ["graph", "n3"] + list(L.VERSIONS)
    for task in ("contract", "line"):
        mean = doc[task]["comparisons"]["judge - n3"]["summary"]["mean"]
        assert list(sorted(mean)) == sorted(arms)
        assert doc[task]["comparisons"]["judge - n3"]["pairs"]["n3"]["mean"] == pytest.approx(
            mean["judge"]["buggy_upstream"] - mean["n3"]["buggy_upstream"])
    with np.load(args.out / "scores" / f"{CATEGORY}.npz") as z:
        assert set(z["contract_arms"]) == set(z["line_arms"]) == {f"{a}/{s}" for a in arms for s in (1, 2, 3)}
        names = z["contract_arms"].tolist()
        saved = {f: z["contract_scores"][i, names.index("judge/2")] for i, f in enumerate(z["contract_file"].tolist())}
    for k in S.KF:
        for r in S.read_rows(L.fold_dir(args.out, "judge", 2, CATEGORY, k) / "files.csv.gz"):
            assert saved[r["file"]] == pytest.approx(float(r["logit"]))
    text = (args.out / "report-seeds-1-2-3.md").read_text()
    assert "Locate + Judge against" in text and "highest score" in text
    path = L.fold_dir(args.out, "wrong", 3, CATEGORY, 4) / "nodes.csv.gz"
    path.write_bytes(b"x")
    with pytest.raises(ValueError, match="Changed predictions"):
        L.report(args, quiet)


@pytest.mark.parametrize("bad", (["--seeds", "2"], ["--versions", "judge,judge"], ["--versions", "x"], ["--out", "a/b"]))
def test_command_line_refuses(bad, tmp_path):
    base = ["check"] + [x for n in ("normalized", "original", "predictions", "root") for x in ("--" + n, str(tmp_path))]
    with pytest.raises(SystemExit):
        L.main(base + bad)
