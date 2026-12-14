# Residual marker risk after selective idN renaming in F

Recorded by Codex. The audit created evidence only in this directory. It left the F plan and features, original graphs and labels, earlier renaming maps and active B/C workers unchanged. It involved no model forward passes or training.

**Selective replacement of injection markers with idN left the marker category identifiable through a new naming pattern.** The existing F feature_view.py directly reuses the frozen 8C replacement_map/rewrite_code. Only txorigin/re_ent marker names become id0, id1 and so on. Ordinary names remain unchanged. Applying this procedure consistently across training, validation and testing avoids the distribution shift induced by test-only renaming. The model can still learn associations between idN and injection labels. Splitting by clone group does not automatically remove a pattern shared across groups.

## Evidence and verification

The audit read the exact A_v2 scope, mappings from 100 earlier 8C inference reports, original graph code, frozen source files and node_views. Each file had to use the same mapping across profiles. Checks covered the source SHA, agreement with prior mappings and absence of idN collisions for each file. Rewriting original code for all 19,746 nodes had to reproduce A_v2. The frozen function_compat_span extracted original function text from the same preprocessed source for exact comparison after rewriting. The audit used neither reverse inference nor approximate line matching.

The rule matches complete identifiers of the form `id[0-9]+` in the idN family. It excludes comments, strings and substrings of longer identifiers. The original source, node code and function text each contained 0 matches. Every new match was traceable to a mapped marker. No naturally occurring idN confounder was found.

|Task/source|File identities|New names counted per file|Original source idN occurrences|Rewritten source occurrences|Rewritten node code occurrences|Nodes matching OR|
|---|---:|---:|---:|---:|---:|---:|
|Access control/SolidiFI|40|2222|0|3333|7777|3160|
|Access control/nonSolidiFI|17|0|0|0|0|0|
|Reentrancy/SolidiFI|40|2585|0|5517|14790|6860|
|Reentrancy/nonSolidiFI|31|0|0|0|0|0|

Node code counts may repeat source content because container and function nodes can include nested statements. They do not count independent source locations. The 128 file identities include separate identities for same-named files in different tasks. SolidiFI accounts for 80.

## Baseline without learning

The rule predicts a positive label when any idN appears in the current node or its enclosing function in the AST. Outputs include node_text, function_text and OR for original text, rewritten text and newly introduced names alone. The table reports pooled HCG node metrics for OR after renaming. It does not average folds equally. The orig/C1/C2 analyses reuse frozen diagnostic labels and masks without treating C1/C2 as ground truth.

|Task|Source|Labels|Scored nodes|BF1|Precision|Recall|TN/FP/FN/TP|
|---|---|---|---:|---:|---:|---:|---|
|Access control|SolidiFI|orig|7191|95.733203|92.658228|99.019276|4002/232/29/2928|
|Access control|nonSolidiFI|orig|519|0.000000|0.000000|0.000000|499/0/20/0|
|Access control|SolidiFI|C1|7191|97.952655|96.898734|99.029754|4001/98/30/3062|
|Access control|nonSolidiFI|C1|519|0.000000|0.000000|0.000000|499/0/20/0|
|Access control|SolidiFI|C2|7025|99.983625|99.967256|100.000000|3971/1/0/3053|
|Access control|nonSolidiFI|C2|264|0.000000|0.000000|0.000000|244/0/20/0|
|Reentrancy|SolidiFI|orig|10891|97.589012|95.291545|100.000000|4031/323/0/6537|
|Reentrancy|nonSolidiFI|orig|1145|0.000000|0.000000|0.000000|1112/0/33/0|
|Reentrancy|SolidiFI|C1|10891|99.199177|98.411079|100.000000|4031/109/0/6751|
|Reentrancy|nonSolidiFI|C1|1145|0.000000|0.000000|0.000000|1112/0/33/0|
|Reentrancy|SolidiFI|C2|10755|99.977786|99.955582|100.000000|4001/3/0/6751|
|Reentrancy|nonSolidiFI|C2|1051|0.000000|0.000000|0.000000|1019/0/32/0|

The idN rule predicted only negatives on original text. After renaming, every prediction matched the rule that detects only newly introduced names. Independent BF1 calculations from the confusion matrices for all 108 rows differed by less than 1e-12. Without training, the rule achieved 99.983625 for access control and 99.977786 for reentrancy on SolidiFI C2, and consistently scored 0 outside SolidiFI.

Synthetic injections thus remain highly recognizable under idN. **These scores do not predict the performance of a particular trained GNN.** They are not formal results for the future grouped folds. Function-level OR covers the entire lexical scope, which may exceed the receptive field of a model with a finite number of message-passing layers. Retain the node_text/function_text breakdown. C2 excludes some nodes, so scores near 100 cannot represent performance on the unfiltered task.

## Implications for the existing F plan

- The prepared artifacts define a grouped benchmark with selective marker replacement. Lexical shortcuts associated with injection may remain.
- The earlier 8C test-time intervention still measures sensitivity of the original model to marker spelling and features. These findings do not invalidate the frozen diagnostic results.
- If subsequent research aims to remove marker shortcuts, explain the risk to the user and confirm a new procedure and audit criteria that apply uniformly to ordinary and injected names. Do not silently change mappings or regenerate features within the sealed F plan. This audit implemented no alternative.
- Pending that decision, earlier references to neutralization must not imply successful verification that shortcuts have been eliminated. The label view, seeds, execution environment and training authorization still require specification.

This directory contains audit.py, risk.json, pooled_metrics.csv, file_counts.csv and totals.csv. The audit used no GPU and did not interfere with the 300 ongoing inference runs.

## Reproduction without overwriting existing artifacts

    cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
    PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. CUDA_VISIBLE_DEVICES='' python -B scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/F_naming_risk/audit.py

risk.json SHA256 335c349c222d0b171df7cc0871e1a066a5debfd3dc2fda2bbc0fb11fda267537
Script SHA256 5fb557bc560a526a6dfd338e8b90c475ed142bc3e0d9ea4839d6b1ff80740d8a
