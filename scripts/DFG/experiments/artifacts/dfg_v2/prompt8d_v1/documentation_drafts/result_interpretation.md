**The results qualify the initial interpretation of 8C.** Renaming while preserving token lengths and positions yielded substantially higher scores than the earlier idN intervention. Reentrancy G0/G3R scores rose from 35.61/38.49 to 60.13/67.76 and access control scores from 10.70/10.53 to 90.13/93.39. Removing naming cues from injection cannot fully explain the earlier idN decline. Replacement token values also differed, precluding an independent causal estimate of displacement.

**Reentrancy performance still declined substantially with the other token positions fixed.** Relative to unmodified BF1, B_full reduced reentrancy G0/G3R by 36.30/29.18 percentage points and access control by 6.05/2.58 points. This demonstrates sensitivity of the frozen model to identifier values. It does not establish exclusive reliance on names or failure to learn semantics.

|Task/profile|B_full BF1|Macro-F1|Precision|Recall|
|---|---:|---:|---:|---:|
|Reentrancy G0|60.1317|67.6627|92.9512|45.7557|
|Reentrancy G3R|67.7559|72.8595|94.4532|53.9605|
|Access control G0|90.1299|92.2052|94.8041|87.8965|
|Access control G3R|93.3903|94.8194|95.1568|92.9752|

In this small subset, renaming matched marker names had a larger effect than renaming matched ordinary names. Reentrancy scores were 95.3652 versus 96.3192 for G0 and 95.8106 versus 96.9344 for G3R. Access control scores were 95.9495 versus 96.1753 for G0 and 95.7184 versus 95.9526 for G3R. Matching covered only R 100/2585 (3.87%) and AC 146/2222 (6.57%) marker names. C also modified more nodes and lexical occurrences. The comparison cannot establish robustness to all ordinary names or a causal effect at equal intervention intensity.

For pooled orig errors, B_full corrected 123/111 existing errors and introduced 3538/3032 errors for reentrancy G0/G3R. For AC, the corresponding counts were 0/3 and 316/149. Under C_matched, F1 scores and classifications for reentrancy G3R and AC G0 remained unchanged, yet positive-class probabilities changed for 6047 and 2453 nodes, respectively. Identical scores do not imply that inputs were ignored or that hidden representations or probabilities remained constant.

G3R outperformed G0 under B_full, indicating greater robustness under this fixed intervention. This was not an external evaluation after retraining. It cannot establish a causal gain from DDG semantics alone or justify reselecting G*.