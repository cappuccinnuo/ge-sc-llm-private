"""Label-free MANDO-LLM graphs on the shared benchmark's verified source view."""
import hashlib
import json
import multiprocessing
import os
import tempfile
from importlib.metadata import version
from pathlib import Path

import networkx as nx
import numpy as np

from baselines.common.inputs import digest
from .runtime.hcg.cfg import author_schema as schema, builder
from .runtime.hcg.features import tokens
from .runtime.hcg.labels.projection import label_nodes
from .runtime.hcg.sources.annotations import preprocess_with_map, project
from .runtime.mando.graphs.tree_sitter_codeviews.utils import preprocessor


# Only the original B benchmark retains statement and header recovery.
# Training, validation and held-out HCG scoring all call node_targets().
NODE_RULES = {"A": "endpoints", "B2R": "endpoints", "B": "statement"}


def graph_version():
    """Bind cache entries to the local parser, graph conversion and token encoding."""
    root = builder.RUNTIME
    parser = root / "mando/graphs/tree_sitter_codeviews"
    files = [Path(__file__), Path(tokens.__file__), Path(schema.__file__), Path(builder.__file__),
             root / "hcg/sources/annotations.py", root / "hcg/labels/projection.py",
             parser / "vendor/tree-sitter-solidity/src/parser.c", *sorted(parser.rglob("*.py"))]
    return digest({"code": [hashlib.sha256(p.read_bytes()).hexdigest() for p in files],
                   "packages": {k: version(k) for k in ("networkx", "tree-sitter", "transformers", "tokenizers")},
                   "tokenizer": tokens.TOKENIZER, "revision": tokens.REVISION, "width": tokens.WIDTH})


def _pack(graph, key, tokenizer):
    """Extract only the label-free topology, source positions and token IDs."""
    longest, truncated = tokens.add_tokens(graph, tokenizer)
    index = {n: i for i, n in enumerate(graph)}
    nodes = [[d["node_type"], d["node_source_code_lines"]] for _, d in graph.nodes(data=True)]
    edges = [[index[u], index[v], str(k), d] for u, v, k, d in graph.edges(keys=True, data=True)]
    ids = np.stack([d["token"] for _, d in graph.nodes(data=True)])
    return dict(key=key, nodes=nodes, edges=edges, max_tokens=longest, truncated_nodes=truncated), ids


def _checksum(record, ids):
    sha = hashlib.sha256(json.dumps(record, sort_keys=True, separators=(",", ":")).encode())
    sha.update(ids.tobytes())
    return sha.hexdigest()


def _store(path, record, ids, checksum):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        temp = Path(out.name)
        try:
            np.savez_compressed(out, record=json.dumps(record), ids=ids, checksum=checksum)
            out.flush()
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def _load(path, key):
    with np.load(path, allow_pickle=False) as cached:
        record, ids = json.loads(cached["record"].item()), cached["ids"]
        checksum = cached["checksum"].item()
    if (record["key"] != key or not record["nodes"] or ids.dtype != np.float32
            or ids.shape != (len(record["nodes"]), tokens.WIDTH)
            or checksum != _checksum(record, ids)):
        raise ValueError(f"incompatible or corrupt MANDO-LLM graph cache: {path}")
    return record, ids, checksum


def _coordinates(raw):
    # Match the text reader used by the vendored generator. Never silently
    # count a bare CR as a physical row when the common scorer counts LF.
    if not raw or b"\r" in raw.replace(b"\r\n", b""):
        raise ValueError("empty source or bare CR in benchmark source")
    source = raw.decode("utf-8").replace("\r\n", "\n")
    text, origins = preprocess_with_map(source)
    expected = preprocessor.remove_comments("solidity", preprocessor.remove_empty_lines(source))
    if text != expected or len(origins) != (len(text.split("\n")) if text else 0):
        raise ValueError("source map differs from the MANDO-LLM preprocessor")
    return source.count("\n") + int(not source.endswith("\n")), text.split("\n"), origins


def _physical(kind, spans, origins):
    # The authors' synthetic marker is a zero-based root row used by the
    # native label rule. It must never become a one-based source prediction.
    if kind in schema.SYNTHETIC:
        if len(spans) != 1 or len(spans[0]) != 1 or not 0 <= spans[0][0] < len(origins):
            raise ValueError(f"invalid synthetic node marker: {spans}")
        return ()
    if not spans or any(len(s) != 2 or not 1 <= s[0] <= s[1] <= len(origins) for s in spans):
        raise ValueError(f"invalid preprocessed source span: {spans}")
    return tuple(sorted({row for endpoint in schema.label_endpoints(spans) for row in origins[endpoint - 1]}))


class GraphData:
    """Contiguous NetworkX IDs, physical line projection and isolated supervision."""

    def __init__(self, bench, category, task, split, revision):
        self.graph = nx.MultiDiGraph(name="G")
        self.lines, self.failures, self.files = {}, {}, []
        self._maps, self._texts, self._nodes = {}, {}, {}
        self.metadata = dict(dataset=bench.name, category=category, task=task, graph_version=revision,
                             global_sha256=bench.global_sha256, split_sha256=digest(split),
                             tokenizer=tokens.TOKENIZER, revision=tokens.REVISION, width=tokens.WIDTH,
                             node_rule=NODE_RULES[bench.name],
                             projection="original_endpoints_excluding_synthetic", files={})

    def append(self, name, record, ids, checksum):
        """Linear-time disjoint union in the authors' node order."""
        start = len(self.graph)
        indexes = range(start, start + len(record["nodes"]))
        for i, ((kind, spans), vector) in enumerate(zip(record["nodes"], ids)):
            self.lines[start+i] = _physical(kind, spans, self._maps[name])
            self.graph.add_node(start+i, node_type=kind, node_source_code_lines=spans, source_file=name,
                                node_info_vulnerabilities=None, token=vector)
        for u, v, key, attributes in record["edges"]:
            if start + u not in indexes or start + v not in indexes:
                raise ValueError(f"invalid edge in graph for {name}")
            self.graph.add_edge(start+u, start+v, key=key, **attributes)
        self._nodes[name] = indexes
        self.files.append(name)
        self.metadata["files"][name].update(status="ok", graph_sha256=checksum, nodes=len(indexes),
                                            edges=len(record["edges"]), max_tokens=record["max_tokens"],
                                            truncated_nodes=record["truncated_nodes"])

    def node_targets(self, labels):
        """Project only the requested partition. Never attach targets to model inputs."""
        targets = {}
        for name, rows in labels.items():
            if any(type(n) is not int or not 1 <= n <= self.metadata["files"][name]["nlines"] for n in rows):
                raise ValueError(f"annotation outside source {name}")
            if name in self.failures:
                continue
            records = [dict(category=self.metadata["category"], lines=list(rows))]
            projected = project(records, self._maps[name])
            # label_nodes writes its results back to its argument. Use a fresh
            # node-only graph to keep other files and every fold label-free.
            scratch = nx.Graph()
            for node in self._nodes[name]:
                data = self.graph.nodes[node]
                scratch.add_node(node, source_file=name, node_type=data["node_type"],
                                 node_source_code_lines=data["node_source_code_lines"])
            label_nodes(scratch, {name: projected}, {name: self._texts[name]}, self.metadata["node_rule"])
            targets.update((n, int(d["node_info_vulnerabilities"] is not None))
                           for n, d in scratch.nodes(data=True))
        return targets

    def coverage(self, labels):
        """Audit physical endpoint coverage and native label reach separately."""
        targets = self.node_targets(labels)
        per_file = {}
        for name, rows in labels.items():
            annotations = set(rows)
            nodes = self._nodes.get(name, ())
            kept = annotations.intersection(row for lines in self._maps[name] for row in lines)
            addressable = annotations.intersection(row for n in nodes for row in self.lines[n])
            per_file[name] = dict(n_annotated_lines=len(annotations), n_preprocessed_lines_hit=len(kept),
                                  n_addressable_lines=len(addressable),
                                  n_unaddressable_lines=len(annotations - addressable),
                                  n_positive_nodes=sum(targets[n] for n in nodes))
        totals = {k: sum(v[k] for v in per_file.values()) for k in (
            "n_annotated_lines", "n_preprocessed_lines_hit", "n_addressable_lines",
            "n_unaddressable_lines", "n_positive_nodes")}
        totals["n_files_without_positive_nodes"] = sum(not d["n_positive_nodes"] for d in per_file.values())
        return dict(totals, per_file=per_file)


def _construct(raw, key, path, tokenizer):
    # Parse exactly the verified bytes, including CRLF normalization by SourceView.
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "unit.sol"
        source.write_bytes(raw)
        try:
            graph = builder.build_contract(source)
        except schema.UnmappedEdge:
            raise
        except (IndexError, AttributeError, KeyError, RecursionError, TypeError,
                UnboundLocalError, ValueError) as error:
            return None, ("parse_error", type(error).__name__)
    if not graph:
        return None, ("empty_graph", "no_nodes")
    record, ids = _pack(graph, key, tokenizer)
    entry = record, ids, _checksum(record, ids)
    if path is not None:
        _store(path, *entry)
    return entry, None


def _init_worker(tokenizer):
    global _worker_tokenizer
    _worker_tokenizer = tokenizer


def _warm(job):
    material, key, path = job
    _, error = _construct(material.read(), key, path, _worker_tokenizer)
    return key, error


def build(bench, category, task, view, tokenizer=None, cache_dir=None, workers=1):
    """Read only files in the shared task. The cache contains no annotation data.

    Each process receives the verified tokenizer once. Workers only populate
    independent cache entries. Assembly order always follows the split document.
    """
    if view.dataset != bench.name:
        raise ValueError("source view and benchmark differ")
    if type(workers) is not int or workers < 1:
        raise ValueError("workers must be a positive integer")
    if workers > 1 and cache_dir is None:
        with tempfile.TemporaryDirectory() as tmp:
            return build(bench, category, task, view, tokenizer, tmp, workers)
    if tokenizer is not None:
        # An override must never put alternative token IDs under the pinned cache key.
        if not getattr(tokenizer, "is_fast", False):
            raise ValueError("expected the pinned CodeT5+ tokenizer")
        pinned = tokens.load_tokenizer()
        if (type(tokenizer) is not type(pinned) or tokenizer.name_or_path != pinned.name_or_path
                or tokens.pad_id(tokenizer) != tokens.pad_id(pinned)
                or tokenizer.backend_tokenizer.to_str() != pinned.backend_tokenizer.to_str()):
            raise ValueError("expected the pinned CodeT5+ tokenizer")
    builder._check_builder()
    split = bench.split(category, task)
    revision = graph_version()
    data = GraphData(bench, category, task, split, revision)
    jobs, pending, failures = {}, {}, {}
    for name in split["files"]:
        source = bench.data.sources[category][name]
        material = view.resolve(category, source)
        if material.sha256 != source.sha256:
            raise ValueError(f"source view hash mismatch: {name}")
        key = digest([revision, source.sha256])
        path = Path(cache_dir) / (key + ".npz") if cache_dir is not None else None
        jobs[name] = material, key, path
        if path is None or not path.exists():
            pending[key] = jobs[name]
    if pending and tokenizer is None:
        tokenizer = tokens.load_tokenizer()
    if pending and workers > 1:
        # Complete the shared C grammar build before spawning any readers.
        from .runtime.mando.graphs.tree_sitter_codeviews.tree_parser.custom_parser import _initialize_languages
        os.environ.setdefault("TREE_SITTER_LIB_DIR", str(builder.grammar_dir()))
        _initialize_languages()
        ctx = multiprocessing.get_context("spawn")
        with ctx.Pool(min(workers, len(pending)), _init_worker, (tokenizer,)) as pool:
            failures = {k: err for k, err in pool.imap_unordered(_warm, pending.values()) if err}

    for name, (material, key, path) in jobs.items():
        source = bench.data.sources[category][name]
        raw = material.read()
        nlines, texts, mapping = _coordinates(raw)
        data._maps[name], data._texts[name] = mapping, texts
        row = data.metadata["files"][name] = dict(
            sha256=source.sha256, origin=source.origin, nlines=nlines,
            preprocessed_lines=len(mapping), line_map_sha256=digest(mapping),
            import_lines=list(material.imports))
        error = failures.get(key)
        if not error:
            if path is not None and path.exists():
                entry = _load(path, key)
            else:
                entry, error = _construct(raw, key, path, tokenizer)
        if error:
            row["status"], row["reason"] = error
            data.failures[name] = row["status"]
            continue
        data.append(name, *entry)
    data.metadata.update(nodes=len(data.graph), edges=data.graph.number_of_edges(),
                         parsed=len(data.files), failed=len(data.failures))
    return data
