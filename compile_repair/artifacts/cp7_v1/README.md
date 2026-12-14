# CP7 evidence. RAG knowledge base (modified by Claude, 2026-11-26)

See PROMPTS r2.36 §4.7 for the specification and docs/CHANGE_LOG.md §83 for the record. K1, K3 and all tests were completed in the cloud. Codex ran the full K2 evaluation once locally (local procedure in §4.7). Results appear below. CP7 is complete.

## Implementation

- `rag/knowledge.py` builds K1 documentation (split each supported version's `docs/*.rst` into sections by heading, merge byte-identical sections across versions and record version membership), the K2 library index (one entry per Solidity file in the sealed CP5 index, keyed by declared symbols and published import paths) and K3 repair memory (successful pipeline repairs involving changes, keyed by templates and categories of eliminated errors, grouped by project and free of dataset labels). The `message_template` function retains only terms and type names appearing in the documentation and replaces other quoted values with `<id>`. Storage uses JSON Lines sealed with SHA-256.
- `rag/retrieve.py` first retrieves exact key matches from each source (K1 terms, K2 symbols or import paths, K3 templates or categories), then fills the remaining positions up to k with BM25 (k1=1.2, b=0.75, title term weight 3, light stemming). K1 restricts documentation to the query version. K2 requires the file's pragma range to include that version. K3 excludes the query's own project group. A K3 query without a group raises an error.
- `evaluation/report.py` provides the K1 reference knowledge table `K1_TRUTH` (specified from the documentation before the first retrieval), CP4 sample queries, hit rates and selection of k.
- The non-test file count increased from 20 to 23 (rag/ package, already listed in PROMPTS 3.10). The suite `tests/test_cp7.py` contains 15 cases.

## K1 sources

The script `fetch_docs.py` performs a blobless clone of ethereum/solidity and exports 4,621 .rst files under `docs/` from tags for the 92 supported versions (0.4.12–0.8.38, matching the production compiler manifest). The file `k1_docs_manifest.json` records each tag's commit, docs tree ID and file hashes. The documents themselves are excluded from commits (upstream GPL-3.0, local research use). Consolidation yielded 3,791 sections and a vocabulary of 202 terms drawn from cheatsheet, units-and-global-variables and the breaking changes for each version.

## K1 benchmark (first error line from CP4 samples, k1_benchmark_cloud.json)

Queries used only the recorded first error line, category and version (selected or environment version, otherwise the latest version in the series). Of 11,858 included samples, 3,170 belonged to operators without K1 reference knowledge because they required project or library context or lacked a documented explanation. For 200 samples, the documentation for the relevant version lacked the correct section. The remaining 8,488 were scored. Development choices (stemming, heading weights, removing boilerplate example lines and adding “version pragma” to `F:` errors) were assessed exclusively on dev. Test ran once.

| Split | Samples | hit@1 | hit@3 | hit@5 | hit@10 |
|---|---|---|---|---|---|
| dev | 1,771 | 0.245 | 0.744 | 0.814 | 0.826 |
| test | 6,717 | 0.245 | 0.754 | **0.826** | 0.835 |

Select the smallest k achieving 95% of the dev hit rate at k=10. This gave **k=5**.

By operator, test hit@5 was 1.0 for the five version pragma categories, ABI coder, NatSpec, visibility, standard JSON and io_error, 0.80 for missing_relative_file, 0.23 for duplicate_definition and 0.0 for type_error_other. Templates were highly repetitive. The 8,488 samples comprised only 67 distinct (operator, template, version) combinations. The 960 queries with distinct complete first lines had hit@5 of 0.46. Nearly all misses involved type_error_other (329) or duplicate_definition (188). The designated reference section for type_error_other was “Control Structures” in control-structures, which documents that non-Boolean values do not convert to Boolean. Retrieval returned related sections such as “Implicit Conversions”. This limitation was retained and the reference table was left unchanged after testing.

## K3 benchmark and leave-one-project-out evaluation (k3_benchmark_cloud.json)

The memory drew on successful repairs involving changes among 550 real CP6.3 units and 319 real CP6.5 units in the cloud (625 combined). It contained 72 records from 59 projects. Each record's pre-repair error served as its query. A hit required a record from another project with the same set of repair steps.

| Check | Result |
|---|---|
| Scored queries | 71 |
| hit@1 / hit@5 / hit@10 | 0.859 / 0.930 / 1.0 |
| Retrieval of memory from the query project | 0 occurrences across all queries at k=10 |
| Retrieval for a project when memory contained only that project's records | 59/59 empty results |

The small sample demonstrates the mechanism only. A larger K3 will accumulate through agent runs in CP8 and undergo the same two checks.

## K2 (full local evaluation, local/k2_benchmark_local.json and local/k2_run.json)

The script `k2_benchmark.py` takes mutation.json from 114 CP4.1 samples with missing packages (unresolved_package_import). Each removed file yields one query containing only the import path still used in the damaged source and the version. A hit requires a file with the same package and path from any release. A separate measure counts releases whose file is byte-identical to the removed file. Codex ran the benchmark at commit f3cbf712 with the complete CP5 index (20 packages, 172 releases, 13,073 files, index_sha256 a02cc091…). Cloud verification confirmed matching script and output hashes.

| Criterion | Queries | hit@1 | hit@3 | hit@5 |
|---|---|---|---|---|
| Same package and path (test) | 398 | 0.977 | 0.977 | 0.977 |
| Same package and path (dev) | 23 | 1.0 | 1.0 | 1.0 |
| Release with byte-identical file (test) | 202 | 0.668 | 1.0 | 1.0 |
| Release with byte-identical file (dev) | 4 | 0.0 | 1.0 | 1.0 |

For 215 queries, no indexed release contained a byte-identical copy of the removed file. These queries contributed only to the first criterion. All 9 misses came from @openzeppelin/contracts-ethereum-package. The paths exist in the index and the exact key returns only files matching that package and path. Thus the version filter must have excluded every release because their pragmas disallowed the sample version. This exclusion intentionally prevents retrieval of files incompatible with the selected compiler. Byte-identical releases ranked 1 less often because several releases at the same path tied in score and were ordered by ID. All were retrieved at k=5.

## Cloud verification

| Check | Result |
|---|---|
| Production tests | 1,313 passed / 6 skipped (production_tests_cloud.json, compared with 1,298 / 6 in CP6.5) |
| Pipeline | Unchanged. No MANDO regression rerun was required. |
| Cost | 0, with no LLM calls |
