"""Offline Step C publisher exercises. All Git traffic uses an isolated local bare repository."""
import csv
import gzip
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("publisher", ROOT / "docker/stage2_publish_file.py")
pub = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pub)
RUN = "0123456789abcdef"


def write(path, obj):
    path.write_text(json.dumps(obj, sort_keys=True))
    return pub.sha(path.read_bytes())


def fixture(base):
    home = base / "b2r4090"
    auto = home / "semgraph-stage2-file-v1/auto"
    view = auto / "reports" / RUN
    view.mkdir(parents=True)
    shutil.copyfile(ROOT / "semgraph/stage2/protocol_file.json", view / "protocol_file.json")
    cats = pub.read(view / "protocol_file.json")["data"]["categories"]
    record = dict(inputs={}, protocol_sha256=pub.PROTOCOL)
    for c in cats:
        old = home / "prior/C" / c
        old.mkdir(parents=True)
        (view / "C").mkdir(exist_ok=True)
        (view / "C" / c).symlink_to(old, target_is_directory=True)
        for a in pub.ARMS:
            for k in range(5):
                key = f"{a}/{c}/fold-{k}"
                path = view / key
                path.mkdir(parents=True)
                cfg = dict(arm=dict(name=a), category=c, fold=k, batch_files=256, seed=1, split_sha256=c)
                inv = {}
                for name, j in (("files", k), ("inner_files", (k + 1) % 5)):
                    p = path / pub.TABLES[name]
                    with gzip.open(p, "wt", newline="") as stream:
                        out = csv.writer(stream)
                        out.writerow(pub.HEADER)
                        for target in range(2):
                            out.writerow([k, f"file{j}-{target}", "sample", "LLMAV", j, target, 0.1, 1, "{}", 0])
                    inv[name] = pub.sha(p.read_bytes())
                r = dict(config=cfg, config_sha256=pub.sha(json.dumps(cfg, sort_keys=True).encode()),
                         test_files=2, inner=dict(held_out_files=2), protocol_sha256=pub.PROTOCOL,
                         prediction_sha256=inv, finished=1797665897)
                inv["result"] = write(path / "result.json", r)
                record["inputs"][key] = inv
    scores = {a: dict(ap=.7, inner_f1=.6, recall20=.5, fpr20=.2) for a in pub.ARMS}
    report = dict(cells={f"{c}/{k}": {} for c in cats for k in range(5)}, bootstrap=dict(draws=5000),
                  screen={"C-b0": {}, "C-dl": {}}, panels={"seven": {"D+L": {"metrics": scores}}})
    write(view / "report.json", report)
    write(view / "execution.json", {})
    write(view / "preflight.json", dict(archive=record["inputs"]))
    (view / "report.md").write_text("# Example")
    record["reports"] = {n: pub.sha((view / n).read_bytes()) for n in pub.REPORTS}
    h = write(view / "validation.json", record)
    write(auto / "latest.json", dict(view=RUN, validation_sha256=h))
    (base / "stage2-file.log").write_text(f"FILE_READY mode=auto\nnot for export\nFILE_DONE {view}\n")
    return view


class Publisher(unittest.TestCase):
    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            view = fixture(root)
            bare = root / "remote.git"
            subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
            for attempt in range(2):
                stage = root / f"stage{attempt}"
                timestamp = pub.collect(root, RUN, stage)
                self.assertEqual(len(list(stage.rglob("result.json"))), 140)
                self.assertEqual(len(list(stage.rglob("*.csv.gz"))), 280)
                self.assertFalse(any(p.is_symlink() for p in stage.rglob("*")))
                self.assertNotIn("not for export", (stage / "reports/stage2-file.log").read_text())
                pub.publish(stage, RUN, timestamp, str(bare))
            with self.assertRaisesRegex(ValueError, "no overwrite"):
                stage = root / "different"
                pub.collect(root, RUN, stage)
                pub.publish(stage, RUN, timestamp + 1, str(bare))
            (view / "C/access_control/fold-0/files.csv.gz").write_bytes(b"invalid")
            with self.assertRaisesRegex(ValueError, "Changed file"):
                pub.collect(root, RUN, root / "corrupt")
