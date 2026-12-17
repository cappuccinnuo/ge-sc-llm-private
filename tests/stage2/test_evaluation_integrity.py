"""CPU regression checks for the Stage 2 training partitions and reports."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from semgraph.stage2 import data, edges, features, metrics, train
from semgraph.stage2.teacher import audit, targets
from tests.stage2 import synthetic


def param_store(positions):
    files = list("abc")
    values, masks = zip(*(edges.encode({"arg_pos": p}) for p in positions))
    arrays = {"edges": {"attr": np.asarray(values), "attr_mask": np.asarray(masks),
                        "src": np.arange(3), "dst": np.arange(3), "type": np.zeros(3, dtype=int)}}
    return SimpleNamespace(files=files, file_index={f: i for i, f in enumerate(files)}, node_file=np.arange(3),
                           edge_types=["param"], manifest={"edges": edges.VERSION}, arrays=arrays, shuffle_r=False)


class EvaluationIntegrity(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        metrics.clear_cache()
        self.addCleanup(metrics.clear_cache)

    def test_admission_ignores_held_out_values_and_availability(self):
        for held in ({"0"}, {"1"}, set()):
            store = param_store([{"0"}, {"0"}, held])
            out = data.CategoryData.edge_attributes(store, ["a", "b"])
            self.assertEqual(store.admission["param"], [])
            self.assertFalse(out.any())
            if held != {"0"}:
                data.CategoryData.edge_attributes(store, store.files)
                self.assertEqual(store.admission["param"], ["arg_pos"])
        store = param_store([{"0"}, set(), {"1"}])
        out = data.CategoryData.edge_attributes(store, ["a", "b"])
        self.assertEqual(out[:, edges.WIDTH + edges.FIELD_INDEX["arg_pos"]].tolist(), [1, 0, 1])
        self.assertEqual(out[2, edges.OFFSET["arg_pos"] + 1], 1)
        store.manifest["edges"] = "old"
        with self.assertRaisesRegex(ValueError, "schema mismatch"):
            data.CategoryData.edge_attributes(store, ["a", "b"])

    def test_alignment_requires_all_line_files(self):
        def view(files):
            return SimpleNamespace(files=files, by_file={f: [0] for f in files},
                                   nodes=[dict(key="s", label=1)], scored=[True])
        self.assertFalse(data.align(view("a"), view("b"))["pass"])
        self.assertFalse(data.align(view("ab"), view("a"))["pass"])
        self.assertTrue(data.align(view("a"), view("ab"))["pass"])

    def test_partial_folds_rejected_before_reporting(self):
        path = self.root / "P0" / "toy" / "fold-0"
        path.mkdir(parents=True)
        (path / "result.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "Incomplete five-fold"):
            metrics.report(self.root, ["P0"], ["toy"], bootstrap=0)

    def test_file_only_arm(self):
        rows = synthetic.rows(5)
        store = synthetic.store(self.root / "store", sorted(rows), rows)
        dataset = data.CategoryData(store, "toy", "contract", rows)

        def predictions(d, spec, training, held, *args):
            return None, {f: 2 * rows[f]["target"] - 1 for f in held}, {}

        with patch.object(train, "fit_and_predict", predictions), patch.object(train, "_stack", return_value={}):
            result = train.run_fold(dataset, train.arm_spec("A-file"), "toy", 0, synthetic.folds(dataset.files),
                                    "split", self.root, inner_threshold=True, log=lambda msg: None)
        self.assertEqual(set(result["inner"]["thresholds"]), {"file"})
        self.assertEqual(result["quick"], dict(file_f1_all_sources=1.0, test_files=2))
        folder = self.root / "A-file" / "toy" / "fold-0"
        self.assertFalse(list(folder.glob("*nodes.csv.gz")))
        report = metrics.arm_report(self.root, "A-file", "toy")
        self.assertFalse(report["nodes"])
        self.assertEqual(report["files"]["ALL"]["inner_f1"], 1.0)
        (folder / "files.csv.gz").unlink()
        with self.assertRaisesRegex(ValueError, "incomplete file predictions"):
            metrics.load(self.root, "A-file", "toy")

    def test_ifa_improves_when_it_decreases(self):
        def scores(out, arm, category):
            positive_first = (arm == "C") == (category == "better")
            rows = [dict(key=str(i), file="f", source="LLMAV", label=i, logit=i if positive_first else -i)
                    for i in (0, 1)]
            return {k: {"nodes": rows} for k in range(5)}

        with patch.object(metrics, "load", scores):
            cmp = metrics.compare(self.root, [("C", 1), ("B", -1)], ["better", "worse"], metric="ifa")
        self.assertEqual(cmp["category_means"]["better"], -1)
        self.assertEqual(cmp["improved_cells"], 5)
        self.assertEqual(cmp["worst_category"], (1, "worse"))

    def test_zero_variance(self):
        self.assertEqual(metrics.corrected_t_test([0.] * 5)["p_two_sided"], 1)
        constant = metrics.corrected_t_test([0.2] * 5)
        self.assertIsNone(constant["t"])
        self.assertIsNone(constant["p_two_sided"])
        json.dumps(constant, allow_nan=False)


class TeacherIntegrity(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.folder = targets.C.teacher_dir(self.root, "V2s", "toy")
        self.folder.mkdir(parents=True)
        request = dict(request="q", file="a", statements=[dict(id="s", node=0)], related=[], declarations=[])
        (self.folder / "requests.jsonl").write_text(json.dumps(request) + "\n")

    def record(self, producer, operand, extra=False):
        fields = {"role": dict(value="amount", evidence=["s"])}
        if extra:
            fields["purpose"] = dict(value="increment", evidence=["s"])
        row = dict(request="q", use=["s", operand], record=dict(anchor="s", operand=operand, fields=fields))
        targets.write_records(self.folder, producer, [row])

    def test_intersection_requires_the_same_use(self):
        store = ({"graph_sha256": "g"}, [dict(unit=1, file="a", type="t")], {"edges": {"src": [], "dst": []}})
        self.record("rule", "x")
        with patch.object(features, "load_store", return_value=store):
            for operand, expected in [("y", 0), ("x", 1)]:
                self.record("llm", operand)
                result = targets.build(self.root, "V2s", "toy", {"a": {"source": "LLMAV"}})
                self.assertEqual(result["intersection"]["fields"], expected)
                self.assertEqual(result["intersection"]["different_use"], 1 - expected)
                self.assertEqual(result["sizes"]["llm_intersection"], expected)
                self.assertEqual(result["sizes"]["rule_intersection"], expected)

    def test_renaming_compares_shared_fields(self):
        self.record("llm", "x", extra=True)
        self.record("llm-original", "x")
        legacy = targets.read_records(self.folder, "llm-original")
        legacy[0]["record"]["fields"]["effect"] = dict(value=targets.schema.UNKNOWN, evidence=[])
        targets.write_records(self.folder, "llm-original", legacy)
        current = targets.read_records(self.folder, "llm")
        current[0]["record"]["fields"]["effect"] = dict(value=targets.schema.UNKNOWN, evidence=[])
        targets.write_records(self.folder, "llm", current)
        result = audit.probes(self.folder, {}, [])
        self.assertEqual(result["renaming_fields"], {"role": 1})
        self.assertEqual(result["renaming_agreement"], {"role": 1.0})

    def test_probe_skips_folds_without_a_fitted_model(self):
        self.record("llm", "x")
        requests = targets.C.read(self.folder)
        requests.append(dict(requests[0], request="q2", file="b"))
        (self.folder / "requests.jsonl").write_text("".join(json.dumps(r) + "\n" for r in requests))
        records = targets.read_records(self.folder, "llm")
        targets.write_records(self.folder, "llm", records + [dict(records[0], request="q2")])
        result = audit.probes(self.folder, {"a": {"target": 1}, "b": {"target": 0}}, [(["a"], ["b"])])
        self.assertEqual(result["tag_only_unscored"], 2)
        self.assertIsNone(result["tag_only_file_auc"])

    def test_context_digest_tracks_vectors_and_index(self):
        doc = dict(audit=dict(store_graph_sha256="g", version=targets.VERSION),
                   sets={"llm_ctx": [dict(node=i, field="ctx") for i in (0, 1)]})
        (self.folder / "targets.json").write_text(json.dumps(doc))
        dataset = SimpleNamespace(category="toy", manifest={"graph_sha256": "g"})

        def digest(index, values):
            (self.folder / "ctx_index.json").write_text(json.dumps({"nodes": index}))
            np.save(self.folder / "ctx.npy", values)
            return targets.Loader({"name": "E-ctx"}, dataset, self.root).digest

        original = digest([0, 1], np.eye(2))
        self.assertNotEqual(original, digest([1, 0], np.eye(2)))
        self.assertNotEqual(original, digest([0, 1], np.ones((2, 2))))
        with self.assertRaises(ValueError):
            digest([0, 0], np.eye(2))
