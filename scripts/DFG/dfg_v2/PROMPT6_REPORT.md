# Prompt 6: dependence correctness verification results

Date: 2026-10-25. Implementation, independent review and documentation by Codex. Branch: dfg-v2.

This phase completed the verification tools and required artifacts. It identified 1 gap in L1 coverage and registered it as input to Prompt 6b. L1/L2/L3, the pipeline, HGT, tokenizer, graphs, labels and training logic remained unchanged. This report establishes neither universal Oracle agreement nor verification of full Solidity semantics.

## Versions and independence of verification

Starting point: f5e1260. The 20 handwritten source/expectation pairs were sealed and committed as aded5023a0adb759cb458b2e238ccdc480be1d35 before running the analyzer. Commit f80073f34d6747a9e94fa67c0a1fefa93e231bc9 contains the tools, tests, seals and classifications. All 40 original Oracle files retained their SHA digests. Expectations were left intact regardless of the observed results.

The user approved tuple verification at the existing statement granularity: x/y definitions→tuple and tuple→a/b uses, with checks of declaration identity and forbidden edges. No element-level provenance inside the tuple was verified and no nodes were added. None of the examples underwent compilation checks.

## Oracle results

Authoritative record: ../experiments/artifacts/dfg_v2/prompt6_v1/oracle_run_v2/summary.json (from this directory, return to scripts/DFG before entering experiments). Of 20 cases executed, 17 matched exactly and 3 exhibited discrepancies. All 32 forbidden-edge constraints held. Each of the 8 discrepancies received an individual classification bound to the report SHA.

| Case | Discrepancies | Classification and reason |
| --- | ---: | --- |
| 04_for_update | 6 | Incorrect expectation. The original CFG already contained a separate i++ update node. The handwritten expectation incorrectly projected the update onto the entire for statement |
| 18_environment_synonyms | 1 | Incorrect spelling in the expected attribute. The original source spelling is gasleft(), not gasleft |
| 16_call_option_fields | 1 | Implementation coverage gap. L1 does not recognize the struct_expression of call options. Whole-function fallback omits the read of x |

The actual for node derives from update_node_id in CFG_solidity.py. See [Solidity 0.5.17 control structures](https://docs.soliditylang.org/en/v0.5.17/control-structures.html#control-structures) for loop update order. The spelling of environmental quantities follows [Solidity 0.4.26 environment variables](https://docs.soliditylang.org/en/v0.4.26/units-and-global-variables.html#block-and-transaction-properties). Code and language documentation substantiate the expectation errors. The original expectations and SHA digests remain available.

Minimal example of the implementation gap:
~~~solidity
uint x = 1;
target.call{value: x}("");
~~~
L1 falls back on struct_expression in AccessExtractor.reads and in v2’s V2AccessExtractor.reads. No partial DDG was committed for the function. The original function and HCG remain present. L2 reads target correctly and excludes the field labels value/gas/salt. The x in value is a read expression, as documented in [Solidity 0.6.12 external calls](https://docs.soliditylang.org/en/v0.6.12/control-structures.html#external-function-calls). This conservative omission produces a missing edge rather than a spurious one. Recovery on the actual corpus has yet to be quantified, precluding an attribution of historical F1 to this gap.

| Relation | TP/FP/FN | Precision | Recall |
| --- | --- | ---: | ---: |
| DATA_DEF_USE | 47/4/3 | 92.16% | 94.00% |
| WRITES_STATE | 8/0/0 | 100% | 100% |
| READS_STATE | 15/0/0 | 100% | 100% |
| ENV_FLOW | 12/0/0 | 100% | 100% |

These counts use the original sealed expectations, including expectation errors. They cannot estimate actual correctness across the entire corpus. The report explicitly flags 24 design approximations. The v1 report remains available. The v2 report adds spellings/via_alias attributes, completeness checks for execution errors and pairing checks to expose issues that endpoint comparisons alone could obscure.

## Slither and manual sampling

Slither 0.8.0 and crytic_compile 0.2.4 were available, but solc-select and approved offline compilers were absent. All 142 R files and 114 AC files were explicitly skipped. Of these, 213 also lacked exact version metadata. Compilation and comparison counts were both 0, with metrics set to null. No new solc was downloaded, installed or executed. The L1 audit contains projected endpoints only. The external event-level comparison is partial and cannot establish full recall.

Manual review sheet:
scripts/DFG/experiments/artifacts/dfg_v2/review_v1/review_sheet.csv

With fixed seed=0, 15 files each from R and AC supplied 512 edges in total: 132 DATA_DEF_USE, 122 WRITES_STATE, 129 READS_STATE and 129 ENV_FLOW. Original source locations, evidence, a blank review sheet and its seal are available. AI supplied no verdicts.

Complete only verdict (correct/wrong/unsure) and note. Keep all other columns, row order and row count unchanged. Scoring verifies these invariants. Report correct/(correct+wrong) and the Wilson 95% interval by relation, listing unsure and blank entries separately. An entirely blank sheet returns null metrics.

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
python -B -m scripts.DFG.dfg_v2.score_review \
  --csv scripts/DFG/experiments/artifacts/dfg_v2/review_v1/review_sheet.csv \
  --seal scripts/DFG/experiments/artifacts/dfg_v2/review_v1/review_sheet.seal.json
~~~

## Tests and invariants

The final 765 v2 tests plus 223 legacy DDG/graph_utils regressions yielded 988 passes with 0 failures/skips. Existing DGL/NetworkX deprecation warnings numbered 8/29. Targeted Oracle/Slither/review tests yielded 19/19/28 passes, respectively. These include tests that check whether errors are correctly detected. A passing suite does not imply agreement on every Oracle case.

~~~bash
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

SHA digests for 11128 protected files and the prefixes of three historical documents were preserved. Store SHA:
43e45227f7ccd9ebcbb034cb9e64b2cf430acf2c81dfb458b6ceadc344c67d5b

Acceptance evidence: scripts/DFG/experiments/artifacts/dfg_v2/prompt6_v1/final_acceptance.json. See section 48 of docs/training_changes_2026-10-07.md and this phase’s PROGRESS entry for the full implementation, user decisions and commands.

## Stopping point

This phase met the requirements to classify all Oracle discrepancies, state explicit reasons for skipping external comparisons and deliver a blank sheet with its seal. Prompt 6b must still address L1 coverage of call options, build a new graphs_v2 and repeat verification without overwriting the current graphs or reports. Manual review and actual compiler-based comparison remain incomplete.

No work began on Prompt 6b/7/8, GPU preflight, model training or additional category experiments. Work stopped after three local commits in accordance with the shared context, without an automatic push. Pipeline encoding issues affecting the added Chinese documentation were corrected before commit. Historical text remained unchanged.
