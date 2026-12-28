# Seeds 2 and 3 of the attention network, and a lightly trained Qwen

## Why

The Locate-then-Judge pilot (seed 1) stopped: contracts 82.58 against 82.76 for today's N3. Its scores show:

* The version whose attention is not taught where to look was the best (83.97 contracts, 94.67 lines). It was one
  of five versions, picked after seeing the result, so it needs seeds that did not pick it.
* On DAppSCAN, finding the function is not the main limit. When a guilty function is already ranked first, 53 to 67%
  of the contracts are detected by the versions with Qwen. The decision whether it is really broken is weak
  (contract AUC about 66).
* New heads, averaging seeds and similarity to known functions gave no reliable gain. Exchanging the reader did:
  worst-function contracts score 79.3 with GraphCodeBERT and 82.5 with the frozen Qwen (three seeds).

Qwen has only been used frozen. It has never seen a B2R label. The pilot trains it lightly.

## What runs

| Step | Question | Cost |
|---|---|---|
| `confirm` | Do the attention network's results hold on seeds 2 and 3? | 70 fits |
| `gate` | Is a trained Qwen a better judge of functions than a classifier on its frozen vectors? | 5 short Qwen trainings |
| `pilot` | Does that help the network? Only after a passed gate | 10 more Qwen trainings, 70 fits, seed 1 |

```bash
bash docker/stage2_n3f_trained.sh check      # a few minutes, no GPU: references, labels, counts
bash docker/stage2_n3f_trained.sh bench      # a few minutes: times Qwen training and prints an estimate
bash docker/stage2_n3f_trained.sh run        # confirm, gate, and the pilot if the gate passes
```

Each step also runs alone. Everything resumes after an interruption; at most one Qwen training is repeated.
Nothing is downloaded: Qwen must be where the finished vector step found it (`HF_HOME`, or `N3F_MODEL_DIR` if
that was used). `peft` is not needed. The output is in
`$B2R_HOME/semgraph-stage2-n3f/trained/7b-aliased-original-main/`: `confirm.md`, `gate.md`, `pilot.md`, the same as
`.json`, every held-out score in `scores-*/`, the answers and the trained matrices in `answers/` and `readers/`.

## How Qwen is trained

* Same prompt and question as the frozen reader. The answer yes or no comes from the line labels: a function is guilty
  when a labelled line lies in it. A text labelled both ways in the training contracts gets the mean.
* Low-rank matrices (rank 16) on the query and value projections. Qwen's own weights stay fixed. Two passes, 16
  examples per step, learning rate 1e-4. These are ordinary values and are not tuned on B2R.
* All guilty functions, and twice as many safe ones: half from vulnerable contracts, half from clean ones, drawn
  anew for the second pass.
* One reader serves all seven bug types, because the B2R folds hold the same source files for every type. It sees the
  same function under several questions, so it also learns which type a bug is. That matters on DAppSCAN, where
  the clean contracts of one type contain bugs of another.

## No answer from a reader that has seen the contract

A trained reader's answers about its own training functions look too good. A network trained on them would trust them
too much on new contracts. So the answer about a contract in fold `j`, when fold `k` is the test fold, comes from a
reader trained without `j` and `k`. That takes 5 + 10 readers. A held-out source file is
left out for all seven bug types at once. For the same reason the network receives the reader's answer (one number) next to the frozen
vector, not the trained vector: vectors of different readers do not share their axes, the yes/no answer does.

Exact copies of a function can still occur in training and test contracts, and SolidiFI injects each type's bugs into
the same 50 base contracts. That is part of the file-level folds of MANDO-HGT and holds for every version. The gate also reports functions without such a copy.

## Versions of the pilot

Same attention network, folds, inputs and seed. Only the added number differs.

| Name | Added to a function's node |
|---|---|
| `attention` | nothing (finished) |
| `probe` | cross-fitted answer of a classifier on the frozen vectors: is it only the extra number? |
| `trained` | cross-fitted answer of the trained Qwen. **Primary** |

## Rules, fixed before the runs

MANDO-HGT scoring: argmax, Buggy-F1 of the best two of five folds.

* **confirm**, seeds 2 and 3 only: `attention` above the graph model and above today's readout on contracts in both seeds,
  at most 1 point below N3 on contracts and at most 0.5 below N3 on lines. Pass: it replaces today's two-step N3. The
  claim is "as good, in one network", not "better".
* **gate**: on DAppSCAN, the mean of the function AUC and the contract AUC is higher for the trained reader than for the
  classifier on the frozen vectors.
* **pilot**, seed 1: `trained` at least 1 point above `attention` and above `probe` on contracts, a higher DAppSCAN
  contract AUC than `attention`, and at most 0.5 below it on lines. Pass: run seeds 2 and 3. One seed proves nothing.

If the gate or the pilot stops, N3 stays with the frozen Qwen.
