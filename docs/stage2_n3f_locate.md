# Locate-then-Judge on B2R

One network for lines and contracts. It replaces the separate step that adds the graph score and the LLM
score with a logistic regression.

## Why

* Today's contract score is a soft maximum (LogAvgExp) of the line scores. Step A showed the cost: a contract
  loss that runs through the line scores damages line ranking. Line labels, in contrast, helped contracts.
* On DAppSCAN the current N3 line model already ranks a guilty function among the first three in about 70% of
  the vulnerable contracts, but the contract decision stays weak (AUC about 63). The model often knows where
  to look and does not use it in the decision.
* RHDA's dual attention (nodes within a type, then types) builds only the contract vector and is not taught
  where the bug is. ORACAL separates two feature branches and then averages all nodes. CAL (arXiv 2112.15089)
  splits a graph into cause and background but has to guess the split. B2R has line labels for that.

## The network

| Step | What it does |
|---|---|
| Read | The frozen Qwen vector of each function enters the graph on its function node (`n3`, `holds`). Unchanged. |
| Locate | Statements are pooled into their function by attention. Attention over the functions gives the suspect. During training the line labels say which function is guilty: loss `-log(attention on guilty functions)`, weight 0.5. |
| Judge | The contract logit is computed from the suspect and its difference from the attention-weighted rest. |

The line path is today's N3 line model. The head reads the hidden state before the graph correction. The
gradient of its losses into the shared layers is 0 for 10 epochs and then scaled by 0.1, the values of
Step A. With 0 throughout, the line scores equal today's N3 line scores exactly (tested).

The suspect must be one of the contract's own real functions. Slither's artificial `slitherConstructor*`
functions span the whole contract, and imported code has no labels. Both still pass messages. A contract
without an own function uses the next wider set. `check` reports how often that happens.

Test contracts need no labels. The design uses nothing that is specific to B2R: a data set needs contract
labels, and line labels for its vulnerable training contracts.

## Versions

| Name | Purpose |
|---|---|
| `readout` | Today's contract readout with the same LLM vectors: does the new head matter at equal inputs? |
| `attention` | Head without the location loss: does teaching the location matter? |
| `locate` | Decision from the suspect alone: does the comparison with the rest matter? |
| `judge` | The full design. **Primary, fixed before the runs.** |
| `wrong` | Full design taught the wrong function of the same contract: control. |

References, reused without new fits: `graph` (Stage 2 model C for contracts, C-nofile for lines) and `n3`
(today's N3: worst function plus graph score for contracts, the `llm` arm for lines).

## Run

Nothing is downloaded and the LLM is not loaded. Needed in `$B2R_HOME/semgraph-stage2-n3f`: the function
vectors, `confirm/contract-seeds` and `graph/real-line-max`, all from the finished N3F runs.

```bash
bash docker/stage2_n3f_locate.sh check                 # a few minutes, no GPU
bash docker/stage2_n3f_locate.sh train                 # pilot: seed 1, 175 fits, then the report
SEEDS=1,2,3 bash docker/stage2_n3f_locate.sh train     # only after a pilot PASS: 350 more fits
```

`train` resumes after an interruption and ends with the report. `report` rebuilds it. Results are in
`$B2R_HOME/semgraph-stage2-n3f/locate/7b-aliased-original-main/`: `report-seeds-*.md`, `.json`, `scores/*.npz`
(every held-out score) and `fits/`. `VERSIONS` limits the versions, but a report needs `judge` and `wrong`.

## Decision, fixed before the runs

Scoring is MANDO-HGT's: argmax, Buggy-F1 of the best two of five folds, with the all-five mean beside it.

* **Pilot (seed 1):** continue if `judge` is above `n3` and above `wrong` on contracts and loses at most 0.5
  Buggy-F1 points on lines against `n3`. This proves nothing by itself.
* **Final (seeds 1, 2, 3):** `judge` must beat both `n3` and `wrong` on contracts with a 95% interval above
  zero, at least five of seven categories up and every seed positive, under the same line condition.

DAppSCAN, LLMAV, AUC and the attention's hit rate are secondary and do not enter the decision.

## Evidence so far

CPU tests with a small stand-in network on 3,808 of the 3,818 B2R contract rows. It uses word features, no
HGT and no Qwen, so the numbers are not comparable with the real model. Buggy-F1, best two of five folds.

| Stand-in | Contracts | Lines |
|---|---:|---:|
| average of all nodes, separate line model | 78.1 | 90.7 |
| today's kind of readout (LogAvgExp of line scores) | 76.2 | 85.4 |
| attention, not taught where to look | 79.1 | not trained |
| Locate + Judge, taught the wrong function | 77.9 | 92.8 |
| Locate + Judge | 80.9 | 91.8 |
| Locate + Judge with the limited gradient | 81.3 | 91.9 |

The first, fourth and fifth rows average two seeds, the others one. Locate + Judge against today's kind of
readout: contracts +4.7 [1.9, 6.3], lines +6.4 [5.2, 7.5]. The gain of Judge over Locate alone
(+1.3 [-0.6, 3.0], one seed) is not established. The same folds informed the design, so B2R cannot confirm it
independently.
