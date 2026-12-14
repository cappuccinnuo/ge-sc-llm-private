**Recent changes to training and the proposed early stopping procedure (2026-10-07)**

> 2026-10-08 Codex update: section 11 documents labeling_v2. The initial statement about leaving HANDOVER.md unchanged applied to the earlier task; this task explicitly authorizes its update.


This separate document was added while leaving the original `HANDOVER.md` and `scripts/DFG/MANDO_LLM_DDG_Code_Design_Guide.md` intact. It distinguishes completed changes from recommendations awaiting implementation and supplements the earlier handover.

Dates use America/New_York time (EDT, UTC−04:00). Exact times come from file modification times (mtime) and session verification. They do not identify commit times, and later writes can overwrite mtime. At the time of this record, Git HEAD was `6c8d241b1829bbc4b55315568a6d71f70de2b7ab`. Recent changes were still uncommitted.

**1. Attribution and timing**

“The original repository” refers to the HEAD specified above. The local state immediately before this edit already included earlier changes to graph construction, labeling, logging, the CLI and other components. The entire `git diff` therefore cannot be attributed to the most recent work. In particular, `tools.py`, snippet splitting and the existing per-epoch logging framework predate this implementation.

| Event | EDT | UTC | Evidence |
| --- | --- | --- | --- |
| Parameter, scheduling and output changes in `graph_classifier.py`, `node_classifier.py`, `train_contractlevel.sh` and `train_linelevel.sh` | 2026-10-07 09:38:57 | 2026-10-07 13:38:57 | Current file mtime, which cannot reconstruct individual historical edits |
| Configuration changes in `classifier_cli.py` | 2026-10-07 09:39:07 | 2026-10-07 13:39:07 | Current file mtime |
| Gradient correction for contract pooling | 2026-10-07 22:59:07 | 2026-10-08 02:59:07 | `model_hgt.py` and the pre-fix snapshot |
| Brief CPU/CUDA validation | 2026-10-07 23:02:04 | 2026-10-08 03:02:04 | Temporary `validation.json` |
| Completion of the user's post-fix training run on the graph with narrowed source-line mappings | 2026-10-07 23:07:34 | 2026-10-08 03:07:34 | New log mtime |

**2. Locations of changes to parameters, learning rates and output**

Line numbers refer to the file contents at the time of this record.

| Location | Current behavior or change in this iteration | Difference from the original repository and limits of attribution |
| --- | --- | --- |
| `sco_models/classifier_cli.py:160` | Contract classification now exposes `--patience` with a default of 7. The default runtime configuration no longer overrides this argument | At HEAD the contract runtime used patience 10 and had no corresponding contract CLI argument |
| `sco_models/classifier_cli.py:28` | The default node lr configuration is 0.0002 | The HEAD configuration specified 0.0005, but the earlier node Adam optimizer already hard-coded 0.0002. One cannot conclude that previous training actually began at 0.0005 |
| `graph_classifier.py:176,184–187` | Adam uses `args['lr']`. OneCycle uses `epochs * len(train_dataloader)` total steps. Defaults are 0.0005 → 0.01 → 0.0005 | The Adam literal at HEAD is 0.00005. The previous handover already records an earlier change to 0.0005. HEAD cannot represent the state immediately before this edit |
| `graph_classifier.py:37–41,203` | Record the LR for the current update. Advance `scheduler.step()` after `optimizer.step()`. Pass the scheduler to the training function | At HEAD the scheduler update was commented out. Default OneCycle initialization sets the LR to 0.01/25=0.0004. Changing Adam's lr alone may have no effect |
| `node_classifier.py:271–274` | Adam uses `args['lr']`. OneCycle defaults to 0.0002 → 0.005 → 0.0002 | The node scheduler already advanced. This change sets explicit bounds. The previous default endpoint was close to 2e-8 |
| `node_classifier.py:307–309,321,335–341` | Read `used_lr` before the update and record and display the LR actually used | Prevents reporting the next step's LR after scheduler advancement |
| `graph_classifier.py:189–191,207–212` and `node_classifier.py:276–278` | Report patience, delta and LR policy. Include LR in per-epoch logs | Extends the existing logging functionality |
| `scripts/train_contractlevel.sh:21` and `scripts/train_linelevel.sh:22` | Use `python -u` to reduce Python buffering when redirecting output | The scripts are local untracked files. HEAD lacks complete earlier scripts for comparison. `train_node.sh` was outside this update |

The current default settings are as follows.

| Setting | Contract level | Node/line level |
| --- | --- | --- |
| Folds | 5 | 10 |
| Maximum epochs | 50 | 50 |
| Patience / delta | 7 / 0.001 | 7 / 0.001 |
| Initial / peak / final LR | 0.0005 / 0.01 / 0.0005 | 0.0002 / 0.005 / 0.0002 |

The node settings `patience=7` and `delta=0.001` already existed at HEAD. Contract-level delta is currently 0.001 and was 0.005 at HEAD. Without a commit for each edit, this record can establish the difference from upstream and the current value but cannot attribute the change to one particular edit.

The paper specifies the LR range in §5.3 and `patience=7` and `delta=0.001` in §5.4. It leaves the complete OneCycle curve, `div_factor` and `final_div_factor` unspecified. Retaining OneCycle and setting `final_div_factor=1` is an implementation choice for the endpoints. It cannot establish exact reproduction of the authors' schedule. See the [MANDO-LLM paper](https://daoyuan14.github.io/papers/TOSEM25_MANDO-LLM.pdf).

**3. Gradient correction affecting only two executable lines**

The change is in `HGTVulGraphClassifier.forward()` in `sco_models/model_hgt.py`, currently lines 604–609. The original statements remain in comments, with the changes marked `GRADIENT FIX`.

~~~python
# GRADIENT FIX: keep the pooled tensor connected to the HGT layers.
# Original: batched_graph_embedded.append(hiddens[node_list].mean(0).tolist())
batched_graph_embedded.append(hiddens[node_list].mean(0))
# GRADIENT FIX: stack preserves autograd; rebuilding a tensor detaches it.
# Original: batched_graph_embedded = torch.tensor(batched_graph_embedded).to(self.device)
batched_graph_embedded = torch.stack(batched_graph_embedded, dim=0)
~~~

Previously, `.tolist()` converted the HGT outputs to Python numbers. Rebuilding a tensor from them prevented gradients from the classification loss from reaching the input projection and HGT layers. Keeping the tensors and stacking them restores gradient flow while preserving mean-pooling values and batch order.

This correction left the HGT layer algorithm, graphs, tokenizer, labels, learning rate, early stopping and saving logic intact. The analogous conversion in the auxiliary `_forward()` remains. The scope covered only the public `forward()` used for current contract training. Similar code elsewhere in the repository was outside this fix.

Line-level training uses `HGTVulNodeClassifier`. At `model_hgt.py:420–432`, each node's `hiddens` go directly into the classifier without contract pooling. The two models are initialized and trained separately and share no weights. Consequently, standalone `train_linelevel.sh` runs are unaffected by this patch. If `cascade_detect.py` uses a new contract checkpoint, a change in first-stage filtering may indirectly affect which vulnerable lines appear in the final output.

To roll back, restore only the executable statements in the two `Original` comments above and remove the corresponding new `append(mean(...))` and `torch.stack(...)` calls. Keep all other modified files intact.

**4. Validation and temporary evidence**

The short validation used the mando environment with PyTorch 1.8.1+cu111. Its inputs came from `simple_dao.sol` and `0x12345678979f29ebc99e00bdc5693ddea564ca80.sol` in the local graph, totaling 144 nodes and 193 edges. The checks passed on both CPU and CUDA.

| Check | Result |
| --- | --- |
| Logits and pooled vectors with identical weights in eval mode | Exact elementwise agreement before and after the fix |
| Parameter tensors with gradients before the fix, projection/HGT1/HGT2/classification head | 0 / 0 / 0 / 2 |
| Parameter tensors with finite, nonzero gradients after the fix | 20 / 80 / 84 / 2 |
| Optimizer updates | Parameters changed in every module. Two consecutive training-mode updates passed |
| Scope of changes | AST comparison found changes only in the contract `forward` method. `git diff --check` passed. Other pre-existing tracked changes matched the pre-fix snapshot |

Evidence in `/tmp/mando_contract_gradient_fix/` includes `validation.json`, `two_contracts.gpickle`, `model_hgt.py.before` and `other_changes.before.diff`. Because `/tmp` may be cleared, this document preserves the key findings.

Source SHA-256 digests for `sco_models/model_hgt.py` follow.

- Before the fix, `9986fb348d440edf954f7e068015bc793c5aa7e11b5a429459ddeb70aed2ee92`
- After the fix, `4e6ff0710b345ffddb555810fadb74225dcf396f90b3cdf928f4f0afc3a12947`

**5. Runs completed by the user and their results**

The contract comparison used the locally generated `experiments/ge-sc-data/source_code/reentrancy/tokenizer_ids_narrow.gpickle`. The authors' downloaded `upstream_contractlevel_tok.gpickle` was excluded. Here `narrow` denotes the version with narrowed source-line mappings.

| Run | Buggy-F1 (%) | Macro-F1 (%) | Log |
| --- | ---: | ---: | --- |
| Before the gradient fix, with current LR/patience settings already applied | 94.3810 | 94.3810 | `outputs/contractlevel_narrow_paper_lr_v1.log:363–364` |
| After the gradient fix | 93.2635 | 92.8690 | `outputs/contractlevel_narrow_gradfix_v1.log:200–201` |
| Earlier independent line-level run, for context only | 99.1508 | 99.0507 | `outputs/linelevel_narrow_paper_lr_v1.log:426–427` |

The two contract F1 scores declined by 1.1175 and 1.5120 percentage points, respectively. However, the two 5-fold runs used different fold memberships. For example, only 3 of the 29 validation contracts in fold 0 were shared between runs. The comparison therefore falls short of a controlled fixed-split ablation.

Before the correction, all folds completed 50 epochs. Afterward the stopping indices were [16,15,19,13,14], numbered from 0, corresponding to [17,16,20,14,15] epochs of training. Training loss rapidly approached 0 and validation loss subsequently rose, suggesting overfitting. Validation Buggy-F1 for fold 1 reached 96.30% before falling to 92.86% when the model was saved at stopping. At this stage, the best weights were still not restored. A single drop in F1 cannot establish a defect in the gradient patch.

The historical command follows. Reusing the same tag overwrites some artifacts associated with that tag.

~~~bash
cd /home/zhao/SmartContract/ge-sc-llm
conda activate mando
mkdir -p outputs
set -o pipefail

bash scripts/train_contractlevel.sh \
  experiments/ge-sc-data/source_code/reentrancy/tokenizer_ids_narrow.gpickle \
  inside_token narrow_gradfix_v1 \
  --verbose_epochs \
  2>&1 | tee outputs/contractlevel_narrow_gradfix_v1.log
~~~

The model directory is `models/contractlevel/narrow_gradfix_v1/` and the TensorBoard directory is `logs/contractlevel_narrow_gradfix_v1/`. Each fold overwrites the shared `reentrancy_hgt.pth`. It therefore does not identify the best model across all folds. Separate checkpoints also include the stopping epoch and fold in their names.

| File | SHA-256 |
| --- | --- |
| tokenizer_ids_narrow.gpickle | 10f2d63278f34c31553129289365b4ffb57b03639198a1f217fc7a5b05055312 |
| graph_labels.json | 14e212893b6ebc060e2ff9deea78dbf546c12a6aea73aaf78224c9c33b4e5ffe |
| contractlevel_narrow_paper_lr_v1.log | 03685e60d6a175a46284ba3ea68dcc4834ceda5a4420cced886ca3f477e80f0e |
| contractlevel_narrow_gradfix_v1.log | 0a8a234406375673296cfbaa4689fdc0ecbf78d3ff6aa60c6c0da424396bfa86 |

**6. Outstanding issues at this stage**

| Issue | Code or evidence | Implication |
| --- | --- | --- |
| No best-weight snapshot upon improvement | `tools.py:36–52` only updates counters. `graph_classifier.py:235–239` saves only at stopping | Recording the best loss does not ensure that the model from that epoch was saved |
| Node validation reuses stale logits | `node_classifier.py:303–312` | Validation after a parameter update uses pre-update training-mode logits. The metrics and saved weights correspond to different states |
| Default folds are unfixed | Neither `graph_classifier.py:123` nor `node_classifier.py:130` specifies `random_state`. The node list also uses `list(set(...))` | `--seed 1` controls only some PyTorch randomness and cannot guarantee identical folds |
| The same held-out fold determines early stopping and final scores | Current training workflow | Final testing lacks full independence |
| Templates and code are still duplicated | Existing line-level log records cross-fold `(code,label)` overlap of 9319/12036, or 77.4% | Early stopping and the gradient correction cannot eliminate memorization caused by duplicate data |

Verify any earlier handover claims that the torch seed fixes KFold against the current code and actual fold memberships. The earlier document was left intact in this iteration. Adding the present record changes none of the implementations above.

**7. What the literature supports**

| Study | Documented training and evaluation design | Unspecified details and limits of inference |
| --- | --- | --- |
| MANDO-LLM, TOSEM | §5.4 specifies patience=7, delta=0.001, 5 folds at contract level and 10 folds for fine-grained detection | The full implementation of saving on improvement and restoring the best checkpoint at the end is unspecified |
| Clear, ICSE 2024 | §4.4 specifies 100 epochs in the contrastive stage and 20 for detection fine-tuning, explicitly reporting the final epoch and averaging over 5 repetitions | Averages across 5 repetitions differ from 5-fold evaluation. Publication at a leading conference does not imply universal use of the best validation weights |
| iAudit, ICSE 2025 | §III-D reports 2268/567/709 training, validation and test examples. Section VI mentions early stopping | Patience, delta, the monitored metric and details of best-weight restoration are unspecified |

Sources include [MANDO-LLM](https://daoyuan14.github.io/papers/TOSEM25_MANDO-LLM.pdf), [Clear §4.4](https://arxiv.org/html/2404.17839v1#S4.SS4), [Clear's official classification training loop](https://github.com/chenpp1881/Clear/blob/main/train.py#L373-L431) and [iAudit](https://daoyuan14.github.io/papers/ICSE25_iAudit.pdf). Clear and iAudit provide references in smart contract research without necessarily sharing an HGT architecture. Clear computes metrics on the supplied test data each epoch, but the inspected loop uses them for neither early stopping nor selection of the best model. Logging metrics alone does not imply that they guide model selection.

**8. Recommended early stopping procedure awaiting implementation**

Initially retain patience=7, min_delta=0.001, the maximum of 50 epochs and the current LR policy. Correct validation, saving and restoration semantics without changing these values at the same time.

| Item | Recommended design |
| --- | --- |
| Monitored metric | Minimize mean cross-entropy `val_loss` on the inner validation set. Record Buggy-F1 and Macro-F1 alongside it |
| Validation timing | Run a fresh forward pass with `model.eval()` and `torch.no_grad()` after the epoch's updates. Explicitly call `model.train()` for the next epoch |
| Node validation | Compute loss using the inner validation node mask. Never reuse training logits or supply labels as input features |
| Saving the best checkpoint | Save the parameters corresponding to every strictly lower finite `val_loss` |
| Early stopping | Maintain an independent reference for substantial improvement. Reset the counter only for a decrease greater than 0.001. Otherwise increment it and stop after 7 consecutive checks without such an improvement |
| End of training | Whether training stops early or completes all 50 epochs, load the best checkpoint before evaluation |
| File management | Maintain separate `best.pt`, `last.pt`, configuration, metrics and split manifests for each run and fold |
| Exceptional values | Establish the best value at the first finite validation result. Never overwrite it with NaN/Inf or include such failures in normal training summaries |

Separate states for saving and stopping are deliberate. A decrease smaller than 0.001 may establish a new minimum loss worth saving without warranting a longer run. Keep the actual minimum separate from the reference used to assess substantial improvement for patience.

The following pseudocode illustrates the proposed logic. It had yet to be integrated at this point.

~~~python
best_loss = float('inf')
patience_reference = float('inf')
bad_epochs = 0
for epoch in range(max_epochs):
    model.train()
    train_one_epoch(...)
    model.eval()
    with torch.no_grad():
        val_loss, val_metrics = validate_fresh_forward(...)
    require_finite(val_loss)
    if val_loss < best_loss:
        best_loss = val_loss
        save_best_checkpoint(...)
    if patience_reference - val_loss > min_delta:
        patience_reference = val_loss
        bad_epochs = 0
    else:
        bad_epochs += 1
    save_last_checkpoint(...)
    if bad_epochs >= patience:
        break
load_best_checkpoint(...)
model.eval()
with torch.no_grad():
    evaluate_held_out_test(...)
~~~

When caching the best parameters in memory, use `deepcopy(model.state_dict())` or copy each tensor individually. A shallow reference can mutate during training. If the last checkpoint is intended to support resumption, store the optimizer, scheduler, early stopping state, epoch and random states. Inference alone requires no optimizer restoration.

The lowest validation loss does not guarantee the highest F1. Monitoring loss follows the MANDO description more closely and reduces sensitivity to abrupt changes in small-sample F1. A separate experiment selecting by F1 should prespecify that choice and use only the inner validation set. Avoid choosing whichever criterion yields more favorable final test results after evaluation.

**9. Suggested order of implementation and comparisons (pending)**

1. Freeze the data manifest, actual fold assignments, ordering and sources of randomness before comparing the gradient correction alone with the gradient correction plus proper saving and restoration. The same outer fold must have exactly the same training and test samples in both comparisons.
2. First correct the post-update evaluation forward pass in node training. Otherwise the early stopping signal will continue to differ from the saved model state. Contract training already performs independent evaluation-mode validation, so the problem cannot be attributed to all entry points.
3. If a diagnostic experiment reuses the same held-out fold for early stopping and scoring, label it a reproduction or diagnostic protocol. For formal independent evaluation, retain 5 outer contract folds and 10 outer node folds, then reserve an inner validation subset within each outer training fold. For example, use a stratified holdout of 20% of contracts. This is a project recommendation beyond the paper's stated requirements. Select weights using inner validation and evaluate the outer test set only after selection.
4. Group each contract with its clone family. For node tasks, split by contract before expanding to masks. Recording a seed alone is insufficient. Fix NumPy and other random sources and retain the actual memberships. Check template duplication separately.
5. For each fold, record the best epoch, stopping epoch, best loss, loss at stopping, checkpoint path and both final F1 scores. Report means and dispersion across folds. Establish a new baseline for a revised evaluation protocol and avoid claims of identical conditions to the paper's tables.
6. Study the interaction between LR and early stopping separately at the end. The current OneCycle schedule raises the LR early, while the HGT now receiving gradients fits quickly and may stop before the LR declines. Future comparisons can investigate this effect. Avoid changing patience, LR, metrics and splitting simultaneously to pursue a higher F1 in this iteration.


**10. Update of 2026-10-08 — Minimal patch for early stopping and best-weight saving implemented**

This section updates the status after Sections 6, 8 and 9. Earlier references to outstanding changes, pending implementation and failure to restore the best weights remain as historical records from 2026-10-07. Both main training entry points now save on improvement and restore the best weights at the end. Node training now repeats validation after each update. The proposed inner validation set, fixed fold memberships and template deduplication remain outstanding. Sections 8 and 9 therefore describe a broader plan than the work completed so far.

Authorization covered only the changes necessary for early stopping and saving and restoring the best model. Original code was retained in comments for rollback. The earlier contract gradient correction remains in place. No graphs were regenerated. Labels, the tokenizer/LLM, HGT structure, learning rate and data splits were unchanged. No formal full-scale 5-fold or 10-fold experiments were run.

**10.1 Timing, baseline and file scope**

- The snapshot preceding this iteration was taken on 2026-10-08 at 06:00:49 UTC / 02:00:49 EDT (America/New_York).
- The post-edit mtime of `sco_models/tools.py` was 2026-10-08 06:03:12 UTC / 02:03:12 EDT.
- The post-edit mtime of `graph_classifier.py` and `node_classifier.py` was 2026-10-08 06:04:17 UTC / 02:04:17 EDT.
- Times come from the filesystem and this iteration's snapshot. No Git commit was created during the iteration. Git HEAD remained `6c8d241b1829bbc4b55315568a6d71f70de2b7ab`. Because the workspace already contained changes, the comparison baseline is the state immediately before this iteration. The full `git diff` includes prior work.
- The snapshot directory `/tmp/mando_early_stop_fix_20261008/` contains pre-edit copies of the three production files and this document, along with `before_manifest.json`. The contents of `/tmp` may be cleared.
- Only 3 production files changed. The update also added `tests/test_early_stopping.py` and appended this record. SHA-256 checks confirmed that all 2975 other tracked files were unchanged. Both `HANDOVER.md` and `scripts/DFG/MANDO_LLM_DDG_Code_Design_Guide.md` remained intact.
- All changes are marked with `EARLY STOP FIX` comments. The replaced logic is preserved in comments.

| File | Lines when this section was written | Change and purpose |
| --- | --- | --- |
| `sco_models/tools.py` | 36–70 | Preserve the previous `__call__` in comments, distinguish the absolute minimum loss from the reference for substantial improvement used by patience, and reject NaN/Inf |
| `sco_models/tools.py` | 72–90 | Update the documentation for saving while preserving the original `torch.save(model.state_dict(), path)` statement |
| `graph_classifier.py` | 10–11, 197–204, 212, 245–260 | Introduce JSON records and fold-specific directories. Save immediately at each new minimum loss. The early stopping branch only exits |
| `graph_classifier.py` | 288–320 | Save last separately at stopping, write `selection.json`, reload best for evaluation and write the best weights to the original inference path |
| `node_classifier.py` | 10–11, 296–329 | Manage files by fold. Call `model.train()` each epoch. After updating parameters, perform a fresh forward pass in eval mode with no_grad |
| `node_classifier.py` | 348–381, 395–438 | Save at each new minimum loss, save last separately at stopping and restore best before computing final F1 |
| `tests/test_early_stopping.py` | New file | 8 test methods covering early stopping boundaries, state independence and weight snapshot restoration |

**10.2 Separate criteria for saving and early stopping**

The monitored metric remains the cross-entropy `val_loss` of the current validation fold. Lower values are preferred. Neither Buggy-F1 nor Macro-F1 determines model selection. Both main entry points retain patience=7 and delta=0.001.

1. The first finite `val_loss` establishes the best value. Thereafter, save `best.pt` immediately whenever the loss falls strictly below the previous absolute minimum. This includes decreases smaller than 0.001.
2. Patience uses a separate reference for substantial improvement. Only a decrease strictly greater than 0.001 relative to that reference resets the counter and updates the reference. Otherwise increment the counter. Stop after 7 consecutive checks that fail to meet the criterion.
3. A tie with the minimum leaves best unchanged. A difference exactly equal to delta relative to the improvement reference does not reset the counter. This strict threshold is deliberate. The `else` clause of the earlier `score < best_score + delta` branch treated equality as improvement.
4. NaN/Inf raises `ValueError` before any change in early stopping state. Invalid values cannot overwrite best or enter summaries as normally completed training. Without a valid best epoch, avoid loading a stale checkpoint from an earlier run.
5. Whether training stops early or reaches the maximum epoch count, save the last weights, load best and then recompute the final fold metrics.

For example, when loss decreases from 0.5000 to 0.4995, `best.pt` is updated to reflect 0.4995. The substantial-improvement reference remains 0.5000 and the patience counter increments. A subsequent decrease to 0.4988 makes the cumulative decline from the reference greater than 0.001. Only then does the counter reset. The absolute optimum and the patience reference therefore require separate state.

The core implementation follows. The full previous code remains in comments in the source file.

~~~python
self.improved = val_loss < self.best_val_loss
if self.improved:
    self.best_val_loss = val_loss
score = -val_loss
if self.best_score is None or score > self.best_score + self.delta:
    self.best_score = score
    self.counter = 0
else:
    self.counter += 1
    if self.counter >= self.patience:
        self.early_stop = True
~~~

Both training entry points check `improved` after calling `early_stopping(val_loss)` and immediately save the current `state_dict`. This avoids holding a shallow in-memory reference that changes with training. The minimum loss need not coincide with the highest F1. The patch provides no guarantee of an increase in F1.

**10.3 Why node validation also required correction**

Before the change, a training forward pass produced logits. Backpropagation and `optimizer.step()` then updated the parameters, but validation still applied `val_mask` to the earlier logits. These logits came from training mode with the pre-update parameters. Selecting post-update weights on that basis would mismatch metrics and checkpoints.

After the change, the training step is retained and each epoch begins with an explicit `model.train()`. After `optimizer.step()` and `scheduler.step()`, the program switches to `model.eval()` and calls `model()` again within `torch.no_grad()`. It computes validation loss and F1 from the new `val_logits[val_mask]` and returns to training mode for the next epoch. Training metrics still use the original training forward pass under the same reporting convention.

~~~python
# Original lines retained as comments in node_classifier.py:
# val_loss = loss_fcn(logits[val_mask], targets[val_mask])
# val_acc, val_micro_f1, val_macro_f1, val_buggy_f1 = score(
#     targets[val_mask], logits[val_mask])

model.eval()
with torch.no_grad():
    val_logits = model().to(args['device'])
    val_loss = loss_fcn(val_logits[val_mask], targets[val_mask])
    val_acc, val_micro_f1, val_macro_f1, val_buggy_f1 = score(
        targets[val_mask], val_logits[val_mask])
~~~

The existing contract-level `validate()` already uses eval mode and no_grad and was left intact. The additional node-level validation forward pass may increase computation time. It ensures that the validation metrics correspond to the selected weights.

**10.4 Relationship of best.pt and last.pt to the original saving procedure**

| File | Current meaning | Used for the final reported fold F1? |
| --- | --- | --- |
| Per-fold `best.pt` | Weights at the absolute minimum finite `val_loss` during that fold's training | Yes, after reloading and re-evaluation |
| Per-fold `last.pt` | Weights at early stopping or completion of all epochs, saved before loading best | No, retained for checking the stopping state |
| Per-fold `selection.json` | Selection criterion, epochs, metrics, parameters and actual training/validation file lists | Metadata |
| Original `reentrancy_hgt.pth` | Preserves compatibility with existing inference commands. Each fold writes its best weights here. After completion it contains the final fold's best weights | Identical to best for the final fold |

Does `last.pt` reproduce the previous saving procedure? **Yes, in the specific sense that it preserves the weights at stopping.** Previously, the program generally saved a `.pth` with an epoch/fold suffix at stopping and wrote the ending weights to the common `.pth`. If all epochs ran, it saved the final epoch. There was no uniform `last.pt` name. This update explicitly names and retains those weights per fold and adds a separate `best.pt`. The files can be identical when the last epoch is also the best.

Both `best.pt` and `last.pt` still contain a bare `model.state_dict()` without a wrapper field named `model_state_dict`. Existing `load_state_dict(torch.load(...))` inference code remains compatible. **The last.pt file contains no optimizer, scheduler, random or early stopping state and cannot fully resume interrupted training.** To minimize changes, the program writes last only when a fold finishes normally. It does not save a complete resumption package every epoch. An abnormal interruption may therefore leave no last checkpoint from the current run.

The `selection.json` file records `fold`, `best_epoch`, `last_epoch`, `best_val_loss`, `last_val_loss`, both validation F1 scores at the best epoch, `patience`, `delta`, best/last paths, `checkpoint_format`, `config`, `train_files` and `val_files`. Epoch numbering starts at 0 as in the original logs. F1 fields use the 0–1 scale. The final Average line multiplies them by 100. Under snippet splitting, file lists cannot reconstruct exact node assignments. This update leaves the manifest format for that experimental mode unchanged.

The output directory is derived by removing the extension from `output_models` and appending `_foldN`. A sample layout follows.

~~~text
models/contractlevel/narrow_best_v1/
  reentrancy_hgt.pth
  reentrancy_hgt_fold0/
    best.pt
    last.pt
    selection.json
  ... reentrancy_hgt_fold4/

models/linelevel/narrow_best_v1/
  reentrancy_hgt.pth
  reentrancy_hgt_fold0/
    best.pt
    last.pt
    selection.json
  ... reentrancy_hgt_fold9/
~~~

Reusing a tag overwrites files at the same paths. Use distinct tags to retain separate experiments. The shared `.pth` represents neither a global optimum across folds nor an ensemble of all folds.

**10.5 Settings retained and outstanding issues**

- The defaults remain 5 contract folds, 10 node folds, at most 50 epochs, patience=7 and delta=0.001. Existing command-line options can override them.
- Contract LR remains 0.0005 → 0.01 → 0.0005 and node LR remains 0.0002 → 0.005 → 0.0002. The original OneCycle settings and advancement after each optimizer update are unchanged.
- The earlier `torch.stack` correction for contract gradients in `model_hgt.py` remains in place. This file was left untouched in the current iteration.
- Default `contract` splitting, KFold/StratifiedKFold and sources of randomness remain unchanged. Consequently, `--seed 1` still cannot ensure identical fold memberships across runs. The actual file lists are recorded in `selection.json`, but randomness across runs persists.
- The same held-out fold still determines early stopping and weight selection and supplies final F1. There is no inner validation set or independent outer test. This retains the existing reproduction protocol and precludes a claim of fully independent test evaluation.
- Data duplication, memorization of SolidiFI templates and differences between local and author graphs remain unresolved. These potential explanations for very high scores require separate examination.
- The contract `validate()` loss aggregation remains unchanged. This patch introduced no weighted average accounting for different batch sizes.
- The shared `sco_models.tools.EarlyStopping` utility now checks finite values and implements a strict delta threshold. Both changes also affect `experiments/token_baselines.py`, which calls it. That experiment file remains unchanged, so it cannot be assumed to save on improvement and restore best.
- The file `sco_models/train_sampling.py` uses a different implementation, `sco_models.utils.EarlyStopping`, outside this patch. This section covers the two main entry points, `graph_classifier.py` and `node_classifier.py`.

**10.6 Verification record**

The following checks ran in the existing mando environment with Python 3.7 and PyTorch 1.8.1+cu111.

1. All three production files passed syntax checks. The `git diff --check` command also passed.
2. Pytest reported **19 passed** across `tests/test_early_stopping.py`, `tests/test_classifier_cli.py`, `tests/test_model_imports.py` and `tests/test_graph_utils.py`. These comprised 8 new tests and 11 existing tests. Only existing dependency deprecation warnings appeared.
3. A small integration check with the actual HGT used graphs and token features from the local `tokenizer_ids_narrow.gpickle`. The contract subset contained 8 contracts, 66 nodes and 64 edges. The node subset contained 4 vulnerable contracts, 41 nodes and 41 edges. The renumbered subgraphs entered the actual `main()` training functions on CUDA.
4. Early stopping and completion of all epochs were tested separately for the contract and node models, giving 4 scenarios with 2 folds each. Forward passes and parameter updates remained real. Only the validation loss sequence used for early stopping was controlled within the test process. The early stopping case used [0.2, 0.3], patience=1, best_epoch=0 and last_epoch=1. The full-length case used [0.3, 0.2, 0.4, 0.5], patience=7, best_epoch=1 and last_epoch=3. Production parameters were unchanged.
5. Checks verified that each fold had separate best and last checkpoints with genuinely different weights, that the common alias matched the final fold's best checkpoint and that final F1 matched validation F1 at the best epoch. Additional node forward-pass records confirmed that training enabled gradients and validation disabled them. Validation saw updated parameters and the final forward pass used restored best-epoch parameters.
6. All scenarios passed. These checks establish control flow and correspondence between metrics and weights. **They do not constitute a formal F1 reproduction.** Scores on these small graphs cannot be reported as new experimental findings.
7. The integration data, logs, checkpoints and `integration_results.json` reside under `/tmp/mando_early_stop_fix_20261008/integration/`. During test harness debugging, class substitution caused a `super` conflict and failure to renumber a subgraph caused an out-of-bounds error. Corrections were confined to the harness and temporary subgraphs. The production implementation was unaffected.

**10.7 Verification of changes and rollback**

| File | SHA-256 before modification | SHA-256 after modification |
| --- | --- | --- |
| sco_models/tools.py | 78495917b14b973697b53b1e7cbafc477c8c61787a0704fba86e723dc2cef30e | 32e7568876ac3369084f73623288b62a7d09f7161c1ac2f5f7582ab710d6630d |
| graph_classifier.py | 04181a93fd8f904571c1a9a31845cee337b4bd08151e98ae94b3d3ab2e5153eb | c3de3263fac026ec575e52f394eda273ccecda439e1228f2058dcce3ebcfd8e6 |
| node_classifier.py | 2f89ff43dd430b047f720530254b25d5d2b70ed5157907a7480ef9ba0ddca61d | 726afff87024b052494317fe18a7294b76df799670398617638f20b8d5141a7e |

To roll back, use the `EARLY STOP FIX` markers to locate the old logic preserved in comments in all three files. Restore it together and remove the accompanying additions for output directories, metadata and train/eval switching. Disabling best-checkpoint saving while retaining subsequent loading would leave inconsistent behavior.

If these files have had no subsequent changes, restore their pre-iteration versions from the corresponding files in `/tmp/mando_early_stop_fix_20261008/`. First verify the SHA digests against the table to protect later work. Running `git restore` on whole files would also discard earlier training configuration, real-time logging and other changes. Preserve the preceding gradient correction in `model_hgt.py` when reverting this patch. Retain this document as a historical record even if the code is rolled back.

**10.8 WSL Ubuntu terminal commands**

Reuse the user's locally generated narrow graphs. The contract file `tokenizer_ids_narrow.gpickle` and line-level file `linelevel_narrow.gpickle` were both confirmed to exist. Contract labels still come from the default `graph_labels.json` in the same directory. These commands exclude the downloaded upstream graphs and reuse existing token encodings.

In a VS Code Bash terminal connected to WSL, perform the following setup once.

~~~bash
cd /home/zhao/SmartContract/ge-sc-llm
conda activate mando
mkdir -p outputs
set -o pipefail
~~~

Contract level, 5 folds

~~~bash
bash scripts/train_contractlevel.sh \
  experiments/ge-sc-data/source_code/reentrancy/tokenizer_ids_narrow.gpickle \
  inside_token narrow_best_v1 \
  --verbose_epochs \
  2>&1 | tee outputs/contractlevel_narrow_best_v1.log
~~~

Line level, 10 folds

~~~bash
bash scripts/train_linelevel.sh \
  experiments/ge-sc-data/source_code/reentrancy/linelevel_narrow.gpickle \
  inside_token narrow_best_v1 \
  --split_by contract \
  --verbose_epochs \
  2>&1 | tee outputs/linelevel_narrow_best_v1.log
~~~

Before execution, the two model directories and corresponding logs for `narrow_best_v1` were confirmed absent to avoid overwriting existing `narrow_gradfix_v1` / `narrow_paper_lr_v1` results. The scripts already use `python -u`. The `--verbose_epochs` option prints each epoch and `tee` also saves the log. Neither `BASE` nor `RUN_TAG` needs to be set in advance.

Expected output includes training and validation loss, both F1 scores, patience, LR and an indicator of a new minimum for each epoch. Each fold should also report `restore best epoch ... / last epoch ... saved to ...`. Both final Average F1 values are based on re-evaluation after loading each fold's best checkpoint. The stopping weights are no longer used directly.

Neither complete experiment was started automatically in this iteration. Subsequent comparisons must examine the actual fold memberships, best/last epochs and losses in `selection.json`. Since the split is still unfixed, differences in F1 from older logs cannot be attributed entirely to the early stopping patch.


**11. Standalone labeling tool and two training label variants (Codex, 2026-10-08)**

**11.1 Timing, attribution and authorized scope**

Modified by **Codex**. Implementation took place at approximately 04:47–05:06 EDT (08:47–09:06 UTC) on 2026-10-08. The graph generation manifest records 2026-10-08 08:55:08.853467 UTC. These timestamps describe the operations performed during this revision. The Git commit time is separate. The Git baseline remains `6c8d241`.

The user explicitly requested a new directory under `scripts` for the labeling implementation while leaving other code intact. Updates to this training change log and `HANDOVER.md` were also authorized. All new code, tests, generated graphs, audits and rollback snapshots reside in `scripts/labeling_v2/`. The existing training, model, graph construction and labeling scripts were left intact. The tool reuses `scripts/line_mapping.py` in read-only mode and records its hash.

The earlier additions of `scripts/build_labeled_graph.py` and `line_mapping.py` and the earlier changes to narrow graph construction predate this implementation by Codex. The new entry point operates alongside the existing one. The original graphs and entry points remain available.

**11.2 Problem and supporting evidence**

A previous node-level audit established a correspondence between 18312 nodes in the local narrow graph and the authors’ full CFG+CG graph after code normalization. The endpoints and multiplicities of all 19267 edges agreed when edge types were ignored. Control-flow edge types differed. A total of 410 labels differed, with 409 nodes positive locally and negative in the reference graph, and 1 showing the reverse. The net difference was 408 positive nodes.

The labels stored in the authors’ released graph could be reproduced node by node by intersecting the stored start and end values or single-line value with the set of vulnerable lines recovered from the graph. Ordinary records use `[[start,end]]`. Join and loop-end nodes may also use `[[line]]`. This describes the observed behavior of the released artifacts. The original generation program remains unavailable, and the paper does not explicitly prescribe this mapping rule.

The local implementation intersects original source-line spans with vulnerable lines from JSON and CSV. The older logic combined all categories within a file. In 68 of the 71 vulnerable files, the recoverable annotation sets matched the locally mapped sets. The exceptions were `buggy_18`, `buggy_20` and `0x627fa62...`. In the authors’ `buggy_18`, 41 records exceeded the 525 lines of preprocessed source. Exact compatibility with the authors’ artifacts must therefore be distinguished from verification against the current source. See `outputs/graph_alignment_review_20261008/`.

**11.3 New files and implementation details**

| File or location | Implementation | Relationship to the existing procedure |
| --- | --- | --- |
| `scripts/labeling_v2/label_rules.py:9` | Parse the authors’ string-encoded vulnerability records, validate line numbers and remove duplicates | No model generates the labels |
| `label_rules.py:44` | Accept `[[line]]` and `[[start,end]]` and use only the stored values | Preserve reference behavior without expanding endpoints into a continuous interval |
| `label_rules.py:68–115` | Match nodes by file, type, normalized code and AST or join-node anchor. Check edge endpoints, recover annotations and replay labels node by node. | Avoid guesses from global node IDs or filenames and dependence on node iteration order. Reject ambiguous or inconsistent matches. |
| `label_rules.py:121–187` | Check source correspondence and read SmartBugs JSON and SolidiFI CSV, retaining only reentrancy | Keep the entire CSV injection interval and add target-class filtering and provenance checks |
| `label_rules.py:189` | Replay the original source-line mapping and compare it node by node with the graph’s stored original line numbers | Preserve existing narrow node spans and halt on stale mappings |
| `scripts/labeling_v2/safe_graph.py` | Allow only audited NetworkX containers and numerical NumPy types, reject other global references and write protocol 4 output | Support Python 3.7 and avoid unrestricted pickle loading |
| `scripts/labeling_v2/build.py:34` | Compute invariant digests of all node attributes except `node_info_vulnerabilities`, along with edge attributes, tokens and graph attributes | Check that only node annotations change |
| `build.py:72` | Write a new full graph, the subgraph of 71 vulnerable contracts, byte-identical contract labels in the original order, a manifest and differences | Write all files to a new directory and preserve the order of the existing `graph_labels` |
| `build.py:170` | Provide a CLI, source hashes, construction in both modes, output path restrictions and protection against overwriting existing directories | Default to the current reentrancy corpus and leave the existing training entry point intact |
| `scripts/labeling_v2/test_labeling.py` | Run 12 regression checks | Validate labeling and safeguards without training a model |
| `scripts/labeling_v2/README.md` | Describe policy differences, scope, commands, verification and rollback | Supplement the original handover documentation |

The separate entry point isolates the new implementation as requested. No lines of the original scripts were commented out or replaced.

**11.4 Labeling policies and coordinate systems**

| Mode | Original annotations | Rule | Objective and limitations |
| --- | --- | --- | --- |
| `author_compat` | Vulnerability records embedded in the authors’ graph | Intersect the recovered vulnerability lines with the authors’ stored preprocessed endpoints or single-line values. Require exact agreement with the authors’ label for every node. | Match training labels exactly, retaining anomalies and other categories. These records do not establish corrected ground-truth vulnerability locations. |
| `source_range` | SmartBugs and SolidiFI records corresponding to verified source files | Retain only reentrancy, use the CSV interval `[loc,loc+length-1]` and intersect annotations with the original lines mapped from existing narrow nodes | Preserve evidence for source locations. A positive injected fragment does not establish manually verified exploitability for each line. |

The field `node_info_vulnerabilities.lines` uses the authors’ preprocessed coordinates in `author_compat` and original source coordinates in `source_range`. Both modes retain the existing local `node_source_code_lines` and `node_source_code_lines_original` values. Do not interpret reference-compatible records directly as original source line numbers. This revision aligns only the training target `y`. It leaves the implementation of line-span localization at inference unchanged.

The node features `code` and `token` and all 7 edge types still come from the local narrow graph. Consequently, `author_compat` differs from the complete reference graph. Restoring the 8 edge types, standardizing tokenizer input text and fixing the shared call-resolution defect fall outside the scope of this labeling revision.

During source verification, 4 SmartBugs files (`etherstore`, `reentrancy_bonus`, `reentrancy_cross_function` and `reentrancy_insecure`) differed only in the pragma version on the same line. The tool checked each line to confirm that all other content matched, line counts agreed and the differing lines were outside the annotations. It recorded both hashes and the affected lines. Other discrepancies cause immediate failure. All 40 SolidiFI files must be byte-identical. The exception establishes only that annotation positions did not shift. It cannot establish identical compilation semantics.

**11.5 Regenerated graphs and observed changes**

The output directory is `scripts/labeling_v2/artifacts/labels_v1/`.

| Version | Full graph, nodes / edges | Line-level graph, nodes / edges | Vulnerable nodes | Binary label changes relative to the local narrow graph |
| --- | --- | --- | --- | --- |
| Original local narrow graph | 18312 / 19267 | 12036 / 11710 | 6978 | — |
| `author_compat` | 18312 / 19267 | 12036 / 11710 | 6570 | 410 |
| `source_range` | 18312 / 19267 | 12036 / 11710 | 6976 | 2 |

In `author_compat`, 6979 complete vulnerability records changed, primarily because of line coordinates and record representation. Only 410 binary labels changed. Changes to metadata must be counted separately from label changes. Both changes in `source_range` removed positives belonging exclusively to `unchecked_low_level_calls`, reducing the number of out-of-class positives to 0. For compatibility, `author_compat` retains 1 such node and explicitly records it in the manifest.

Each mode writes `contractlevel.gpickle`, `linelevel.gpickle`, `graph_labels.json`, `annotations.json`, `label_changes.json` and `manifest.json`. The combined summary is `summary.json`. The list of 142 contracts, the subset of 71 vulnerable contracts, and the bytes and order of the contract-label JSON remain unchanged.

**Why the full graph is saved separately and contract training need not be repeated.** The node annotation metadata in the full graph has changed, so a separate file was generated as requested. Contract classification currently receives supervision from a separate `graph_labels.json`. The graph structure and tokens remain unchanged, leaving the effective contract-level training inputs intact. A difference in scores after retraining cannot be attributed to this node labeling change. Random fold assignment and other factors can still affect the result.

**11.6 Validation, failure handling and results**

- During construction of `author_compat`, all 18312 nodes had unique matches. Every label reproduced using endpoint values agreed with the corresponding reference label.
- The mapped endpoints and multiplicities of 19267 edges were verified. The output graphs retain the local edge-type schema.
- For both graph variants, digests of all non-label attributes matched the input. Each graph was reloaded and verified with the restricted reader after serialization.
- The actual `sco_models.graph_utils.get_node_label` function returned the intended binary value (0 or 1) for every one of the 12036 line-level nodes.
- Provenance was verified for 71 annotated source files. The 4 pragma differences were documented separately. The hashes of source inputs, original graphs, CSV and JSON records, and dependencies were rechecked after construction.
- All 12 `unittest` checks ultimately passed. They covered interior lines versus endpoints, the authors’ single-line format, cross-category filtering, string records, alignment under reordered nodes, rejection of ambiguity, reference-label consistency, stale mappings, the pragma exception, non-label attributes, protocol 4 round trips and rejection of unknown pickle types.
- The initial strict two-endpoint parser rejected the authors’ `[[line]]` records. Expanding the accepted format in response to the actual data resolved the failure. Strict byte matching initially rejected the 4 pragma differences. Line-by-line inspection supported the limited exception described above. Both failures occurred before any graph was written, leaving existing data intact.
- The first safety test expected the standard pickle exception class. The environment used a different exception class from `pickle5`, which caused the test harness to fail. Checking the actual reader’s exception class confirmed that invalid references were blocked. The reader’s restrictions remained unchanged.
- No new full HGT training was launched. Formal metrics require the user to run the training commands subsequently.

**11.7 Earlier results to keep separate from the new variants**

The following results were obtained with the current training program on the full combined graph downloaded from the authors and its subgraph of 71 vulnerable contracts.

| Existing log | Buggy-F1 | Macro-F1 |
| --- | --- | --- |
| `outputs/contractlevel_author_hcg_contract_v1.log` | 94.8089% | 95.0137% |
| `outputs/linelevel_author_hcg_line_v1.log` | 96.8931% | 97.0788% |

These earlier results belong to the authors’ original combined graph. The new `author_compat` variant combines local edges and tokens with the authors’ labels and requires separate reporting. The still earlier 96.8031% came from the standalone CFG input released by the authors. Table 5 of the paper reports 96.78% for reentrancy with CodeT5p. Proximity to that value cannot establish full agreement in experimental conditions.

**11.8 Commands for the execution environment**

The graphs have already been generated. Test the author-compatible policy first.

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm
mkdir -p outputs
set -o pipefail
bash scripts/train_linelevel.sh \
  scripts/labeling_v2/artifacts/labels_v1/author_compat/linelevel.gpickle \
  inside_token labels_author_compat_v1 \
  --split_by contract --verbose_epochs \
  2>&1 | tee outputs/linelevel_labels_author_compat_v1.log
~~~

Then test the source-range policy.

~~~bash
bash scripts/train_linelevel.sh \
  scripts/labeling_v2/artifacts/labels_v1/source_range/linelevel.gpickle \
  inside_token labels_source_range_v1 \
  --split_by contract --verbose_epochs \
  2>&1 | tee outputs/linelevel_labels_source_range_v1.log
~~~

Run the two commands sequentially. The current training parameters, gradient correction and best/last checkpoint procedures remain in effect. Random variation in fold assignments across runs remains unresolved. Strict quantification of the effect of labeling requires a subsequent controlled comparison with identical fold assignments.

To regenerate and validate the graphs, run the following commands.

~~~bash
python -B scripts/labeling_v2/build.py --mode both \
  --output scripts/labeling_v2/artifacts/labels_v2
python -B -m unittest discover -s scripts/labeling_v2 -p test_labeling.py -v
~~~

**11.9 Integrity checks and rollback**

The file `history/before.json` records pre-revision hashes for 112 existing code and documentation files. All 110 existing code files must remain unchanged. Only this training document and `HANDOVER.md` were authorized for updates. See `scripts/labeling_v2/history/verification.json` for the digests of new files and the final verification record. Original document snapshots are in `history/*.md.before`.

The following SHA-256 digests were recorded when the new core files were first completed.

| File | SHA-256 |
| --- | --- |
| build.py | 5b87fbd7d9892b0c79879fe7ae319722f0f1453334ec9ac160eee6426386a7bf |
| label_rules.py | cc71bf24f74f1474eed6d8ff39154014d516f9a8ee07ee2b02946b3b0dc54f47 |
| safe_graph.py | e3c9be6e505c52b5dd4f12293b4bdcd58c4af5241479d2be73f07a2c09e4e7c0 |
| test_labeling.py | 1f3bc199bfc559fd6899146b33f8a0a1274697143ec0021536799dfb24967158 |

To roll back, point training to the original `linelevel_narrow.gpickle`. The original contract input is `tokenizer_ids_narrow.gpickle`. This requires no changes to training or graph construction code and no `git restore`. Retain this section, the audit records and the existing models for comparison.


**12. Phase I of the intraprocedural forward DDG (Codex, 2026-10-12)**

**12.1 Timing, attribution and authorization**

Modified by **Codex**. Dates follow America/New_York time. Acceptance digests were verified at 02:03 EDT / 06:03 UTC on 2026-10-12. This timestamp records verification and differs in purpose from the Git commit timestamp. The user explicitly authorized implementation of Phases 1–10 and updates to this training document and `HANDOVER.md`.

All new DDG core modules, tests, analyses, examples and audits reside under `scripts/DFG/`. The only change to existing production code was one branch in `reflect_graph` in `sco_models/graph_utils.py`. The tokenizer, HGT core, classification tasks, gradient fix, early stopping, learning rate, splits and saving mechanism remain unchanged.

Pre-existing changes in the workspace must be excluded when attributing work to this iteration. See [IMPLEMENTATION_NOTES.md](../scripts/DFG/IMPLEMENTATION_NOTES.md) for the full implementation record and [README.md](../scripts/DFG/README.md) for entry points.

**12.2 Relationship to the previous analysis**

On 2026-10-11, Codex added only `DDG_INTEGRATION_ANALYSIS_2026-10-11.md` and `audit/review_manifest_2026-10-11.json`. The algorithm and training were unchanged. That review demonstrated in memory that the existing CFG could connect a `return` to a following statement. It also checked alignment between the authors' and local nodes for two categories and examined HGT reflection behavior. These were analytical checks preceding DDG implementation.

The user's latest requirements took precedence. The implementation covers only intraprocedural definition–use analysis and adds only `DATA_DEF_USE`. It introduces no variable nodes and defers REV. The full ablation runner, per-fold alignment of shared parameters, REV and the cascade for arbitrary source inputs in the preceding report remain outside the completed work. The earlier HANDOVER recommendations to use `Test_code` and require mapping support in the first release are historical. Explicit authorization for the present iteration determined its scope.

**12.3 Files, logic and tests by phase**

The table gives cumulative test counts at the end of each phase. Subsequent corrections are recorded separately. The final suite had 140 passing tests.

| Phase | New files under `scripts/DFG` | Changes, rationale and core logic | Tests and limitations |
| --- | --- | --- | --- |
| 1 | `__init__.py`, `models.py`, `tests/test_models.py` | Immutable source, symbol and event identities and internal CFG structures. No model variable nodes | 2 passed. Data structures alone do not implement language semantics |
| 2 | `frontend.py`, `symbol_table.py`, `tests/test_frontend.py`, `tests/test_symbols.py` | Raw and compatibility ASTs, UTF-8 spans, version-specific scoping and unique declaration IDs | 26 passed. Complex types, ambiguous versions and same-name references in modern initializers trigger fallback |
| 3 | `access_extractor.py`, `tests/test_access.py` | USE precedes DEF within events. Supports assignment, compound assignment, increment, `delete` and tuples. Even an unknown RHS kills the assigned scalar's previous definition | 46 passed. Uncertain side effects trigger fallback. Storage is kept distinct from local variables |
| 4 | `semantic_cfg.py`, `reaching_definitions.py` and two tests | Independent control flow, static defID, GEN/KILL, worklist convergence and extraction of facts after convergence. Unreachable blocks are excluded | 70 passed. Modifiers, assembly and `try` trigger fallback. Existing HCG defects were left unchanged |
| 5 | `ddg_builder.py`, `tests/test_ddg_builder.py` | Aggregate direct facts, deduplicate identical relations with identical endpoints and retain evidence for multiple symbols | 79 passed. No closure. Self-loop facts are retained without emitting edges |
| 6 | `projection.py`, `tests/test_projection.py` | Verify unique matches by file, AST ID, type, code and coordinates. Avoid nearest-line guesses for missing nodes | 88 passed. Missing nodes, including some `emit` statements, reduce coverage |
| 7 | `pipeline.py`, `graph_audit.py`, `tests/test_pipeline.py`, initial `test_model_integration.py` | Add edges to a deep copy and check invariants. Preserve `DATA_DEF_USE` direction in the original `reflect_graph` | 102 passed, including existing graph utilities. Only `inside_token` has been validated |
| 8 | `model_validation.py` and extended model tests | Forward and backward passes for node and contract models, DDG gradients, updates, schema and input digests and reloading | 115 passed, including 20 integration tests. The original trainer does not invoke the new validator automatically |
| 9 | `configuration.py`, `cli.py`, `tests/test_configuration.py` | `use_ddg` defaults to `false`. Derive E0/E1 from the same original graph. Require a new directory, prevent overwrites, record input digests and read outputs back | 121 passed. No token generation or label changes. Retain and report samples with missing sources |
| 10 | `demo.py`, `tests/fixtures/minimal.sol`, `tests/test_end_to_end.py` | Original generator, actual cached tokenizer, existing `encode_ids`, DDG and one update and reload for each model | 121 DDG tests + 19 original tests = 140 passed. No formal K-fold or F1 results |

Test logs are in `scripts/DFG/audit/phase*.log`. Other records include `README.md`, `IMPLEMENTATION_NOTES.md`, this section, the appended HANDOVER entry, digests before and after execution and rollback snapshots. The two original DFG proposals were unchanged during implementation.

**12.4 Sole integration point in the original production code**

In `sco_models/graph_utils.py`, `reflect_graph` originally began at line 426. The new branch sits inside the `for metapath, value` loop before the original reflection conditional.

~~~python
# DDG FORWARD FIX (Codex, 2026-10-12): only the new relation is directed.
# Original behavior below reflected every relation, including DDG.
# Removing this branch restores the original behavior; no base edge changes.
if metapath[1] == "DATA_DEF_USE":
    symmetrical_data[metapath] = value
    continue
~~~

All remaining reflection branches have been retained unchanged. The existing code and explanatory comments preserve the original behavior without duplicating the full function. The snapshot is in `scripts/DFG/audit/graph_utils_before_2026-10-12.py.txt`.

The existing `generate_hetero_graph_data` automatically constructs meta-relations by `(src.node_type, edge_type, dst.node_type)` and required no changes. Both HGT models instantiate new relation parameters directly from the augmented graph without changes to `HGTLayer`. Additional edge types increase the number of canonical relations and parameters, precluding a claim of identical model parameter counts.

**12.5 Review findings and targeted corrections**

1. The front end initially omitted string contents when comparing leaf nodes. It now compares complete literal tokens. A new test requires rejection when preprocessing changes a string. Multiple pragmas currently trigger fallback so that `experimental` cannot conceal conflicting versions.
2. Pytest interpreted the test helper named `setup` as a lifecycle function, causing 18 setup errors on the first run. Renaming only the test helper resolved the issue without changing the algorithm.
3. Comments are filtered first to preserve the semantics of bare `return`, `throw` and `for` conditions. The actual AST of ordinary `revert` arguments can include `parenthesized_expression` in addition to `revert_arguments`. Extraction was corrected accordingly.
4. Potential shadowing of a terminating built-in by a same-name user function, import or inheritance triggers conservative fallback to avoid misclassifying subsequent code as unreachable.
5. The original HCG contains a separate `i++` node for the update in a `for` loop. Mapping it to the entire loop header was incorrect. Acceptance testing was paused and the issue documented. The correction uses the update's own span and adds a real-graph oracle test. The corrected suite reached 103 passing tests. A `for` initializer without an independent node still maps to the loop header. This is a projection granularity limitation.
6. The contract model accepts node features without storing a `node_feature` attribute. The new validator initially assumed that this attribute existed, causing two test failures. Only the external check was changed to compare the actual `inp` with tokens. No model attribute was added. All 20 model integration tests ultimately passed.
7. HGT already handled isolated types through a zero-message branch. This iteration verified that behavior. The original implementation retains credit for the fix.

**12.6 Invariants and empirical checks**

- The input graph remains unchanged. The augmented graph is checked field by field for node order, IDs, types, `code`, token bytes, shape and dtype, vulnerability annotations, source fields, file assignments and the types, endpoints, keys and multiplicities of existing edges.
- DDG decisions are independent of vulnerability labels. Shuffling those labels leaves dependency edges unchanged. The projector's `label` is an AST identifier string distinct from `node_info_vulnerabilities`.
- Unsupported functions remain in the output HCG without unverified data edges. Certain storage expressions may read known local indices. This does not imply support for dependencies on storage contents.
- Both same-type and cross-type `DATA_DEF_USE` edges in DGL preserve the input direction exactly. No reverse edges with the same name or REV relations are generated automatically.
- With identical seeds, the frozen previous and new reflection functions yielded E0 models with bitwise-identical weights and evaluation logits.
- The audit covers current source SHA digests and consistency between actual code and anchors. Because the original graphs generally lack generation-time source SHA digests, the exact historical provenance of the authors' source cannot be fully reconstructed.

Real single-file audit (`audit/real_projection_probe.json`)

| Category | Matching nodes in the authors' and local graphs | Supported functions | Facts / projected facts | Added edges |
| --- | --- | --- | --- | --- |
| Reentrancy `buggy_18.sol` | 383 ordinary + 41 synthetic | 45/69 | 96/86 | 74 |
| Access control `buggy_18.sol` | 273 ordinary + 11 synthetic | 60/67 | 156/146 | 114 |

The added edges matched across versions after alignment by original source span. In each category, 10 unprojected facts corresponded to 5 `emit` statements with no original HCG nodes. Support and projection rates apply only to the current analysis scope. They do not establish completeness of data dependencies across the Solidity program.

Minimal example using the actual tokenizer (`artifacts/minimal_20261012_v1/result.json`)

| Item | Result |
| --- | --- |
| Tokenizer | Locally cached `Salesforce/codet5p-770m` without a full LLM forward pass |
| Features | Original `encode_ids`, `float32[512]` |
| Original → augmented graph | 11 nodes / 12 edges → 11 nodes / 19 edges |
| Added relation | 7 `DATA_DEF_USE` edges, no REV |
| Node / contract output | `[11,2]` / `[1,2]` |
| DDG `relation_msg` gradient L1 norm | 3.91129184 / 5.12457860 |
| Update and reload | Both models passed. Reloaded logits were bitwise identical |

The uniformly clean labels in the example serve only to check interfaces. The example does not evaluate vulnerability annotations. Neither its loss nor its predictions support claims about detection performance. Occasional jumps in the host clock caused anomalous pytest durations, so logged times were excluded from performance comparisons.

**12.7 Terminal commands and artifacts**

~~~bash
cd /home/zhao/SmartContract/ge-sc-llm
conda activate mando
export TREE_SITTER_LIB_DIR="$PWD/build/linux-x86_64"

PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/tests \
  tests/test_graph_utils.py tests/test_model_imports.py \
  tests/test_classifier_cli.py tests/test_early_stopping.py

python -B -m scripts.DFG.demo \
  --output scripts/DFG/artifacts/minimal_manual_v1
~~~

The output directory must be new. Choose a different name on subsequent runs. The minimal example performs a single update without formal fold training.

The following entry point adds edges to an existing narrow graph. The complete corpus was not processed automatically in this iteration.

~~~bash
python -B -m scripts.DFG.cli \
  --graph experiments/ge-sc-data/source_code/reentrancy/tokenizer_ids_narrow.gpickle \
  --source_dir experiments/ge-sc-data/source_code/reentrancy/source_files \
  --output scripts/DFG/artifacts/reentrancy_narrow_forward_v1 \
  --use_ddg
~~~

For the control, supply the same original graph with `--no_ddg` and a new output directory. For the line-level task, use the original subgraph of vulnerable files as input. The existing training script accepts the new `hcg.gpickle`. The original pipeline continues to supply the label JSON. See the DFG README for detailed arguments and examples of integration with formal training.

**12.8 Outstanding issues and rollback**

- No tests remain in a failed state for this iteration. Outstanding features include complete storage, mapping and reference dependencies, interprocedural summaries, modifier execution, complex side effects, complete projection of implicit returns and a cascade for arbitrary source code.
- Formal K-fold training and F1 comparisons were not performed. The next complete E0/E1 experiment must fix labels, graphs, tokens, folds, seeds and checkpoint selection, and align shared parameter initialization during model construction for each fold. A common seed alone is insufficient.
- The new checkpoint validator runs separately. The original trainer does not invoke it automatically. Formal experiments must bind checkpoints to contract label and fold digests in addition to the graph.
- Preserving node labels cannot establish ground-truth correctness. The benefit of DDG augmentation and possible effects of template memorization remain empirical questions.
- The simplest rollback uses the original graph or `--no_ddg`. Equivalence of existing relation behavior has been verified. Do not load weights for augmented graph relations into the original graph model.
- To undo the original integration, verify the digests and remove only the `DDG FORWARD FIX` branch. Avoid restoring the entire file with `git restore` and overwriting historical work.

| File | SHA256 before implementation | SHA256 after implementation |
| --- | --- | --- |
| `sco_models/graph_utils.py` | 1bdedc8f72ae3e1abd7cfa26cd5c5c071f590ea3456af225064e13ad850bcc48 | 5da9afc69f4528b63e4acf9595588b20b06d15cf3d508a49d56f10e33116015d |

The complete manifests are `scripts/DFG/audit/implementation_before_2026-10-12.json` and `implementation_after_2026-10-12.json`. The same audit directory contains pre-edit snapshots of both documents. This section was appended with earlier records intact.


**13. Implementation and preliminary acceptance of the primary paper_kfold protocol (Codex, 2026-10-12)**


Modified by Codex. Recorded at 2026-10-12T12:56:45.050158+00:00. This implementation was based on the actual source code, README and readable JSON records. Pre-existing changes in the workspace are excluded from this revision.

**13.1 Scope and verification of earlier records**

The new primary protocol is `paper_kfold / ddg-paper-kfold-v1`. The earlier `ddg-nested-paired-v1` remains available separately through `nested_strict`, preserving its implementation, strict support policy and results. All new execution logic, tests and experimental artifacts reside in `scripts/DFG/experiments/`. The original DDG, HGT, tokenizer and training scripts were left intact. Documentation changes were limited to additional material in the README, training change log and handover.

The original `REPORT_2026-10-12.md` is valid UTF-8, with 6458 bytes containing 2602 literal ASCII question marks and 0 Chinese characters. Changing the decoding cannot recover the Chinese text. The original file was retained, and a byte-for-byte backup and encoding evidence are in `audit/paper_kfold_v1/`. The original SHA-256 digest is
`ff20d660b7d38e67c4ecfc75befa6c9bdc7ce19f0322a41012b8594efca4fd0c`.
The present report was written from source code and JSON records without attempting a speculative reconstruction of the damaged text.

**13.2 Minimal set of changes and implementation**

| New file | Key interfaces and rationale |
|---|---|
| `paper_protocol.py` | `convert_document` and `validate_document` convert frozen splits exactly. The protocol has a separate version and digest. The `initialize_pair` wrapper retains the previous semantic initialization algorithm and random sampling. |
| `paper_runtime.py` | `Supervision` combines full-graph forward passes with mask-based or file-based supervision. `validate_registration` checks model and HGT layer dictionaries, parameter banks, DGL IDs and endpoints. `graph_schema_and_support` distinguishes registration from the presence of training instances. `gradient_audit` records DDG gradients by category. |
| `paper_checkpoint.py` | Introduces `ddg-paper-cv-checkpoint-v1`, reuses `model_validation` and verifies the protocol, schema, inputs and state digests before saving or restoring. |
| `paper_run.py` | Orchestrates single-level cross-validation using the existing model, configuration sources, StopMonitor, cross-entropy, Adam and OneCycleLR. Saves best and last checkpoints and CV predictions. |
| `run_experiment.py` | Defaults to `paper_kfold`. The `nested_strict` option calls the existing `run_pair.run` directly, preserving its blocking conditions. |
| `audit_paper.py` | Checks all folds without training and cross-checks schema registration in actual instances of the original HGT against structural statistics. |
| `summarize_paper.py` | Exports CV-specific JSON and CSV. Rejects mixed nested/outer scores and refuses to silently omit incomplete folds. |
| `tests/test_paper_protocol.py` | Tests conversion, versions, digests, protocol directories and initialization versions. |
| `tests/test_paper_runtime.py` | Tests rare types and relations, erroneous dictionaries, masks, native forward passes and gradients, and cross-file connections. |
| `tests/test_paper_run.py` | Tests actual training of a small HGT, validation-only DDG relations, best and last checkpoints, input binding, prediction identity and regression of the alternative execution path. |
| `tests/test_paper_reporting.py` | Tests primary result roles, output names and rejection of mixed protocols. |

All existing experimental Python files were retained. The primary protocol description was added at the top of the README, preserving the historical nested-protocol text in full. The training change log and HANDOVER received append-only updates, with byte-level backups taken first.

**13.3 Actual behavior of the primary protocol**

1. The contract task retains file-level StratifiedKFold with 5 folds. The node task uses file-level KFold with 10 folds. Both retain the previous ordering and seed 1.
2. The new training set equals the union of the former `inner_train` and `inner_val`. The new validation set equals the former `outer_test`. The new JSON embeds the entire previous manifest and its digest. Recomputing a digest cannot bypass the exact conversion check. There is no resampling, seed selection or omission of folds.
3. Backpropagation uses only training supervision. Following each epoch’s update, a fresh forward pass with `eval` and `no_grad` computes validation loss. The settings remain `patience=7` and `delta=0.001`. Any strictly lower loss updates the best checkpoint. The patience counter uses a separate minimum improvement threshold. The last checkpoint is saved at termination.
4. The same validation set scores both best and last checkpoints. Results are therefore termed **CV validation**. They do not estimate independent outer-test performance or outer-fold generalization under nested cross-validation.
5. Each node-model call uses the original `model()` to perform a forward pass on the complete fixed node-task graph and then selects rows with training and validation masks. The contract model calls the original `model(files)`, which still performs its internal forward pass over the complete fixed contract-task graph. Only the specified file batch receives supervision. All Dataset A training files in this experiment fit into a single batch.
6. E0 registers its schema from the full E0 task graph, and E1 from the full E1 task graph. Common initial parameters are aligned by node type name and canonical relation. E0 receives no empty DDG relations. Distinct types or relations neither merge nor borrow parameters. E1 does not use trained E0 weights for initialization.
7. The initialization algorithm is versioned separately as `semantic-paired-native-xavier-v1`. It calls the original `paired_initialize`, preserving random draws and the native Xavier scale for the full parameter bank. Its version is distinct from the experimental protocol version.
8. Full schema registration does not imply training instances for every relation. Registered types or relations occurring only in validation can participate in prediction and are listed in the support audit. Missing registrations, misaligned dictionaries, mismatched parameter banks and inconsistencies in graph endpoints, features, labels or checkpoint bindings still raise errors.
9. Cross-file connections raise errors directly. No connections or samples are removed to pass the audit. Training and scoring create no parameters. Semantic CFG/DDG analysis, label construction and tokenization were neither repeated nor modified.
10. A supervised gradient of 0 is permitted when DDG support is 0. A zero gradient despite nonzero support is explicitly recorded for diagnosis. One zero observation cannot establish disconnected gradient flow. A disconnected HGT, disconnected parameter banks for supported relations or incorrect dictionaries still raise errors. In the contract task, Adam weight decay can change parameters without supervisory support. Such changes alone cannot demonstrate supervision of a relation.

The primary protocol retains the earlier corrections to gradient flow, evaluation and best-checkpoint handling. Its name reflects the requested return to single-level K-fold validation, full-graph forward passes and selection and scoring on the same validation set. **It neither recovers the authors’ unpublished fold assignments nor guarantees agreement with every detail of their historical training procedure.**

**13.4 Data, schema and splits**

Both vulnerability categories use prepared graphs with the authors’ labels. No local narrow labels were included. The node-task graph contains the vulnerable files selected by graph-level labels from the same original graph. Existing prepared graphs were reused without rebuilding.

| Data / task | Files | Nodes | Original E0 edges | Forward DDG edges added in E1 | Vulnerable nodes |
|---|---:|---:|---:|---:|---:|
| Reentrancy / contract | 142 | 18312 | 19267 | 3363 | 6570 |
| Reentrancy / node | 71 | 12036 | 11710 | 1711 | 6570 |
| Access control / contract | 114 | 13432 | 15538 | 3765 | 2977 |
| Access control / node | 57 | 7710 | 8840 | 2632 | 2977 |

These edge counts refer to the prepared HCGs. The original model’s reflection of base relations is preserved. The new DDG adds no reverse relations. All tasks have 16 node types. The table lists the canonical relations actually registered by each model.

| Task | E0 | E1 | Training/validation files in fold 0 |
|---|---:|---:|---:|
| Reentrancy / contract | 165 | 179 | 113/29 |
| Reentrancy / node | 146 | 158 | 63/8 |
| Access control / contract | 163 | 179 | 91/23 |
| Access control / node | 153 | 168 | 51/6 |

The fixed features are verified Salesforce/codet5p-770m tokenizer IDs in `inside_token` mode, with dtype and shape `float32[512]`. The original stored code, including the authors’ DOT serialization, remains intact. This revision required neither the full LLM nor re-encoding.

**13.5 Tests and structural audit**

The tests at each stage preceded progression to the next.

| Stage | Verification | Result |
|---|---|---|
| Splits and initialization | New protocol and earlier protocol tests | 24 passed |
| Full-graph execution | New and existing runtime tests | 36 passed, 4 dependency deprecation warnings |
| Training and checkpointing | New run tests and existing run_pair and checkpoint tests | 18 passed, 4 dependency deprecation warnings |
| Full experiment suite | `experiments/tests` | 95 passed, 4 warnings |
| Full DDG suite | `scripts/DFG/tests` | 170 passed, 28 warnings |
| Full original project suite | `tests` (the same four current test files) | 25 passed, 7 warnings |
| Structural audit of primary folds | Two categories × (5+10) folds, paired E0/E1 | 30/30 passed, 0 blocked |

The stage tests overlap, so the rows cannot be summed. The final three regression suites yielded **290 passed, 0 failed and 0 skipped**, including 42 new experiment tests. Existing warnings concern DGL/TensorBoard use of distutils and NetworkX deprecation of `read_gpickle`. Dependencies were left unchanged. Synthetic graph tests do not validate Solidity compilation.

Actual commands and full logs are in `audit/paper_kfold_v1/test_results.json`, `experiments.log`, `ddg.log` and `project.log`. The commands below used the mando environment.

~~~bash
python -B -m pytest scripts/DFG/experiments/tests -q
python -B -m pytest scripts/DFG/tests -q
python -B -m pytest tests -q
~~~

Of the 30 folds, **21 contained types or relations registered on the full graph but absent from training**. All were retained. Every E1 fold contained training DDG edges. Beyond NetworkX statistics, the audit instantiated the original HGT for each full task graph, verified the registered schema and `model_validation` input digests, then computed support for each fold. Full training over all 30 folds was not performed.

**13.6 Short checks on fold 0 for four tasks**

The checks ran on CPU with 2 threads, fixed seed 1, hidden dimension 128, 2 layers, 8 heads, normalization and dropout 0.2. Each E0/E1 variant ran for 3 epochs with a 50-step OneCycle schedule. The schedule was not compressed to 3 steps.

- Node task — Adam with `initial_lr=0.0002`, `max_lr=0.005`, `div_factor=25` and `weight_decay=0`.
- Contract task — Adam with `initial_lr=0.0005`, `max_lr=0.01`, `div_factor=20` and `weight_decay=5e-6`.
- Both tasks used `final_div_factor=1`, `cycle_momentum=True` and unweighted cross-entropy.

| Task (fold 0, CV validation) | E0 Buggy-F1 / Macro-F1 | E1 Buggy-F1 / Macro-F1 |
|---|---:|---:|
| Reentrancy / contract | 84.6154 / 86.0577 | 84.6154 / 86.0577 |
| Reentrancy / node | 78.3767 / 72.0414 | 78.3767 / 72.0414 |
| Access control / contract | 85.7143 / 86.8571 | 85.7143 / 86.8571 |
| Access control / node | 77.5385 / 75.4965 | 77.1822 / 74.9714 |


Metrics are percentages. Node results measure **HCG node F1**. They do not measure F1 on unique lines deduplicated by file and original source line. In all 8 short runs, the best and last checkpoints coincided at epoch 3 (JSON epoch=2) and yielded identical metrics. Validation loss decreased throughout all three epochs in each run, so this agreement arose from the loss trajectory. The code did not force best to equal last. In the reentrancy contract task, the second epoch had higher Buggy-F1 but the third had lower loss. The prespecified loss rule therefore selected the third epoch.

Each model’s best and last checkpoints were each reloaded twice, yielding bitwise identical evaluation logits. Metrics recomputed from exported predictions matched the result JSON exactly. Parameter identities never changed. The table shows the L1 norms of first-epoch DDG message gradients and changes in message parameters over three epochs for the four E1 models.

| task | first DDG gradient L1 | DDG weight update L1 |
|---|---:|---:|
| Reentrancy / contract | 0.537885 | 93.426578 |
| Reentrancy / node | 0.591061 | 36.625085 |
| Access control / contract | 0.532469 | 99.760648 |
| Access control / node | 1.684659 | 44.343665 |


Two relations in fold 0 of the access-control contract task appeared only in validation.
- `(expression_statement, DATA_DEF_USE, while)` had 0 training edges and 2 validation edges.
- `(new_variable, DATA_DEF_USE, while)` had 0 training edges and 2 validation edges.

Both had supervised message gradients of 0 and status `no_training_ddg_support`. The fold completed normally. This provides empirical evidence for distinguishing registration from training support.

The final discrete predictions of E0 and E1 agreed for the first three tasks despite differences in loss and probabilities. On access-control nodes, E1 produced 3 additional false positives in the short check, lowering Buggy-F1 by approximately 0.356 percentage points. **Three epochs cannot establish whether DDG is effective. These results cannot serve as final K-fold scores for comparison with the paper.**

**13.7 Input invariance, artifacts and commands**

Final digest verification showed that all 46 frozen core code files remained intact. Among 112 existing experiment files, only the README gained the primary protocol description. Earlier prepared graphs, tokens, labels, nested results, logs and weights remained intact. Digests matched for the original input graphs and label JSON files of both categories and for all 142+114 source files. See `audit/paper_kfold_v1/verification.json`.

The new artifacts are organized as follows.
- `artifacts/paper_kfold/20261012_v1/<cohort>/splits/` contains the converted manifests for both tasks.
- `artifacts/paper_kfold/20261012_v1/structure_audit/` contains structural and registration input audits for all 30 folds.
- `artifacts/paper_kfold/20261012_v1/<cohort>/smoke_<task>/` contains the configuration, fold manifests, schema support, shared initialization, best and last checkpoints, training history and predictions.
- `artifacts/paper_kfold/20261012_v1/smoke_summary/cv_validation_summary.csv` contains 16 rows of short-check results (4 tasks × E0/E1 × best/last).
- `audit/paper_kfold_v1/smoke_execution.json` records the actual commands, exit codes and elapsed times.

The primary protocol section of the README provides executable commands, including a complete command for reentrancy nodes that requires no prior BASE/RUN_TAG settings. For contracts, set `task=contract` and use `contract_folds.json`. For access control, change the cohort to `access_control_author`. Existing directories cannot be overwritten. Reruns require new output names. The older nested protocol runs only through explicit `protocol=nested_strict` or the existing `run_pair` command and may still be blocked by its original rules. Earlier results retain their original designation.

**13.8 Remaining limitations and work outside this revision**

- The 60 full fits, performance experiments on other folds, multiple seeds and new local narrow training were not run. Execution stopped after the prescribed structural audit and short checks.
- Under the primary protocol, the same validation set is used for early stopping, model selection and scoring. This introduces selection bias and precludes interpretation as an independent test estimate. The retained `nested_strict` protocol offers a separate approach to such estimation. Its blocking conditions were left intact.
- The full task graph schema is known before training. Parameters of relations absent from training receive no training supervision for those relations. Predictions may depend on initialization or regularization and do not establish that the relation has been learned.
- The original HGT mean aggregation across relations is preserved. Full schema registration and new relations can alter aggregation normalization, so differences between E0 and E1 cannot be attributed entirely to the data semantics carried by DDG. This revision added no random-edge or relation-count controls and left HGT intact.
- The historical provenance of the authors’ labels and source files remains unresolved. The released labels for both categories were frozen as supplied, without introducing narrow labels. File-level splitting also leaves SolidiFI template reuse possible.
- The scope remains a forward, intraprocedural DDG over scalar variables. There was no extension to state variables, mappings, interprocedural summaries, missing emit nodes or reverse relations. A complete Solidity DDG remains outside the implementation.
- No dependencies or compilers were downloaded or installed, and no new solc compilation checks were performed. Neither a resume-training CLI nor an extension to inference on arbitrary new source files was added.


## 14. 2026-10-12 — formal paper_kfold execution layer and complete validation of fold 0 (Codex)

**14.1 Authorization and versions**

Modified by Codex. The user requested freezing the DDG, HGT, tokenizer, labels and splits. Stage A would check resources, and stage B would run reentrancy contract fold 0.
Full execution required subsequent confirmation. This revision executed A and B and left C pending. The base HEAD and origin HEAD were both `70c9d44b183dd81910fb5a9bdc30f3f9424e16b2`.
Read-only verification involved no pull, merge, checkout or automatic commit. The primary protocol was `paper_kfold`. The `nested_strict` protocol was unchanged.
E0 combined the authors’ HCG and labels with locally verified 512-dimensional CodeT5p-770m tokenizer IDs and the existing HGT.
E1 added only forward `DATA_DEF_USE` edges. Neither local narrow labels nor full LLM weights were used.

**14.2 Files, changes and rationale**

All new code and tests reside in `scripts/DFG/experiments/`.

| File | Action | Implementation and rationale |
|---|---|---|
| `resource_probe.py` | Added | Checks CUDA and nvidia-smi, loads paired models and performs one full-graph training step for each. Failures are marked blocked without changing the device or model. |
| `formal_worker.py` | Added | Wraps the existing construction and fit routines to record parameter counts, GPU memory and elapsed monotonic time. Restores references in `finally` without changing computation. |
| `formal_checks.py` | Added | Replays learning rates and early stopping, verifies the binding of graphs, labels, supervision, schemas, initialization, configuration and checkpoints, recomputes metrics and differences, and aggregates completed tasks. |
| `formal.py` | Added | Fixes 30 paired folds, enforces stage prerequisites and per-task acceptance, checks exclusive locks and PID start times, retains failures, retries entire paired folds and reuses successes. |
| `tests/test_formal_checks.py` | Added | Checks histories and metrics, rejection of incomplete results and numerical aggregation. |
| `tests/test_formal_controller.py` | Added | Tests B/C prerequisites, task barriers, recovery, corrupted digests, concurrency, changes in code or data and the actual plan. |
| `tests/test_formal_end_to_end.py` | Added | Trains the original HGT end to end on small graphs for both tasks, verifies acceptance and checks rejection of corrupted checkpoints. |
| `tests/test_formal_telemetry.py` | Added | Tests restoration after wrapper exceptions, CPU statistics and prevention of silent fallback when CUDA is unavailable. |
| `README.md` | Appended | Provides executable commands, recovery conditions, output roles and limitations. |
| `FORMAL_EXPERIMENT_REPORT_2026-10-12.md` | Added | Gives the full analysis, resources, results and design of the next stage. |
| This document and `HANDOVER.md` | Appended | Provide detailed and abbreviated handover records while preserving earlier text and byte-level backups. |

The earlier `paper_run`, DDG algorithm, HGT, tokenizer, original training scripts, prepared graphs, features, labels,
fixed splits and earlier nested results remained unchanged. Digests of all 67 files recorded before this revision matched. See
`audit/formal_20261012_v1/final_verification.json`.

**14.3 Adjustments to the template**

Stage B counts toward the formal 5 folds. Stage C reuses it without rerunning to select a score. Recovery operates at fold granularity and does not resume epochs.
Successful folds are reused after digest verification. Failed attempts remain on record. Explicit `--retry-failed` reruns the entire pair with the same seed and configuration.
A live worker precludes duplicate startup. Corrupted successful results cannot trigger silent retraining. Changes to code or inputs require a new batch.
Stage C requires `--confirm-stage-c`. Primary results are called CV validation because the same validation set selects and scores the best checkpoint.
The original early stopping procedure here refers to the current frozen settings of patience 7 and delta 0.001, with the best checkpoint chosen by strictly minimum validation loss. The earlier upstream defect was not reintroduced.
GPU memory was measured during a full training step because weight size alone is insufficient. Per-sample error transitions were added for supplementary analysis.
Nested runs, narrow graphs and other label versions are excluded from the primary statistics.

**14.4 Tests and invariants**

First, 27 targeted checks passed. End-to-end training on small graphs then passed for both tasks. Additional tests covered process handling and the frozen plan.
The final count was 133 experiment tests + 170 DDG tests + 25 original project tests = **328 passed, 0 failed and 0 skipped**.
The respective suites recorded 4/28/7 existing deprecation warnings. DDG pytest displayed a negative duration. An external monotonic clock measured approximately 3.4 seconds.
The original log was retained. Formal training used `perf_counter`. No dependencies were installed or upgraded, and no new solc run was performed.
Test commands, logs and byte-level backups of earlier documentation are in `audit/formal_20261012_v1/`.

**14.5 Observed stage A and B results**

All four task probes passed on an RTX 3050 Laptop GPU with 4 GiB. Formal E1 peaks were 2.58 GiB allocated and 2.78 GiB reserved.
One device-wide sample showed only 59 MiB free. Subsequent memory contention could still cause failure. The graph was not reduced.
Reentrancy contract fold 0 used 113 training and 29 validation files (15 positive), seed 1, a 50-epoch cap and an initial learning rate of 0.0005 with a maximum of 0.01.
Both E0 and E1 stopped at epoch 14 and selected epoch 7 as best (JSON indices 6/13 for best/last). Complete checkpoint and prediction checks passed.

| Fold 0 CV validation | E0 BF1/MF1 | E1 BF1/MF1 | E1−E0 in percentage points |
|---|---:|---:|---:|
| best | 84.6154/86.0577 | 84.6154/86.0577 | 0/0 |
| last | 92.8571/93.0952 | 88.8889/89.6057 | -3.9683/-3.4895 |

Precision was 100 throughout. Recall was 73.3333 for the best checkpoints, 86.6667 for the last E0 checkpoint and 80 for the last E1 checkpoint.
The last E1 checkpoint introduced a false negative on `simple_dao.sol`. The result was retained without changing the primary checkpoint retrospectively.
Parameter counts were 4526962 for E0 and 4641874 for E1. There were 2665 training DDG edges. The cumulative L1 norm of supervised gradients was 4.781603.
The L1 weight change of 1494.641465 may include weight decay. Elapsed times were 105.59/132.22 seconds, including validation, saving and reloading.
Reinvoking `stage-b` reused the results without a new attempt. A single fold produced approximately 318 MiB, implying a rough estimate of 9.3 GiB for 30 pairs of similar size.

**14.6 Artifacts, execution, rollback and limitations**

The new batch directory `artifacts/paper_kfold/formal_20261012_v1/` contains the plan, state and per-fold artifacts.
The files `audit/formal_20261012_v1/stage_b_summary.csv/json` describe a single fold and provide no full CV mean.
The new README section and report contain executable WSL commands that do not depend on BASE/RUN_TAG.
After user confirmation, stage C must be invoked explicitly. The order is reentrancy contracts, access-control contracts, reentrancy nodes and access-control nodes,
with 5/5/10/10 folds and acceptance of each task before proceeding. B completed 2 fits, leaving 58. This revision did not start them.
The original baseline and nested entry points remained intact. The earlier procedure remains available by omitting the formal entry point.
This revision yielded no full CV results and included no narrow or nested runs, multiple seeds, random edges, DDG scope extensions or complete 7-class evaluation.
The paper serves only as an external reference. Annotation history, template reuse, selection bias from reusing the same validation set, and changes to parameter counts and aggregation require separate interpretation.


## 15. 2026-10-12 — continuing stage C under the frozen protocol and computing results independently (modified by Codex)

**15.1 Authorization, history and current status**

The user explicitly authorized completion of the remaining 29 paired folds and 58 model fits under the primary `paper_kfold` protocol.
The DDG, HGT, tokenizer, graph labels, splits, initialization, learning rate, early stopping and best-checkpoint selection rules remained frozen.
The original Section 13 (primary protocol) and Section 14 (formal controller and stages A/B) remain intact. This section extends those records
without revising earlier results. When this passage was written, stage C was still running. Only the imported reentrancy contract fold 0 had passed all checks.
This passage therefore does not report completion of all training. Execution began on 2026-10-13 UTC, corresponding to 2026-10-12 in New York.

**15.2 Required migration of commit bindings while preserving training code byte for byte**

The current Git HEAD is `646e9b3495c0fe7f2c4a6e4b72d0bab64d6ee2fc`.
The earlier batch was bound to `70c9d44b183dd81910fb5a9bdc30f3f9424e16b2`.
The new commit merely recorded the preceding formal experiment code and records. All 39 runtime code digests and 68 frozen file digests were identical.
The existing `formal.validate_plan` correctly rejects the earlier batch because HEAD differs. This check remained intact. No earlier seal was modified and no Git rollback occurred.

As required by the original controller, the new directory `artifacts/paper_kfold/formal_20261012_v1_stage_c/` was created.
Only `base_git_head` and `created_utc` differ between the two plans. Every other field matches.
The entire earlier fold 0 job was copied, including initial weights, best and last checkpoints, logs and receipt. It passed `verify_receipt` and `verify_fold`.
The new state records `import_provenance` and retains the original command as history. Fold 0 was not retrained, and the old execution lock was excluded.
The original plan, state, receipt and weights were retained. Evidence is stored in `audit/stage_c_20261012_v1/migration.json`,
`before.json` and `preflight.json`. The new batch also retains `migration.json`. This migration adapted the binding of artifacts to versions while preserving the computational protocol.

**15.3 New read-only analysis files and rationale**

The existing per-task summaries in `formal` already include metric means and standard deviations but omit some requested information on error transitions,
per-metric increases, ties and decreases, GPU memory and complete attempt histories. The training modules were frozen, so new files were confined to
`scripts/DFG/experiments/audit/stage_c_20261012_v1/analysis/`.

| File | Action | Implementation and rationale |
|---|---|---|
| `report_stage_c.py` | Added | Reads JSON and CSV using only the standard library. Verifies plan seals, receipts and artifact digests. Independently recomputes prediction metrics and error transitions. Aggregates only completed tasks. |
| `test_report_stage_c.py` | Added | Implements 26 numerical and JSON fixture tests of statistics, protocol rejection, completeness checks, prevention of double-counting elapsed time and related behavior. |
| `README.md` | Added | Documents the actual CLI, result fields, statistical conventions and limitations. |
| `creation_code_hashes.json`, `final_verification.json` | New records | All 39 runtime code digests agreed before and after writing. |
| `tests_v2.log/json`, `reports/status_v1/` | New validation artifacts | Records 26 passes and a snapshot of actual incomplete tasks without computing partial fold means. |

Because top-level `experiments/*.py` and `DFG/*.py` files contribute to frozen digests, analysis scripts were placed outside those levels.
The reporting code does not participate in training. It imported no model, activated no GPU and changed neither `formal` nor HGT.
Means assign equal weight to folds. Standard deviations use `ddof=1`. The standard deviation of differences is computed directly from paired differences.
Increases, ties and decreases are counted separately per metric, using 1e-10 percentage points solely as a floating-point tie tolerance.
Best and last results are separate. Each fold/variant duration is counted once. GPU peaks refer to a process holding both models in memory.
Node metrics retain the `(file, original_graph_node_id)` unit. F1 over deduplicated source lines was not substituted.
Unrecoverable historical failure causes are recorded as `unknown` without speculation. Incomplete tasks are marked `pending` and receive no partial mean.

**15.4 Verification and execution rules**

The new analysis suite recorded 26 passed with 0 failures, skips or warnings. A separate read-only review confirmed agreement on the statistical conventions.
The preceding record of 328 passes remains historical. Those tests were not reported as rerun in this revision.
The earlier fold 0 underwent complete file digest and acceptance checks. The 39 code and 68 frozen file digests were unchanged.
For each new fold, the original `formal` controller continues to verify training, checkpoints, predictions, gradients and input bindings.
The task order starts with reentrancy contract folds 1–4 and access-control contract folds 0–4,
followed by reentrancy node folds 0–9 and access-control node folds 0–9.
All folds of a task must pass acceptance before the next task begins. E1 need not outperform E0.
Failures are retained. No unlimited retries, device changes, graph reductions or parameter adjustments are permitted. The last checkpoint cannot replace the primary result.

**15.5 Execution observations and pending verification**

At the time of this entry, the first new training job was still `reentrancy_author_contract_fold1/attempt_001`,
with no training failures or retries. E0 had stopped after 18 epochs and completed finalization. Fitting, evaluation and checkpoint operations took approximately 1118.08 seconds.
E1 was still training. Device-wide samples showed only about 80–107 MiB free. The GPU was fully utilized and also handling video encoding.
The cause of the long duration remained unresolved. Resource samples alone could not attribute it to DDG or a model defect.
The WSL system clock was observed to move backward. Some log modification times were later than the time of reading. File timestamps were therefore unsuitable for precise training time estimates.
The trainer’s `perf_counter` measurements take precedence. An observed pause alone does not establish failure or justify an automatic retry.
A time-limited, read-only diagnostic using the existing `strace` failed to obtain internal stacks because `ptrace` permission was denied.
No tools were installed and no system security settings were changed. The original result remains in `slow_step_diagnostic.json`.
Actual acceptance findings, integrity checks and statistics for the four tasks will be appended after completion or an execution error. Success cannot be recorded in advance.

**15.6 Current command and artifacts**

From the WSL project root in the mando environment, the existing entry point is
`python -u -B -m scripts.DFG.experiments.formal stage-c --run scripts/DFG/experiments/artifacts/paper_kfold/formal_20261012_v1_stage_c --confirm-stage-c`
This command was already running. Do not start another instance concurrently. The main log is `audit/stage_c_20261012_v1/stage_c_controller.log`.
Execution status is in `execution.json`. Live fold logs reside under `jobs/<task>_foldN/attempt_001.log` in the new batch.
After the tasks are complete, generate a separate report with `analysis/report_stage_c.py --run <new-batch> --output <new-report-directory>`.
Earlier successful folds are reused. Only explicitly retrying a failed fold creates a new attempt. No epoch-level restart is supported.
This revision excludes `nested_strict`, narrow graphs, multiple seeds and new model modules. Labels and the scope of DDG support remain unchanged.


**15.7 2026-10-13 — completion of all four tasks and final verification of bindings (modified by Codex)**

This entry records completion after the interim observations in §§15.1–15.6. The earlier entries remain intact.
The stage C controller exited with code 0 at 2026-10-13T04:10:27.137687+00:00,
corresponding to 2026-10-13 00:10:27 in New York. The controller measured 8490.0263 seconds (approximately 141.50 minutes) of elapsed monotonic time.
The subsequent `formal verify` exited with code 0 and confirmed acceptance of 30/30 paired folds. The independent final report listed 4 complete tasks and 0 pending.
The total comprised 30 paired folds and 60 model fits. Of these, 58 were newly executed and 2 were reused in full from E0/E1 in the original reentrancy contract fold 0.
Thus the 60 fits were not all repeated in this revision. Inspection found 60 `best.pt` and 60 `last.pt` files, totaling 120 checkpoints. Every job used `attempt_001`.
There were no failed fits, retries, seed changes, omitted folds or selective reporting of scores.

E0 used the authors’ released HCG and labels with locally verified 512-dimensional CodeT5p-770m tokenizer IDs in `inside_token` mode.
E1 added only forward `DATA_DEF_USE` edges to the same graph, retaining every original node, label, feature and CFG/CG edge.
No full LLM weights were loaded, no features were re-encoded and no data were rebuilt. The primary `paper_kfold` protocol retained single-level file-based K-fold validation,
with 5 folds for contracts and 10 for nodes. The same validation set selected and scored the best checkpoint. Results are termed CV validation.

The final integrity audit confirmed unchanged digests for 39 runtime code files and 68 frozen files. Only `base_git_head` and `created_utc` differed between the two plans.
The previous HEAD was `70c9d44b183dd81910fb5a9bdc30f3f9424e16b2`. The new HEAD was `646e9b3495c0fe7f2c4a6e4b72d0bab64d6ee2fc`.
The copied fold 0 was byte-identical to the original and passed both receipt verification and full fold acceptance. The provenance of reuse appears in the job’s
state `entry.import_provenance` and in `migration.json`. The final derived report has a null top-level `import_provenance`
because provenance resides at the job-entry level. This field indicates neither new training nor missing data. The migration record and job entry are authoritative.
The earlier plan, state, receipt and checkpoints were preserved. Binding checks were unchanged. No commits were reverted, and no changes were committed during training.

The final evidence is under `scripts/DFG/experiments/audit/stage_c_20261012_v1/`, including
`execution.json`, `final_verify.json/log`, `final_report_command.json`, `migration.json`,
`analysis/final_frozen_audit.json` and `analysis/reports/final_v1/`.

**15.8 Primary results for the best checkpoint selected by minimum validation loss**

All entries report the equally weighted mean across folds ± sample standard deviation (`ddof=1`). They are not confidence intervals. E0 and E1 are percentages.
E1−E0 is expressed in percentage points, with standard deviations computed directly from paired fold differences. Buggy-F1 measures positive-class F1. Macro-F1 averages the two classes.
Precision and recall refer to the positive class. Vulnerability categories and task granularities are reported separately.

| Task | Configuration | Buggy-F1 | Macro-F1 | Precision | Recall |
|---|---|---|---|---|---|
| Reentrancy / contract | E0 | 94.1593 ± 5.8347 | 94.3452 ± 5.2827 | 96.1667 ± 5.6396 | 93.2381 ± 11.5490 |
| Reentrancy / contract | E1 | 93.5157 ± 5.6802 | 93.6245 ± 5.1729 | 95.0000 ± 6.8465 | 93.2381 ± 11.5490 |
| Reentrancy / contract | E1-E0 | -0.6437 ± 1.4393 | -0.7207 ± 1.6115 | -1.1667 ± 2.6087 | 0.0000 ± 0.0000 |
| Access control / contract | E0 | 93.5590 ± 2.5626 | 93.8316 ± 2.3850 | 98.3333 ± 3.7268 | 89.3939 ± 4.2519 |
| Access control / contract | E1 | 93.5590 ± 2.5626 | 93.8316 ± 2.3850 | 98.3333 ± 3.7268 | 89.3939 ± 4.2519 |
| Access control / contract | E1-E0 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| Reentrancy / node | E0 | 96.0580 ± 10.1730 | 96.0088 ± 10.4832 | 94.6366 ± 14.7388 | 98.5817 ± 2.4230 |
| Reentrancy / node | E1 | 96.0740 ± 10.0411 | 96.0107 ± 10.2829 | 94.5650 ± 14.5568 | 98.6565 ± 2.3225 |
| Reentrancy / node | E1-E0 | 0.0161 ± 0.2242 | 0.0019 ± 0.2708 | -0.0716 ± 0.2070 | 0.0748 ± 0.3417 |
| Access control / node | E0 | 95.9723 ± 7.4499 | 96.8764 ± 5.5287 | 94.9924 ± 11.2942 | 97.4669 ± 3.0370 |
| Access control / node | E1 | 95.8130 ± 7.3344 | 96.7384 ± 5.4314 | 94.7985 ± 11.0848 | 97.3294 ± 3.1424 |
| Access control / node | E1-E0 | -0.1593 ± 0.3648 | -0.1380 ± 0.2997 | -0.1939 ± 0.5403 | -0.1375 ± 0.2921 |

Complete per-fold results for all four metrics, the best and last checkpoints and paired differences for every task are in `final_v1/REPORT.md` and `fold_metrics.csv`.
All low-scoring folds contribute to the means. Node metrics retain the unit `(file, original_graph_node_id)`.
They do not measure F1 over unique source lines deduplicated by file and source line.

**15.9 Supplementary last-checkpoint results, separate from primary scoring**

| Task | Configuration | Buggy-F1 | Macro-F1 | Precision | Recall |
|---|---|---|---|---|---|
| Reentrancy / contract | E0 | 90.8867 ± 4.0547 | 90.8508 ± 3.9624 | 90.4762 ± 6.1353 | 91.6190 ± 5.7597 |
| Reentrancy / contract | E1 | 88.9362 ± 4.8619 | 88.6855 ± 5.3119 | 88.4370 ± 8.8235 | 90.2857 ± 7.6532 |
| Reentrancy / contract | E1-E0 | -1.9505 ± 2.7469 | -2.1652 ± 3.2619 | -2.0392 ± 4.5598 | -1.3333 ± 2.9814 |
| Access control / contract | E0 | 85.9247 ± 6.4256 | 85.8996 ± 7.1171 | 88.1049 ± 9.1769 | 84.2424 ± 7.0132 |
| Access control / contract | E1 | 83.8095 ± 7.0569 | 83.2511 ± 8.3536 | 84.1538 ± 11.8372 | 84.2424 ± 7.0132 |
| Access control / contract | E1-E0 | -2.1152 ± 3.3175 | -2.6485 ± 3.9164 | -3.9510 ± 6.1408 | 0.0000 ± 0.0000 |
| Reentrancy / node | E0 | 97.1504 ± 6.8062 | 97.3135 ± 6.4413 | 95.6913 ± 11.0584 | 99.3395 ± 0.8549 |
| Reentrancy / node | E1 | 96.9007 ± 6.7299 | 97.0240 ± 6.3498 | 95.2852 ± 10.9595 | 99.2524 ± 0.7463 |
| Reentrancy / node | E1-E0 | -0.2497 ± 0.3073 | -0.2894 ± 0.3994 | -0.4061 ± 0.5984 | -0.0871 ± 0.4483 |
| Access control / node | E0 | 95.8010 ± 5.8196 | 96.6133 ± 4.3615 | 94.3202 ± 10.2951 | 97.9893 ± 1.7607 |
| Access control / node | E1 | 95.2313 ± 6.7664 | 96.1464 ± 5.1923 | 93.8639 ± 11.7561 | 97.5396 ± 1.9913 |
| Access control / node | E1-E0 | -0.5698 ± 1.4188 | -0.4669 ± 1.2381 | -0.4563 ± 1.5924 | -0.4497 ± 1.7886 |

The last checkpoint characterizes behavior at the stopping epoch only. A higher last-checkpoint F1 on an individual fold did not alter the minimum-validation-loss rule for best-checkpoint selection.
JSON epoch indices begin at 0. Add 1 for human-readable epoch numbers. For all 60 models, `best_epoch`, `last_epoch`, actual `epochs` and
`stop_reason` appear in `fit_telemetry.csv`. The original validator verified the epoch history, learning rates and settings of patience 7 and delta 0.001 by replay.

**15.10 Per-fold increases, ties and decreases, error transitions and difficult cases**

Each cell below reports the number of folds with an increase, a tie or a decrease for the corresponding metric, in that order. The floating-point tolerance for ties is only 1e-10 percentage points.

| Task | Checkpoint | Buggy-F1 up/tied/down | Macro-F1 up/tied/down | Precision up/tied/down | Recall up/tied/down |
|---|---|---|---|---|---|
| Reentrancy / contract | best | 0/4/1 | 0/4/1 | 0/4/1 | 0/5/0 |
| Reentrancy / contract | last | 0/3/2 | 0/3/2 | 0/4/1 | 0/4/1 |
| Access control / contract | best | 0/5/0 | 0/5/0 | 0/5/0 | 0/5/0 |
| Access control / contract | last | 0/3/2 | 0/3/2 | 0/3/2 | 0/5/0 |
| Reentrancy / node | best | 4/1/5 | 3/1/6 | 2/1/7 | 4/4/2 |
| Reentrancy / node | last | 2/2/6 | 2/2/6 | 2/2/6 | 2/4/4 |
| Access control / node | best | 3/3/4 | 3/3/4 | 3/3/4 | 0/8/2 |
| Access control / node | last | 2/1/7 | 2/1/7 | 3/2/5 | 1/5/4 |

Error transitions are summed over the actual validation samples in each fold. The contract task counts files and the node task counts HCG nodes. Absolute counts are not comparable across these tasks.

| Task | Checkpoint | Corrected FP | Corrected FN | New FP | New FN | Both correct | Both wrong |
|---|---|---|---|---|---|---|---|
| Reentrancy / contract | best | 0 | 0 | 1 | 0 | 133 | 8 |
| Reentrancy / contract | last | 0 | 0 | 2 | 1 | 126 | 13 |
| Access control / contract | best | 0 | 0 | 0 | 0 | 107 | 7 |
| Access control / contract | last | 0 | 0 | 3 | 0 | 95 | 16 |
| Reentrancy / node | best | 9 | 8 | 13 | 7 | 11588 | 411 |
| Reentrancy / node | last | 9 | 4 | 27 | 16 | 11709 | 271 |
| Access control / node | best | 4 | 0 | 9 | 4 | 7486 | 207 |
| Access control / node | last | 11 | 9 | 33 | 24 | 7422 | 211 |

The complete counts of `both_correct`, `both_wrong` and corrections by only one model appear in `report.json`.
See `error_transitions.csv` and `changed_predictions.csv` for individual file and node changes.
The best checkpoints of both access-control contract configurations yielded identical discrete predictions. This does not establish identical probabilities, losses or model parameters.
For reentrancy contracts, the best E1 checkpoint introduced 1 additional false positive. The additional false negative for `simple_dao.sol` at the last checkpoint was also retained.

Reentrancy node fold 8 contributed substantially to the standard deviation. Best E0/E1 Buggy-F1 was 67.1986/67.5579,
whereas most other folds scored near 99. Both variants selected epoch 5 and stopped at epoch 12 (JSON indices 4/11).
E0 had best loss 0.644100 and last loss 0.976942. Although the last F1 was higher at 77.9171,
saving epoch 5 according to minimum loss correctly implemented the frozen rule. The checkpoint selection was intentional.
In this fold, `buggy_18.sol` had 424 nodes and 35 positives under the authors’ labels. Both best checkpoints yielded 250 false positives and 2 false negatives.
These observations locate a concentration of errors. Low scores or large false-positive counts alone cannot establish annotation errors. There was no relabeling, file removal or rerun of this fold.
See the `fold8` and `per_file` details in `analysis/independent_reentrancy_node_review.json`.

Overall, the results showed no consistent benefit from the forward DDG. The mean gain for reentrancy nodes at the best checkpoint was only +0.0161 percentage points.
This metric rose in 4 folds, tied in 1 and fell in 5. The small positive mean cannot establish a consistent or statistically significant improvement.
Best-checkpoint performance declined slightly for reentrancy contracts and access-control nodes and remained unchanged for access-control contracts. Mean last-checkpoint performance declined in all four tasks.
These observations apply to the frozen configuration. No hyperparameters were adjusted and no DDG scope extension was made to improve the scores.

**15.11 DDG support, gradients, parameters and execution cost**

Each fit contributes its elapsed time once. Scoring both best and last checkpoints does not justify counting that time twice.
The times below include fitting, validation, checkpoint saving, reloading and scoring. GPU figures are PyTorch peaks for a process holding both models in memory.
They measure neither isolated E0/E1 memory use nor total device usage.

| Task | Configuration | Parameters | Total fit time (seconds) | Peak allocated (MiB) | Peak reserved (MiB) |
|---|---|---|---|---|---|
| Reentrancy / contract | E0 | 4526962 | 1446.37 | 2159.49 | 2348.00 |
| Reentrancy / contract | E1 | 4641874 | 2392.58 | 2749.57 | 2954.00 |
| Access control / contract | E0 | 4510546 | 308.80 | 1593.42 | 1686.00 |
| Access control / contract | E1 | 4641874 | 323.62 | 2130.55 | 2278.00 |
| Reentrancy / node | E0 | 4371010 | 879.60 | 1391.53 | 1512.00 |
| Reentrancy / node | E1 | 4469506 | 890.97 | 1825.83 | 1962.00 |
| Access control / node | E0 | 4428466 | 797.04 | 954.49 | 1038.00 |
| Access control / node | E1 | 4551586 | 805.59 | 1365.21 | 1486.00 |

The following table lists training DDG edge counts and cumulative message gradients for E1 by task. E0 has no DDG, so its corresponding value is 0.
The count of folds containing relations unseen in training covers all canonical relations registered on the full graph that lack training instances.
It does not indicate a fold with no training DDG support at all. Every E1 fold contained training DDG instances and exhibited supervised gradients.

| Task | Range of training DDG edges | Cumulative DDG gradient L1 norm | E0/E1 folds with relations unseen in training |
|---|---|---|---|
| Reentrancy / contract | 2592-2844 | 24.375570 | 2/3 |
| Access control / contract | 2848-3151 | 29.497752 | 5/5 |
| Reentrancy / node | 1366-1666 | 121.145579 | 6/6 |
| Access control / node | 2288-2438 | 239.132191 | 6/7 |

Registered relations appearing only in validation were retained. A supervised gradient of 0 is expected without training support and does not justify dropping the fold.
Gradient sums depend on actual epoch counts. Parameter changes can include weight decay. Nonzero parameter changes alone cannot establish supervision.
See `fit_telemetry.csv` and each fold’s `gradient_audit.json` for support counts, relations absent from training, cumulative gradients and parameter changes.

Aggregate fit time across all tasks includes the original duration of the earlier fold 0. It differs from the controller’s total elapsed time for the 58 newly executed fits.
Reentrancy contract fold 1 slowed substantially during a period of very limited free GPU memory and concurrent video encoding.
These resource observations do not establish causation. The task’s E1/E0 total time ratio cannot be interpreted as the computational overhead of DDG alone.
The WSL wall clock was observed to move backward. Fit durations therefore use `perf_counter` instead of log modification times.
There was no GPU out-of-memory failure, graph reduction, change to model settings or switch to CPU.

**15.12 Final acceptance, testing and failure records**

- All four tasks proceeded in the prescribed order, each following acceptance of its predecessor. The 30 receipts and all sealed artifact digests passed final review.
  The 120 best and last checkpoint files were intact. The original formal controller verified model reloading and prediction consistency, binding of inputs, schemas, splits and initialization,
  mask-based or file-based supervision, gradients, learning rates and early stopping history.
- The only new read-only analysis scripts remained `report_stage_c.py` and `test_report_stage_c.py`, located in
  `scripts/DFG/experiments/audit/stage_c_20261012_v1/analysis/`. The accompanying README and JSON, CSV and Markdown artifacts played no role in training.
  All 26 analysis regression tests passed, with 0 failures, 0 skips and 0 warnings. The prior record of 328 experiment, DDG and project tests was preserved
  as a historical result, separate from the tests run in this revision.
- Independent review records include `analysis/independent_contract_review.json`,
  `independent_reentrancy_node_review.json` and `independent_access_control_node_review.json`.
  These independently recompute predictions, the four metrics, paired means and standard deviations, counts of increases, ties and decreases, and file and node coverage.
  They use evidence from accepted checkpoints without further GPU loading or retraining.
- See `final_v1/attempts.csv` for all attempts and statuses. All 30 jobs used `attempt_001`,
  with no failed fits, automatic or manual retries, or inclusion of incomplete folds in the scores.
- The earlier plan was rejected before training because Git HEAD had changed. The binding check worked as intended. Explicit migration to a new batch resolved this issue,
  which was excluded from model training failures. A read-only diagnostic using the existing `strace` could not obtain a stack because the OS denied `ptrace` permission.
  Only the diagnostic failed. Training was unaffected. No tools were installed and no system security settings were changed.
- The documentation update appended only §§15.7–15.13 and the final completion entry in HANDOVER, preserving the original byte prefix.
  Codex made the changes. The pre- and post-append hashes, original byte lengths, prefix verification, Chinese text integrity checks,
  source file digests and section line numbers appear in `analysis/documentation_final_update.json`.

Verified row counts in the complete derived tables, excluding CSV headers, were 120 in `fold_metrics`, 96 in `metric_summary`, 60 in `fit_telemetry`, 60 in `error_transitions`, 194 in `changed_predictions` and 30 in `attempts`.

**15.13 Results, executable commands and scope limitations**

The full report directory is
`scripts/DFG/experiments/audit/stage_c_20261012_v1/analysis/reports/final_v1/`.

| File | Contents |
|---|---|
| `REPORT.md` | Per-fold best and last results, means and standard deviations, increases, ties and decreases, errors and resources for the four tasks |
| `report.json` | Complete numerical results, protocol and status summaries, detailed errors and attempts |
| `fold_metrics.csv`, `metric_summary.csv` | Four per-fold metrics, differences and equally weighted paired statistics |
| `fit_telemetry.csv` | Epochs, parameters, support, gradients, GPU memory and elapsed time for each fit |
| `error_transitions.csv`, `changed_predictions.csv` | Per-fold error transitions and every changed node or file |
| `attempts.csv` | All job attempts and execution statuses after reuse of the original fold 0 |

Run this check from the project root in the mando environment without retraining.
~~~bash
python -B -m scripts.DFG.experiments.formal verify \
  --run scripts/DFG/experiments/artifacts/paper_kfold/formal_20261012_v1_stage_c
~~~

A new read-only report requires a new directory that does not already exist. Preserve `final_v1`.
~~~bash
python -B scripts/DFG/experiments/audit/stage_c_20261012_v1/analysis/report_stage_c.py \
  --run scripts/DFG/experiments/artifacts/paper_kfold/formal_20261012_v1_stage_c \
  --output scripts/DFG/experiments/audit/stage_c_20261012_v1/analysis/reports/final_v2
~~~

Execution stopped after completion. No `nested_strict` or narrow run, multiple seeds, other 5 vulnerability categories, new model modules,
random-edge controls, state-variable, mapping, interprocedural or reverse DDG extensions, or additional compiler validation were attempted.
The current implementation remains a minimal intraprocedural definition–use analysis for scalars. It does not implement a complete Solidity DDG.
The primary protocol selects and scores the best checkpoint on the same validation set and cannot provide an independent test estimate. Freezing the authors’ labels does not recover their historical generation procedure.
File-based splitting also leaves SolidiFI template reuse possible. E1 changes the number of relations, the parameter count and HGT relation aggregation simultaneously.
The paired comparison estimates the overall effect of this augmentation. The full difference cannot be attributed to data-dependence semantics alone.
Published results serve only as external references and are excluded from calculations with the local E0 baseline. Neither proximity to published results nor a mandatory gain defines success.

## 16. 2026-10-13 — supplementary record of DDG diagnostics with frozen weights (modified by Codex)

**16.1 Timing, purpose and historical scope**

This section documents the diagnostics completed and archived in the previous revision without rewriting Section 15. HEAD at execution was `3fb3fbcaed34c5c97976b570aac484935aa81484`. The user subsequently archived the results at `359a7f13d94fb2c7d8d5d4656d76a94a967e10e4`. The training base remained `646e9b3`. The historical `input_audit/final_drift` records document acceptance at that time and were not rewritten for the current HEAD.

All additions reside in `scripts/DFG/experiments/audit/ddg_diagnostics_v1/`. The original DDG, HGT, tokenizer, trainer, labels, graphs, folds, parameters, early stopping and checkpoints remained intact. No retraining took place. The diagnostic that zeroed messages under fixed weights was kept distinct from refitting E0.

**16.2 Added code and purpose**

| File or group | Purpose and rationale |
|---|---|
| `archive_audit.py`, `validate_runner_inputs.py` | Locate accepted assets using plans, state and receipts. Review the original archive read-only and protect digests without running `formal verify`, which requires matching HEAD. |
| `static_analysis.py` | Replay the frozen scalar analyzer in memory and measure facts, projection, topological distances in the model’s actual reflected graph, error coverage and training-only duplication. |
| `posthoc_duplicate_strata.py` | Recheck duplication rates by node type, distinguish structural nodes from expressions and use labels only for post hoc grouping. |
| `interventions.py` | Wrap the original forward pass locally. N verifies equivalence. Z zeros actual DDG messages before cross-relation aggregation in both layers. Restore parameters and graph state. |
| `rewiring.py` | Perform directed double-edge swaps within the same file, function and canonical relation while preserving degrees and base parallel edges. Seeds are 101/102/103. |
| `diagnostic_common.py`, `run_diagnostics.py` | Enforce strict input bindings, sequential single-model GPU forward passes and consistency criteria. Evaluate initial, best and last checkpoints in the pilot. |
| `aggregate_results.py` | Independently recompute metrics, confusion matrices, classification changes and message summaries from exported predictions aligned by original ID. |
| `write_report.py` | Report findings by strength of evidence without loading models or changing original scores. |
| `test_archive/test_runner/test_static/test_interventions/test_rewiring/test_runtime_compatibility/test_aggregate_results` | Test normal equivalence, Z semantics, restoration, R constraints, label independence, metric recalculation and rejection paths. |

Records and results include the README, `input_audit`, `coverage/edge_increment/sensitivity`, `rewiring_audit`, `message_norms`, `parameter_scales`, `representation_changes`, `case_studies`, `diagnostic_report` and stage logs. The subsequent archival process recorded complete paths and SHA digests for large files in `docs/ddg_diagnostics_v1_local_assets.json`. The Git archive alone does not provide a complete backup of the large local assets.

**16.3 Diagnostics and results**

The best checkpoints were evaluated for all 30 paired folds. The 7 prespecified pilots also evaluated initial and last states, for a total of 88 checkpoint-state evaluations. Primary observations reused the original CV validation data, with original HCG nodes as the node-level unit. Wrapper N was bitwise identical to the native forward pass on the same device. Archived probability comparisons retained the prespecified `atol=1e-6` and `rtol=1e-5` without relaxation after failures.

| Task | Normal E1 Buggy-F1 | DDG messages zeroed with the same weights | Classification changes |
|---|---:|---:|---:|
| Reentrancy / contract | 93.5157 | 92.8260 | 1/142 |
| Access control / contract | 93.5590 | 93.5590 | 0/114 |
| Reentrancy / node | 96.0740 | 96.0140 | 13/12036 |
| Access control / node | 95.8130 | 95.7955 | 1/7710 |

DDG participated in computation and benefited some predictions, but E1−E0 showed no consistent net gain. R produced no classification changes under any seed. However, in the node tasks, typically 8–9 folds had no perturbation of validation semantic edges. This cannot establish that dependence semantics are uninformative. The proportions of node-task DDG edges with endpoints beyond the original two-hop neighborhood were 25.31%/10.22%. Parameter and entry sources predominated. State, mapping contents, modifiers and interprocedural dependencies remained outside the analysis.

For positive nodes, the exact-match rates of stored code in the corresponding training partition were 99.79%/99.03%. Identical text also occurred with different labels. This alone cannot establish labeling errors or leakage. Ratios of total message norms to residual norms were not uniformly near zero. Across the node tasks, the mean ratios were approximately 0.59–0.71 in the first layer and 0.66–0.67 in the second. The first pilot’s weak messages cannot be generalized to all cases. Xavier initialization over the full 4D bank and mean aggregation across relations are candidate mechanisms. Their causal contributions remain unresolved.

**16.4 Tests, failures and integrity checks**

The final test results were 97 passed, 0 failed, 0 skipped and 4 dependency deprecation warnings. An independent repeat of the stratification checks covered 210 consistency assertions. All 5387 files protected at that time and HEAD remained unchanged. The initial pilot failed when querying GPU memory before CUDA initialization in torch 1.8. The fix changed only initialization order in the diagnostic script. The failed directory was preserved, and the successful output went to `pilot_v2`. Corrections to the initial static analysis were retained in `draft_v1`, leaving the original graphs and labels intact. There was no solc installation or execution, model training, label revision or implementation of state analysis.

**16.5 Decision after diagnosis**

First address the two confirmed defects in exact DOT projection and handling of comments in if/else statements. Audit how much coverage is recovered and examine the context of difficult cases in parallel. Additional edges alone cannot guarantee higher F1. This recommendation was implemented in a subsequent isolated version. The original diagnostics directory remained intact.

## 17. 2026-10-13. DDG v1.1 correctness fixes, D2 context review and D3 design (modified by Codex)

**17.1 Work location, version and minimal change strategy**

The actual original HEAD was 359a7f13d94fb2c7d8d5d4656d76a94a967e10e4. Tracked files had no uncommitted changes, and all untracked assets were retained. A detached worktree was created at
`/home/zhao/SmartContract/ge-sc-llm-ddg-v11`.
The original implementation remained at the sealed version. The new code was kept outside the original run directory. As authorized for this round, only this file and HANDOVER were appended in the original directory. Their previous byte prefixes were saved and verified. No commit, push, reset or pull occurred.

The new release is `ddg-v1.1-correctness-fix`, package version 0.1.1. The main artifact directory is
`scripts/DFG/experiments/audit/ddg_v11_correctness/` in the new worktree.
Original graphs, sources, labels, tokens, checkpoints, receipts, plans, seals, folds and diagnostics were read-only inputs. See the directory README for details and actual commands.

**17.2 Core changes, previous behavior and rationale**

| File in the new worktree | Previous behavior or risk | Revised behavior |
|---|---|---|
| scripts/DFG/projection.py | Python literal_eval decoded DOT source text. Valid source containing backslashes could fail projection, and some other escapes could be accepted incorrectly. | Require exact equality with the original text or the actual output of pydot.quote_if_necessary. Retain checks on AST ID, type, endpoints and uniqueness. Reject ambiguous serializations of physical multiline strings conservatively. |
| scripts/DFG/semantic_cfg.py | The syntax tree marked comments between branches as body nodes. Selecting a comment as the second body triggered function fallback. | _if_bodies filters direct comment children and strictly checks the number and order of condition, then and else nodes. Extra bodies and unknown structures still trigger fallback. |
| scripts/DFG/__init__.py | 0.1.0 | 0.1.1, identifying the provenance of new graphs |

No changes were made to pipeline, access_extractor, symbol_table, reaching_definitions, HGT, the tokenizer or the original training scripts. The pydot encoding is not injective. Additional checks address parser counterexamples without claiming recovery of the authors' historical source hashes. No nearest-line matching, whitespace normalization or fuzzy text matching was used. The original code remains available in the primary worktree and at the initial Git revision, so no restoration by overwriting is necessary.

**17.3 New code and test locations**

| Location | Content |
|---|---|
| scripts/DFG/tests/test_projection_v11.py | 21 positive and negative DOT, anchor and ambiguity regression tests |
| scripts/DFG/tests/test_semantic_cfg_v11.py | 25 regression tests for branches, joins, KILL, termination and graph invariants |
| scripts/DFG/tests/test_semantic_cfg_conditions_v11.py | 6 regression tests for comments in conditions and argument reads |
| New audit directory, protect_assets.py | Before and after digests of original assets and detection of new files. Only two document appends were permitted. |
| New audit directory, coverage_rebuild.py | Replay from the same frozen E0 with original and revised code, producing new graphs and fact differences. |
| New audit directory, finalize_d1.py | Allow only 3 core changes, retain old facts, attribute each recovery and enforce D2 entry criteria. |
| New audit directory, test_audit_guards.py | 6 tests rejecting new files, unauthorized core changes and fabricated edge facts |
| New audit directory, context_design/context_audit.py and tests | Exact binding of files, original nodeID, sourceSHA, author labels and provenance of training duplicates. Integrity errors cannot be downgraded to ordinary fallback. |
| New audit directory, context_design/ documents and oracles | D2 semantic review and D3 design of interfaces, state locations, fallback and experiments. No state analysis algorithm was executed. |

Test file digests matched before and after regression. On the original implementation, the new projection tests yielded 7 failures and 14 passes. After the fix, 30 passed including the original projection tests. Of the 25 new semantic tests, 18 failed and 7 passed initially. All passed after correction, as did 6 additional condition tests. Successful Tree-sitter parsing does not certify Solidity compilation.

**17.4 Recovery across four tasks**

| Task | Supported functions before→after | Extracted facts before→after | Projected facts before→after | DDG edges before→after | New edges | New canonical relations |
|---|---:|---:|---:|---:|---:|---:|
| Reentrancy/contract | 2034→2035 | 5400→5415 | 4510→4822 | 3363→3561 | 198 | 0 |
| Reentrancy/node | 1210→1210 | 2636→2636 | 2083→2380 | 1711→1894 | 183 | 2 |
| Access control/contract | 2127→2128 | 6139→6145 | 5197→5624 | 3765→4032 | 267 | 0 |
| Access control/node | 1550→1550 | 4101→4101 | 3529→3858 | 2632→2836 | 204 | 1 |

Files with projection failures fell from 3/3/5/2 to 0. Front-end file fallback counts remained 6/2/12/2. The comment fix recovered calculateTokens and getCurrentTokenPrice in clean files. Thus only projection improved in the node tasks, with unchanged function and extracted fact counts.

All previous DDG endpoints, canonical relations and facts were retained, with 0 deletions. Original nodes, IDs, types, labels, tokens, source mappings, base multiedges and keys were identical. DDG semantics remained unchanged for 138/142, 68/71, 108/114 and 55/57 files. This does not imply byte-for-byte identity of new version numbers or global fact index metadata.

New edges have original AST anchors and definition/use evidence. File-level fallback labels are distinct from individual recovery reasons. See D1_RECOVERY_ATTRIBUTION. Following independent review, checks for new assets were strengthened to cover the entire protected scope in addition to verifying hashes of earlier files.

The new graphs are stored at the following locations.
- `after/reentrancy_author/E2_contract.gpickle` and `E2_node.gpickle`
- `after/access_control_author/E2_contract.gpickle` and `E2_node.gpickle`
E0 refers to the original prepared inputs without regeneration. See D1_PROVENANCE for the new schema and SHA digests. No new training plan was created, and earlier seals remained unchanged. Additional canonical relations for E2 node tasks preclude assuming an identical parameter count to E1.

**17.5 D2 real cases and limits of label interpretation**

Checked 12 original validation nodes against author graph labels, sourceSHA, original AST line numbers, complete functions and previous E0/E1 best-checkpoint predictions. Of 480 duplicate training nodes traced, 447 yielded exact full-function contexts. The remaining 33 were recorded as grade D, unmapped because of known front-end limits such as multiple pragmas. A source SHA or graph identity error stops processing.

D2 used the corrected Projector only for source correspondence. DDG coverage, labels and predictions still came from sealed E1. New E2 edges were excluded from explanations of earlier predictions. All labels were retained.

Representative observations were confirmed.
- For R buggy_18, the author label for external call node 2706 was 0, the public CSV range covered it and all 37 training nodes with identical text were labeled 1. This raises questions about label context and construction. A false positive alone cannot establish a labeling error.
- The send node 2675 in R buggy_18 remained a false negative despite an argument DDG. Multiplication node 5961 in R buggy_36 had a DDG and was corrected by E1. Some nodes without direct DDG paths also incurred new errors or corrections.
- In mapping_write.sol, map is a uint256[] array. In arbitrary_location_write_simple, the public annotation at line 27 corresponds to the length check, while the decrement itself is on line 28.
- Some owner_txoriginXX identifiers in AC buggy_18/26 are parameters already covered by the DDG. Missing owner state information cannot explain all these errors.
- In AC26, `to.call.value(amount);` lacks the final invocation parentheses. The expression alone does not establish an ETH transfer.
- Some purely arithmetic nodes were misclassified despite complete local dependencies. Modifier-based access control also differs from state DEF→USE.

D2_CONTEXT_REVIEW, D2_CASE_AUDIT, D2_LABEL_AMBIGUITY, D2_MISSING_DEPENDENCIES and complete function evidence are in context_design. Evidence grades distinguish A (identity and graph facts), B (semantic interpretation), C (annotation ambiguity) and D (insufficient material or mapping). No formal manual vulnerability certification or prediction-based relabeling occurred.

**17.6 D3 design only, without implementation**

Use a storage-location abstraction based on source declarations and scope identities without claiming exact EVM slots. Identical names or key text cannot establish location identity. Bind mapping keys to local definition versions, typed constants or verified built-ins within the call frame. Distinguish MUST location identity from may-reaching path facts.

The minimal prototype first supports directly declared scalar state and simple mapping keys with provable locations. Include ENTRY_UNKNOWN and external-call HAVOC from the first version. Unknown calls or aliases must not preserve unjustified strong definitions. Apply strong KILL only to a definite singleton location. Test weak updates, branch union, loop fixed points and overwrites by unprojected writes. State fallback retains the original HCG and scalar DDG without publishing unreliable partial state edges.

Add no variable or state nodes to the original HCG. The proposed separate StateFunctionIR side table references the original analysis CFG and leaves model CFG/CG intact. Distinguish STATE_DEF_USE from scalar DATA_DEF_USE. A require constraining a sensitive write is a control constraint. Modifier execution requires separate work. Read-before-write ordering at the same location and callback or call events fall outside conventional def-use.

In particular, for an entry balance read followed by an external call and balance reset, the subsequent write cannot define the earlier read. Adding intraprocedural state DEF→USE alone may legitimately yield 0 edges. Verify actual information gain against an oracle before extending the relation set. Do not change semantics to raise edge counts.

Future comparisons would cover E0 (original HCG), E1 (sealed scalar analysis), E2 (correctness fixes), E3 (oracle-validated state augmentation) and E4 (separate fusion/initialization). Hold labels, folds, features and training rules fixed. Align shared parameters by semantics and record new canonical relations and parameter counts. Describe paper_kfold results as CV validation. Cross-template and independent tests remain separate. These experiments were not run in this round.

**17.7 Validation, environment corrections, asset protection and stopping point**

The first full suite yielded 372 passes and 18 failures. Of these, 17 reflected a missing local grammar library at a hardcoded worktree path, and 1 reflected an original absolute resource path. Copied the existing library with matching SHA and ran the path-dependent test in its original directory, retaining its implementation and assertions. Preserved the first failure log without changing earlier resources or expected outcomes.

The formal partitioned regression yielded 389 passes (1 case run separately) plus 1 pass in the original directory. Subsequent audit/context tests yielded 19 passes, of which 10 overlapped the main regression. Thus 399 distinct tests passed without final failures or skips. Warnings concerned dependency deprecations. The new audit JSON contains complete commands, return codes and logs. Synthetic model checks in unit tests do not constitute new fits on Dataset A.

The archived reporter first confirmed 4 complete tasks and 0 pending. The protected_before/after records cover before and after digests for 6217 protected files and detection of additions in the original directory. The only authorized exceptions were appends to two documents with previous prefixes retained. The revised core passed the diff check. No solc compilation, installation, upgrade, real model training or new state algorithm was undertaken.

Create a separate E2/E3 training plan only after verifying correctness, the oracle, edge provenance, coverage of unknown cases and the new schema. This round ended with a graph audit and design report. No F1 gain can be claimed.

D2 final integrity checks passed for 918 source byte spans and 121 original input SHA digests. D3 delivered 9 candidate oracles for real functions and 5 synthetic specifications. Counts of independent human approvals and compilation validations were both 0.


## 18. 2026-10-14. Stage E parallel prototype for a general state DDG and semantic acceptance on real samples (modified by Codex)

**18.1 Authorization, objectives and frozen scope**

This entry follows the diagnostics in §16, the v1.1 fixes and D3 design in §17 and the subsequent Git archive notes. Previously recorded results remain intact. The user's new attachment expressly authorized implementation of E-A, E-B and E-C, with E-D limited to planning. The latest direction prioritized reentrancy and access control without requiring all seven categories this round. Rules must represent general source semantics. Edge construction must remain independent of vulnerability category, labels, filenames and predictions.

The implementation resides in the existing isolated worktree `/home/zhao/SmartContract/ge-sc-llm-ddg-v11`, branch `ddg-v1.1-correctness`, starting HEAD 93c9684302aa964e37ec8ff3342c9f2dafcd16ae. The original worktree `/home/zhao/SmartContract/ge-sc-llm` started at HEAD 8c7a2fc8307fc920330d8401ad1405afb5dc81f5. No commits or pushes occurred. The original scalar DDG, HGT, tokenizer, trainer, author labels, frozen folds, initialization, early stopping and E0/E1/E2 graphs were unchanged.

New core code resides under `scripts/DFG/state/`. The isolated worktree's new audit directory is `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/`. Both worktrees received identical append-only entries in training_changes and HANDOVER with original byte prefixes protected. Automated review initially rejected module creation under the earlier design-only D3 restriction. Resubmission was approved after checking the current attachment's implementation authorization. No write occurred during rejection, and the approval process was followed.

**18.2 Added files, interfaces and rationale**

| File relative to scripts/DFG/ | Additions and rationale |
|---|---|
| state/__init__.py | state-aware-prototype-v1 and STATE_DEF_USE, isolated from the original scalar version |
| state/models.py | DeclarationRef, StateLocation, StateEvent, StateFunctionIR, StateFact, StateAccessSummary and StateAnalysisResult. Original FunctionIR unchanged. |
| state/locations.py | Bindings to sourceSHA, declarations and scopes. State roots, simple mapping keys and EXACT/MAY/NO_ALIAS classification without name-based matching. |
| state/access.py | READ/WRITE events, compound updates, environmental reads, call configuration and HAVOC for external or unknown calls. Ambiguous evaluation order triggers whole-function fallback. |
| state/reaching_definitions.py | ENTRY_UNKNOWN, strong and weak updates, branch union, loop fixed points, KILL, reachability and a CFG witness for each fact |
| state/analyzer.py | Reuse of CFGBuilder and SymbolTable with a separate state table. Function fallback publishes no partial results. |
| state/projection.py | Reuse of the precise v1.1 Projector. Materialize only EXACT location facts and protect all E2 nodes and existing relations. |
| state/model_adapter.py | Separate integration path preserving forward STATE_DEF_USE without modifying previous reflection or the formal training entry point |
| state/audit.py | Side tables for access and call order, plus incremental context beyond the original two-layer CFG/CG/E2 neighborhood |
| state/tests/ | 5 test files containing 56 checks of semantics, projection, invariants, DGL/HGT and auditing |
| New audit directory, run_stage_e.py | Verify source SHA digests, oracles, 7 real files and separate candidate graphs. Prevent overwriting previous attempts. |
| New audit directory, oracle_review.py | Separate manually specified expectations from observed outputs and retain the pending independent approval status. |

StateReadEvent and StateWriteEvent reuse immutable StateEvent instances distinguished by validated kind values. New locations, events and unknown origins are intermediate analysis objects only. No variable nodes were added to the model.

**18.3 Actual semantic scope and conservative policy**

The prototype supports unambiguously bound, directly declared scalar state and simple scalar mapping keys and values within the same contract. Key evidence is restricted to typed in-range constants, unshadowed msg.sender in the same call frame and type-compatible value parameters never written within the function. Different roots or distinct constant keys can establish non-aliasing. Different parameter names cannot establish distinct keys. Reassigned parameters, local keys and complex keys are UNKNOWN. A static definition ID cannot establish a constant runtime value across loop iterations.

State locations abstract source declarations without claiming exact EVM slots. Environmental reads such as msg.sender, tx.origin and block.timestamp are recorded separately. Arrays are distinguished from mappings, and owner parameters from owner state variables. All inheritance and import contexts currently trigger fallback. Modifier execution, arrays, nested mappings, storage references and interprocedural or cross-transaction summaries remain unimplemented.

Writes to a definite singleton location overwrite strongly. MAY locations receive weak updates. Compute branch unions and loop fixed points over the original semantic CFG without transitive closure. Unprojectable writes still contribute to KILL. Unsupported functions retain the original graph and scalar DDG without unreliable state facts.

External or unknown calls induce HAVOC TOP. TOP admits both retention of the old value and other origins. It does not imply every call changes state. Treating staticcall as TOP is a conservative precision limitation. When a broad pragma cannot establish the availability of built-in require/assert, record an unknown call without inventing a compiler version. Existing B1 checks on bindings for terminating calls are unchanged. Standalone `.call.value(amount);` configures a call without establishing that it occurred.

STATE_DEF_USE materializes only may-reaching facts for EXACT locations. MAY alias facts remain in the side table. EXACT does not imply execution on all paths. A CFG witness establishes structural reachability without an intervening strong overwrite, leaving branch predicate feasibility unproven. STATE_ACCESS_ORDER and EXTERNAL_CALL_BEFORE_STATE_WRITE/UNKNOWN_CALL_BEFORE_STATE_WRITE remain side-table entries only. CONTROL_DEPENDENCE is unimplemented.

**18.4 Oracle verification, review findings and corrections**

For the original 9 real functions, verified source SHA, full UTF-8 function spans, contract and state declarations, AST and original HCG node_id. The original 5 synthetic specifications and 6 general additions brought the total to 20 automated checks of prespecified subset behavior. Analysis completed in 13 cases and fell back under predefined limitations in 7. Independent manual approvals totaled 0 and solc compilation validations totaled 0. Tree-sitter parsing does not certify valid Solidity.

The synthetic oracles yielded 17 state facts (16 EXACT, 1 MAY) and 15 model state edges (1 EXACT fact filtered for identical endpoints). The original 9 real oracles produced no additional state edges. The top-level ORACLE_EXPECTATIONS.json separates manually written semantic expectations from observed fields. Oracles were independent of labels and predictions.

Review found recursive traversal of emit arguments in the new state logic, potentially duplicating reads and erroneously triggering evaluation-order fallback. Unknown event kinds could also be silently treated as no-ops. Two regression tests were added together. Both initially failed (2 failed), then passed after limiting emit processing to direct arguments and rejecting unknown kinds. Test SHA digests were unchanged, with all assertions retained at their original strength. See review_correction.json and review_regression_before.log.

The final source audit rerun was results_attempt_002. The previous results_attempt_001 was retained unchanged. Both were source and graph audits, separate from model training.

**18.5 Coverage on real samples and interpretation of zero additional edges**

| Set | Files | Functions | Completed within subset | Fallbacks | State READ/WRITE | Unknown-origin records | Concrete state facts/new state edges |
|---|---:|---:|---:|---:|---:|---:|---:|
| Reentrancy | 3 | 196 | 35 | 161 | 28/20 | 28 | 0/0 |
| Access control | 4 | 119 | 28 | 91 | 6/3 | 6 | 0/0 |

The reentrancy files were buggy_18/27/36.sol. The access control files were mapping_write.sol, buggy_18/26.sol and arbitrary_location_write_simple.sol. These preselected difficult cases cannot establish corpus-wide coverage. Of 315 functions, 63 completed subset analysis and 252 fell back. Of those fallbacks, 204 involved inheritance binding, guarded in both the original B1 and state layers. Other limitations involved versions, modifiers, arrays and nonscalar types.

All four E3a_selected_contract/node.gpickle files matched their respective E2 files byte for byte by SHA. The real sample had 0 semantic facts before projection and 0 missing projection endpoints. Thus projection loss did not explain the absence of additions. Increases in canonical relations, two-layer context and conditional parameter counts were all 0.

An entry balance read followed by a call and a reset can legitimately yield no intraprocedural Def–Use relation. Reversing the reset to define an earlier read merely to add edges would be incorrect. Dependencies in fallback functions remain unresolved, so these results cannot establish that a state DDG is ineffective for either category. The side tables recorded 32 state access order relations, 15 confirmed external call-to-write relations and 15 unconfirmed call-to-write relations. The model received none of these.

**18.6 HGT compatibility and limits of the original training entry point**

The original sco_models/graph_utils.reflect_graph preserves direction only for DATA_DEF_USE and would reflect STATE_DEF_USE if supplied directly. The new model_adapter explicitly retains forward state edges, preserving base relation reflection and scalar direction. The original loader and trainer were unchanged.

Synthetic graph tests verified new canonical relation registration, an HGT forward pass and nonzero relation gradients in addition to serialization. No optimizer, formal training or GPU was used. The original formal entry point is unmigrated. Existing training commands cannot directly process E3 candidates. Under hidden128/heads8/layers2, the formula of 8208 parameters per new canonical relation is for audit only. The actual increment here was 0. No new full-model measurement was made.

**18.7 Test commands, results and failure records**

Reused mando with `TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64`, `PYTHONDONTWRITEBYTECODE=1`, `OMP_NUM_THREADS=2` and `MKL_NUM_THREADS=2`.

In the isolated worktree
```bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/state/tests
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/state/tests scripts/DFG/tests scripts/DFG/experiments/tests tests \
  -k 'not test_actual_prepared_inputs_form_exactly_thirty_paired_jobs'
```

The first command yielded 56 passed/4 warnings, the second 435 passed/1 deselected/31 warnings. The absolute resource path test ran separately in the original worktree.
```bash
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/experiments/tests/test_formal_controller.py::test_actual_prepared_inputs_form_exactly_thirty_paired_jobs
```
The separate run yielded 1 passed/4 warnings. In total, 436 distinct tests passed with 0 failures and 0 skips. Targeted reruns were counted only once. Warnings concerned existing distutils/NetworkX deprecations. No dependencies were upgraded.

The final source audit with `run_stage_e.py --output <new-directory>` took approximately 267.16 seconds. The new audit directory records full commands and source SHA digests. The original read-only report_stage_c.py recomputed 4 complete tasks and 0 pending. The first attempt refused to overwrite a precreated output directory. Its log was retained. The new archive_check_002 directory allowed the check to pass without reporter changes.

This round excluded solc validation (no approved compatible compiler), independent human oracle approval, E2/E3 training, a full seven-category run, migration of the old training entry point and new reverse relations. No new F1 was obtained.

**18.8 Delivery, asset protection and next steps**

The full reports are README.md and IMPLEMENTATION_REPORT.md in the new audit directory. Deliverables include location semantics, oracles, alias/HAVOC analysis, access and projection CSVs, incremental CSVs, INPUT/GRAPH_MANIFEST, REGRESSION_RESULTS and follow-up plans for both categories. The accepted attempt was 002.

The protected_before/after records cover 12021 existing input, source and archive files. Only appends to four documents across two repositories were authorized, with original byte prefixes verified. Consult protected_after for the closing check. Original HEAD, frozen graphs, labels, tokens, models, plans, seals and the previous v1.1 audit were preserved.

First verify oracle semantics independently. Then address documented version, binding and restricted inheritance coverage limitations, or independently validate observed access and call ordering. Permission guards involving modifiers or control dependencies require separate work. Consider a new E2/E3 plan only after confirming real information gain, corpus-wide invariants and formal loader and initialization bindings. Work stopped here without changing labels, expanding the model or starting 60 training runs to improve F1.


**18.9 Addendum on the scope of the closing asset audit**

The initial closing scan incorrectly assumed that the entire artifacts tree had baseline SHA digests. The absence of 203 existing smoke paths from protected_before triggered requires_review. No content digest change was identified. The original protected_after.json and rejection were preserved without retrospectively constructing a starting snapshot.

After reviewing the previous protect_assets.py and this round's inventory, the final check for new files covered the two fully baselined formal directories, the earlier diagnostic directory and the earlier v1.1 audit directory. The 203 paths from the broader scan were listed separately as outside the starting inventory. Their byte-level continuity cannot be established, nor can they be classified as additions in this round. The final protected_after_verified.json reports the 12021 existing file checks, four authorized document prefixes, frozen HEAD and designated protected directories separately. This addendum changed no application code, graphs or test assertions.


## 19. 2026-10-14. Stage F coverage recovery and validation of state access order (modified by Codex)

**19.1 Authorized scope, actual versions and protection**

Following the user's Stage F template and permitted adjustments, this round implemented F0/F1/F2/F3.
F4 covered compatibility and entry point design only. Formal training was not initiated, and semantic criteria were retained regardless of potential F1 gains.

The development worktree was `/home/zhao/SmartContract/ge-sc-llm-ddg-v11`,
branch `ddg-v1.1-correctness`, initial HEAD=08a4488c750362603d3359a5174ffdc0780c6adb.
The original worktree was `/home/zhao/SmartContract/ge-sc-llm`, initial HEAD=916145e4f1f12bd18c565e809de5d8e1f7772d37.
There was no commit, push, reset or checkout. Historical plans and seals were preserved.
The HEAD after Stage E archiving differed from the initial HEAD in its report. This round uses the value actually recorded in protected_before.

New core code resides in `scripts/DFG/state/stage_f/`.
New audits reside in `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/`.
Paths below are relative to the development worktree. The original worktree received only appends to this file and HANDOVER, retaining prior text.
The original scalar, v1.1 and Stage E implementations, E0/E1/E2, HGT, tokenizer, labels, folds,
trainer, previous weights and archive records remained unchanged. The initial protection inventory covered 13,579 items, including previously incompletely covered smoke directories.
See protected_after.json in the new audit directory for itemized final verification beyond Git status.

**19.2 Added files and minimal design adjustments**

| File under state/stage_f/ | New logic and rationale |
|---|---|
| __init__.py | Separate version state-aware-ddg-stage-f-v1 and an explicit set of forward relations |
| versioning.py | Intersection of multiple pragmas, semantic version intervals and versions.csv bound to exact sources. No arbitrary solc selection. |
| frontend.py | Preserve exact mappings between original and compatibility ASTs. Initialize with new version evidence without modifying source to evade parsing issues. |
| binding.py | Unique single inheritance chain within one unit, declaration visibility, shadowing, private members and evidence distinguishing built-ins from user calls with identical names |
| analyzer.py | Reuse SymbolTable, CFGBuilder, state events and RD with independent scope and call adaptation and function-level fallback. |
| relations.py | Separate state access ordering, call→write relations, three-event patterns and CFG witness verification |
| projection.py | Exact AST→original HCG mapping, separate missing and same-node cases, evidence indices, off-mode and base graph invariants |
| model_adapter.py | Preserve forward direction for four added relations and original CFG/CG reflection rules. Audit DGL and two-hop neighborhoods. |
| initialization.py | Retain the frozen numerical algorithm for semantic initialization, extend only the supported schemas and record the version separately. |
| compatibility.py | Synthetic CPU checks of forward and backward passes, binding and reload with the original HGTLayer and no optimizer |
| tests/test_binding.py | 23 positive and negative binding, version and side-effect cases |
| tests/test_relations.py | 16 checks of event order, projection, label independence and invariants |
| tests/test_compatibility.py | 6 checks of canonical relations, shared initialization, gradients, reloading and rejection of drift |

The new audit scripts common.py, corpus.py, compare_f1.py and project_f3.py handle frozen inventories,
corpus-wide before/after comparisons, semantic projection and generation of 8 graphs. The script protect.py builds the initial asset inventory.
The read-only verify_delivery.py checks all identities and digests. The script projection_breakdown.py quantifies projection loss per relation.
README, IMPLEMENTATION_REPORT, F0_SUMMARY, F1_BINDING_CHANGELOG,
ORACLE_SOURCE_REVIEW, F2_RELATION_SPEC/F2_LIMITATIONS, F3_E3_READINESS,
F4_MODEL_INTEGRATION and the accompanying JSON, CSV and log files document delivery.

C3 multiple inheritance, import resolution, complex overrides, modifiers and interprocedural summaries remain unimplemented.
Interface or library bases, constructor arguments, cyclic or nonunique bases and conflicting state declarations still trigger fallback.
Function recovery retained the original B1 and state safeguards.
STATE_ACCESS_ORDER and CALL→WRITE are distinct from STATE_DEF_USE. Three-event patterns remain in the side table.
UNKNOWN calls remain distinct from EXTERNAL_CALL and cannot induce confirmed-call model edges.

**19.3 F0/F1 corpus coverage, version evidence and recovery**

File lists came from the original prepared manifest and sealed paper_kfold task folds. Each file's SHA was checked.
Contract-level tasks covered 142 reentrancy and 114 access control files. Node-level tasks used subsets of 71/57 files, respectively.
The 256 source paths corresponded to 254 distinct source SHA digests. Repeated sources across tasks must not be counted as independent samples.
The full function comparison contained 6,552 rows (3,404+3,148), including functions that failed both before and after the change.

| Task | Total functions | Supported in Stage E | Supported in Stage F | Recovered | EXACT facts before/after |
|---|---:|---:|---:|---:|---:|
| Reentrancy/contract | 3404 | 1042 | 1316 | 274 | 10/17 |
| Reentrancy/node | 2045 | 670 | 899 | 229 | 5/8 |
| Access control/contract | 3148 | 939 | 1299 | 360 | 12/29 |
| Access control/node | 1958 | 691 | 965 | 274 | 7/10 |

Reentrancy recoveries comprised 126 from state inheritance, 79 from original B1 inheritance and 69 from multiple pragmas.
Access control recoveries comprised 268 from state inheritance, 2 from B1 inheritance and 90 from multiple pragmas.
Contract-level READ/WRITE counts changed from 878/658→1248/903 for reentrancy and 155/158→241/189 for access control.
Locations summed over functions changed from 756→1041 and 226→316. These totals can count the same state variable across functions.
Final contract-level MAY fact counts were 7/8, and UNKNOWN reads totaled 1231/213. Prior facts lost totaled 0, with 0 additional fallbacks for previously supported functions.

Existing SmartBugs version records matched 27 reentrancy and 16 access control sources.
The CSV files, corresponding rows, source paths and source SHA digests were verified. These records provide no new solc compilation results.
Other sources retain their pragma intervals, intersecting multiple pragmas. A broad interval that cannot establish a built-in still yields UNKNOWN.
The expression `require(foo())` retains side effects of foo. Operations send, transfer and call, as well as unknown calls, retain HAVOC.
The current treatment of staticcall conservatively covers all state without claiming a complete read-only summary.

In F0, syntactic write-before-read candidates covered 441 reentrancy and 407 access control functions.
Candidates do not establish valid dependencies. Frozen Stage E already yielded 22 EXACT facts corpus-wide.
Consequently, the lack of state edges in the original 7 difficult files does not characterize the entire corpus.
After recovery, the original 7 files still had 63/315 supported functions and 0 EXACT state facts. These difficult cases remain unresolved.

**19.4 Review corrections and retained failure evidence**

A confirmed user-defined, non-built-in `revert()` function was parsed as a revert_statement.
The previous state layer processed only its arguments, omitting HAVOC and potentially retaining an invalid write origin across the call.
The new test_nonbuiltin_revert_statement_is_opaque_effect_not_silent_pure initially reproduced the issue with 1 failure.
A binding check in Stage F.extract now appends UNKNOWN_CALL HAVOC for NON_BUILTIN.
Genuine built-in termination and argument reads are unchanged. Missing binding evidence triggers fallback. Stage E source files were preserved.

After correction, 45 Stage F tests passed and the complete corpus was rerun.
Counts of facts in this real corpus batch were unchanged. This does not invalidate the reproduced semantic counterexample.
The files review_regression_before.log, review_before.json, review_tests_after.log and
review_correction.json were retained in full.

The initial F1 comparison omitted 121 functions from files with front-end failures in both versions. All graphs and samples were retained throughout.
The final comparison restored full coverage using all F0 function identities. F1_attempt_002/F3_attempt_002 were accepted.
F1/F3_attempt_001 was retained without overwriting or deleting the initial outputs.

**19.5 E3 candidate model edges and additional context**

E3a = original frozen E2 + STATE_DEF_USE.
E3b = E3a + STATE_ACCESS_ORDER + EXTERNAL_CALL_BEFORE_STATE_WRITE.
All 8 graphs were stored separately under `F3_attempt_002/*_candidate.gpickle`, preserving E2.

| Task | E3a state data edges | Additional E3b access order edges | Additional E3b call→write edges | New node pairs over two layers in E3a/E3b | Targets receiving new context in E3a/E3b |
|---|---:|---:|---:|---:|---:|
| Reentrancy/contract | 6 | 847 | 547 | 1/1546 | 1/576 |
| Reentrancy/node | 3 | 829 | 547 | 1/1545 | 1/575 |
| Access control/contract | 11 | 33 | 0 | 17/17 | 12/12 |
| Access control/node | 4 | 16 | 0 | 1/1 | 1/1 |

Node pairs over two layers were computed along actual adapted edge directions. They do not measure detection performance.
A relation can supply new semantics even for a pair already connected within two hops. New reachability does not guarantee improved F1.

All original nodes, IDs, order, types, labels, tokens, source mappings, CFG, CG and DATA_DEF_USE were preserved.
Removing the new relations restored the E2 fingerprints in all 8 graphs. Off mode also matched E2.
Each new edge has source SHA, function, declaration/event and projected node evidence. Different relations with the same endpoints coexist.

Fact and edge counts differ. For reentrancy at contract level, 17 EXACT facts included 11 missing endpoints, leaving 6 evidence records for 6 edges.
At node level, 8 reentrancy facts included 5 missing endpoints and produced 3 edges. At contract level, 29 access control facts included 14 missing endpoints.
Deduplicating the remaining 15 projected evidence records by endpoint pair gave 11 edges. At node level, 10 access control facts included 5 missing endpoints, leaving 5 records for 4 edges.
Access order also lost distinctions when events mapped to the same HCG node. No nearest-line guesses or new nodes were used to fill these gaps.

At contract level, reentrancy yielded 714 structural READ→CALL→WRITE candidates at the same location, 84 at different locations and
124 unconfirmed calls. These potentially repetitive patterns cannot be counted as independent vulnerabilities.
Access control had 254 confirmed external call events, but this subset yielded no edges from a confirmed call to a subsequent state write.
Relations from permission guards or modifiers to sensitive operations need a separate control dependence specification. They were excluded from this DDG.

**19.6 Oracles, coverage limits and HGT compatibility**

The original 20 oracle cases were retained with source SHA and AST identity rechecked. Subset analysis completed for 13, with 7 fallbacks.
Codex recorded individual source reviews in ORACLE_SOURCE_REVIEW.
Independent human approvals totaled 0 and compilation validations totaled 0. The 10 new categories of positive and negative ordering examples cover same locations, distinct locations, MAY aliases,
mutually exclusive branches, unreachable successors, call configuration, state reads in arguments, unknown calls, absent calls and HAVOC.
Some examples with names matching built-ins test parser robustness only. Their validity under the target Solidity version has not been established.

R buggy_18 still supported only 13/69 functions. Broad pragmas and inheritance remained obstacles. The 8 new access order candidates
do not establish coverage of the critical balance path. AC mapping_write uses an array. The onlyOwner case still triggers fallback.
EXACT describes location and alias precision. It does not establish that a read originates from that write on all paths.
Structural CFG reachability establishes neither SMT path satisfiability nor successful transaction execution or exploitability.

The original HGT core remained unchanged. The new adapter preserves the forward direction of four added relations. All 8 real graphs passed DGL edge count and schema checks.
A separate initialization path extends the permitted schema set while retaining the previous numerical algorithm for semantic initialization.
The previous DATA_DEF_USE case matched tensor by tensor. The separate version is state-forward-semantic-paired-v1.
E3 was initialized without trained weights.

In the synthetic CPU HGT test, relation_msg gradient L1 norms for the three new relations were 15.386905, 19.373989 and 3.987084, respectively.
Reloading the checkpoint produced identical outputs element by element, with optimizer_steps=0.
F4_initial_synthetic.pt contains the untrained initialization state rather than a best or last checkpoint.
The 8-dimensional input belongs to the synthetic fixture. Actual 512-dimensional tokenizer inputs remained unchanged.
For hidden128/heads8/layers2, the additional 8208 parameters per new canonical relation are a formula-based estimate without full-model measurement.

**19.7 Test commands, results and work outside this round**

Reused the mando environment and original TREE_SITTER_LIB_DIR with PYTHONDONTWRITEBYTECODE=1,
OMP_NUM_THREADS=2 and MKL_NUM_THREADS=2. No dependencies were upgraded.
In the development worktree
```bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/state/stage_f/tests
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/state scripts/DFG/tests scripts/DFG/experiments/tests tests \
  -k 'not test_actual_prepared_inputs_form_exactly_thirty_paired_jobs'
python -B scripts/DFG/experiments/audit/state_aware_ddg_stage_f/verify_delivery.py --validate-only
```
In the original worktree
```bash
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/experiments/tests/test_formal_controller.py::test_actual_prepared_inputs_form_exactly_thirty_paired_jobs
```
The targeted suite passed 45 tests. The full suite yielded 480 passed/1 deselected/31 warnings, and the original resource test yielded 1 passed/4 warnings.
Overall, 481 distinct tests passed with 0 failures and 0 skips. Targeted reruns were counted only once.
Warnings concerned existing distutils and NetworkX deprecations. The absolute resource path required running one test separately. It was retained.
The verify_delivery check verified input and code SHA digests, 6552 function identities, 8 graph SHA digests and the recorded invariants.

A resource snapshot of the RTX3050 Laptop with 4096 MiB showed 2913 MiB free. Peak memory for the complete paired models was not measured.
No new solc run, short GPU model run, optimizer step, formal training, evaluation of the other five categories or multiple-seed evaluation occurred.
No new F1 scores were obtained, so DDG effectiveness remains undetermined. No independent ground truth was established for the real binding error rate.

**19.8 Prerequisites and stopping point**

F0/F1/F2/F3 produced reviewable results. F4 completed only synthetic compatibility checks and an interface inventory.
The formal entry point has yet to be migrated. Passing STATE_DEF_USE to the previous formal command would risk incorrect reflection.
Subsequent work requires versioned bindings for inputs, relations, initialization and checkpoints, a GPU memory preflight for real full-graph forward and backward passes,
independent oracle review and separate audits of repeated reentrancy ordering templates and access control guard semantics.
Once these checks pass, prespecify a limited-fold E2/E3a/E3b comparison. Decide on full K-fold evaluation separately.
In this round, labels, folds and sample inclusion remained unchanged, with no extension to reverse edges or automated training.

## 20. 2026-10-14 | Stage G integration of E2/E3a/E3b with the actual models and a fixed single-fold experiment (modified by Codex)

**20.1 Authorization, versions and execution scope**

This entry follows the correctness fixes in §17, the state prototype in §18, and Stage F and its Git archival notes in §19. Previous entries and sealed results remain unchanged. The user’s Stage G attachment authorized a limited semantic review, integration with the actual models, 3-epoch checks for each of three variants on four tasks and, after the acceptance criteria were met, 12 formal fold0 fits. The additional 78 fits required for full K-fold evaluation were outside this authorization.

The development working tree was `/home/zhao/SmartContract/ge-sc-llm-ddg-v11`, branch `ddg-v1.1-correctness`, HEAD `c311c93927138f3fab3aab94b9afa6e63c90269e`. The original working tree was `/home/zhao/SmartContract/ge-sc-llm`, HEAD `16bcf2d0a786b5448c1ed9e133922e1e82611167`. No pull, reset, commit or push occurred. In the original working tree, only two documents were appended to. Other untracked content was preserved.

The new entry point is under `scripts/DFG/experiments/e23_pilot/`, with separate outputs in `scripts/DFG/experiments/artifacts/paper_kfold/e23_pilot_v1/`. Scalar and Stage F graph construction, HGT, tokenizer, labels, frozen K-fold splits, original training scripts, earlier graphs and weights are unchanged. The initial protection inventory covers 13710 items, including the historical experiment and audit trees. Individual checks follow the final results.

E2 combines the authors’ fixed HCG and labels, 512-dimensional CodeT5p-770m tokenizer IDs and the corrected v1.1 scalar DDG. E3a adds to E2 only the STATE_DEF_USE edges already generated in Stage F. E3b additionally incorporates STATE_ACCESS_ORDER and EXTERNAL_CALL_BEFORE_STATE_WRITE. Ordering edges establish neither def–use relationships nor the presence of vulnerabilities. This iteration did not rerun semantic graph construction or introduce reverse relations.

**20.2 New files, implementation details and rationale**

| New file relative to e23_pilot/ | Implementation and rationale |
|---|---|
| `__init__.py` | Defines the e23-paper-pilot-v1 experiment, integration version and three variants separately from the paper protocol version. |
| `model.py` | Adds a separate inside_token construction path for the two original classifiers, explicitly using the Stage F forward adapter. It inherits the original forward and HGTLayer computations, checks schema, endpoints, row order, features and labels in depth, and handles common CPU initialization and device transfer. |
| `runtime.py` | Reuses file supervision and node masks. Changes only the graph schema reflection policy and extends the gradient audit to four relations to distinguish absent training support from integration failures. |
| `checkpoint.py` | Uses the original save/reload code objects. Locally bound handlers extend protocol, relation and initialization identities without changing the original module globals. |
| `training.py` | Reuses the code object of fit_variant with checkpoint and gradient handlers specific to this entry point. Records single-model resource samples, parameter updates, timing and stopping reasons. The optimizer, loss, schedule and model selection remain unchanged. |
| `inputs.py` | Retrieves frozen graphs, labels, source and tokenizer SHA digests, fold0 and actual configurations from D1/F3 and the original task manifests. Checks node invariants, original edge multiplicity, features and file splits. |
| `prepare.py` | First seals all untrained initial states for four groups of three variants on the CPU. Checks bitwise forward-pass agreement between the actual E2 model and the original classifiers. Records supervised rows, schema and support counts. |
| `worker.py` | Loads the untrained state for the task, runs one GPU model per process and measures and verifies the environment. Records input bindings, artifact SHA digests and a completion receipt after execution. |
| `control.py` | Implements a new plan/seal, code and input drift checks, a strict sequence of 12 jobs, all smoke-test criteria, fcntl mutual exclusion, reuse of successful runs and explicit retries after failure. |
| `report.py` | Independently reconstructs the validation population from frozen E2 inputs and labels, recomputes confusion matrices and F1, and verifies selection by minimum loss and the resulting artifacts. Reports best, last and the three contrasts separately. |
| `tests/test_model.py` | 22 checks covering model forward passes, direction, canonical relations, shared initialization and drift. |
| `tests/test_training_integration.py` | 18 checks covering numerical agreement with the original loop, masked supervision, gradients, early stopping and checkpoint bindings. |
| `tests/test_control.py` | 18 checks covering mutual exclusion, failure sidecars without directories, explicit retries, reuse of successful runs and rejection of conflicts. |
| `tests/test_report.py` | 26 checks covering statistics, falsified or misaligned predictions, best-checkpoint selection, rejection of mixed-in smoke results and duplicate successes. |
| `tests/test_inputs.py` | 20 checks including real inputs for all four tasks and negative tests for labels, types, features, splits, cross-file edges and hashes. |
| `review/` | Limited review scripts for 20 oracle cases and evidence for 33 edges, 6 reviewer tests, source excerpts, SHA digests and review_manifest. |
| `README.md` | Documents available entry points, freezing rules, recovery and limitations. |

The previous loader would reflect new relations and the previous checkpoint implementation accepted only the original initialization version. Separate local adapters therefore preserve the earlier restrictions and avoid passing E3 data directly to the previous loader. The training loop uses FunctionType to reuse the original function’s code object with a replacement local globals dictionary. Tests confirmed that no monkey-patching altered the original globals. For all four actual E2 tasks, initial weights, features, endpoints, node rows and evaluation forward outputs were bitwise equivalent.

The three variants use an untrained E2→E3a→E3b initialization chain. Independent E2→E3a and E2→E3b transfers would create differently shaped parameter banks for new relations, preventing a guarantee that shared STATE_DEF_USE slices match. The chain aligns parameters shared with E2 and state parameters shared by E3a/E3b by semantic identity. The numerical pairing algorithm follows Stage F. The three-variant arrangement is identified separately as `state-forward-semantic-paired-v1/triple-chain-v1`. No trained weights were used for a warm start.

A controller preflight review corrected an execution logging defect. A worker failure before directory creation left only a sidecar that the next run failed to recognize. Directories and sidecars are now grouped by attempt_NNN, with the next number equal to the maximum existing number +1. Retries are rejected by default. A new attempt requires an explicit task and variant. A persistent fcntl lock file prevents concurrent execution. The stopping record also indicates whether patience and the epoch limit were reached simultaneously. The stopping rule is unchanged.

**20.3 Frozen tasks, graphs and training settings**

| Task | Files | Nodes | E2 edges | STATE edges added by E3a | Additional ORDER/CALL edges in E3b |
|---|---:|---:|---:|---:|---:|
| Reentrancy (contract) | 142 | 18312 | 22828 | 6 | 847/547 |
| Access control (contract) | 114 | 13432 | 19570 | 11 | 33/0 |
| Reentrancy (node) | 71 | 12036 | 13604 | 3 | 829/547 |
| Access control (node) | 57 | 7710 | 11676 | 4 | 16/0 |

The four validation populations comprise 29 files (15 positive), 23 files (11 positive), 1346 nodes (855 positive) and 600 nodes (282 positive), respectively. Node predictions are scored on original HCG nodes, without deduplicating source lines for F1. The authors’ node labels and corresponding graph-level JSON files are frozen. Neither narrow labels nor labels reconstructed from public CSVs are mixed in.

The primary protocol remains paper_kfold/ddg-paper-kfold-v1. Forward passes use the entire fixed task graph. Training supervision governs updates. Validation loss governs best-checkpoint selection and early stopping, and the same validation set is scored. Results are explicitly reported as CV validation. Only the prespecified fold0 of the original 5/10-fold lists was used, without resplitting or selecting folds. The seed is 1. Constructor seeds are 11000 for contracts and 10000 for nodes. Pairing uses an offset of +77. Before fitting each variant, the random state is reset with an offset of +1000000.

Settings remain hidden 128, layers 2, heads 8, dropout 0.2, use_norm and inside_token. Initial/maximum learning rates are 0.0005/0.01 with weight_decay=5e-6 for contract tasks and 0.0002/0.005 with weight_decay=0 for node tasks. Adam, unweighted cross-entropy, 50-step OneCycle, cycle_momentum=true and final_div_factor=1 are unchanged. Patience is 7 and delta is 0.001. Best still strictly minimizes validation loss. Delta affects only the patience reference. F1 does not determine model selection. Last is an independent supplementary result.

Smoke tests run for at most 3 epochs under the same 50-step schedule. Full fits run for at most 50 epochs. Each smoke/full pair starts independently from identical untrained weights. Full training does not continue from the final smoke-test weights. Registered relations unseen in training are allowed for prediction and audited. Incorrect dictionaries, unregistered entries and inconsistent inputs are rejected. Scoring creates no parameters. E2 contains no empty placeholders for state relations.

**20.4 Limited semantic review and interpretation of coverage**

The new review covered all 17 contract-graph STATE_DEF_USE edges and stratified samples of 8 STATE_ACCESS_ORDER edges and 8 CALL→WRITE edges selected using seed 1 (8 functions/templates per group, including 3/5 branching cases). It also checked the source SHA digests and specific positive and negative assertions for 20 frozen oracle cases. No new blocking semantic issue was confirmed. Of the 17 state edges, 12 occur in constructors and the other 5 in getCurrentTokenPrice for access control. These counts cannot establish adequate coverage of central balance or permission paths.

There were 0 independent human approvals and 0 solc compilation checks. The existing oracles and new review remain static and test evidence produced by Codex, without certification of complete language correctness. No new solc was installed or executed. After automatic approval review rejected unrestricted pickle reading, the review used existing JSON event and CFG evidence. Actual graphs were read with the existing allowlisted RestrictedReader. No unrestricted pickle.load was used to bypass the rejection.

| Task | STATE train/val | ORDER train/val | CALL→WRITE train/val |
|---|---:|---:|---:|
| Reentrancy (contract) | 5/1 | 675/172 | 427/120 |
| Access control (contract) | 11/0 | 29/4 | 0/0 |
| Reentrancy (node) | 1/2 | 711/118 | 457/90 |
| Access control (node) | 4/0 | 12/4 | 0/0 |

Neither access control validation split contains STATE_DEF_USE. All 5 state edges in the pricing function are in the contract training split. Its file is outside the node task. The supplementary `coverage_note.json/md` records direct targets, affected files, validation lists and associated functions.

The original HGT sums within each relation and averages across canonical relations. Local DGL aggregation does not filter relation outputs by nonzero in-degree at each node. Adding relations can affect both training of shared parameters and components aggregated for a common destination type. Therefore, the absence of new direct edges in validation does not guarantee unchanged logits. State semantics alone cannot account for all score changes. HGT was left unchanged, so this structural confound remains.

**20.5 Original archive, unit and integration regression tests, and short checks on real inputs**

The read-only reporter verified the earlier Stage C archive with 4 complete tasks, 0 pending tasks, all 30 paired folds intact and 0 failures or retries. The 39 runtime source digests and earlier state were unchanged. Results reside in the new output `archive_check_001/`. The previous archive remains intact.

A total of 591 distinct tests passed with 0 failures and 0 skips, comprising 480 in the original development directory, 1 absolute-path resource test, 90 core tests for the new entry point and 20 new input tests. The original 16 relation tests are included in the 480 and were counted once despite targeted reruns. Warnings concerned existing DGL/TensorBoard distutils and NetworkX deprecations. Commands, logs and return codes are in `integration_tests.json` and the referenced records.

Tests in the development directory
```bash
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/state scripts/DFG/tests scripts/DFG/experiments/tests tests \
  -k 'not test_actual_prepared_inputs_form_exactly_thirty_paired_jobs'
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/experiments/e23_pilot \
  --ignore=scripts/DFG/experiments/e23_pilot/tests/test_inputs.py
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/experiments/e23_pilot/tests/test_inputs.py -k real_frozen
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/experiments/e23_pilot/tests/test_inputs.py -k 'not real_frozen'
```
The original working tree also ran `test_formal_controller.py::test_actual_prepared_inputs_form_exactly_thirty_paired_jobs`. The existing mando environment and grammar library were used with PYTHONDONTWRITEBYTECODE=1 and 2 OMP/MKL threads. No dependencies were upgraded.

All 12 three-epoch smoke tests passed on attempt_001, with 0 failures or retries. Monotonic controller time was 1332.464 seconds. Reloaded best and last logits matched bitwise. The schema, inputs, predictions, initialization and 50-step schedule were checked individually. The three new relations with training support produced nonzero message gradients. Zero gradients for canonical relations unseen in training were recorded as expected, and no relations were removed.

The highest smoke-test peak occurred for contract-level reentrancy with E3b, at approximately 2.646 GiB allocated and 2.811 GiB reserved. On the 4 GiB device, free memory briefly fell to 17 MiB. The user confirmed that other GPU applications were closed or absent. Continue with one model at a time. An actual OOM or error stops execution without automatic CPU fallback, graph reduction or hyperparameter changes. Resource timing includes validation, saving and reloading and cannot isolate model complexity.

**20.6 Recovery rules and current execution status**

At the time of this entry, the 12 formal fold0 runs had just begun. Smoke-test F1 scores and running jobs cannot be presented as completed formal results. The formal order is contract-level reentrancy E2/E3a/E3b → contract-level access control → node-level reentrancy → node-level access control. The main log is `formal_controller.log`. Individual model logs are in `runs/<task>/fold_0/<variant>/attempt_001.log`.

The plan/seal binds this HEAD, all runtime source code, graphs, features, labels, splits, initialization, configuration, schema and evaluation roles. Successful results are reused after verification. For failures, all artifacts, reasons and attempt records are retained. Only an explicit retry after diagnosis is allowed, without resuming at an epoch checkpoint. No poorly performing fold was removed, no seed changed, no highest-F1 checkpoint selected and no last result substituted for the primary result. Section 20.7 will record the actual formal results, integrity checks and final protection of historical assets.

See `e23_pilot/README.md` for executable commands. The prepare, seal and smoke steps have succeeded and control run is in progress. Do not launch duplicate runs or rewrite initial states or plans. Report only fold0 separately for each of the four tasks. Do not average across tasks, estimate a standard deviation from one fold or claim independent testing or effectiveness across seven categories.


**20.7 Completion of the 12 formal fits and primary and supplementary results (2026-10-14, Codex)**

This entry concludes the progress update in §20.6. All four fixed fold0 tasks ran for E2/E3a/E3b. The formal controller returned returncode=0. All fits completed on attempt_001, with 0 failures or retries. Verification returned smoke=12/full=12 and independent recomputation by summarize passed. No source code, algorithms, data or numerical rules changed.

| Task | Variant | Buggy-F1 | Macro-F1 | Precision | Recall |
|---|---|---:|---:|---:|---:|
| Reentrancy (contract) | E2 | 88.8889 | 89.6057 | 100.0000 | 80.0000 |
| Reentrancy (contract) | E3a | 88.8889 | 89.6057 | 100.0000 | 80.0000 |
| Reentrancy (contract) | E3b | 88.8889 | 89.6057 | 100.0000 | 80.0000 |
| Access control (contract) | E2 | 90.0000 | 91.1538 | 100.0000 | 81.8182 |
| Access control (contract) | E3a | 90.0000 | 91.1538 | 100.0000 | 81.8182 |
| Access control (contract) | E3b | 90.0000 | 91.1538 | 100.0000 | 81.8182 |
| Reentrancy (node) | E2 | 99.7071 | 99.5997 | 99.8826 | 99.5322 |
| Reentrancy (node) | E3a | 99.6487 | 99.5195 | 99.7655 | 99.5322 |
| Reentrancy (node) | E3b | 99.6491 | 99.5191 | 99.6491 | 99.6491 |
| Access control (node) | E2 | 99.2883 | 99.3306 | 99.6429 | 98.9362 |
| Access control (node) | E3a | 99.4652 | 99.4979 | 100.0000 | 98.9362 |
| Access control (node) | E3b | 99.4652 | 99.4979 | 100.0000 | 98.9362 |

| Task | Contrast | Buggy-F1 difference (percentage points) | Macro-F1 difference (percentage points) |
|---|---|---:|---:|
| Reentrancy (contract) | E3a-E2 | +0.000000 | +0.000000 |
| Reentrancy (contract) | E3b-E2 | +0.000000 | +0.000000 |
| Reentrancy (contract) | E3b-E3a | +0.000000 | +0.000000 |
| Access control (contract) | E3a-E2 | +0.000000 | +0.000000 |
| Access control (contract) | E3b-E2 | +0.000000 | +0.000000 |
| Access control (contract) | E3b-E3a | +0.000000 | +0.000000 |
| Reentrancy (node) | E3a-E2 | -0.058377 | -0.080259 |
| Reentrancy (node) | E3b-E2 | -0.057966 | -0.080675 |
| Reentrancy (node) | E3b-E3a | +0.000411 | -0.000416 |
| Access control (node) | E3a-E2 | +0.176984 | +0.167230 |
| Access control (node) | E3b-E2 | +0.176984 | +0.167230 |
| Access control (node) | E3b-E3a | +0.000000 | +0.000000 |

Separate supplementary last-checkpoint results (BF/MF)

| Task | E2 last BF/MF | E3a last BF/MF | E3b last BF/MF |
|---|---:|---:|---:|
| Reentrancy (contract) | 88.8889 / 89.6057 | 88.8889 / 89.6057 | 88.8889 / 89.6057 |
| Access control (contract) | 86.9565 / 86.9565 | 86.9565 / 86.9565 | 86.9565 / 86.9565 |
| Reentrancy (node) | 99.7071 / 99.5997 | 99.6487 / 99.5195 | 99.6487 / 99.5195 |
| Access control (node) | 99.4652 / 99.4979 | 98.5866 / 98.6624 | 96.7185 / 96.8294 |

**20.8 Classification changes, explanations and limitations**

The three variants produced identical class predictions on both contract tasks, although probabilities changed. Reentrancy false negatives remained on `modifier_reentrancy.sol`, `reentrancy_simple.sol` and `simple_dao.sol`. Access control false negatives remained on `parity_wallet_bug_2.sol` and `phishable.sol`.

For reentrancy nodes, E3a introduced one false positive relative to E2 at node 10732 in `buggy_40.sol`. E3b corrected the E2 false negative at node 9326 in `buggy_47.sol` but introduced two false positives at `buggy_40.sol:10732` and `buggy_28.sol:17439`. Class predictions changed without an overall improvement.

For access control nodes, both E3a and E3b corrected only one E2 false positive, at node 12964 of `mapping_write.sol`. Neither corrected the three remaining false negatives. The two augmented variants produced identical best-checkpoint classes. The validation graph for this task has no STATE_DEF_USE edges, so the correction cannot be attributed to this validation node receiving a state def–use edge.

The evidence does not yet demonstrate a consistent, substantial gain. It also cannot establish that state dependencies are ineffective for these two vulnerability categories.
1. E2 already made only 5 reentrancy and 4 access control errors at the node level, creating a clear ceiling effect. Interpret differences below one percentage point alongside the error counts.
2. State def–use adds only a few constructor and pricing relations, leaving important balance or authorization checks inadequately covered. Access control contains no CALL→WRITE edges.
3. The model read the new canonical relations and updated their parameters. Augmented relations with training support had nonzero finite gradients. Registered canonical relations unseen in training were recorded separately. Zero gradients did not justify dropping folds.
4. The original HGT averages across canonical relations. New relations may alter aggregated components and training of shared parameters, allowing logits to change even in a validation file without new direct edges. This comparison cannot attribute all score changes to dependency semantics.
5. Early stopping, checkpoint selection and scoring share one validation set. Only one fold and one seed were used, precluding conclusions about between-fold variance, significance or independent test performance. File-level splitting does not eliminate existing template similarity. This iteration retained the prescribed protocol.
6. Lower last-checkpoint results for access control nodes show that training trajectories and model selection matter. Checkpoints must not be selected retrospectively to replace the primary results.

See `summary.csv`, `error_changes.csv`, `coverage_note` and each `result.json` for support, gradients, parameter updates and all probability changes. Relation support is a structural count. It cannot establish semantic validity or causal contribution.


**20.9 Final verification, resources and protection of prior assets**


All 591 distinct tests passed, with 0 failures and 0 skips. These included 480 tests in the original development directory, 1 absolute-path resource test in the original working tree, 90 core tests for the new entry point and 20 new input tests. The selectively deselected resource test was rerun in the correct original directory. The 16 relation regressions were counted only once within the 480. Warnings concerned existing DGL/TensorBoard distutils and NetworkX deprecations. No dependency was upgraded.

All 12 smoke and 12 full fits succeeded on attempt_001, without training failures, OOM, numerical errors or retries. Outputs were bitwise identical after reloading all best and last checkpoints. Independent checks recomputed 24 sets of metrics and confusion matrices, strict minimum-loss selection and early stopping. SHA digests matched for 180 artifacts in formal receipts. Across the 12 smoke/full pairs, initial SHA digests, fit seeds and 50-step schedules matched. Every value in the first three history entries agreed, confirming that formal training did not continue from the trained smoke-test states. This does not establish bitwise determinism for all GPU runs.

Read-only verification passed for all 30 paired folds from Stage C. The protected_before/after comparison covered 13710 items. Of these, 13706 files were unchanged and 4 authorized documents received append-only updates. No files were added to or removed from 6 complete prior directories. Both HEADs were unchanged. The final documentation update records the original byte prefixes and SHA digests separately in `documentation_update_phase2.json`.

Actual test commands and logs are in `integration_tests.json`. Execution commands and return codes are in `smoke_execution.json`, `formal_execution.json` and `final_validation_execution.json`. Inputs, splits, initial states, schema, forward-pass scope, scoring roles, configurations and checkpoints are all bound. Scoring did not create parameters dynamically.

The formal controller took 2211.445 seconds (36.86 minutes), including input verification, fitting, saving and reloading. The smoke controller took 1332.464 seconds. Durations from different stopping epochs cannot isolate algorithmic speed. All formal models stopped on the patience criterion. The 50-epoch limit remained unchanged.

| Task | Variant | Best/last epoch (1-based) | Parameters | Fit/verification seconds | Peak allocated/reserved GiB | Minimum device-wide free memory MiB |
|---|---|---:|---:|---:|---:|---:|
| Reentrancy (contract) | E2 | 7/14 | 4641874 | 157.71 | 2.366 / 2.584 | 40 |
| Reentrancy (contract) | E3a | 7/14 | 4650082 | 155.97 | 2.409 / 2.566 | 42 |
| Reentrancy (contract) | E3b | 7/14 | 4715746 | 159.67 | 2.646 / 2.811 | 36 |
| Access control (contract) | E2 | 8/15 | 4641874 | 122.61 | 1.775 / 1.918 | 132 |
| Access control (contract) | E3a | 8/15 | 4658290 | 125.21 | 1.837 / 1.984 | 67 |
| Access control (contract) | E3b | 8/15 | 4715746 | 126.69 | 1.968 / 2.062 | 40 |
| Reentrancy (node) | E2 | 40/40 | 4485922 | 294.01 | 1.531 / 1.660 | 417 |
| Reentrancy (node) | E3a | 31/31 | 4494130 | 220.29 | 1.560 / 1.695 | 396 |
| Reentrancy (node) | E3b | 25/32 | 4559794 | 214.80 | 1.720 / 1.861 | 203 |
| Access control (node) | E2 | 21/28 | 4559794 | 116.68 | 1.062 / 1.148 | 932 |
| Access control (node) | E3a | 13/20 | 4568002 | 95.42 | 1.087 / 1.168 | 912 |
| Access control (node) | E3b | 13/20 | 4592626 | 95.44 | 1.125 / 1.225 | 848 |

**20.10 Final documentation, artifacts and outstanding work**

The remaining 78 fits and stopping point

This batch completed 12 fits. The other 78 do not run automatically. Verification of the computational entry point and batch resource and reload checks supports preparation of the remaining 26 paired folds × 3 models. However, **the sealed control plan permits only the 12 fold0 fits for the four tasks**. Reinvoking the current run command will not execute the 78 fits. The next batch requires separate outputs and a separate plan referencing the same frozen folds, with sealed initial states for all three variants, schema and support audits per fold. Preserve the original plans and receipts.

The 4 GiB device had little free memory at times. Continue with one model at a time and preflight checks per fold. An actual OOM stops execution without automatic changes to graphs or hyperparameters. Consider sparse coverage and the limited error changes in deciding whether full K-fold evaluation is warranted. No support expansion, modifier or control dependencies, or model changes were introduced to improve scores in this iteration. Earlier E0/E1 results are historical references and cannot be described as strictly paired with the current E2/E3a/E3b results.

**Artifacts and actual commands**

The primary output directory is `/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/paper_kfold/e23_pilot_v1/`.
It contains plan.json/seal, input_manifest.json, initialization, smoke, runs, summary.csv, last_summary.csv, paired_deltas.csv, error_changes.csv, report.json/md, fresh_initial_replay_audit, coverage_note and protected_after.
Codex appended the full file changes and rationale to §20 of training_changes and to HANDOVER in both working trees.

Use the following commands only to verify and inspect completed results.
```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONPATH="$PWD"
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -B -m scripts.DFG.experiments.e23_pilot.control verify
python -B -m scripts.DFG.experiments.e23_pilot.control summarize
```

Both commands were run successfully. The seal binds the current HEAD and source code. A later archive commit may cause the earlier plan to reject HEAD drift as intended. Do not modify the old seal to accommodate it. No dependencies were installed before or after execution. Source graphs, labels and folds remained unchanged. No new compiler was executed and full K-fold evaluation was not started.

## 21. Stage H1 | Separate batch for complete E2/E3b cross-validation (2026-10-14, Codex)

**21.1 Authorized scope, version verification and minimal integration**

This entry follows §20 and the Stage G Git archive follow-up. Prior experiment records remain unchanged. The user authorized E2/E3b evaluation on all fixed folds for two vulnerabilities at two levels of granularity, with the E3a initial states and H2 plan retained and work to stop after H1. At the time of writing, formal H1 GPU fitting had not started. Section 21.7 will record the completed results.

The development working tree `ge-sc-llm-ddg-v11` was at HEAD `44e7337bb7b47738bc49a947ed5625809f7f006a`. The original `ge-sc-llm` working tree was at HEAD `7fce3dde322f4a165c4b5ccff89d3839befdf7a6`. The GitHub branch `ddg-v1.1-correctness` was also at 44e7337, with `IMPLEMENTATION_REPORT.md` matching the local copy. Stage G training used HEAD `c311c93927138f3fab3aab94b9afa6e63c90269e`. All 75 sealed runtime source digests matched the current files. Subsequent commits concerned archiving and read-only verification. A change in HEAD alone does not justify retraining, nor does it remove the need to verify source code and inputs. No pull, reset, migration or changes to prior seals occurred.

All new logic resides in `scripts/DFG/experiments/e23_cv/` and artifacts in `artifacts/paper_kfold/stage_h1_v1/`. This directory sits alongside e23_pilot so that the previous recursive runtime_hashes scan does not alter the Stage G source inventory. The original DDG/state algorithms, HGT, tokenizer, graphs, labels, features, folds and training code remain unchanged. Both working trees received append-only updates to the existing training change log and HANDOVER. The initial `protected_before.json` covers 14253 files and 7 complete earlier directories.

**21.2 New files and rationale**

- `__init__.py` identifies the H1 batch version and permitted variants.
- `prepare.py` reads the original frozen folds and uses the original seed formula to create 30 untrained three-variant chains. For fold0, it checks each initial tensor, supervision mask and relation support count against Stage G and records reuse receipts. The remaining 26 folds retain all initial states for E2/E3a/E3b.
- `control.py` creates a new plan/seal, schedules 52 new fits, reuses 8 results, enforces sequential execution with one worker and checks task completeness. A separate fixed H2 plan contains 30 entries with execution_authorized=false. The old controller is unchanged.
- `worker.py` retains the Stage G worker, adding fold/batch identity, selection of the corresponding sealed initial state, rejection of new E3a/smoke/fold0 fits and a check for existing compute processes before CUDA use. The original Stage G objects still provide make_model, Supervision, fit and checkpoint. See `WORKER_PROVENANCE.json` for the original worker SHA and integration changes.
- `report.py` reuses the original per-model verification and adds per-fold results, equally weighted means, sample standard deviations, paired differences, confusion matrices, pooled OOF results, changes in errors and probabilities, and a separate historical E0/E1 comparison.
- `tests/test_h1.py` checks matrix completeness, seeds, all actual frozen folds, exclusion of H2 and fold0 retraining, preservation of numerical training routines, stopping and explicit retries after failure, statistical conventions and identity mismatches.
- `README.md` documents runnable commands, recovery behavior and outputs. `H2_EXECUTION_PLAN.md` describes the scope of subsequent approval and full ablation requirements.

This integration concerns scheduling and statistics. No edges, types or model parameter structures were added to improve scores. The allowed variants retain their existing Stage G relation parameter implementation.

**21.3 Fixed matrix, initialization and scoring**

The complete three-variant matrix requires 2×(5+10)×3=90 fits. This total follows from the experimental design and is not specified in the paper. Stage G completed 12 fits. H1 adds 26 each for E2 and E3b, totaling 52 new fits, and reuses 8 fold0 results to obtain 60 results. The remaining 26 E3a fits for H2 were outside this run. The four tasks proceed in order from contract-level reentrancy to contract-level access control, node-level reentrancy and node-level access control. Each fold runs E2 before E3b, releasing one worker before starting the next.

The fixed seed is 1. The prior formulas remain base=10000+fold+(1000 for contracts, 0 otherwise), pair=base+77 and fit=base+1000000. These are prescribed random states for each fold and do not constitute additional seed replicates. The fresh E2→fresh E3a→fresh E3b chain contains no optimized weights. Shared node types and canonical relations are aligned semantically. STATE_DEF_USE matches between E3a/E3b, and new relations are independently reproducible. Each formal fit restores the fixed fit random state without loading trained smoke-test weights.

The paper_kfold protocol retains full fixed-graph forward passes, node masks or contract file supervision, the original learning rate schedule, patience 7, delta 0.001 and a 50-epoch limit. Best strictly minimizes validation loss. Last is saved and reported separately. All primary results are CV validation scores, with the same validation fold used for selection and scoring. Node metrics remain defined on HCG nodes. Pooled OOF results and equally weighted fold means are separate. Neither constitutes an independent test.

**21.4 Verification, recovery and resource rules**

The separate plan/seal binds the current HEAD and runtime source code, graphs, labels, features, folds, initialization, schema, relation directions, fold-level support, configuration, forward-pass scope, scoring roles and previous receipts. Successful results are reused after verification. Failure preserves previous attempts and logs and stops execution. Only an explicit single-model retry after diagnosis is permitted. Training does not resume from an epoch checkpoint. Poorly performing folds remain unchanged. Global and batch locks enforce mutual exclusion, and existing GPU compute processes are checked. No automatic OOM retry, graph reduction, hyperparameter change or CPU fallback is allowed. As in Stage G, each fit records peak allocated and reserved memory, minimum device-wide free memory, elapsed time and gradients.

Before training, 607 distinct tests passed, comprising 480 original development regressions, 110 tests of the earlier entry point, 16 new H1 checks and 1 absolute-path resource test in the original working tree. There were 0 failures and 0 skips. The single test deselected in the development suite was run in the original directory. Warnings concerned existing DGL/TensorBoard distutils and NetworkX deprecations. No dependencies were upgraded. All commands and logs are recorded in `integration_tests.json` and `original_resource_test.json` in the new batch.

**21.5 Comparison with the original baselines**

In the earlier Stage C, E0 used the authors’ HCG and E1 added the initial scalar DDG. The new E2 uses the corrected v1.1 scalar DDG. E3b adds state def–use and two ordering relations. Receipts, predictions and configurations for the 30 original E0/E1 paired folds were verified for a separate historical comparison on identical folds. The earlier initialization algorithm differs from this batch’s three-variant chain. Equality of shared parameters across batches has not been established. Historical E0/E1 and new E2/E3b results therefore cannot be pooled as a single strictly paired ablation. The controlled pairs in this batch are E2/E3b.

**21.6 Work not performed**

At the time of this entry, CPU initialization and the reuse audit were in progress. The 52 formal fits had yet to begin. There was no new H2 training, additional seed, full seven-category run, nested/narrow evaluation, new relation or semantic repair. No commit or push was made. At completion, record actual completion and failure counts, `H1_RESULT_REPORT.md`, protection of historical assets and an assessment of whether H2 is warranted. A fold0 result cannot establish a conclusion across all folds.

**21.7 H1 completion and frozen artifact verification (2026-10-14, Codex)**

Following the prelaunch record in §21.6, all 52 authorized new fits completed. Together with 8 reused E2/E3b fold0 results from Stage G, this gives 60 formal results. The four tasks ran sequentially in the order contract-level reentrancy, contract-level access control, node-level reentrancy and node-level access control. Each task passed verification before the next began. All new fits used attempt_001, with 0 failures, 0 retries, 0 OOMs and 0 stops due to nonfinite loss. There was no retraining to select scores, change of seed or fold, removal of files or edges, graph reduction or CPU fallback. H2 added 0 E3a fits. Only the 26-fit follow-up plan and untrained E3a initial states for all 30 folds were retained.

The final `control verify` returned new_complete=52, stage_g_reused=8 and total_complete=expected_total=60. The independent `summarize` step recomputed all 120 sets of best/last metrics and confusion matrices, historical E0/E1 results, OOF coverage and identities. All return codes were 0. Reloaded best and last outputs agreed for all 60 models. Training and scoring created no parameters. The seal still covers 82 source digests and 684 fixed assets. The DDG/state logic, HGT, tokenizer, labels, graphs, splits, initialization algorithm and numerical training rules are unchanged.

All 75 original Stage G runtime source files match the current versions. Reconstruction checks passed for 12 fold0 initial tensor sets. This round used only the 8 formal E2/E3b results and reserved the 4 E3a results for H2. All previous seals and results remain intact. GitHub verification results, both working tree HEADs and runtime binding evidence were saved. No commit or push occurred.

**21.8 Primary and supplementary results**

The primary result still uses the best checkpoint at the strict minimum validation loss under CV validation. Node metrics use HCG nodes. Values are equally weighted fold means. Differences are in percentage points and SD denotes sample standard deviation.

| Task | E2 BF1 / MF1 | E3b BF1 / MF1 | Paired ΔBF1 ± SD | BF1 gains/ties/declines |
|---|---:|---:|---:|---:|
| Reentrancy (contract) 5 folds | 95.0140 / 95.0549 | 95.0140 / 95.0549 | 0.0000 ± 0.0000 | 0/5/0 |
| Access control (contract) 5 folds | 91.5628 / 92.0657 | 91.5628 / 92.0657 | 0.0000 ± 0.0000 | 0/5/0 |
| Reentrancy (node) 10 folds | 96.0772 / 95.9052 | 96.2460 / 96.0506 | +0.1688 ± 0.2766 | 6/1/3 |
| Access control (node) 10 folds | 96.1983 / 96.9983 | 96.3495 / 97.1228 | +0.1512 ± 0.3606 | 4/4/2 |

Between-fold BF1 SDs for E2/E3b were 4.1596/4.1596 for contract-level reentrancy, 2.1697/2.1697 for contract-level access control, 10.0686/10.0700 for node-level reentrancy and 6.3884/6.1694 for node-level access control. A score of 99 in most folds does not justify reporting an overall score of 99. Difficult folds lower the aggregate result and contribute to substantial variance.

Last-checkpoint BF/MF results are reported separately and do not replace the primary results. Contract-level reentrancy changed from 90.2265/90.1307→90.2265/90.1307, contract-level access control from 86.9065/86.8342→86.1731/85.9480, node-level reentrancy from 96.8949/97.0180→96.8440/97.0590 and node-level access control from 96.0416/96.8437→94.7358/95.8352. Last-checkpoint BF1 for access control nodes fell by 1.3058 pp, precluding claims of greater stability over the full training trajectory. Pooled OOF results are reported separately. They neither replace the equally weighted mean nor constitute an independent test.

**21.9 Prediction changes, challenging files and relation support**

Best-checkpoint class predictions were identical across both variants for both contract tasks. Only probabilities changed. For reentrancy nodes, the best checkpoint corrected 31 errors and introduced 17, a net reduction of 14. For access control it corrected 13 and introduced 3, a net reduction of 10. Classes changed for only 48/12036 and 16/7710 nodes respectively. Most other changes concerned probabilities.

Reentrancy fold8 BF1 changed from 67.5236 to 67.6370. The 275 errors in `buggy_18.sol` and 58 errors in `buggy_36.sol` were unchanged. The improvement came from one fewer false negative in `buggy_42.sol`. Access control fold7 changed from 79.1252 to 80.0805. The 94 false positives in `buggy_18.sol` were unchanged, while other files had 6 fewer false positives. These error counts refer to frozen author labels. They cannot establish that those labels are wrong. This training did not resolve the previously identified annotation context issues.

The E3b totals for STATE_DEF_USE / STATE_ACCESS_ORDER / EXTERNAL_CALL_BEFORE_STATE_WRITE were 6/847/547 for contract-level reentrancy, 3/829/547 for node-level reentrancy, 11/33/0 for contract-level access control and 4/16/0 for node-level access control. Training and validation support counts were exported for every fold. Folds without support were retained. The 1120 model × augmented canonical relation records included the original DATA_DEF_USE. All 1091 records with training support showed finite nonzero gradients. The 29 records without training support had no gradients and were retained separately. Parameter updates include weight decay and cannot establish data gradients alone. Actual msg/attention/priority gradients were checked in every epoch.

This establishes that new relations entered training beyond storage in graph files. It does not establish semantic completeness or causal contribution. The limited set of 17 state def–use edges mainly concerns constructors and pricing and does not fully cover balances, permission guards or modifiers. Access control has no CALL→WRITE edges. H1 compares the combined set of new relations and cannot separate contributions by group.

**21.10 Historical comparison with the original E0/E1 baselines**

Verification covered receipts for all 60 models in the 30 original Stage C paired folds, matching files, nodes, targets, splits and numerical configurations. The following values are mean best-checkpoint BF1/MF1.

| Task | Historical E0 | Historical E1 | Current E2 | Current E3b |
|---|---:|---:|---:|---:|
| Reentrancy (contract) | 94.1593/94.3452 | 93.5157/93.6245 | 95.0140/95.0549 | 95.0140/95.0549 |
| Access control (contract) | 93.5590/93.8316 | 93.5590/93.8316 | 91.5628/92.0657 | 91.5628/92.0657 |
| Reentrancy (node) | 96.0580/96.0088 | 96.0740/96.0107 | 96.0772/95.9052 | 96.2460/96.0506 |
| Access control (node) | 95.9723/96.8764 | 95.8130/96.7384 | 96.1983/96.9983 | 96.3495/97.1228 |

The earlier semantic-paired-native-xavier-v1 initialization differs from the current state-forward/triple-chain method. Identical shared parameters across batches have not been established, restricting the earlier data to historical references on the same folds. Only E2/E3b form strict pairs within this batch. Contract-level access control BF1 fell approximately 1.9962 pp below historical E0/E1. This decrease must be retained and precludes a claim of uniformly outperforming the baselines.

**21.11 Resources, supplementary files, tests and locations**

The formal controller took 10564.2432 seconds (approximately 2.93 hours) on a monotonic clock, including verification, startup, saving and reloading. The 52 new fits totaled 8791.6400 seconds of recorded fit time. Contract-level reentrancy fold1/E2 encountered GPU memory contention under Windows and took 656.4475 seconds. Device-wide free memory fell to 14 MiB. GameViewerServer had allocated approximately 916 MiB of dedicated GPU memory. The user indicated that they would close it. Speed later recovered, but process termination was not independently confirmed. No application was closed on the user’s behalf and no model was restarted. Varying system load and early stopping epochs preclude a fair comparison of algorithmic speed.

The batch directory `scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/` includes the following read-only postprocessing scripts.
- `analyze_h1_results.py` independently checks node and file identities and recomputes metrics, per-file error corrections, probability changes, canonical relation gradients across the complete history and per-fold resource statistics. It does not load trained models.
- `render_h1_report.py` rendered verified CSV/JSON files into the original Chinese `H1_RESULT_REPORT.md`. A syntax check detected one quoting and code-block escaping issue in a report string and passed after correction. Training source files were untouched and no model was rerun.
- `verify_protected_after.py` verifies 14253 existing assets, 7 complete prior directories, both HEADs and original prefixes of 4 documents. It writes only the audit JSON for the new batch.

All 607 distinct tests passed, with 0 failures and 0 skips. The 16 repeated H1 checks were counted once. Numerical training code was sealed after testing and remained unchanged during training. No dependencies were upgraded. Warnings concerned existing DGL/TensorBoard distutils and NetworkX deprecations. Postprocessing syntax checks, independent metric assertions and all reload checks passed. See `protected_after.json` for final verification of historical assets and directories and `documentation_phase2.json` for append SHA digests of the 4 documents.

Primary deliverables include `H1_RESULT_REPORT.md`, `H2_EXECUTION_PLAN.md`, `summary.csv`, `last_summary.csv`, `fold_statistics.csv`, `last_fold_statistics.csv`, `paired_deltas.csv`, `paired_statistics.csv`, `pooled_oof.csv`, `oof_predictions.json`, `error_changes.csv`, `file_error_analysis.csv`, `prediction_change_summary.csv`, `enhancement_support.csv`, `canonical_support.csv`, `gradient_support_detail.csv`, `resource_folds.csv`, `baseline_*`, `historical_baseline_deltas.csv`, `analysis.json`, `postprocessing_checks.json`, the plan/seal and receipts for each fold. All original Stage G artifacts and logs were retained.

**21.12 Conclusions, limitations and stopping point**

The best checkpoints showed no contract-level gains and small average node-level gains. Some folds declined, last-checkpoint performance deteriorated and challenging files showed no improvement. These findings establish neither consistent general improvement nor significance or generalization to an independent test set. Limitations include a single seed, reuse of validation data for selection and scoring, existing template similarity, historical labeling context, limited semantics and the absence of independent human review or new solc compilation checks. No claim of a complete Solidity DDG is warranted.

For a complete ablation, review the sealed plan and consider finishing the 26 H2 E3a fits to distinguish the contribution of state def–use from the combined contribution of the two ordering relations. No improvement is presumed. This iteration did not run H2, extend to seven categories, add seeds or expand state or reverse relations. Work stopped at the H1 report as requested.

Read-only verification in the development working tree under mando
```bash
export PYTHONPATH=/home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -B -m scripts.DFG.experiments.e23_cv.control verify
python -B -m scripts.DFG.experiments.e23_cv.control summarize
python -B scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/analyze_h1_results.py
```
If a subsequent archive commit changes HEAD, retain the old seal and conduct a separate read-only archive identity check.


## 22. Stage H2 | Integration and formal execution of the full E3a ablation (2026-10-15, Codex)

**22.1 Scope and preservation of historical records**

The user explicitly authorized 26 new formal E3a fits. The four Stage G fold0 results were to be reused and combined with the 30 existing results each for H1 E2/E3b, yielding 90 results. Scope was limited to reentrancy and access control with 5 contract folds and 10 node folds. Seeds, graphs, labels, 512-dimensional inside_token features, HGT, initialization and training computations were frozen. No retraining of E2/E3b, repetition of the oracle or full coverage review, extension to the other five categories, additional seed or independent test was authorized.

The current development tree HEAD was `cef8fb9bac5f855d657b7d72a04d650f03465469` and H1 training HEAD was `44e7337bb7b47738bc49a947ed5625809f7f006a`. The H1 report, reserved H2 plan, task/fold manifests, initial states and G receipts were reviewed. H1-specific read-only archive verification reused `scripts/verify_h1_archive.py` without modifying earlier seals or treating commit ancestry as evidence of content identity. Digests matched for all 82 H1 runtime source files and 684 frozen H1 assets. All 60 H1 results passed verification. The previous `h2_plan.json` retains execution_authorized=false. The new H2 plan records this authorization separately.

**22.2 New files and minimal integration**

The new directory is `scripts/DFG/experiments/e23_h2/`.
- `__init__.py` defines the H2 version and constants for the new artifact directory.
- `archive.py` invokes the read-only H1 archive verifier. It checks the file SHA, tensor digest, kind, optimizer_steps=0, task/fold/graph identity, records of shared parameter alignment and fit_seed for 30 saved initial states, as well as the four Stage G E3a fold0 receipts. It does not reinitialize models.
- `control.py` provides a separate plan/seal, fixed order for 26 new fits, read-only references to four fold0 results, task verification, two locks for sequential execution, reuse of successes and preservation of failures with explicit retries.
- `worker.py` derives from the lightweight H1 worker, changing only the E3a allowlist, batch binding and calls for initial-state checks. It reuses e23_pilot.make_model, Supervision, fit and checkpoint directly without rewriting the epoch loop. See `WORKER_PROVENANCE.json` for differences.
- `report.py` independently recomputes metrics for all three variants from frozen graph labels and predictions. It aligns records using dictionaries keyed by file/node identity, exports cohort and source SHA and rejects missing, duplicate or mixed scoring identities. Best and last results are separate, as are OOF results and equally weighted fold means.
- `tests/test_h2.py` covers the required scheduling behavior, incorrect initial states, protection against overwriting history, identity alignment, failure recovery and successful result reuse.
- `README.md` provides actual commands, log locations and limitations.

The H1 worker allowlist, prior plans and reports, DDG/state semantics, HGT, tokenizer and original training scripts are unchanged. All major additions reside in the new H2 directory. The earlier G initial states lack an explicit fold field and an embedded initialization audit object. Verification therefore used the original sealed fold0 manifest and external audit bindings. Subsequent H1 folds must contain both an explicit fold and an embedded audit, preserving identity checks for those folds.

**22.3 Configuration verification and clarification of the previous description**

Section 2 of the earlier H1 report summarized all training using the contract-level configuration. This does not imply that node tasks used the same learning rate. The actual manifests and effective configurations specify the following.
- Contract tasks use initial_lr=0.0005, OneCycle max_lr=0.01, div_factor=20 and weight_decay=5e-6.
- Node tasks use initial_lr=0.0002, max_lr=0.005, div_factor=25 and weight_decay=0.
Both use a 50-epoch limit, patience=7, delta=0.001, strict minimum validation loss for saving best, separate reporting of last, and the original Adam/OneCycle setup and steps per epoch. H2 inherits each complete task manifest without imposing uniform values. This clarifies the wording of the earlier report and leaves the training configuration unchanged. The original H1 report remains intact.

All scoring uses paper_kfold CV validation. The same validation fold serves selection, early stopping and scoring. Node metrics remain defined on HCG nodes. Pooled OOF scores do not constitute an independent test.

**22.4 Tests and launch criteria**

The existing mando environment ran the following command.
python -B -m pytest -q -p no:cacheprovider scripts/DFG/experiments/e23_h2/tests scripts/DFG/experiments/e23_pilot/tests/test_training_integration.py scripts/DFG/experiments/e23_pilot/tests/test_model.py

The run yielded 71 passes, 0 failures, 0 skips and 4 existing DGL distutils deprecation warnings. Coverage included actual saved initial states, safeguards against incorrect graphs/labels/features/schema, numerical agreement in training, independence of training gradients from validation labels, checkpoint bindings and the absence of automatic retries after scheduling failures. The real smoke tests for all four tasks were not repeated. Synthetic tests were excluded from formal scores.

The new directory `scripts/DFG/experiments/artifacts/paper_kfold/stage_h2_v1/` contains a separate plan/seal, `archive_audit.json`, `fold0_reuse_audit.json` and integration_tests logs. The seal covers 89 runtime source files and 1525 fixed assets, preserving historical plan authorization values. Before launch, the RTX 3050 Laptop GPU with 4 GiB had no other CUDA compute processes. Windows processes still share GPU memory. Actual peaks and minimum free memory are recorded per fit. Approximately 859 GiB of disk space was available.

The 26 formal E3a fits have begun. They run sequentially through contract-level reentrancy folds 1–4, contract-level access control folds 1–4, node-level reentrancy folds 1–9 and node-level access control folds 1–9. This launch entry makes no prediction about results. Sealed sources must remain unchanged and no Git commit is to be made during execution. Each task must pass verification before the next begins. Final results and any failures or retries will be recorded separately.


**22.5 Formal completion and protection of prior results (2026-10-15, Codex)**

All 26 new E3a fits completed across contract-level reentrancy folds 1–4, contract-level access control folds 1–4, node-level reentrancy folds 1–9 and node-level access control folds 1–9. Each used attempt_001, with 0 failures, 0 retries and 0 OOMs. All four tasks passed completeness checks in sequence. The four Stage G E3a fold0 results were referenced without retraining after verification of initial states, configurations, graphs and receipts. The final E3a count was 30, bringing the total with existing H1 E2/E3b results to 90 formal results. The file `execution.json` records complete. Verification returned new_complete=26/stage_g_reused=4/total_complete=30 and summarize returned 0.

Primary results were independently recomputed from frozen labels and exported predictions. Records were aligned by task/cohort/file/original_graph_node_id with an additional source SHA. All 90 results have complete best/last artifacts and passed reload verification. Alignment did not depend on CSV row order or pool files by name. Higher F1 did not determine checkpoint selection. All results are CV validation scores. Pooled OOF results and equally weighted fold means are separate. Node scoring still uses HCG nodes.

**22.6 Complete primary best-checkpoint results for the three variants**

| Task | E2 BF1/MF1 | E3a BF1/MF1 | E3b BF1/MF1 | E3a−E2 BF1 | E3b−E3a BF1 |
|---|---:|---:|---:|---:|---:|
| Reentrancy (contract) 5 folds | 95.0140/95.0549 | 95.0140/95.0549 | 95.0140/95.0549 | 0 | 0 |
| Access control (contract) 5 folds | 91.5628/92.0657 | 91.5628/92.0657 | 91.5628/92.0657 | 0 | 0 |
| Reentrancy (node) 10 folds | 96.0772/95.9052 | 96.0388/95.8613 | 96.2460/96.0506 | −0.0384pp | +0.2072pp |
| Access control (node) 10 folds | 96.1983/96.9983 | 96.2631/97.0592 | 96.3495/97.1228 | +0.0648pp | +0.0865pp |

For node-level E3a−E2 BF1 differences, reentrancy had SD 0.2093 and 3/3/4 gains/ties/declines. Access control had SD 0.3399 and 3/5/2. For E3b−E3a, reentrancy had SD 0.3282 and 6/2/2, and access control had SD 0.2248 and 3/6/1. Both contract-level tasks tied in all 5 folds for every contrast. Independent exports cover fold-level BF/MF/P/R, confusion matrices, means and sample SDs, all three contrasts and pooled OOF results. Fold SDs cannot be interpreted as variance across independent seeds.

E3a adds only STATE_DEF_USE. The results cannot establish consistent gains for both categories. The small reentrancy gains observed in H1 came mainly from the subsequent contrast adding both ordering relations together. Access control improved slightly in both comparisons but contains no call→write edges, so a benefit from call dependencies cannot be claimed. Relation parameter counts, aggregation and optimization trajectories change together. The ablation cannot isolate a causal effect of semantics.

**22.7 Last checkpoints and error changes**

Mean E3a last-checkpoint BF1/MF1 values were 90.2265/90.1307 for contract-level reentrancy, 86.1731/85.9480 for contract-level access control, 96.9309/97.0638 for node-level reentrancy and 96.0594/96.8393 for node-level access control. The reentrancy node E3a−E2 last BF1 difference was +0.0360 pp, opposite to the best difference of −0.0384 pp. Access control increased by +0.0178 pp while MF1 fell by −0.0044 pp. The E3b−E3a last BF1 differences were −0.0869 pp and −1.3236 pp respectively. For access control contracts, E3a/E3b last scored 0.7333 pp below E2. Last cannot replace the frozen primary rule selecting best by minimum validation loss.

At the contract level, all 142/114 best-checkpoint probabilities changed while classes remained unchanged. For node-level E3a−E2 best predictions, reentrancy corrected 12 errors and introduced 14, changing 26/12036 node classifications. Access control corrected 9 and introduced 5, changing 14/7710 classifications. For E3b−E3a best, reentrancy corrected 30 and introduced 14, changing 44 classes. Access control corrected 9 and introduced 3, changing 12 classes. Changes were primarily in probabilities. Changes distant from the added edges cannot be directly attributed to local dependency semantics.

On challenging files, the three best checkpoints produced identical discrete predictions. Reentrancy retained 275 errors in `buggy_18.sol` and 58 in `buggy_36.sol`. Access control retained 94 errors in `buggy_18.sol` and 42 in `buggy_26.sol`. The 6 E3a corrections in access control fold7 came from 4 other files, with none in `buggy_18.sol`. New CSV files preserve the file distribution and original node_id details. Cohort and source SHA distinguish identically named files. This iteration did not relabel, remove or comprehensively reaudit these files.

**22.8 Support, resources and verification**

The four fixed task graphs contain 6/11/3/4 STATE_DEF_USE edges respectively. The validation splits lack these edges in 8/10 and 7/10 folds of the two node tasks. Every fold has training support when aggregated by relation name. This does not guarantee training instances for every canonical relation. Among 1605 augmented canonical gradient records across the three variants, including the original DATA_DEF_USE, all 1564 records with training support showed nonzero finite gradients. The 41 unsupported records were retained separately. There were 0 nonfinite records. This verifies computational integration without establishing semantic completeness or general benefit.

Recorded fit times for the 26 new fits totaled 4296.9452 seconds. Monotonic controller time was 5521.9853 seconds (approximately 1.53 hours including startup, verification, saving and reloading). Across new fits alone, peak allocated memory was 2466.5654 MiB, peak reserved memory was 2628 MiB and minimum device-wide free memory was 54 MiB. The resource table for all 90 results includes lower free-memory values from previous batches. Windows GPU contention slowed the first fit. The user indicated that they would close unnecessary programs. No process was closed on their behalf, no fit restarted and no parameter changed. Program exits were not independently confirmed. Differences in system load and stopping epochs prevent fair speed comparisons.

All 71 required tests passed, with 0 failures or skips and 4 existing DGL deprecation warnings. The four real task smoke tests, full DDG semantic tests, solc compilation and oracle checks were not repeated. No dependencies were upgraded. After training, only read-only verification, metric recalculation and report generation were performed. Sealed computational source code remained unchanged. See `stage_h2_v1/protected_after.json` for final asset and documentation append checks and `delivery_manifest.json` for the delivery index.

**22.9 Postprocessing files and deliverables**

The new stage_h2_v1 artifact directory adds `render_reports.py` and `interpretation.md` to render verified CSV/JSON data into the original Chinese `H2_RESULT_REPORT.md` and `E2_E3_COMPLETE_ABLATION_REPORT.md`. These files serve reporting only. The H1 file `baseline_statistics.csv` was copied read-only to `historical_baseline_statistics.csv` after verification of its prior delivery SHA. See `historical_reference_provenance.json` for provenance. Earlier E0/E1 results are historical references only. Different cross-batch initialization precludes treating them as jointly initialized controls for E2/E3a/E3b.

Primary artifacts include an independent plan/seal, archive and four-fold0 reuse audits, 26 complete fits, summary/last_summary, three_variant_best/last, fold_statistics/last_fold_statistics, paired_deltas/paired_statistics, pooled_oof, oof_predictions, error_changes, file_error_analysis, prediction_change_summary, enhancement_support, gradient_support_detail, resource_folds, report.json, two reports, README, and execution and test logs. All 90 formal results passed identity, input, checkpoint and prediction checks. Historical plan seals, H1/G artifacts and the previous reserved H2 value execution_authorized=false were preserved. No pull, checkout, reset, commit or push occurred.

Actual read-only verification commands in the existing mando environment at the current development HEAD
~~~bash
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONPATH=$PWD
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
python -B -m scripts.DFG.experiments.e23_h2.control verify
python -B -m scripts.DFG.experiments.e23_h2.control summarize
~~~
The 26 formal fits had already completed through run in the same module. No retraining or resealing is needed. If subsequent archiving changes HEAD, verify the archive separately in read-only mode without modifying the old seal.

**22.10 Conclusions and stopping point**

Current evidence most strongly supports a limited investigation of ordering mechanisms. Small gains occurred in node-level best results, but some folds did not improve, last results declined and central challenging files remain unresolved. STATE_DEF_USE alone has very sparse coverage and no evidence of consistent gains. A future task should examine changed nodes and difficult contexts and prespecify separate contrasts for the two ordering relations and controls for parameter and connection counts. Evidence remains insufficient for permission guards and modifiers, independent seeds and independent evaluation. None of this follow-up research was run automatically.

Work stopped after completing the 26 new fits requested by the user, verifying 30 E3a results and completing the full three-variant ablation with 90 results. There was no E2/E3b rerun, extra seed, seven-category extension, new graph relation or new model. Codex performed the modifications, execution and analysis.


## 23. Stage I capability inventory and frozen-weight state-message diagnostics (2026-10-19, Codex)

**23.1 Authorization, scope and working trees**

This phase implemented the previously recommended step 1 (capability inventory, identifiers and entry-point constraints) and step 2 (reuse of evidence and fixed-checkpoint diagnostics). The development working tree ge-sc-llm-ddg-v11 began at HEAD 021a6f55. The original working tree ge-sc-llm began at HEAD f3dfc179. The user's existing edits to auto_version_solc.py were preserved. No pull, checkout, reset, commit or push occurred. The new implementation resides in `scripts/DFG/experiments/stage_i_diagnostics/`, with results stored separately. DDG/state semantics, HGT, the tokenizer, graphs, labels, splits, training rules and historical checkpoints were unchanged. This phase added no modifier support, control dependencies, reverse relations or formal training.

In the current notation, E2 denotes the corrected scalar DDG, E3a = E2 + STATE_DEF_USE, and E3b = E3a + two order relations. The E2/E3 identifiers in the original high-level design refer to other stages in the long-term plan. Distinguish them from the current Stage G/H matrix.

**23.2 New files and implementation rationale**

- CAPABILITIES.md enumerates current capabilities, conservative fallback behavior and remaining gaps. ENTRY_POINTS.md and modifier_scope.md clarify entry points and limits on modifier support.
- entry_validation.py provides explicit checks outside the existing execution path. The earlier graph_utils preserves direction only for DATA_DEF_USE. Stage F/e23_pilot preserves all four forward augmentation relations. The new checks reject state graphs routed into legacy code, unknown augmentation relation prefixes and missing metadata, while retaining normal CFG/CG relations. They cannot globally intercept direct execution of old training scripts or replace existing SHA, label, feature, schema and receipt checks.
- evidence.py reuses Stage F semantic and projection sidecars and H2 predictions to link static evidence by cohort, source SHA and original node ID. It neither rebuilds graphs, infers the nearest source line nor reassesses labels.
- interventions.py reuses the earlier diagnostic instance wrapper. Within the original attention and multi_update_all path it zeros selected canonical relation messages before applying the original cross-relation mean. It retains the denominator, nodes, edges, parameters and schema. Only the three state and order relations are affected. DATA_DEF_USE is preserved.
- common.py/run.py uses a separate plan and seal, reads historical manifests and receipts, checks them on the CPU and loads models serially in a single CUDA worker. Evaluation uses eval and no_grad without an optimizer or backward pass. The normal wrapper output and output after restoration must match the native output bit for bit. Checks cover weights, parameter objects, graphs, labels, features, schemas and gradient state. Successful results are reused after binding them to the plan, job and source receipt. Failed attempts are kept without unlimited automatic retries.
- aggregate.py and its tests independently recompute fold-wise and pooled scores and error changes from exported predictions. The sealed implementation incorrectly bound the scoring role. A separate aggregate_stage_i.py in the artifact directory corrects that binding while preserving the original file. A diff and source SHA are included. Metric formulas and predictions remain unchanged.
- The artifact scripts analyze_messages.py and join_prediction_context.py link canonical relation messages, frozen support counts, static context and predictions in read-only mode. Aggregate norms cannot identify causal contributions at individual nodes.

**23.3 Static evidence and provenance limitations**

Additional E3b relations by task are listed in the order STATE_DEF_USE/STATE_ACCESS_ORDER/EXTERNAL_CALL_BEFORE_STATE_WRITE.
The counts were 6/847/547 for reentrancy contracts, 11/33/0 for access control contracts, 3/829/547 for reentrancy nodes and 4/16/0 for access control nodes.
All 7 state def–use edges in the two node tasks came from constructors. Of 17 in the contract graphs, 12 came from constructors and 5 from pricing functions. Nodes recur across granularities, so these numbers cannot be summed as independent evidence.

Of the 439 reentrancy node errors at E2 best checkpoints, 422 (96.13%) were outside the potential two-layer influence of the added relations. Only 17 of the 1338 nodes within that region were errors. Among 575 nodes gaining new upstream node identities, only 4 were misclassified. In access control, E2 correctly classified all 37 potentially affected nodes and the 1 node with new context. All 206 errors fell outside the region. Added relations therefore overlap little with the main errors. Reachability alone establishes neither use nor causal benefit. Prior reachability also cannot establish redundancy of a new relation type.

The difficult files in the node tasks remained buggy_18/buggy_36 for reentrancy with 275/58 errors, and buggy_18/buggy_26 for access control with 94/42 errors. Inheritance-related causes accounted for around 54%–62% of recorded function fallbacks and modifiers for around 9%–14%. These percentages describe the first triggering cause. They cannot predict how many functions a fix will recover.

Static artifacts reside in stage_i_v1/static. The Stage F sidecar matches its delivery, but that delivery is absent from the H2 frozen_files inventory. It is therefore historical supporting evidence observed and sealed during this phase, outside the certification scope of the H2 seal. Graphs and checkpoints remain bound by historical manifest and receipt SHA digests. PROVENANCE_ASSURANCE.json documents this distinction and the code diff that added only provenance description fields after generation. The original static files were preserved.

**23.4 Preflight checks, revisions and execution status**

Read-only archive verification passed for H1 (52 new + 8 reused = 60) and H2 (26 new + 4 reused = 30). The new diagnostics fixed 60 previously accepted E3a/E3b models and a total of 120 best/last checkpoints. The 6 conditions were N/Z_D/Z_S/Z_C/Z_SC/Z_ALL, with all differences defined as masked − N. These diagnostics measure CV validation sensitivity at fixed weights. No new training or independent testing took place.

All 126 combined tests passed (94 new and 32 regression tests for previous interventions/model adapters), with 0 failures or skips and 4 existing DGL distutils deprecation warnings. The v1 plan was retained before execution. A fix addressed misinterpretation of the exact probability description field as a failure. Actual v2 preflight failed before model construction because read_graph received a str. The argument was changed to Path and a regression test added. The old logs and seal were retained. The actual batch was v3. After sealing, the expected postprocessing role was identified as exploratory_cv_validation_fixed_checkpoint_sensitivity and the source role as cv_validation. Separate artifact-level postprocessing corrected these roles without changing sealed inference source or data.

Actual preflight checks passed for 8 models and 16 checkpoints on fold 0 of the four tasks, allowing execution across all folds. At this entry execution was in progress. Later sections record final counts, message and prediction findings, resources and protection checks. Models ran serially on the GPU, with no CPU fallback, graph reduction, hyperparameter changes or closure of user applications. Average diagnostic time includes repeated full forward passes, input SHA checks, checkpoint loading and norm synchronization. It cannot serve as a training speed comparison.

Limited modifier support was documented for scope only. The earliest two high-level designs left it unspecified. Subsequent integration analysis described adaptation and fallback. The current code still falls back at function level for modifiers and retains the original HCG. Future work must establish unique binding, argument substitution, placeholder execution order and original HCG anchors. The relationship between a permission guard and an operation is generally a control dependence and must be distinguished from STATE_DEF_USE. This phase omitted that extension. Modifications and analysis by Codex.


**23.5 Completed diagnostics across all folds and independent recomputation**

The completed evaluation covered 60 models, 120 best/last checkpoints and 720 condition scores with 0 training steps. All normal probabilities matched the historical values bit for bit (maximum error 0). Checks passed for native wrapping and restoration, weights and parameter objects, and original graphs, labels, features and schemas. New inference wrote to neither existing graphs nor checkpoints. The message audit comprised 41,660 canonical relation–layer observations, including 1,020 state messages. All state messages were nonzero under normal conditions and correctly zeroed under Z_ALL. The cross-relation mean denominator was preserved. See stage_i_v3/STAGE_I_RESULT_REPORT.md for the complete summary.

The table reports fixed-weight Z_ALL−N diagnostics at best checkpoints. Negative values indicate that masking harmed the current model. These scores do not represent new training results.

| Task | Variant | N BF1 | Masked BF1 | Equally weighted ΔBF1/ΔMF1 (pp) | Class flips | Errors corrected / introduced | Changed probabilities |
|---|---|---:|---:|---:|---:|---:|---:|
| Reentrancy / contract | E3a | 95.0140 | 95.0140 | +0.000000 / +0.000000 | 0 | 0 / 0 | 5 |
| Reentrancy / contract | E3b | 95.0140 | 95.0140 | +0.000000 / +0.000000 | 0 | 0 / 0 | 61 |
| Access control / contract | E3a | 91.5628 | 91.5628 | +0.000000 / +0.000000 | 0 | 0 / 0 | 6 |
| Access control / contract | E3b | 91.5628 | 91.5628 | +0.000000 / +0.000000 | 0 | 0 / 0 | 24 |
| Reentrancy / node | E3a | 96.0388 | 96.0335 | -0.005299 / -0.006401 | 1 | 0 / 1 | 4 |
| Reentrancy / node | E3b | 96.2460 | 96.2346 | -0.011342 / -0.008748 | 1 | 0 / 1 | 1331 |
| Access control / node | E3a | 96.2631 | 96.2631 | +0.000000 / +0.000000 | 0 | 0 / 0 | 6 |
| Access control / node | E3b | 96.3495 | 96.3495 | +0.000000 / +0.000000 | 0 | 0 / 0 | 37 |

**23.6 Evidence on mechanisms and limits of further conclusions**

Neither contract task nor the access control node task had class changes under any condition at either best or last checkpoints. For the reentrancy E3b best checkpoint, masking all state messages introduced only 1 false negative (buggy_42.sol/node12245), although 1331 node probabilities changed. This node was a false negative for both E2 and E3a best checkpoints. E3b correctly classified it at approximately 0.512159, while Z_C turned it into a false negative at approximately 0.490741. It had genuine new context and training support. A constructor node in buggy_32 also became incorrect when STATE_DEF_USE was masked, but E2 already classified it correctly. This shows only that the trained model relied on the message to maintain a correct prediction. Two end_if nodes in buggy_24 became false negatives at the last checkpoint only when both order relations were masked jointly. Individual masking left their classes unchanged. Intervention effects are nonadditive. See case_review.md for full identities, paths and probabilities.

For reentrancy E3b at the last checkpoint, Z_ALL corrected 2 errors and introduced 2. BF1 differences were +0.060467 percentage points with equal fold weights and −0.000666 percentage points with pooling. Both summaries were retained. Last checkpoints do not replace best checkpoints. All fixed-weight node changes lay within their corresponding two-layer regions of potential influence. Classes remained unchanged under every intervention in the four difficult files. Inheritance and modifiers indicate only the first cause triggering fallback in source analysis. They provide neither guaranteed recovery counts nor error attribution by node.

The available data support neither the claim that messages were never integrated nor that state dependencies have no value. More specific limitations are the concentration of state DU in constructors and limited overlap of coverage with errors. First examine inheritance, binding, original HCG anchors and modifier context in the difficult functions, then decide on a restricted extension. This phase added no modifier code, relations or training. Guard-to-operation dependence is a separate control dependence problem and cannot be counted as STATE_DEF_USE.

**23.7 Postprocessing, tests, resources and protection**

New artifact-level additions comprise aggregate_stage_i.py (scoring role adaptation with diff and source SHA), analyze_messages.py, join_prediction_context.py and their respective tests, plus verify_delivery.py, render_report.py, report_sections.json, case_review.md, the report and resource and protection inventories. The sealed aggregate.py was unchanged. The original role-check error from the default run summarize command and its logs are retained. The README specifies the separate postprocessing commands. Postprocessing leaves metric formulas, sample identities, inputs and predictions unchanged.

The 126 integration and related regression tests plus 36 postprocessing tests yielded 162 passes with 0 failures or skips. Both commands produced 4 existing DGL distutils warnings each. All 60 replays completed without failures or OOM. No training or training retries occurred. Historical v1/v2 preflight records were retained. This phase omitted a complete rerun of historical DDG semantics tests, external solc compilation, formal training and expansion to seven categories.

The 60 inference and verification records totaled 3319.838 seconds (approximately 55.33 minutes). Peak allocated memory was 706.573 MiB and peak reserved memory was 742.0 MiB. The lowest sampled free memory across the device was 1335 MiB, with 0 sampling errors. Timings include loading, hashing, repeated forward passes and norm synchronization. They do not measure training time. The sampled minimum cannot establish the absolute minimum of continuous monitoring.

After completion, read-only archive checks passed for H1 (52 new + 8 reused = 60) and H2 (26 new + 4 reused = 30). Digests of the current plan, source, inputs and static evidence and all 60 replay receipts passed verification. See protected_after.json for the final document prefix and user-change protection inventory.

The training_changes and HANDOVER documents in both working trees received append-only updates. The user's original auto_version_solc.py changes retained SHA `bf3365c32f65f4c51932478eb54687a53c6aaad932f8f56a4d58687aaa493f31`. Earlier H1/H2/G plans, source computations and artifacts were preserved. No Git writes occurred. See stage_i_v3/delivery_manifest.json for the final delivery index. Implementation, review and analysis by Codex.


## 24. 2026-10-19 Stage J integrated DDG construction entry point and coverage recovery (Codex)

**24.1 Authorization, design choices and version**

The user requested completion of the integrated DDG component based on prior recommendations. Given the inheritance fallback and error coverage evidence from Stage I, the separate implementation proceeded from restricted inheritance to restricted modifiers, exact projection, fusion and audit. Semantic validation preceded any consideration of retraining. An end-to-end workflow cannot establish complete Solidity analysis. Reverse relations, control dependence and interprocedural summaries still require separate designs.

The development tree ge-sc-llm-ddg-v11 remained at HEAD `021a6f55ac9e3f94fc70feb441ff48b51b6a92ea`. The original tree remained at HEAD `f3dfc17908029355c5fc45d6d3932f203068fcf5`. The implementation version was ddg-stage-j-coverage-v1 and the batch was stage_j_v1. The original DDG/Stage F, HGT, tokenizer, trainer, authors' labels and earlier experiments remained unchanged. No pull, checkout, reset, commit or push occurred. Modifications, execution and analysis by Codex, completed 2026-10-19 UTC.

**24.2 New files, rationale and main logic**

The main new directory is `scripts/DFG/state/stage_j/`. Earlier implementations remain in place.

- binding.py supports uniquely resolved base contracts within a source, rightmost-first C3 linearization, diamond deduplication, parameterless base contracts and limited interface declarations. It records declaration spans and owner identities. Name conflicts, imports, cycles, ambiguous base resolution, libraries and base arguments trigger fallback. The implementation never guesses overload dispatch.
- modifiers.py supports a single parameterless modifier with exactly one top-level placeholder at the end. The straight-line prefix supports existing expressions. Calls to require/assert must have verified built-in binding and version support. Multiple modifiers, arguments, suffixes, multiple or conditional placeholders, local declarations in the prefix and calls with unknown side effects are rejected.
- analyzer.py runs the previous Stage F first, reuses successful results and retries only functions that fell back. The separate semantic CFG follows parameter entry → modifier prefix → function body, preserving the model CFG/CG. It reuses earlier state-location, extraction and reaching-definitions logic. No partial facts survive a failed function. Legacy constructors and runtime functions are recorded separately to avoid counting constructor recovery as improved runtime coverage.
- configuration.py specifies use_ddg, add_scalar, state_mode (off/def_use/orders), recovery (frozen/inheritance/modifiers) and an iteration limit. Disabling augmentation copies the input graph exactly without removing pre-existing DDG edges. Restoring the baseline requires supplying the original baseline input.
- pipeline.py coordinates the scalar module, version and source-file analysis, original exact Projector and materializer. New facts include coverage provenance and materializer/producer versions. Fingerprints are rechecked at completion. A second augmentation of an existing state graph is prohibited. Node IDs, tokens, labels and base edges remain unchanged. Missing projections retain the original graph without inferring nearest lines.
- cli.py requires explicit local graph and source SHA digests, rejects overwrites and exports enhanced.gpickle, audit and manifest. It reuses the Stage F DGL adapter for four forward relation types and checks actual canonical edge counts. It leaves training scripts unchanged.
- tests/__init__.py, test_semantics.py and test_pipeline.py add 54 tests for inheritance, binding, modifiers, fallback, projection, KILL, independence from labels and features, multiple relations at identical endpoints, configuration and the original HGT interface.
- README.md and DESIGN_AND_ACCEPTANCE.md document overall architecture, implementation limits, references to official language rules, actual entry points and commands.
- scripts/DFG/experiments/stage_j_coverage/run.py and its README cover graphs derived from frozen manifests for four tasks in three modes, source SHA, separate plans, seals, receipts and incremental coverage statistics. No training code is included.

Most recovery occurred in state analysis. The original scalar DATA_DEF_USE rules were unchanged. This batch used frozen E2 inputs, preserving scalar edges directly. The general entry point can invoke add_scalar on the original HCG to reuse the existing module. Data dependence facts are projected onto the same statement nodes and fused with CFG/CG relations without creating variable nodes or a separate graph encoder.

**24.3 Fallback, direction and invariants**

Successful Stage F functions retain their original interpretations. Unknown or unsupported cases trigger function-level fallback without leaving provisional DDG facts. All original graph samples remain. Unprojected writes still perform KILL and unprojected control structures remain in the analysis IR. When original HCG anchors are missing, only unprojectable facts are discarded. No nodes are added and no nearest lines are inferred.

DATA_DEF_USE, STATE_DEF_USE, STATE_ACCESS_ORDER and EXTERNAL_CALL_BEFORE_STATE_WRITE are all forward relations. Augmentations are materialized before schema extraction. Distinct relations at the same endpoints are retained. Repeated evidence for a relation is merged into one edge and saved in a side table. State order is distinct from def–use. A modifier permission check alone does not establish control dependence. Existing semantics for terminating built-ins and state HAVOC are preserved.

The new semantics use neither labels nor token values. Corresponding perturbation tests passed. The original uncertainty about label semantics persists in the new graphs. No relabeling was performed, and this work cannot resolve the provenance of the authors' annotations.

**24.4 Real graph generation and results**

The separate batch is `scripts/DFG/experiments/artifacts/paper_kfold/stage_j_v1/build`. Inputs came from e23_pilot_v1/input_manifest. The accepted Stage F sidecar was verified against the delivery digest. Its observed identity was bound to this batch and cannot be retroactively certified by the old H2 seal.

Each of the four tasks used frozen/inheritance/modifiers modes, yielding 12 graphs. The frozen mode reproduced the original E3b set of state relations. The other two modes retained relations monotonically. All original graph fingerprint checks and actual DGL direction counts passed.

| Task | Files / nodes | Analyzable before → after recovery | Recovered functions / runtime subset | Added state relations | Targets gaining upstream context |
|---|---:|---:|---:|---:|---:|
| Reentrancy / contract | 142/18312 | 1316→2033 | 717/700 | 863 | 464 |
| Access control / contract | 114/13432 | 1299→2045 | 746/738 | 70 | 123 |
| Reentrancy / node | 71/12036 | 899→1372 | 473/470 | 806 | 415 |
| Access control / node | 57/7710 | 965→1482 | 517/514 | 40 | 89 |

Final counts of STATE_DEF_USE/STATE_ACCESS_ORDER/EXTERNAL_CALL_BEFORE_STATE_WRITE were 9/1388/866 for reentrancy contracts, 14/100/0 for access control contracts, 4/1322/859 for reentrancy nodes and 5/55/0 for access control nodes. Each node task gained 1 STATE_DEF_USE edge, again from a buggy_16 constructor. Sparse runtime DU coverage remains unresolved.

The function totals of 3388/3043/2045/1958 matched the accepted F1 results file by file. The additional 16/105 contract function records in the old Stage I static tables were all file_fallback records from 2/6 files with insufficient version evidence or versions crossing scope regimes. The original graphs for these files were retained in this batch without function analysis. See function_population_note.json.

**24.5 Postprocessing, difficult files and semantic evidence from real cases**

New artifact-level audit_coverage.py/v2.py scripts align earlier E2/E3b best predictions by task/file/sourceSHA/nodeID and original target. These diagnostics operate only after graph construction. Error labels are excluded from analysis inputs.

Of 425 earlier reentrancy E3b errors, 39 entered the local two-layer region of new edges and 6 gained new upstream nodes. All 196 prior access control errors remained outside the region. The corresponding earlier E2 counts were 439/39/8 and 206/0/0. The local region cannot bound causal effects of new training. Shared parameters and canonical aggregation may affect nodes beyond it. New edges alone cannot establish gains.

Reentrancy file buggy_18 gained 17 relations and recovered 18 functions. Of 275 earlier errors, 37 came within the local region and 6 gained new context. The 12 new relations in buggy_36 left all 58 earlier errors uncovered. Access control files buggy_18/26 recovered 33/30 functions with 0 new model edges. Their 94/42 previous errors remained uncovered.

Codex checked the source evidence. In reentrancy buggy_18, a read on line 249 followed by a reset to zero on line 251 in claimReward_re_ent18 produced STATE_ACCESS_ORDER without inventing a reverse def–use edge. In access control buggy_17, onlyOwner reading owner on line 63 followed by a write to owner on line 68 yielded state access order without creating a permission control edge. Complete SHA digests, original node IDs, byte anchors and source appear in opportunity_v2/new_edge_cases.json. This is neither an independent human oracle nor compilation validation.

Postprocessing v1 failed while writing the table because the contract and node CSV fields differed. The failed script and logs were retained. Version v2 writes the union of columns to opportunity_v2, preserving graph construction code, graphs and statistical definitions. A test_pipeline module name collision during initial collection of the full DDG pytest suite was resolved by adding __init__.py to the new tests directory. No tests were removed or weakened.

**24.6 Tests, acceptance commands and observations**

Commands ran in the mando environment in the development tree with TREE_SITTER_LIB_DIR pointing to the original project's existing build/linux-x86_64 directory.

~~~bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests scripts/DFG/state/tests scripts/DFG/state/stage_f/tests scripts/DFG/state/stage_j/tests
python -B -m pytest -q -p no:cacheprovider tests
python -B -m scripts.verify_h1_archive
python -B -m scripts.verify_h2_archive
~~~

The DDG suite recorded 377 passes (including 54 new tests), 0 failures or skips and 28 existing DGL/NetworkX deprecation warnings. The original project recorded 25 passes, 0 failures or skips and 7 existing TensorBoard/DGL/NetworkX warnings. Synthetic HGTLayer forward passes, finite nonzero relation gradients and checkpoint reloading passed with optimizer_steps=0. Invariants, SHA and schema checks passed for 12 real graphs. Read-only archive verification passed for H1 with 52+8=60 and H2 with 26+4=30.

The following command generated the actual graphs.
~~~bash
python -B -m scripts.DFG.experiments.stage_j_coverage.run \
  --input-manifest scripts/DFG/experiments/artifacts/paper_kfold/e23_pilot_v1/input_manifest.json \
  --output scripts/DFG/experiments/artifacts/paper_kfold/stage_j_v1/build
~~~
The directory already exists, so repeating the command will result in rejection of the overwrite. See state/stage_j/README for the general entry point and source manifest format. Output includes enhanced.gpickle/audit.json/manifest.json for each mode and a batch plan/seal/receipt. New graphs cannot directly replace the inputs in a frozen training plan. Graph, schema and initialization require separate bindings.

**24.7 Work outside this phase, remaining limits and protection**

There was no new formal training, short GPU check, extension to the other five categories, reverse DDG, control dependence or interprocedural summary. No new solc version was downloaded or run. New examples are parsing and static semantics fixtures without compilation checks. Successful parsing cannot establish validity.

First verify the recovered facts and remaining gaps in error coverage. Create a separate experimental plan for the new candidate graphs before running short checks. Uncovered permission semantics in access control require a separate small control dependence oracle. They cannot be counted as state DU.

SHA digests for 183 previous code and user files were unchanged. The 4 documents in both working trees received only append-only updates. Original graphs, labels, tokens, plans, seals and weights remained unchanged. The user's original auto_version_solc.py retained SHA `bf3365c32f65f4c51932478eb54687a53c6aaad932f8f56a4d58687aaa493f31`. See stage_j_v1/protected_after.json and delivery_manifest.json for the protection and complete delivery inventories. The main report is STAGE_J_RESULT_REPORT.md. Work stopped at completion without automatic training. Modifications and analysis by Codex.


## 25. 2026-10-19 Stage K version-domain fix and paired single-fold validation of the integrated DDG (Codex)

**25.1 Objectives, authorization and implementation scope**

The user requested fixes based on the previous analysis and continued execution with fewer separate ablations for minor changes. The design combines a single integrated revision with paired training on fixed fold 0 of the two node tasks. It addresses the confirmed coverage gap for open-ended pragmas and incorporates Stage J inheritance and modifier recovery without training separately for each change. The plan calls for 4 new formal fits. It does not automatically repeat 90 runs or extend to all seven categories. Only new candidate graphs were generated for the contract tasks, with no contract-level training in this phase.

The development working tree `/home/zhao/SmartContract/ge-sc-llm-ddg-v11` began and ran at HEAD `021a6f55ac9e3f94fc70feb441ff48b51b6a92ea`. The original working tree retained HEAD `f3dfc17908029355c5fc45d6d3932f203068fcf5`. The new semantics version was ddg-stage-k-supported-profile-v1, the new experiment version was ddg-stage-k-overall-paired-pilot-v1 and the separate batch was `scripts/DFG/experiments/artifacts/paper_kfold/stage_k_v1`. No pull, checkout, reset, commit or push occurred. The user's auto_version_solc.py changes in the original tree were preserved. Implementation, review, execution and analysis by Codex.

**25.2 Confirmed issue and correction**

The previous state/stage_f/versioning.py represented pragma >=0.5.9 as `[0.5.9,999.0.0)`, whereas the availability table for built-in calls covered only versions before 0.9.0. The inability to guarantee semantics throughout an unbounded future interval triggered conservative fallback. Terminating revert/selfdestruct calls could trigger function fallback. Ordinary require/assert calls could remain UNKNOWN_CALL and trigger HAVOC. Address calls could lose their classification as known external calls. Guards in modifier prefixes could remain unverified. The root issue was a failure to distinguish the new static analyzer's semantic domain from the version range permitted by the source. Neither successful compilation for Tree-sitter nor a version change in the source file was required.

The new SupportedSourceView first runs the original Stage F source, version and scope checks. It then explicitly restricts the analysis domain to the intersection of the original analyzer's declared `[0.4.0,0.9.0)` range and the source version interval. Evidence retains the original pragma interval, analysis intersection, excluded future interval, source SHA and whether actual version metadata exists. No exact solc version is fabricated. Source and pragma remain unchanged. Future-version semantics are outside the guarantee. When actual compiler metadata is absent, exact_compiler remains empty.

This procedure does not demonstrate that every program compiles throughout its interval. Existing fallback rules still apply to unresolved legacy/modern scope boundaries, missing version evidence, contradictory metadata, empty intersections with the supported domain, shadowing and unsupported bindings. The narrower availability interval of suicide is unchanged. The correction targets the state-analysis front end and retains the scalar DATA_DEF_USE extraction rules.

**25.3 New files and integration rationale**

New files under `scripts/DFG/state/stage_k/`
- __init__.py and profile.py define the explicit version domain and provenance evidence, retaining Stage F declaration and scope checks.
- pipeline.py reuses the Stage J prepare_graph function body with SupportedSourceView and the new producer version injected into a function-specific globals dictionary. Previous module globals, Stage F/J source and earlier entry point behavior are preserved.
- tests/__init__.py and test_profile.py add 11 tests of versions, terminating calls, user functions sharing names with built-ins, unknown-case fallback, graph invariants and isolation of previous entry points.
- README.md documents the analysis domain, limits on compilation guarantees, fallback conditions and entry points.

New files under `scripts/DFG/experiments/stage_k_pilot/`
- common.py and prepare.py obtain paths from the original manifest and verify source, graph, configuration and split digests. The same integrated B1 design generates graphs for all four tasks, retaining Stage J typed edges and original nodes, labels, tokens, CFG and CG. Only the two node tasks receive new untrained B0/B1 initial states, schemas, supervision manifests and seals.
- checkpoint.py and training.py reuse the original paper_kfold/e23_pilot function bodies. Only the new experimental checkpoint format and B0/B1 identities are bound. Optimizer, loss, scheduler, early stopping, scoring and HGT forward logic remain unchanged.
- worker.py and control.py run a single model at a time on one GPU and restore the original fit_seed before formal fitting. They verify untrained initial states and matching inputs and schemas, then record best/last checkpoints and predictions. Successful outputs with receipts can be reused. Failed attempts are retained and require explicit retry after diagnosis. No unlimited automatic retry, dimensionality reduction or CPU fallback is permitted.
- report.py independently recomputes metrics by task/file/original_node_id and frozen labels. It rejects duplicates, missing entries, incorrect labels and incorrect scoring roles, then exports best/last results and prediction changes.
- tests/__init__.py and test_integration.py add 8 tests covering the task matrix, numerical paths in prior training function bodies, bindings for checkpoints, schemas and initial states, and rejection of invalid inputs.
- README.md gives actual commands, live logs, the B0 definition, single-fold interpretation and recovery rules.

The existing DDG, Stage F/J, HGT, tokenizer and original training scripts were preserved. The new pipeline still analyzes a separate semantic CFG before projecting four forward relation types exactly onto the original HCG statement nodes. It adds no variable nodes, reverse edges or control dependencies. Local function bindings enable reuse while isolating the sealed historical implementation. Earlier entry points retain their default semantics.

**25.4 Control definitions and training rules**

B0 is the original frozen Stage G/H E3b graph with the existing scalar DDG and earlier state and order relations. B1 combines the frozen E2 scalar graph with all state relations after Stage J inheritance/modifier coverage recovery and the Stage K version-domain correction. B0 differs from the original MANDO without a DDG. Historical E0/E1 scores remain reference values only.

Both B0 and B1 began as freshly constructed untrained models. Shared parameters were aligned by node type and canonical relation semantics. New relations received independently reproducible initialization. Construction seed 10000, semantic pairing seed 10077 and fit_seed 1010000 follow the existing task policy. No fit started from a trained E2/E3b, smoke, best or last checkpoint. In this batch B0 was constructed directly against the E3b schema, bypassing the historical E2 → E3a → E3b three-stage initialization chain. Historical H1 F1 cannot substitute for a B0 control sharing this batch's initialization. The pair was trained afresh.

Both tasks use the original frozen node fold 0. Training/validation file counts were 63/8 for reentrancy and 51/6 for access control. Forward passes used the full fixed graph and supervision used the training node mask. The same validation split served for early stopping, best-checkpoint selection and final scoring. Results are CV validation scores in HCG node units. They provide neither independent test scores nor deduplicated source-line F1.

The original node manifest specifies 512-dimensional inside_token features (CodeT5p-770m tokenizer IDs, with no LLM encoder weights loaded), hidden dimension 128, 2 layers, 8 heads, dropout 0.2 and use_norm. Adam uses initial_lr 0.0002, max_lr 0.005 and weight_decay 0. OneCycle uses 50 steps, div_factor 25 and final_div_factor 1. Training is limited to 50 epochs with patience 7 and delta 0.001. The best checkpoint strictly minimizes validation loss. The last checkpoint is reported separately. A higher F1 cannot justify switching checkpoints. Original graph labels, features and file-fold manifests remain unchanged. The Stage F adapter preserves forward direction for state relations.

**25.5 Graph construction and coverage results**

Four B1 candidate graphs were generated. Actual DGL canonical edge counts and original graph invariants passed verification. Edge additions are measured against the earlier E3b. Additions attributed to the version fix are measured against the Stage J modifiers graph.

| Task | Nodes / final edges | Analyzable functions Stage J → K | Added edges vs. original E3b | Added by version fix | STATE_DEF_USE/STATE_ACCESS_ORDER/EXTERNAL_CALL_BEFORE_STATE_WRITE |
|---|---:|---:|---:|---:|---:|
| Reentrancy / contract | 18312/25519 | 2033→2189 | 1291 | 428 | 9/1573/1109 |
| Access control / contract | 13432/19691 | 2045→2058 | 77 | 7 | 14/107/0 |
| Reentrancy / node | 12036/16217 | 1372→1528 | 1234 | 428 | 4/1507/1102 |
| Access control / node | 7710/11743 | 1482→1495 | 47 | 7 | 5/62/0 |

The explicit restriction of the analysis domain applied to 9/8/8/8 files, respectively. Scalar edge counts remained 3561/4032/1894/2836. The authors' node IDs, types, source mappings, labels, tokens and base CFG/CG remained unchanged. All existing Stage J typed edges and all fallback files were retained.

The earlier H2 E3b predictions were reused only as post-construction evidence. Of 425 historical reentrancy errors, 74 entered the local two-layer region of new edges and 36 gained new upstream nodes (Stage J had 39/6). The corresponding counts for the 196 previous access control errors remained 0/0. Among the 275 previous errors in reentrancy buggy_18, 64 entered the region and 30 gained new context. For the 58 errors in buggy_36 the counts were 8/6. The major earlier errors in access control buggy_18/26 remained uncovered. The audit supplies no labels to graph construction and cannot establish error correction gains.

These difficult files fall outside the validation split of this batch's fixed fold 0. Folds were never changed to obtain better scores. Training predictions cannot establish that errors in difficult files are resolved. The version fix mainly restored order relations. STATE_DEF_USE counts did not increase. Complete state def–use coverage remains unestablished.

**25.6 Tests, protection of original experiments and early failure records**

The final combined test command follows.
~~~bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests scripts/DFG/state/tests scripts/DFG/state/stage_f/tests scripts/DFG/state/stage_j/tests scripts/DFG/state/stage_k/tests scripts/DFG/experiments/stage_k_pilot/tests tests
~~~
The suite recorded 421 passes and 0 failures or skips, including 19 new tests, previous DDG tests and 25 original project regressions. There were 31 existing deprecation warnings from DGL/TensorBoard distutils and NetworkX read_gpickle. Tests used the existing mando environment without upgrading dependencies.

Earlier test logs were retained. The profile_tests_001 run recorded 1 failure and 10 passes. The initial fixture incorrectly assumed that ordinary require must trigger whole-function fallback. Following the actual implementation, the fixture was changed to a revert branch with genuine termination semantics, retaining argument, successor and graph invariant assertions. The targeted_tests_002 run recorded 1 failure, 13 passes and 5 errors. The diagnostic field name should have been call_name. The schema unit fixture also needed to test registration directly because the supervision entry point requires a nonempty validation split. No production split rule was relaxed, no test was removed and no passing result was fabricated.

Historical read-only archive verification passed for H1 with 52 new + 8 reused = 60 and H2 with 26 new + 4 reused = 30. Original plans, seals, inputs, initial states, weights and runtime source were unchanged. No solc compilation took place. Synthetic cases verified only parsing and static semantics. Successful Tree-sitter parsing cannot count as compilation validation.

**25.7 Formal training, observed results and resources**

All four formal fits succeeded on attempt_001, with 0 training failures, retries or OOM events. All prepare, run, verify and summarize commands returned 0. Reloaded predictions from the 8 best/last checkpoints agreed value by value. Independently recomputed metrics using frozen labels matched training outputs. There was no parameter creation during training or scoring, no nonfinite loss and no label identity misalignment.

Primary CV validation results for fold 0 (%)
| Task | B0 Buggy-F1 | B1 Buggy-F1 | Difference (pp) | B0 Macro-F1 | B1 Macro-F1 | Difference (pp) |
|---|---:|---:|---:|---:|---:|---:|
| Reentrancy / node, best | 99.648712 | 99.590404 | −0.058308 | 99.519478 | 99.439149 | −0.080329 |
| Access control / node, best | 99.111901 | 99.111901 | 0 | 99.163486 | 99.163486 | 0 |
| Reentrancy / node, last | 99.648712 | 99.590404 | −0.058308 | 99.519478 | 99.439149 | −0.080329 |
| Access control / node, last | 99.111901 | 99.288256 | +0.176356 | 99.163486 | 99.330648 | +0.167163 |

The best-checkpoint reentrancy confusion matrices in [tn,fp,fn,tp] order were B0 [489,2,4,851] and B1 [488,3,4,851]. Both access control best checkpoints yielded [316,2,3,279]. See results.csv for precision and recall. At the reentrancy best checkpoint, only original node 17439 of buggy_28.sol changed from correct to false positive. At the last checkpoint the additional false positive occurred at node 9332 in buggy_47.sol. Equal F1 scores across checkpoint types need not imply identical misclassified nodes. Access control best checkpoints had identical predicted classes. The last checkpoint corrected a false positive at node 12963 of mapping_write.sol, without replacing the primary best checkpoint.

All 1346/600 validation node probabilities changed in the respective tasks (threshold 1e-8). At the best checkpoints the mean absolute probability differences were 0.019149/0.000942 and maxima were 0.404510/0.072442. Probability changes do not establish better detection. Differences outside the region of new edges cannot be attributed to local semantics by assumption. File identities include cohort, original node ID and source SHA. See prediction_changes.csv and training_audit.json for details.

| Task / variant | Actual epochs | Best / last (indexed from 0) | Parameters | Fit time (s) | Peak allocated / reserved (MiB) | Minimum device-wide free memory (MiB) |
|---|---:|---:|---:|---:|---:|---:|
| Reentrancy / B0 | 31 | 24/30 | 4559794 | 225.171 | 1761.157/1906 | 65 |
| Reentrancy / B1 | 29 | 21/28 | 4559794 | 202.536 | 1761.376/1904 | 85 |
| Access control / B0 | 22 | 17/21 | 4592626 | 110.486 | 1151.892/1254 | 742 |
| Access control / B1 | 22 | 17/21 | 4600834 | 110.076 | 1162.323/1262 | 732 |

The four fits took 648.2695 seconds in total (about 10.80 minutes), excluding preparation, process startup and external acceptance checks. GPU memory contention and different stopping epochs preclude a fair comparison of algorithm speed. The GPU was available before launch. Actual runs used an RTX 3050 Laptop with 4 GiB, one model at a time. No Windows applications were closed and no configurations changed. The reentrancy schema added no canonical relations, leaving parameter counts unchanged. Access control gained one canonical relation and 8208 parameters, which must be accounted for in interpretation.

**25.8 Training support by relation and integration checks**

Each entry gives training/validation instances summed across all canonical types of the indicated relation.
| Task / variant | DATA_DEF_USE | STATE_DEF_USE | STATE_ACCESS_ORDER | EXTERNAL_CALL_BEFORE_STATE_WRITE |
|---|---:|---:|---:|---:|
| Reentrancy / B0 | 1630/264 | 1/2 | 711/118 | 457/90 |
| Reentrancy / B1 | 1630/264 | 2/2 | 1292/215 | 959/143 |
| Access control / B0 | 2611/225 | 4/0 | 12/4 | 0/0 |
| Access control / B1 | 2611/225 | 5/0 | 58/4 | 0/0 |

Across the four fits, all 87 augmented canonical relation records (including DATA_DEF_USE) had training instances and showed finite nonzero message gradients in at least one epoch. The number of canonical relations without training support was 0. This rules out the possibility that new edges remained in stored files without entering the model in this batch. It cannot establish complete semantics or effective performance. See gradient_audit.json for all epoch records and training_support.csv for the summary.

All 47 state edges added for access control were in training. The number of validation state-edge instances in this fold remained unchanged. The new information did not overlap the major historical errors. Reentrancy gained 150 validation state edges but the primary result still included 1 additional false positive. The evidence suggests that the integrated recovery primarily changed probabilities and optimization trajectories. It does not establish error correction gains on this fold.

**25.9 Conclusions, recommendations and work outside this phase**

Integrated DDG construction, the version-domain fix, model integration and a paired evaluation of the combined revision were completed. No further changes to labels, models or folds or separate training ablations for minor modifications were undertaken to improve scores. A consistently effective contribution cannot yet be claimed. The primary reentrancy score fell slightly and access control remained unchanged. Coverage improvements must be distinguished from classification improvements. The single-fold B0 score already exceeded 99%, precluding direct comparison with the prior 10-fold mean of about 96%. The earlier difficult files were absent from this validation fold, leaving their errors unresolved.

To evaluate the integrated design next, freeze the current B0/B1 variants and complete the original 10 folds as a paired batch. Separate runs for inheritance, modifiers and each version condition are unnecessary. Fold 0 from this batch can be reused after checks of input, code and initialization identity. Other folds should follow the prespecified rules. This phase omitted the remaining 18 paired-fold runs and additional contract training. It also omitted new seeds, full seven-category evaluation, independent testing and implementation of control dependence.

The missing access control semantics by which a permission check constrains a sensitive operation remain a control dependence problem. Additional STATE_DEF_USE or order edges cannot substitute for that relation. Complex storage aliases, mapping expressions, external imports, parameterized modifiers and interprocedural summaries also remain incompletely supported. These are explicit scope limits. Fallback must remain in place even if it reduces support rates. No new solc compilation or independent human oracle assessment took place.

The new artifact-level audit_training_results.py exports training_support.csv, resource_summary.csv and training_audit.json solely from sealed fits and predictions. Training source, inputs and metric rules are unchanged. Primary deliverables include STAGE_K_RESULT_REPORT.md, change_record.md, plan/seal, prepared graphs for four tasks, paired initial states for two tasks, 4 complete fits, results/paired_results/prediction_changes, coverage/graph_summary, tests and H1/H2 logs. See protected_after.json and delivery_manifest.json for protection and delivery inventories.

**25.10 Commands executed and maintenance procedure**

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONPATH="$PWD"
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -B -m scripts.DFG.experiments.stage_k_pilot.control prepare
python -B -m scripts.DFG.experiments.stage_k_pilot.control run
python -B -m scripts.DFG.experiments.stage_k_pilot.control verify
python -B -m scripts.DFG.experiments.stage_k_pilot.control summarize
python -B scripts/DFG/experiments/artifacts/paper_kfold/stage_k_v1/audit_training_results.py
~~~

The prepare and run steps above are complete. The existing prepare command rejects overwrites. Use verify/summarize to inspect the results without retraining. The run command verifies and reuses successful fits with receipts. Failures require diagnosis and explicit retry of the entire fit. Recovery does not resume at an epoch boundary. Commands retain exact HEAD and source checks. Future archival commits must never bypass those checks by modifying old seals. The training change logs and HANDOVER documents in both trees received only appended material. The 197 earlier code and user file SHA digests were unchanged. All 90 prior formal results passed archive verification. Implementation and analysis by Codex.


## 26. 2026-10-19 | Integration of full cross-validation for the original HCG and complete DDG extension (Codex)

**26.1 Objective, baseline and scope**

The user authorized the next step under the recommended experimental settings. This phase compares the authors' original CFG + CG without a local DDG (HCG) against the same graph augmented with the complete frozen Stage K DDG (HCG_DDG). The comparison covers reentrancy and access control, with 5 contract-level folds and 10 node-level folds each, totaling 30 paired folds and 60 formal fits. Both conditions retain the existing corrections to gradients, eval and best-checkpoint saving. The baseline without a DDG retains the training corrections made to the original repository. Earlier E0/E1/E2/E3 and Stage K B0/B1 results are preserved separately as historical results.

The previous Stage K B0 was E3b, distinct from the HCG without a DDG. B1 used E3b as the anchor for its shared parameters. This phase repeats semantic pairing with HCG as the anchor. The same enhanced graph or fold 0 alone cannot justify reusing previous B1 scores. Preparation therefore covers 60 new fits and records differences between earlier B1 and new HCG_DDG initial parameter digests individually. No training ablations were added for individual restoration steps, and categories, seeds and model relations were unchanged.

The development worktree was `/home/zhao/SmartContract/ge-sc-llm-ddg-v11`, HEAD 021a6f55ac9e3f94fc70feb441ff48b51b6a92ea. The original worktree HEAD was f3dfc17908029355c5fc45d6d3932f203068fcf5. No pull, checkout, reset, commit or push occurred. Codex made the changes, ran the experiment and analyzed the results.

**26.2 Minimal integration files and rationale**

The new `scripts/DFG/experiments/overall_cv/` directory contains the following components. The previous DDG, Stages F/J/K, HGT, tokenizer, original training scripts and labels are unchanged.

- `common.py` and `prepare.py` define an independent 60-task matrix and verify prior batch digests read-only. Existing H1/G manifests supply the original E0 graphs, author labels, effective configurations by task and original fold lists. The Stage K delivery manifest verifies the complete enhanced graphs. The files save 30 pairs of untrained initial parameters on CPU, bindings for graphs, features, labels, schema and supervision, and the plan and seal.
- `checks.py` requires identical node attributes and original MultiDiGraph edge keys and attributes. HCG must contain no previous local DDG. Shared parameters must match semantically by node type and canonical relation while occupying independent storage. The checks reject mismatches in initial parameters, receipts, results or checkpoint identities and reject nonfinite losses.
- `checkpoint.py` and `training.py` reuse the code bodies of existing function objects, binding only the checkpoint version and HCG/HCG_DDG identities for this batch. This leaves the numerical operations for the optimizer, scheduler, loss, early stopping, HGT forward pass and scoring unchanged and preserves existing module globals.
- `worker.py` and `control.py` run a single model on a single GPU, restore each fold's fit_seed and start from frozen untrained initial parameters. The first paired fold must pass acceptance before the four tasks proceed sequentially. Verified successes are reused. Failed attempts are preserved and require an explicit retry. There are no automatic hyperparameter changes, graph reductions, CPU switches or unbounded retries.
- `report.py` independently recalculates results from the original frozen labels and predictions by task, fold, file and node identity. It reports best and last checkpoints, fold means and sample standard deviations, differences, OOF results, corrections and new errors, source SHA digests, relation support, gradients and resources. Repeated code fragments are described only after training, leaving splits intact.
- `tests/test_overall.py`, `tests/__init__.py`, `README.md` and the package initializer provide integration tests and instructions for execution and resumption.

The new batch is in `scripts/DFG/experiments/artifacts/paper_kfold/overall_cv_v1/`. Historical plans, seals and results remain read-only. Archive verification checks the actual source and input hashes in earlier records. It permits additional standalone files without modifying existing seals to pass verification.

**26.3 Computation and scoring rules**

The original paper_kfold file splits are retained. The forward pass uses the complete fixed task graph, with supervision on train. The same validation set selects best, governs early stopping and provides the scores, all reported as CV validation. Node tasks score HCG nodes. These scores are neither F1 on deduplicated source lines nor independent test results. Contract supervision is by file. New enhanced-graph relations are registered through the existing forward adapter. HCG registers no empty DDG relations.

The 512-dimensional inside_token features retain the existing CodeT5p-770m tokenizer IDs without invoking the LLM encoder. HGT uses hidden size 128, 2 layers, 8 heads, dropout 0.2 and use_norm, with at most 50 epochs, patience 7 and delta 0.001. The best checkpoint strictly minimizes validation loss. The last checkpoint is reported separately. Performance declines do not justify exclusions or rule changes.

Contracts retain initial_lr 0.0005, max_lr 0.01, div_factor 20 and weight_decay 5e-6. Nodes retain 0.0002/0.005, div_factor 25 and weight_decay 0. The original Adam optimizer, 50-step OneCycle schedule, final_div_factor 1 and one step per epoch are unchanged. The existing formulas determine construction, pairing and fit seeds for each fold. The pairing algorithm version and experiment version are bound separately. Each task's configuration is verified against the manifest instead of imposing a uniform learning rate from a brief report description.

**26.4 Tests and early failures**

The first targeted run yielded 7 failures and 16 passes. A synthetic node-label fixture omitted the category field required by the original get_node_label. Adding the reentrancy category yielded 23 passes with 4 existing DGL deprecation warnings. No production label logic was changed, tests removed or key assertions relaxed. Actual two-epoch CPU training for node and contract tasks verified shared initial parameters, gradients, best/last predictions after reloading and the absence of new parameters during scoring.

The combined regression command covered `scripts/DFG/tests`, the tests for each state stage, `experiments/tests`, the e23_pilot/e23_cv/e23_h2/stage_k_pilot/overall_cv tests and the original project's tests. It yielded 727 passes, 1 failure, 31 existing DGL/TensorBoard/NetworkX warnings and 0 skips. The only failure was a historical formal test comparing the original worktree path bound to a resource report with the current development worktree path. Both formal.py and the test were byte-identical to those in the original worktree. Rerunning the same test in the worktree associated with the report yielded 1 pass with 4 DGL warnings. The earlier resource report, path rules and test were preserved. Logs integration_tests_001/002, regression_tests_001 and historical_test_original_tree_001 were retained.

**26.5 Execution status and risks**

At the time of writing, integration testing was complete and checks of real graph invariants and preparation of initial parameters on CPU were underway. Later entries would document formal training and final metrics upon completion. The plan was to execute `run --first-pair` first, then use `run` to reuse that pair after acceptance and continue with the remaining 58 fits. The RTX 3050 with 4 GiB requires serial execution. Actual memory consumption and timings are recorded. An OOM event or input or numerical error halts execution without automatic configuration reductions. Execution source files remain frozen during training. The model is not revised to improve F1 for this batch.


**26.6 Sealing, actual inputs and acceptance of the first pair**

All 30 pairs of untrained initial parameter sets passed checks for independent storage and semantic consistency of shared parameters. The new plan sealed 186 execution source files and 503 assets, including inputs, initial parameters and configurations, for 60 tasks. On CPU, all four original HCGs matched the existing original classifier value for value in state, features, endpoints, node row order and eval forward pass. Initial parameter digests for both earlier Stage K node-task B1 models differed from those of HCG_DDG in this batch. The record shows reused=false. No historical scores were reused.

| Task | Original nodes | Original CFG + CG edges | Edges after enhancement | DATA_DEF_USE | STATE_DEF_USE | STATE_ACCESS_ORDER | EXTERNAL_CALL_BEFORE_STATE_WRITE |
|---|---:|---:|---:|---:|---:|---:|---:|
| Reentrancy, contract | 18312 | 19267 | 25519 | 3561 | 9 | 1573 | 1109 |
| Access control, contract | 13432 | 15538 | 19691 | 4032 | 14 | 107 | 0 |
| Reentrancy, node | 12036 | 11710 | 16217 | 1894 | 4 | 1507 | 1102 |
| Access control, node | 7710 | 8840 | 11743 | 2836 | 5 | 62 | 0 |

Both conditions have identical node attributes (including source mappings, author labels and tokens) and identical keys and attributes for all original base edges. State DU remains sparse. The validation sets lacked this relation in 8 of 10 reentrancy node folds and in 6 access control node folds. Access control has no call-to-write edges at either granularity. See `frozen_relation_support.csv` for support by fold. These statistics do not alter inputs or exclude folds.

The first formal reentrancy contract pair for fold 0 ran on 2026-10-19 from 11:44:42 to 11:51:42 UTC. Controller time was 419.42 seconds, and actual training took 161.51/169.73 seconds for the two fits. HCG and HCG_DDG both yielded best BF1 of 84.6153846 and MF1 of 86.0576923, with best_epoch 6 and last_epoch 13 (zero-based). The respective last BF1 values of 92.8571429/88.8888889 are supplementary only and cannot replace best. All 4 checkpoints reproduced the predictions on reload. Backbone parameter updates were nonzero. All 322 enhanced epoch-canonical entries with training support had finite, nonzero message gradients. No new parameters were created and no numerical or OOM errors occurred.

Peak allocated memory for the first pair was 2103.30/2709.92 MiB. Minimum free memory across the device was 44/58 MiB. Read-only Windows memory queries showed predominantly WSL training allocations, with no evident substantial competition from other GPU programs. No programs were closed and no configurations changed. One read-only status query timed out during approval and succeeded on retry. This did not involve training failure or retraining.

After acceptance of the first pair in `first_pair_acceptance.json` and `first_pair_review.json`, execution of the remaining 58 fits began, as recorded in `controller_full.log`, reusing the two just-verified fits from this batch. Each task must pass integrity checks and independent metric recalculation before the next can proceed. Completion of all 60 fits is not claimed here. The original 176 protected code and user files retained their digests. The four documents received append-only updates. The new `render_report.py` generator resides in the batch artifact directory outside training computations. It generates the formal report only after acceptance of the complete results.


**26.7 Completion of formal training and final acceptance (2026-10-20 UTC, Codex)**

This batch completed 60 new formal fits, with 10 contract fits and 20 node fits for each of reentrancy and access control. All used attempt_001, with no training failures, retries or OOM errors. The remaining 58 fits followed acceptance of the first pair. Each task proceeded only after the previous task passed integrity checks and independent recalculation from frozen labels. Earlier K/H1/H2 scores were excluded. No reruns were performed to select scores.

The `final_verify.log` and `final_summary.log` files record acceptance of 60 tasks. The `final_selection_audit.json` file rechecks all 60 complete histories, effective configurations, selection of best at the strict minimum validation loss and consistent reloading of 120 checkpoints. No temporary parameters were created during training forward passes or scoring. Backbone parameters were updated in all cases. The full report, `OVERALL_CV_RESULT_REPORT.md`, resides in the independent overall_cv_v1 batch.

**26.8 Primary and supplementary results**

The table reports equally weighted fold means for CV validation as percentages. Node tasks use HCG nodes. Corresponding CSV files preserve all per-fold precision and recall values, confusion matrices, sample standard deviations, OOF results and source identities.

| Task | Folds | HCG BF1 | HCG_DDG BF1 | ΔBF1 (pp) | HCG MF1 | HCG_DDG MF1 | BF1 higher/tied/lower |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | 5 | 94.1593 | 94.1593 | +0.0000 | 94.3452 | 94.3452 | 0/5/0 |
| Access control, contract | 5 | 93.5590 | 93.5590 | +0.0000 | 93.8316 | 93.8316 | 0/5/0 |
| Reentrancy, node | 10 | 96.0580 | 96.1027 | +0.0447 | 96.0088 | 96.0441 | 7/1/2 |
| Access control, node | 10 | 95.9723 | 95.8887 | -0.0837 | 96.8764 | 96.8063 | 2/4/4 |

The best checkpoints exhibited the following changes in prediction errors.

- Reentrancy contracts had 0 corrections, 0 new errors, 0 class changes and 142 floating-point probability changes.
- Access control contracts had 0 corrections, 0 new errors, 0 class changes and 114 floating-point probability changes.
- Reentrancy nodes had 33 corrections, 34 new errors, 67 class changes and 12036 floating-point probability changes.
- Access control nodes had 2 corrections, 7 new errors, 9 class changes and 7710 floating-point probability changes.

The following last-checkpoint results are supplementary and leave the prespecified best-checkpoint selection intact.

- Reentrancy contracts, last checkpoint. BF1 90.8867 → 91.0147 and MF1 90.8508 → 90.8236.
- Access control contracts, last checkpoint. BF1 85.9247 → 84.6752 and MF1 85.8996 → 84.0706.
- Reentrancy nodes, last checkpoint. BF1 97.1504 → 96.9109 and MF1 97.3135 → 96.9888.
- Access control nodes, last checkpoint. BF1 95.8010 → 94.1517 and MF1 96.6133 → 95.2075.

Neither contract task showed a discrete classification gain at the best checkpoint. Mean BF1 for reentrancy nodes increased by only about 0.0447 percentage points, with 33 corrections and 34 new errors. The difficult fold 8 scored approximately 67%, far below the roughly 99 seen in other folds. Probability shifts, equally weighted fold means and pooled OOF results require separate interpretation. Choosing whichever measure favors enhancement would bias the comparison. For access control nodes, best BF1 fell by 0.0837 percentage points and MF1 by approximately 0.0701 percentage points. Scores increased in 2 folds, tied in 4 and decreased in 4. There were 2 corrections and 7 new errors. The files buggy_18 and buggy_26 retained 87 and 42 errors, respectively. Pooled OOF BF1 declined slightly for both node tasks. This batch does not support consistent gains from the complete DDG.

**26.9 Coverage, limitations, resources and timing anomaly**

The enhancement includes only the four frozen forward relations. STATE_DEF_USE remains limited to 4 edges in the reentrancy node task and 5 in the access control node task. Access control has no EXTERNAL_CALL_BEFORE_STATE_WRITE edges. See `relation_support_gradients.csv` for training and validation support by canonical relation and fold, gradients and the audit of unseen relations. Sparse state DU links and extensive template repetition offer possible explanations but cannot individually establish why the gains were limited. Freezing the original labels permits a controlled comparison without establishing that the authors' ground truth is entirely correct.

Difficult files are distinguished by cohort and source SHA digest. Best-checkpoint errors for reentrancy buggy_18 were 252 → 252 and for buggy_36 were 60 → 57. See `file_error_analysis.csv` and the final report for access control buggy_18/26 and all files with changes. Labels were unchanged and difficult files were retained.

The fit timers totaled 9466.39 seconds. Peak allocated and reserved GPU memory were 2709.92 MiB and 2878.00 MiB, respectively, with minimum device-wide free memory of 19 MiB. The resource table retains measured values, parameter counts and epochs for each fold. Additional parameters, aggregation and optimization trajectories also differed across conditions, preventing attribution of the entire score difference to dependency semantics alone.

UTC monitoring jumped from 2026-10-19 14:21:20 to 2026-10-20 01:03:45, an interval of approximately 38545.86 seconds. The same access control node fold 2/HCG process continued and finished normally. Its monotonic training timer recorded 230.98 seconds. The cause remains unverified. Host suspension, scheduling or clock behavior may have contributed. No time was arbitrarily subtracted from the records, and neither retraining nor configuration changes occurred. Batch wall time and resource timings cannot be treated as speed benchmarks free from system effects. See `timing_gap_observation.json`.

**26.10 Delivery, verification and stopping point**

The new reporting and acceptance helpers reside only in the overall_cv_v1 artifact directory outside the frozen training source. The retained files include report.json, fold_results.csv, fold_statistics.csv, paired_deltas.csv, paired_statistics.csv, pooled_oof.csv, oof_predictions.csv, prediction_changes.csv, file_error_analysis.csv, relation_support_gradients.csv, resources.csv, code_overlap.csv and each fit's best.pt, last.pt, logs and receipts.

The test findings remain as stated in 26.4. All 23 new tests passed. The combined run yielded 727 passes and 1 historical-path failure. The same earlier test passed in the original worktree associated with the resource. No historical resource or execution code was modified to secure a clean run. Historical failure logs and explanations were retained. See `protected_after.json` for final preservation checks and `delivery_manifest.json` for delivery details.

The following verification commands were executed.

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
python -B -m scripts.DFG.experiments.overall_cv.control verify
python -B -m scripts.DFG.experiments.overall_cv.control summarize
~~~

The training entry point remains `python -u -B -m scripts.DFG.experiments.overall_cv.control run`. Verified successful receipts permit reuse. Failures require explicit retries. Recovery does not resume from an epoch checkpoint. Exact HEAD and asset bindings remain intact. Future archival commits require suitable read-only historical verification while preserving existing seals.

This phase ended after the complete original HCG versus full DDG comparison, analysis and documentation delivery. It did not initiate new seeds, a full seven-category evaluation, independent testing, new relations, complete storage or interprocedural analysis, or ablations of individual details. Further work should follow the complete error evidence. Adding relations solely to pursue higher scores is unwarranted. Codex implemented, executed, verified and analyzed the experiment.


## 27. 2026-10-20 | Verification of graph selection, weights and DDG effects following tied best contract scores (Codex)

**27.1 Background and scope**

The user questioned whether identical best scores on both contract tasks after adding the DDG indicated an execution error. No model or training code was changed and no retraining occurred. New inference verification scripts and records reside in `scripts/DFG/experiments/artifacts/paper_kfold/overall_ddg_recheck_20261020_v1/` in the development worktree. The original overall_cv_v1 and historical seals remain read-only.

**27.2 Checks and results**

The review traced actual variant graph paths in the worker, StageG model construction, HGT canonical relation messages and mean/stack contract pooling. All 20 best contract models were reconstructed from the original manifest. The two sets of graphs and weights had different SHA digests and correct bindings. All 20 predictions recomputed on the original CUDA device matched the exported probabilities value for value. After training, at least 707/734 shared parameter tensors differed in each fold, ruling out reuse of identical weights. Parameter counts changed from 4,526,962 to 4,715,746 and from 4,510,546 to 4,723,954, respectively.

Best-checkpoint probabilities changed for all 142 reentrancy and 114 access control contracts, with no class changes. Mean absolute probability changes were 1.20915/0.73557 percentage points. For example, spank_chain_payment.sol remained classified as vulnerable as its probability rose from 76.4798% to 87.4936%. The probability for reentrancy_bonus.sol fell from 44.4136% to 40.8495%, leaving it a false negative. F1 does not vary continuously with probabilities. Identical F1 cannot establish that the DDG was omitted.

**27.3 Message sensitivity diagnostic**

For the 10 enhanced best checkpoints, the DDG relation_msg slices were zeroed in memory only. The graph, schema and all other parameters were retained. Evaluation was repeated and the original state_dict restored. Logits changed in 10/10 cases. Maximum logit changes by fold ranged from 0.21835 to 1.36658 for reentrancy and from 0.21268 to 0.59024 for access control. Forward outputs returned to their exact original values in 10/10 cases. Predicted classes were unchanged. This check establishes that messages participate in numerical forward computation. It cannot substitute for a retrained model without DDG or a new formal ablation, since the relation structure and aggregation denominator were retained and the training history differs. No new fit was performed.

**27.4 Initial failure, limitations and delivery**

The first CPU recomputation stopped when the probability discrepancy of 3.477931e-5 exceeded the prespecified tolerance of 1e-5. The files recheck.py and run.log were retained. Formal training was unaffected. Checking on the original CUDA device without relaxing the tolerance gave 0 error for all 20 cases. The new files recheck_gpu.py, recheck.json, probability_examples.csv, raw_probability_audit.json, cpu_attempt_note.json and README contain the complete evidence. The frozen plan, seal, report, delivery records and SHA digests of all 20 best checkpoints remained unchanged.

Within the reviewed scope, the checks ruled out incorrect graphs, reuse of identical weights, export mismatches and complete absence of DDG message effects on the forward pass. They establish neither flawless DDG semantics nor consistent efficacy. The original primary conclusion stands. No thresholds were adjusted, last checkpoints substituted for best, labels changed or retraining performed. See the README in the new directory for details. Codex implemented, verified and analyzed this review.

## 28. 2026-10-20 | Integrity review and cross-check of label disputes before the next design stage (Codex)

**28.1 Objective and scope**

The user requested checks of the design and data before planning the next step. This was a read-only review of overall_cv_v1. The frozen DDG, HGT, tokenizer, labels, splits and trainer remained unchanged. There was no retraining. New records reside in `scripts/DFG/experiments/artifacts/next_step_review_v1/` in the development worktree. The date was 2026-10-20 UTC and still 2026-10-19 in the user's America/New_York time zone.

**28.2 New files, execution and verification**

The new `audit.py` independently reads JSON and CSV files with the standard library and invokes the reviewed control verify procedure, which checks hashes and JSON without deserializing graphs or models. All 60 fits in 30 pairs passed. The 186 source files, 503 frozen assets and receipt artifacts remained consistent. Independent recalculations matched all 120 sets of best/last confusion matrices and four metrics, 16 sets of means and sample standard deviations, and 16 pooled OOF results. Checks verified file and node identities, OOF uniqueness, disjoint training and validation sets, exactly one validation fold per file, bindings of actual configurations to initial parameters and graphs, best at minimum loss and last at the final epoch.

Of 685 canonical relation × fold records, 668 had training support and positive message-gradient magnitudes. The 17 without training support were retained without requiring nonzero gradients. Both conditions had identical node attribute digests and passed the audit of semantically shared initial parameters. Receipt hashes authenticated the original replay evidence for 120 checkpoints. This review performed no new GPU forward passes.

The initial audit misclassified attempt_001.log as an attempt directory. The original script and failure JSON were preserved. Restricting the count to directories corrected the issue while retaining the requirement for exactly one attempt per fit. Training did not fail and the assertion was not relaxed. Historical results remain unchanged.

**28.3 New finding on the overlap of errors with prior label disagreements**

The existing public_endpoints_verified_v1 difference records were matched by cohort/file/author_node_id/node_type/source SHA. No targets were changed and no scores were recomputed under alternative labels.

- Reentrancy had 216 nodes with author/public disagreements. Of 428 HCG errors, 199 were at disputed nodes (46.50%). The complete DDG still had 199 disputed errors among 429 errors.
- Access control had 137 disputed nodes. Of 211 HCG errors, 125 were at disputed nodes (59.24%). The complete DDG still had 125 disputed errors among 216 errors.
- Reentrancy buggy_18 had 214 disagreements and 197 counted errors. The corresponding figures were 2/2 for 0x627fa62ccbb1c1b04ffaecd72a53e37fc0e17839.sol. For access control, buggy_18 yielded 93/83, buggy_26 yielded 42/42 and parity_wallet_bug_2 yielded 2/0.
- The two buggy_18 files are distinguished by category and SHA digest. The public injection intervals have not been manually established as minimal vulnerable statements. Disagreement alone cannot establish that either the authors' or the local labels are entirely incorrect.

The existing code_overlap.csv shows identical node_type+code pairs in the training fold for 6556/6570 (99.79%) positive reentrancy validation nodes and 2948/2977 (99.03%) positive access control validation nodes. This measures node text overlap. It neither measures complete contract duplication nor independently establishes memorization. A valid file-level split can coexist with limited generalization across templates.

**28.4 Next design stage and excluded work**

The detailed proposal in NEXT_STEP_DESIGN.md begins with a limited, traceable review of label and task semantics for the 5 category/file combinations above. Disputes are recorded in a separate table, leaving formal labels intact. The complete DDG is frozen as v1. If undisputed cases confirm missing guard execution constraints, evaluate one restricted CONTROL_DEPENDENCE candidate. It reuses the semantic CFG and projection but combines DDG and control dependence, distinct from state Def-Use. Verify semantics and invariants first, without separate F1 runs for every detail.

If nodes, labels, features, splits, configurations and shared initialization are identical, subsequent work can cite the current HCG and complete DDG results and add only 30 candidate fits, including fold 0 from all four tasks. Changes to labels or other bindings preclude reuse of earlier training baselines. Retain both contract and node tasks. Report any additional cross-template protocol separately. The earlier CV results cannot be described as independent test results.

This phase did not perform new training, full label reconstruction, control dependence implementation, additional seed or seven-category experiments, or a rerun of all DDG unit tests. Existing unfavorable results and historical test failure records were preserved. Codex implemented, reviewed and analyzed the work.


## 29. 2026-10-20 | Cross-check of buggy_18 annotations in MANDO-HGT and MANDO-LLM (Codex)

**29.1 Background and scope**

The user first requested confirmation of whether the two versions' author annotations agreed for buggy_18. Reentrancy and access control files shared a filename but had different SHA digests and were examined separately. New audit scripts, JSON and reports reside only in `scripts/DFG/experiments/artifacts/buggy18_hgt_llm_comparison_v1/` in the development worktree. Graph construction, models, labels and training remained unchanged.

**29.2 Sources and execution**

The HGT HEAD was f791a855cd58b52420c7690200a90a415a449e1c. All six source, CSV and annotation JSON files across both categories matched `git show HEAD` byte for byte. Within each category, the HGT, LLM source_files and SolidiFI source files were byte-identical. Deduplicated line sets in the original JSON matched the union of CSV injection intervals. The frozen SHA digests of the authors' CFG + CG graphs were verified before loading with the existing restricted allowlist reader. Character provenance mappings converted original annotations without constant offsets. All assertions passed for both categories. All input SHA digests remained unchanged.

**29.3 Results and definitions**

Reentrancy had 324 distinct original HGT annotated lines and 300 after conversion. Of the 82 embedded LLM lines, 41 overlapped and 41 were out of bounds. The maximum was 840, compared with 738 raw source line positions and 525 preprocessed lines. Access control had 148 original and 148 converted lines. Of 46 LLM lines, 23 overlapped and 23 were out of bounds. The maximum was 687, compared with 560 raw line positions and 371 preprocessed lines.

Applying the same LLM HCG nodes and endpoint rule to the 424 reentrancy nodes gave 35 author-labeled positives and 249 positives when replaying HGT annotations. Labels differed at 214 nodes. Among 284 access control nodes, the corresponding counts were 17 versus 110, with 93 differences. Replaying the embedded author annotations produced zero discrepancies. The 249/110 values do not represent native HGT Slither graph node counts. The HGT source at `control_flow_graph_generator.py:46–47, 60–81` uses intersections of Slither source_mapping line sets. Its native range representation must be distinguished from LLM endpoints.

**29.4 Conclusions, unresolved issues and preservation**

The two released asset versions were confirmed to carry different annotations. The current DDG changes were ruled out as the cause. The evidence cannot distinguish historical source or annotation versions, coordinate conversion or differences in the authors' release procedure. The entire CSV injection interval was not treated as ground truth for the minimal vulnerable statement. Formal labels were retained and no more favorable scores were recalculated.

Complete evidence is in README.md, comparison.json and audit.py. Documentation updates were append-only. No new training, compilation, downloads or DDG test reruns occurred. After an auxiliary search failed because WSL lacked rg, read-only Python searches completed the check. Codex implemented, verified and analyzed this review.


## 30. 2026-10-20 | Targeted verification of sources, annotations and coordinates for five files (Codex)

**30.1 Scope, new files and preservation**

The data-first review requested by the user examined buggy_18 and 0x627fa62ccbb1c1b04ffaecd72a53e37fc0e17839 for reentrancy and buggy_18, buggy_26 and parity_wallet_bug_2 for access control. The new development directory `scripts/DFG/experiments/artifacts/targeted_label_review_v1/` contains audit.py, review_details.py, five sets of per-file JSON and Markdown, audit.json, range and category replay results, test logs and TARGETED_LABEL_REVIEW.md. The DDG, HGT, tokenizer, graphs, formal labels, training plans and checkpoints were unchanged.

**30.2 Source, node and coordinate verification**

The SHA digests of the authors' combined graphs matched the existing manifest. The review used the existing restricted graph reader. Relevant source, CSV and JSON files at SmartBugs commit 230e649, SolidiFI commit 4b0573e and HGT commit f791a855 passed byte-level checks against `git show HEAD`. The five local source_files matched the public sources. Of 1127 nodes, 1032 ordinary nodes matched exactly on AST anchors, text and endpoints. The 95 synthetic nodes were checked against historical markers, which do not necessarily identify actual execution lines. Surviving tokens matched between the original and preprocessed sources. Both provenance mappings agreed for the annotations reviewed here. Input SHA digests were unchanged.

**30.3 Results by category and evidence**

With identical graphs and endpoints, counts of author positives/public replay positives/differing nodes were 35/249/214 for reentrancy buggy_18 and 1/1/2 for 0x627. Access control yielded 17/110/93 for buggy_18, 21/63/42 for buggy_26 and 0/2/2 for parity. The 353 differences comprised 352 changes from 0 → 1 and 1 change from 1 → 0. Replaying embedded author records yielded zero differences, which does not establish correctness relative to the source.

The three SolidiFI files had 41/23/19 out-of-bounds author annotations. Their maxima of 840/687/687 exceeded the 738/560/233 original source lines. The author record for 0x627 belonged to unchecked_low_level_calls at processed line 11, attached to changeOwner. Public reentrancy raw line 94 mapped to processed line 75 at the if containing the call. For the other category, raw line 44 mapped to processed line 32 in its own source. Raw line numbers cannot be transferred across paths. Replay confirmed that HGT's original basename-only last-match function selects an unrelated category. This cannot establish the historical LLM execution chain or explain 11. The two parity function nodes 9496/9499 existed and matched public raw lines 226/233, yet their author labels were empty. Graph construction had not omitted the nodes.

**30.4 CSV boundaries, range policy and semantic limitations**

Of 105 intervals, 7 appeared questionable relative to visible function boundaries. A separate candidate assessed impact only. Adding lines 117..120 for reentrancy introduced only node 2709 for resetting the balance to zero. For access control buggy_18, removing the ordinary allowed declaration on line 224 and adding the template statement on line 227, among other adjustments, removed one node and added another. These 2 changes left the positive count at 110. Adding the closing brace on line 106 for buggy_26 changed no nodes. The total of 3 node changes cannot account for 353 disagreements. Neither the CSV nor formal labels were modified.

Replacing ordinary node endpoints with full spans added only 13 positives while retaining synthetic markers. The resulting data were excluded from training. Injection intervals need not identify the minimal root cause. Some tx.origin templates contain only require. The expression `to.call.value(amount);` lacks the subsequent argument list to execute the call and cannot establish that an external transfer occurred. The source was reviewed statically against historical Solidity documentation and SWC-106. No solc or EVM exploit verification occurred.

**30.5 Tests, failure records and delivery**

All 32 existing labeling pipeline tests passed, with 0 failures or skips and no warnings. All five-file review assertions passed and matched historical label_differences node by node. The initial range audit failed with a syntax error because a dictionary in the new script lacked a closing delimiter. The original script and log were preserved. Adding only the delimiter resolved the issue without relaxing assertions. Documentation writes initially encountered Windows command-length limits and a default sandbox denial for UNC access. Authorized native UTF-8 writes were used instead. Formal data remained unchanged, and documentation appends preserved the original byte prefixes.

The evidence was located, but the origin of the published coordinates, the missing parity label attachment and the semantics of injection intervals remain unresolved. The evidence establishes neither complete label correctness nor exclusive DDG responsibility for the errors. Revised labels would require a separate cohort and revalidation of the baseline. No new training, inference, relation extension or full DDG test run occurred. See TARGETED_LABEL_REVIEW.md. Codex implemented the checks, verified the results and reviewed the source.

## 31. 2026-10-20 | Consolidating the DDG on fixed author graphs and designing the next extension (Codex)

**31.1 User decision, scope and new file**

The user decided to suspend the annotation investigation and expedite completion of the DDG design using the downloaded author graphs. The read-only review covered development HEAD 021a6f55, Stage J/K capabilities, all folds of the overall CV results and the original design. A new document was added at `scripts/DFG/AUTHOR_GRAPH_NEXT_STAGE_DESIGN_2026-10-20.md` in the development worktree. The algorithms, author graphs, labels, tokens, models, plans, seals and training were unchanged. There was no graph construction, new fit or GPU forward pass.

**31.2 Implemented capabilities and research conclusions**

The current v1 includes four forward relations and restored coverage for restricted inheritance, modifiers and versions. The engineering workflow is complete within that scope. Comprehensive Solidity analysis remains unfinished. From original HCG to complete DDG, best BF1 remained tied for the two contract tasks at 94.1593/93.5590. Node scores changed from 96.0580 to 96.1027 for reentrancy and from 95.9723 to 95.8887 for access control. The evidence does not establish consistent improvement. Use the complete 5/10-fold results instead of a single fold near 99. Retain the author labels and all samples, documenting annotation disputes as limitations only.

**31.3 Recommended extension and code structure differences**

The recommendation is to evaluate a single integrated candidate with restricted CONTROL_DEPENDENCE directed from a condition to a controlled statement, retaining the four v1 relations. The resulting design combines DDG and control dependence and cannot be characterized as a new pure Def–Use method. Its rules are independent of vulnerability categories, labels and predictions. It supports confirmed guards, ordinary if statements, early exits and the existing subset of prefix modifiers. Other functions fall back at this layer without residual facts.

The review confirmed that semantic_cfg.py/models.py lack the required require-failure exits, a unified EXIT and complete branch metadata. A separate analysis IR is needed to preserve the previous DU and model CFG. The stage_f/model_adapter.py allowlist preserves forward direction for only four relations. A minimal separate adapter must register the new control edges to prevent unintended reflection. The overall_cv/common.py module scans the entire current DFG .py file set. Additional files trigger the old Runtime drift check. Subsequent read-only archive verification must follow the original plan manifest and leave the earlier seal intact. These are design findings. The corrections have yet to be implemented.

**31.4 Acceptance, training counts and reuse conditions**

Start with one integrated semantic test and checks of graph coverage and invariants for all four tasks. Individual details require no separate training. Do not start training if no new information can be projected or correctness checks fail. Once accepted, verify and reuse earlier HCG and HCG_DDG results. Add only 30 HCG_DDG_GUARD fits, counting 4 fold 0 runs across the four tasks and 26 remaining runs. Align shared parameters by type and relation from the saved untrained HCG_DDG initialization. Initialize new relations independently and deterministically. Retain the original fit_seed and numerical rules for each task. Never continue training from best or last. Report failed bindings before proceeding, without silently combining earlier results. A decline in F1 does not justify omitting folds or stopping.

**31.5 Documentation, references and excluded work**

The detailed design proposes a module layout and addresses counterexamples for postdominance and guards, modifier context, protection of frozen graphs, relation support, resource requirements and stopping criteria. References include Solidity 0.5.17 control structures, Solidity 0.4.26 modifiers and the official LLVM/Clang ControlDependencyCalculator. This phase only added documents and appended to existing ones. No new tests were run. Historical tests and gradient evidence were cited as prior results. Original HCG, HGT, tokenizer, labels, code and user changes were retained. No Git writes occurred. Training, interprocedural summaries, reverse DDG edges and the remaining five categories were not launched automatically. Codex implemented and analyzed the design work.
## 32. 2026-10-20 | Implementation of the integrated restricted control dependence candidate on the authors' HCG (Codex)

**32.1 Authorization, scope and protection of earlier code**

The user requested the next stage under the previous recommendation. The ge-sc-llm-ddg-v11 development worktree gained `scripts/DFG/control_dependency/` and `experiments/guard_extension/`, with separate artifacts under `artifacts/paper_kfold/guard_extension_v1`. The original author graphs, labels, 512-dimensional inside_token, file folds, four earlier DDG relations, HGT core and numerical training rules were retained. A protection manifest for 261 existing DDG, model and user code files was created and all SHA digests rechecked as unchanged. There were no Git writes, compiler downloads or label revisions.

**32.2 Semantics and projection**

The new models/cfg/analysis components build a separate control IR with explicit normal, exceptional and unified exits, reliable built-in binding, if/else, require/assert, early return/revert and the existing restricted prefix modifiers. Known true/false outcomes permit pruning. Full loops, divergence and implicit VM exceptions are outside scope. Direct control dependence is computed using postdominance, without transitive closure. Virtual exits are excluded from the model. Functions with unknown semantics fall back without committing partial control facts, retaining the original graph and v1 DDG.

The projection/pipeline components reuse the existing exact AST-to-source correspondence and append a single forward relation, CONTROL_DEPENDENCE. There is no nearest-line guessing, no addition of variable nodes and no use of labels or predictions to determine edges. Different relations may coexist between the same endpoints. Duplicate control edges retain evidence from multiple function contexts. Unsupported shared modifier contexts are kept separate across functions. A revert or emit without an original HCG endpoint still participates in semantic control flow. Only projection of the corresponding fact is omitted.

**32.3 Experiment integration and historical reuse**

The new model adapter reuses the original numerical functions for HGT construction and forward computation, explicitly adding CONTROL_DEPENDENCE to the forward relation set while preserving the previous adapter. The archive procedure verifies source, input and receipt lists from the earlier plan. All 60 overall_cv fits passed verification. Newly added standalone files do not falsely imply changes to earlier computations, and the original seal remains intact. The new training FIT reuses the original function code object, replacing only audit and checkpoint bindings.

CPU preparation reads the earlier HCG_DDG initialization at optimizer_steps=0 for each fold, copies all semantically shared parameters and checks tensor digests. New relations receive independent deterministic initialization. The original fit_seed, per-task learning rates and OneCycle, 50-epoch limit, patience 7, delta 0.001 and strict minimum validation loss criterion for best are retained. The new plan includes only 30 HCG_DDG_GUARD candidate fits. The four fixed fold 0 runs precede the remaining 26, which require successful correctness and resource checks. The old HCG/HCG_DDG models are not retrained. Verified successes are reused. Failure preserves evidence and halts execution, without automatic configuration reductions, CPU fallback or unbounded retries.

**32.4 New tests and resolved issues**

The original semantic, model and project regression suites yielded 413 passes with 31 existing warnings. The new integrated tests ultimately yielded 73 passes with 4 existing DGL warnings and 0 failures or skips, totaling 486 cases. The first new integrated run yielded 72 passes and 1 failure. The report passed a str to the restricted graph reader, which required a Path. Correcting the production invocation resolved the failure with the original assertions intact. The 001 log is retained.

Early core tests revealed that the existing grammar misgrouped `!msg.sender.send(amount)`. That form explicitly triggers fallback. Assertions for forward control edges passed on the parenthesized form. The grammar itself remains uncorrected. The initial stdout was not saved. The `semantic_implementation_notes.json` file explicitly identifies this as an execution observation without reconstructing a log. Initial projection failed because the missing TREE_SITTER_LIB_DIR caused selection of the Windows library. Setting the existing Linux library resolved it without installation or dependency upgrades. No solc or EVM tests were performed. Parsing checks cannot establish compilation or exploitability.

**32.5 Graph construction for the four actual tasks and resource preflight**

In order of reentrancy contracts, access control contracts, reentrancy nodes and access control nodes, node counts remained 18312/13432/12036/7710. New control edges numbered 3086/1929/2421/1384. Total edges after enhancement numbered 28605/21620/18638/13127. Under the adapter's actual directions, two-layer reachability gained 1690/1096/999/464 pairs and 1132/600/745/248 targets gained context. Each graph had 8 new canonical relations with training support across all 30 folds. Ordinary existing relations were reflected under the original policy. All enhancement edges were forward.

Supported/fallback function counts were 2325/1063, 2264/779, 1560/485 and 1636/322. The 2/6 file-level fallback cases in the contract tasks were retained unchanged. The 798/134/730/60 unprojected facts all arose from the earlier graph's lack of separate revert/emit anchors. R buggy18 gained 74 edges, AC buggy18/26 gained 37/29, and parity_wallet_bug_2 remained at 0. Coverage does not establish F1 improvement.

Initial resources included the existing mando environment with PyTorch 1.8.1+cu111 and CUDA available, about 3.5 GiB free on the 4 GiB RTX 3050, and 844 GiB of free WSL disk space. The first task gained 65664 parameters. Evidence is preserved in IMPLEMENTATION_REPORT.md, the new graph build/manifest.json and seal, coverage/invariants/support and build_review.json. Formal training results will be appended below. This entry makes no score prediction. Codex implemented, reviewed and executed the work.
**32.6 Acceptance of four formal fold 0 fits and continuation (2026-10-20, Codex)**

The first four fold 0 runs were formal fits counted toward the 30 candidate results, with no separate smoke-test designation. Best Buggy-F1 was 84.6154, 90.0000, 99.6487 and 99.4652 for reentrancy contracts, access control contracts, reentrancy nodes and access control nodes, respectively. Both contract tasks and the access control node task tied the earlier HCG_DDG on the same fold. Reentrancy nodes declined from 99.8245 to 99.6487. No design change or retraining followed ties or declines. All best/last predictions matched exactly after reloading. Scoring created no temporary parameters.

In addition to controller verification, independent checks established that best_epoch corresponded to the minimum validation loss in history and last_epoch to its final entry. Exported classes agreed with the direction of the binary probabilities. Actual supervised CONTROL_DEPENDENCE gradients appear under `gradient_audit.epochs[].enhancement_relations`. The `ddg_relations` field serves compatibility with the old scalar audit. The new canonical message gradients were nonzero at every epoch in the four fold 0 fits. They were recorded after backward and before optimizer.step, distinguishing them from parameter changes due to weight decay. See fold0_acceptance.json and fold0_independent_review.json.

After all four fold 0 fits passed numerical, input, gradient and checkpoint acceptance checks, the remaining 26 candidate fits proceeded in the frozen order. The four fits and 60 earlier baseline fits were reused. The controller records each START, VERIFIED and TASK_ACCEPTED event in full_controller_001.log. F1 is excluded from the advancement criteria. This entry records the status at authorization. Complete results follow separately.

**32.7 Scope boundaries identified during read-only cross-review while training (Codex)**

The `control_dependency/cfg.py` module does not recursively verify expressions within address-conversion receivers. The robustness probe `address(unresolved()).call("")` may bypass fallback for unknown bindings. Ordinary bound calls already model only may-return/may-revert without analyzing callee termination summaries. The probes were not compiled, so their language-level validity remains unverified.

An exact AST review of 256 distinct source path/SHA combinations and 10434 function results across the four tasks identified nested receiver calls only in handleAllocation/handleWithdrawal of the access control contract 0x000c100050e98c91f9114fa5dd75ce6869bf4f53.sol. Both functions had already fallen back in full, yielding 0 semantic, projected and published facts. No supported function matched, so this defect did not affect the batch's enhanced graphs. It remains a correctness issue for the next version. The sealed code, graphs and plan remain unchanged. No functions were removed or experiments reselected. See readonly_receiver_review.json.

The legacy `control_dependence_edges=False` in modifier_context comes from earlier prefix modifier metadata and cannot determine whether the new control edges exist. Interpret current facts, edges and training through the new relation and its evidence. The field's ambiguity was documented without altering earlier evidence. The current implementation covers a subset of explicit control and exceptions. Complete Solidity/EVM control dependence remains outside scope.

A read-only result format check initially treated the prediction JSON list as a dictionary and called items, causing an error. Acceptance was completed by reading the actual list. This auxiliary read wrote neither models nor predictions, and training was unaffected. All 261 original code file SHA digests matched again.
**32.8 Completion of 30 candidate fits and joint verification of 90 results (2026-10-20, Codex)**

After the four fold 0 fits passed numerical and resource checks, the remaining 26 ran in frozen order, covering 5 folds per contract task and 10 per node task. The 30 formal HCG_DDG_GUARD fits all used attempt_001, with 0 training failures, 0 retries and 0 OOM errors. Reusing 30 results per condition from HCG and HCG_DDG in overall_cv_v1 read-only yielded 90 models and 180 sets of best/last scores. Earlier baselines were not retrained. Neither smoke tests nor failed retries were counted as additional independent experiments. Checks passed for success receipts, earlier computational source, fixed inputs, initial parameters, configurations, graph relations and label identities. The plan file SHA digest was b621cbc44e5651a421c6417924792cf64f048d464d1b138ebeac1002d6648dd6.

The new candidate retained the original task configurations. Initial/maximum learning rates were 0.0005/0.01 for contracts and 0.0002/0.005 for nodes. It retained Adam/OneCycle, the 50-epoch limit, patience 7, delta 0.001 and strict minimum validation loss selection for best. Last was saved separately. The full fixed-graph forward pass, train supervision and use of the same validation set for model selection and scoring were unchanged. The new relation had support in all 30 folds. No folds were chosen, samples removed, thresholds adjusted or seeds changed based on scores.

**32.9 Best, last and changes in errors (CV validation)**

The table reports equally weighted fold means at the best checkpoints. HCG is the baseline trained locally on downloaded author graphs. Its scores are separate from published paper values. The unit of scoring remains the HCG node. No F1 on deduplicated source lines is reported.

| Task | HCG BF1 | Previous complete DDG BF1 | DDG plus control dependence BF1 | Candidate − DDG (pp) | Candidate − HCG (pp) | Candidate MF1 | Higher/tied/lower vs. DDG |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | 94.1593 | 94.1593 | 94.1593 | +0.0000 | +0.0000 | 94.3452 | 0/5/0 |
| Access control, contract | 93.5590 | 93.5590 | 93.5590 | +0.0000 | +0.0000 | 93.8316 | 0/5/0 |
| Reentrancy, node | 96.0580 | 96.1027 | 96.1210 | +0.0183 | +0.0630 | 96.0643 | 3/2/5 |
| Access control, node | 95.9723 | 95.8887 | 95.9171 | +0.0284 | −0.0553 | 96.8155 | 3/4/3 |

Sample standard deviations of paired BF1 differences for the two node tasks were 0.4513 and 0.2871 pp, respectively. Small mean increases do not establish consistent improvement. Access control remains below HCG. Between-fold standard deviations differ from the variance across independent seeds. Large node counts cannot substitute for independent experiments.

Last-checkpoint scores in HCG/previous DDG/candidate order were 90.8867/91.0147/91.6169 for reentrancy contracts, 85.9247/84.6752/84.5429 for access control contracts, 97.1504/96.9109/97.1342 for reentrancy nodes and 95.8010/94.1517/94.1214 for access control nodes. Higher last scores never replaced best. The directions of best and last changes did not always agree. Separate tables preserve complete means and standard deviations, precision and recall, fold results and pooled OOF scores. Pooled OOF remains CV validation.

Comparing best candidate checkpoints with the previous DDG, both contract tasks had identical predicted classes (unchanged at 8/7 errors). Every probability changed, with mean absolute differences of 0.004435/0.004328. Reentrancy nodes had 44 class changes, comprising 25 corrections and 19 new errors, reducing total errors from 429 to 423. Access control had 12 changes, with 7 corrections and 5 new errors, reducing total errors from 216 to 214. Only 8 changed reentrancy nodes were direct control-edge endpoints. None of the 12 changed access control nodes was an endpoint. Files without new edges can also change. The effects of overall optimization cannot all be attributed to direct error correction by control edges.

Difficult files were distinguished by category and source SHA. Reentrancy buggy_18 gained 74 control edges and remained at 252 errors. The file buggy_36 gained 73 edges and went from 57 to 59 errors. The simple_dao file gained 2 edges and remained at 4 errors. Access control buggy_18/26 gained 37/29 edges and remained at 87/42 errors. Despite zero new control edges, parity_wallet_bug_2 went from 3 to 1 error. The main difficult cases remain unresolved. These observations did not prompt label changes or file exclusions.

**32.10 Integrity, supervised gradients, resources and independent recalculation**

Final verify/summarize checks passed. In all 30 fits, best corresponded to the strict minimum loss in history and last to the final epoch. Losses and probabilities were finite. All 60 new best/last checkpoints reproduced predictions exactly on reload, with no parameter creation during scoring. Independent recalculation of 180 sets of metrics and confusion matrices from 60006 complete OOF identity records across three variants matched the CSV files. All 240 new canonical relation × fold entries had training support and nonzero supervised message gradients. All 5464 per-epoch enhancement_relations entries were nonzero and recorded after backward and before the optimizer step. Changes caused by weight decay were excluded as a substitute for gradient evidence.

The original regression tests yielded 413 passes and 31 warnings. The new integrated tests yielded 73 passes and 4 warnings. The final 486 selected cases had 0 failures or skips. This scope does not cover every repository module. The initial failed test, grammar ambiguity, library path issue and auxiliary read-only error remain documented. No compiler was downloaded and no solc or EVM verification was performed.

Fit times by task totaled 976.74/692.15/2041.18/1249.37 seconds, for a reported total of 4959.45 seconds or approximately 82.66 minutes. This sums monotonic fit timers and excludes preparation and acceptance. Peak allocated memory was 2894.40/2159.13/1883.61/1250.32 MiB, peak reserved memory was 3068/2252/2048/1364 MiB and minimum free memory across the device was 29/31/63/550 MiB. Each task added 65664 parameters. All fits ran sequentially, without OOM errors, configuration reductions or CPU fallback. Historical timings under different background loads provide no basis for claiming a speedup.

For clarity, the 25519/19691/16217/11743 counts referenced in Section 32.5 are total HCG_DDG edges before adding control edges. They include the original CFG/CG edges as well as the added DDG edges. The 8 new canonical combinations still represent only 1 new relation, CONTROL_DEPENDENCE. The 261 original code and user file SHA digests and HEAD 021a6f55 were rechecked as unchanged.

**32.11 Final artifacts, correction of the analysis denominator and stopping point**

All new final outputs reside in guard_extension_v1. They comprise RESULT_REPORT.md, RESULT_TABLES.md, analysis_summary.json, final_independent_review.json and protected_after.json, alongside the existing report.json, CSV files, 90 result references, 30 new receipts and dedicated coverage and error review JSON files. Updates to training_changes/HANDOVER in both worktrees only appended this record. The README and implementation report gained only the final entry points, preserving historical snapshots.

The file prediction_changes.csv is a sparse change table. The initial auxiliary analysis_summary used the sparse row count for the population and as the denominator for the mean absolute probability difference. The corrected version uses the complete identity-aligned OOF sample counts of 142/114/12036/7710 and explicitly retains changed_rows/unchanged_rows. For instance, the best reentrancy node results contain 12035 changed rows out of 12036 total rows. Only the new analysis summary changed. Formal predictions, F1, report.json, CSV files and sealed training code remain unchanged.

Recursive verification of calls nested within receivers remains pending for the next version. Both occurrences in this batch had already fallen back and produced zero facts, leaving all four graphs unaffected. There was no silent seal modification or rerun. The restrictions on explicit control and exceptions, opaque handling of ordinary calls, ambiguity in older modifier metadata, absence of compiler verification and disputed author labels remain documented.

The implementation and experimental workflow are complete within the stated scope, but the evidence does not establish consistent improvement. The study makes no claim of comprehensive Solidity DDG coverage, benefits across all seven categories or generalization on an independent test set. Further work should first resolve the known binding limitation and then assess value using existing predictions and semantic evidence. Neither adding relations nor selecting favorable scores can establish improvement. This phase ended without starting a new seed, the remaining five categories, independent testing or additional training. Codex implemented, trained, verified, analyzed and documented the work.

## 33. 2026-10-20 | Stratifying errors by label status and diagnosing the existing contract readout (Codex)

**33.1 Authorization, scope and new files**

The user requested the next stage proposed in the preceding review. This stage stratified errors by label context, examined mean pooling at contract level and developed the next study design without retraining. It left the authors' graphs and labels, node features, DDG/HGT, original training code and sealed plans unchanged. Development HEAD remained 021a6f55ac9e3f94fc70feb441ff48b51b6a92ea. The record uses US Eastern time on 2026-10-20. Some artifacts have UTC timestamps on the following day.

New development files were `scripts/DFG/experiments/readout_diagnostics/{__init__.py,core.py,contract_readout.py,label_context.py,summarize.py,README.md,tests/test_core.py,tests/test_label_context.py}`. Separate outputs are in `artifacts/readout_diagnostics_v1/`. Only this section and a short handover note were appended to the existing documents in both trees. Earlier user changes were retained.

**33.2 Label strata, identity checks and results**

The analysis reused the audit of source text and annotations for five files without reconstructing the labels. Checks by cohort, file, source SHA, original node ID and type covered the frozen predictions from 60 node-level fits, 353 known disagreements, graph/label/feature bindings and export digests. Only the 1,127 reviewed nodes were assigned to REFERENCE_AGREED or DISPUTED. The other 18,619 remained UNREVIEWED. Unreviewed nodes cannot be assumed clean. The 59,238 rows across three configurations represent 19,746 distinct nodes. Projection from public endpoints has not been certified as semantic ground truth. Official targets were retained.

For the best checkpoints, the counts of errors in the reference-agreed, disputed and unreviewed strata, respectively, were 55/199/174 for reentrancy HCG, 55/199/175 for DDG and 55/199/169 for GUARD. Access control yielded 6/125/80 for HCG, 7/125/84 for DDG and 5/125/84 for GUARD. All 6 net errors eliminated by GUARD relative to DDG for reentrancy came from the unreviewed stratum. The net reduction of 2 errors for access control came from two reference-agreed nodes in parity. GUARD still made 3 more errors overall than HCG. There was no improvement in the disputed stratum.

For the three difficult files, results at the best checkpoints were identical across configurations. Reentrancy buggy_18 had 252 errors (197 disputed and 55 agreed), access control buggy_18 had 87 (83/4) and access control buggy_26 had 42 (42/0). All were contract-level true positives. Localization errors must be distinguished from missed contracts. The separate last-checkpoint counts in HCG/DDG/GUARD order were 9/214/61, 9/215/122 and 11/215/77 for reentrancy and 2/134/95, 5/134/197 and 7/134/193 for access control. A favorable last checkpoint cannot replace the best checkpoint.

**33.3 Contract diagnostics and preservation of the original computation**

The overall_cv archive and guard_extension plan were checked read-only. The manifest supplied graph, label, source and checkpoint locations. The study ran full-graph forward passes on the original CUDA device for 30 existing best checkpoints across two contract tasks, five folds and three configurations. Hooks captured the final HGT output and actual classifier input. The checks used `node_ids_dict` and the original `node_id`. The reported model output retained mean pooling and the linear classifier. Model state digests, gradients and input SHAs were checked before and after execution.

The export comprised 768 validation-file records and 95,232 node contribution records. Each file used only the model for its own validation fold, with `score_role=cv_validation`. All 512 paired file comparisons across configurations showed probability changes, with 0 predicted class changes. The maximum difference from historical probabilities was 1.1921e-7, below the original 1e-5 threshold. All three configurations gave TP 66/TN 68/FP 3/FN 5 for reentrancy and TP 51/TN 56/FP 1/FN 6 for access control.

The reference contribution was `(d·h_i)/N`, with the bias kept separate. An internal node score does not predict node vulnerability. The authors' node targets were used only for descriptive grouping after the forward pass. The authors' label test requires `is not None`, which cannot be replaced by `bool`. The two graphs exhibited no difference due to empty-value semantics. The generic implementation was nevertheless corrected and covered by a regression test.

**33.4 Numerical failure, rationale for correction and evidence**

In attempt_001, the first model reproduced the predictions but failed the direct 1e-4 comparison between the float64 reference margin and the actual CUDA result. The failure, log, runtime_snapshot and read-only float32_probe were retained. The snapshot SHA matched the initial plan. The failure occurred in diagnostics, outside training. The probe observed logits of approximately ±1, ruling out cancellation of a large common logit in this case.

Only the new diagnostic procedure changed. Replaying F.linear on the actual pooled input with identical device, dtype, batch, weights and precision flags must satisfy torch.equal. The historical probability criterion remains unchanged. The float64 contribution identity must hold to 1e-10. Numerical residuals from pooling and the head are reported separately, without attribution to nodes or bias. When reference and actual classes differ, reference contributions cannot explain the actual classification. Counts of failures under the original thresholds remain available. The correction went beyond increasing a tolerance.

attempt_002 succeeded. Exact head replay passed for 30/30 models. Reference and actual classes differed in 0/768 cases. Maximum float64 identity error was 3.553e-15. Maximum pooling and head margin residuals were 5.162e-7 and 8.0242e-4, respectively. The previous thresholds failed for 211/768 logit comparisons and 330/768 margin comparisons. The matmul/cudnn setting allow_tf32=true records the environment. Without a controlled comparison of precision settings, the differences cannot all be attributed to TF32.

The 30 successful forward passes, 1 failed diagnostic pass and 1 numerical probe totaled 32 forward passes with 0 fits or backward passes. Initially 27 tests passed. After supplementation all 33 passed with 0 failures or skips and no warnings. Tests covered altered logits, pooling errors, residual separation, nonfinite historical probabilities, original label semantics and corruption of labels or identities. No critical error assertion was removed or weakened. The summary independently checked 30 matrices, all table SHAs, individual and merged tables, and identity counts.

**33.5 Findings and limits of interpretation**

All HCG false negatives contained positive local evidence (5/5 for reentrancy, 6/6 for access control), as did 65/68 and 56/56 correctly identified benign contracts. This cannot establish mean pooling as the sole bottleneck or justify selecting the maximum node score. For reentrancy, missed vulnerable graphs averaged 14.6 nodes and correctly detected vulnerable graphs averaged 181.26. For access control, the corresponding means were 51.17 and 145.16, with a median of 14.5 among false negatives. These observations do not support dilution by graph size alone.

The export included complete TP/TN/FP/FN contributions, all 15 distinct misclassified files and top-3 examples. The examples may include negative scores, hence the filename error_top_nodes instead of positive. The trained parameters differ across configurations. Changes in contributions cannot isolate the causal effect of additional edges. Evidence of consistent improvement from the DDG or independent generalization remains lacking.

**33.6 Next design, revisions and unexecuted work**

NEXT_STAGE_DESIGN.md freezes the existing DDG and control relations and retains a single contract readout candidate. It weights nodes within each file using `softmax(a·h)`. Initializing a to zero makes the initial computation mathematically equivalent to mean pooling. A hidden dimension of 128 adds 128 parameters. The original classifier is retained without an MLP, rules, top-k or node-level label supervision. The aim is to learn which evidence is informative instead of retaining every high local score. At this stage the design was unimplemented and there was no `--readout attention` training argument.

The planned 2×2 comparison crosses the authors' HCG and the fully augmented graph with mean and attention readouts, using 5 folds for each of two tasks. If all historical mean runs have verifiable bindings, only 20 additional contract-level fits are required. Interface and memory checks come first. Fold 0 may count toward the study, and folds with worse results must be retained. The study examines the incremental effect of attention on the augmented graph relative to HCG. Gains on both graphs alone support only a readout improvement. Additional parameters and altered optimization trajectories remain limitations. This stage did not automatically execute the 20 fits or add node training, seeds, the other five categories, independent tests or new semantic relations.

**33.7 Resources, deliverables and integrity checks**

The 30 successful diagnostics took 670.16 seconds including archival checks, hashing and export. Peak allocated memory was 631.81 MiB and peak reserved memory was 654 MiB. Models ran sequentially, one at a time, without OOM or CPU fallback. Previous computational files and input/checkpoint digests remained unchanged. There were no Git writes, solc runs or dependency upgrades in this stage. The complete historical DDG regression suite was not rerun.

Deliverables include DIAGNOSTIC_REPORT.md, NEXT_STAGE_DESIGN.md, four label_context tables and JSON, both contract_best attempts and 30 receipts, grouped and paired analyses, all errors and node examples, and test and execution logs. The README for the new code records actual commands and the prohibition on overwriting prior outputs. The failure and design revisions are documented. Both document trees retained their previous byte prefixes. Codex implemented, ran, reviewed and documented this work.

## 34. 2026-10-20 | Comparing contract-level attention readouts on the authors' fixed graphs (Codex)

**34.1 Authorization, scope and new files**

The user requested implementation of the next stage as planned. This stage implemented the single attention candidate in Section 33.6 in a separate development directory, `scripts/DFG/experiments/readout_attention/`, with independent outputs in `artifacts/paper_kfold/readout_attention_v1/`. Historical mean results were reused to avoid retraining the baseline. Development HEAD remained 021a6f55ac9e3f94fc70feb441ff48b51b6a92ea. The authors' graphs, labels, 512-dimensional inside_token inputs, original DDG/control algorithms, HGT layers, file folds, numerical training functions and earlier batch seals were retained. All existing documents were extended by appending text. Prefix SHAs are in readout_attention_implementation_v1/documentation_prefix_before.json.

The new files were __init__.py, common.py, model.py, runtime.py, training.py, checkpoint.py, checks.py, worker.py, prepare.py, preflight.py, control.py, report.py, README.md and tests/{test_model,test_report,test_integration}.py. Only ge-sc-llm-ddg-v11 received code. Detailed changes and a short handover were appended in both working trees. No pull, checkout, reset, commit, push, dependency upgrade or compiler download took place.

**34.2 The single model change, numerical reuse and gradient audit**

AttentionGraphClassifier inherits from the original guard model. It retains the HGT forward pass on the full fixed graph and the original classifier, replacing only the per-file mean with `alpha=softmax(h @ a)` and `sum(alpha*h)`. The trainable 128-dimensional vector a starts at zero. There is no additional bias, MLP, top-k, label rule or random initialization draw. Each file uses all of its original nodes, with normalization confined to that file. Original node types, canonical relations and direction adapters are unchanged. Zero initialization is mathematically equivalent to mean pooling. Floating-point reduction errors are recorded separately. No zero-vector branch bypasses the attention gradient.

The new FIT and original paper training loop share a code object. The handler manages only the model, metadata, checkpoint and observational audit. HGT gradient statistics cover only gcs/adapt_ws. Readout gradients are reported separately so updates to a cannot be mistaken for HGT connectivity. Valid zero gradients and registered relations unseen in training are allowed. No parameters are created at test time, labels are excluded from graph construction and pooling, and no fit starts from trained weights.

The new checkpoint format author-hcg-attention-paper-checkpoint-v1 binds graph_kind, readout version, provenance of the original mean results, graph/label/feature/schema identities, original initialization SHA and tensor digest, and configuration. The primary evaluation remains CV validation. The same validation set selects and scores the best checkpoint, precluding interpretation as an independent test. The best checkpoint strictly minimizes validation loss. The last checkpoint is saved separately, even if its score is higher.

**34.3 Frozen comparison matrix, historical archives and initialization**

Each of the two contract tasks uses 5 folds for HCG and HCG_DDG_GUARD. Only attention requires new fits, for a total of 20. The mean comparisons use 10 completed contract runs each from overall_cv_v1 and guard_extension_v1 in read-only mode. The new runs/HCG directory denotes HCG with attention. The earlier mean model was not retrained. Node classification does not use contract pooling. This stage added no node fits, additional seeds, other five categories or new relations.

The prepare step applied the relevant archive checks while leaving the old seals intact after adding directories. All 20 historical mean results, 20 untrained initializations, 10 fold partitions and the semantic alignment of shared parameters were verified. The new model copied every existing parameter tensor exactly. Only the new vector a was initialized to zero. The procedure retained optimizer_steps=0 and each fold's original fit_seed. Initial weights must not come from smoke, best or last checkpoints.

The new plan froze 20 jobs, 10 task-fold manifests, 692 assets, 207 files of prior runtime code and 15 new Python files. An independent CPU review verified 917 file SHAs. Shared parameters matched for 10 graph pairs. Historical configuration, supervision, graph and source identities matched exactly for all 20 runs. The code and assets were frozen once formal training began.

Both contract tasks used 512-dimensional inputs, hidden dimension 128, 2 layers, 8 heads, dropout 0.2 and use_norm=True. Adam used an initial LR of 0.0005, OneCycle maximum LR of 0.01, div 20, final_div 1, cycle_momentum=True, weight_decay 5e-6, the original steps per epoch, at most 50 epochs, patience 7 and delta 0.001. The node-task rates of 0.0002/0.005 did not apply. Restoring fit_seed from the original manifest for each fold prevented the preceding fit's epoch count from affecting the next random initialization.

**34.4 Tests and preflight checks for four actual tasks**

All 36 new tests passed (15 model, 14 report and 7 integration), as did 57 guard_extension/readout_diagnostics regression tests. In total, 93 passed with 0 failures or skips and 4 existing DGL distutils deprecation warnings. Small CPU graphs of both kinds were run for 2 epochs each to verify best/last checkpoints and exact repeatability from the same initialization and seed. Tests rejected disconnection of either HGT or readout gradients and corruption of graph, label, feature, schema, initialization or historical bindings. These interface checks are excluded from formal results. Logs are in readout_attention_implementation_v1. The checks did not cover every historical DDG test.

After preparation, 4 real fold-0 GPU preflight runs passed with zero optimizer steps. HGT outputs were identical. Maximum absolute errors were 2.384e-7 for pooling and 2.1249e-5 for logits (within the prespecified 1e-4 bound). Initial predicted classes matched, alpha was uniform, only 128 parameters were added and the original initialization was unchanged. Readout gradient L1 norms in reentrancy HCG/GUARD and access control HCG/GUARD order were 1.498769/1.496806/2.880494/2.879886. HGT gradients were nonzero in all cases. Without optimizer updates these checks do not measure peak memory during formal training.

Peak allocated memory in the same order was 2041.36/2829.56/1491.36/2097.93 MiB. Minimum device-wide free memory was 34 MiB. The environment remained mando/PyTorch 1.8.1/DGL 0.6.1 on an RTX 3050 with 4 GiB. Preflight and formal training used the same shared GPU lock. Models ran sequentially without graph or hyperparameter changes, automatic CPU fallback or termination of user programs.

**34.5 Acceptance criteria for four formal fold-0 fits and execution rules (interim record)**

The first 4 formal fold-0 fits cover both tasks and both graphs. After verifying finite loss, inputs, independent gradients, best/last reloads and prediction consistency, run the remaining 16 fits in the frozen order. The four initial fits count toward the 20. There is no separate training smoke run or selection by score. Reuse successful folds after validation. On failure, retain the attempt and stop. Only explicit diagnosis permits a complete retry, with no epoch-level resumption or new seed.

At the time of writing, both reentrancy fold-0 fits were complete, with identical best BF1 of 84.6154 and last BF1 of 88.8889. Access control was running. Ties prompted no changes to parameters, seed or fold. Complete results follow in later entries. Acceptance depends on experimental correctness, irrespective of score gains. All results are CV validation scores. Difficult localization cases belong to previous node experiments. This batch makes no claim to have resolved those errors. Codex implemented, executed, reviewed and documented the work.

**34.6 Acceptance of four formal fold-0 fits and clearance for full five-fold evaluation (Codex)**

All four fold-0 runs finished. Best BF1 was 84.6154/84.6154 for reentrancy HCG/GUARD and 90.0000/90.0000 for access control, tying the corresponding mean results. All 8 best/last reloads were exact. Readout and HGT gradients and actual parameter updates were verified separately for all 4 runs. Each added 128 parameters. No nonfinite loss or OOM occurred. Each reentrancy run took 14 epochs (zero-based best 6/last 13) and each access control run took 15 (best 7/last 14). Separate last results of 88.8889/88.8889/90.9091/90.9091 did not replace the best results.

An independent CPU check verified every checkpoint state and file SHA, binding, optimizer step count and scheduler state. It recomputed the strict minimum determining best, delta/patience, OneCycle LR and beta1 for every epoch, and confirmed the prediction confusion matrices and BF1/MF1. The first review showed an L1 update discrepancy of 0.000732/111850, approximately 6.5e-9 in relative terms. It arose from the order of float32 reductions with 1 review thread versus 2 original worker threads. A repeat using the original 2 threads matched bit for bit. Training, weights and thresholds were unchanged.

The evidence is in fold0_acceptance.json and fold0_independent_review.json. Once the correctness checks passed, the remaining 16 fits began. The controller reused the four initial folds and continued despite the F1 ties. The four new models required 596.20 seconds of fitting in total. Formal peaks and final resource usage were aggregated after all folds. A further CPU check of the 20 initializations found 7,240 shared tensors bitwise identical. The zero-support CONTROL_DEPENDENCE field in the HCG audit is a statistic only. It adds no empty canonical relation.

A misplaced parenthesis in a temporary progress query caused a SyntaxError during training. The read-only query was corrected and rerun. It affected neither the worker nor formal artifacts and was excluded from training failure counts. Runtime code, earlier inputs and plans remained unchanged. Final results were appended subsequently. Codex implemented, reviewed and documented the work.

**34.7 Completion of all 20 formal fits and joint verification of 40 results (Codex)**

The remaining 16 fits completed. Including the four initial folds, all 20 used attempt_001, with 0 training failures, 0 retries, 0 OOM events and 0 nonfinite losses. Two contract tasks with 5 folds and attention on both graphs yielded 20 new models. Read-only reuse of 20 historical mean models gave 40 models and 80 best/last metric sets. The controller verified each task before continuing. full_controller_001.log ended with exit 0. Final control verify/summarize passed. The independent final_independent_review.json verified all 40 new checkpoint file and tensor digests, bindings, optimizer and scheduler states and per-epoch rules. No sealed source code, data or configurations changed during training.

Complete outputs comprise 40 best and 40 last rows, 16 mean and SD rows, 16 pooled OOF rows, 1,024 file-level OOF rows covering the four comparison cells, and 2,048 best/last file error records. Both tasks were aligned by cohort, fold, file and source SHA. Metrics and confusion matrices were recomputed independently from predictions. Matching did not rely on CSV row numbers or filenames alone. The sparse table of probability changes does not supply a complete denominator. The new batch includes RESULT_REPORT.md, RESULT_TABLES.md, resource_summary.json and independent_analysis.json for each task.

**34.8 Primary best-checkpoint results and observed error transitions (CV validation)**

| Task | HCG mean BF1 | HCG attention BF1 | Augmented mean BF1 | Augmented attention BF1 | Attention minus mean, HCG/augmented (pp) |
| --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | 94.1593 | 93.5157 | 94.1593 | 94.1593 | −0.6437 / +0.0000 |
| Access control, contract | 93.5590 | 92.7619 | 93.5590 | 90.5564 | −0.7971 / −3.0026 |

MF1 in the same order was 94.3452/93.6245/94.3452/94.3452 for reentrancy and 93.8316/92.9588/93.8316/91.1449 for access control. For reentrancy, counts of folds with higher/equal/lower BF1 under attention relative to mean were 0/4/1 for HCG and 0/5/0 for the augmented graph. Access control yielded 0/4/1 and 0/3/2, respectively. Paired baselines came from local runs, independently of the paper's scores.

For reentrancy, HCG attention introduced a false positive on 0x67793426747f8c79332520c1291c4fc6443c8407.sol in fold 2. Augmented attention corrected the previous false positive on 0x12345678979f29ebc99e00bdc5693ddea564ca80.sol while introducing a false positive on 0x677934..., leaving 8 errors. Equal F1 therefore does not imply identical predictions. The five original false negatives on modifier_reentrancy, reentrancy_bonus, reentrancy_simple, simple_dao and etherstore persisted.

For access control, both attention variants introduced a false positive on 0x0c7b8eedd028f3730e7b0f3dc032e916302f09b4.sol in fold 3. Augmented attention also missed proxy.sol and rubixi.sol in fold 1, resulting in 0 corrections and 3 new errors relative to augmented mean. The original six missed vulnerable contracts persisted across all four cells. Both buggy_18 cases and AC buggy_26 were already true positives at the best contract checkpoints. No new node fits were performed, so no correction of localization errors can be claimed.

The primary interaction was (augmented attention − HCG attention) − (augmented mean − HCG mean). For reentrancy, +0.6437 pp arose solely from poorer HCG attention performance. Augmented attention did not exceed the original mean result. For access control, −2.2055 pp was concentrated in the two additional false negatives in fold 1, whose difference was −11.0276 pp. Predicted probabilities changed for 142/142 or 114/114 files in every primary best comparison. Attention was active but yielded no consistent net benefit. Additional parameters and altered optimization trajectories preclude attributing the changes solely to DDG semantics.

**34.9 Last checkpoints, resource use and gradient evidence**

In HCG mean/attention and augmented mean/attention order, last BF1 was 90.8867/93.0421/91.6169/92.3525 for reentrancy and 85.9247/80.7818/84.5429/82.5007 for access control. Reentrancy improved over the respective means at the last checkpoint, inconsistently across folds. Both attention variants still declined on access control. Best and last trends differed in some cases. Neither the last nor the highest-F1 epoch was substituted. Separate tables report pooled OOF and equally weighted means. Both remain CV validation estimates, without independent testing.

The 20 fits took 3285.44 seconds, approximately 54.76 minutes, over 315 epochs. Parameter counts for the four attention models in reentrancy HCG/GUARD and access control HCG/GUARD order were 4527090/4781538/4510674/4789746, each 128 above the corresponding mean model. Peak allocation was 2894.40 MiB, peak reservation 3070 MiB and minimum device-wide free memory 21 MiB. Execution remained serial on one GPU, with no graph or hyperparameter changes or CPU fallback. Historical timings with different background loads provide no basis for a speedup claim.

All 315 readout epoch audits confirmed gradient connectivity and nonzero gradients, with a minimum L1 norm of approximately 0.0001675. HGT and readout weight updates were verified separately. Among 325 canonical-relation-by-fold audits of the augmented attention branch, 316 had training support and observed nonzero message gradients. The remaining 9 registered relations were unseen in training and retained. No unseen relations were removed to enforce nonzero gradients. Scoring created no parameters. Evidence from 93 passing tests remains unchanged. There was no claim that all DDG tests were rerun.

**34.10 Delivery, integrity checks and research conclusions**

In the new batch, RESULT_REPORT.md provided the analysis in Chinese and RESULT_TABLES.md reported fold-wise best/last results, means and SDs, paired corrections and pooled results. All CSV/JSON files, initializations, checkpoints, predictions, receipts and failure policies were retained. The README for the new source code now links to the final results. Both working trees received append-only updates to training_changes and HANDOVER, attributed to Codex. Checks covered earlier byte prefixes, 261 existing code/user files, 207 earlier runtime source files, 15 newly sealed source files and 692 assets. HEAD remained 021a6f55. No Git writes, dependency upgrades or solc runs occurred.

This attention candidate failed to produce a consistent contract-level gain from the DDG. Access control performance declined appreciably. Mean pooling remains the primary approach, with the complete attention experiment archived as a negative result. These results cannot establish that all DDGs, readouts or seven categories are ineffective. Searching the same validation set for additional heads until a score improves would be inappropriate. Known disputes over the authors' labels, limitations of the existing semantics and nested receiver binding, and use of a single seed remain. The frozen graph was unchanged.

The study stopped after 20 new fits and a full comparison across 40 models. No additional node training, seeds, other five categories or new relations were started automatically. Codex implemented, trained, independently reviewed, analyzed and documented the work.

**Completion note (2026-10-21, Codex).** This stage spanned two dates. The heading dated 2026-10-20 marks the start. Five-fold training acceptance and final report delivery concluded on 2026-10-21 US Eastern time. UTC and file timestamps are recorded separately in delivery_manifest.json. The cumulative fitting time of 54.76 minutes excludes other activities and must be distinguished from total elapsed time for the stage.

## 35. 2026-10-21 | Independent review of the DDG design, code and completed experiments (Codex)

**35.1 Request, scope and versions**

The user requested a detailed review of design issues, completed and outstanding work, and code correctness. This read-only review examined the ge-sc-llm-ddg-v11 development tree and related material from the original tree. The DDG, HGT, tokenizer, labels, graphs, training rules, plans and seals were left unchanged. No formal training was started. Development HEAD remained 021a6f55ac9e3f94fc70feb441ff48b51b6a92ea and original HEAD remained f3dfc17908029355c5fc45d6d3932f203068fcf5. The user's auto_version_solc.py edits in the original tree were retained. New evidence is in scripts/DFG/experiments/artifacts/design_code_review_20261021_v1/ in the development tree. This section describes the status at review time while retaining prior implementation records.

**35.2 New files, rationale and methods**

New material includes REVIEW_REPORT.md, independent semantic and regression records under scalar/, receiver reproductions, coverage over actual sources and pytest logs under state_control/, independent metrics, runtime seal checks, an HGT canonical mean probe and CPU interface tests under experiments/, legacy_adapter_probe.json, and snapshots protecting document prefixes and code. The review distinguishes implementation defects, conservative coverage, negative experimental findings and outdated documentation. A lack of improvement alone cannot establish training failure. Codex reviewed the work and appended entries to training_changes and HANDOVER in both trees.

**35.3 Confirmed correctness defect and effect on this batch**

In control_dependency/cfg.py, lines 169–172 check only the type of an address conversion. Lines 193–196 inspect only actual arguments. Lines 241–244 return after finding the outer call and miss calls within its receiver. The independent robustness fixture `require(ok); address(unresolved()).call(""); x=1` was incorrectly classified as analyzed and yielded 2 facts. A declared target that reverts when evaluated as the receiver also escaped control-effect analysis. Control cases with an unknown ordinary call or a nested argument call correctly triggered function-level fallback with ir=None/facts=[]. The examples were parsed without running solc. Their compilability is unverified.

An independent check verified 256 source paths and SHAs against the frozen manifest. All 40 instances of nested calls within receivers under a broader definition, including forms without address casts, already had function_fallback and 0 semantic, projected and published facts. The precise defect pattern still occurred only in handleAllocation and handleWithdrawal of the AC contract 0x000c.... Both had already fallen back for other unsupported conditions. No contamination of the current graphs was found. The frozen source remained unchanged. The next version should add minimal receiver checks and ensure that fallback leaves no residual facts. This defect cannot be claimed to explain the small gains in this batch.

**35.4 Integration entry points, directionality and usability of audits**

The root README and CLI still cover scalar analysis only. configuration.prepare_graph invokes only the scalar pipeline. The original tree lacks the latest state, control and subsequent experimental modules. The old sco_models.graph_utils.reflect_graph preserves the forward direction only for DATA_DEF_USE. In an independent small graph with five relations, the old entry point made the other four new relations bidirectional from an original 0→1 edge. The current formal guard adapter kept all five forward. The earlier entry point cannot implement the full design. The completed formal experiments used the correct separate path, and the review found no historical relation reflection error.

The earlier overall_cv verify compares the entire current DFG source set. The original 186 files remained intact, but adding 43 files for separate modules triggered Runtime drift. The existing guard_extension.archive supports read-only checks against the old list. Documentation should direct users there while leaving earlier seals intact. The legacy field modifier_context.control_dependence_edges=False persists in the new control facts (302/311/143/150 records across four tasks). Its historical meaning is ambiguous, although control edges were actually generated. The H1 configuration description listed the contract LR throughout. H2 clarified the actual node settings of 0.0002/0.005 and wd 0. The review found no evidence that the training configurations had actually been made identical.

In the original high-level guide, E2/E3 meant reverse and interprocedural dependencies. Subsequent authorization defined E2 as corrected scalar analysis, E3a as state DU and E3b as ordering. These changes reflect design revisions. They do not indicate completed function summaries. Interpret each label within its own batch.

**35.5 Newly confirmed aggregation mechanism and attribution limits**

model_hgt.py lines 116–117 take the mean across canonical relations. An unlabeled, untrained CPU probe assigned one next edge each to train 0→1 and val 2→3. Adding DATA_DEF_USE only to val 2→3 changed the aggregate at training node 1 from 1 to 0.5 despite no new incoming edge there. A zero message from the new relation entered the mean. This involves neither interfile messages nor label leakage. Adding a relation can change existing message scales, parameter counts and optimization trajectories. A score difference alone cannot identify a purely semantic causal effect. Nor can this mechanism be identified as the principal cause of the small gains, since subsequent linear, residual and normalization operations also affect the output. HGT remained unchanged.

**35.6 Coverage and experimental conclusions**

Implemented capabilities include restricted scalar declarations and scope, DEF/USE, forward reaching definitions on a CFG, KILL, union and fixed-point iteration, exact projection, function fallback, invariants of the original graph, dedicated canonical relation integration and checkpoint binding. Partial support covers state DU, simple mappings, state access and call-to-write order, restricted inheritance and modifiers, and postdominator-based control dependence. Current STATE_DEF_USE counts are 9/4 for reentrancy contracts/nodes and 14/5 for AC contracts/nodes. AC has 0 call-to-write edges. Unknown state at function entry and HAVOC at calls are conservative choices. A read→call→write sequence cannot be reversed to fabricate a def–use link.

Outstanding items include full interprocedural and intertransaction summaries, arbitrary storage aliasing and complex references, complete modifier, exception and dynamic-dispatch semantics, path feasibility and end-to-end augmented inference on arbitrary new source code. The omission of reverse DDG relations is intentional. Only reentrancy and access control were evaluated among the seven categories.

In the same complete primary comparison, best BF1 in HCG/DDG/GUARD order was 94.1593/94.1593/94.1593 for reentrancy contracts, 93.5590 for all three AC contract models, 96.0580/96.1027/96.1210 for reentrancy nodes and 95.9723/95.8887/95.9171 for AC nodes. The full candidate differed from HCG by 0/0/+0.0630/−0.0553 pp, providing no consistent improvement. Attention on augmented contract graphs tied on reentrancy and declined from 93.5590 to 90.5564 for AC. This does not support replacing mean pooling. Best and last trends differed. The original selection rule stands.

The earlier E0/E1, H1/H2 and overall studies used different reference initializations. Score differences across stages are unpaired. Node error counts on the three difficult files remained 252/87/42, of which 197/83/42 involved previously identified label disagreements. Public annotations lack certification as ground truth, and label issues cannot account for all errors. The complete node-level means were approximately 96. Scores of 99 were not universal across folds. Repeated templates, a single seed and reuse of the validation set for both selection and scoring still limit generalization claims.

**35.7 Checks performed and work excluded**

All 539 distinct selected pytest cases passed, comprising 222 scalar, 215 state/control, 83 across the three latest experiment interfaces and 19 across four original project groups. There were 0 failures or skips and 43 existing deprecation warnings from DGL, Torch TensorBoard and NetworkX. Initially, without the Linux grammar setting, 188 scalar tests passed and 34 failed with invalid ELF header. All passed with the grammar specified in the existing README. No binary was installed. The 215 pytest cases subsumed the initial 38 state unittest cases, which were counted only once.

Another 9 groups of independent scalar probes passed. The independently reproduced receiver defect demonstrates that a passing suite does not establish semantic completeness. Recomputation by identity found no discrepancies among 120+180+80=380 best/last metric sets. The 101,034 prediction records include reused historical references and cannot be counted as new training or independent samples. The latest seal and hashes of 207 historical plus 15 new runtime source files (222 total) matched. The new report lists commands and logs.

The review did not reload all large checkpoints, run solc or the EVM, rerun all historical repository tests or conduct formal GPU training. It does not certify all Solidity semantics. Checks protecting old code and enforcing append-only document prefixes are in protected_after.json and documentation_prefix_after.json.

**35.8 Recommendations and stopping point**

First correct receiver binding and metadata with minimal changes, then unify documentation for the full profile, direction adapter and archive checks. Finalize the current engineering version and retain mean pooling. Further research should begin with a small set of positive and negative examples supported by source semantics to assess genuinely new information and aggregation effects. Avoid adding relations without a hypothesis or repeatedly selecting candidates on the same CV results. Independent evaluation, multiple seeds and expansion to seven categories need separate scopes. This review documented findings only. No correction or new fit was performed. Codex conducted, reviewed and recorded the work.

## 36. 2026-10-21 | Design for concluding the next stage on the basis of the complete results (Codex)

**36.1 Objective and basis**

The user asked how to design the next step given the current results. This section records a proposal only, with no code changes or training. The independent review in Section 35 found that the full candidate differed from HCG by +0.0630 pp on reentrancy nodes and −0.0553 pp on access control nodes, with no contract classification gain. Attention yielded no improvement. The next stage should complete correctness checks, unify the entry point and conduct one bounded diagnostic study of dependency coverage and model use. Retain mean pooling, the authors' graphs and labels, and the original frozen experiments. Avoid adding relations without a specific objective.

**36.2 Stage one, corrections and engineering completion with 0 new formal fits**

Make a minimal correction in scripts/DFG/ in the development tree to verify nested calls inside address receivers. When their effects cannot be resolved, fall back for the entire function without residual facts. Add regression tests for unknown calls, declared calls with control effects and ordinary receivers. Clarify the stage-specific meaning of the modifier evidence fields. Unify graph profiles and the corresponding direction adapter. Explicitly document the scalar-only scope of the legacy CLI. The original graph, scalar, full DDG and control-augmented configurations describe capabilities, without prescribing four more training groups. Provide the correct read-only entry point for historical archive checks while retaining old seals.

After the correction, compare normalized digests for the original nodes, labels, tokens, CFG/CG and added edges on all four tasks. If graph content and computation remain equivalent, retain previous results under their own version. Code version changes alone do not require retraining. Preserve both code identities and evidence of equivalence. Previous results must not be attributed to execution of new code. If graph content or numerical behavior changes, identify affected tasks and start a separate batch without overwriting or combining earlier results.

**36.3 Stage two, one bounded diagnostic study with 0 new formal fits**

Use existing models and source files. For each task, node type, relation and file, record coverage of added edges and reasons for omissions, new context across two layers, nodes receiving new messages, nodes without new incoming edges whose existing messages are rescaled by the canonical mean, and changes in messages, hidden representations and classification margins. Direct differences between separately trained models include parameter differences. To isolate aggregation, use saved shared initializations or explicitly align shared weights and document all in-memory interventions. Removing or zeroing edges at inference provides a sensitivity check only. It cannot replace retrained ablations or establish generalization gains.

Prespecify at most 12 functions, 6 per vulnerability, comprising 2 with expected dependencies, 2 with expected absences and 2 requiring fallback per category. Select them by source semantics, known failure classes and identity, independently of score gains. Retain annotation disputes as context without altering formal labels or removing difficult files. Distinguish four cases. Intraprocedural DU may be semantically unwarranted, present but outside scope, correctly analyzed but lacking HCG projection, or incorporated in the model without a decision benefit. Counts of only 4/5 STATE_DEF_USE edges do not in themselves establish a defect.

Deliver a consolidated diagnostic table, source evidence and an explicit recommendation to proceed or conclude. Avoid a separate K-fold experiment for every minor relation.

**36.4 Decision on further training**

In the absence of new evidence on correctness or information use, finalize the current DDG implementation and report negative results faithfully. If information is demonstrably present but aggregation limits its use, propose a single candidate separately, such as controlled incremental integration. Changing aggregation introduces a new model hypothesis that goes beyond correcting the DDG. To distinguish semantics from increases in parameters or density, consider a nonsemantic edge control matched by file, canonical relation and edge count, with degree distributions as similar as possible. Labels must not determine endpoints. Random edges may introduce implausible structures, so this comparison is supplementary.

Before starting new training, fix one question, one candidate, a comparison matrix and acceptance rules. Small checks assess correctness and resource needs only. Never use one fold's F1 to decide whether to proceed or exclude folds that deteriorate. There is no commitment to 60/90 new fits. Multiple seeds and all seven categories are outside the default next step. Repeated candidate selection on the same CV results risks selection bias. Subsequent independent evaluation needs its own frozen scope. Both contract and node capabilities remain available, but current evidence does not justify widening the attention search.

**36.5 Execution boundaries**

The review report and paired statistics were inspected read-only. The design was completed and appended to the documents in both trees. No correction, testing or training was performed, and no usable CLI parameters were added. The proposed capability profiles are prospective interfaces. They cannot yet be used as commands. Codex designed and documented this stage.

## 37. 2026-10-21 | Integrated DDG entry point and final correctness checks (Codex)

**37.1 Authorization, purpose and preserved scope**

The user requested that the recommended design be completed promptly. This stage implemented the receiver correction, unified profiles, forward adapter and archive checks from Section 36. It also verified equivalence for four tasks, evaluated a 12-function oracle and conducted one aggregation diagnostic with the actual model. There was no additional model training. The authors' labels, tokenizer, HGT, numerical training rules, folds and historical graphs, plans and seals were preserved. The engineering work completes the defined restricted scope without claiming comprehensive Solidity static analysis.

The code remains in ge-sc-llm-ddg-v11 at HEAD 021a6f55ac9e3f94fc70feb441ff48b51b6a92ea. The original tree was at HEAD f3dfc17908029355c5fc45d6d3932f203068fcf5. No pull, checkout, reset, commit or push occurred. The 230 previously recorded production Python SHAs were unchanged. The user's auto_version_solc modifications in the original tree were preserved. Sections 1–36 and the existing HANDOVER text were retained. This stage appended text only.

**37.2 New files, interfaces and rationale**

New files in scripts/DFG/integration/ in the development tree include __init__.py, control_v2.py, pipeline.py, io.py, cli.py, model.py, rebuild.py, archive.py, oracle.py, README.md, tests/test_control_v2.py, test_pipeline_model_io.py, test_oracle.py, test_archive.py and test_rebuild.py. The new files in experiments/integration_diagnostics/ are __init__.py, message_probe.py and tests/test_message_probe.py. The primary outputs have a separate directory at experiments/artifacts/integration_release_v1/.

The baseline profile reproduces the original graph exactly. scalar adds DATA_DEF_USE. full also adds STATE_DEF_USE, STATE_ACCESS_ORDER and EXTERNAL_CALL_BEFORE_STATE_WRITE. full_guard further adds CONTROL_DEPENDENCE. Ordering and control relations are distinct from def–use. The four profiles select capabilities without launching four new training series. The pipeline reuses the scalar implementation, Stage K state analysis and recovery, postdominator-based control analysis and exact projection. Model assembly reuses the original direction adapter for five relations, HGT and contract mean readout. No variable nodes or reverse DDG edges were added. The original CFG/CG remained intact.

Every new graph must start from an unaugmented HCG. The pipeline verifies node_id, types, features, labels, original edges and graph attributes. It rejects interfile links, duplicate or self-referential augmentation edges, reversed augmentation edges and profile mismatches. Missing sources leave the original sample intact. If a recorded source has the wrong SHA, the pipeline raises an error. I/O binds source and manifest SHAs, refuses to overwrite outputs and verifies the gpickle round trip. Existing scripts are unchanged. The older scalar CLI and generic reflection utility do not implement the full five-relation entry point. The DFG READMEs in both trees identify the appropriate working tree and entry point. The overall_cv README gives the read-only archive command.

**37.3 Minimal receiver correction and effective configuration**

The earlier control_dependency/cfg.py incompletely verified nested calls inside address conversion receivers. Some unsupported call effects could escape detection. The new ControlCFGBuilderV2 checks the receiver subtree of a member access for calls, assignments, updates, new expressions and related operations. Where interpretation remains unreliable, control analysis falls back for the entire function, leaving 0 partial facts and retaining the contract and original graph. Ordinary to, msg.sender and supported pure address conversions retain their previous behavior. The termination rules for unqualified built-ins are unchanged. A subclass and private FunctionType globals reuse the existing algorithm without global monkey-patching or modification of sealed code.

control_v2_before_after.json records the same assertion before and after the change. The old unknown receiver yielded 2 facts and failed the fallback assertion. The new result passed with IR=None, fallback and 0 facts. The first 19 targeted tests covered unknown nested calls, declared nested calls with matching names, ordinary receivers and absence of residual changes to the original graph. No solc run was performed. The unknown-function example tests parser robustness only.

The legacy prefix-only modifier field control_dependence_edges=false is now recorded as legacy_prefix_profile_control_dependence_edges, alongside control_dependence_analysis_version, to distinguish stages. Initially the integrated entry point passed max_iterations only to scalar and state analysis. The final review added a local bounded analyzer to control_v2. The default remains 100000. The audit records the effective configuration at all three stages and None for disabled stages. A low limit of 1 produced fallback with 0 facts and an unchanged original graph. The default matched the previous template exactly. A further 11 tests were added.

**37.4 Rebuilding four graphs and preserving the identity of historical results**

Scalar, state/order and control analyses were recomputed from the authors' original HCG and the sealed source manifest for the four tasks under integration_release_v1/rebuilt/. The reference manifest now includes a startup seal check. Current input SHAs matched the seal. Edge construction for all four graphs used neither predictions nor vulnerability labels.

| Task | Files/nodes | Original → final edges | Scalar / state DU / state order / call before write / control edges |
| --- | --- | --- | --- |
| Reentrancy, contract |142 / 18312|19267→28605|3561 / 9 / 1573 / 1109 / 3086|
| Access control, contract |114 / 13432|15538→21620|4032 / 14 / 107 / 0 / 1929|
| Reentrancy, node |71 / 12036|11710→18638|1894 / 4 / 1507 / 1102 / 2421|
| Access control, node |57 / 7710|8840→13127|2836 / 5 / 62 / 0 / 1384|

Across all four tasks, nodes and attributes, original edges, typed-edge multiplicities, type-local IDs, canonical relations and actual DGL endpoint order were identical. The model inputs were equivalent. Full graph fingerprints matched for both contract tasks. For the two node tasks, only ddg_fact_indices were renumbered according to the task-specific file sets, changing edge attributes for 1885/2455 DATA_DEF_USE edges. The model does not read this evidence field. See rebuilt/manifest.json and rebuild_metadata_comparison.json for the file differences.

Total graph construction time was 342.09 seconds. A separate recomputation with the final default control wrapper reproduced all four actual graph fingerprints. final_default_control_check.json records the final source SHA. The first graphs predate the final interface changes. Their audits were retained, and equivalent default behavior was verified separately. No full input binding of an older checkpoint was rewritten. Historical scores remain associated with their original runtime. Equivalent model inputs do not constitute retraining.

**37.5 Bounded oracle and aggregation diagnostics**

The prespecified set contained 12 functions, 6 per category, including 4 expected to have a relation, 4 expected to lack a particular relation and 4 expected to fall back. The selection used cohort, file, SHA and function span, independently of F1. All 12/12 matched expectations. buggy_18.add, simple_dao.withdraw, AC buggy_18.sendto_txorigin21 and buggy_26.add each produced and projected 1 expected fact. State reads at entry, single writes and RMW did not introduce spurious state def–use facts. Complex bytes/string cases, delegatecall and multiple modifiers triggered fallback without uncertain partial facts. Codex reviewed the source. This was neither independent human sign-off nor an audit of ground truth or proof of corpus-wide correctness.

The initial substring-based oracle erroneously counted the entire function text at entry. The previous validation result was retained. Only the new tool changed to exact statement matching, with an additional test. The selection and expected outcomes remained fixed. verification_receipt.json binds the final oracle/validation_v2/results.json.

The CPU analysis used saved, untrained shared initializations from fold 0 of the four tasks, with optimizer_steps=0. A used the original HCG. B used the augmented schema with the message parameters for the five relations zeroed only in memory. C used the original augmented initialization. Shared parameters matched exactly. SHAs of all 29 input, initialization and manifest files matched before and after the analysis. Hooks observed actual HGT aggregation, both layers of hidden representations and logits. No optimizer step was taken.

Counts of nodes without new incoming edges but with a changed denominator were 6879 for reentrancy contracts, 4350 for AC contracts, 4655 for reentrancy nodes and 2006 for AC nodes. Of these, 6056/3866/3945/1647 showed an actual first-layer aggregation change. In the first layer, B ≈ A × (original canonical relation count)/(augmented canonical relation count), with maximum error 9.5367e-7. For reentrancy expression_statement nodes, the count rose from 18 to 31, scaling the original messages by 18/31. Counts of nodes with new incoming edges were 5571/4450/3776/3078. Diagnostics took 170.31 seconds and produced CSV, NPZ and JSON files under diagnostics/. The safeguard for 0/0 in isolated types did not affect the four actual tasks. The executed and final code identities are recorded separately.

These observations establish a mechanism only. Untrained initializations cannot determine trained DDG utilization or the cause of limited gains. The second layer includes propagation, and C−B does not isolate a purely semantic causal effect. No new F1 was obtained, and the observed differences did not trigger an automatic HGT change.

**37.6 Tests, read-only archives and commands used**

The 74 new and 539 related existing tests yielded 613 passed, 0 failed and 0 skipped, with 31 existing DGL/Torch distutils and NetworkX read_gpickle deprecation warnings in 9.71 seconds. See regression_003.log for complete commands and output. Coverage includes actual node and contract HGT forward/backward passes, gradients for five relations, rejection of graph/feature/label/schema errors, profile restoration, source and artifact SHAs, overwrite prevention, low-limit fallback and seal errors. This was a selected regression suite.

Evidence was retained for the initial Path fixture failure, pytest collection failure due to duplicate test_projection module names and oracle counting failure. The respective corrections adjusted the test argument type, used --import-mode=importlib and introduced the exact statement matcher. No tests were removed or critical assertions weakened. All four graphs passed the final default checks.

archive.py supports only the recognized overall_cv, guard_extension and readout_attention protocols. It uses historical file lists to allow additional modules without relaxing digest checks on recorded files. overall_archive.json verified 60 fits, 60 receipts and 689 recorded files. Checkpoints were verified by SHA. The check did not reload all prior weights. The earlier plan, h2_plan and seal were retained.

Commands used in ge-sc-llm-ddg-v11 with mando and the original TREE_SITTER_LIB_DIR setting follow.

```bash
# Recheck four graphs in a fresh directory without training. This stage already produced integration_release_v1/rebuilt.
CUDA_VISIBLE_DEVICES= python -u -B -m scripts.DFG.integration.rebuild \
  --output scripts/DFG/experiments/artifacts/integration_release_repeat_v1/rebuilt
# Unit tests for the new entry point and diagnostics
CUDA_VISIBLE_DEVICES= python -B -m pytest -q --import-mode=importlib -p no:cacheprovider \
  scripts/DFG/integration/tests scripts/DFG/experiments/integration_diagnostics/tests
```

See integration/README.md for the complete source manifest format, single-graph profile commands, make_model for five relations, historical archives and oracle/aggregation diagnostic commands. All output operations refuse to overwrite existing files. The original training scripts did not gain --profile or use_ddg arguments.

**37.7 Conclusions and remaining limitations**

Engineering integration is complete within scope. Outstanding work comprises full interprocedural and intertransaction summaries, arbitrary storage aliasing, general inheritance, modifier and exception semantics, end-to-end inference on arbitrary sources, full empirical evaluation of all seven categories, multiple seeds and independent testing. Reverse relations remain intentionally excluded. No solc download, installation or compilation occurred. Formal fits in this stage = 0.

Historical primary mean/best results for HCG/full/full_guard were 96.0580/96.1027/96.1210 for reentrancy nodes and 95.9723/95.8887/95.9171 for AC nodes. Contract results were identical across the three variants at 94.1593 and 93.5590, respectively. The evaluation remains CV validation with HCG nodes as the localization units. Completing the engineering work does not demonstrate consistent gains. Retain the negative comparison of mean and attention and stop automatically adding relations or repeating K-fold runs. If work continues, the aggregation evidence motivates a single candidate that integrates incremental messages while preserving the original HCG message scale. This is a new model hypothesis requiring independent controlled validation, with no guarantee of improvement.

The complete report and artifact index are at scripts/DFG/experiments/artifacts/integration_release_v1/IMPLEMENTATION_REPORT.md. Codex designed, implemented, reviewed and documented the work.


## 2026-12-13 | English translation and terminology review

Modified by Codex. This revision translates the following files or updates their references. The original text and historical file hashes remain available in the parent commit. No training was performed. The model architecture, split definitions, labels and reported metrics are unchanged.

- `scripts/DFG/DDG_INTEGRATION_ANALYSIS_2026-10-11.md`
- `scripts/DFG/MANDO_LLM_DDG_Code_Design_Guide.md`
- `scripts/DFG/MANDO_LLM_Phase_I_Statement_Level_Data_Dependencies.md`
- `scripts/DFG/experiments/stage_i_diagnostics/modifier_scope.md`
- `scripts/encode_tokenizer_features.py`
- `scripts/filter_buggy_contracts.py`

The Phase I proposal now has an English filename. The proposal describes intended behavior. Its hypotheses are distinct from subsequent implementation and evaluation results.


## 2026-12-13 | Methodology and label provenance in English

Modified by Codex. This pass preserves the distinction between label reconstruction and alignment with the reference graphs. The source annotations, training data, graph files and numerical results are unchanged. No training was run. The following paths were translated.

- `Test_code/label_pipeline/DESIGN.txt`
- `Test_code/labeling_v3/README.md`
- `scripts/DFG/experiments/README.md`
- `scripts/DFG/experiments/audit/ddg_diagnostics_v1/README.md`
- `scripts/access_control_test/CHANGES.md`
- `scripts/access_control_test/README.md`
- `scripts/access_control_test/artifacts/dataset_a_source_range_v1/audit_recheck.md`
- `scripts/access_control_test/artifacts/dataset_a_source_range_v1/audit_report.md`
- `scripts/access_control_test/audit_dataset.py`
- `scripts/labeling_v2/README.md`
- `scripts/mando-llm.md`


## 2026-12-13 | English dataset edition en-v1

Modified by Codex. See `DATASET_VERSION.md` and `dataset_translation_en_v1.json` for the changed files, digests and compatibility notes. Labels and fold membership are unchanged. Use fresh caches for this edition. Existing results retain their original provenance. No training was run.


## 2026-12-13 | English methods and research records

Modified by Codex. The following files were translated or updated for English output. Results and audit decisions describe their original runs. Historical excerpts, including fields named `verbatim` or `quote`, are translations. They convey no new authorization. For exact wording, original file hashes and byte-for-byte replay, use the source revision [`e7bcb8496d26`](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/e7bcb8496d265c61e4d27566f78d26baa9e37594). No model was trained during this revision.

- `scripts/DFG/B1_FIX_2026-10-12.md`
- `scripts/DFG/DDG_INTEGRATION_ANALYSIS_2026-10-11.md`
- `scripts/DFG/IMPLEMENTATION_NOTES.md`
- `scripts/DFG/audit/b1_fix_2026-10-12/before.json`
- `scripts/DFG/audit/handover_entry_2026-10-12.md`
- `scripts/DFG/audit/implementation_after_2026-10-12.json`
- `scripts/DFG/audit/implementation_before_2026-10-12.json`
- `scripts/DFG/audit/review_manifest_2026-10-11.json`
- `scripts/DFG/audit/training_entry_2026-10-12.md`
- `scripts/DFG/experiments/FORMAL_EXPERIMENT_REPORT_2026-10-12.md`
- `scripts/DFG/experiments/PAPER_KFOLD_REPORT_2026-10-12.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/e23_pilot_v1/protected_after.json`
- `scripts/DFG/experiments/artifacts/paper_kfold/e23_pilot_v1/protected_before.json`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/protected_before.json`
- `scripts/DFG/experiments/audit/ddg_diagnostics_v1/archive/before.json`
- `scripts/DFG/experiments/audit/ddg_diagnostics_v1/diagnostic_report.md`
- `scripts/DFG/experiments/audit/ddg_diagnostics_v1/write_report.py`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/projection/before_targeted.log`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/protected_before.json`
- `scripts/DFG/experiments/audit/stage_c_20261012_v1/analysis/documentation_final_update.json`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/protected_before.json`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/protected_before.json`
- `scripts/DFG/tests/test_frontend.py`
- `scripts/DFG/tests/test_projection_v11.py`
- `scripts/access_control_test/artifacts/dataset_a_source_range_v1/original_code_hashes.json`
- `scripts/labeling_v2/history/handover_append.txt`
- `scripts/labeling_v2/history/readme_content.txt`
- `scripts/labeling_v2/history/training_append.txt`
- `scripts/reentrancy_ablation/ANALYSIS.md`
- `scripts/reentrancy_ablation/CHANGES.md`
- `scripts/reentrancy_ablation/README.md`
- `scripts/reentrancy_ablation/artifacts/v1/prepared/manifest.json`


## 2026-12-13 | English research histories and specifications

Modified by Codex. This revision translates the following files or shared sections, preserving the sequence of proposals, corrections, acceptance checks and reported results. The histories describe the original experiments. Earlier hashes and byte offsets refer to the source versions. The pip metadata examples use fullwidth Latin letters to retain two-cell display widths where applicable. Translated audit commands and local paths describe past runs and require the corresponding source environment for exact replay. No training was rerun for this documentation update.

- `HANDOVER.md`
- `docs/training_changes_2026-10-07.md`
- `scripts/DFG/audit/HANDOVER.md.before_2026-10-12`
- `scripts/DFG/audit/training_changes_2026-10-07.md.before_2026-10-12`
- `scripts/DFG/experiments/artifacts/paper_kfold/e23_pilot_v1/original_HANDOVER.md.before`
- `scripts/DFG/experiments/artifacts/paper_kfold/e23_pilot_v1/original_training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/artifacts/paper_kfold/e23_pilot_v1/worktree_HANDOVER.md.before`
- `scripts/DFG/experiments/artifacts/paper_kfold/e23_pilot_v1/worktree_training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/artifacts/paper_kfold/overall_cv_v1/OVERALL_CV_RESULT_REPORT.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/overall_cv_v1/append_completion_docs.py`
- `scripts/DFG/experiments/artifacts/paper_kfold/overall_cv_v1/render_report.py`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/H1_RESULT_REPORT.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/original_HANDOVER.md.before`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/original_training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/render_h1_report.py`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/worktree_HANDOVER.md.before`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/worktree_training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h2_v1/E2_E3_COMPLETE_ABLATION_REPORT.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h2_v1/H2_RESULT_REPORT.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h2_v1/interpretation.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h2_v1/render_reports.py`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_i_v3/STAGE_I_RESULT_REPORT.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_i_v3/render_report.py`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_i_v3/report_sections.json`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_j_v1/handover_append.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_j_v1/training_changes_append.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_k_v1/change_record.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_k_v1/handover_record.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_k_v1/result_record.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/HANDOVER.md.before`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/handover_append.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/training_append.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/audit/formal_20261012_v1/HANDOVER.md.before`
- `scripts/DFG/experiments/audit/formal_20261012_v1/documentation_payload.json`
- `scripts/DFG/experiments/audit/formal_20261012_v1/training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/audit/paper_kfold_v1/HANDOVER.before.bin`
- `scripts/DFG/experiments/audit/paper_kfold_v1/training_changes.before.bin`
- `scripts/DFG/experiments/audit/stage_c_20261012_v1/HANDOVER.md.before`
- `scripts/DFG/experiments/audit/stage_c_20261012_v1/analysis/HANDOVER.md.pre_final_append`
- `scripts/DFG/experiments/audit/stage_c_20261012_v1/analysis/documentation_final_payload.json`
- `scripts/DFG/experiments/audit/stage_c_20261012_v1/analysis/training_changes_2026-10-07.md.pre_final_append`
- `scripts/DFG/experiments/audit/stage_c_20261012_v1/progress_documentation_payload.json`
- `scripts/DFG/experiments/audit/stage_c_20261012_v1/training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/original_HANDOVER.md.before`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/original_training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/worktree_HANDOVER.md.before`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/worktree_training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/original_HANDOVER.md.before`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/original_training_changes_2026-10-07.md.before`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/worktree_HANDOVER.md.before`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/worktree_training_changes_2026-10-07.md.before`
- `scripts/labeling_v2/history/HANDOVER.md.before`
- `scripts/labeling_v2/history/training_changes_2026-10-07.md.before`


## English research documentation | 2026-12-13

Modified by Codex. This revision translates the documents below. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/03aca057aceec3815192304bd75d22fc58b7667d).

- `scripts/DFG/AUTHOR_GRAPH_NEXT_STAGE_DESIGN_2026-10-20.md`
- `scripts/DFG/README.md`
- `scripts/DFG/experiments/artifacts/buggy18_hgt_llm_comparison_v1/README.md`
- `scripts/DFG/experiments/artifacts/design_code_review_20261021_v1/REVIEW_REPORT.md`
- `scripts/DFG/experiments/artifacts/integration_release_v1/IMPLEMENTATION_REPORT.md`
- `scripts/DFG/experiments/artifacts/next_step_review_v1/NEXT_STEP_DESIGN.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/guard_extension_v1/IMPLEMENTATION_REPORT.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/guard_extension_v1/RESULT_REPORT.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/overall_ddg_recheck_20261020_v1/README.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/readout_attention_v1/RESULT_REPORT.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/github_latest_report.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_j_v1/STAGE_J_RESULT_REPORT.md`
- `scripts/DFG/experiments/artifacts/paper_kfold/stage_k_v1/STAGE_K_RESULT_REPORT.md`
- `scripts/DFG/experiments/artifacts/readout_diagnostics_v1/DIAGNOSTIC_REPORT.md`
- `scripts/DFG/experiments/artifacts/readout_diagnostics_v1/NEXT_STAGE_DESIGN.md`
- `scripts/DFG/experiments/artifacts/targeted_label_review_v1/TARGETED_LABEL_REVIEW.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/D1_FIX_REPORT.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/D2_CONTEXT_REVIEW.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/D2_LABEL_AMBIGUITY.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/D3_STATE_AWARE_DDG_DESIGN.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/README.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/context_design/D2_CONTEXT_REVIEW.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/context_design/D2_LABEL_AMBIGUITY.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/context_design/D3_STATE_AWARE_DDG_DESIGN.md`
- `scripts/DFG/experiments/audit/ddg_v11_correctness/context_design/README.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/IMPLEMENTATION_REPORT.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/ORACLE_REVIEW.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/README.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/STATE_ALIAS_AND_HAVOC_AUDIT.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/STATE_LOCATION_SPEC.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/TWO_PILOT_EXPERIMENT_PLAN.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/F0_SUMMARY.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/F1_BINDING_CHANGELOG.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/F2_LIMITATIONS.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/F2_RELATION_SPEC.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/F3_E3_READINESS.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/F4_MODEL_INTEGRATION.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/IMPLEMENTATION_REPORT.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/ORACLE_SOURCE_REVIEW.md`
- `scripts/DFG/experiments/audit/state_aware_ddg_stage_f/README.md`
- `scripts/DFG/experiments/e23_pilot/IMPLEMENTATION_REPORT.md`
- `scripts/DFG/experiments/e23_pilot/README.md`
- `scripts/DFG/experiments/readout_attention/README.md`
- `scripts/DFG/experiments/readout_diagnostics/README.md`
- `scripts/DFG/experiments/stage_i_diagnostics/CAPABILITIES.md`
- `scripts/DFG/experiments/stage_i_diagnostics/ENTRY_POINTS.md`
- `scripts/DFG/experiments/stage_j_coverage/README.md`
- `scripts/DFG/experiments/stage_k_pilot/README.md`
- `scripts/DFG/integration/README.md`
- `scripts/DFG/state/stage_j/DESIGN_AND_ACCEPTANCE.md`
- `scripts/DFG/state/stage_j/README.md`
- `scripts/DFG/state/stage_k/README.md`
