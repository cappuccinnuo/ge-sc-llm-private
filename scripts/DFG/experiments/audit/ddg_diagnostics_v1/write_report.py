"""Write the evidence-graded report from completed diagnostics; no model loads."""
import csv
import json
from pathlib import Path
from .diagnostic_common import ROOT, read_json
TASKS=[('reentrancy_author','contract'),('access_control_author','contract'),
       ('reentrancy_author','node'),('access_control_author','node')]
NAMES={TASKS[0]:'Reentrancy / contract',TASKS[1]:'Access control / contract',TASKS[2]:'Reentrancy / node',TASKS[3]:'Access control / node'}
def table(headers,rows):
    esc=lambda value:str(value).replace('|',r'\|')
    return '\n'.join(['| '+' | '.join(map(esc,headers))+' |','|'+'|'.join(['---']*len(headers))+'|']+
                     ['| '+' | '.join(map(esc,row))+' |' for row in rows])
def main():
    s=read_json(ROOT/'aggregate_summary.json')
    audit=read_json(ROOT/'input_audit.json')
    tests=read_json(ROOT/'final_tests.json')
    assert tests['returncode']==0
    assert s['paired_best_folds']==30 and s['independent_prediction_recomputation']=='passed'
    assert audit['final_drift_check']['passed']
    static=read_json(ROOT/'static/summary.json')['tasks']
    rows=s['main_best']
    find=lambda key,variant,condition:next(r for r in rows if (r['cohort'],r['task'])==key and r['variant']==variant and r['condition']==condition)
    metric=lambda r:r['equal_fold_metrics']['buggy_f1']['mean']
    base=[];zero=[];info=[];messages=[];rew=[]
    for key in TASKS:
        e0=find(key,'E0','N');n=find(key,'E1','N');z=find(key,'E1','Z')
        base.append([NAMES[key],f"{metric(e0):.4f}",f"{metric(n):.4f}",f"{metric(n)-metric(e0):+.4f}"])
        zero.append([NAMES[key],f"{metric(z):.4f}",f"{metric(z)-metric(n):+.4f}",
                     str(z['prediction_flips'])+'/'+str(z['pooled_count']),
                     str(z['corrected'])+'/'+str(z['introduced']),
                     f"{z['probability_abs_mean_pooled']:.6g}",
                     str(z['folds_with_probability_change'])+'/'+str(len(z['folds']))])
        st=static[key[0]+'_'+key[1]];i=st['information_increment'];c=st['counts']
        far=i['distance_buckets'].get('>2',0)+i['distance_buckets'].get('unreachable',0)
        info.append([NAMES[key],str(c['functions_analyzed'])+'/'+str(c['functions_total']),
                     str(c['facts_extracted'])+'/'+str(c['facts_projected']),
                     i['ddg_edges'],f"{far}/{i['ddg_edges']} ({100*far/i['ddg_edges']:.2f}%)",
                     f"{i['nodes_with_new_upstream_two']}/{i['nodes']} ({100*i['nodes_with_new_upstream_two']/i['nodes']:.2f}%)"])
        for layer in ['0','1']:
            m=next(r for r in s['message_summary'] if (r['cohort'],r['task'])==key and r['variant']=='E1'
                   and r['checkpoint']=='best' and r['condition']=='N' and str(r['layer'])==layer and r['branch']=='message_to_residual_ratio')
            d=next(r for r in s['message_summary'] if (r['cohort'],r['task'])==key and r['variant']=='E1'
                   and r['checkpoint']=='best' and r['condition']=='N' and str(r['layer'])==layer and r['branch']=='ddg_to_base_ratio')
            messages.append([NAMES[key],int(layer)+1,f"{m['node_weighted_mean_across_forwards']['mean']:.6g}",
                             f"{d['node_weighted_mean_across_forwards']['mean']:.6g}",
                             m['excluded_near_zero_denominator'],d['excluded_near_zero_denominator']])
    with (ROOT/'rewiring_validation.csv').open() as f:rv=list(csv.DictReader(f))
    for key in TASKS:
        for seed in [101,102,103]:
            v=[r for r in rv if (r['cohort'],r['task'])==key and int(r['seed'])==seed]
            edges=sum(int(r['validation_ddg_edges']) for r in v)
            changed=sum(int(r['validation_replaced_semantic_edges']) for r in v)
            zfolds=sum(int(r['validation_replaced_semantic_edges'])==0 for r in v)
            r=find(key,'E1','R'+str(seed))
            rew.append([NAMES[key],seed,f"{changed}/{edges} ({100*changed/edges:.3f}%)",
                        str(zfolds)+'/'+str(len(v)),r['prediction_flips'],
                        f"{metric(r)-metric(find(key,'E1','N')):+.4f}"])
    resources=[]
    for stage in ['pilot_v2','remaining']:
        comp=read_json(ROOT/'forward'/stage/'completion.json')
        for j in comp['jobs']:
            resources.extend(read_json(ROOT/'forward'/stage/j/'result.json')['variants'].values())
    max_mem=max(v['cuda_peak_allocated_bytes'] for v in resources)/2**20
    checkpoint_count=s['checkpoint_evaluations']
    text=f"""# MANDO-LLM + DDG diagnostic report

Codex conducted this analysis on 2026-10-13 using only existing formal experiments and frozen weights. The primary analysis covered all 30 paired folds. The initial and last states were also examined for 7 prespecified pilots, bringing the total to {checkpoint_count} checkpoint evaluations. There was no retraining or epoch selection.

## Main findings

The evidence supports neither the blanket claim that the DDG was never integrated into the model nor the claim that the DDG is ineffective for reentrancy or access control. DDG messages changed probabilities and some class predictions. Some changes helped and others hurt. The current approach has yet to yield a consistent net gain.
Several findings coexist. Local scalar and entry-point dependencies dominate. Important state and modifier dependencies are missing. Most edge endpoints were already within two hops. Message and residual magnitudes differ across the folds. Repeated templates and conflicting label contexts occur, and a few genuine projection and parsing defects were confirmed. Controlled retraining has yet to isolate the causal contribution of each factor to F1.

The report distinguishes four types of evidence.

- **Direct evidence** comes from frozen files, original labels, predictions, graph counts and source code.
- **Code-based inference** identifies mechanisms implied by the verified implementation and its data structures.
- **Diagnostic observations** are measurements under conditions N, Z and R with the model frozen.
- **Hypotheses requiring validation** are explanations that need new experiments or independent annotation checks.

## 1. Archive, scope and formal results

The archive HEAD was `3fb3fbcaed34c5c97976b570aac484935aa81484`. Training was based on `646e9b3495c0fe7f2c4a6e4b72d0bab64d6ee2fc`. A read-only check using the existing `report_stage_c.py` returned `complete_tasks=4` and `pending_tasks=0`. The `formal verify` command was omitted because it requires identical HEAD revisions.
At completion, all 5387 protected files retained their original digests. HEAD was unchanged and no files had been added within the protected scope. This set included all 8 original final_v1 reports, 1217 assets from the main run directory, 44 assets from the original fold 0 directory, all previously tracked files and the prepared inputs relevant to these diagnostics. See `input_audit.json` and `archive/protection_scope.json`.

The table reproduces the equally weighted fold means of Buggy-F1 (%) at the formal best checkpoints. These are CV validation scores. They provide no independent test estimate. Node-task metrics use HCG nodes as the unit of analysis without deduplication by source line.

{table(['Task','E0','E1','E1−E0 (percentage points)'],base)}

For all trained checkpoints with archived predictions, the discrete predictions under normal conditions, all four metrics and the confusion matrices matched the archive. Probabilities met the prespecified tolerances of atol=1e-6 and rtol=1e-5. The N wrapper reproduced the native forward pass bit for bit. After each intervention, outputs, graph, parameter identities and weight digests were restored. Only one model was instantiated at a time. The recorded peak CUDA memory allocated by torch was {max_mem:.2f} MiB, excluding memory used by Windows, drivers and other processes.

## 2. Q1. What dependencies are covered, and what is missing?

**Implementation evidence.** The current analysis tracks intraprocedural scalar definition–use dependencies, identifying symbols by declaration and scope. It includes supported parameters, local scalars and named return variables. The implementation omits state storage contents, mapping contents, reference aliasing, modifier execution and interprocedural summaries. A successfully analyzed function may still have data dependencies outside this scope.

{table(['Task','Analyzed / source function bodies','Extracted / projected facts','Actual DDG edges','Connections beyond the original two-hop neighborhood','Nodes gaining two-hop upstream context'],info)}

The denominator counts callable function bodies parsed from the task files, excluding modifier definitions. Functions in files that triggered file-level fallback count as failures. The projection rate measures only the local facts already extracted. It cannot establish coverage of all Solidity dependencies. Facts projected onto the same node pair are deduplicated, and self-loops are filtered. For file-level and function-level counts and reasons, see `coverage.csv`, `static/function_coverage.csv` and `static/facts.csv`.

In the node tasks, edges originating at entry nodes accounted for 1162/1711 edges for reentrancy and 2416/2632 for access control. Entry definitions also include constructors and default definitions of local variables in legacy mode. Calling all of these edges parameter edges would be inaccurate. Among symbol-level facts, 2014/2636 for reentrancy and 3833/4101 for access control originated from parameters. Thus, the augmentation primarily adds propagation of parameters and local values, with limited coverage of security-relevant storage semantics.

**Supported interpretation.** The current DDG may omit balance updates relevant to reentrancy, owner state used in permission checks, modifiers and cross-function relationships.
**Limit of inference.** The evidence does not establish that incomplete coverage accounts for all errors. In access control (AC), 86 of the 87 errors shared by both models on buggy_18 and all 42 shared errors on buggy_26 lay within the two-layer reach of DDG messages yet remained uncorrected.

## 3. Q2. How much new context is added?

Distances in the preceding table use the base topology actually produced by the production `reflect_graph` function, including its original reflection rules. The DDG adds only forward DATA_DEF_USE edges. Distances greater than 2 and unreachable pairs count as beyond the original two-hop neighborhood. The per-edge table records distance 0, self-loops and mapping status separately.

For the node tasks, only 25.31% of DDG connections for reentrancy and 10.22% for access control extended beyond the original two-hop neighborhood. This limits the proportion of edges that directly extend reachable context. Even a DDG edge between nearby nodes adds a typed, direct message channel, so classifying all such edges as redundant would be unjustified.
The proportion of edges with endpoints beyond two hops differs from the proportion of nodes gaining new upstream context within two hops. Adding one DDG edge can also change two-layer propagation paths for adjacent nodes. Full statistics appear in `edge_increment.csv`, `static/*_edges.csv` and `*_node_context.csv`.

## 4. Q3. How strongly does the frozen model depend on the DDG?

Condition Z zeros the actual messages from DDG relations in both layers before the cross-relation mean. It preserves the graph, relation dictionary, attention, E1 weights and cross-relation denominator. This intervention differs from training an E0 baseline from scratch. The table compares Z with normal E1 over all folds. The probability difference is the mean absolute difference pooled over validation samples for each task, on a scale from 0 to 1.

{table(['Task','Z Buggy-F1','Z−N (percentage points)','Flips / scored samples','Errors corrected / introduced','Mean |Δp|','Folds with probability changes'],zero)}

The two contrasts answer different questions. E1−E0 includes differences in training trajectories, parameters and relation schemas. N−Z measures only the effect of DDG messages with the current E1 weights fixed. Normal E1 can therefore outperform E1 with messages zeroed even when E1 fails to consistently outperform E0. The two comparisons must be interpreted separately.

For per-fold means, medians, p95 and maxima of logit and probability changes, prediction flips, four metrics and confusion matrices, see `sensitivity.csv`. For representation changes before and after LayerNorm, see `representation_changes.csv`. The complete `message_norms.csv` occupies approximately 1.23 GB. For summaries, consult `aggregate_summary.json` and `message_global_by_fold.csv` first. Equality of F1 scores, class predictions, probabilities and logits was checked separately. Agreement on one measure need not imply agreement on the others.

A difficult case was fold 8 of the reentrancy node task. Buggy-F1 was 67.5579 under N and 67.1391 under Z. Z introduced 7 errors and corrected none. The current DDG messages helped some nodes but failed to resolve the errors concentrated in buggy_18. For nodes 2706 and 2670 of this file, N and Z probabilities were bitwise identical. For node 2675, the probability fell from approximately 0.432524 to 0.430357 and the prediction remained negative. Interventions with frozen weights characterize the sensitivity of the current model. They cannot bound the performance attainable by retraining without the DDG.

## 5. Q4. Does rewiring the DDG make a difference?

Rewiring was restricted to the same file, the same identifiable function and the same canonical relation. It preserved each node's in-degree and out-degree for that relation. Many groups had only one source node or fewer than two edges, limiting possible swaps. The table pools DDG edges from validation files across all folds, reporting each seed separately. Evaluation introduced no new parameters, cross-file swaps or label-based edge selection.

{table(['Task','Perturbation seed','Validation semantic edges replaced','Folds with no validation changes','Prediction flips','R−N F1 (percentage points)'],rew)}

For instance, in fold 0 of the reentrancy contract task, R101 replaced only 6/698 validation edges, R102 replaced 4/698 and R103 replaced 0. Although R103 changed edges in training files, identical validation logits are expected because files are disconnected. This result provides no evidence that the model ignores dependency semantics.

**Conclusion.** Under these constraints, condition R generally provides too little perturbation for a broad test of the value of correct dependency semantics. All three seeds were retained without selecting for the largest perturbation or best result. No arbitrary cross-function rewiring was used to increase perturbations. See `rewiring_audit.json` and `rewiring_validation.csv`.

## 6. Q5. Do relation averaging, residual connections and initialization attenuate the effect?

**Source code and runtime evidence.** DGL 0.6.1 first aggregates each canonical relation separately and then averages the participating relation outputs for a destination type. If a node has no incoming edge of a particular relation, a zero message can still enter the mean for that type. A synthetic test confirmed this behavior. Adding relations to the E1 schema may therefore affect both DDG endpoints and the denominator for base messages at nodes without incoming DDG edges.

The original HGT normalizes attention with softmax within each canonical relation. Base and DDG relations have no joint competition gate. The skip parameter is initialized to 1, giving alpha=sigmoid(skip) of approximately 0.7311. This coefficient alone cannot determine the ratio of actual branch norms. In the first layer, the linear transformation `adapt` can map a node's raw 512-dimensional token ID vector to a representation with a large norm.

For the normal E1 forward pass at the best checkpoint, norm ratios were first computed per node, excluding near-zero denominators. Results were pooled over mutually exclusive node types by node count, then averaged with equal weight per fold. The full graph includes both training and validation nodes.

{table(['Task','Layer','Mean message branch / residual','Mean DDG sum / base sum','Total near-zero residual exclusions','Total near-zero base exclusions'],messages)}

The measured branches are `alpha*drop(a_linear(cross_mean))` and `(1−alpha)*h`. The comparison extends beyond raw DDG vectors. The bias in a_linear, cancellation between relation vectors and LayerNorm all affect magnitudes. Norm ratios alone cannot establish causality. Medians, p95 and fractions of zeros by type and file are retained in `message_norms.csv`. Overall quantiles were never inferred from group quantiles.

The overall mean DDG/base ratio includes nodes with zero DDG messages. It reflects both sparse coverage and message magnitude. A low mean cannot establish that individual DDG messages are uniformly small.

**Initialization evidence.** Xavier initialization is applied to each entire four-dimensional relation_att/msg bank of shape `[relations,heads,d_k,d_k]`, with `fan_in=heads*d_k²` and `fan_out=relations*d_k²`. The theoretical standard deviation for new DDG relations is only about 2.59% to 2.74% of that obtained by applying Xavier to each square head matrix separately. The observed standard deviations of the initial matrices were approximately 0.00647 to 0.00687. Shared E1 relations came from the E0 bank and new relations came from the E1 bank. Each calculation used the shape of its actual source bank.
The standard deviations of DDG message parameters increased at both best and last checkpoints in the pilots. Small initial values do not preclude learning. See `parameter_scales.csv`. Initial and last checkpoint diagnostics were limited to the pilots.

**Observations across all folds and limitations.** Messages were far from uniformly negligible. For the node tasks, mean overall message/residual ratios were approximately 0.59–0.71 in the first layer and 0.66–0.67 in the second. Some folds exceeded 1. The relatively small message magnitudes observed in the first pilot cannot establish that residuals entirely overwhelm the DDG. Relation averaging and initialization remain candidate mechanisms, but the evidence cannot identify either as the main cause. Both E0 and E1 use the original HGT initialization rule for four-dimensional parameter banks. The rule alone cannot explain their score differences.
**Other possible explanations** include feature separability, dependency coverage, label context and early-stopping selection. Neither fusion nor initialization was changed in this phase, leaving their relative contributions unresolved.

A few DDG relations occurred only in validation files. The numbers of relation–fold combinations without training edges were 2/70 for reentrancy contracts, 3/80 for access control contracts, 1/120 for reentrancy nodes and 4/150 for access control nodes. All other combinations with training edges had a nonzero message gradient at some point in the training records. Validation sensitivity therefore cannot all be ascribed to learned dependency semantics. Validation-only relations may primarily reflect initialization and updates unrelated to supervision. See `static/relation_support.csv`. The measure of influence through two-layer DDG paths also excludes changes in schema-dependent averaging denominators and training effects on shared parameters.

## 7. Q6. How do duplicates, label distributions and difficult files affect the results?

Exact matching against the training set alone showed that 6556/6570 (99.79%) positive validation nodes for reentrancy and 2948/2977 (99.03%) for access control had identical stored code in the training split of the corresponding fold. Exact duplicates of the actual `float32[512]` features yielded the same counts. The index was constructed from training data first. Validation labels were used only for grouping after matching and played no role in graph construction or interventions.

Structural nodes alone cannot explain the result. After excluding end_if/end_loop, positive duplicate rates remained at 99.76% for reentrancy and 99.03% for AC. Among positive expression nodes, the corresponding rates were 99.82% and 99.63%. All four graphs had nonempty stored code. See `static/duplicate_strata.json` and its CSV counterpart. Results were grouped by validation node type, while matches could come from any training node type.

Identical local code also had conflicting labels. For 5727/12036 validation nodes in reentrancy and 2819/7710 in AC, the corresponding training group contained both labels. Local text alone cannot capture program context or annotation scope. Duplication alone cannot establish data leakage, pure memorization or labeling errors.

Of the 252 shared errors on reentrancy file buggy_18, 214 had exact text matches in training and 194 matched only examples with the opposite label. Node 2706, an external call on original source line 115, had original label 0, while all 37 identical training texts carried label 1. In AC, buggy_18 and buggy_26 accounted for 87 and 42 shared errors, respectively. Most also had matches with opposite labels.
These observations directly document ambiguity in the template and label contexts relevant to evaluation. They cannot settle which ground-truth annotation is correct. The authors' labels were preserved throughout. Predictions were never used to revise them.

Some corrected errors and some newly introduced errors occurred at nodes with no direct DDG path. For example, none of the 17 AC nodes whose classifications differed between E0 and E1 had a two-layer DDG message path. Such changes may reflect differences in shared parameters after paired training and changes in the schema. They cannot be attributed to adding a dependency edge at the node itself. See `case_studies.md` for complete source code, labels and N/Z/R results.

## 8. Confirmed defects in the original implementation left unchanged in this phase

1. **Incorrect rejection of projections due to DOT escaping.** In `scripts/DFG/projection.py:13–24,53–55`, decoding DOT according to Python string rules alters some valid source escapes. The logic in `pipeline.py:33–38` then triggers DDG fallback for the entire file. This affects 3 reentrancy files and 5 AC contract files (2 in the AC node subset). An independent check established that pydot serialization of the exact AST source matched the stored code even though the existing code_equal returned false. This identifies a serialization compatibility defect. It provides no proof of a source version mismatch.
2. **Function fallback caused by comments between if and else.** In `semantic_cfg.py:44–48`, the collected body fields include comment nodes. The parser example yielded 0 facts and triggered fallback with the comment present, and yielded 3 facts after removal. No solc compilation check was performed. This probe establishes parser behavior only and cannot establish that the example compiles.

These independent checks confirmed existing defects. No formal graphs were modified and no fallback was bypassed. The defects reduce coverage. Without retraining after a fix, they cannot account for all F1 differences on the available evidence.

## 9. Q7. What should take priority next?

The evidence does not warrant immediately replacing HGT or adding further model components. Correctness and effectiveness should be examined separately, avoiding simultaneous changes to labels, graphs and fusion in a single experiment.

1. **Minimal correctness checks.** Fix the two confirmed projection and parsing compatibility defects in a separate version. First verify restored DDG coverage and invariants on fixed examples and affected real files. This work neither expands state analysis nor guarantees an F1 increase.
2. **Minimal investigation of the data.** For buggy_18 and each matching training fragment with an opposite label, examine the existing CSV records, provenance of the authors' labels and complete function context. Retain uncertain labels and never change labels to match predictions. A separate evaluation could subsequently group templates or test across sources while keeping the formal paper_kfold results archived.
3. Once labeling criteria and evaluation issues are clear, examine a small set of manually verified functions to determine whether dependencies involving balance state, owner and modifiers capture the intended security semantics. Use those findings to decide whether to expand the DDG. The current coverage evidence favors investigating this direction over simply adding more local parameter edges.
4. Conduct controlled retraining for fusion or initialization as a separate study with the same graphs and folds, holding annotations and DDG scope fixed. The norm observations suggest possible explanations without guaranteeing improvement.

This phase ended here. None of the proposed changes or new training runs was carried out.

## 10. Tests, failure records and work outside this phase

Independent diagnostic tests covered N/native equivalence, disabled logging, zeroed messages and preserved schema under Z, no changes in the absence of a DDG, exception recovery, degree preservation, boundaries and parallel edges under R, label independence, identity alignment, rejection by archive checks and independent metric recomputation. The final pytest run recorded {tests['passed']} passed, 0 failed, 0 skipped and {tests['warnings']} dependency deprecation warnings. See `final_tests.log` and `final_tests.json` for complete output. An additional 210 consistency assertions covered duplicate strata.

The first pilot failed before model construction when torch 1.8 queried peak memory before CUDA initialization. The separate diagnostic script was updated to enforce initialization order and include a regression test. The directory `forward/pilot` and its logs were retained. The successful batch was `pilot_v2`. No tolerances were relaxed in response to discrepancies with native predictions. The statistical issues in the initial D1 draft and their corrections are preserved in `static/draft_v1` and `diagnostic_statistics_corrections.json`.
Dependency deprecation warnings in the older versions of PyTorch and DGL were retained without upgrades or changes to application code.

This phase involved no training or optimizer updates, extension of last-checkpoint analyses to all folds, multiple training seeds, additional vulnerability categories, model or compiler downloads, solc compilation, original label revisions, control condition removing DDG relations, arbitrary cross-function rewiring, state extensions or reverse DDG edges. Small F1 differences from a single seed do not support claims of statistical significance.

All new code, logs and results are in this diagnostic directory. The README records the commands and definitions used. HANDOVER, training_changes, the previous final_v1 and the formal experiment configuration were unchanged.
"""
    with (ROOT/'diagnostic_report.md').open('x',encoding='utf8') as f:f.write(text)
    print('Written diagnostic_report.md')
if __name__=='__main__':main()
