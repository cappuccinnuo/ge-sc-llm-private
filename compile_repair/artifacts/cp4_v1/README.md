# CP4 Benchmark for Damage and Repair Scoring

This directory contains the sampling plan, per-sample observations, acceptance records, and execution scripts for PROMPTS r2.16 §4.6a. The starting commit was `06ad69c26fcb13c163a55333ab95738bfaf71fdd`. Read `CP4_REPORT.md` in the module root first. The run cost USD 0 and used the existing local production toolchain and list of trusted compilers.

## Tracing an Individual Sample from Aggregate Statistics

| Purpose | Files in this directory | Join keys and evidence |
|---|---|---|
| Verify base units, graphs, and reasons for exclusion | `base_summary.json`, `bases.jsonl.gz`, `base_exclusions.jsonl.gz` | `unit_id`, SHA256 digests of the entry point and ground-truth graph, and path to the original result |
| Identify project splits and available edit locations | `applicability.jsonl.gz`, `sampling.json`, `sample_plan.jsonl.gz` | Group, split, and version family for each unit, plus applicability and reasons for inapplicability by category |
| Inspect undamaged controls | `control_plan.json`, `controls.jsonl`, `control_acceptance.json` | SHA digests of the original and observed graphs, selected version and settings, and external sealing manifest |
| Inspect samples and both diagnostic rounds | `sample_receipts.jsonl.gz`, `benchmark_counts.json` | Join on `(operator, unit_id)`. Records distinguish the primary causes identified with the selected compiler and during the environment stage. Each stage retains the first line of diagnostic output. |
| Inspect the actual bytes edited | Receipt fields `mutation_path`, `mutation_sha256` | The manifest records the file, original byte range and SHA digest, file containing the replacement bytes and its SHA digest, and SHA digest of each file in the damaged dependency closure. The original materials and source code copies are restricted to local research. |
| Verify exact restoration | `inverse_scores.jsonl.gz`, `inverse_graphs.jsonl.gz`, `inverse_acceptance.json` | Verify inverse edits for each sample, then link the actual graph, D3 result, and inputs from the production tool by unit. Keep `affected_by_deletion` separate from the final `lost` value. |
| Inspect incorrect repairs and historical replay | `negative_probes.py`, `wrong_repairs.json`, `analyzer_history.json` | One manually written incorrect repair for each of the 22 source code or formatting operators, plus a benign graph with missing nodes. Historical records are checked separately against the SHA digests of the original results. |
| Verify scope, authorization, and deliverables | `authorization.json`, `design_review_request.json`, `execution_settings.json`, `acceptance.json`, `archives.json`, `seal.json`, `doc_check.json` | The seal covers numerical evidence, production code digests, execution scripts, and logs. Documentation checks are saved separately after the report is written. |

Each source sample has its own working directory. The archive contains only metadata approved for inclusion in the repository. The term `included` indicates that the intended primary cause was successfully induced. The term `resolved_by_environment` indicates that compilation and graph checks succeeded at the environment stage. The term `not_triggered` indicates that the observed attribution did not meet the operator's criteria. The protocol assigns each group to exactly one split. Use dev for subsequent development and test for reporting.

## Local Reproduction

Run the commands from the repository root. The fixed local CP3 corpus, historical results, and trusted compilers must already be available. The following example creates a fresh evidence directory and a new external working directory. Run each command only after the preceding command succeeds. Preserve the state of any failed run unchanged. Use `gzip -cd` to read the existing run records in this directory directly. See `archives.json` for digests of the raw byte streams for individual samples.

```bash
cd /home/zhao/SmartContract/ge-sc-llm-compile
batch=compile_repair/artifacts/cp4_v1
prod=/home/zhao/miniconda3/envs/compile-repair-production/bin/python
mando_py=/home/zhao/miniconda3/envs/mando/bin/python
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export CUDA_VISIBLE_DEVICES="" TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export CP4_OUTPUT="$(mktemp -d /home/zhao/SmartContract/compile-repair-local/cp4-receipts.XXXXXXXX)"
export CP4_SCRATCH="$(mktemp -d /home/zhao/SmartContract/compile-repair-local/cp4-run.XXXXXXXX)"
cp "$batch/authorization.json" "$batch/design_review_request.json" "$CP4_OUTPUT/"
set -e
"$prod" -B "$batch/prepare_bases.py"
"$prod" -B "$batch/controls.py"
"$prod" -B "$batch/plan_samples.py"
"$prod" -B "$batch/run_samples.py"
"$prod" -B "$batch/audit_samples.py"
"$prod" -B "$batch/inverse_scores.py"
"$prod" -B "$batch/negative_probes.py"
"$prod" -B "$batch/run_suite.py" production
"$mando_py" -B "$batch/run_suite.py" mando
"$mando_py" -B "$batch/run_suite.py" dfg
"$prod" -B "$batch/verify_results.py"
"$prod" -B "$batch/archive_receipts.py"
"$prod" -B "$batch/seal.py"
```

The caller supplies each directory. Output files are created in exclusive mode. The new directories allow comparison of sample selection and original file identities. Some receipts also record absolute execution paths, timing, and the order of concurrent writes. Accordingly, match independent batches by group, operator, unit, source or graph digest, and observed outcomes.

## Entry Points for Individual Samples

```bash
"$prod" -B -m compile_repair.cli benchmark --catalog "$batch/bases.jsonl.gz" --unit-id cp3_17264 --operator control --output "$CP4_SCRATCH/one-control"
"$prod" -B -m compile_repair.cli benchmark-score --request /path/to/score-request.json --output "$CP4_SCRATCH/one-score"
```

`benchmark-score` accepts a JSON object. Bind `truth_graph`, the optional `repaired_graph`, and the `original`, `damaged`, and `repaired` versions of each file to their actual bytes using `{"path": "...", "sha256": "..."}`. Use null for missing files. For each element in `files`, set `name` to the project-relative path in the graph. Use an empty string for a single file. The optional `damage_changes` and `repair_changes` use coordinates relative to the input of their respective stages. Each element contains `start`, `end`, `old`, `new`, and `step`. Represent byte objects as `{"encoding":"hex","data":"..."}`. Also supply the observed `solc_returncode` and the Boolean value `d3`. The tests in `compile_repair/tests/test_benchmark.py` include a complete, executable example request.

## Two Interruptions and Resumptions in This Batch

The initial migration test run stopped at the assertion requiring exactly 16 files. The user approved changing the exact count for CP4 to 17 and adding an assertion that `evaluation/benchmark.py` exists. This directory retains the original log. The log for the successful production environment run is in `test_continuation/`. The mando and DFG results use their respective initial run logs.

The first exact restoration run retains its failure status in `inverse_acceptance.json`. The read-only investigation with `investigate_restoration.py` identified the IPFS digest embedded in the creation bytecode as the sole difference between the two observed graphs, as documented in `restoration_identity_request.json`. The approval in `restoration_identity_authorization.json` applies only to the state at this interruption. The command `resume_inverse.py --probe` first verifies the working copy byte for byte at the source path used for the historical compilation, invokes the original production compilation entry point, and writes the results to a new external directory. The run proceeds with `--continue` only after the probe confirms identical graph bytes and scores. The historical working file is verified before and after each single-file invocation. Whenever an existing control graph must be reused, its receipt and hash are verified.

Join the final inverse scores on `(operator, unit_id)`. Select the rows from the initial `inverse_scores.jsonl.gz` file with `score.exact=true`, then include all rows from `identity_continuation/scores.jsonl.gz`. The original file still contains the failed cases from the first run. The corresponding sets of graph receipts are in `inverse_graphs.jsonl.gz` and `identity_continuation/graphs.jsonl.gz`, respectively. The script `verify_results.py` checks uniqueness, key sets, per-sample graph and edit digests, and the scope of the authorization to resume. Open the 506-row stratification table `strata.tsv` directly in a spreadsheet application.

Run the following read-only check from the repository root to verify the delivered files without invoking solc. Verification of source files and graphs outside the repository still requires the original local materials.
```bash
python -B - <<'PY'
import hashlib, json
from pathlib import Path
p = Path("compile_repair/artifacts/cp4_v1")
seal = json.loads((p / "seal.json").read_bytes())
for name, record in seal["artifacts"].items():
    assert hashlib.sha256((p / name).read_bytes()).hexdigest() == record["sha256"], name
for name, digest in seal["implementation"].items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == digest, name
print(len(seal["artifacts"]), "evidence files verified")
PY
```
