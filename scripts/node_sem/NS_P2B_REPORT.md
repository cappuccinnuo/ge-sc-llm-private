# NS-P2b completion report

Modified by Codex on 2026-11-02 against node-sem@e5aab8d2 and PROMPTS r7. New code is limited to the nontraining module doc_check.py and its tests. Diagnostic and document generation scripts reside in the batch artifact directory. No producer, feature or model changed. No GPU was used or training initiated.

## 1. Corruption of Chinese text and preventive checks

The report in f049d18e contained 2,058 literal U+003F question marks and 0 Chinese characters. The NS-P2 sections of three historical records were also corrupted. A Windows PowerShell string script was piped through stdin to WSL Python using a command of the form `$s=@'…Python script…'@; $s | wsl.exe -d Ubuntu-22.04 -- python3 -`. The project did not retain the complete script, precluding verbatim reconstruction of the command. With the current $OutputEncoding=us-ascii, passing a string composed of U+4E2D/U+6587 to od through the same channel produced 3f3f0d0a, reproducing the substitution mechanism. Codex had previously checked only that local and Git bytes matched, overlooking readability of the Chinese text during acceptance.

This stage passed only ASCII payloads comprising JSON Unicode escapes or Base64 through the channel, decoded them in Python and wrote UTF-8 files. All revised Chinese text must also pass doc_check --expect-cjk. Decodability and matching hashes alone cannot verify content.

doc_check.check(path, since_bytes=None, expect_cjk=False) strictly decodes the entire file as UTF-8. When supplied with the pre-append byte length, it checks only the appended section for consecutive question marks, U+FFFD and any Chinese content requirement. The offset cannot bisect a UTF-8 character. The caller declares intended Chinese content explicitly via --expect-cjk to avoid flagging valid English headings as corrupted. RUNTIME_MODULES excludes doc_check.

The user approved two recorded minimal adjustments. (1) A readable correction from the previous stage followed the corrupted section, so after archiving only that section was replaced, preserving both prefix and suffix verbatim. (2) English-only content cannot reveal whether a heading was intended to contain Chinese. The four Chinese documents in this stage therefore explicitly required --expect-cjk. Anonymization, model and feature designs remained unchanged.

The original corrupted bytes from f049d18e were preserved separately for all four files. Replacement records include SHA digests and lengths of the prefixes and suffixes. A previous correction had already been appended, so the suffix indeed existed. The approved procedure preserved all surrounding bytes instead of deleting the suffix as assumed by the template. The previous readable version of the standalone report is preserved in preexisting_document_edits.patch.

## 2. Effect of numbering (read-only CPU analysis)

Groups were defined by node type and original-name text and required occurrences in at least two files. Placeholder text for env_source and END was excluded. Within groups split by anonymization, one sealed vector per distinct anonymized text was selected for cosine comparisons over all unordered pairs. Repeated occurrences of an anonymized text received no additional weight. Overall statistics weight pairs equally. Equally weighted group means were recorded separately. The original-name control verified bitwise identity of vectors for identical source text and cosine error <1e-12.

Random controls sampled two groups with distinct original texts within the same node type and then an anonymized variant from each. Each task used RandomState(1) and sampling with replacement, matching the within-group pair counts exactly for each type. This seed applied only to diagnostics and introduced no new training seed. Distinct source texts may be semantically related, so these pairs cannot serve as strict negatives.

| task | split/shared | pairs | within mean | median | p05 | control mean | median | p05 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reentrancy_node | 735/841 | 75457 | 0.903835 | 0.912406 | 0.804697 | 0.601283 | 0.594306 | 0.381917 |
| access_control_node | 561/669 | 36939 | 0.922279 | 0.927494 | 0.848926 | 0.624942 | 0.635369 | 0.388834 |
| reentrancy_contract | 1155/1269 | 99042 | 0.902175 | 0.912087 | 0.799734 | 0.615706 | 0.612720 | 0.386796 |
| access_control_contract | 893/1005 | 60230 | 0.912641 | 0.921694 | 0.813855 | 0.637461 | 0.643771 | 0.405901 |

File-specific vN numbering broke vector identity, but mean similarity among variants of the same original statement remained higher than among controls with distinct original texts of the same type. This quantifies sensitivity to numbering without establishing any increase or decrease in detection F1 or justifying changes to the frozen r7 numbering decision. All original-name ceiling checks passed. Identical original texts yielded bitwise-identical vectors with cosine 1 up to floating-point rounding. No significance claim treats the many statement pairs as independent experiments.

## 3. Verification of names retained without renaming

Counts used the ASTs of frozen, fully anonymized source files and the original slice identities. Across all four tasks, 0 code names both lacked the vN form and fell outside the reserved list. Original re_ent/txorigin markers also yielded 0 matches. Ordinary words in string literals are reported separately. They are neither variable names nor anonymization failures and remain visible.

The documented examples data, number, min, max, sig, interfaceId and encodePacked do occur as identifiers in the actual grammar and satisfy reserved(name)=true. They retain their names because of the reserved list despite being identifiers. For example, data is preserved in parameter, call_argument and member_expression contexts, showing that spelling alone governs retention, even outside built-in bindings. This stage records the scope limitation of frozen 8G without changing it. See residual_names.json for task counts and grammar_type/parent_type.

| task | checked statements | nonreserved code occurrences | marker matches | reserved identifier type groups |
| --- | --- | --- | --- | --- |
| reentrancy_node | 10977 | 0 | 0 | 78 |
| access_control_node | 7495 | 0 | 0 | 80 |
| reentrancy_contract | 17080 | 0 | 0 | 91 |
| access_control_contract | 13069 | 0 | 0 | 92 |

## 4. Tests, integrity and stopping point

| suite | passed | failed | skipped | warnings | seconds |
| --- | --- | --- | --- | --- | --- |
| node_sem | 237 | 0 | 0 | 4 | 6.313 |
| dfg_v2 | 2653 | 0 | 0 | 9 | 152.547 |
| legacy | 223 | 0 | 0 | 29 | 3.650 |

All 8 CODE manifests again passed source, implementation, asset and row-level vector checks via carrier.load_modality. Loading the 8H plan matched the effective runtime_resume_v2. No re-encoding, GPU use or access to score or prediction files occurred. See artifacts/ns_p2b/final_validation.json and doc_check.log for final integrity checks and document checks. Original archives and replacement byte boundaries appear in corrupted_docs/index.json and document_rewrite.json.

The commands ran at the repository root in mando with CUDA_VISIBLE_DEVICES='', PYTHONDONTWRITEBYTECODE=1, OMP/MKL=2 and the existing TREE_SITTER_LIB_DIR.

```bash
python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests/test_doc_check.py
python -B -m scripts.node_sem.artifacts.ns_p2b.run_diagnostics numbering
python -B -m scripts.node_sem.artifacts.ns_p2b.run_diagnostics residual
python -B -m scripts.node_sem.artifacts.ns_p2b.run_diagnostics legacy
python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
python -B -m scripts.node_sem.doc_check --expect-cjk scripts/node_sem/NS_P2_REPORT.md scripts/node_sem/NS_P2B_REPORT.md scripts/node_sem/PROGRESS.md HANDOVER.md docs/training_changes_2026-10-07.md
```

Diagnostic outputs require exclusive creation. Use a new batch for reruns or inspect existing JSON in read-only mode. This batch cannot be overwritten.

Work ended at NS-P2b with a local commit and no automatic push or progression to NS-P3. The user plans final experiments on a server with sufficient GPU memory. The RTX3050 4 GiB limit applies only to local development. No server has been deployed or tested.


Precommit note. The generic `git diff --cached --check` flagged trailing spaces on blank context lines in the original `preexisting_document_edits.patch`. These spaces are part of the diff syntax. Only this historical archive was exempted from the trailing-space check to preserve the original bytes. Its SHA digest and staged bytes remained subject to strict checks. All other new code, readable documents and JSON passed staged formatting checks. The initial failure and restricted recheck are recorded in artifacts/ns_p2b/commit_validation.json. No algorithm or experimental output changed.
