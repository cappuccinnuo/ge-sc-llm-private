"""Dataset B in mandohgt: Dataset A's paths and run ids unchanged; B's derived from the
committed compiled view. No network, no compiler."""
import pytest

from mandohgt import config, graphs, solc_releases, training


def test_dataset_a_unchanged():
    assert config.compilers("A") == config.AUTHORS_COMPILERS
    assert config.contract_level_set("reentrancy") == "clean_71_buggy_curated_0"
    assert graphs.graph_root("authors", "/w").as_posix() == "/w/graphs/authors"
    cfg = training.run_config("node")
    assert "dataset" not in cfg and not training.run_id(cfg).startswith("B-")


def test_dataset_b_paths_and_ids():
    assert graphs.graph_root("category", "/w", "B").as_posix() == "/w/graphs-B/category"
    with pytest.raises(ValueError):
        graphs.graph_root("authors", "/w", "B")
    cfg = training.run_config("contract", "category", dataset="B")
    assert cfg["dataset"] == "B" and training.run_id(cfg).startswith("B-contract-category")
    assert training.run_id(cfg) != training.run_id(training.run_config("contract", "category"))


def test_every_release_pinned_and_authors_hashes_agree():
    releases = config.compilers("B")
    assert releases[0] == "0.4.10" and set(config.AUTHORS_COMPILERS) <= set(releases)
    for version, pin in config.SOLC_BUILDS.items():
        assert solc_releases.RELEASES[version] == pin


def test_dataset_b_sets_follow_the_compiled_view():
    dataset_b = pytest.importorskip("mandohgt.dataset_b")
    if not dataset_b.compiled.DOCUMENT.exists():
        pytest.skip("no compiled view committed")
    for category in dataset_b.CATEGORIES:
        kept, excluded = dataset_b.rows(category)
        assert config.contract_level_set(category, "B") == \
            "clean_%d_buggy_curated_0" % sum(1 for r in kept if r["target"] == 0)
        entries = dataset_b.vulnerability_entries(category)
        assert len(entries) == sum(r["target"] for r in kept)
        assert all(e["vulnerabilities"][0]["lines"] for e in entries)
