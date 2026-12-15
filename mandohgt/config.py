"""Pins and constants for the faithful MANDO-HGT reproduction.

Everything that decides what is rebuilt lives here: the upstream commit, the seven
categories, the compiler binaries (with their hashes) and the subset of compilers the
authors evidently had installed. The evidence for each choice is in mandohgt/README.md.
"""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PACKAGE = Path(__file__).resolve().parent
UPSTREAM_CODE = PACKAGE / "upstream"          # verbatim upstream code (see upstream/UPSTREAM.md)

# MANDO-HGT (Nguyen et al., MSR 2023): https://github.com/MANDO-Project/ge-sc-transformer
UPSTREAM_URL = "https://github.com/MANDO-Project/ge-sc-transformer"
UPSTREAM_COMMIT = "f791a855cd58b52420c7690200a90a415a449e1c"   # 2024-03-07, latest at import
# Only these paths of the upstream checkout are needed (source-code track; 1 GB of 3.9 GB).
UPSTREAM_SPARSE = ("/data/", "/experiments/ge-sc-data/source_code/")

# Work area (git-ignored): pinned data checkout, compiler store and the run directory.
WORK = Path(os.environ.get("MANDOHGT_WORK", REPO / "data" / "mandohgt"))

# Category -> number of clean contracts in its contract-level set
# (experiments/ge-sc-data/source_code/<category>/clean_<n>_buggy_curated_0).
CATEGORIES = {
    "access_control": 57, "arithmetic": 60, "denial_of_service": 46, "front_running": 44,
    "reentrancy": 71, "time_manipulation": 50, "unchecked_low_level_calls": 95,
}
GRAPH_KINDS = ("cfg", "cg", "cfg_cg")


# Datasets: A is the authors' (the paper's); B is MANDO-LLM's DAppSCAN-based set, read
# through its compiled view (mandohgt/dataset_b.py). Both use upstream's set names.
DATASETS = ("A", "B", "B2", "B2R")
DEFAULT_DATASET = "A"


def clean_count(category, dataset=DEFAULT_DATASET):
    if dataset == "A":
        return CATEGORIES[category]
    from mandohgt import dataset_b
    return dataset_b.clean_count(category, dataset=dataset)


def node_level_set(category, dataset=DEFAULT_DATASET):
    """Line-level (node classification) source set: the buggy contracts (A: SolidiFI +
    SmartBugs curated; B: SolidiFI + DAppSCAN)."""
    return "buggy_curated"


def contract_level_set(category, dataset=DEFAULT_DATASET):
    """Contract-level (graph classification) source set: clean contracts + buggy_curated."""
    return f"clean_{clean_count(category, dataset)}_buggy_curated_0"


def compilers(dataset=DEFAULT_DATASET):
    """Releases installed for a dataset's build: the authors' set for A (it reproduces
    their graphs); every native release from 0.4.10 for B, so upstream's rule always
    finds the release a pragma names (README.md, "Dataset B")."""
    if dataset == "A":
        return AUTHORS_COMPILERS
    from mandohgt.solc_releases import RELEASES
    return tuple(sorted(RELEASES, key=lambda v: tuple(map(int, v.split(".")))))


def solc_build(version):
    """(file name in solc-bin, SHA-256) of a release."""
    if version in SOLC_BUILDS:
        return SOLC_BUILDS[version]
    from mandohgt.solc_releases import RELEASES
    return RELEASES[version]


def label_files(category):
    """vulnerabilities.json files that label a category's nodes (relative to the checkout).

    Upstream's generator __main__ hard-codes the reentrancy SolidiFI file for every
    category; the per-category file is what reproduces the authors' graphs exactly
    (README.md, "Label source")."""
    return (f"data/solidifi_buggy_contracts/{category}/vulnerabilities.json",
            "data/smartbug-dataset/vulnerabilities.json")


# How node labels are taken from the vulnerabilities.json files (mandohgt/graphs.py):
# "authors" reproduces upstream exactly; "category" keeps only the set's category.
LABEL_POLICIES = ("authors", "category")
DEFAULT_LABELS = "authors"


# Native Linux solc builds (ethereum/solc-bin, linux-amd64) for every version named by a
# pragma in the source-code track. Versions below 0.4.10 (0.4.0, 0.4.2, 0.4.6, 0.4.9)
# have no native build; upstream then falls back to 0.4.25, as it did for the authors.
SOLC_BIN_URL = "https://raw.githubusercontent.com/ethereum/solc-bin/gh-pages/linux-amd64/"
SOLC_BUILDS = {
    "0.4.10": ("solc-linux-amd64-v0.4.10+commit.9e8cc01b", "f3638225df24f444a72123956033f5743079118f0e1195ce6969aa16a7ef2283"),
    "0.4.11": ("solc-linux-amd64-v0.4.11+commit.68ef5810", "0a8d138ee245039e6f8312edc024ba3c4739cc3c013b47dc7fc9196a2e327fea"),
    "0.4.13": ("solc-linux-amd64-v0.4.13+commit.0fb4cb1a", "791ee3a20adf6c5ab76cc889f13cca102f76eb0b7cf0da4a0b5b11dc46edf349"),
    "0.4.15": ("solc-linux-amd64-v0.4.15+commit.8b45bddb", "c71ac6c28bf3b1a425e77e97f5df67a80da3e4c047261875206561c0a110c0cb"),
    "0.4.16": ("solc-linux-amd64-v0.4.16+commit.d7661dd9", "78e0da6cad24ab145a8d17420c4f094c8314418ca23cff4b050bb2bfd36f3af2"),
    "0.4.17": ("solc-linux-amd64-v0.4.17+commit.bdeb9e52", "13414bf86f80319e6f5863b4ca4af786956d188f5f9b99dda6439362c6d91115"),
    "0.4.18": ("solc-linux-amd64-v0.4.18+commit.9cf6e910", "898a5e05d3ac08d726b019d2415c1c087a9ae87866cdfa551c08b36b6b45321d"),
    "0.4.19": ("solc-linux-amd64-v0.4.19+commit.c4cbbb05", "07f89753cdda28054bb6f159a21911716caeb43b3c7659a25f1f2d9dd17bc827"),
    "0.4.20": ("solc-linux-amd64-v0.4.20+commit.3155dd80", "d966b8215a4f83377ce9d622c9198fe91e5b93300652bf081aaf2f6aa3ac6a16"),
    "0.4.21": ("solc-linux-amd64-v0.4.21+commit.dfe3193c", "905228505420cd31e6393e09ea685b87585b62c4339d3addc0a3049bebbc4332"),
    "0.4.22": ("solc-linux-amd64-v0.4.22+commit.4cb486ee", "fade9ba6dd489ffc3f73e53a13d5f1031325779708e448224970979b8cc86ba7"),
    "0.4.23": ("solc-linux-amd64-v0.4.23+commit.124ca40d", "c648d299bd21f4c74ce17954706cfc5a7a9fbbd1e8739546ed8754cacd8ca7c2"),
    "0.4.24": ("solc-linux-amd64-v0.4.24+commit.e67f0147", "665675b9e0431c2572d59d6a7112afbdc752732ea0ce9aecf1a1855f28e02a09"),
    "0.4.25": ("solc-linux-amd64-v0.4.25+commit.59dbf8f1", "c9b268750506b88fe71371100050e9dd1e7edcf8f69da34d1cd09557ecb24580"),
    "0.5.0": ("solc-linux-amd64-v0.5.0+commit.1d4f565a", "c1bb15b520f5076aebd7aa9ef4ce5fa245b6f210a91cbd2064b9e383e6510e08"),
    "0.5.1": ("solc-linux-amd64-v0.5.1+commit.c8a2cb62", "6275d481f23180e00b38996848534db78b4f73caaca15435ad861df545bb71d0"),
    "0.5.2": ("solc-linux-amd64-v0.5.2+commit.1df8f40c", "87146a7b284b1c9067a915930c0c6af7c99ff9dd1807e3680367fc03a59e83bf"),
    "0.5.3": ("solc-linux-amd64-v0.5.3+commit.10d17f24", "be08eb95cb3a1da52e918cf51a0c0397fbe7f0693145eb31835bf2924209f1e0"),
    "0.5.4": ("solc-linux-amd64-v0.5.4+commit.9549d8ff", "0fde347db5e632fc3aef3ca8da74896d8df7a35287646e7fbdee829fe236054a"),
    "0.5.5": ("solc-linux-amd64-v0.5.5+commit.47a71e8f", "718c7cc5818a9179d360ca5422c9f13a312a2baf8884f3dd8bbe3287ecaef0c6"),
    "0.5.6": ("solc-linux-amd64-v0.5.6+commit.b259423e", "f3c70a4d716b7b4e811ef5204b3ae6a16497ae701a2b86260d1bdee7e4484b53"),
    "0.5.7": ("solc-linux-amd64-v0.5.7+commit.6da8b019", "810c52cff29511f95c44f9a1ae2b11c04598d413d6ffa37bdb19415926fb5b37"),
    "0.5.8": ("solc-linux-amd64-v0.5.8+commit.23d335f2", "58fbe9bbb709277957fd12b922530f03cf558cf803b72333a2d76d54757885d1"),
    "0.5.9": ("solc-linux-amd64-v0.5.9+commit.c68bc34e", "390d14ac47b4a01e4f804a57159ffa526c2329a0eb08b9e20dee00649efb3461"),
    "0.5.10": ("solc-linux-amd64-v0.5.10+commit.5a6ea5b1", "3c9b2e8eb98d4294fc45326dafcbccb46a70993c346c7d3b55aa0292b3ca0334"),
    "0.5.11": ("solc-linux-amd64-v0.5.11+commit.22be8592", "350d5abc5862dca43292426b6d4e592f81f40b02cda833f38406ba0047b6b9d0"),
}

# The authors' graphs are reproduced only if these versions are *not* installed, so that
# their pragmas fall back to 0.4.25 (README.md, "Compiler set"). With any of them
# installed, contracts the authors had compiled fail, and upstream's CFG builder crashes
# on one unchecked_low_level_calls contract (a node without source lines under 0.4.10).
NOT_INSTALLED_BY_AUTHORS = ("0.4.10", "0.4.11", "0.4.13", "0.4.16", "0.4.18", "0.4.20")
FALLBACK_SOLC = "0.4.25"
AUTHORS_COMPILERS = tuple(sorted((v for v in SOLC_BUILDS if v not in NOT_INSTALLED_BY_AUTHORS),
                                 key=lambda v: tuple(map(int, v.split(".")))))


# Training protocol of the paper (Nguyen et al., MSR 2023, Sections IV.D and V.C-D):
# HGT, 2 layers, 8 heads, 128 hidden; Adam with one-cycle learning rate; 20 runs, 70/30.
# The paper's settings win where the released scripts differ (mandohgt/README.md,
# "Paper versus released code"): the line level trains 100 epochs (the inspection
# command in upstream's README uses 50), and the contract level uses Adam 0.0005 with
# one-cycle to 0.01, as upstream graph_classifier.py does (experiments/
# graph_classification.py reuses the line-level 0.0002 -> 0.005).
#
# `lr` is the Adam argument and `max_lr` the one-cycle peak, as in upstream's calls.
# torch's OneCycleLR (defaults div_factor=25, final_div_factor=1e4, pct_start=0.3, cos)
# replaces the Adam value: the effective schedule starts at max_lr/25 and ends at
# max_lr/25/1e4. Line level: 0.0002 -> 0.005 -> 2e-8 (the start equals the paper's
# 0.0002). Contract level: 0.0004 -> 0.01 -> 4e-8, exactly what upstream
# graph_classifier.py runs; the paper's "0.0005 to 0.01" names the Adam argument.
REPEAT = 20
PROTOCOL = {
    "node": {"epochs": 100, "lr": 0.0002, "max_lr": 0.005},
    "contract": {"epochs": 50, "lr": 0.0005, "max_lr": 0.01},
}
ONE_CYCLE_DIV_FACTOR = 25.0          # torch default, as in upstream
ONE_CYCLE_FINAL_DIV_FACTOR = 1e4     # torch default, as in upstream


def effective_schedule(level):
    """(first, peak, last) learning rate that OneCycleLR actually applies."""
    peak = PROTOCOL[level]["max_lr"]
    first = peak / ONE_CYCLE_DIV_FACTOR
    return first, peak, first / ONE_CYCLE_FINAL_DIV_FACTOR


# Contract-level pooling (mandohgt/models.py): "authors" is upstream's released model,
# whose .tolist() pooling stops the gradient before the HGT layers; "differentiable"
# keeps the pooled embeddings on the autograd graph.
CONTRACT_POOLINGS = ("authors", "differentiable")
DEFAULT_POOLING = "authors"
# Contract-level readout: which nodes of a file the pooled embedding averages. "all" is
# upstream's (every node); "aligned" averages only the nodes that are also V0's (it leaves
# out the auxiliary nodes of AUXILIARY_NODE_TYPES), so graph variants are read out over the
# same nodes and differ only through message passing.
READOUTS = ("all", "aligned")
DEFAULT_READOUT = "all"

# Node types a graph variant may add for message passing only (semgraph). They are never
# scored and never targets: REVERT is the file-wide failure node of the legacy variants,
# EXC_EXIT and STATE_VAR the exceptional exits and storage locations of the newer ones.
AUXILIARY_NODE_TYPES = ("REVERT", "EXC_EXIT", "STATE_VAR")
# Function node types: upstream's merge gives the function nodes it reaches CONTRACT_FUNCTION
# or FALLBACK_FUNCTION and leaves the others FUNCTION_NAME. semgraph's corrections give every
# function node one consistent type, so a variant may move a function node within this group;
# it stays the same scored target.
FUNCTION_NODE_TYPES = ("FUNCTION_NAME", "CONTRACT_FUNCTION", "FALLBACK_FUNCTION")


# Buggy-F1 of MANDO-HGT with node-type one-hot features on source code: Table II
# (contract level) and Table III (line level) of the paper; averages over 20 runs.
PAPER_BUGGY_F1 = {
    "contract": {"access_control": 82.86, "arithmetic": 88.13, "denial_of_service": 89.33,
                 "front_running": 92.69, "reentrancy": 93.84, "time_manipulation": 95.68,
                 "unchecked_low_level_calls": 80.11},
    "node": {"access_control": 89.46, "arithmetic": 91.18, "denial_of_service": 86.81,
             "front_running": 94.02, "reentrancy": 92.59, "time_manipulation": 95.04,
             "unchecked_low_level_calls": 90.09},
}
