# Prompt 8F: binding and projection acceptance for anonymization across identifier roles

Date: 2026-10-29. Implementing AI: Codex. Starting commit a204ba16, branch dfg-v2.

**This phase completed restricted binding, corpus-wide verification and documentation of blockers. It did not produce a trainable N-anon benchmark or seal a new 170-fit plan.** Under the user’s supplementary approval, any whole-file fallback precludes mixing original-name files into the fully anonymized view. Passing checks on a subset cannot establish corpus-wide acceptance.

## Scope and actual changes

The updated PROMPTS.md §4.1 / §4.10g was read first. The command git pull --ff-only confirmed that the branch was up to date.

Added benchmark_v2/anon_binding.py, anon_parity.py and prepare_anon.py, two test groups, PROMPT8F_README.md and this report. Changes to PROGRESS.md, HANDOVER.md and training_changes_2026-10-07.md were append-only. The original DDG, HGT, tokenizer, trainer, graph nodes, edges, labels, tokens, folds and existing experimental artifacts remained unchanged.

The phase addressed feature-view preparation and correctness checks without extending the DDG’s semantic relations.

## Two user-approved decisions

1. The actual corpus contains 51 legacy constructor names. Treat the name in function C as a bound reference to its enclosing contract C and use the same anonymous name for both. Giving the constructor a different name could break constructor semantics.
2. The initial binding inventory identified 159 whole-file fallbacks. The user agreed to complete verification first and let fallback block sealing of the full plan. Do not mix in original names, delete samples or claim full acceptance after probing only part of the corpus. Determine extensions for complex bindings separately.

Acceptance still relies on frozen grammar checks. Solidity compilation remains unverified. No solc installation or execution, new HGT training or probe classifier run occurred in this phase.

## Declaration binding implementation

- Collect contracts, interfaces, libraries, functions, modifiers, events, structures and fields, enumerations and members, state variables, parameters, locals and named return values. Identify each declaration by its source byte position.
- Distinguish legacy and modern lexical scopes using existing version evidence. Do not guess compiler versions. Identical names in different scopes have distinct identities.
- Support a restricted set of same-file types, structure members, known object members, single return types, named structure arguments and unambiguous using library extensions. Overloads, overrides/hiding, unverified receivers and assembly explicitly trigger fallback.
- All roles share the v prefix. A fixed random permutation derived from source SHA provides numbers, avoiding existing vN spellings in the file. Numbers do not increase by order of first occurrence.
- Fix the reserved-name table in advance and write it to policy.json. Results record reserved-name counts per file. User-defined names matching reserved entries such as transfer remain unchanged as well.
- Replace bound byte intervals while preserving strings and comments. Do not substitute every matching spelling across the file.
- On whole-file fallback, rewritten equals the original text and edits/bindings are empty. Neither partial renaming nor partial features are committed.

## Observed coverage

The 256 identities are category/file/source combinations. Reusing source files across contract and node tasks yields 384 task×file references. These do not represent 384 independent source files.

|Scope|Source identities|Rewritable after binding|Binding fallback|Dependence and projection passed|Projection blocked|
|---|---:|---:|---:|---:|---:|
|Reentrancy|142|56|86|47|9|
|Access control|114|41|73|40|1|
|Total|256|97|159|87|10|

Across 97 rewritable sources, 4,025 declaration-level anonymous mappings (unique within each file) yielded 9,594 bound replacements. All 256 originals and 97 rewrites passed grammar checks. The 97 rewrites preserved AST topology and reserved-keyword substring counts. Other files retained their original text and cannot count as successful anonymizations.

File counts across binding blockers may overlap:

|Reason category|Files|
|---|---:|
|Inheritance override/hiding or same-name overload|107|
|Reference cannot be resolved uniquely|45|
|Expression type or member receiver cannot be established|37|
|Uncertain super dispatch|19|
|assembly|17|
|Insufficient or conflicting version evidence|8|
|Complex call target|7|
|Duplicate or overloaded name in the same scope|6|
|Uncertain binding during initialization with shadowing|4|

These are support limits of the current transformer. They do not necessarily indicate incorrect source code. Assigning independent numbers to same-named functions in an interface and its implementation may change overriding relationships. Never select an arbitrary declaration to increase coverage.

## Dependence facts and original HCG verification

|Task|task×file|Passed|Binding fallback|Projection blocked|
|---|---:|---:|---:|---:|
|Reentrancy, contract|142|47|86|9|
|Reentrancy, node|71|21|41|9|
|Access control, contract|114|40|73|1|
|Access control, node|57|24|33|0|
|Total|384|132|233|19|

The 132 passing checks required matching L1/L2/L3 counts, complete normalized evidence, projection endpoints and relation counts across the archive, current original text and renamed in-memory copy. The original graph fingerprint also had to remain unchanged. Only code was modified temporarily in copies. Tokens, labels, nodes and original edges remained intact. Analysis outputs were discarded and no new model graph was written.

First verify compiler version metadata against the original source SHA. Do not reuse that metadata for renamed text. Temporary renamed text relies only on the unchanged pragma. Any resulting change in supported scope or facts must count as a failure. Never fabricate compilation records.

**The remaining 19 items represent ambiguities involving 36 synthetic nodes in 10 distinct files.** Original end_if/end_loop nodes lack unique AST IDs. Identical if text occurs in several functions where success binds to different local declarations and thus receives different anonymous names. For example, one end_if in reentrancy buggy_15.sol has original text if(!success){revert();} with three exact source candidates yielding v48, v2 and v25. Saved text cannot determine which to select. Do not guess using the nearest line number.

All 9 SolidiFI reentrancy files that passed source binding encountered this projection blocker. The current small subset cannot support generalization to injected reentrancy data.

The artifact projection_blockers.json contains identities, nodes, all candidate ASTs and line numbers, and rewritten text. The restriction concerns rewriting code on synthetic nodes. It does not imply deletion of original CFG edges or the original model.

## Checker correction and historical records

The generic reverse string substitution from 8E is unsuitable for vN because v2 also names a fixed analysis path. The initial check mistakenly restored analysis_path="v2" as an anonymous identifier. The revised checker restores only the name component of L1 symbol/definition and the name fields of L2/L3 declaration descriptors. Paths, relations, roles and other audit text remain intact.

Additional aggregate path and state initialization cases demonstrate preservation of audit vocabulary and detection of tampered facts and edges. The initial semantic_parity and intermediate semantic_verified records remain intact. The authoritative record is semantic_final. implementation_snapshots stores exact SHA versions of the new modules for each run. Existing seals and the equality requirements for facts and endpoints remain unchanged.

The initial full suite encountered fixture setup errors because the parent directory of the dedicated --basetemp was missing. The entire suite was rerun after creating the directory for this phase, with test assertions unchanged. The initial record is retained. Final results follow.

## Tests and invariants

- All 35 new targeted tests passed.
- All 2,490 v2 tests passed with 8 existing deprecation warnings.
- All 223 original project regressions passed with 29 existing DGL/NetworkX deprecation warnings.
- Total distinct tests: **2,713**, with 0 final failures, errors or skips.
- Before documentation updates, SHA digests matched for all 683 source and documentation files tracked at the start. All 64 earlier 8E archive file digests matched.
- Historical HGT experiments were not rerun. No P2/P3 probes, keyword baseline, NPZ encoding, model assembly checks or new training plan were undertaken.

See benchmark_v2/PROMPT8F_README.md for the complete commands. The prompt8f_v1 directory contains argv, exit codes, timings and logs for each invocation.

## Cleanup and stopping point

At the user’s request, 20,504 files and 737 temporary links in this phase’s dedicated temporary test tree were removed, along with a development summary superseded by the formal binding manifest. Regular files totaled approximately **205.03 MiB**. Cleanup was restricted to verified paths within prompt8f_v1. Other user data, formal results, important test logs and earlier 8E artifacts were preserved. cleanup.json records scope and byte counts.

The acceptance_decision/seal records blocked_by_binding_or_semantic_gate. The authorization_template is explicitly non-executable. Neither constitutes a new 170-fit plan/seal. Earlier grouped folds, two labeling schemes, the 170-job matrix and the historical local estimate of approximately 8.2791 hours were referenced read-only. This estimate does not measure N-anon runtime.

The recommended next discussion concerns shared binding constraints for interface and overriding declarations within one file and whether existing graph structure uniquely establishes synthetic node provenance. Avoid reverting to spelling-based replacement or training a mixed view containing both anonymized and original names. Random numbering may preserve cues about file size or declaration counts, and reserved names remain visible. Removal of naming cues cannot be claimed before running P2/P3.

The user plans to execute the final experimental batch on a server with sufficient GPU memory. The RTX3050 with 4 GiB limits only local development. Server deployment and acceptance checks are pending. Keep local and server scores separate. This phase involved only local commits without an automatic push.
