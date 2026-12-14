# Source review of oracle cases

2026-10-14. Reviewed by Codex. No independent human reviewer was provided. human_approved=false.
Source code, byte spans and previous expectations came from the frozen ORACLE_EXPECTATIONS.json. The original file remained unchanged.
Automated recheck results are in F3_attempt_002/F2_ORACLE_RESULTS.json.
The following observations derive from static source review. They establish neither successful compilation nor independent semantic certification.

| Oracle | Findings and limitations |
|---|---|
| O1 / R buggy_18 withdrawBalance_re_ent33 | The balance is read as an argument to call.value and subsequently cleared on the non-reverting successor. The reset cannot define the earlier read. With an open upper pragma bound and no exact metadata, revert binding still falls back. No analyzed fact may be inferred. |
| O2 / R buggy_18 withdrawFunds_re_ent10 | The require expression reads a mapping, send takes a scalar parameter and the final -= reads and writes state. The post-call source is unknown. The open version range requires conservative call classification. The pattern remains an unknown call without promotion to a confirmed external call. |
| O3 / R buggy_27 transferFrom | _allowed is a nested mapping, from and to may coincide, and SafeMath/internal calls are present. Different parameter names cannot establish non-aliasing. The current fallback is warranted. |
| O4 / AC mapping_write withdraw | The owner variable is read at entry. The transfer following the guard contains no write to owner. The guard → transfer control constraint awaits verification and cannot justify a STATE_DEF_USE edge. |
| O5 / AC buggy_18 transferOwnership | The execution constraints of the onlyOwner modifier are essential. A state assignment involving newOwner cannot by itself express the authorization condition. Modifier fallback remains in force. |
| O6 / AC mapping_write set | The variable map is a dynamic array with a length modification and an element write. Its filename cannot justify simple mapping treatment. Fallback remains in force. |
| O7 / R buggy_36 SafeMath.mul | All of a/b/c are scalar parameters or locals. The set of state events should be empty. The existing scalar E2 remains unchanged. The broad version range for require binding is handled conservatively and separately. |
| O8 / AC buggy_26 transferTo_txorigin31 | The variable owner_txorigin31 is a parameter. The expression to.call.value(amount) lacks a final invocation and cannot count as an executed external call. The inheritance/interface boundary still triggers fallback. |
| O9 / AC arbitrary_location_write_simple PopBonusCode | The unsigned length check and -- involve array- and version-specific semantics. Without array support, fallback remains necessary. A later write cannot supply the value for the earlier check. |

The 11 original synthetic oracle cases were also rechecked using their preserved source SHA digests. New tests add 10 categories of positive and negative event-order cases and counterexamples involving inheritance and versions.
Some test constructs sharing names with built-ins serve only to probe parser robustness. Their language validity in the target versions remains unverified.
The 20 rechecked cases are observations. No automated observations were substituted for independent ground truth.

Another statically confirmed example of newly recorded ordering in real code is the state update following the send condition in buggy_11.sol.
This is a structural CALL → WRITE ordering. The write may target lastPlayer, so the relation should not be called a balance data dependency.
F3_EDGE_PROVENANCE records specific events, declaration identities, original nodes and CFG witnesses for subsequent case-by-case human review.
