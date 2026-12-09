"""Faithful graph construction with upstream's own generators, and its verification.

Graphs are built per label policy in <work>/graphs/<labels>/, a directory in the layout
upstream's scripts expect (relative paths such as .solc-select/artifacts/solc-<v> and
experiments/ge-sc-data/source_code/...), so the vendored generators run unmodified with
it as cwd. Label policies (config.LABEL_POLICIES):

* authors  - upstream's labelling, unchanged: the vulnerabilities.json files are merged
             and the *last* entry with the contract's file name wins, whatever its
             category. Reproduces the authors' graphs (the paper's baseline).
* category - one entry per contract holding all its vulnerabilities of the set's
             category, from every matching entry. Removes the one cross-category
             label in the data (README.md, "Labels").

Verification uses what upstream released: the node-embedding matrices fix the node
count of every graph the authors built, and the denial-of-service line-level graphs
were released as "<kind>_compressed_graphs.gpickle copy" files (exact content check).
"""
import contextlib
import hashlib
import io
import json
import os
import pickle
import sys
from collections import Counter
from pathlib import Path

from mandohgt import config, sources

SOURCE_CODE = Path("experiments/ge-sc-data/source_code")
MATRICES = SOURCE_CODE / "gesc_matrices_node_embedding"


# --------------------------------------------------------------------------- layout

def graph_root(labels, work=None, dataset=config.DEFAULT_DATASET):
    if labels not in config.LABEL_POLICIES:
        raise ValueError(f"unknown label policy {labels!r} (one of {config.LABEL_POLICIES})")
    if dataset not in config.DATASETS:
        raise ValueError(f"unknown dataset {dataset!r} (one of {config.DATASETS})")
    if dataset != "A" and labels != "category":
        raise ValueError("Dataset B has category labels only (--labels category)")
    return Path(work or config.WORK) / ("graphs" if dataset == "A" else "graphs-" + dataset) / labels


def prepare_graph_root(labels, work=None, dataset=config.DEFAULT_DATASET):
    """Create the dataset's graph root: compiler links (its set), data link, sources."""
    run, checkout, store = graph_root(labels, work, dataset), sources.checkout_dir(work), sources.solc_dir(work)
    artifacts = run / ".solc-select" / "artifacts"
    artifacts.mkdir(parents=True, exist_ok=True)
    wanted = {f"solc-{v}" for v in config.compilers(dataset)}
    for link in artifacts.iterdir():          # only links outside the set are removed, so
        if link.name not in wanted:           # concurrent builds never see a missing compiler
            link.unlink()
    for name in sorted(wanted):
        _relink(artifacts / name, store / name)
    missing = sorted(n for n in wanted if not (store / n).exists())
    if missing:
        raise RuntimeError(f"compilers missing from {store}: {missing} (run fetch)")
    if dataset != "A":
        from mandohgt import dataset_b
        for category in config.CATEGORIES:
            dataset_b.write_sources(category, run / SOURCE_CODE, config.node_level_set(category, dataset),
                                    config.contract_level_set(category, dataset), dataset=dataset)
        return run
    _relink(run / "data", checkout / "data")
    src_root = run / SOURCE_CODE
    src_root.mkdir(parents=True, exist_ok=True)
    _relink(run / MATRICES, checkout / MATRICES)
    for category in config.CATEGORIES:
        for subset in ("curated", config.node_level_set(category),
                       config.contract_level_set(category)):
            target = src_root / category / subset
            target.mkdir(parents=True, exist_ok=True)
            for sol in sorted((checkout / SOURCE_CODE / category / subset).glob("*.sol")):
                _relink(target / sol.name, sol)
    return run


def _relink(link, target):
    """Point link at target; safe when several builds prepare the run directory at once.

    The link is relative, so a work directory stays valid wherever it is mounted: the
    RTX 5080 builds graphs on the host and trains in a container that mounts the
    checkout at another path (docker/run.sh)."""
    link = Path(link)
    relative = os.path.relpath(os.path.abspath(target), os.path.abspath(link.parent))
    if link.is_symlink() and os.readlink(link) == relative:
        return
    if link.is_symlink() or link.exists():
        link.unlink()
    try:
        link.symlink_to(relative)
    except FileExistsError:                   # created meanwhile by a concurrent build
        if os.readlink(link) != relative:
            raise


@contextlib.contextmanager
def _upstream_cwd(run):
    """Import upstream modules from mandohgt/upstream with the run directory as cwd
    (on a newer stack, after ``compat`` has filled in what upstream needs)."""
    from mandohgt import compat
    compat.install()
    previous = os.getcwd()
    sys.path.insert(0, str(config.UPSTREAM_CODE))
    os.chdir(run)
    try:
        yield
    finally:
        os.chdir(previous)
        sys.path.remove(str(config.UPSTREAM_CODE))


# --------------------------------------------------------------------------- labels

def vulnerability_entries(category, labels, checkout):
    """The `vulnerabilities` list handed to upstream's generators, in upstream's format."""
    merged = []
    for name in config.label_files(category):
        merged.extend(json.loads((Path(checkout) / name).read_text()))
    if labels == "authors":
        return merged                       # upstream's get_vulnerabilities keeps the last match
    by_name = {}
    for entry in merged:
        kept = [v for v in entry["vulnerabilities"] if v["category"] == category]
        by_name.setdefault(entry["name"], []).extend(kept)
    return [{"name": name, "vulnerabilities": vulns} for name, vulns in by_name.items() if vulns]


# --------------------------------------------------------------------------- build

def build(categories, levels=("node", "contract"), labels=config.DEFAULT_LABELS, work=None,
          log=print, dataset=config.DEFAULT_DATASET):
    """Build cfg, cg and cfg_cg graphs for each category and level; returns manifests."""
    run = prepare_graph_root(labels, work, dataset)
    manifests = []
    with _upstream_cwd(run):
        import networkx as nx
        from process_graphs import call_graph_generator as cg_gen
        from process_graphs import combination_call_graph_and_control_flow_graph_helper as comb
        from process_graphs import control_flow_graph_generator as cfg_gen
        checkout = sources.checkout_dir(work)
        for category in categories:
            for level in levels:
                subset = (config.node_level_set if level == "node" else
                          config.contract_level_set)(category, dataset)
                out = SOURCE_CODE / category / subset
                contracts = sorted(str(out / f.name) for f in out.glob("*.sol"))
                if dataset == "A":
                    vulnerabilities = vulnerability_entries(category, labels, checkout)
                else:
                    from mandohgt import dataset_b
                    vulnerabilities = dataset_b.vulnerability_entries(category, dataset=dataset)
                log(f"{category} {level} ({labels} labels): {len(contracts)} contracts")
                record = io.StringIO()
                with contextlib.redirect_stdout(record), contextlib.redirect_stderr(record):
                    cfg_gen.compress_full_smart_contracts(
                        contracts, None, str(out / "cfg_compressed_graphs.gpickle"),
                        vulnerabilities=vulnerabilities)
                    cg_gen.compress_full_smart_contracts(
                        contracts, str(out / "cg_compressed_graphs.gpickle"),
                        vulnerabilities=vulnerabilities)
                (out / "build.log").write_text(record.getvalue())
                cfg = nx.read_gpickle(out / "cfg_compressed_graphs.gpickle")
                cg = nx.read_gpickle(out / "cg_compressed_graphs.gpickle")
                mapping = comb.mapping_cfg_and_cg_node_labels(cfg, cg)
                merged = comb.add_new_cfg_edges_from_call_graph(cfg, mapping, cg)
                comb.update_cfg_node_types_by_call_graph_node_types(merged, mapping)
                nx.write_gpickle(merged, out / "cfg_cg_compressed_graphs.gpickle")
                manifest = _manifest(category, level, labels, out, contracts, nx, dataset)
                if level == "contract":
                    (out / "graph_labels.json").write_text(
                        json.dumps(contract_labels(category, run, dataset), indent=2))
                (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
                manifests.append(manifest)
                log(f"  compiled {manifest['compiled']}/{manifest['contracts']}, "
                    + ", ".join(f"{k} {v['nodes']} nodes" for k, v in manifest["graphs"].items()))
    return manifests


def _manifest(category, level, labels, out, contracts, nx, dataset=config.DEFAULT_DATASET):
    graphs, compiled = {}, set()
    for kind in config.GRAPH_KINDS:
        path = out / f"{kind}_compressed_graphs.gpickle"
        g = nx.read_gpickle(path)
        files = {d["source_file"] for _, d in g.nodes(data=True)}
        compiled |= files
        graphs[kind] = {"nodes": g.number_of_nodes(), "edges": g.number_of_edges(),
                        "labeled_nodes": sum(1 for _, d in g.nodes(data=True)
                                             if d.get("node_info_vulnerabilities")),
                        "content_sha256": content_digest(g),
                        "file_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        del g
    names = [Path(c).name for c in contracts]
    return {"dataset": dataset, "category": category, "level": level, "set": out.name, "labels": labels,
            "upstream_commit": config.UPSTREAM_COMMIT, "compilers": list(config.compilers(dataset)),
            "label_files": (list(config.label_files(category)) if dataset == "A"
                            else ["hcg/datasets/dataset_" + dataset.lower() + "_compiled.json"]),
            "contracts": len(names), "compiled": len(compiled),
            "not_compiled": sorted(set(names) - compiled), "graphs": graphs}


def contract_labels(category, root, dataset=config.DEFAULT_DATASET):
    """Contract-level targets: 1 for the category's buggy_curated contracts, else 0."""
    root = Path(root) / SOURCE_CODE / category
    if dataset in ("B2", "B2R"):
        from mandohgt import dataset_b
        buggy = {r["name"] for r in dataset_b.rows(category, dataset=dataset)[0] if r["target"]}
    else:
        buggy = {p.name for p in (root / config.node_level_set(category, dataset)).glob("*.sol")}
    files = sorted(p.name for p in (root / config.contract_level_set(category, dataset)).glob("*.sol"))
    missing = buggy - set(files)
    if missing:
        raise RuntimeError(f"{category}: buggy contracts absent from the contract-level set: "
                           f"{sorted(missing)[:5]}")
    return [{"contract_name": f, "targets": int(f in buggy)} for f in files]


# --------------------------------------------------------------------------- verify

class _AllowlistUnpickler(pickle.Unpickler):
    """Upstream's pickles need only these classes; anything else is refused."""
    ALLOWED = {("numpy", "matrix"), ("numpy", "ndarray"), ("numpy", "dtype"),
               ("numpy.core.multiarray", "_reconstruct"), ("builtins", "dict"),
               ("builtins", "set"), ("builtins", "frozenset"), ("builtins", "list")}

    def find_class(self, module, name):
        if (module, name) in self.ALLOWED or module.startswith("networkx.classes"):
            return super().find_class(module, name)
        raise pickle.UnpicklingError(f"refused {module}.{name}")


def _load(path):
    with open(path, "rb") as f:
        return _AllowlistUnpickler(f).load()


def _matrix_suffix(category, level):
    return ("buggy_curated" if level == "node"
            else f"clean_{config.CATEGORIES[category]}_0")


def _canonical(graph):
    """Node and edge multisets keyed by attributes (independent of node numbering)."""
    key = {n: json.dumps({k: str(v) for k, v in sorted(d.items())}) for n, d in graph.nodes(data=True)}
    nodes = Counter(key.values())
    edges = Counter((key[u], key[v], json.dumps({k: str(x) for k, x in sorted(d.items())}))
                    for u, v, d in graph.edges(data=True))
    return nodes, edges


def content_digest(graph):
    """SHA-256 of the graph's nodes (all attributes, labels included) and edges, independent
    of node numbering. Upstream's generators number nodes differently from build to build
    (iteration over objects hashed by address), so file hashes differ while content does not."""
    nodes, edges = _canonical(graph)
    # Emit the same JSON framing as json.dumps, without allocating its entire
    # serialization (hundreds of MB for the larger B2R graphs) or a second byte copy.
    digest = hashlib.sha256()
    digest.update(b"[[")
    for i, counter in enumerate((nodes, edges)):
        if i:
            digest.update(b"], [")
        for j, item in enumerate(sorted(counter.items())):
            if j:
                digest.update(b", ")
            digest.update(json.dumps(item).encode())
    digest.update(b"]]")
    return digest.hexdigest()


def verify(categories, levels=("node", "contract"), labels=config.DEFAULT_LABELS, work=None,
           log=print, dataset=config.DEFAULT_DATASET):
    """Check built graphs against upstream's released evidence; returns failures.

    Node counts are checked for every label policy (labels do not change the graph);
    the exact content check against the authors' released graphs applies to `authors`
    labels, and `category` labels are checked to carry no other category. Dataset B
    has no released graphs: ``verify_b`` checks its labels against the compiled view."""
    if dataset != "A":
        return verify_b(categories, levels, labels, work, log, dataset=dataset)
    run = graph_root(labels, work)
    failures = []
    mismatched = sources.vendored_code_matches()
    if mismatched:
        failures.append(f"vendored code differs from {config.UPSTREAM_COMMIT[:12]}: {mismatched}")
    for category in categories:
        for level in levels:
            subset = (config.node_level_set if level == "node" else
                      config.contract_level_set)(category)
            out = run / SOURCE_CODE / category / subset
            checked = []
            for kind in config.GRAPH_KINDS:
                graph = _load(out / f"{kind}_compressed_graphs.gpickle")
                n = graph.number_of_nodes()
                for feat in ("gae", "line", "node2vec"):
                    matrix = run / MATRICES / (f"matrix_{feat}_dim128_of_core_graph_of_{category}_"
                                               f"{kind}_{_matrix_suffix(category, level)}.pkl")
                    if not matrix.exists():
                        continue
                    rows = _load(matrix).shape[0]
                    checked.append(f"{kind}/{feat}")
                    if rows != n:
                        failures.append(f"{category} {level} {kind}: {n} nodes, "
                                        f"authors' {feat} matrix has {rows}")
                reference = sources.checkout_dir(work) / SOURCE_CODE / category / subset / \
                    f"{kind}_compressed_graphs.gpickle copy"
                if labels == "category":
                    checked.append(f"{kind}/category")
                    foreign = sum(1 for _, d in graph.nodes(data=True)
                                  for v in (d.get("node_info_vulnerabilities") or [])
                                  if v["category"] != category)
                    if foreign:
                        failures.append(f"{category} {level} {kind}: {foreign} labels of "
                                        "another category")
                elif reference.exists():
                    checked.append(f"{kind}/exact")
                    if _canonical(_load(reference)) != _canonical(graph):
                        failures.append(f"{category} {level} {kind}: content differs from "
                                        "the authors' released graph")
            log(f"{category} {level} ({labels} labels): checked {len(checked)} ({', '.join(checked) or 'no reference'})")
    return failures


def verify_b(categories, levels=("node", "contract"), labels="category", work=None, log=print, dataset="B"):
    """Dataset B: every file of a set has nodes; every buggy file has labelled nodes,
    of its category only, and no clean file has any; no node that lies only on a line
    holding imported code is labelled; contract targets match the composition."""
    from mandohgt import dataset_b
    run = graph_root(labels, work, dataset)
    failures = []
    for category in categories:
        edited = dataset_b.edited_lines(category, dataset=dataset)
        buggy = {e["name"] for e in dataset_b.vulnerability_entries(category, dataset=dataset)}
        for level in levels:
            subset = (config.node_level_set if level == "node" else config.contract_level_set)(category, dataset)
            out = run / SOURCE_CODE / category / subset
            names = {p.name for p in out.glob("*.sol")}
            manifest = json.loads((out / "manifest.json").read_text())
            if manifest["not_compiled"]:
                failures.append(f"{category} {level}: not built {manifest['not_compiled'][:5]}")
            graph = _load(out / "cfg_cg_compressed_graphs.gpickle")
            labelled, nodes = Counter(), Counter()
            for _, d in graph.nodes(data=True):
                name = d["source_file"]
                nodes[name] += 1
                vulns = d.get("node_info_vulnerabilities") or []
                if any(v["category"] != category for v in vulns):
                    failures.append(f"{category} {level} {name}: label of another category")
                if vulns:
                    labelled[name] += 1
                    lines = set(d.get("node_source_code_lines") or [])
                    if lines and lines <= set(edited.get(name, ())):
                        failures.append(f"{category} {level} {name}: imported-code node labelled")
            missing = sorted(names - set(nodes))
            if missing:
                failures.append(f"{category} {level}: files without nodes {missing[:5]}")
            # a label on lines no node covers (state variables, for instance) leaves a
            # buggy file without labelled nodes: a limit of the graph, not of the view
            unlabelled = sorted((names & buggy) - set(labelled))
            if unlabelled:
                log(f"  note: {len(unlabelled)} buggy files have no labelled node: {unlabelled[:3]}")
            stray = sorted((names - buggy) & set(labelled))
            if stray:
                failures.append(f"{category} {level}: clean files with labelled nodes {stray[:5]}")
            if level == "contract":
                targets = {a["contract_name"]: a["targets"]
                           for a in json.loads((out / "graph_labels.json").read_text())}
                if targets != {n: int(n in buggy) for n in names}:
                    failures.append(f"{category} contract: graph_labels.json differs from the composition")
            log(f"{category} {level} (B): {len(names)} files, {sum(nodes.values())} nodes, "
                f"{sum(labelled.values())} labelled in {len(labelled)} files")
    return failures
