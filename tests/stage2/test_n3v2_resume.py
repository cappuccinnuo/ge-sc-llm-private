"""Production guards for study identity, review, timing and coverage."""
import csv

import pytest

from semgraph.stage2 import features, n3_auto
from semgraph.stage2.n3v2 import gate, report, select, teacher
from tests.stage2.test_n3v2 import FakeLLM, fill_sheet, world


def test_study_guard(tmp_path, monkeypatch):
    run, args = world(tmp_path, monkeypatch)
    run.step_inventory(args)
    run.check_plan(args)
    category = run.CATS[0]
    store = features.store_dir(args.work_contract, "V2s", category, "contract")
    m = run.read(store / "manifest.json")
    m["n2"]["context"]["encoder"]["revision"] = "other"
    run.write(store / "manifest.json", m)
    with pytest.raises(ValueError, match="contextual N2"):
        run.step_check(args)
    m["n2"]["context"]["encoder"]["revision"] = n3_auto.N2_REVISION
    m["normalize"] = "original"
    run.write(store / "manifest.json", m)
    with pytest.raises(ValueError, match="normalized V2s"):
        run.step_inventory(args)


def test_budget_and_cold_benchmark(tmp_path, monkeypatch):
    run, args = world(tmp_path, monkeypatch, approved=True)
    run.step_inventory(args)
    (args.root / "ledger.jsonl").write_text('{"policy": "bench", "seconds": 1e20}\n')
    run.step_bench(args)
    doc = run.read(args.root / "bench.json")
    assert doc["width"] == 1 and 0 < doc["concurrency"] <= 1
    assert doc["measured"] <= doc["requests"] and 0 < doc["busy"] < 1000
    count = FakeLLM.calls
    run.step_bench(args)
    assert FakeLLM.calls == count and not hasattr(args, "teacher_samples")
    run.write(args.root / "teacher_time.json", {"seconds": 14400})
    with pytest.raises(ValueError, match="time budget"):
        run.step_round1(args)
    assert FakeLLM.calls == count


def test_review_resume_and_changed_verdict(tmp_path, monkeypatch):
    run, args = world(tmp_path, monkeypatch, pairs=30, approved=True)
    run.step_inventory(args)
    run.step_bench(args)
    run.step_round1(args)
    assert fill_sheet(args) >= 50
    run.step_review(args)
    calls = FakeLLM.calls
    run.step_round1(args)
    assert FakeLLM.calls == calls and run.reviewed(args)["pass"]
    fill_sheet(args, "contradicted")
    with pytest.raises(ValueError, match="inputs changed"):
        run.reviewed(args)
    with pytest.raises(ValueError, match="did not pass"):
        run.step_review(args)
    path = args.root / "review" / "g4p-sheet.csv"
    with path.open(newline="") as stream:
        rows = list(csv.reader(stream))
    with path.open("a", newline="") as stream:
        csv.writer(stream).writerow(rows[1])
    with pytest.raises(ValueError, match="items differ"):
        gate.score(path.parent)


def test_selective_and_partial_static(tmp_path, monkeypatch):
    pytest.importorskip("dgl")
    run, args = world(tmp_path, monkeypatch, pairs=30, approved=True)
    run.step_inventory(args)
    run.step_bench(args)
    assert not any(run.read(args.root / "bench.json")["full_coverage"].values())
    run.step_round1(args)
    fill_sheet(args)
    gates = run.read(args.root / "gate.json")
    # Retain only one static control to exercise the B fallback in other categories.
    for i, c in enumerate(run.CATS):
        gates[c]["keep"] = list(gates[c]["llm"]) + (list(gates[c]["static"]) if i == 0 else [])
    run.write(args.root / "gate.json", gates)
    run.step_review(args)
    run.step_select(args)
    run.step_round2(args)
    monkeypatch.setattr(run, "Backend", lambda *a: pytest.fail("teacher restarted"))
    run.step_round2(args)
    run.step_targets(args)
    view, letters, _ = run.run_view(args)
    assert "R" in letters
    monkeypatch.setattr(report, "DRAWS", 4)
    run.step_fits(args)
    for c in run.CATS:
        assert "identical_to" not in run.verified(view, c, "file", "L")
    assert run.verified(view, run.CATS[-1], "line", "R")["identical_to"] == "B"
    assert "identical_to" not in run.verified(view, run.CATS[0], "line", "R")
    assert run.read(view / "report.json")["decisions"]["file"]["selection_value"] is not None
    path = args.root / "targets" / run.CATS[0] / "G.json"
    run.write(path, [])
    with pytest.raises(ValueError, match="changed G targets"):
        run.step_report(args)


def test_all_category_orders_and_wall_cap():
    from itertools import permutations
    # Approximate serial seconds from the original PRO 6000 benchmark.
    pools = {"arithmetic": 39703., "denial_of_service": 10520., "front_running": 4188.}
    for remaining in (14400 - 282.6, 100., 1e7):
        ref, scale = select.budgets(pools, 5.59, remaining, .25)
        assert 0 < scale <= 1
        if remaining >= 14000:
            assert ref == {c: t * .25 for c, t in pools.items()}
        for order in permutations(pools):
            amounts, ratio = select.budgets({c: pools[c] for c in order}, 5.59, remaining, .25)
            assert (amounts, ratio) == (ref, scale)
            assert (2 - select.RHO1) * sum(amounts.values()) / 5.59 <= remaining + 1e-6
            assert all(amounts[c] <= pools[c] * .25 for c in pools)


def test_reject_legacy_bench_before_acquisition(tmp_path, monkeypatch):
    run, args = world(tmp_path, monkeypatch, approved=True)
    run.step_inventory(args)
    run.step_bench(args)
    bench = run.read(args.root / "bench.json")
    calls = FakeLLM.calls
    bench["full_coverage"][run.CATS[0]] = True
    run.write(args.root / "bench.json", bench)
    with pytest.raises(ValueError, match="full-coverage"):
        run.step_round1(args)
    bench["full_coverage"][run.CATS[0]] = False
    bench["budget_seconds"][run.CATS[0]] *= 4
    run.write(args.root / "bench.json", bench)
    with pytest.raises(ValueError, match="Changed selective budget"):
        run.step_bench(args)
    assert FakeLLM.calls == calls


def test_predecessor_is_read_only_and_cannot_change_sampling(tmp_path, monkeypatch):
    run, args = world(tmp_path, monkeypatch, pairs=30, approved=True)
    args.reuse_from = old = tmp_path / "old"
    run.write(old / "plan.json", {"protocol": run.PREVIOUS_PROTOCOL_SHA256, "inputs": run.inputs(args)})
    run.write(old / "teacher_time.json", {"seconds": 375.25})
    run.write(old / "bench.json", {"full_coverage": dict.fromkeys(run.CATS, True)})
    run.write(old / "gate.json", {"bad": 1})
    run.write(old / "review" / "review.json", {"pass": True})
    run.write(old / "round1" / run.CATS[0] / "manifest.json", {"requests": ["stale"]})
    old_teacher = teacher.Teacher(old / "cache" / ("f" * 16), "f" * 64, teacher.parameters(),
                                  old / "ledger.jsonl", FakeLLM())
    run.step_inventory(args)
    assert run.elapsed(args) == 375.25
    run.step_bench(args)
    assert run.elapsed(args) >= 375.25
    assert not (args.root / "review").exists()
    info = run.selection_bench(args)
    cache = run.offline_teacher(args)
    expected = {}
    for c in run.CATS:
        reqs = run.requests_in(args, c, run.partition(c)[0])[0]
        expected[c] = select.stratified_random(reqs, run.costs(args, c, reqs),
                                               .4 * info["budget_seconds"][c], run.data.b2r_rows(c), 1)[0]
        old_teacher.buy(reqs, "shared", 1, log=lambda *_: None)
    before = {p: run.sha_file(p) for p in old.rglob("*") if p.is_file()}
    keys = set(cache.cache.glob("*.json"))
    monkeypatch.setattr(run, "Backend", lambda *a: pytest.fail("fully cached round loaded teacher"))
    run.step_round1(args)
    for c in run.CATS:
        manifest = run.read(args.root / "round1" / c / "manifest.json")
        assert manifest["requests"] == expected[c]
        reqs = run.requests_in(args, c, run.partition(c)[0])[0]
        keys.update(cache.path(r) for r in reqs if r["request"] in expected[c])
    assert keys == set(cache.cache.glob("*.json"))
    assert {p: run.sha_file(p) for p in old.rglob("*") if p.is_file()} == before
    assert "bad" not in run.read(args.root / "gate.json")
    assert not (args.root / "review" / "review.json").exists()
    assert run.reuse_selected(args, cache, [dict(reqs[0], header="new header")]) == 0
    other = teacher.Teacher(args.root / "other", "f" * 64, dict(teacher.parameters(), n_batch=111),
                            args.root / "other.jsonl")
    assert run.reuse_selected(args, other, reqs) == 0


def test_refuse_stale_or_over_budget_round2(tmp_path, monkeypatch):
    run, args = world(tmp_path, monkeypatch, pairs=30, approved=True)
    run.step_inventory(args)
    run.step_bench(args)
    run.step_round1(args)
    c = run.CATS[0]
    first = run.read(args.root / "round1" / c / "manifest.json")["requests"]
    path = args.root / "select" / c / "manifest.json"
    run.write(path, {"full_coverage": True, "round1": first, "G": [], "L": []})
    with pytest.raises(ValueError, match="incompatible selection"):
        run.selection_manifest(args, c)
    limit = (1 - select.RHO1) * run.selection_bench(args)["budget_seconds"][c]
    rest = [r["request"] for r in run.requests_in(args, c, run.partition(c)[0])[0]
            if r["request"] not in first]
    run.write(path, {"full_coverage": False, "round1": first, "G": rest, "L": [], "budget2": limit})
    with pytest.raises(ValueError, match="invalid round-2"):
        run.selection_manifest(args, c)
