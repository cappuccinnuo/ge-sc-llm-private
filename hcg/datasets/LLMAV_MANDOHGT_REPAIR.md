# Phase 2: conservative repair

First-pass run 47979797534 completed all 293 checks. It produced 11 R6 and 1 R7 technical candidates; 119 R2 files also built but remain disputed. The 162 actual failures are the immutable second-pass cohort.

The leading R6 failure was a missing semicolon: 122 of 124 failures first reported this diagnostic. Solidity's official 0.4.0 release notes specify changing an existing modifier placeholder from "_" to "_;". The same release also changed payable, exception and modifier-return semantics. A syntax overlay is therefore a technical compatibility experiment, not automatic proof that historical vulnerability behavior is preserved. See https://www.soliditylang.org/blog/2016/09/08/solidity-0.4.0-release-announcement/.

The second pass permits only the documented placeholder punctuation, named-initializer trailing comma removal for five specifically observed R8 files, and moving one observed incorrectly placed added version pragma without moving lines. No labelled line is changed; no new modifier placeholder, payable declaration, arithmetic, authorization, or state operation is invented. The exact original source hash and labels are revalidated. Both original generators and Slither 0.8.0 remain unmodified. Existing compiler repair is reused. Where the original compiler can be identified from first-pass evidence, bytecode and ABI comparisons are recorded, without claiming cross-version equivalence. Every newly built source overlay remains quarantined pending independent semantic review.

No official dataset merge, annotation edit, or change to the research branch is performed.
