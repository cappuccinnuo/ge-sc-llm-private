# Prompt 8D independent verification of the complete inference summary

Verification passed without a model forward pass or training.

All 300 results, status records and SHA digests were present. Labels under orig/C1 and source/fold identities aligned. Independent recalculation from predictions yielded 3600 fold results, 360 pooled results, 240 fold means, 1980 change records, 1200 fold pairs, 120 pooled pairs and 80 paired means.

The contrasts were B_full−8C_idN and C_matched−B_matched. The two label sets and three cohorts were kept separate. For non-SolidiFI nodes, classifications and float32 probabilities remained identical. No non-SolidiFI fold means were reported.

The report_facts status is checked. See review.json for SHA digests and individual checks. This verification establishes statistical and identity consistency without establishing a purely causal interpretation of the diagnostic differences.
