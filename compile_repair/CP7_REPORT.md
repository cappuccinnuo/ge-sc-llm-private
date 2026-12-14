# CompileRepair CP7 report on the RAG knowledge base (modified by Claude on 2026-11-26 and documented during the 2026-11-27 review)

See PROMPTS r2.36–r2.37 §4.7 for the specification, docs/CHANGE_LOG.md §§83–84 for the record and artifacts/cp7_v1/ for evidence.

## Implementation
- New `rag/knowledge.py` builds K1 from `docs/*.rst` for 92 supported version tags, splitting by headings and merging identical sections across versions. K2 indexes each file in the sealed CP5 library index. K3 stores successful repairs grouped by project without dataset labels. The `message_template` retains only documentation terms. The stores are sealed JSON Lines files.
- New `rag/retrieve.py` uses exact keys followed by BM25 for each source (k1=1.2, b=0.75, title weight 3, light stemming). K1 filters by version, K2 by pragma and K3 enforces leave-one-project-out retrieval.
- `evaluation/report.py` covers `K1_TRUTH`, fixed before the first retrieval, sample queries, hit rates and selection of k.
- `tests/test_cp7.py` contains 15 tests. The expected file count in `tests/test_cp1_1.py` increased from 20 to 23.
- No deviations from PROMPTS were recorded.

## Empirical checks

| Check | Observation | Source |
|---|---|---|
| K1 (first line of each CP4 sample, test size 6,717) | hit@5 of 0.826 with k=5 selected on dev. The 960 distinct queries yielded hit@5 of 0.46 | artifacts/cp7_v1/k1_benchmark_cloud.json |
| K2 (full local run, 114 samples and 421 queries) | Test hit@5 of 0.977 for the same package and path. Hit@3 of 1.0 for byte-identical releases | artifacts/cp7_v1/local/k2_benchmark_local.json (Codex, commit 951b4db7) |
| K3 (72 cloud records from 59 projects) | hit@5 of 0.93, 0 same-group returns and empty results in 59/59 single-group isolation checks | artifacts/cp7_v1/k3_benchmark_cloud.json |

Most misses involved type_error_other, for which the accepted section was narrowly defined, and duplicate_definition. Intentional pragma filtering accounted for 9 K2 misses.

## Testing and development
Production tests recorded 1,313 passes and 6 skips (artifacts/cp7_v1/production_tests_cloud.json). Corrections on dev addressed first-line `Error:` parsing, pragma boilerplate in code examples and unintended inclusion of documentation for 0.8.39.

## Archiving and reproduction
- Retrieve K1 with `python -B compile_repair/artifacts/cp7_v1/fetch_docs.py <working_directory> <documentation_root> <manifest> <versions...>`. The `k1_docs_manifest.json` file records commits, directory trees and file hashes. Documentation files are excluded from commits.
- Benchmark with `k1_benchmark.py`, `k2_benchmark.py` and `k3_benchmark.py`. Usage appears at the start of each file.

## Status and next step
CP7 is complete. CP8 follows.
