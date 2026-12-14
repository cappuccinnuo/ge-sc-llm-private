# NS-P9 reproduction and artifacts (Codex)

This read-only synthesis covers 450 existing formal fits. It introduced no formal training, inference, LLM calls or new features. Original spelling (original) defines the primary view. The four tasks are reported separately, with best as the primary checkpoint and last as secondary.

## Execution environment

WSL Ubuntu22.04；mando Python3.7.12 / PyTorch1.8.1 / DGL0.6.1。
Execution used CPU with an empty CUDA_VISIBLE_DEVICES and 2 OMP/MKL threads.
TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64。
New artifacts remain in WSL. No model or run caches were written to drive C.

## Commands used for the accepted results

Run from the repository root.
    python -B -m scripts.node_sem.summary --out scripts/node_sem/artifacts/summary_NS_v1/collection_attempt3
    python -B -m scripts.node_sem.summary_cases
    python -B -m scripts.node_sem.summary_edges
    python -B -m scripts.node_sem.summary_report

The commands refuse to overwrite existing directories or files. Do not repeat them in a completed directory. This record documents the stages that produced the accepted results. For reproduction, use a separate root and execute every stage in order without changing stage names. Report generation also rejects overwrites, so start with a separate working tree.

Accepted intermediate data are in collection_attempt3, cases_attempt2 and edge_review. Machine-readable tables are in reports. NODESEM_REPORT.md is at the root of scripts/node_sem. The top-level complete.json records final completion. The report_complete.json file covers only report generation.

The files collection_attempt1_failure.json, collection_attempt2/failure.json and cases/failure.json preserve three integration failures during development of the aggregator. These did not affect earlier models, graphs, labels or predictions. They represent neither formal training failures nor new seeds. Failed directories are excluded from accepted results.

## Verification

- SHA checks covered each frozen plan/seal, successful receipt, report reference and source of inputs and facts. Missing or mismatched entries were rejected.
- Repeated records of the four source metrics, equally weighted means and sample standard deviations were compared bitwise in binary64. For supplementary original-label rows, the frozen validate_records procedure retained the four required metrics. Additional source confusion matrices were excluded from format comparisons.
- The records include 900 primary metric entries and 660 repeated references. The wide table of 104 positive cases agrees with the paired tables containing 104 N-C1 and 312 N-C2 records.
- Exact AST projection covered 21 persistent false negatives and 10 eliminated false positives. Source and graph coordinates appear in separate columns. STATIC decoding used the existing 245 dimensions without regeneration.
- Graph paths use frozen materialize. Forward F3 relations and reverse G3R message directions are reported separately. These paths do not establish executability or causality.
- The original Holm families, p-values and SciPy 1.7.3 version are retained. No new tests of significance were conducted.
- See verification for three regression suites, read-only checks of frozen 8H and verification of 354 source files.
- doc_check covered the new report and three appended documents. Existing prefixes remained byte-identical.

## Scope and limitations

The user approved listing S3m as unrun and retaining S4-noG at G0 with zero HGT layers. No additional training or substitutions were made.
The historical N-A weights remain deleted. Only predictions and receipts are available for citation. This stage makes no claim of reloading the weights.
Candidates for the next stage are S0o/S2/S4/S5/S6, subject to the user’s decision. The model, seeds and vulnerability categories do not expand automatically.
The final server experiments will run separately with sufficient GPU memory. The local RTX 3050 limit applies only to this development phase. Results will remain separate from the server batch.

## Final verification

The new read-only verification entry point is python -B -m scripts.node_sem.summary_verify. It also creates output exclusively. Independent checks covered 899 sources, node folds and identities, and earlier file prefixes. All 1353+2653+223=4229 final regression checks passed. NS-P9 added 12 tests. The 354 frozen 8H computation source files remained unchanged.

See [NODESEM_REPORT.md](../../NODESEM_REPORT.md) for the main report and source_inventory.json for the source inventory. Experimental outputs and synthetic unit tests are counted separately.
