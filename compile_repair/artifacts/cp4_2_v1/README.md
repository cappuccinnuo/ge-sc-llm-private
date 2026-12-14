# CP4.2 Graph Scoring for Ordinary Repairs

Codex was the AI system responsible for the changes. The input commit was `30df6664`, and the governing specification was PROMPTS r2.18 §4.6c. The experiments ran from the repository root on a local CPU using the production installation of Slither 0.11.6 and the frozen solc compilers. All physical source files and compiler outputs reside outside the repository under `/home/zhao/SmartContract/compile-repair-local/cp4_2_v1/`.

## Interpreting a score

`raw` stores the score computed from the original instruction text. For ordinary repairs, the procedure checks TMP, REF, and TUPLE definitions and uses only in retained nodes with corresponding offsets. Verification requires agreement on all other node facts, identical instruction types and operands, and a one-to-one mapping in both directions within each family. It also rules out name collisions with identifiers and decoded literals across all original and repaired source files. A single mismatch preserves the raw score for the entire case, with the reason recorded in `counter_correspondence`. A node that actually moves counts as a loss at its original location and an addition at its new location.

The user approved retaining the CP4.1 whole-graph findings for the original file migrations while also recording the correspondences inferred solely from retained nodes. In 61 existing cases, the raw and whole-graph scores differed on the lost count. For example, the respective counts for `cp3_15136` were 17 and 0. [Migration decision](authorization.json) · [All differences](migration_review.json)

## Recomputing scores for the sealed data

- For each case, `rescore.py exact` reads the graphs, edits, original and working copies, and successful compilation records after verification of their cryptographic hashes. All previous scoring fields matched exactly for 14,196/14,196 samples. All retained-node correspondences had status identical. [Individual results](exact.jsonl.gz) · [Summary](exact_summary.json)
- For all 114 migrations, the raw scores, whole-graph scores, and verification proofs within the original scope matched their previous values. Considering only retained nodes, 58 cases had status identical and 56 had status verified. At row 5, the initial summary showed a count of 111 in the original proof and a current count of 112. A review of the first batch of 21 cases found that 7 also contained unchanged TUPLE names that were outside the counting scope at the time. The second review used the 5 rows already generated and added the remaining 109 rows. It reconstructed the historical counts for the initial batch and retained the current counts as well. The comparison covered every scoring metric. [Individual results](migrations_final.jsonl.gz) · [Basis for the counts](migration_summary.json)
- Using the sealed CP4 source-code operators, edits, and actual graphs, `negative.py` rescored 22 incorrect repairs and 1 control with a missing node. It detected all of them. New tests cover incorrect TMP operands, swaps of result names alone, and scoring of retained nodes when a file rename coincides with missing nodes. [Incorrect repairs](negative.json) · [Review fixture](review_fixture.json)
- The three final test suites ran from the repository root using the respective Python interpreters in the two environments, with caching disabled and separate temporary directories for output. In production, 1,073 tests passed and 6 were skipped. In mando, 608 passed and 471 were skipped. For DFG v2, 2,653 passed with 9 warnings. The production suite included all 253 existing CP4.1 cases. The scope file documents additions and deletions by function and the verification of 354 frozen DFG references. [Regression records](final_tests/) · [Code scope](final_scope.json)

## Function relocation experiment

With the seed fixed at 20261122, the procedure sampled dev units from the corpora in round-robin order, using seeded unit hashes to determine the ordering. It excluded functions already at the beginning of the contract body, constructors, and definitions without actual IR. The selected units, file locations, functions, hashes of the original bytes, compilers, and settings were sealed before compilation. The repair map recorded only two edits, a deletion and an insertion. [Original sample](move_plan.json)

In the first run, case 60, `cp3_27168`, failed under solc 0.4.25 because the function’s NatSpec parameter comments remained at the original location. Of the 200 cases, 45 involved such comments. The user approved reusing 46 valid receipts and processing 154 cases in a separate directory using complete declarations. These included 13 cases that passed the first run but required the comments to move with the functions. The source selection and compilation settings remained unchanged. [First stopping point](move_stop.json) · [Authorization](natspec_authorization.json)

The creation bytecode did change in case 76. The user agreed to retain such samples in the denominator and use the scores measured when the graphs were generated. A separate receipt records both Keccak-256 digests. In case 79, the variable names for three Yul switch statements incorporated the starting byte offsets in the source. The move left two newline characters behind, shifting three unchanged source spans in another function forward by two bytes each. The review covered the graphs, source code, and name construction logic in the installed version of Slither. A perfect score was obtained only after alignment in a diagnostic copy. The official record retains 616/622. The file `moves_accepted.jsonl` contains 78 cases, and `unexplained_move_stop.json` stores case 79 separately. Verification of each case covered receipts and graph hashes from both tools. [Creation bytecode authorization](literal_authorization.json) · [Creation bytecode diagnostics](literal_rest_of_graph.json) · [Yul diagnostics](observed_yul_positions.json)

## Local verification

Run the following commands from the repository root to verify these 79 receipts. The commands only read existing records. See `final_tests/*_tests.json` for the actual commands, separate temporary paths, and exit statuses for the full production, mando, and DFG test suites. Specify new temporary paths when rerunning the tests. The historical manifest preserves the order and sampling seed. Verification requires access to the same external files because the earlier results used the absolute source paths in effect at the time.

```bash
export PYTHONPATH="$PWD" PYTHONDONTWRITEBYTECODE=1
q=compile_repair/artifacts/cp4_2_v1
pp=/home/zhao/miniconda3/envs/compile-repair-production/bin/python
mp=/home/zhao/miniconda3/envs/mando/bin/python
"$pp" -B "$q/checkpoint_79.py"
# Module regression tests in both environments and the frozen DFG v2 regression suite
"$pp" -B -m pytest -x -q -p no:cacheprovider compile_repair/tests
"$mp" -B -m pytest -x -q -p no:cacheprovider compile_repair/tests
"$mp" -B -m pytest -x -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
```

## Final results for all 200 cases

All 200 function relocations in the fixed dev sample compiled and passed D3. In 198 cases, retained nodes, CFG edges, and calls all matched exactly. The literal kept score was below 1 in 81 cases. After verification, scores remained below 1 in two cases. In 1 case the embedded creation bytecode changed, and in 1 case a Yul source start offset changed. All low scores contributed their measured values to the aggregate, with all 200 cases in the denominator.

The sample covered 87 project units. Case counts by corpus were DAppSCAN 44, MANDO 44, SOChecker 21, Trace_CVEs 5, Trace_on_chain 43, and Trace_repo 43. Verification of generated names yielded the statuses identical for 119 cases, verified for 79, and rejected for 2.

| Unit | Verified difference | Retained nodes | CFG edges | Calls |
|---|---|---:|---:|---:|
| `cp3_00291` | Creation bytecode digest | 261/264 | 247/247 | 132/133 |
| `cp3_21529` | Source start offset in Yul names | 616/622 | 592/592 | 244/244 |

Execution proceeded in order through the initial run, the limited rerun for NatSpec, the run following confirmation of the creation bytecode discrepancy, and the final 121 cases starting at case 80. The file `moves_completed.jsonl` contains all 200 receipt rows and the actual scores for each case. The entry point for case-by-case verification is `final_audit.py`. This script creates the acceptance file in exclusive mode. The source files outside the repository and the graphs for both sides remain at the paths specified in each receipt. The earlier read-only commands can still verify the first 79 historical cases. Run the following read-only command from the repository root to verify every artifact and deliverable registered in the final seal file.

```bash
python3 -B - <<'PY'
from pathlib import Path
import hashlib, json
module = Path('compile_repair')
batch = module / 'artifacts/cp4_2_v1'
seal = json.loads((batch / 'seal.json').read_bytes())
for root, records in ((batch, seal['batch_files_excluding_seal']), (module, seal['deliverables_sha256'])):
    for name, expected in records.items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
print('CP4.2 hashes verified')
PY
```

[Receipts for all 200 cases](moves_completed.jsonl) · [Byte-level or source-span evidence for the exceptions](measured_differences.json) · [Summary](acceptance.json)
