# MANDO-HGT reference nodes for MVD-HG

[Return to the handoff](HANDOFF.md)

## Purpose

The line model emits one value for each physical row. The comparison uses the
same node population as the MANDO-HGT V0 source graph. For each held-out file
and category, the evaluator translates predicted zero-based slots to one-based
lines once. A node is positive when any of its source rows belongs to this
predicted set. Its independently stored binary label comes from the intersection
with the benchmark annotations. Each eligible node is counted once. Repeated
spans, inherited copies, function entries and nodes with empty source mappings
all retain their own identities. REVERT, EXC_EXIT and STATE_VAR are auxiliary
SemGraph nodes and are excluded. The projected score is a node Buggy-F1 for the
common benchmark. In particular, a function node can match two different lines
inside its body. A change in the projected F1 can go in either direction.

## Rebuild on Linux x86-64

Use the [method checkout](README.md) with both [checkout.paths](checkout.paths)
and [reference.paths](reference.paths). Run from the repository root. The
reference job has its own CPU environment. It needs Git, curl, a C compiler and
uv. The pinned Python 3.8 environment builds the pysha3 extension. Use an
isolated work directory per independent checkout.

```bash
method=baselines/deep_learning/shared/mvd_hg
export MVD_WORK="$PWD/runs/mvd_hg"
bash "$method/run.sh" reference A
bash "$method/run.sh" reference B2R
```

The normal `prepare` command includes these checks. To rebuild a single
category, append its full key, for example `reference A denial_of_service`.
For B2R, the first run uses the registered upstream revisions and the compiled
view. The exporter checks every source digest before parsing. The file-category
split controls membership. In particular, B2R has 1,909 positive contract rows,
of which 1,891 have eligible line supervision.

| Variable | Meaning |
| --- | --- |
| `MVD_WORK` | Defaults to `runs/mvd_hg` under the repository. Contains the isolated `reference-venv`, verified `solc` folder and exported `reference` files. |
| `MVD_REF_WORKERS` | Number of CPU processes for fresh geometry. Defaults to 2. Use 1 under memory pressure. |
| `MVD_REF_PYTHON` | Optional absolute path to an already provisioned interpreter. See the package pins in [build_reference.sh](build_reference.sh). |
| `MANDO_DATA_DIR` | Parent directory of the pinned B2R source checkouts. Defaults to `$MVD_WORK/data`. |
| `MVD_REBUILD_REFERENCE=1` | Recompute fresh geometry even if a verified export exists. The normal cache path checks source bytes, sizes, membership, labels, ids and the frozen population. Supplying `MVD_V0_WORK` always re-reads the merged graph. |
| `MVD_FETCH=0` | Skip B2R source checkout updates when the verified inputs are already present. Compiler and environment setup remain separate. |
| `MVD_DATA_ROOT` | Optional local data parent containing `A/<category>/<name>` or `B2R/<category>/<name>`. The source SHA-256 checks still apply. |
| `SOLC_DIR` | Optional source of verified `solc-<version>` binaries. Missing releases are fetched and checked against the repository pins. |
| `MVD_V0_WORK` | Optional trusted MANDO-HGT work directory containing existing category-labelled V0 graphs and source files. |

The fresh path verifies the vendored
[CFG generator](../../../../mandohgt/upstream/process_graphs/control_flow_graph_generator.py)
against the upstream Git blob. It calls the generator once per eligible source.
The [call-graph merge](../../../../mandohgt/upstream/process_graphs/combination_call_graph_and_control_flow_graph_helper.py)
adds edges and retypes function nodes without changing their source positions,
labels or multiplicity. The exporter can therefore use the CFG positions before
this merge. Dataset A uses the author compiler set and its 0.4.25 fallback.
B2R uses its pinned compiler per file and the
[strict parser](../../../../mandohgt/b2r_parser.py).

## Using an existing V0 work directory

Set `MVD_V0_WORK` to the parent of `graphs` for A or `graphs-B2R` for B2R,
then invoke the same reference command. The expected suffix below either root
is `category/experiments/ge-sc-data/source_code/<category>/buggy_curated/`.
The directory must include the original source files, `manifest.json` and
`cfg_cg_compressed_graphs.gpickle`. B2R also requires `parser_audit.json`.
Only use a trusted local build. The loader checks metadata, source hashes, the
graph digest, graph dimensions and category membership before accepting the
population. A missing source, partial build or mismatch stops the export.

## Coordinate and identity checks

- Physical rows equal the number of LF bytes plus one when the nonempty file
  lacks a terminal LF. CRLF contributes one row boundary. Blank rows are retained.
- Crytic-compile 0.2.0 maps an exclusive end-of-file offset to row N+1, including
  for files without a terminal newline. Only this final sentinel is removed from
  a node mapping. The node remains scored. Other out-of-range coordinates fail.
  Counts by filename appear in `eof_sentinel_nodes`.
- The shared A annotations differ from the archived HGT snapshot in one UL
  entry. Both source copies for that entry contain the same bytes. The benchmark
  keeps row 44 and the snapshot uses row 45. The exporter permits that known
  difference only where the metadata records it, reconstructs the target from
  the benchmark and counts changed node labels in `corrected_node_labels`.
  There is no dataset-wide adjustment.
- B2R must also reproduce the per-category direct-statement hashes, counts
  and file lists in the [strict audit](../../../../semgraph/reference/b2r-line-strict.json).
  This check restricts itself to expression or IR statements for compatibility
  with that audit. The score still uses all eligible V0 nodes.
- Each `reference/<dataset>/<category>.json.gz` includes one entry per file,
  its source SHA-256, physical row count and triples of node id, row list and
  target. The `files_sha256` covers that exact payload. Numeric ids may change
  when combining graph partitions. The independent [population pins](reference.sha256)
  hash each sorted filename and the sorted multiset of row-list and label pairs,
  retaining all duplicates. Both fresh and reused graphs must match the pins.
  A mismatch requires investigating the source, compiler, parser and label
  version. Never regenerate pins just to silence a mismatch.

## Evidence from the CPU validation

The pinned [MANDO-HGT source repository](https://github.com/MANDO-Project/ge-sc-transformer/tree/f791a855cd58b52420c7690200a90a415a449e1c/experiments/ge-sc-data/source_code)
contains GAE, LINE and node2vec matrices under `gesc_matrices_node_embedding`.
For each A category the three matrix headers in
`matrix_<feature>_dim128_of_core_graph_of_<category>_cfg_cg_buggy_curated.pkl`
had exactly as many rows as the fresh V0 export. All 21 counts agreed.
This establishes population size only. The authors also released a
[DoS graph copy](https://github.com/MANDO-Project/ge-sc-transformer/blob/f791a855cd58b52420c7690200a90a415a449e1c/experiments/ge-sc-data/source_code/denial_of_service/buggy_curated/cfg_cg_compressed_graphs.gpickle%20copy)
with SHA-256 `bd57d37f3d386fe47e98b36d187fc0509e66e110dd53c8c16b9974fa89f029b3`.
Reading this graph with a temporary manifest reproduced the full scoring
population of 13,968 nodes, including 7,339 positives. The files, coordinates,
labels and multiplicities agreed after removal of eight EOF sentinels.
Serial and two-worker CPU rebuilds also agreed on the export checksum.

The table uses file-category pairs. A covered annotation is an original
file-line key present in at least one scored node, including function nodes.
These are reference coverage figures, independent of model performance.

| Dataset | Category | Files | Nodes | Positive nodes | Covered annotations | EOF sentinels |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| A | AC | 57 | 13,014 | 5,927 | 4,139 / 4,191 | 4 |
| A | AR | 60 | 17,372 | 9,672 | 7,287 / 7,815 | 9 |
| A | DoS | 46 | 13,968 | 7,339 | 5,758 / 5,758 | 8 |
| A | FR | 44 | 22,824 | 16,170 | 16,982 / 17,024 | 8 |
| A | RE | 71 | 18,898 | 11,239 | 8,900 / 8,937 | 9 |
| A | TM | 50 | 16,765 | 9,406 | 5,906 / 5,978 | 15 |
| A | UL | 95 | 17,756 | 5,416 | 2,433 / 2,433 | 39 |
| A | Total | 423 | 120,597 | 65,169 | 51,405 / 52,136 | 92 |
| B2R | AC | 149 | 66,527 | 8,309 | 6,110 / 6,162 | 93 |
| B2R | AR | 730 | 173,911 | 15,663 | 9,650 / 10,228 | 554 |
| B2R | DoS | 251 | 137,239 | 11,851 | 8,081 / 8,081 | 224 |
| B2R | FR | 120 | 71,778 | 20,894 | 21,436 / 21,506 | 85 |
| B2R | RE | 186 | 117,211 | 15,256 | 12,496 / 12,547 | 146 |
| B2R | TM | 250 | 94,651 | 11,693 | 6,700 / 6,774 | 199 |
| B2R | UL | 205 | 71,120 | 6,655 | 3,181 / 3,183 | 142 |
| B2R | Total | 1,891 | 732,437 | 90,321 | 67,654 / 68,481 | 1,443 |

## Replaying the coordinate checks

After both sets of references are present, run the following from the repository
root. Set `MVD_REFERENCE_AUDIT=A` or `MVD_REFERENCE_AUDIT=B2R` to check one set.
If you use `MVD_REF_PYTHON`, substitute that interpreter for the default path.

```bash
export MVD_WORK="${MVD_WORK:-$PWD/runs/mvd_hg}"
MVD_REFERENCE_AUDIT=1 "$MVD_WORK/reference-venv/bin/python" -m unittest -v \
  baselines.deep_learning.shared.mvd_hg.test_reference
```

The audit treats the annotated rows as synthetic outputs, converts them to
zero-based slots and replays the row-to-node transformation. Two controls shift
each slot by one in either direction, dropping slots outside the physical file.
The counts below show how many node labels disagree with the reference. They
measure coordinate sensitivity, independently of training or detection quality.

| Dataset | Shift −1 | No shift | Shift +1 | Files without any positive node |
| --- | ---: | ---: | ---: | ---: |
| A | 17,381 | 0 | 3,995 | 0 |
| B2R | 25,470 | 0 | 10,100 | 1 |

The B2R file without any positive node belongs to front running. It stays in
the evaluation. A total of 25 B2R entries have no direct statement overlap.
Of those entries, 24 still have positive nodes elsewhere in the graph. The
strict statement audit matched all seven category digests and covered 33,102
annotated rows. A row outside every scored node cannot yield a true positive
under this protocol. Report these coverage limits alongside the projected score.
