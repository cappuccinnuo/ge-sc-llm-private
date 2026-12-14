# CP3.2 Input language, wrappers and version constraints

Modified by Codex. The baseline on `compile-repair` was `992bec094fb5c3b25a70612e611e203e16198075`. This batch stores only decisions, execution records, hashes, counts and diagnostic templates. External corpora are restricted to local read-only research. See CP3.2 in ../../CP3_REPORT.md and §39 in ../../docs/CHANGE_LOG.md.

| Reading order | Evidence |
|---|---|
| Initial halt under the original rule | input_census.py, input_gate.json, input_observations.jsonl.gz, explain_gate.py and decision_request.json. Checks covered 31,307 entries and identified 8 incorrectly excluded prior successes. |
| User decision | authorization.json records the request SHA and the response on 2026-11-22, translated as “Approve the three-way classification and the old and new reporting conventions.” |
| Production entry and replacements | classify_inputs.py, language_acceptance.json, language_classifications.jsonl.gz, input_results.jsonl.gz and replacement_provenance.json. Each of the 23 replacements records the source SHA, selected earlier result, new result file and its SHA. |
| Previous and revised statistics | aggregate.py, unit_attributions.jsonl.gz, failure_summary.json, non_solidity.json and unmeasured.jsonl.gz. The counts were 23 exclusions, 236 unmeasured units and 31,048 units measured by tools. All original unit identities are retained. |
| Versions and routes | version_blockers.json contains the intersection table, examples and top three version combinations. taxonomy.json and d6_cp4_final.json specify scope and order. |
| Checks | scope_check.json preserves the state before production changes. The file run_suite.py, three *_tests.json files and logs document the full suites. The files audit_results.py and verification.json cover rechecking earlier inventories and 221 raw diagnostics. The files doc_check.json and seal.json record document and batch file digests. |

Read the new language status directly from `language.status` in `language_classifications.jsonl.gz`. Filtering by `corpus=MANDO` yields 846 individual results. All 23 confirmed cases come from Trace on-chain. The 316 indeterminate cases comprise 8 prior successes, 72 prior failures and 236 earlier exclusions. None of the 236 exclusions had historical tool measurements. For units affected by version dependencies, an empty `parseable_blockers` list denotes `none` in the individual attribution. Other primary causes omit this field.

## Read-only reproduction

Run the following commands from the repository root. The scripts use exclusive creation. Direct temporary output to a new directory. The original local corpora, their pinned SHA digests and the CP3.1 archive paths are required. The original rule script deliberately exits with code 2 when the first criterion fails. Results are stored separately.

```bash
b=compile_repair/artifacts/cp3_2_v1
py=/home/zhao/miniconda3/envs/compile-repair-production/bin/python
mando=/home/zhao/miniconda3/envs/mando/bin/python
scratch=$(mktemp -d)
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 CUDA_VISIBLE_DEVICES=""
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
"$py" -B "$b/input_census.py" --out "$scratch"
"$py" -B "$b/explain_gate.py" --census "$scratch/input_gate.json" --out "$scratch/decision_request.json"
"$py" -B "$b/classify_inputs.py" --out "$scratch" --local "$scratch/input_results"
"$py" -B "$b/aggregate.py" --out "$scratch"
"$py" -B -m pytest -x -q -p no:cacheprovider compile_repair/tests --basetemp="$scratch/test_prod"
"$mando" -B -m pytest -x -q -p no:cacheprovider compile_repair/tests --basetemp="$scratch/test_mando"
"$mando" -B -m pytest -x -q -p no:cacheprovider scripts/DFG/dfg_v2/tests --basetemp="$scratch/test_dfg"
```

The production language check accepted all 21,223 previously successful inputs. The previous and revised denominators and raw tool records support verification of the statistical changes. Aggregation reads only saved diagnostics. The module suites also include earlier small compilation probes. A different temporary directory changes absolute paths in replacement references. Compare unit IDs, original input SHA digests, previous references, decisions and statistics. The file seal.json establishes individual file identities for the formal batch.
