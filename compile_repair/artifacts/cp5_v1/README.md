# CP5 interim checkpoint

Modified by Codex. The input commit was `26f44492` under specification r2.22. This batch preserves completed preliminary audits, registry queries, receipts for 149 releases, real-graph regression tests and development probes. See the full [CP5_REPORT.md](../../CP5_REPORT.md).

| Check | Evidence |
|---|---|
| Self-comparison of 16,136 base graphs and historical naming status | `self_summary.json`, `self_scores.jsonl.gz`, `historical_status.json` |
| 9,144 units and project manifests, directories and pragmas | `measurement.json`, `measurement_units.jsonl.gz`, `measurement_verification.json` |
| D22, metadata authorization, exact D23 releases and hard limits | `authorization.json`, `registry_metadata_request.json`, `d23_download_request.json`, `d23/authorization.json` |
| Official metadata and stopping point | `registry_get_summary.json`, `registry_head_summary.json`, `d23/download.jsonl`, `d23/download.log`, `d23/transport_stop.json` |
| Parameter ranges awaiting confirmation | Wrapper settings in `optimizer_request.json` and `measurement.json` |
| Namespaces, additional sources and three repair paths | `project_probe.py`, `multi_input_probe.json`, `step_probes.log`, `implementation_checks/` |
| Individual results for 846 MANDO inputs | `mando_regression.py`, `mando_regression.jsonl`, `mando_regression.json` |
| Development and test splits and four development probes | `benchmark_inventory.json`, `dev_probes.jsonl`, `dev_probes.log` |
| Source count, earlier scorer, DFG references, SHA digests and documentation | `checkpoint_audit.json`, `checkpoint_doc_check.json`, `checkpoint_seal.json` |

Archives reside outside the working tree under `corpora/compile-repair-npm-cp5-v1/archives/`. The directory `compile-repair-local/cp5_v1/` contains run copies and individual tool outputs. The connection to URL 150 closed before an HTTP status arrived. Resumption of the remaining 23 downloads awaits the user’s decision. The entry point in `d23/download_remaining.py` checks authorization to resume, the original log SHA and every file already received. Evaluation of actual repair performance requires the complete release list and development policy.

The file `checkpoint_seal.json` records SHA256 digests for this checkpoint. Subsequent results receive separate records.

See `final_mando/summary.json` and `final_mando/rows.jsonl` for the final MANDO regression matching the current production file digests exactly. The entry points for full development, test and external primary-cause reruns are `run_benchmark.py dev`, `run_benchmark.py test` and `run_external.py`. This checkpoint checked only the syntax of those drivers. Execution requires the complete index of 172 releases. Test and external runs also read the policy frozen on development data. The final six document checks appear in `checkpoint_doc_final.json`.
