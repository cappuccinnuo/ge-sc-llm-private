# Targeted verification of labels, source code and coordinates in five files

Codex conducted the audit and source-level review on 2026-10-20.
Worktree `/home/zhao/SmartContract/ge-sc-llm-ddg-v11`, HEAD `021a6f55ac9e3f94fc70feb441ff48b51b6a92ea`.
This phase covered only the initial data verification. We performed no training and left the formal graphs, labels, DDG, HGT, tokenizer, checkpoints, plans and seals unchanged.

## 1. Acceptance findings

The evidence for the five target files covers 1127 nodes. Replaying public annotations produced 353 discrepancies with the authors' labels. A single difference between endpoint and full-interval matching cannot account for these discrepancies.

- The annotations embedded in the authors' graphs for three SolidiFI files contain out-of-range coordinates and coverage gaps. These files are reentrancy buggy_18 and access control buggy_18 and buggy_26.
- The reentrancy file 0x627… contains a record from another vulnerability category, assigned to an unrelated location in the `changeOwner` function.
- Both function nodes corresponding to the public annotations for parity_wallet_bug_2 exist at the correct locations. The graph contains no positive node records for this file.
- The public CSV files also have boundary issues. Agreement between HGT JSON and CSV records alone cannot establish semantic correctness.
- The exact step in the historical generation scripts that produced incorrect or missing coordinates remains unknown. We neither fabricated the authors' original inputs nor reconstructed an undocumented execution history.

Completing verification does not establish independently reviewed ground truth for all data. “Public labels” below refer to a replay of public benchmark records. They do not identify proven minimal sets of vulnerable statements.

## 2. Sources and explanations ruled out

We located the authors' fused graphs using the existing manifest. Their SHA digests follow.
- reentrancy_tree_sitter_cfg_cg_compressed_graphs.gpickle — 6a9531542e8b053721ad20938bea5c548750153c0b6d8049aeb2cc454b47a483.
- access_control_tree_sitter_cfg_cg_compressed_graphs.gpickle — 6d40e6ffc59e8109813836229f7b5baa8cbf5f8542fc69f3a8d4a2b0e48980ad.

Source repositories
- MANDO-HGT — f791a855cd58b52420c7690200a90a415a449e1c.
- SolidiFI-benchmark — 4b0573e1b3f7031396de6f48f7f3e7380222ad3a.
- SmartBugs — 230e649123477eff332742a59a1c7cc6dc286cab.
The data repositories had clean working trees. We verified the relevant source files, CSV files and annotation JSON byte for byte using `git show HEAD`. For each target, the local `source_files` copy matched the public source. See `audit.json` for full paths and SHA digests. We distinguished the two buggy_18 files by category and SHA and kept them separate despite their common basename.

The review went beyond filenames and overall node counts. The existing Projector verified AST anchors, source text and start/end coordinates for 1032 ordinary nodes. We checked 95 synthetic nodes against explicit historical markers in their labels. These markers do not denote executable source lines. The retained token sequences matched between raw and preprocessed source. Both existing source-mapping implementations produced identical projected sets for the public annotations examined here.

For these five files, we can rule out a mismatch between the current source and ordinary graph nodes and a simple offset in the local line mapping as explanations for the discrepancies. This does not establish that the authors' historical input files, annotations or generation environment were identical to those available today.

## 3. Results using the same graph and endpoint rule

| Category/file | Nodes | Author positives | Positives from public annotation replay | Disagreements | Main finding |
| --- | ---: | ---: | ---: | ---: | --- |
| reentrancy/buggy_18.sol | 424 | 35 | 249 | 214 | Out-of-range and missing annotations in the release, with additional CSV boundary concerns |
| reentrancy/0x627fa62ccbb1c1b04ffaecd72a53e37fc0e17839.sol | 39 | 1 | 1 | 2 | Incorrect category and location. The positive counts match but the nodes differ |
| access_control/buggy_18.sol | 284 | 17 | 110 | 93 | Out-of-range and missing annotations in the release. A CSV interval extends into an ordinary declaration |
| access_control/buggy_26.sol | 143 | 21 | 63 | 42 | Out-of-range and missing annotations in the release, with an additional concern about an interval endpoint |
| access_control/parity_wallet_bug_2.sol | 237 | 0 | 2 | 2 | Existing function nodes lack the corresponding public annotations |

Of the 353 discrepancies, 352 had author label 0 and public label 1, and 1 had author label 1 and public label 0. The net increase was 351 positives. Replaying the authors' embedded records with their stored endpoints yielded zero differences across all five files. The released labels are internally consistent with their embedded records. Agreement with public sources and source-code semantics remains a separate question.

When we extended public annotation coverage for ordinary nodes from endpoints to the entire start-to-end interval, the five files gained only 13 more positives (4/3/4/1/1). Synthetic nodes retained their historical markers. This auxiliary comparison distinguishes the rules. It does not recommend marking an entire contract or function body positive. The interval policy cannot account for the 353 discrepancies.

## 4. Evidence and assessment by file

### 4.1 Reentrancy buggy_18

The public CSV covered 324 distinct original lines, mapping to 300 lines. The authors' graph stored 82 line numbers, of which 41 exceeded the preprocessed source length of 525 lines. The maximum of 840 also exceeded the original length of 738 lines. The valid entries matched exactly the first 41 line numbers in the public set, leaving 259 subsequent lines missing. This is an observed anomaly in the records. Its generating algorithm remains unknown.

The first discrepancies include the function declaration on original line 112, the external `call` on line 115 and the `if` on line 116. Graph nodes 2705/2706/2707 store the corresponding text, respectively, and all have negative author labels. The external call on line 731 and balance reset on line 735 also have corresponding graph nodes. The graph thus represents these statements.

In the CSV, row 7 (105,10) covers 105..114 and row 8 (111,6) covers 111..116. The first injected block in the source spans 105..110 and the second spans 111..120. The visible boundaries support the hypothesis that the lengths 6/10 appear in reverse order in the CSV. Without records from the injection process, this hypothesis cannot justify overwriting the original data. The public set omits 117..120, including the semantically relevant balance reset on line 119.

An auxiliary audit using the visible boundaries of complete injected blocks as candidate intervals changed only node 2709 (original line 119, `userBalance_re_ent33[msg.sender] = 0`) from public label 0 to 1, increasing positives from 249 to 250. This is separate from the 214 existing disagreements with the authors' labels.

This file contains both `call` and `send`/`transfer` templates. State updates after calls are relevant evidence, but the templates need not be equally exploitable. Gas, caller, storage and execution context influence the assessment. See the [historical Solidity security guidance](https://docs.soliditylang.org/en/v0.5.2/security-considerations.html#re-entrancy). We performed no compilation or EVM exploitability verification in this phase.

### 4.2 Reentrancy 0x627…

The SmartBugs entries sharing a filename correspond to two category-specific source files with different comments.
- Reentrancy path, original line 94 → preprocessed line 75, `if(_addr.call.value(_wei)())`.
- Low-level call path, original line 44 → preprocessed line 32, `token.call(...)`.

Removing comments yields identical code, but raw line numbers cannot be transferred across paths. The current reentrancy graph stores `category=unchecked_low_level_calls` and `lines=[11]`. Its positive example is node 5814, the final line of `changeOwner` (original line 19). Node 5847 (preprocessed lines 75..78), which corresponds to the public reentrancy annotation, is negative. Each version contains 1 positive, so equal counts cannot establish label agreement.

We extracted and executed the unmodified `get_vulnerabilities` function at HGT `control_flow_graph_generator.py:51` in a limited replay using the repository JSON. Matching by basename alone and allowing the last match to overwrite prior matches selected the low-level call record for line 44. This confirms a mechanism for category mix-ups in the existing legacy code. It does not establish that historical LLM generation invoked this function or explain the eventual coordinate of 11.

Assessment. The foreign category and incorrect assignment location are confirmed. The exact historical coordinate transformation remains unresolved. This record cannot support a claim of confirmed reentrancy on that line of `changeOwner`.

### 4.3 Access control buggy_18

The 148 public source lines mapped to 148 preprocessed lines. Of the 46 line numbers stored by the authors, only 23 occur in the public set. The remaining 23 exceed the preprocessed length of 371 lines. The maximum of 687 exceeds the original length of 560 lines.

Nodes 1319 and 1320 correspond respectively to original line 90 (`require(tx.origin == owner_txorigin33)`) and line 91 (`receiver.transfer(amount)`). Both have negative author labels. Source, AST and graph agree on their identities. The 93 discrepancies comprise 59 `expression_statement` nodes, 33 function definitions and 1 ordinary mapping declaration.

Additional CSV boundary issues
- Rows 7/8 contain (86,4)/(89,3). The corresponding visible function spans are 86..88 and 89..92. The closing brace on line 92 is omitted and line 89 is covered twice.
- Row 21 (223,4) covers 223..226, whereas the injected function spans 225..228. Line 223 closes the previous function, 224 declares the ordinary `allowed` mapping, 227 contains `to.call.value(amount)` and 228 is the closing brace.
- The public interval consequently marks node 1392 (the ordinary `allowed` declaration on original line 224) positive while omitting node 1395 (the injected template statement on original line 227).

The auxiliary check using visible function boundaries removed one positive and added another. Thus 2 nodes changed while the positive count remained 110. Equal totals again conceal a semantic difference. Candidate intervals describe the boundaries of injected snippets. They cannot establish the exploitability of a particular statement.

A further semantic limitation is that `to.call.value(amount);` only sets call options in the legacy syntax. It lacks the subsequent argument list that invokes `call`, so it cannot be counted as an executed external transfer of funds. Some `bug_txorigin` functions contain only a `require` and no sensitive state or financial operation. Even complete annotation of the injected intervals would not establish that each statement is an independently exploitable access control vulnerability. See the [Solidity documentation on call options](https://docs.soliditylang.org/en/v0.5.17/types.html#members-of-addresses) and [tx.origin guidance](https://docs.soliditylang.org/en/v0.5.17/security-considerations.html#tx-origin). This was a static semantic review of source code without solc/EVM verification.

### 4.4 Access control buggy_26

The public set covered 85 original lines and retained 85 after preprocessing. The authors stored 47 line numbers, of which 28 matched and 19 exceeded the preprocessed length of 199 lines. The maximum of 687 exceeded the original length of 233 lines.

Original line 104, `require(tx.origin == owner_txorigin31)`, corresponds to node 2418. Line 105, `to.call.value(amount)`, corresponds to 2419. Both have negative author labels and positive public labels. The 42 discrepancies comprise 27 expression nodes and 15 function nodes.

CSV rows 8/9 contain (100,4)/(103,3), inconsistent with the visible function spans 100..102/103..106. The candidate adjustment adds only closing brace 106 and leaves node labels unchanged under the current endpoint policy (63→63). This CSV issue cannot account for the 42 node discrepancies.

### 4.5 parity_wallet_bug_2

Both the current SmartBugs records and the HGT snapshot annotate original lines 226 and 233, mapped respectively to 133 and 137. The corresponding graph entries follow.
- Node 9496, `initWallet`, with endpoints 133..136 and text matching original lines 226..229 exactly.
- Node 9499, `kill`, with endpoints 137..139 and text matching original lines 233..235 exactly.

The authors assigned contract label 1, but the file has no node annotation records. The function nodes exist, their endpoints intersect the annotations and the nodes require no additional DDG construction. Relative to the public benchmark, the graph lacks two expected annotations.

In the source, `only_uninitialized` restricts the number of initializations without specifying a trusted initializer. `initMultiowned` records `msg.sender` among the owners. Despite the `onlymanyowners` modifier, the interpretation of `kill` depends on initialization state. A modifier alone cannot establish safety, and this cross-call state issue cannot be reduced to an isolated `suicide` statement. The public source points to the [SWC-106 WalletLibrary example](https://swcregistry.io/docs/SWC-106/). We did not reproduce the deployment state or an exploit. The historical reason for the two missing records remains unknown.

## 5. Interval verification and open questions

We checked values, boundaries and visible function locations for all 105 CSV intervals (42+40+23). We selected 7 records for candidate boundary review, including 2 for reentrancy, three for access control buggy_18 and two for buggy_26. The three groups of candidate adjustments affected only 3 nodes in total. They cannot explain the 353 discrepancies in the released assets.

Open questions
1. How did the authors' anomalous line sets arise in the three files?
2. Why were the parity records never assigned?
3. The full chain of execution linking the legacy basename overwrite mechanism to the released LLM assets remains undocumented.
4. Does the CSV evaluate the extent of an injected template or the minimal root cause of a vulnerability? These targets must remain separate.
5. Whether all injected templates are exploitable under the applicable versions and deployment states requires independent semantic verification. Neither AST parsing in this phase nor model predictions can establish it.

## 6. Constraints for the next phase

The current work meets the acceptance criteria for classification, localization and evidence preservation. It cannot certify the correctness of every label.
We recommend maintaining two distinct roles.
- Frozen author assets preserve the historical version for original benchmark reproduction and existing controlled DDG comparisons.
- A separate label version for audit should select records strictly by category, path and source SHA. Log public benchmark replay and manual boundary revisions separately. Record any adoption of candidate CSV boundaries explicitly and prevent automatic overwrites.

Do not select labels, remove difficult files or adjust thresholds to improve DDG scores. Any formal label revision requires a separate cohort and reevaluation of both baseline and augmented models. Existing weights can support diagnostics but cannot serve as a paired baseline trained on revised labels.
While these disputes remain unresolved, the relevant errors cannot all be attributed to missing DDG dependencies. Potential gains from annotation corrections cannot establish the value of the proposed DDG contribution. This phase initiated no control-dependence work, new modeling or further training.

## 7. Verification, artifacts and preservation

- `audit.py` and `audit.log` document safe reading of the authors' actual graphs for all five files, provenance, AST/source/endpoint checks and replay of public and author records. All assertions passed. The results agreed with the existing `label_differences` node by node.
- `audit.json` records aggregate results, input SHA digests and provenance.
- Five sets of `category__file.json`/`.md` records provide complete raw-to-preprocessed mappings, node code, individual disagreements and CSV interval-to-function correspondences for review.
- `review_details.py` and `range_and_category_review.json` document the read-only evaluation of candidate intervals and replay of the legacy basename function.
- `label_pipeline_tests.log` records 32 existing annotation pipeline tests passed, 0 failed and 0 skipped, with no warnings.
- The first run of `review_details.py` stopped before analysis because a dictionary in the new script lacked a closing delimiter. The `attempt_001` script and `details.log` were retained. Correcting only the delimiter resolved the error. All tests and assertions were retained. Formal training and graphs were unaffected and experienced no failures.
- All formal input SHA digests matched before and after the audit. Documentation updates were append-only. We did not run the complete DDG/HGT suites, compile code, execute the EVM, train models, perform GPU inference or download new assets.
- The scripts did not consult model predictions to select labels. Researchers already knew the historical errors, precluding any claim of independent double-blind semantic certification.

Test commands used

~~~bash
cd /home/zhao/SmartContract/ge-sc-llm
conda activate mando
python -B -m unittest discover -s Test_code/label_pipeline -p 'test_*.py' -v
~~~

The audit commands were `python -B <this-directory>/audit.py` and `python -B <this-directory>/review_details.py`. Outputs use exclusive creation. Conduct future audits in a new auxiliary directory to preserve the present evidence.
