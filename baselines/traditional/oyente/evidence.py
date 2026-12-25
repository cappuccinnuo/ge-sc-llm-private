"""Pin archived evidence to benchmark identities. No Solidity or EVM execution."""
import gzip
import json
from collections import defaultdict
from hashlib import sha1, sha256
from pathlib import Path

from baselines.common.datasets import ROOT, load_dataset
from baselines.common.inputs import Benchmark, DEFAULT_PROTOCOL, SEED
from baselines.traditional.shared import mando2022
from . import projection

HERE = Path(__file__).resolve().parent
INDEX = HERE / "observations.json"
GEOMETRY = HERE / "spans.json.gz"
INDEX_SHA256 = "80ecffcf8dd4a41d64d5edc346eef562bfa7173c77804b04a6455f54fcd01519"
A_SPLIT = "ca1a38d47efc1451978a10b9dd0b59086d2ae3097687d543749e94780428e8f2"


def git_id(raw):
    return sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"archive hash mismatch for {path.name}")
    return raw


def read_index():
    return json.loads(checked(INDEX, INDEX_SHA256))


def default_a(index):
    """Use the saved assignment on a standard-library-only checkout.

    Benchmark checks every split against the common table, including the
    global hash of all origins, folds and input manifests.
    """
    data = load_dataset("A")
    ids = index["folds"]
    if len(ids) != len(data.origins) or set(ids) != set("01234"):
        raise ValueError("invalid registered fold inventory")
    folds = [[name for name, k in zip(data.origins, ids) if int(k) == i] for i in range(5)]
    data.assignment = dict(dataset="A", protocol=DEFAULT_PROTOCOL, unit="origin",
                           seed=SEED, inputs=data.hashes, folds=folds)
    bench = Benchmark(data)
    if bench.global_sha256 != A_SPLIT:
        raise ValueError("unexpected global split for A")
    return bench


def graph_spans(mirror):
    """Rebuild file-local spans from the seven original verified graph objects."""
    ref = json.loads(mando2022.ARCHIVE.read_bytes())
    by_file = defaultdict(list)
    for cat, meta in ref["cats"].items():
        path = mirror / "ge-sc/experiments/ge-sc-data/source_code" / cat / "buggy_curated"
        raw = (path / "cfg_cg_compressed_graphs.gpickle").read_bytes()
        if git_id(raw) != meta["graph"]:
            raise ValueError(f"unexpected graph for {cat}")
        for node in mando2022.graph_nodes(raw):
            lines = node["node_source_code_lines"]
            if not lines or lines != list(range(lines[0], lines[-1] + 1)):
                raise ValueError("non-contiguous archived span")
            key = cat + "/" + Path(node["source_file"]).name
            by_file[key].append([lines[0], lines[-1]])
    return dict(by_file)


def source_inventory(bench, index):
    """Verify all copies, including those without eligible archival evidence."""
    output = {}
    ids = index["graph_inputs"]
    for category, group in bench.data.sources.items():
        for name, src in group.items():
            raw = (ROOT / src.path).read_bytes()
            if sha256(raw).hexdigest() != src.sha256:
                raise ValueError("source SHA-256 mismatch")
            key = category + "/" + name
            if key in ids and git_id(raw) != ids[key]:
                raise ValueError("wrong graph source")
            row = index["records"].get(src.sha256)
            if row is not None:
                original = raw.replace(b"\n", b"\r\n") if row["eol"] == "crlf" else raw
                if row["name"] != name or git_id(original) != row["source_blob"]:
                    raise ValueError("wrong archived source identity")
                projection.validate(row, len(raw.splitlines()))
            output[category, name] = len(raw.splitlines())
    if set(ids) != {cat + "/" + name for (cat, name), label in bench.data.labels.items() if label.lines}:
        raise ValueError("wrong graph source population")
    return output


def geometry(index, lengths):
    spans = json.loads(gzip.decompress(checked(GEOMETRY, index["geometry_sha256"])))
    if spans.keys() != index["graph_inputs"].keys():
        raise ValueError("incomplete graph population")
    result = {}
    for file, rows in spans.items():
        key = tuple(file.split("/", 1))
        # Original graphs may include the virtual line after the last newline.
        if not rows or any(not 1 <= start <= end <= lengths[key] + 1 for start, end in rows):
            raise ValueError("invalid archived coordinates")
        result[key] = tuple(map(tuple, rows))
    return result
