"""Production guards for study identity, review, timing and coverage."""
import csv

import pytest

from semgraph.stage2 import features, n3_auto
from semgraph.stage2.n3v2 import gate, report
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
    run, args = world(tmp_path, monkeypatch)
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
    run, args = world(tmp_path, monkeypatch)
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


def test_full_coverage_and_partial_static(tmp_path, monkeypatch):
    pytest.importorskip("dgl")
    run, args = world(tmp_path, monkeypatch)
    run.step_inventory(args)
    run.step_bench(args)
    assert all(run.read(args.root / "bench.json")["full_coverage"].values())
    run.step_round1(args)
    fill_sheet(args)
    gates = run.read(args.root / "gate.json")
    # Retain only one static control to exercise the B fallback in other categories.
    for i, c in enumerate(run.CATS):
        gates[c]["keep"] = list(gates[c]["llm"]) + (list(gates[c]["static"]) if i == 0 else [])
    run.write(args.root / "gate.json", gates)
    run.step_review(args)
    monkeypatch.setattr(run, "Backend", lambda *a: pytest.fail("teacher restarted"))
    run.step_select(args)
    run.step_round2(args)
    run.step_targets(args)
    view, letters, _ = run.run_view(args)
    assert "R" in letters
    monkeypatch.setattr(report, "DRAWS", 4)
    run.step_fits(args)
    for c in run.CATS:
        assert run.verified(view, c, "file", "L")["identical_to"] == "G"
    assert run.verified(view, run.CATS[-1], "line", "R")["identical_to"] == "B"
    assert "identical_to" not in run.verified(view, run.CATS[0], "line", "R")
    assert run.read(view / "report.json")["decisions"]["file"]["selection_value"] is None
    path = args.root / "targets" / run.CATS[0] / "G.json"
    run.write(path, [])
    with pytest.raises(ValueError, match="changed G targets"):
        run.step_report(args)
