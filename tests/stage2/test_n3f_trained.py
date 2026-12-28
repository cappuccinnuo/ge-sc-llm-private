"""Light training of the reader, its held-out answers, both decision rules and the whole study on a tiny Qwen2."""
import json

import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("dgl")

from semgraph.stage2 import n3f_context as X  # noqa: E402
from semgraph.stage2 import n3f_locate as L  # noqa: E402
from semgraph.stage2 import n3f_qwen as W  # noqa: E402
from semgraph.stage2 import n3f_trained as T  # noqa: E402
from semgraph.stage2.n3f import graph as G  # noqa: E402
from semgraph.stage2.n3f import inputs as I  # noqa: E402
from semgraph.stage2.n3f import reader as RD  # noqa: E402
from semgraph.stage2.n3f import scoring as S  # noqa: E402
from tests.stage2.test_n3f import CATEGORY, folds_of, setup, short, tiny  # noqa: E402,F401
from tests.stage2.test_n3f_context import save_confirmation, study  # noqa: E402,F401
from tests.stage2.test_n3f_locate import no_mocked_folds_left_behind  # noqa: E402,F401


def quiet(_):
    pass


@pytest.fixture
def functions(study, tiny, monkeypatch):  # noqa: F811
    monkeypatch.setattr(W, "offline_snapshot", lambda args, base: tiny)
    study.args.locate, study.args.out = study.args.root / "locate" / "main", study.args.root / "trained" / "main"
    return W.Functions(study.args, quiet)


def test_no_reader_trains_on_a_contract_it_answers_for(functions):
    assert len(W.SINGLE) == 5 and len(W.PAIRS) == 10
    p = functions.part[CATEGORY]
    for k in S.KF:
        for j in S.KF:
            held = W.held_for(j, k)
            assert {j, k} == set(held)
            used = {x for pool in functions.pools(held)[CATEGORY] for x, _ in pool}
            out = {key for key, f in zip(p["key"], p["fold"]) if f in held}
            asked = functions.asked(held)
            assert used and not used & out and out <= asked.keys()          # keys are unique in this store


def test_files_are_told_apart_by_origin(functions):
    p = functions.part[CATEGORY]
    before = {x for pool in functions.pools((0,))[CATEGORY] for x, _ in pool}
    o = next(o for o, k in zip(p["origin"], p["fold"]) if k == 1)
    functions.folds[o] = 0                                                  # the same file, held out in another type
    after = {x for pool in functions.pools((0,))[CATEGORY] for x, _ in pool}
    mine = {key for key, g in zip(p["key"], p["origin"]) if g == o}
    assert before - after == mine & before and mine & before


def test_real_folds_hold_the_same_source_files_for_every_type():
    folds, names = {}, {}
    for c in I.CATEGORIES:
        rows, parts = S.population(c, "contract")
        for k, part in enumerate(parts):
            for f in part:
                folds.setdefault(rows[f]["origin"], set()).add(k)
                names.setdefault(f, set()).add(k)
    assert all(len(v) == 1 for v in folds.values())
    clash = [f for f, v in names.items() if len(v) > 1]
    assert len(clash) == 50 and all(f.startswith("buggy_") for f in clash)     # other files under one name


def test_pools_labels_and_draws(functions):
    p = functions.part[CATEGORY]
    guilty, near, clean = functions.pools((0,))[CATEGORY]
    state = {}
    for key, y, bad, k in zip(p["key"], p["label"], p["vulnerable"], p["fold"]):
        if k and y >= 0:
            state[key] = (y, bad)
    assert {k for k, _ in guilty} == {k for k, (y, _) in state.items() if y} and all(t == 1 for _, t in guilty)
    assert {k for k, _ in near} == {k for k, (y, bad) in state.items() if not y and bad}
    assert {k for k, _ in clean} == {k for k, (y, bad) in state.items() if not bad}
    rows = W.epoch_examples({CATEGORY: (guilty, near, clean)}, np.random.default_rng(0))
    assert len(rows) == len({r[1] for r in rows}) == 3 * len(guilty) and sum(t > 0 for *_, t in rows) == len(guilty)
    other = W.epoch_examples({CATEGORY: (guilty, near, clean)}, np.random.default_rng(1))
    assert rows != other
    few = W.epoch_examples({"x": ([("g", 1.), ("h", 1.)], [("n", 0.)], [("c", 0.), ("d", 0.), ("e", 0.)])}, np.random.default_rng(0))
    assert sorted(k for _, k, _ in few) == ["c", "d", "e", "g", "h", "n"]   # one pool fills up for the other
    # The same text guilty in one contract and safe in another gets the mean.
    a, b = (next(i for i, k in enumerate(p["key"]) if k == x[0][0]) for x in (guilty, clean))
    p["key"][b] = p["key"][a]
    assert dict(functions.pools((0,))[CATEGORY][0])[p["key"][a]] == .5


@pytest.fixture
def reader(tiny):  # noqa: F811
    return W.Reader(RD.LLM(tiny, batch_tokens=4000))


def test_untrained_reader_is_the_frozen_one(study, functions, reader):  # noqa: F811
    base = X.base_cache(study.args)
    gap = W.same_as_frozen(reader, functions, base)
    assert gap["questions"] > 10
    assert gap["largest_difference"] < 1e-3
    reader.words = reader.words + torch.randn_like(reader.words)            # other weights are noticed
    with pytest.raises(ValueError, match="does not reproduce"):
        W.same_as_frozen(reader, functions, base)


def test_answers_equal_one_plain_pass_and_the_loss_uses_them(functions, reader):
    keys = list(functions.jobs)[:5]
    functions.jobs[keys[1]]["text"] += "\n// longer"
    with torch.no_grad():
        for m in reader.layers.values():
            m.up.normal_(0, .3)
    cats = ("arithmetic", CATEGORY)
    got = reader.answers(functions, {k: cats for k in keys})
    want = {}
    for k in keys:
        for c in cats:
            h = reader.llm.model(torch.tensor([reader.full(functions.jobs[k], c)])).logits[0, -1]
            yes, no = (h[reader.llm.answers[w]].logsumexp(0) for w in ("Yes", "No"))
            want[k, c] = float(yes - no)
    assert got.keys() == want.keys()
    np.testing.assert_allclose([got[x] for x in want], list(want.values()), atol=1e-4)
    rows, y = [reader.full(functions.jobs[k], CATEGORY) for k in keys], [1., 0., .5, 1., 0.]
    z = torch.tensor([want[k, CATEGORY] for k in keys])
    assert float(reader.loss(rows, y)) == pytest.approx(
        float(torch.nn.functional.binary_cross_entropy_with_logits(z, torch.tensor(y), reduction="sum")), abs=1e-3)


def test_small_passes_give_the_same_gradient_and_only_the_matrices_learn(functions, reader):
    frozen = {n: p.clone() for n, p in reader.llm.model.named_parameters() if not p.requires_grad}
    assert {n.rsplit(".", 1)[1] for n, p in reader.llm.model.named_parameters() if p.requires_grad} == {"down", "up"}
    rows = [reader.full(functions.jobs[k], CATEGORY) for k in list(functions.jobs)[:6]]
    grads = []
    for micro in (10 ** 6, max(map(len, rows)) + 1):
        for p in reader.parameters():
            p.grad = None
        reader._backward(rows, [1., 0., 0., 1., 0., 0.], micro)
        grads.append([p.grad.clone() for p in reader.parameters()])
    assert any(g.abs().max() > 0 for g in grads[0])
    for a, b in zip(*grads):
        torch.testing.assert_close(a, b, atol=1e-5, rtol=1e-3)
    reader.fit(functions, functions.pools((0,)), 2)
    assert all(torch.equal(p, frozen[n]) for n, p in reader.llm.model.named_parameters() if n in frozen)


def test_training_learns_a_visible_bug_and_forgets_it_after_a_reset(functions, reader, monkeypatch):
    """Guilty functions get a character that no safe one has. Unseen contracts must be separated."""
    p = functions.part[CATEGORY]
    for k, y in zip(p["key"], p["label"]):
        if y == 1:
            functions.jobs[k]["text"] = functions.jobs[k]["text"].replace("S1", "~~~~~~~~")
    for name, value in (("EPOCHS", 40), ("RATE", 3e-2), ("STEP", 4), ("DROPOUT", 0.0)):
        monkeypatch.setattr(W, name, value)
    reader.words = reader.words * 50                                       # a random tiny model has almost no output range
    held = (0,)
    ask = functions.asked(held)
    labels = {k: y for k, y, f in zip(p["key"], p["label"], p["fold"]) if f == 0 and y >= 0}
    auc = lambda: X.Q.auc([labels[k] for k in labels], [reader.answers(functions, ask)[k, CATEGORY] for k in labels])
    before = reader.answers(functions, ask)
    audit = reader.fit(functions, functions.pools(held))
    assert audit["loss"][-1] < .5 * audit["loss"][0] and auc() > .95
    first = reader.answers(functions, ask)
    W.reset(reader.layers)
    assert reader.answers(functions, ask) == before
    reader.fit(functions, functions.pools(held))
    again = reader.answers(functions, ask)
    np.testing.assert_allclose([again[x] for x in first], list(first.values()), atol=1e-4)      # same seed, same reader


def test_half_precision_weights_train_full_precision_matrices(functions, tiny):  # noqa: F811
    """On a GPU Qwen runs in bfloat16. The matrices, the loss and the optimizer stay in float32."""
    reader = W.Reader(RD.LLM(tiny, batch_tokens=4000, dtype=torch.bfloat16))
    before = [p.clone() for p in reader.parameters()]
    audit = reader.fit(functions, functions.pools((0,)), 2)
    assert all(p.dtype == torch.float32 for p in reader.parameters()) and np.isfinite(audit["loss"]).all()
    assert any(not torch.equal(a, b) for a, b in zip(before, reader.parameters()))
    assert next(iter(reader.layers.values())).base.weight.dtype == torch.bfloat16
    ask = functions.asked((0,))
    assert len(reader.answers(functions, ask)) == sum(map(len, ask.values()))


def test_crossed_uses_the_reader_that_saw_neither_fold():
    fold = np.array([0, 1, 2, 3, 4, 2])
    out = T.crossed(fold, lambda h: np.full(6, 10 * h[0] + (h[1] if len(h) > 1 else 90)))
    assert out[2].tolist() == [2, 12, 110, 23, 24, 110] and out[0].tolist() == [90, 1, 2, 3, 4, 2]


def test_answer_block_is_scaled_on_training_contracts_only(setup):  # noqa: F811
    data = setup["data"]
    train, test = folds_of(data)[0]
    slots = data.slots["llm"]
    z = np.random.default_rng(0).normal(3, 5, (5, len(slots)))
    z[:, 4] = np.nan
    split = np.array([int(data.files[i] in train) for i in data.node_file[slots]])
    a = dict(node=slots, trained=z, fold=split)
    block = T.answer_block(data, a, "trained", 0, train)
    inside = np.isin(data.node_file[slots], [data.file_index[f] for f in train]) & np.isfinite(z[0])
    v = block[slots[inside], 0]
    assert abs(v.mean()) < 1e-5 and v.std() == pytest.approx(1, abs=1e-4)
    assert block[slots[4]].tolist() == [0, 0] and block[:, 1].sum() == len(slots) - 1
    changed = z.copy()
    changed[0, ~inside] += 100
    again = T.answer_block(data, dict(node=slots, trained=changed, fold=split), "trained", 0, train)
    np.testing.assert_array_equal(again[slots[inside]], block[slots[inside]])
    with pytest.raises(ValueError, match="answer folds"):
        T.answer_block(data, dict(a, fold=1 - split), "trained", 0, train)
    with pytest.raises(ValueError, match="other nodes"):
        T.answer_block(data, dict(node=slots[::-1], trained=z), "trained", 0, train)


def test_the_gate_rule():
    row = lambda f, c: {"DAppSCAN": {"functions": dict(probe=60, trained=60 + f), "contracts": dict(probe=60, trained=60 + c)}}
    assert T.gate_verdict(row(3, -1))["pass"] and not T.gate_verdict(row(1, -1))["pass"] and not T.gate_verdict({})["pass"]


def fake(primary, seeds, contract, line, auc=None):
    table = lambda v: {"comparisons": {f"{primary} - {b}": {"pairs": {b: {"mean": float(np.mean(d)), "by_seed": d}}}
                                       for b, d in v.items()}, "sources": {"DAppSCAN": {"auc": auc}} if auc else {}}
    return {"primary": primary, "seeds": seeds, "contract": table(contract), "line": table(line)}


def test_both_study_rules_are_fixed():
    c = lambda graph=(3, 3), readout=(1, .1), n3=(-1, -1), line=(-.5, -.5): T.confirm_verdict(
        fake("attention", (2, 3), dict(graph=list(graph), readout=list(readout), n3=list(n3)), dict(n3=list(line))))["pass"]
    assert c() and not c(graph=(3, 0)) and not c(readout=(5, -.1)) and not c(n3=(-1, -1.2)) and not c(line=(-.6, -.6))
    p = lambda a=1., b=.1, line=-.5, new=67., old=66.: T.pilot_verdict(
        fake("trained", (1,), dict(attention=[a], probe=[b]), dict(attention=[line]), dict(trained=new, attention=old)))["pass"]
    assert p() and not p(a=.9) and not p(b=0) and not p(line=-.6) and not p(new=66.)
    assert not T.pilot_verdict(fake("trained", (1,), dict(attention=[2.], probe=[2.]), dict(attention=[0.])))["pass"]


def test_study_end_to_end(study, functions, monkeypatch):  # noqa: F811
    args, log = study.args, []
    save_confirmation(study)
    args.locate.mkdir(parents=True), args.out.mkdir(parents=True)
    settings = X.R.settings_of(args)
    L._init(args, CATEGORY, "cpu", 1, None)
    for arm in ("base", "llm"):                                             # the finished line fits
        for s in (1, 2, 3):
            for k in S.KF:
                G.run_fold(L._W["data"], "line", arm, k, study.plan, "s", X.R.run_out(args), s, settings, "cpu", 64, quiet)
    X.R.write(X.R.run_out(args) / "run.json", json.dumps(dict(test=X.R.fingerprint(args), batch=args.batch, settings=settings)))
    X.R.write(X.R.run_out(args) / "report.json", json.dumps(dict(
        test=X.R.fingerprint(args), settings=settings, protocol=S.PROTOCOL, upstream=S.UPSTREAM, split=S.SPLIT,
        line=dict(folds={}, seeds=[1, 2, 3]))))
    with pytest.raises(ValueError, match="Locate pilot"):
        T.check(args, log.append)
    L.train_all(T.locate_args(args, (1,), ("attention",)), quiet)           # the finished Locate pilot
    old = {p: p.read_bytes() for p in args.locate.rglob("result.json")}
    T.check(args, log.append)

    doc = T.confirm(args, log.append)
    assert doc["seeds"] == [2, 3] and len(pairs := T.pair(doc, "contract", "readout")["by_seed"]) == 2 and all(map(np.isfinite, pairs))
    assert sum("N3F_LOCATE_FIT" in s for s in log) == 20 and all(p.read_bytes() == b for p, b in old.items())

    assert T.verify_locate(args, (2, 3), ("attention", "readout"), required=True) == 20
    with pytest.raises(ValueError, match="Run gate first"):
        T.pilot(args, log.append)
    monkeypatch.setattr(T, "gate_verdict", lambda t: {"pass": False, "gain": -1., "reasons": ["no"]})
    T.gate(args, log.append)
    with pytest.raises(ValueError, match="STOP"):
        T.pilot(args, log.append)
    monkeypatch.setattr(T, "gate_verdict", lambda t: {"pass": True, "gain": 1., "reasons": []})
    monkeypatch.setattr(W.Reader, "fit", lambda *a, **k: pytest.fail("Trained a finished reader again"))
    T.gate(args, log.append)
    assert len(list((args.out / "readers").glob("*.pt"))) == 5
    monkeypatch.setattr(T, "_single_probes", lambda *a: pytest.fail("Recomputed a finished gate"))
    assert T.gate(args, log.append, reuse=True)["decision"]["pass"]
    args.dim += 1
    with pytest.raises(ValueError, match="Run gate again"):
        T.passed_gate(args)
    args.dim -= 1
    (args.out / "scores-gate" / f"{CATEGORY}.npz").write_bytes(b"changed")
    with pytest.raises(ValueError, match="Run gate again"):
        T.passed_gate(args)


def test_pilot_end_to_end(study, functions, monkeypatch):  # noqa: F811
    args, log = study.args, []
    save_confirmation(study)
    args.locate.mkdir(parents=True), args.out.mkdir(parents=True)
    settings = X.R.settings_of(args)
    L._init(args, CATEGORY, "cpu", 1, None)
    for arm in ("base", "llm"):
        for k in S.KF:
            G.run_fold(L._W["data"], "line", arm, k, study.plan, "s", X.R.run_out(args), 1, settings, "cpu", 64, quiet)
    L.train_all(T.locate_args(args, (1,), ("attention",)), quiet)
    monkeypatch.setattr(T, "gate_verdict", lambda t: {"pass": True, "gain": 1., "reasons": []})
    T.gate(args, log.append)
    doc = T.pilot(args, log.append)
    assert sum("N3F_QWEN_ADAPTER" in s for s in log) == 15 and sum("N3F_TRAINED_FIT " in s for s in log) == 10
    assert set(doc["contract"]["comparisons"]) == {f"trained - {b}" for b in ("attention", "probe", "n3", "graph")}
    with np.load(T.answers_path(args, CATEGORY)) as z:
        a = {n: z[n] for n in z.files}
    p, base = functions.part[CATEGORY], X.base_cache(args)
    for k in S.KF:                                                          # every answer from the right reader
        for j in S.KF:
            read = W.load(args.out / "readers", functions, W.held_for(j, k), base)
            for i in np.flatnonzero(p["fold"] == j):
                assert a["trained"][k, i] == pytest.approx(read[p["key"][i], CATEGORY], abs=1e-6)
    assert not np.allclose(a["trained"], a["probe"])
    first = json.loads((T.fold_dir(args.out, "trained", 1, CATEGORY, 0) / "result.json").read_text())
    frozen = json.loads((L.fold_dir(args.locate, "attention", 1, CATEGORY, 0) / "result.json").read_text())
    assert first["audit"]["local_train_sha256"] == frozen["audit"]["local_train_sha256"]     # same start, folds and schedule
    assert first["config"]["n3f"]["head"]["compare"] is False
    # Resumes without new work, and refuses changed answers.
    log.clear()
    monkeypatch.setattr(T, "probe_answers", lambda *a: pytest.fail("Rebuilt completed answers"))
    assert T.pilot(args, log.append)["contract"] == doc["contract"]
    assert not any("ADAPTER" in s or "TRAINED_FIT " in s for s in log)
    a["trained"][0, 0] += 1
    np.savez(T.answers_path(args, CATEGORY), **a)
    with pytest.raises(ValueError, match="other settings, answers or code"):
        T.pilot_report(args, quiet)
    (args.out / "readers" / "without-0.npz").write_bytes(b"x")
    with pytest.raises(ValueError, match="Changed answers"):
        W.load(args.out / "readers", functions, (0,), base)
    functions.part[CATEGORY]["label"][:] = 0
    functions.part[CATEGORY]["label"][::4] = 1
    with pytest.raises(ValueError, match="other settings, code or data"):
        W.load(args.out / "readers", functions, (1,), base)


@pytest.mark.parametrize("bad", (["--out", "a/b"], ["--workers", "0"]))
def test_command_line_refuses(bad, tmp_path):
    base = ["check"] + [x for n in ("normalized", "original", "predictions", "root") for x in ("--" + n, str(tmp_path))]
    with pytest.raises(SystemExit):
        T.main(base + bad)


def test_launcher_passes_its_paths_and_refuses_an_unknown_step(tmp_path):
    import os
    import subprocess
    from pathlib import Path
    launcher, home = Path(__file__).parents[2] / "docker" / "stage2_n3f_trained.sh", tmp_path / "b2r4090"
    (home / "semgraph-stage2-n3f" / "vectors").mkdir(parents=True)
    python = home / "train" / "bin" / "python"
    python.parent.mkdir(parents=True)
    python.write_text('#!/bin/bash\necho "OFFLINE=$HF_HUB_OFFLINE args=$*"\n')
    python.chmod(0o700)
    for arm, name in (("C", "files"), ("C-nofile", "nodes")):
        for c in ("access_control", "arithmetic", "denial_of_service", "front_running", "reentrancy", "time_manipulation",
                  "unchecked_low_level_calls"):
            for k in range(5):
                d = home / "semgraph-stage2-n2-original-v1/auto/fits/original" / arm / c / f"fold-{k}"
                d.mkdir(parents=True)
                for f in ("result.json", name + ".csv.gz", "inner_" + name + ".csv.gz"):
                    (d / f).write_bytes(b"demo")
    run = lambda *mode: subprocess.run(["bash", launcher, *mode], capture_output=True, text=True, timeout=60,
                                       env={"PATH": os.environ["PATH"], "B2R_HOME": str(home)})
    for mode in ("check", "bench", "confirm", "gate", "pilot", "run", "report"):
        got = run(mode)
        assert got.returncode == 0, got.stderr
        assert f"OFFLINE=1 args=-u -m semgraph.stage2.n3f_trained {mode} " in got.stdout
        assert "--run real-line-max --locate-out main --out main --batch 256" in got.stdout
    assert run("train").returncode == 2 and run().returncode == 2


def test_tuner_real_training_only_prefix(study, monkeypatch):  # noqa: F811
    import threading
    from semgraph.stage2 import n3f_trained_tune as tune, local
    monkeypatch.setattr(tune.train, "EPOCHS", 50)
    monkeypatch.setattr(tune.old, "_worker", {"barrier": threading.Barrier(1)})
    actual = local.cross_fit
    seen = []

    def fit(data, x, files, dev, *, training_only):
        assert training_only and set(files) == set(study.plan[0][0])
        seen.append(True)
        return actual(data, x, files, dev, training_only=training_only)

    monkeypatch.setattr(local, "cross_fit", fit)
    before = set(study.args.root.rglob("*"))
    trial = tune._probe(study.args, CATEGORY, "cpu", 1)
    assert seen == [True] and trial["start"] < trial["warm"] < trial["end"]
    assert set(study.args.root.rglob("*")) == before
