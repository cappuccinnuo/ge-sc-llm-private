# EP2 Section 0 verification of call resolution before edge construction

On each node task, the number of resolved calls among the original 347 EP0e candidates increased from 312 to 334 (96.2536%), a gain of 22. There were 0 bindings outside the candidate set. All fields of the previously resolved calls remained unchanged for reentrancy (558/558) and access control (552/552). EP0d projection coverage was 257/259 and 266/268, with indeterminate fractions of 16/259 and 14/268. Both original requirements still passed.

This r9 revision followed inspection of EP0e results and is descriptive only. The original EP0e check against the 90% threshold remains recorded as failed. Disambiguation resolved 18 direct library overloads. Recursive receiver_type inference recovered another 4 after inner calls were bound, without additional rules. The user approved retaining the observed chained resolutions. The actual remaining count was 13, compared with the earlier projection of 17.

Reentrancy transitions comprised 351 unknown→address_builtin, 2 unknown→call_option and 22 unknown→resolved. Access control had 3 unknown→call_option and 22 unknown→resolved. Most outer low-level calls in access control already had a classification other than unknown, so the reentrancy counts cannot be applied to that task. One unsupported_callee_shape remains in access control.

All 90 targeted tests passed. During development the absolute import in a new test was corrected first. An earlier equivalence test incorrectly assumed that legacy_type was empty for the built-in now. The correction permits only a unique target among same-name overloads matching argument count and receiver type, as specified in r9. Other frozen rules still require exact equality. Both failure logs and source snapshots are retained. Earlier historical test artifacts remain unchanged.

The two task JSON files record new bindings per call, changes to unknown, comparisons with previous bindings and recalculation against the HCG reference. This report predates any F4 edge construction. EP2 Section 1 follows. Training runs to date total 0.
