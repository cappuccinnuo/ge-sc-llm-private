"""Run MANDO-HGT's unmodified generators on single files (faithful environment only).

    python -m hcg.compiled.worker JOBS.json OUT.json

JOBS: {"files": [paths], "store": compiler store dir (solc-<release> files),
"upstream": mandohgt/upstream}. Upstream's generators find compilers at
``.solc-select/artifacts/solc-<v>`` relative to the working directory, so the store
is linked there. For each file the result records Slither's own error (upstream
swallows it), and the node counts of the CFG and call graph upstream builds.
"""
import contextlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path


def main(jobs_path, out_path):
    jobs = json.loads(Path(jobs_path).read_text())
    sys.path.insert(0, jobs["upstream"])
    import networkx as nx
    from slither.slither import Slither
    from process_graphs import call_graph_generator as cg_gen
    from process_graphs import control_flow_graph_generator as cfg_gen

    artifacts = Path(".solc-select")
    artifacts.mkdir(exist_ok=True)
    if not (artifacts / "artifacts").exists():
        (artifacts / "artifacts").symlink_to(jobs["store"])
    results = {}
    for sc in jobs["files"]:
        name = Path(sc).name
        version = cfg_gen.get_solc_version(sc)
        compiler = ".solc-select/artifacts/solc-%s" % version
        if not os.path.exists(compiler):
            compiler = ".solc-select/artifacts/solc-0.4.25"
        result = dict(compiler=Path(compiler).name, slither=None)
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                Slither(sc, solc=compiler)
        except Exception as error:  # noqa: BLE001 - recorded, as upstream skips the file
            result["slither"] = ("%s: %s" % (type(error).__name__, error)).strip()[:400]
            results[name] = result
            continue
        with tempfile.TemporaryDirectory() as directory:
            cfg_out, cg_out = Path(directory) / "cfg.gpickle", Path(directory) / "cg.gpickle"
            log = io.StringIO()
            try:
                with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                    cfg_gen.compress_full_smart_contracts([sc], None, str(cfg_out))
                    cg_gen.compress_full_smart_contracts([sc], str(cg_out))
                cfg, cg = nx.read_gpickle(cfg_out), nx.read_gpickle(cg_out)
                result.update(cfg_nodes=cfg.number_of_nodes() if cfg is not None else 0,
                              cg_nodes=cg.number_of_nodes() if cg is not None else 0,
                              cfg_lines=sorted({l for _, d in (cfg.nodes(data=True) if cfg is not None else [])
                                                for l in (d.get("node_source_code_lines") or [])}))
            except Exception as error:  # noqa: BLE001
                result["generator"] = ("%s: %s" % (type(error).__name__, error))[:400]
        results[name] = result
    Path(out_path).write_text(json.dumps(results))


if __name__ == "__main__":
    main(*sys.argv[1:3])
