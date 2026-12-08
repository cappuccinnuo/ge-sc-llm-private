# R2 detailed selection: verified screen and conservative adjudication

The frozen input consists of all 134 original R2 contracts, 621 original label entries (620 target and one non-target), and 938 contract-category rows. The source is the pinned LLMAV author commit da079440bf2cf4fd803c864ef29aeea8a3da50c3. Original sources and annotations remain untouched. This is a screening decision, not a finalized training dataset.

## Executed evidence

- GitHub Actions run [48008305979](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/48008305979), artifact 16145036024. Original MANDO-HGT/Slither 0.8.0 CFG and CG and merged graph rebuilt for 131; three remain prior graph failures.
- All 23 independent detector rules executed without recorded errors. A detector match is corroboration, not proof of exploitability; absence is not negative evidence.
- Exhaustive repository fingerprint/token 5-gram Jaccard >=0.90 screening of R2 original and repair variants against 846 Dataset A records, 1190 Dataset B origins, 1653 accepted LLMAV originals and 12 strict candidates. 17 external overlaps; eight internal overlaps; 36 union holds including graph/history gates. Reference repaired variants and FORGE are not covered in this check.
- All label entries explicitly classified: 68 direct detector corroborations, 246 contextual detector findings, 222 no direct corroboration, 5 no dedicated detector, 11 no statement mapping, 46 blank/comment/brace, 7 graph unavailable, 15 out-of-range, 1 non-target. The full artifact includes source, CFG hits, IR and findings.

## Refined disposition

The automated shortlist (3 all existing labels corroborated; 4 partial contract positive) was independently reviewed against the full source. All seven have additional same-category findings; no line-level example is ready. Five have legacy compiler/payment semantics concerns missed by the prior gate. Four additional cases were reviewed from the disputed group using full source and original CFG statement evidence (arithmetic and denial of service). The four are candidates, not guaranteed exploitable cases: privileged arithmetic and refund reachability assumptions require later validation. All six front-running labels were reviewed separately in LLMAV_R2_FRONT_RUNNING_REVIEW.md.

| Disposition | Count |
|---|---:|
| Contract-level positive review candidate | 6 |
| Original dataset/duplicate/graph/history hold | 36 |
| Additional historical semantics hold | 5 |
| Disputed, requires semantic review | 87 |
| Total | 134 |

Candidate categories: 2 unchecked low-level calls, 2 arithmetic, 2 denial of service. No confirmed front-running candidate, no line-ready candidate, no final admission. The 87 are NOT established as wrong labels. Do not use unknown categories as clean negatives. Do not silently add new lines or remove disputed labels. The 11 targeted cases and their original line numbers, additional review locations and reasons are in llmav_r2_manual_review.json. Full semantic/manual adjudication of every disputed item remains incomplete; screening is complete, final adjudication is not. No graph construction/training or label-policy changes to the SemGraph branch. Further use requires a declared partial-label policy or resolved labels, source/version verification and complete split-group checks.
