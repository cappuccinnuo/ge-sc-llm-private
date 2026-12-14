# Prompt 8E implementation and acceptance report

Date: 2026-10-29. AI editor: Codex. Branch: dfg-v2. Starting HEAD: 70a37495f800f994812714c0c811a3a3d5a9dc87.

**Conclusion: N-real was implemented, source and fact checks were performed and naming probes were run. Naming failed acceptance, so work stopped as specified in Prompt 8E. No executable 170-fit plan was generated and no formal training occurred.** Subsequent 8E steps have yet to pass. The results do not constitute a new DDG model score.

Artifact directory: [prompt8e_v1](../experiments/artifacts/dfg_v2/prompt8e_v1/).
Acceptance record: [acceptance_decision.json](../experiments/artifacts/dfg_v2/prompt8e_v1/acceptance/acceptance_decision.json).
Complete probe results: [summary.json](../experiments/artifacts/dfg_v2/prompt8e_v1/probes/summary.json).
Commands executed: [PROMPT8E_README.md](benchmark_v2/PROMPT8E_README.md).

## 1. Scope and approved interface adjustment

The latest §4.1, Prompt 8E, the 8D/F plan and the source were reviewed first. At the start of this phase, git pull --ff-only origin dfg-v2 returned Already up to date.

Five separate modules were added:

|File|Responsibility|
|---|---|
|benchmark_v2/real_names.py|Name pools and evidence for seven roles, deterministic frequency-weighted mappings, collision and syntax checks|
|benchmark_v2/prepare_real.py|Binds 128 sources, A_v2 and existing grouped folds, seals names and probe definitions in advance and runs three views|
|benchmark_v2/leakage_probes.py|P1, inner-train name memorization P2 and character-based LR P3 with file and known duplicate-group isolation|
|benchmark_v2/rename_parity.py|Temporarily rewrites code in copies, reuses frozen analyzers and verifies facts and endpoints across archived, original and renamed versions|
|benchmark_v2/acceptance_real.py|Recomputes metrics from node predictions, independently calculates AUC using ranks and records acceptance with failure blocking progression|

Two test groups, a dedicated README and this report were added. Three existing records received append-only updates. The original DDG/HGT/tokenizer/trainer, graphs, node attributes, edges, labels, features, grouped folds and historical results remained unchanged. PROMPTS.md was unmodified.

**User approval:** L2/L3 strictly compare source text with HCG code. Pairing renamed source directly with an original graph would trigger a text mismatch. The user explicitly approved in-memory acceptance copies only. Changes were confined to the copies’ code, retaining the initial nodes, edges, labels and tokens. Copies were discarded after checks with the original analyzer. Temporary dependence-layer outputs were neither written to disk nor used as training graphs. The original CFG/CG was not regenerated.

The earlier 8D/F plan, seal and features remained byte-identical. Only naming/supersession.json in the new directory records “superseded”. The original files retained their status. Failure of N-real does not restore training eligibility to the earlier idN design.

## 2. Name pools, fixed mappings and syntax

The 128 source identities comprised 71 reentrancy and 57 access control files, including 40 SolidiFI files in each category. Source SHA distinguished files with identical names. The exact function AST scopes of A_v2 were retained. All archived injected function spans matched exactly, with 0 additional injected functions visible only in the AST and absent from the earlier graph.

|Role|Available ordinary names|
|---|---:|
|Contract functions|414|
|modifier|34|
|Events|95|
|State variables|231|
|Parameters|372|
|Local variables|141|
|Structure fields|112|

Names required evidence of a corresponding role declaration outside injected regions. Frequencies count lexical occurrences outside those regions. A spelling with several ordinary declaration roles entered each supported role pool. This does not establish binding resolution for every reference. Keywords, built-ins/global names, txorigin/re_ent and idN were excluded. Fields use the current grammar’s struct_member node. The preliminary inventory omitted this node type, which was added before targeted testing. The four unaffected categories of actual marker mappings were unchanged. The early inventory remains a development record outside the formally sealed inputs.

All 4,807 file-specific marker names (2,585 reentrancy and 2,222 access control) were mapped successfully. Each random seed was derived from the file’s source SHA and version string. Integer-weighted sampling followed a fixed sort order. Mappings were one-to-one within each file and excluded all existing file identifiers. No suffixes were appended to simulate ordinary names and there was no silent fallback on pool exhaustion. The files collectively used 872 distinct replacement spellings.

All 80 rewritten files passed the frozen grammar checks with ERROR=0 and missing=0. Function, modifier and state declaration counts matched, as did the entire AST node-type sequence and topology. Non-SolidiFI source and matching text in strings and comments remained unchanged.

These checks cover syntax and the current analyzer’s supported domain only. No solc run occurred. Changing public function names alters external ABI spellings, precluding a claim of full behavioral equivalence after deployment. The task prepared an input-feature intervention without modifying original contract files.

## 3. Verification of L1/L2/L3 facts and projections

Checks covered 40 SolidiFI files in each of four tasks, with **160/160** passing:

1. Compare analysis of current original text with archived F3 evidence.
2. Compare analysis of the renamed copy with current original-text analysis.
3. Establish an exact byte-coordinate correspondence from the unchanged AST topology and restore the original symbol spellings solely to compare evidence identities.
4. Compare evidence multisets, support status and fact counts per function, state read/write counts and environment key counts.
5. Verify exact equality of original node endpoints and relations. Compare env endpoints by file and environment key because temporary single-file analysis assigns integer positions differently from the full graph.
6. After restoring the temporary code, verify that all attribute fingerprints in the copy, including original nodes, edges, labels and tokens, match the input.

|40 files per category at one detection granularity|L1 raw facts|L1 projection evidence|L2 evidence|L3 evidence|DATA_DEF_USE edges|READS_STATE edges|WRITES_STATE edges|ENV_FLOW edges|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|Reentrancy|3940|3567|4860|3425|2862|2724|1968|2923|
|Access control|5522|5149|1789|2053|3853|945|676|1854|

The contract and node graphs of each category yielded the same values shown above. Facts, projection evidence and distinct edges have different counting units. The table covers only the 40 renamed files per category and excludes the rest of each task.

Preserved fact counts and evidence show that renaming left the implemented dependence layers intact. They establish neither complete DDG coverage of Solidity nor elimination of predictive cues from name distributions.

## 4. Probe definitions sealed in advance

naming/manifest.json, manifest.seal.json, mappings and probe_protocol.json were sealed before any probe score was examined. All three views shared the protocol. Results never informed replacement name selection, seeds, parameters or thresholds.

- **P1**: require original source evidence in the ordinary name pool for each replacement spelling. Separately measure lexical occurrence proportions in injected and ordinary regions for replacement names, all pool names and unselected pool names.
- **P2**: support counts distinct HCG nodes containing a spelling. Multiple occurrences within one node count once. Learn exclusively from inner-train in the original grouped folds, requiring support≥3 and a positive fraction ≥0.5. Predict an outer node as positive when the node itself or its exactly identified enclosing function contains a positive name. Learn orig and C1 separately from their respective inner-train labels. For each task/label combination, SolidiFI pooled OOF performance may exceed the all-positive baseline by at most 5 pp. Save every fold separately.
- **P3**: use an independent diagnostic classifier with distinct (file, role, name, injected declaration status) samples. Distinguish user declarations in injected scopes, including declarations without original markers, from ordinary declarations. Repeated references do not constitute independent samples. Retain the earlier connected duplicate-group identities and use GroupKFold with 5 folds, case-sensitive character 2–4 grams and TF-IDF fitted only on training groups. LR uses C=1, liblinear, balanced, max_iter=1000 and seed=1. Require pooled OOF AUC≤0.60 over all 128 files. Report per-category AUC separately.
- P3 involved 3×5=15 CPU logistic regression fits. Formal HGT training, forward passes and optimizer updates all totaled 0. Small model computations in unit tests do not count as new experiments.
- As documented, the name pool uses all 128 files, including unlabeled vocabulary from outer files. This fixed transductive vocabulary preparation does not test generalization to unseen vocabulary or external data.
- P2/P3 diagnose naming cues. They do not prove that training code directly read outer labels. Source construction in this phase read no labels.

## 5. Observed probe results

P1: both original names and idN had ordinary-name evidence rates of 0. N-real passed with **872/872=100%**. Replacement spellings in N-real occurred 31,218 times, including 11,284 occurrences in injected regions (36.1458%). Corresponding proportions were 35.5988% for all pool names and 32.2856% for unselected pool names. Ordinary provenance of 100% does not imply identical distributions across regions.

The table reports **pooled SolidiFI HCG node BF1 (%)**. It does not report trained HGT performance, equally weighted fold means or metrics on distinct source lines.

|Task/label|All-positive baseline|Original names P2|idN P2|N-real P2|N-real−all-positive (pp)|Acceptance|
|---|---:|---:|---:|---:|---:|---|
|Reentrancy/orig|75.0172|95.1598|95.0834|64.7050|−10.3122|Passed|
|Reentrancy/C1|76.5333|96.7677|96.7677|67.8373|−8.6960|Passed|
|Access control/orig|58.2775|85.0348|85.0348|67.7445|+9.4670|Failed|
|Access control/C1|60.1381|87.2138|87.2138|69.4994|+9.3613|Failed|

|N-real P2|Precision (%)|Recall (%)|TN/FP/FN/TP|
|---|---:|---:|---|
|Reentrancy/orig|62.6127|66.9420|1741/2613/2161/4376|
|Reentrancy/C1|65.4636|70.3896|1633/2507/1999/4752|
|Access control/orig|55.4074|87.1491|2160/2074/380/2577|
|Access control/C1|57.6203|87.5485|2108/1991/385/2707|

P3 used 10,347 declaration-identity samples:

|View|Overall AUC|Reentrancy subset AUC|Access control subset AUC|
|---|---:|---:|---:|
|Original names|0.999430|0.999808|0.999030|
|idN|0.998474|0.998750|0.998179|
|N-real|**0.643159**|0.666356|0.617017|

N-real substantially reduced character-based distinguishability, but the score still exceeded the preregistered 0.60 threshold. Two P2 failures and one P3 failure therefore blocked progression. No names were resampled and no retest followed parameter tuning.

An independent review checked exported node identities, frozen labels and grouped outer lists and recalculated 12 P2 summary tables and 120 fold metrics. It independently recomputed the three P3 AUCs using a Mann–Whitney rank formula separate from sklearn. All results agreed. The review confirms the reliability of the results without implying that the acceptance criteria were met.

## 6. Keyword baseline

The node-or-function rule was recalculated under N-real. Scores matched the earlier E results because built-in environment and call spellings were unchanged.

|Task/SolidiFI label|BF1 (%)|Precision (%)|Recall (%)|
|---|---:|---:|---:|
|Reentrancy/orig|85.0708|89.7031|80.8934|
|Reentrancy/C1|86.3672|92.6378|80.8917|
|Access control/orig|95.6238|92.4534|99.0193|
|Access control/C1|97.8431|96.6846|99.0298|

Only pooled descriptive counts are reported for non-SolidiFI data: reentrancy TN/FP/FN/TP=844/268/3/30 and access control=493/6/18/2. Machine-readable records retain P/R/F1 for verification. These small subsets provide insufficient evidence for independent generalization.

The keywords carry semantic meaning, but the rule remains lexical. A call occurrence does not confirm an actual vulnerability. C1 is a diagnostic labeling hypothesis. Neither the authors’ labels nor the use of these baselines changed. They did not become training labels.

## 7. Stopping point and outstanding work

Current status: blocked_by_preregistered_leakage_gate, execution_authorized=false, ready_for_training=false.

Saved artifacts include the name pool, fixed mappings, sealed protocol, 160 fact checks, P1/P2/P3 and keyword details, independent review, acceptance_decision/seal and an authorization_template that cannot authorize training.

**Steps not performed:**

- Full HCG TokenEncoder re-encoding under N-real, NPZ feature generation and assembly checks for identity and new views.
- A new executable 170-fit plan and its seal.
- N-anon, name resampling, threshold adjustment or another probe suite.
- New HGT fits, new seeds, the remaining five vulnerability types, new dependence relations or model modules.
- New compilation checks.

The documented failure condition halted these steps. The decision seal cannot serve as a training plan seal. The earlier 170 tasks, grouped folds, labeling scheme and timing references were consulted read-only without extending or replacing their authorization. The earlier estimate based on local median runtime remains approximately **8.2791 hours/170 fits**. It is neither a measured N-real duration nor a commitment to immediate execution.

Preregistered interpretation remains unchanged. Access control node results are descriptive only. The primary DFG evidence comes from reentrancy nodes and both contract tasks. Report only pooled counts for non-SolidiFI. Even if further N-real work is authorized, describe it as a sensitivity/robustness benchmark with real-name substitution. The failed criteria preclude claiming removal of naming cues.

Possible alternatives for discussion include N-anon applied uniformly to ordinary and injected identifiers or a revised research question. Neither was independently selected or implemented here. Discuss the new protocol and acceptance definitions before deciding the labeling scheme (L-audit by default in the documentation), number of seeds and execution location. Do not repeatedly select names until acceptance.

## 8. Tests, historical safeguards and records

- All 27 targeted tests passed, covering seven roles, collision prevention, determinism, AST syntax, P2 inner-train isolation, P3 group isolation and rejection of tampered evidence/edges.
- All 2,447 v2 tests passed, followed by 8 additional acceptance tampering and boundary tests. The distinct v2 test count was 2,455.
- The original project had 223 regression passes, for **2,678** in total, with 0 failures, errors or skips. Full v2 and legacy suites produced 8/29 existing DGL/NetworkX deprecation warnings, respectively. The initial 24 and subsequent 27 targeted tests were not counted again.
- Verification passed for 337 bound references, including earlier plans and sources. The historical runtime used the 298 file digests after the approved 8B.0 amendment, with 0 discrepancies.
- Initial direct comparison against the 294-file list from the original Prompt 8 plan identified four existing file differences from the 8B.0 revision. The initial record was preserved, and verification switched explicitly to the archived version actually executed. Neither the earlier trainer nor its seal was altered to make verification pass.
- Existing tracked code at the initial HEAD remained unchanged. Three earlier documents retained their original byte prefixes before additions. New modules and tests occupy their designated directories. Source and report commits were local without automatic push.

The earlier 512/111 manual dependence checks remain incomplete. No claim of full Solidity semantics is made. The user plans to conduct final formal experiments on **a server with sufficient GPU memory**. The RTX3050 with 4 GiB constrains local development only. Server configuration and environment have yet to pass actual acceptance checks. Do not pool results from the two environments or report historical local timings as server measurements.
