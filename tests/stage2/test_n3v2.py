"""N3 v2: no model downloads, no real teacher, CPU only."""
import csv
import hashlib
import itertools
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from semgraph.stage2 import data, features, metrics, n1 as N1
from semgraph.stage2 import edges as R
from semgraph.stage2.n3v2 import ehlr, gate, inventory, properties as P, select, targets as T, teacher
from tests.stage2 import synthetic


# --------------------------------------------------------------------------- unit tests

def brute_delta(scores, labels, i, j):
    order = np.lexsort((np.arange(len(scores)), -scores))
    ap0 = metrics.average_precision(labels, scores)
    ri, rj = list(order).index(i), list(order).index(j)
    ranked = list(order)
    ranked[ri], ranked[rj] = ranked[rj], ranked[ri]
    new = np.empty(len(scores))
    new[ranked] = np.arange(len(scores), 0, -1)
    return abs(metrics.average_precision(labels, new) - ap0)


def test_delta_ap_matches_recomputed_swaps_for_every_pair():
    rng = np.random.default_rng(0)
    for _ in range(20):
        n = int(rng.integers(4, 14))
        labels = (rng.random(n) < 0.35).astype(int)
        if not 0 < labels.sum() < n:
            continue
        scores = rng.normal(size=n)
        ii, jj, w = ehlr.delta_ap(scores, labels)
        assert len(w) == labels.sum() * (n - labels.sum())
        for i, j, v in zip(ii, jj, w):
            assert labels[i] == 1 and labels[j] == 0
            assert v == pytest.approx(brute_delta(scores, labels, i, j), abs=1e-9)


def make_request(questions, related=True):
    return {"request": "r1", "category": "arithmetic", "file": "a.sol", "header": "function f()", "chars": 100,
            "source": "{\n    /*L1*/ x = y + z;\n    /*L2*/ require(x>y);\n}",
            "statements": [{"id": "L1", "node": 1, "text": "x = y + z"}, {"id": "L2", "node": 2, "text": "require(x>y)"}],
            "related": [{"id": "X1", "node": 9, "text": "y = 1", "function": "g", "variable": "K.y"}] if related else [],
            "declarations": [], "questions": questions,
            "canary": {"q": f"Q{len(questions) + 1}", "prop": "c_storewrite", "node": 1, "anchor": "L1",
                       "text": "Does L1 write?", "value": 1}}


def q(n, prop, anchor="L1", kind="stmt"):
    d = {"q": f"Q{n}", "prop": prop, "kind": kind, "anchor": anchor, "text": "?", "oid": f"{prop}@1"}
    d.update({"node": 1} if kind == "stmt" else {"nodes": [1, 2], "anchor": None})
    return d


def test_parse_enforces_evidence_rules_and_canary():
    r = make_request([q(1, "ar_guard"), q(2, "ds_growth"), q(3, "ar_value", kind="func"), q(4, "ar_caller")])
    content = {"answers": [{"q": "Q1", "a": "yes", "ids": ["L1"]},          # only its own anchor: rejected
                           {"q": "Q2", "a": "yes", "ids": ["L2"]},          # no writer: rejected
                           {"q": "Q3", "a": "yes", "ids": []},              # no citation: rejected
                           {"q": "Q4", "a": "no", "ids": []},
                           {"q": "Q5", "a": "yes", "ids": ["L1"]}]}         # canary anchor
    stats = {}
    out = teacher.parse(r, {"content": json.dumps(content), "finish_reason": "stop"}, stats)
    assert [a["value"] for a in out["answers"]] == [None, None, None, 0]
    assert stats["evidence"] == 3
    assert out["canary"]["value"] == 1 and out["canary"]["expected"] == 1
    good = {"answers": [{"q": "Q1", "a": "yes", "ids": ["L2"]}, {"q": "Q2", "a": "yes", "ids": ["X1"]},
                        {"q": "Q3", "a": "yes", "ids": ["L1"]}, {"q": "Q4", "a": "unknown", "ids": []},
                        {"q": "Q5", "a": "no", "ids": []}]}
    out = teacher.parse(r, {"content": json.dumps(good), "finish_reason": "stop"})
    assert [a["value"] for a in out["answers"]] == [1, 1, 1, None]
    broken = teacher.parse(r, {"content": "not json", "finish_reason": "length"}, s := {})
    assert all(a["value"] is None for a in broken["answers"]) and s["length"] == 1 and s["unparsable"] == 1


def test_prompt_is_blind_and_schema_closed():
    r = make_request([q(1, "ar_guard")])
    text = json.dumps(teacher.prompt(r))
    for word in ("a.sol", "arithmetic", "vulnerab", "overflow attack", "DAppSCAN", "label"):
        assert word not in text
    s = teacher.schema(r)
    items = s["properties"]["answers"]
    assert items["minItems"] == items["maxItems"] == 2
    assert items["items"]["properties"]["ids"]["items"]["enum"] == ["H", "L1", "L2", "X1"]
    assert items["items"]["properties"]["a"]["enum"] == ["yes", "no"]
    params = {"max_tokens": 1}
    assert teacher.cache_key(r, "m", params) == teacher.cache_key(json.loads(json.dumps(r)), "m", params)
    assert teacher.cache_key(r, "m", params) != teacher.cache_key(r, "n", params)


def test_knapsack_half_approximation_and_budget():
    rng = np.random.default_rng(1)
    for _ in range(40):
        n = 7
        values = {f"r{i}": float(v) for i, v in enumerate(rng.random(n) * 5)}
        cost = {f"r{i}": float(c) for i, c in enumerate(rng.random(n) * 3 + 0.1)}
        budget = float(rng.random() * 6)
        pick, used, value = select.knapsack(values, cost, budget, set())
        assert used <= budget + 1e-9
        best = max((sum(values[r] for r in s) for k in range(n + 1) for s in itertools.combinations(values, k)
                    if sum(cost[r] for r in s) <= budget), default=0.0)
        assert value >= 0.5 * best - 1e-9


def test_stratified_random_respects_budget_and_exclusion():
    rows = {f"f{i}.sol": {"family": ("DAppSCAN", "LLMAV", "SolidiFI")[i % 3]} for i in range(30)}
    reqs = [{"request": f"r{i}", "file": f"f{i}.sol", "chars": 100 + 13 * i} for i in range(30)]
    cost = {r["request"]: 1.0 + (i % 4) for i, r in enumerate(reqs)}
    a, spent = select.stratified_random(reqs, cost, 20.0, rows, seed=1, exclude=["r0", "r1"])
    b, _ = select.stratified_random(reqs, cost, 20.0, rows, seed=1, exclude=["r0", "r1"])
    c, _ = select.stratified_random(reqs, cost, 20.0, rows, seed=2, exclude=["r0", "r1"])
    assert a == b and a != c and spent <= 20.0 + 1e-9 and not {"r0", "r1"} & set(a)
    assert spent == pytest.approx(sum(cost[r] for r in a))


def test_wilson_and_review(tmp_path):
    assert gate.wilson_lower(45, 102) == pytest.approx(0.3487, abs=1e-3)
    folder = tmp_path / "review"
    folder.mkdir()
    key = [{"item": i, "category": "arithmetic", "request": "r", "q": "Q1", "prop": "ar_guard"} for i in range(1, 103)]
    (folder / "g4p-key.json").write_text(json.dumps(key))
    with open(folder / "g4p-sheet.csv", "w", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=["item", "verdict"])
        w.writeheader()
        w.writerows({"item": i, "verdict": "supported" if i <= 75 else ""} for i in range(1, 103))
    assert gate.score(folder) == {"complete": False, "missing": 27}
    with open(folder / "g4p-sheet.csv", "w", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=["item", "verdict"])
        w.writeheader()
        w.writerows({"item": i, "verdict": "supported" if i <= 75 else "indeterminate"} for i in range(1, 103))
    result = gate.score(folder)
    assert result["pass"] and result["supported"] == 75


# --------------------------------------------------------------------------- synthetic B2R world

STMT = ("EXPRESSION", "IF_LOOP", "EXPRESSION", "IF", "EXPRESSION", "RETURN")
BITS = (("arith_add", "reads_state", "writes_state"), ("compare_order", "condition"),
        ("high_level_call", "transfer"), ("compare_eq", "require", "reads_state"), ("arith_sub", "env_time"),
        ("return",))


def make_store(folder, files, rows, seed):
    rng = np.random.default_rng(seed)
    folder.mkdir(parents=True, exist_ok=True)
    index = {b: i for i, (b, _) in enumerate(N1.BITS)}
    nodes, n1, n1m, src, dst, et, units, records = [], [], [], [], [], [], [], {}
    for f in files:
        positive = rows[f]["target"] == 1
        text, unit = "", len(units)
        facts = []
        for fi in range(2):
            name = ("f", "g")[fi]
            start = len(nodes)
            span = [len(text), len(text) + len(f"function {name}()")]
            text += f"function {name}()\n"
            nodes.append({"id": start, "file": f, "type": "CONTRACT_FUNCTION", "kind": "function", "label": 0,
                          "scored": 1, "lines": [10 * fi + 1], "unit": unit, "span": span, "ref": ["fn", fi],
                          "n1_source": "extract", "key": f"{f}|{fi}|fn", "group": f"{f}|F|{fi}"})
            n1.append(np.zeros(len(N1.BITS), np.uint8))
            n1m.append(np.ones(len(N1.GROUPS), np.uint8))
            for pos, (t, bits) in enumerate(zip(STMT, BITS)):
                s = f"  s{fi}_{pos} = {pos};"
                sp = [len(text), len(text) + len(s)]
                text += s + "\n"
                label = int(positive and pos in (0, 2) and rng.random() < 0.7)
                nodes.append({"id": len(nodes), "file": f, "type": t, "kind": "statement", "label": label,
                              "scored": 1, "lines": [10 * fi + pos + 2], "unit": unit, "span": sp,
                              "ref": ["stmt", fi, pos], "n1_source": "extract", "key": f"{f}|{fi}|{pos}",
                              "group": f"{f}|{t}|{10 * fi + pos + 2}"})
                v = np.zeros(len(N1.BITS), np.uint8)
                for b in bits:
                    v[index[b]] = 1
                if rng.random() < 0.5:
                    v[index["fail_checked_arith"]] = 1
                if rng.random() < 0.5:
                    v[index["fail_external"]] = 1
                v[index["return"]] |= label
                n1.append(v)
                n1m.append(np.ones(len(N1.GROUPS), np.uint8))
                if pos:
                    src.append(len(nodes) - 2), dst.append(len(nodes) - 1), et.append(0)
            facts.append({"contract": "K", "full_name": f"{name}()", "params": [],
                          "sreads": {"0": ["K.bal"], "3": ["K.bal"]}, "swrites": {"0": [["K.bal", True]]}})
        state = len(nodes)
        decl = "uint bal;"
        sp = [len(text), len(text) + len(decl)]
        text += decl + "\n"
        nodes.append({"id": state, "file": f, "type": "STATE_VAR", "kind": "state", "label": 0, "scored": 0,
                      "lines": [], "unit": unit, "span": sp, "ref": ["state", "K", "K.bal"], "n1_source": "extract",
                      "key": f"{f}|state", "group": None})
        n1.append(np.zeros(len(N1.BITS), np.uint8))
        n1m.append(np.zeros(len(N1.GROUPS), np.uint8))
        src.append(state), dst.append(state - 6), et.append(2)
        a, b = rng.integers(state - 13, state, 2)
        src.append(int(a)), dst.append(int(b)), et.append(1)
        units.append({"text": text})
        records[f] = {"facts": {"functions": facts}, "extras": {"state_variables": [
            {"contract": "K", "canonical": "K.bal", "span": [0, 5]}]}}
    attr, am = zip(*[R.encode({"var_type": {"integer"}, "write": {"whole"}} if t == 1 else None) for t in et])
    np.save(folder / "n1.npy", np.array(n1, np.uint8))
    np.save(folder / "n1_mask.npy", np.array(n1m, np.uint8))
    np.savez(folder / "edges.npz", src=np.array(src), dst=np.array(dst), type=np.array(et),
             attr=np.array(attr, np.uint8), attr_mask=np.array(am, np.uint8))
    (folder / "nodes.json").write_text(json.dumps(nodes))
    (folder / "units.jsonl").write_text("".join(json.dumps(u) + "\n" for u in units))
    labels = np.array([r["label"] for r in nodes], np.float32)
    n2 = rng.normal(size=(len(nodes), 8)).astype(np.float16)
    n2[:, 0] += labels.astype(np.float16)
    np.save(folder / "n2.npy", n2)
    np.save(folder / "n2_mask.npy", np.array([r["scored"] for r in nodes], np.uint8))
    from semgraph.stage2.n3_auto import N2_REVISION
    manifest = {"category": P.CATEGORIES[seed], "version": "stage2-store-v1", "n1": N1.VERSION, "edges": R.VERSION, "normalize": "normalize-v1",
                "graph_sha256": "synthetic", "variant": "V2s", "level": "contract",
                "edge_types": ["next", "ddep", "sread"], "n1_bits": [b for b, _ in N1.BITS],
                "n1_groups": list(N1.GROUPS),
                "n2": {"context": {"version": "n2-v1", "mode": "context", "encoder": {"revision": N2_REVISION}}}}
    (folder / "manifest.json").write_text(json.dumps(manifest))
    return records


class FakeLLM:
    """Deterministic answers that cite valid statements; a little label signal for learnability."""
    calls = 0

    def generate(self, messages, schema):
        FakeLLM.calls += 1
        items = schema["properties"]["answers"]
        qs = items["items"]["properties"]["q"]["enum"]
        ids = items["items"]["properties"]["ids"]["items"]["enum"]
        text = messages[-1]["content"]
        answers = []
        for k, name in enumerate(qs):
            h = int(hashlib.sha256((text + name).encode()).hexdigest()[:8], 16)
            yes = h % 3 != 0
            cite = [i for i in ids if i.startswith("X")][:1] + [i for i in ids if i.startswith("L")][1:3]
            item = {"q": name, "a": "yes" if yes else "no", "ids": cite[:3] if yes else []}
            if "why" in items["items"]["properties"]:
                item["why"] = "Synthetic response."
            answers.append(item)
        return {"content": json.dumps({"answers": answers}), "finish_reason": "stop",
                "usage": {"prompt_tokens": len(text) // 4, "completion_tokens": 24 * len(qs)},
                "seconds": 0.5 + 0.001 * len(text)}


def world(tmp_path, monkeypatch, pairs=15, *, approved=False):
    from mandohgt import b2r_folds
    from semgraph.stage2 import extract, train
    from semgraph.stage2.n3v2 import run
    monkeypatch.setenv("STAGE2_ENGINE", "joint-packed")
    monkeypatch.setenv("STAGE2_N3", "1")
    monkeypatch.setattr(b2r_folds, "DATA", tmp_path)
    monkeypatch.setattr(b2r_folds, "inputs", b2r_folds.inputs.__wrapped__)
    monkeypatch.setattr(b2r_folds, "category_split", b2r_folds.category_split.__wrapped__)
    work = tmp_path / "contracts"
    categories, compiled, records = {}, {}, {}
    for c in P.CATEGORIES:
        rows = synthetic.rows(pairs)
        for f, r in rows.items():
            r["origin"] = f
            if r["line_eligible"]:
                compiled.setdefault(f, {"labels": {}})["labels"][c] = [2, 4]
        categories[c] = {"contracts": list(rows.values())}
        records[c] = make_store(features.store_dir(work, "V2s", c, "contract"), sorted(rows), rows,
                                seed=P.CATEGORIES.index(c))
    data.write_json(tmp_path / "dataset_b2r_compiled.json", {"files": compiled})
    data.write_json(tmp_path / "dataset_b2r.json", {"categories": categories})
    monkeypatch.setattr(extract, "load_set", lambda w, c, level, dataset="B2R": records[c])
    monkeypatch.setattr(train, "EPOCHS", 3)
    doc = json.loads(run.PROTOCOL.read_text())
    monkeypatch.setattr(run, "protocol", lambda: doc)
    monkeypatch.setattr(gate, "MIN_CLASS", 2)
    monkeypatch.setattr(gate, "REDUNDANT_AUC", 1.01)
    monkeypatch.setattr(gate, "MIN_REVIEWED", 20)

    class FakeBackend:
        def __init__(self, args):
            self.args = args

        def __enter__(self):
            self.sha, self.params = "f" * 64, teacher.parameters()
            return self

        def __exit__(self, *exc):
            return False

        def teacher(self, args):
            return teacher.Teacher(args.root / "cache" / self.sha[:16], self.sha, self.params,
                                   args.root / "ledger.jsonl", FakeLLM())

    monkeypatch.setattr(run, "Backend", FakeBackend)
    args = SimpleNamespace(work_contract=work, root=tmp_path / "n3v2", device="cpu", teacher_width=1,
                           teacher_gguf=None, teacher_sha256=None, model_cache=None)
    args.root.mkdir()
    # An approved synthetic diagnostic for tests that start at the study stage.
    monkeypatch.setattr(run, "teacher_model", lambda a: ("synthetic.gguf", "f" * 64))
    if not approved:
        return run, args
    name = "f" * 16 + "/binary"
    variant = {"requests": 120, "failures": 0, "seconds_per_request": 1.0,
               "canary": {"positive": 48, "negative": 72, "balanced_accuracy": 0.9},
               "properties": {p.id: {"asked": 20, "yes": 10, "no": 10, "usable_rate": 1.0, "yes_share": 0.5}
                              for p in P.PROPS if p.source == "llm"}, "eligible": True}
    run.write(args.root / "probe" / "report.json",
              {"identity": run.probe_identity(run.inputs(args)), "models": ["f" * 64],
               "variants": {name: variant}, "recommendation": name})
    return run, args


def fill_sheet(args, verdict="supported"):
    path = args.root / "review" / "g4p-sheet.csv"
    with open(path, newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    with open(path, "w", newline="", encoding="utf-8") as stream:
        w = csv.DictWriter(stream, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(dict(r, verdict=verdict) for r in rows)
    return len(rows)


def test_inventory_objects_are_label_free(tmp_path, monkeypatch):
    run, args = world(tmp_path, monkeypatch)
    run.step_inventory(args)
    for c in P.CATEGORIES:
        reqs, static, counts = inventory.read(run.inv_dir(args, c))
        assert reqs and counts["questions"] == sum(len(r["questions"]) for r in reqs)
        assert all(len(r["questions"]) <= inventory.MAX_Q and r["canary"] for r in reqs)
        assert {q["prop"] for r in reqs for q in r["questions"]} <= {p.id for p in P.of(c, "llm")}
        assert {s["prop"] for s in static} <= {p.id for p in P.of(c, "static")}
        # Flip every label: identical requests (selection never reads labels).
        store_dir = features.store_dir(args.work_contract, "V2s", c, "contract")
        nodes = json.loads((store_dir / "nodes.json").read_text())
        flipped = [dict(n, label=1 - n["label"]) for n in nodes]
        (store_dir / "nodes.json").write_text(json.dumps(flipped))
        from semgraph.stage2 import extract
        again, static2, _ = inventory.build(store_dir, extract.load_set(None, c, "contract"), c)
        assert [r["request"] for r in again] == [r["request"] for r in reqs] and static2 == static
        (store_dir / "nodes.json").write_text(json.dumps(nodes))


def test_end_to_end_synthetic(tmp_path, monkeypatch):
    pytest.importorskip("torch")
    pytest.importorskip("dgl")
    run, args = world(tmp_path, monkeypatch, pairs=50, approved=True)
    run.step_check(args)
    run.step_inventory(args)
    run.step_bench(args)
    bench = json.loads((args.root / "bench.json").read_text())
    assert not any(bench["full_coverage"].values())
    assert all(bench["budget_seconds"][c] == 0.25 * v for c, v in bench["inventory_seconds"].items())
    run.step_round1(args)
    with pytest.raises(ValueError, match="Run review"):
        run.step_select(args)
    assert fill_sheet(args) >= 50
    run.step_review(args)
    calls = FakeLLM.calls
    run.step_select(args)
    assert FakeLLM.calls == calls                      # selection never calls the teacher
    for c in P.CATEGORIES:
        m = json.loads((args.root / "select" / c / "manifest.json").read_text())
        fit, dev, sealed, _ = run.partition(c)
        reqs = {r["request"]: r for r in inventory.read(run.inv_dir(args, c))[0]}
        chosen = set(m["round1"]) | set(m["L"]) | set(m["G"])
        assert chosen and all(reqs[r]["file"] in set(fit) for r in chosen)
        assert not set(m["round1"]) & (set(m["L"]) | set(m["G"]))
        first = run.read(args.root / "round1" / c / "manifest.json")
        assert first["predicted_seconds"] <= 0.10 * bench["inventory_seconds"][c] + 1e-6
        assert m["budget2"] == pytest.approx(0.15 * bench["inventory_seconds"][c])
        assert not m["full_coverage"] and m["G"] and m["L"]
        assert m["spent_L"] <= m["budget2"] + 1e-6 and m["spent_G"] <= m["budget2"] + 1e-6
        scores = json.loads((args.root / "select" / c / "scores.json").read_text())
        assert scores["scores"]["file"] and scores["scores"]["line"]
    run.step_round2(args)
    run.step_targets(args)
    letters = json.loads((args.root / "targets" / "letters.json").read_text())["letters"]
    assert letters[0] == "B" and {"G", "S", "L"} <= set(letters)
    for c in P.CATEGORIES:
        meta = json.loads((args.root / "targets" / c / "targets.json").read_text())
        assert 0 < meta["moved_fraction_S"] < 1
        assert len({meta[k]["static_sha256"] for k in ("G", "S", "L")}) == 1
    run.step_fits(args)
    view = next((args.root / "runs").iterdir())
    doc = json.loads((view / "report.json").read_text())
    assert {d["a"] + d["b"] for d in doc["comparisons"]} >= {"BG", "SG", "GL"}
    assert set(doc["decisions"]) == {"file", "line", "stop_llm"}
    n = len(list(view.rglob("result.json")))
    assert n == 2 * len(P.CATEGORIES) * len(letters)
    # Resume: nothing refitted, a tampered output is refused.
    from semgraph.stage2 import train
    monkeypatch.setattr(train, "fit_and_predict", lambda *a, **k: pytest.fail("refit"))
    run.step_fits(args)
    target = next(view.rglob("files.csv.gz"))
    target.write_bytes(b"changed")
    with pytest.raises(ValueError, match="Changed result"):
        run.step_fits(args)


def test_targets_static_term_identical_across_arms(tmp_path, monkeypatch):
    torch = pytest.importorskip("torch")
    run, args = world(tmp_path, monkeypatch)
    c = P.CATEGORIES[0]
    store = run.store_of(args.work_contract, c)
    static = [{"set": "static", "prop": "ar_wrap", "kind": "stmt", "node": i, "file": store.nodes[i]["file"],
               "value": int(i % 2)} for i in range(len(store.nodes)) if store.nodes[i]["type"] == "EXPRESSION"][:40]
    llm = [{"set": "llm", "prop": "ar_value", "kind": "func", "nodes": [i + 1, i + 2], "file": store.nodes[i]["file"],
            "value": 1, "oid": f"x{i}"} for i in range(len(store.nodes)) if store.nodes[i]["type"] == "CONTRACT_FUNCTION"]
    files = store.files
    a = T.AuxTargets(store, static, files)
    b = T.AuxTargets(store, static + llm, files)
    assert a.audit["static_sha256"] == b.audit["static_sha256"]
    wa = {g["prop"]: g["w"] for g in a.groups}
    wb = {g["prop"]: g["w"] for g in b.groups}
    assert torch.equal(wa["ar_wrap"], wb["ar_wrap"])
    assert abs(float(wb["ar_value"].sum()) - 1.0) < 1e-5 and abs(float(wa["ar_wrap"].sum()) - 1.0) < 1e-5
    shuffled, moved = T.shuffle(llm, store.rows, seed=1)
    assert len(shuffled) == len(llm) and moved == 0.0             # constant values move nothing


def test_launcher_checks_branch_and_shared_modules():
    text = Path("docker/stage2_n3v2.sh").read_text()
    assert "stage2-n3v2-select25" in text and "manifest() {" in text and "flock -n 9" in text
    assert "semgraph.stage2.n3v2.run" in text
