# Handover for Claude's five-run MANDO-HGT experiment

- Source repository cappuccinnuo/ge-sc-llm-private, branch mandohgt.
- Pinned commit 8acd68606d09ada10081fcd80ace28c7904545d8.
- Separate working directory /home/zhao/SmartContract/ge-sc-llm-mandohgt.
- Existing environment /home/zhao/miniconda3/envs/mando. The user requested reuse of the MANDO-LLM environment.
- Scope limited to source code. Seven categories × two levels (node and contract) × five repetitions per category and level, totaling 70 runs.
- Parameters: node 100 epochs, contract 50 epochs, --repeat 5, --seed 1 (default), --labels authors (default).
- Each run initializes the model anew. Setting repeat=5 does not explicitly assign seeds 1–5 to successive runs.
- Preserve the original authors' code and Claude's wrappers.
- Baseline b_paper_range_seed1_20261129_v1 comprised 14 runs across seven categories and two levels with seed=1. See baseline_comparison_input.json for metrics and input hashes.

## Progress

1. The branch was fetched and pinned, and a separate worktree was created.
2. The system Graphviz development libraries and uv were installed.
3. Installation of the new Python 3.8 environment was stopped at the user's subsequent request. Downloaded files were retained.
4. Two direct dependencies and one transitive dependency were added to the original mando environment. Existing package versions were unchanged.
5. The authors' graph construction module and both training entry points imported successfully. CUDA detected the RTX 3050 Laptop 4GB.
6. The command python -m mandohgt fetch is running. Graph construction, verification and formal training have yet to begin.

## Execution protocol

Start offline training in tmux only after completing all network-dependent steps and obtaining all checks passed from verify. Model training and report generation use only local files. GitHub publication requires network access. Windows automatic sleep and hibernation timeouts were verified as 0 on AC and battery power. On any failed step, save the original logs and stop. Apply CPU fallback only under the CUDA failure/OOM conditions specified in advance by the user.

Logs and status are recorded in execution.json and per-stage .log/.exit files. Official results use Claude's native report.json, run.json and test_report.json.

The tmux session mandohgt-repeat5-20261129 was created to await successful completion of fetch, then run build → verify → node and contract training with --repeat 5 each → report → comparison with prior results. Stop on any failed step. Fall back to the CPU only on CUDA OOM under the original instructions. Publishing the results branch requires network access.

Online preparation finished. Fetch exited with code 0, the authors' commit matched, vendored files showed no differences and SHA256 verification passed for all 20 compilers. Graph construction is underway. The remaining graph construction, validation, training and reporting can proceed offline. See offline_readiness.json.

Formal training and reporting finished, with 14 groups of 5 runs each, totaling 70 runs. The files report.json, comparison.json and COMPARISON.md were generated. Publication of the results branch awaits connectivity.

Additional verification confirmed 70/70 runs on the RTX 3050. Each of the 14 original test_report.json files contained 5 records. Recalculated means and sample standard deviations matched report.json. Every stage exited with code 0 and the source was unchanged. Training took approximately 62 minutes and graph construction approximately 19 minutes 43 seconds. No independent recalculation from individual checkpoints is claimed. The authors' implementation overwrites earlier weights and retains only the final weights.

---

English translation by Codex, 2026-12-13. The entries above describe historical work. This translation does not change the experiments, training code or measured results.
