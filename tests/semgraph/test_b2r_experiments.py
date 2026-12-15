"""B2R experiments (``semgraph/b2r_experiments.json``), the contract readout, and the stage-1
wiring of the B2R drivers. The legacy experiment must reproduce the published protocol's
settings and run configurations exactly."""
import importlib
import json
import os
from pathlib import Path

import pytest

from mandohgt import b2r_folds as folds
from mandohgt import config, training

TABLE = Path(__file__).resolve().parents[2] / "semgraph/b2r_experiments.json"


def reload_drivers(name=None):
    """Re-import the drivers under SEMGRAPH_EXPERIMENT=name (None: the default)."""
    if name is None:
        os.environ.pop("SEMGRAPH_EXPERIMENT", None)
    else:
        os.environ["SEMGRAPH_EXPERIMENT"] = name
    from semgraph import b2r_contract, b2r_line
    line = importlib.reload(b2r_line)
    return line, importlib.reload(b2r_contract)


@pytest.fixture
def stage1():
    saved = os.environ.get("SEMGRAPH_EXPERIMENT")
    try:
        yield reload_drivers("stage1")
    finally:
        reload_drivers(saved)


def test_legacy_reproduces_the_published_protocol():
    line, contract = reload_drivers()
    assert line.EXPERIMENT["name"] == "legacy"
    assert (line.VARIANTS, line.SEEDS, line.CONTRACT_VARIANTS) == (("V0", "V3", "P"), (1, 2), ("V0", "V3"))
    assert (line.PROBE_VARIANT, line.REFLECT, line.READOUT) == ("V3", "upstream", "all")
    assert line.WORK == config.REPO / "data" / "mandohgt-b2r-line-kfold5"
    assert line.OUT == config.REPO / "runs" / "b2r-line-5080"
    assert (contract.WORK, contract.OUT, contract.VARIANTS) == (
        config.REPO / "data/mandohgt-b2r-contract-kfold5", config.REPO / "runs/b2r-contract-5080", ("V0", "V3"))
    for variant in ("V0", "V3", "P"):              # run ids of the published runs are unchanged
        for level in ("node", "contract"):
            before = training.run_config(level, "category", line.EPOCHS, 1, dataset="B2R",
                                         pooling="differentiable" if level == "contract" else config.DEFAULT_POOLING,
                                         variant=None if variant == "V0" else variant,
                                         split=folds.PROTOCOL, batch_files=16)
            assert line.formal_config(variant, 1, 16, level) == before
    assert [j["readout"] for j in contract.jobs(Path("w"), ["reentrancy"], ("V3",), 16)] == ["all"]


def test_stage1_selects_the_four_settings(stage1):
    line, contract = stage1
    assert line.VARIANTS == ("V0", "V3s", "Ps", "V2s") and line.SEEDS == (1, 2, 3)
    assert line.CONTRACT_VARIANTS == contract.VARIANTS == ("V0", "V2s", "V3s", "Ps")
    assert (line.PROBE_VARIANT, line.REFLECT, line.READOUT) == ("V3s", "directional", "aligned")
    assert line.WORK.name == "mandohgt-b2r-stage1-line" and contract.OUT.name == "b2r-stage1-contract-5080"
    node = line.formal_config("V3s", 2, 16)
    assert node["reflect"] == "directional" and node["variant"] == "V3s" and "readout" not in node
    cont = line.formal_config("Ps", 1, 16, "contract")
    assert cont["readout"] == "aligned" and cont["pooling"] == "differentiable"
    job, = contract.jobs(Path("w"), ["reentrancy"], ("V3s",), 16)
    assert (job["reflect"], job["readout"], job["variant"]) == ("directional", "aligned", "V3s")
    assert training.run_id(line.formal_config("V3s", 1, 16)) != training.run_id(line.formal_config("V2s", 1, 16))


def test_unknown_experiment_and_foreign_results_folder(tmp_path, stage1):
    line, _ = stage1
    with pytest.raises(ValueError, match="unknown B2R experiment"):
        line.experiment("nope")
    (tmp_path / "experiment").write_text("legacy\n")
    with pytest.raises(ValueError, match="holds experiment 'legacy'"):
        line.check_experiment(tmp_path)
    (tmp_path / "experiment").write_text("stage1\n")
    line.check_experiment(tmp_path)


def test_table_shape():
    table = json.loads(TABLE.read_text())
    for name, e in table.items():
        assert e["reflect"] in training.REFLECTIONS and e["readout"] in config.READOUTS
        assert e["probe"] in e["line"]["variants"] and e["probe"] in e["contract"]["variants"]
        assert "V0" in e["line"]["variants"] and "V0" in e["contract"]["variants"]
        assert set(e["contract"]["work"]) == {"5080", "4090"} and "{profile}" in e["contract"]["out"]
    folders = [table[n]["line"]["out"] for n in table] + [table[n]["contract"]["out"] for n in table]
    assert len(set(folders)) == len(folders)                         # experiments never share results


def test_readout_in_the_run_configuration():
    base = dict(dataset="B2R", split=folds.PROTOCOL, batch_files=16, pooling="differentiable")
    assert "readout" not in training.run_config("contract", "category", 50, 1, **base)
    aligned = training.run_config("contract", "category", 50, 1, readout="aligned", **base)
    assert aligned["readout"] == "aligned"
    assert training.run_id(aligned) != training.run_id(training.run_config("contract", "category", 50, 1, **base))
    assert "readout" not in training.run_config("node", "category", 50, 1, readout="aligned",
                                                dataset="B2R", split=folds.PROTOCOL)   # line level: unused
    with pytest.raises(ValueError, match="recorded splits"):
        training.run_config("contract", "category", 50, 1, readout="aligned")
    with pytest.raises(ValueError, match="unknown readout"):
        training.run_config("contract", "category", 50, 1, readout="some", **base)


def test_aligned_readout_pools_v0s_nodes_and_keeps_the_gradient():
    torch = pytest.importorskip("torch")
    from mandohgt import batching

    class Index:                        # two files; file a has one auxiliary node (3)
        global_ids = {"a": [0, 1, 3], "b": [2]}
        scored = {"a": [0, 1], "b": [2]}

        def __init__(self, weight):
            self.weight = weight

        def subgraph(self, files):
            return files

        def hidden(self, files):
            h = torch.stack([torch.full((2,), float(n)) for n in range(4)]) * self.weight
            return {"t": ([0, 1, 2, 3], h)}

    weight = torch.ones(1, requires_grad=True)
    index = Index(weight)
    aligned = batching.contract_embeddings(None, index, ["a", "b"], 0, True, "aligned")
    everything = batching.contract_embeddings(None, index, ["a", "b"], 0, True, "all")
    assert aligned[0].tolist() == [0.5, 0.5] and everything[0].tolist() == pytest.approx([4 / 3, 4 / 3])
    aligned.sum().backward()
    assert weight.grad is not None and weight.grad.item() != 0       # differentiable pooling trains
    with pytest.raises(ValueError):
        batching.contract_embeddings(None, index, ["a"], 0, True, "some")
