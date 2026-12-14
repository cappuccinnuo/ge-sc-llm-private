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

## 38. 2026-10-23 DFG v2 Prompt 0：侦察验收、方案选择与三文档同步（Codex）

**38.1 本轮授权、版本及工作范围**

用户要求保留已有DDG实现，在新分支按 `scripts/DFG/dfg_v2/PROMPTS.md` 从Prompt 0开始，并要求对文档方案的实质调整先征求同意。工作树 `/home/zhao/SmartContract/ge-sc-llm-ddg-v11` 实际已处于 `dfg-v2`，基础提交 `29a9b4efdedb2f897dc78c6b332a526ab9994fee`；因此没有重复创建分支、checkout、reset或迁移原实现。该基础包含 `ddg-v1.1-correctness@e7bcb84` 的既有工作。P0新增审计已本地提交为 `085eb86e14f9d13f19a4f6ba937fb3fce279e13b`。

本阶段只核实v2依赖的输入、精确投影锚点、token生成规则、训练数值协议、旧标量覆盖及历史资源；不编写新DFG分析算法，不修改HGT/tokenizer/训练逻辑/标签/折文件，不执行新fit，不进入Prompt 1。以下所称“通过”是P0前置验收，不是完整DFG v2已实现或已验证提升。

P0原指令“不修改任何已有文件”与共享上下文“每轮追加HANDOVER/training_changes”冲突，初次执行选择前者，先将记录写入新PROGRESS。用户本轮明确要求补齐三个文档，因此现将P0全过程追加到本节与HANDOVER，并在PROGRESS追加授权变更说明；不回写或删除旧记录以伪装从未发生该选择。

**38.2 文件清单、具体职责与保留对象**

P0提交新增8个文件，均在 `scripts/DFG/dfg_v2/`：

| 文件 | 实际内容与原因 |
| --- | --- |
| `recon_graphs.py` | 从冻结manifest取得四任务HCG/源码；统计节点、边、canonical和属性；用AST身份比较原SourceView与SupportedSourceView的锚点与语句覆盖。只审计，不改图。 |
| `recon_tokens.py` | 离线加载既有tokenizer；每任务seed=0固定抽200节点，重编码并逐元素比较；保存抽样身份、原/新向量、来源与SHA。 |
| `recon_protocol.py` | 读取实际有效配置、冻结外/内层名单与历史收据；核对种子推导、内层重建、旧90次fit资源。未加载训练权重或启动GPU训练。 |
| `recon_scalar.py` | 调用未修改的原scalar profile四次，重新生成对照图；同时统计原源码函数总量、文件级门槛排除量和函数回退Top 10。 |
| `recon_report.py` | 将审计证据及用户批准的视图选择汇总成人可读/机器可读报告；拒绝覆盖已有输出；不是新的分析器。 |
| `RECON.md` | 回答P0七项要求，记录两种视图口径、结果、限制、未来建议及实际复跑入口。 |
| `recon.json` | 完整机器汇总，包含原始审计、批准后的验收决策、路径/SHA、token、配置、资源与证据索引。仓库全局忽略*.json，提交时仅显式加入本文件。 |
| `PROGRESS.md` | P0实施进度与下一步边界；本轮再追加三文档同步和推送暂缓状态。 |

P0产物只新增到 `scripts/DFG/experiments/artifacts/dfg_v2/recon/`，包括graphs、token、protocol、scalar和保护/测试记录；不覆盖旧产物。本轮唯一跟踪文件修改是HANDOVER、本训练变更文档和PROGRESS。PROMPTS.md及RECON/recon.json均保留P0快照；旧schema、标签、源码、token、模型、历史plan/seal及用户原有未跟踪文件不改。文档同步核验收据独立放在该产物目录的 `documentation_update_20261023_v1/`。

**38.3 方案选择记录：采用哪个、为什么、哪些尚未采用**

| 决策点 | 实际选择 | 理由、替代项及状态 |
| --- | --- | --- |
| DFG v2源码视图 | 复用已有SupportedSourceView及绑定的版本元数据 | 原SourceView对多pragma保守拒绝，使AC合约锚点低于90%；已有Stage K视图可验证区间/词法作用域并恢复精确匹配。先报告并询问，用户答复“同意复用已有 SupportedSourceView（推荐）”。这是唯一已批准的v2方案调整。 |
| 未确认版本或视图 | 保留回退 | 不把没证据当确定版本，不下载/运行新solc，不为达到覆盖门槛补造STATE_VAR节点。 |
| 原scalar对照 | 保持旧SourceView和旧pipeline原样 | 批准v2未来采用新视图，不代表允许改写对照基线；必须保留后续L1逐边比较所需的原行为。 |
| 模型输入来源 | manifest中冻结的作者HCG/标签＋本地已有token | 不换成本地narrow或其他重建标签；本轮不混用不同图版本，不修改输入。 |
| 节点任务用图 | 漏洞文件的HCG子集 | 保留本批真实输入；作者另发的CFG-only文件不是本次节点任务输入。 |
| token重编码 | 先完整编码含特殊token，再由encode_ids截到512并补0 | 必须保留旧长文本EOS截断行为，不能擅自换成tokenizer truncation=True或LLM encoder。 |
| 折清单 | 复用已有冻结outer及inner名单 | 在内存重建4/4完全一致；不换seed、不重新挑折。历史paper协议与v2拟采用nested协议分别记录。 |
| G*选型 | 暂不改文档方案，只列建议 | 使用outer-test分数选G*会让测试参与选择；建议内层选择或预固定报告所有剖面、排名仅探索性。需用户同意，尚未实施。 |
| nested checkpoint绑定 | 暂不实现，只记录接口差异 | 旧paper_checkpoint写死paper_kfold/CV validation等绑定；建议后续在v2旁路适配，而不是直接把历史保存器当nested使用。需用户确认，未修改。 |
| 不见于train的已注册关系 | 保留既有审计语义，后续按支持量判断梯度 | 不要求仅val出现的关系必须有非零训练监督梯度；本轮没有新增梯度逻辑或模型参数。 |
| Git与旧文档 | P0先只新建记录；本轮按明确授权追加三个文档 | 保留执行历史，三份当前记录统一说明验收已过、下一步尚未启动、GitHub暂未同步。 |

**38.4 输入图、标签、特征与身份核验**

入口为 `integration/rebuild.py::DEFAULT_MANIFEST`，即 `scripts/DFG/experiments/artifacts/paper_kfold/guard_extension_v1/build/manifest.json`，文件SHA为 `47150dc1d15c078291e6f52fccc6e070b968501b723653a2bca18f8ec8a1ac67`。依据各任务记录取得真实路径，未按相似文件名猜选图。

| 任务 | 文件数 | 节点 | 原边 | 节点类型/边类型 | 原始canonical数 |
| --- | --- | --- | --- | --- | --- |
| 重入合约 | 142 | 18312 | 19267 | 16/8 | 89 |
| 访问控制合约 | 114 | 13432 | 15538 | 16/8 | 86 |
| 重入节点 | 71 | 12036 | 11710 | 16/8 | 77 |
| 访问控制节点 | 57 | 7710 | 8840 | 16/8 | 81 |

完整图路径、SHA、source_file到唯一源码路径/SHA、逐节点类型与边/canonical计数在 `RECON.md`第1项及 `recon.json → graphs.tasks`。四任务无缺源码，节点ID均为int。原属性键为code、label、method、node_info_vulnerabilities、node_source_code_lines、node_type、source_file、token、type_label。

两个合约任务文件/节点/边数量与仓库PAPER常量记录的论文表1一致；节点任务是漏洞文件HCG子集，不直接与完整语料表1比较。数量一致不证明作者标注语义完全正确。本批保留作者标签，不重新处理此前buggy_18等标签争议，也不把节点分数改称去重源码行分数。

其余5类仅确认作者HCG、CFG与源码路径存在，未加载、分析或训练；这些路径在RECON“以后扩展”小节。

**38.5 状态变量锚点的失败、授权及最终验收**

投影链为原源码AST字节身份→view.mapping→compat_ids→Projector.by_ast，不按行号邻近猜测。所有验证成功的状态声明目标均为原HCG的new_variable。

| 任务 | 原SourceView锚点/总声明 | 原比例 | 用户批准的SupportedSourceView | 批准比例 | 批准口径验证文件 | ordinary_nodes_checked |
| --- | --- | --- | --- | --- | --- | --- |
| 重入合约 | 2236/2369 | 94.39% | 2360/2369 | 99.62% | 140/142 | 16992 |
| 访问控制合约 | 804/922 | 87.20% | 872/922 | 94.58% | 108/114 | 12476 |
| 重入节点 | 1682/1788 | 94.07% | 1788/1788 | 100% | 71/71 | 10977 |
| 访问控制节点 | 376/403 | 93.30% | 403/403 | 100% | 57/57 | 7495 |

原AC合约87.20%低于P0的90%门槛，已真实暂停并征求用户，而不是直接放宽阈值。其6个多pragma文件在已有SupportedSourceView下恢复68个状态声明；这68个均存在原图精确锚点。用户批准后用支持视图验收，阈值仍90%。原 `graphs/summary.json` 的 `anchor_gate_passed/all_anchor_gates_passed` 保持原SourceView口径，AC仍false；`recon.json → source_view_decision.accepted_gates`另记批准后四任务true。

批准口径仍有R合约9个、AC合约50个声明未验证，原因是缺版本证据或区间跨词法作用域边界；保留在分母和回退记录中。这不是已证实“原图缺少状态节点”。四任务无解析失败；已验证文件中未发现状态声明缺少new_variable锚点。逐文件原因、声明原文、原始行与字节范围见逐文件graphs JSON。

上述选择仅确定v2后续应复用哪个前端，本轮没有修改旧frontend或原scalar分析器。

**38.6 语句覆盖与token实施细节**

语句覆盖逐AST身份核验：expression、variable declaration、if、for/while、return、emit/revert、modifier/constructor上下文及for-update。emit/revert在已验证文件中没有独立HCG锚点；不新增节点来隐藏损失。modifier/constructor统计是普通语句的重叠子集，不能与普通分类相加当总量。do_while_statement/throw_statement未在本次AST类型枚举中观察到，不据此推断所有源码文本都没有其他语法表示；老式同名函数构造器也未自动猜测为constructor_definition。

legacy `var acc = Acc[msg.sender];` 的当前grammar结构已打印：variable_declaration_statement下含无字段variable_declaration，内部type:type_name→primitive_type→var、name:identifier acc；右侧value:array_access含base:Acc与index:member_expression(msg.sender)。证据 `graphs/legacy_var_ast.json`。仅验证解析，没有solc编译验证。

特征核验实际读取既有encode/review/verify代码及来源记录，使用 `Salesforce/codet5p-770m` 的 `RobertaTokenizerFast`，revision `3f7cc6e80aee6612f41253b5ee28f09f86faa35f`，本地缓存离线加载。输入为node.code原样文本，保留DOT引号/转义，未去引号或归一化。先add_special_tokens=True得到ID，再encode_ids取前512、右补pad=0，输出float32[512]；bos/eos/unk=1/2/3，不加载encoder权重。截断可去掉末尾EOS，因此不能直接换其他截断API并假定等价。

每任务独立seed=0随机抽200节点，总800/800逐元素完全一致；四任务抽样中截断长节点分别3/2/1/2。全图dtype/shape已枚举，但本次并未把全图所有向量全部重新编码。一次839-token警告发生在手动截断之前，最终向量一致；不是encoder运行失败。原始下载融合图没有token，这些特征来自此前本地补充，不应称为作者随图发布的LLM语义向量。

证据位于token/selection.json及seal、每任务nodes.json/vectors.npz/mismatches.json、summary与execution_receipt；输入196路径前后核验一致。

**38.7 冻结协议与实际训练数值的记录**

| 任务粒度 | Adam初始LR | OneCycle max_lr | div_factor | weight_decay | 原外层K |
| --- | --- | --- | --- | --- | --- |
| 合约 | 0.0005 | 0.01 | 20 | 0.000005 | 5 |
| 节点 | 0.0002 | 0.005 | 25 | 0 | 10 |

共同数值：hidden128、2层、8头、dropout0.2；Adam默认betas=(0.9,0.999)、eps=1e-8、amsgrad=False。OneCycle余弦50 step、final_div_factor=1、cycle_momentum=True、base/max momentum0.85/0.95，scheduler创建后beta1=0.95。每轮一次train监督optimizer step，再scheduler step，再post-update eval。最大50轮、patience7、delta0.001、无类别加权cross entropy。best严格选最低验证loss，delta用于停止计数，不把best保存也改成必须改善0.001；last分开。

历史实际为paper_kfold，同一CV val选best和评分，保留CV validation名称。v2文档拟用nested：inner val早停/选best、outer test评分；P0只核对资源和接口，不执行这套新训练。

已有冻结outer和inner文件都存在，4/4在内存用原make_fold_document重建完全一致，没有重新生成落盘或修改旧折。fold0的inner_train/inner_val/outer_test数量：R合约90/23/29、AC合约72/19/23、R节点50/13/8、AC节点40/11/6。paper主train是inner_train与inner_val并集，其val即上述outer列表；这不允许混称两套协议结果。

seed规则：split=1；inner=seed×1009+fold+1；constructor=10000+fold+合约任务1000；pair=constructor+77；fit=constructor+1000000。每任务标签、paper/nested清单、源码manifest和SHA在 `protocol/protocol_resources.json`；合约标签文件为contract_name/targets列表，节点标签在冻结图属性中。90份历史实际fit配置与任务manifest逐项一致。本轮未修改任一配置。

**38.8 原标量覆盖基线与输出图**

保持原 `integration.pipeline.build_graph(profile="scalar")`，从同一原HCG和源码重跑四任务。源码函数总量包含带body的FUNCTION_TYPES；因文件级门槛不能进入旧分析的函数仍计入总分母，避免高估覆盖。

| 任务 | 原源码总函数 | 可进入旧文件分析 | 支持函数 | 被文件门槛排除 | DATA_DEF_USE新增边 |
| --- | --- | --- | --- | --- | --- |
| 重入合约 | 3404 | 3166 | 2035 | 238 | 3561 |
| 访问控制合约 | 3148 | 2745 | 2128 | 403 | 4032 |
| 重入节点 | 2045 | 1917 | 1210 | 128 | 1894 |
| 访问控制节点 | 1958 | 1832 | 1550 | 126 | 2836 |

原合约覆盖与方案文档2035/3404、2128/3148一致。主要回退包括modifier、继承、非标量string/bytes/var等及不确定调用版本；每任务Top 10按原reason字符串聚合，完整计数见scalar/summary.json和RECON第6项，未为了降低回退数量改规则。

每任务输出 `scalar/<task>/hcg.gpickle`、audit.json、inputs.json、manifest.json；图节点与属性、原CFG/CG边由原assert_preserved检查，输入图/源码在处理前后核SHA。四任务projection_fallback均0；新增边是新对照产物，不覆盖当前训练输入。总函数=可分析文件函数+文件门槛排除，支持函数+函数回退数=可分析文件函数，两项守恒均通过。

**38.9 历史资源估计与限制**

只读统计overall_cv_v1实际60次fit与guard_extension_v1实际30次新fit，不把历史引用重复计数。按任务R合约/AC合约/R节点/AC节点列出单fit耗时中位数：

| 历史变体 | R合约(s) | AC合约(s) | R节点(s) | AC节点(s) |
| --- | --- | --- | --- | --- |
| HCG | 184.68 | 128.83 | 186.22 | 105.76 |
| HCG_DDG | 204.89 | 140.51 | 189.72 | 98.10 |
| HCG_DDG_GUARD | 179.75 | 133.74 | 209.44 | 117.42 |

overall 60fit累计9466.39s（157.77min），最大allocated2709.92MiB/reserved2878MiB；guard 30fit累计4959.45s（82.66min），最大allocated2894.40MiB/reserved3068MiB。最低整卡空闲分别19/29MiB。历史耗时有不同停止轮数和设备状态，不是严格公平速度基准，更不能保证v2新增env_source后仍满足4GB显存。原“150fit约7小时”仅粗估，需后续Prompt 7实际预检；P0没有启动这些训练。

**38.10 验收命令、测试和保护边界**

P0原实际环境为WSL/mando Python3.7.12，TREE_SITTER_LIB_DIR指向原项目 `build/linux-x86_64`，PYTHONDONTWRITEBYTECODE=1、OMP_NUM_THREADS=2、MKL_NUM_THREADS=2。实际复跑入口如下；每次必须使用全新输出目录，不能覆盖本次证据：

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
# 下列路径只是独立复跑示例；本次原产物位于 artifacts/dfg_v2/recon/
python -B -m scripts.DFG.dfg_v2.recon_graphs --output /tmp/dfg-v2-p0-repeat/graphs
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 python -B -m scripts.DFG.dfg_v2.recon_tokens \
  --output /tmp/dfg-v2-p0-repeat/token --sample-size 200 --seed 0
python -B -m scripts.DFG.dfg_v2.recon_protocol --output /tmp/dfg-v2-p0-repeat/protocol
python -B -m scripts.DFG.dfg_v2.recon_scalar --output /tmp/dfg-v2-p0-repeat/scalar
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
```

P0原回归结果223 passed、0 failed、29 warnings、4.03s；警告来自旧DGL distutils和NetworkX read_gpickle弃用。并非全仓库全部测试。5个新审计/报告脚本Python3.7语法检查与已有目录拒绝覆盖通过；28个汇总证据摘要、图计数和函数分母守恒、4份scalar图SHA及报告UTF-8检查通过。单独记录在regression.log与validation.json。没有新增分析算法，因此P0没有声称增加新的DFG语义单元测试。

P0修改前后11063个受保护已跟踪文件SHA一致，PROMPTS不变，原15个未跟踪路径保留。该数字是P0快照的结论；本轮授权后HANDOVER与训练文档当然会变化，不篡改原protection.json。此次单独验证三文档旧字节前缀保留、修改范围仅这三份文档、内容与recon.json对应，无需为纯文档追加重新执行模型/训练回归。

**38.11 GitHub同步过程、暂停决定及后续操作**

P0只产生本地提交085eb86，尚未push。本轮用户起初授权更新GitHub并要求一致，故先尝试WSL `git fetch origin dfg-v2`，失败为“Could not resolve host: github.com”。Windows DNS可解析，使用现有Windows Git和当前真实worktree Git元数据进行只读ls-remote；未取得有效凭据助手，失败为gh不可用/终端交互被禁用，没有成功得到远端引用。没有下载工具、改变DNS/代理、读取或打印token、重置/合并分支，也没有执行push。

随后用户明确指示“如果wsl无法解析就先不推送，等我解决了再推送，你先完成其他的”。从此停止网络排查和所有推送尝试；本轮只完成三个文档及本地提交。**当前不能声称本地与GitHub已经一致，也不能将缓存origin/dfg-v2当作实时远端证明。**

后续用户解决网络并要求继续时：先fetch origin dfg-v2，核对远端更新及祖先关系；若远端新增提交则先审查并正常整合，不force push。确认后推送当前dfg-v2，再通过ls-remote/fetch核验远端refs/heads/dfg-v2与本地HEAD完全相同，并检查三个文档位于同一提交中。不要推到upstream/MANDO-Project，不自动合并main或ddg-v1.1-correctness。原锁文件、旧CSV、图/权重等本地资产不混入这次文档提交；代码/汇总同步不等于完整实验二进制上云。

**38.12 当前结论与下一步**

P0已按用户批准的SupportedSourceView策略完成前置验收，下一步是Prompt 1骨架/模型输入，当前未启动。v2关系与多层增强、G0–G3R模型接入及新嵌套训练尚未实现，不能用本次旧scalar复跑宣称新方案有收益。原emit/revert投影缺口、复杂语义/编译未验证、作者标签争议及单seed历史实验边界均保留。

后续G*选型与nested checkpoint适配建议尚待用户确认；不把记录建议写成批准实施。本轮对三文档采用追加式更新，旧文与历史实验身份完整保留。设计核验、实施、审阅与记录AI：Codex。

**38.13 2026-10-23 用户重新授权后的GitHub推送完成补记（Codex）**

用户要求再次尝试推送，并询问是否由策略保护造成。本次先重试WSL fetch，仍返回“Could not resolve host: github.com”；因此没有把网络失败解释为GitHub拒绝或本地提交失败。只读确认现有WSL凭据助手位于/usr/bin/gh，改用已有Windows Git联网，并临时配置 `credential.https://github.com.helper=!wsl.exe -d Ubuntu-22.04 -- gh auth git-credential`。第一次使用Linux绝对路径时被Git Bash自动转换成Windows路径而失败；改为在WSL内按已有PATH调用gh后fetch成功。不下载工具、不读取或输出凭据、不更改全局Git或网络设置。

fetch得到真实origin/dfg-v2=29a9b4efdedb2f897dc78c6b332a526ab9994fee。本地HEAD=e76eec189dd89542f7b24520ce84bd7f0c813c54，merge-base祖先检查通过，包含两个待推送提交085eb86与e76eec1。使用正常 `git push origin HEAD:refs/heads/dfg-v2` 成功，远端返回29a9b4e..e76eec1；没有强制推送，没有修改main、ddg-v1.1-correctness或upstream仓库。

这一结果说明此次失败并非分支保护或审批策略拒绝；本地commit只写本地对象，GitHub push还需网络解析及认证，两者不能混同。WSL DNS故障仍存在，本次通过Windows已有网络路径和WSL已有认证完成同步，未声称修好了DNS。

本补记同步追加到HANDOVER与PROGRESS，原38.11的暂停决定作为当时状态保留。Prompt 0及三文档主体已成功上传；本补记提交后继续正常推送，再用实时ls-remote核对最终本地HEAD与远端refs/heads/dfg-v2。只有SHA相同才在交付中声称同步完成；新状态不回写旧P0审计/历史seal，也不上传图、checkpoint和锁文件。整个补记过程没有运行新测试或训练，没有改变任何计算代码。实施与核验AI：Codex。


## 39. 2026-10-23：DFG v2 Prompt 1骨架、模型输入与构造验收（Codex）

**39.1 授权、版本与冻结边界**

用户要求先读PROMPTS第4.1节共享上下文，再实施Prompt 1；合理替代设计先征求同意并记录。本轮基于修订1f2a3088d3f5299a89e18b4f8e203412cf2faaaa。使用已有Windows Git访问同一WSL工作树，临时复用WSL gh凭据助手，pull --ff-only origin dfg-v2返回Already up to date。没有改DNS/代理/全局Git设置，没有checkout/reset；不把P0旧文档当作当前方案。

新代码仅在scripts/DFG/dfg_v2/，三份记录按允许规则追加。本轮不扩展程序分析，不改原HCG/DDG/HGT/tokenizer、训练参数/损失/早停/划分，无fit。独立验收目录scripts/DFG/experiments/artifacts/dfg_v2/prompt1_v1/，不覆盖P0及旧批次。before.json保存原HEAD、PROMPTS SHA、11060个冻结已跟踪文件摘要、三文档原长度/SHA。

**39.2 方案选择及批准记录**

| 项目 | 文档要求或代码事实 | 实施决定与原因 |
| --- | --- | --- |
| 历史reflect测试 | 文档要求原DATA_DEF_USE同类型双向；实际graph_utils已修复为单向，既有测试也覆盖 | 先询问，用户选择“同意按当前代码事实修正测试（推荐）”。新测试验证DDG单向、next_line反射、G3R显式REV。未伪造错误期望或撤销旧修复，PROMPTS正文不改。 |
| 主聚合 | 原HGT跨canonical mean | 默认原HGTLayer；nonempty_mean仅显式可选诊断，不擅自替换主实验。 |
| 无入关系辅助节点 | 原HGT已有零消息分支 | 直接复用，不修改冻结核心或添加隐式反向边。 |
| 辅助标签 | env_source不是源HCG监督样本 | 仅对原节点调用旧标签规则；内部aux行-1哨兵并排除监督，不写回图、不编造clean标签。 |
| 构造/核验 | Stage G构造顺序适用，旧deep reflector/pool核验不识别v2 | 在v2复制必要构造并标来源SHA，复用native schema检查，另核对v2端点和aux掩码。原forward与池化计算直接继承。 |
| 后续决策 | 新PROMPTS已确定SupportedSourceView、ProjectionView、G* inner选择、nested checkpoint包装 | 遵循新文档；P0的“待确认”是历史记录。本轮不提前实施P2–P9。 |

唯一需修改文档预期的选择已获得批准。其余为落实既定模型输入/监督要求的接口细节，不改变训练任务或DFG语义范围。

**39.3 新文件与职责**

| 文件（相对scripts/DFG/dfg_v2） | 内容 |
| --- | --- |
| __init__.py | VERSION=dfg-v2；DATA_DEF_USE/WRITES_STATE/READS_STATE/ENV_FLOW及四REV；ENV_SOURCE、AUX_NODE_TYPES、PROFILES、REVERSE_OF。 |
| model_input.py | 直接原generate_hetero_graph_data；原边原reflect，新正向不反射，G3R显式REV；DGL节点数/类型内行号检查。 |
| model.py | 原节点/合约分类器子类、make_model、v2注册检查；inside_token/nodetype、原构造顺序、aux监督mask和池化排除。 |
| supervision.py | DfgV2Supervision，保持targets/forward/manifest/mask/full_ids，节点监督排aux，合约文件监督不变。 |
| hgt_layer.py | 可选诊断HGTLayerNonEmptyMean；继承原构造，复制forward仅改跨关系聚合。 |
| tests/test_model_input.py | 32项输入/剖面/反向/拒绝条件/原图保留及批准后的历史行为测试。 |
| tests/test_model.py | 28项构造/前向/RNG/监督/池化/特征/注册/梯度/来源测试。 |
| tests/test_hgt_layer.py | 5项稠密等价、稀疏/空关系/无入边、反向及local_scope测试。 |

复制和参考来源在代码头记录：
- experiments/e23_pilot/model.py SHA256：00472900d131fe9cfc20db09ff20d910edde7ebdc82b59b100bdb2282610f141。
- experiments/paper_runtime.py SHA256：319159bec961320307083f63dea2f4fb5eed3559db401c542bcd0af6eca6218e。
- sco_models/model_hgt.py SHA256：4e6ff0710b345ffddb555810fadb74225dcf396f90b3cdf928f4f0afc3a12947。
- Stage F model_adapter.py SHA256：90c49bf72d33a87e53e6edcc85f7438bf0792cac43f7517a6bac8b8ab4737086。

无FunctionType重绑定。来源有摘要测试，复制改动有旧输入数值等价测试，没有新增训练器。

**39.4 图输入、方向与不变量**

G0不允许v2关系；G1允许DATA_DEF_USE；G2增加WRITES_STATE/READS_STATE；G3增加ENV_FLOW和env_source；G3R的NetworkX输入同G3，仅materialize产生REV。普通关系沿用原reflect的键顺序、同类型反射、平行边/自环数值行为；新正向关系不隐式反射，canonical冲突报错而非覆盖。

拒绝未知profile、不允许的v2关系、REV输入、非整型/负数/形状错误端点、非MultiDiGraph、缺失/错误node_hetero_id、G0–G2含aux；模型仍拒绝跨文件边。build_dgl不重编号或修改输入；构造器如Stage G在深拷贝中建立连续模型行号，original_graph_node_ids保存原ID对应，内部行号转换不写回作者图。

fingerprint包括原节点顺序/属性/标签/token以及基础边key/属性。测试保留孤立节点、平行原边及同端点不同关系；num_nodes_dict来自原工具，非按边端点推断。

**39.5 模型构造、特征与监督**

保持Stage G分配顺序：空gcs容器→各类型adapt_ws→HGT层→classify，没有额外随机模块。inside_token调用原get_node_token，要求有限浮点矩阵和一致宽度；nodetype调用原onehot。当前冻结任务使用float32[512]；本轮未重编码tokenizer。

G0两个任务同seed下state_dict逐tensor、构造后RNG、eval及固定RNG的train forward精确一致，监督manifest/mask/targets也一致。nodetype另对原生产分类器比较初值/前向。这不表示不同schema的G0/G3初值相同；跨剖面语义配对初始化仍属Prompt 7。

节点任务不读aux标签。内部全模型行标签中aux为-1，且不进入full_ids、valid/buggy分组或mask。测试特意将无标签env放在第一行，确认原标签行未偏移。合约仍forward(files)，node_ids_by_filename提前排除aux，原mean计算保留。aux经ENV_FLOW可影响监督目标，有独立adapt_ws，但自己不监督、不池化，不向图写伪标签。

注册检查先native_registration(deep=False)核对node/canonical编号、参数bank和edge id；随后核对v2方向端点、类型行表、features/labels、监督mask和池化行。没有错误复用旧Stage G deep reflector来检查v2。

**39.6 nonempty_mean诊断细节**

默认mean使用冻结HGTLayer。显式nonempty_mean继承同一构造，forward保留k/q/v、关系注意力/消息、edge_softmax、skip、dropout、a_linear和norm，只改multi_update_all的stack及逐节点有效入关系平均。

DGL 0.6.1按图canonical edge ID排列stack，掩码同序，不根据参数bank编号猜测。无入边关系不计分母；全零入度时消息零，原a_linear偏置/残差/norm仍保留，所以不是节点最终输出恒零。空关系参数保留，分母不计；无入关系env_source也可前向。

稠密支持下与原mean输出误差≤1e-6，反向一致，两种norm配置覆盖；初值/RNG一致。独立只读探针还验证了异源类型、反序参数ID、空关系与孤立节点类型，未发现stack错位。

**39.7 测试、实际命令与审查**

已有mando Python3.7.12/PyTorch1.8.1/DGL0.6.1，未安装升级依赖。CPU运行，OMP/MKL各2线程，grammar使用既有目录。minimal.sol经原generate_cfg_from_source构图，512维零token、显式测试标签、手工关系仅验接口；不当作新语义分析结果，也不等同Solidity编译验证。

定向输入32、模型28、诊断层5项通过。随后v2完整合跑65 passed、0 failed/skipped、8 warnings、5.44s；旧DDG+graph_utils 223 passed、0 failed/skipped、29 warnings、3.55s。共288项，非全仓库测试全集。警告来自DGL distutils和NetworkX gpickle弃用，未隐藏、未放宽关键断言。

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

实际归档命令另带--junitxml，保存prompt1_v1/v2_tests.xml、regression_tests.xml及完整合并stdout/stderr日志。G1/G2/G3/G3R的node/contract新增relation_msg均有非零梯度，证明连接可反向，不等于所有真实数据关系都会非零或提升F1。未调用optimizer.step或fit。

独立只读审查另用seed19和小hidden/heads核对G0初值/manifest/前向，并验证node/contract×inside_token/nodetype的无标签env前后向、原图fingerprint保持。未发现本步阻断，未修改冻结文件让测试通过。

**39.8 保护、三文档记录与本地提交**

11060个受保护已跟踪文件逐SHA一致，PROMPTS正文一致；旧分析/HGT/训练及已跟踪产物不变。HANDOVER、training_changes、PROGRESS仅追加，按before.json原字节长度截取前缀核SHA。新增模块SHA、JUnit计数及保护结果保存prompt1_v1/validation.json。旧锁/CSV/P0资产未stage、删除或上传。

测试及保护通过后按共享上下文将8个新代码/测试文件与3份记录作Prompt 1本地提交。本轮不push；不能声称Prompt 1已在GitHub。P0已同步是历史状态，新增提交的远端状态分开说明。

**39.9 限制和停止点**

本步仅关系输入/模型/监督骨架。L1 aggregate扩展、L2状态锚点、L3环境读取及真实token、新图覆盖、Oracle、nested训练/checkpoint、跨schema初始化、GPU显存验收均未在此步完成。只验固定图forward，继承的旧extend_forward未验收为v2推理入口；后续按Prompt 9单独实现。

未训练、未改作者标签或解决历史困难文件争议，未下载/执行solc。不能据小图测试声称完整Solidity DFG、七类验收或检测增益。默认mean不变。完成Prompt 1本地提交后停止，下一步按用户指令进入Prompt 2。实施、复核与记录AI：Codex。


## 40. 2026-10-23：DFG v2 Prompt 1b显式双向主剖面（Codex）

**40.1 授权、版本与执行边界**

用户明确选择“two-way approach”，要求读取PROMPTS.md并执行Prompt 1b。本轮先核对第4.1节共享上下文、第3.1节理由和4.3b实施要求；在分支dfg-v2、开发树ge-sc-llm-ddg-v11上执行pull --ff-only origin dfg-v2，返回Already up to date。实施起点HEAD为0449355cb1b644869a45b747ad76198250783ef1，包含已修订的双向主剖面说明；此前Prompt 1实现提交4ec8806已包含在该分支中。没有checkout/reset、迁移旧批次或修改全局网络/Git设置。

本步只调整剖面声明、模型输入反向生成和必要测试。DDG分析算法、原HGT、tokenizer、监督/池化实现、训练器、标签、固定折及已有图/权重不改；无fit、无optimizer.step。独立产物目录为scripts/DFG/experiments/artifacts/dfg_v2/prompt1b_v1/，原prompt1_v1与recon不覆盖。before.json记录11072个受保护已跟踪文件摘要、允许修改清单、三文档旧长度/SHA及旧未跟踪路径。

**40.2 配置选择、原因和向后边界**

| 配置 | 正向语义关系 | 模型输入中的显式反向 | 用途 |
| --- | --- | --- | --- |
| G0 | 无v2关系 | 无v2反向 | 原HCG基线 |
| G1R | DATA_DEF_USE | REV_DATA_DEF_USE | 双向局部数据依赖 |
| G2R | G1R正向＋WRITES_STATE、READS_STATE | 对应三种REV | 双向状态读写关联 |
| G3R | G2R正向＋ENV_FLOW | 对应四种REV | 主方案，含环境上下文传播 |
| G3 | 四种正向关系 | 无 | 只有正向的方向对照 |

按用户已批准的Prompt 1b移除默认G1/G2名称，不把旧名字静默改成双向别名。历史P1文档及结果的G1/G2含义保持原样；本轮未迁移或重命名任何旧产物。以后若确需局部单向对照，可显式在PROFILES中登记G1={DATA_DEF_USE}等；测试已证明无须修改构造器。主配置选择来自用户本轮授权，不是根据新实验F1择优；本轮没有产生训练F1。

正向NetworkX图仍只存语义事实，人工REV只在模型输入阶段生成。对(s,R,t)生成(t,REV_R,s)，不把反向消息解释为反向定义—使用事实，也不把正反方向混入同一个关系参数。G3/G3R同一NetworkX图得到的DGL输入只差REV canonical；G0及普通CFG/CG关系保留原reflect行为。

**40.3 实际修改文件与核心逻辑**

| 文件（相对scripts/DFG/dfg_v2） | 修改内容与原因 |
| --- | --- |
| __init__.py | 默认PROFILES改为G0/G1R/G2R/G3R/G3；新增forward_relations、has_reverse；导入时校验REV必须同时声明对应正向，动态注册读取时也校验。 |
| model_input.py | materialize按has_reverse生成端点互换的独立canonical，不再硬编码profile等于G3R；build_dgl按是否允许ENV_FLOW判断env_source资格。 |
| tests/test_model_input.py | 旧G1/G2用例迁移到新主配置；增加各剖面反向数量/方向、同NX对照、原WRITES_STATE反射混淆、临时配置和导入错误测试。 |
| tests/test_model.py | 按forward_relations组装合成图；覆盖新主配置梯度；扩展双向aux监督/池化不变量；增加临时G1等价及两文件环境上下文干预测试。 |

model.py、supervision.py、hgt_layer.py均未修改。test_hgt_layer.py没有G1/G2引用，原5项测试保留并重新运行，未为满足文件清单而无谓改动。PROMPTS.md正文保持实施起点版本；本轮完成状态以本节和PROGRESS追加记录为准。

原输入拒绝规则继续生效：未知剖面、剖面外正向关系、NetworkX内REV、canonical冲突、错误端点类型/形状、类型内行号错位、跨文件边、错特征/标签/schema均拒绝。原节点、顺序、属性、标签、token、基础边key/属性的fingerprint不变；辅助节点仍不监督、不参加合约mean池化。没有通过删除样本或原边实现双向化。

**40.4 原反射风险与显式REV的验证**

保留已批准的P1事实：当前原reflect_graph已有DATA_DEF_USE特判，仍是单向；普通next_line仍反射。新测试直接证明，将WRITES_STATE交给原反射时：

1. 两端同类型，0→1与1→0被并入同一canonical键。
2. 两端不同类型，人工反向键与真实反方向WRITES_STATE同名；同时输入真实反向事实时，两类端点被合并，无法按关系名称区分。

v2适配器把这些正向事实隔离于原reflect之外，独立生成REV_WRITES_STATE，验证真实反方向事实保留原端点且不被人工反向覆盖。G1R/G2R/G3R每个新正向canonical都有端点交换、数量相同的独立反向；G3没有REV。测试包含同类型、异类型及同时存在真实相反方向事实的情况。

**40.5 环境上下文：实际前向证据及解释边界**

基于minimal.sol经原构图器生成两个互不连接的文件HCG，按文件各加一个相同键msg.sender、相同512维输入的env_source；两个使用处使用有意不同的合成512维向量。使用原HGT、两层、CPU、eval、seed43；不是新的tokenizer生成器或源码语义提取器。

在每个剖面内部重新创建两模型并逐张量确认初值相同，只扰动second.sol使用语句特征，读取每层真实env隐藏表示。按source_file和实际node_hetero_id定位，避免位置猜测；不直接用G3/G3R不同schema随机初值之差证明传播。

| 两层后最大绝对差 | G3 | G3R |
| --- | --- | --- |
| 两文件同键环境节点表示之差 | 0 | 0.22999882698 |
| 只改second.sol使用处后，其环境表示变化 | 0 | 0.23695075512 |
| 未改文件minimal.sol的环境表示变化 | 0 | 0 |

节点与合约构造两任务均得到上述结果；第一层也分别验证。说明REV_ENV_FLOW确实将使用上下文送入环境节点，且没有跨文件串联。完整数值保存在environment_context_probe.json。原模型前后向测试还覆盖所有新canonical的非零message参数梯度，但仅针对本测试中有监督路径的手工关系，不把真实数据无训练支持关系要求成必有非零梯度。

对第3.1节理由作必要限定，不擅改方案：
- “只有出边”等于沿该新关系无法接收使用者信息；不能推导原节点完全收不到其它CFG/CG路径的信息。
- G3无入边env仍有可学习投影、偏置/残差/norm；输入token固定不等于每层表示就是原始固定token。这里证明的是eval下缺少本图使用上下文，而非完全不能学习。
- “影响最大”尚无本步实验证据。反向增加信息通路，不保证F1提升；同文件环境中转提供共享键上下文，不证明不同函数处于相同调用者/交易。
- 状态读写中转关系不等于已完成精确别名、写覆盖或跨函数数据依赖。Prompt 1b没有扩大分析支持范围。

这些是结果表述边界，并未偏离已获同意的双向主方案或新增实验模块。

**40.6 测试命令、数量和警告**

沿用mando Python3.7.12、PyTorch1.8.1、DGL0.6.1和已有grammar，无依赖升级、无CUDA训练。先定向运行输入43项、模型38项，再执行全部v2及既有回归：

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests/test_model_input.py
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests/test_model.py
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

| 验收集合 | 通过 | 失败/跳过 | 警告 | pytest耗时 |
| --- | --- | --- | --- | --- |
| v2全部：输入43＋模型38＋诊断层5 | 86 | 0/0 | 8 | 13.16s |
| 原DDG＋graph_utils回归 | 223 | 0/0 | 29 | 6.19s |

最终集合共309项，不将定向重复运行重复计数，不代表全仓库所有测试。归档命令另加--junitxml，完整log/XML保存在prompt1b_v1；警告为已有DGL distutils及NetworkX gpickle弃用。G0原模型初值、RNG、train/eval forward和监督等价保持；诊断聚合原5项继续通过。独立只读复核确认干预测试没有不同初值混淆、跨文件错配或只查边存在的问题。

**40.7 保护、产物与三文档记录**

本轮4个代码/测试文件和三份记录为唯一已跟踪修改。11072个受保护文件逐SHA一致，包含PROMPTS、原HGT、v2模型/监督/诊断实现及冻结历史计算文件；旧未跟踪锁/CSV不删除、不stage。三文档按before.json的旧字节长度核对前缀SHA，只有末尾追加。新增产物只在prompt1b_v1，不混入代码提交。

before.json、v2_tests.log/xml、legacy_regression.log/xml、environment_context_probe.json与validation.json组成验收证据。validation记录代码摘要、测试计数、保护核验和执行边界；不改写P0/P1历史收据。按共享上下文第4.1节测试通过后提交本地dfg-v2，提交说明标明Prompt 1b。本轮没有新的push指令，未推送；不把起点已同步解释为新增提交已上传。

**40.8 完成程度与停止点**

已完成Prompt 1b配置和模型输入接入验收。尚未实施Prompt 2的L1扩展、L2状态锚点抽取或L3环境分析与编码；未生成真实v2增强数据集、未开展nested训练/显存预检、新图推理或F1评估。未下载/执行solc，解析生成测试图不等同编译合法性验证。

本步没有发现阻断双向接入的正确性问题；测试通过只证明指定接口与小图路由性质，不宣称完整Solidity DFG或检测增益。保留G3单向对照，后续效果由预定实验验证。完成本地提交后停止于Prompt 1b。实施、复核与记录AI：Codex。


## 41. 2026-10-24：DFG v2 Prompt 2函数内L1扩展及真实数据验收（Codex）

**41.1 授权、起点与不变部分**

用户要求先读PROMPTS第4.1节共享上下文，再实施Prompt 2；若提出实质替代方案须先征求同意并记录。已读取最新共享上下文、P2、原scalar/Stage J/K及P0/P1记录，pull --ff-only origin dfg-v2返回Already up to date。起点为55260099dc53603d5cc6f5a7a803d77fd5d77f98，Prompt 1b已按此前用户授权推送；本轮继续在ge-sc-llm-ddg-v11的dfg-v2分支开发。

本步全部生产和测试新增文件均位于scripts/DFG/dfg_v2/。旧DDG、原HGT、tokenizer、P1/P1b模型输入/监督代码、标签、固定折和历史产物不修改；不启动训练，不执行solc，不开始Prompt 3。before.json保存11077个受保护已跟踪文件SHA和三份文档原长度/SHA，验收目录为artifacts/dfg_v2/prompt2_v1/。

没有替换用户批准的方案，无新增待批准的设计选择。继续采用已有SupportedSourceView和已绑定版本元数据；旧成功函数走原SourceView与原标量结果。下面的AST形状适配和审计分类修正是实现明确要求的兼容性/正确性修复，不扩大程序分析范围。

**41.2 新增文件与职责**

| 文件（相对scripts/DFG/dfg_v2） | 内容 |
| --- | --- |
| l1_models.py | frozen V2Event，新增weak_writes，保留id/function/anchor/reads/writes/kind。 |
| l1_symbols.py | ExtendedSymbolTable保留声明身份和作用域，登记用户类型、数组、mapping引用、string/bytes与legacy单变量var；aggregate_info记录类型/位置，不改原Symbol。 |
| l1_access.py | ExtendedAccessExtractor：整体赋值/整体delete强写，成员/下标/push/pop/局部delete弱写，读取根和索引，拒绝嵌套写和重复目标。 |
| l1_cfg.py | V2CFGBuilder仅替换Stage J构造器的table/access，沿用ClosedScopeJ、StageFCallResolver、前缀modifier和原分支/循环/终止处理。复制来源及SHA写在文件头。 |
| l1_rd.py | solve_v2保留原工作队列、输出结构和统计；弱写GEN不KILL，强写KILL同一符号全部旧强/弱定义；块传递与事件顺序重放一致。复制来源及SHA写在文件头。 |
| l1.py | analyze_file及augment_l1：旧结果优先、只重试回退函数、函数级提交、按产生视图精确投影、端点去重及全局证据索引。 |
| l1_build.py | 冻结manifest/P0输入绑定、真实四任务构图、独立旧结果/solver/Projector核验、CPU模型注册与不覆盖产物。 |
| tests/test_l1_access.py | 38项类型/作用域/强弱访问/AST形状/嵌套拒绝测试。 |
| tests/test_l1_rd.py | 30项弱GEN、强KILL、分支、循环、不动点、无闭包、非法IR和旧solver全字段等价测试。 |
| tests/test_l1.py | 最终19项P2源码事实、回退无残留、投影、不变量、元数据和恢复route集成测试。 |
| tests/test_l1_build.py | 9项不覆盖、输入SHA/任务矩阵拒绝、零事实旧成功函数及证据篡改拒绝测试。 |

共7个生产模块、4个测试文件。既有代码没有修改；无FunctionType重绑定、无新模型结构或训练器。

**41.3 类型、作用域、强弱定义与CFG处理**

符号仍按函数/声明字节位置/名称唯一标识，继承原legacy/modern作用域与现代初始化自引用检查，不按同名字符串连边。类型位置在aggregate_info中记录，不能识别的类型和函数类型仍Unsupported。legacy单个var可恢复；当前grammar的var tuple没有原声明节点，仍整函数回退，不伪造声明身份。

整体赋值x=...和delete x为强写；x.f、x[i]、x.push/pop等基变量聚合操作为弱写。成员/下标访问读取根符号及索引；未知或状态根不升格成本地定义。tuple重复目标包括强弱目标重叠均拒绝。普通调用继续按已有规则读参数，不建立跨函数摘要或修改alias。

CFG是分析中间表示，未替换模型原CFG/CG。只支持Stage J已有的单个、无参、末尾唯一占位符的前缀modifier；复杂modifier、assembly、嵌套赋值/delete、无法确认终止调用等按原策略回退。模型节点集合不增加。

到达定义仍从真实分析CFG正向后继传播，分支取union、循环到不动点。强写覆盖旧强/弱定义；弱写仅追加可能定义；每个事件先读后写，不计算传递闭包。未能投影的定义仍参与覆盖，再在物化阶段丢弃无法映射的事实，不为补边猜近邻行号。

**41.4 实际grammar兼容处理与边界**

针对测试发现：现有tree-sitter将delete a[i]解析为array_access(base=unary(delete,a), index=i)，前缀--a[i]也类似。若只处理通常的unary(array_access)形状，会漏掉P2明确要求的delete下标弱写。

处理限于v2的顶层成员/下标base/object链：确认前缀操作符起点与整个表达式起点一致，沿AST字段识别根与索引，保留原始Span作为锚点。索引或调用参数中的赋值/update/delete仍触发Unsupported；不修改源码文本、grammar或原提取器。另覆盖透明括号的(arr).push(v)、(arr)[i]=v，避免遗漏弱定义。相关定向测试最初3失败/27通过，完成兼容处理与新增断言后38项全部通过。

这些样例由真实tree-sitter解析；部分用于解析器健壮性验证。本轮没有运行编译器，不能将解析成功、元数据中记录的compiled version或本地人工预期等同于独立solc合法性验证。

**41.5 旧结果优先、回退与投影**

analyze_file先调用原DDGBuilder.analyze_source。旧成功集合按函数清单减去明确回退记录判定，包含零事实函数；不以“有没有边”判断成功。旧成功函数事实按原顺序直接保留。只对旧回退函数尝试SupportedSourceView＋V2CFGBuilder＋solve_v2，旧文件级回退则逐函数重试。新视图失败时旧成功结果仍保留。

一个新函数完成CFG与RD后才提交事实；不支持语句即使出现在函数后半段，也不会留下前半段的部分DDG。任何definition/use锚点落在modifier_definition内的事实都过滤计数，避免把函数私有依赖挂到共享modifier节点；本批四任务计数均为0。

旧事实用原SourceView的Projector，新事实用SupportedSourceView的Projector。两视图可构造并可投影时by_ast完全相同；失败的来源不借用另一视图。Projector读取的label是保存AST身份的字符串，不是漏洞标签；分析不读取node_info_vulnerabilities、token或预测。

复用DDGBuilder.projected_edges：同端点合一、不加自环，ddg_fact_indices正确转为全局证据偏移；新边加dfg_v2_version及routes。证据中保留函数/符号/定义/使用身份和analysis_path。原节点、顺序、属性、源码映射、标签、token及CFG/CG边key/属性逐项保持；新图只增加正向DATA_DEF_USE，REV由P1b的G1R模型输入产生。

**41.6 恢复原因审计修正与保留证据**

首轮四任务已通过旧边、事实、solver和模型schema验收；检查报告时发现无名称的string或用户类型参数/返回值虽已通过扩展类型检查，却没有Symbol ID。因此仅检查aggregate_info会遗漏其v2_aggregate原因，少数函数被记为v2_retry或仅inheritance。

最终修复只改route判定：在已成功构造的函数中检查参数和局部声明是否需要扩展类型接受，包括未命名声明；并把顶层前缀AST适配单列v2_access_shape。新增两个回归用例，没有改变IR、facts、投影端点、原标签或模型计算。

首轮产物artifacts/dfg_v2/l1_build/保持不动。最终交付位于其新子目录artifacts/dfg_v2/l1_build/final_route_audit/。最终四任务全部重新验收，两个批次的每任务computation_fingerprint及投影事实身份多重集完全相等，只有审计route及相关边证明属性变化。比较证据为prompt2_v1/route_correction_comparison.json；旧收据未覆盖。

route可组合，表示实际采用的恢复手段，不是单因素因果贡献；不能把重叠route计数相加当作恢复函数总数。旧回退原因是原路径首先遇到的阻断，也不代表函数只存在该一种复杂结构。

**41.7 四任务最终真实数据结果（无训练）**

| 任务 | 原节点/原边 | 全部函数分母 | 旧支持→新支持 | 支持率前→后 | 原scalar DDG→L1 DDG | 增加 |
| --- | --- | --- | --- | --- | --- | --- |
| 重入合约 | 18312 / 19267 | 3404 | 2035→3128 | 59.78%→91.89% | 3561→5659 | 2098 |
| 访问控制合约 | 13432 / 15538 | 3148 | 2128→2791 | 67.60%→88.66% | 4032→5713 | 1681 |
| 重入节点 | 12036 / 11710 | 2045 | 1210→1960 | 59.17%→95.84% | 1894→3419 | 1525 |
| 访问控制节点 | 7710 / 8840 | 1958 | 1550→1856 | 79.16%→94.79% | 2836→3889 | 1053 |

函数分母与P0同一manifest和源码SHA绑定，包含文件级回退函数，不靠缩小分母提高支持率。节点任务仍为漏洞文件HCG节点任务，不改成去重源码行计分。这里只统计构图覆盖，没有新F1。

按旧首次回退原因分组的恢复数/原回退数：

| 任务 | modifier | inheritance_binding_not_supported | 非标量/推断类型 | 版本/多pragma/缺pragma等 |
| --- | --- | --- | --- | --- |
| 重入合约 | 251/441 | 374/374 | 218/258 | 247/287 |
| 访问控制合约 | 222/370 | 21/23 | 165/214 | 251/404 |
| 重入节点 | 83/127 | 363/363 | 130/161 | 171/177 |
| 访问控制节点 | 87/145 | 9/10 | 86/119 | 121/127 |

最终route分布（恢复手段可重叠；legacy单独为旧支持）：

| 任务 | legacy | modifier | inheritance | version | aggregate | access_shape |
| --- | --- | --- | --- | --- | --- | --- |
| 重入合约 | 2035 | 281 | 731 | 247 | 252 | 5 |
| 访问控制合约 | 2128 | 254 | 416 | 251 | 201 | 5 |
| 重入节点 | 1210 | 103 | 529 | 171 | 151 | 3 |
| 访问控制节点 | 1550 | 107 | 177 | 121 | 107 | 3 |

旧成功函数共6923个任务内实例（两粒度有重叠，非6923个独立源码函数）全部比较原solve与solve_v2的完整RDResult，facts/in/out/definitions/reachable/iterations/uses均一致；旧投影事实、端点和边重数逐函数一致，包括零投影事实函数569/286/382/159。by_ast对比通过文件实例为136/102/69/55；这仅统计两种视图都可构造的文件，并非把文件级版本回退排除出支持率分母。modifier事实过滤均为0。

四任务各用inside_token float32[512]、CPU、G1R构造一次对应模型并validate_registration。L1正向canonical数为21/22/21/22，对应独立REV相同数量，总新增类型组合42/44/42/44；逐canonical名称和边数存model_schema.json。参数量依次4871698、4871698、4715746、4789618。只做构造/注册，没有真实图forward、loss或optimizer。最终验收耗时约91.72/61.41/52.94/31.50秒，是CPU构图核验时间，不是训练耗时。

**41.8 剩余范围限制和结果解释**

四任务仍回退276/357/85/102个函数。完整Top10、旧原因→新route或仍回退原因的交叉表在各summary.json。主要类别是多个/带参数/带副作用或嵌套调用的modifier、版本域无证据或跨作用域边界、assembly、new_expression、inline_array_expression和真正嵌套写；均保留原文件和HCG。

当前L1是聚合基变量粒度：不同成员或数组元素会合并到同一声明的基变量上，弱定义是保守“可能更新”，不是字段敏感的数据流。用户类型中的contract/enum也按文档保守归为aggregate。ordinary call的聚合参数只记读取，内部函数对memory/storage引用的修改与别名传播没有摘要，因此不能宣称完整、无漏报的数据依赖分析。

单个前缀modifier恢复不等于新增控制依赖，也不等于支持任意modifier内联。新增跨函数状态锚点关系与环境源节点分别属于Prompt 3/4，尚未在本阶段实施。支持率与边数增加不证明漏洞检测F1提升，也未解决作者标签的历史争议。

**41.9 测试、实际运行命令与收据**

最终定向集合为38访问＋30RD＋19集成＋9验收入口，共96项。全部v2含P1/P1b共182 passed、0 failed/skipped、8条既有DGL/NetworkX弃用warning，8.06秒；原DDG＋graph_utils 223 passed、0 failed/skipped、29条既有warning，3.44秒。合计405项，不重复累计定向执行、不宣称全仓库测试全集。

MY_BANK.Collect预期5类def-use事实与acc弱写通过；弱写不KILL、整体赋值KILL、storage数组push、前缀modifier、string参数、晚失败无残留、旧fixture超集均通过。额外核验声明遮蔽、unknown/函数类型回退、重复tuple、嵌套mutation、空事实旧成功、SHA绑定版本、错投影不猜近邻以及标签/token干预不改变边。测试中最初版本元数据fixture不完整及CSV转义错误已按现有CSV/源码/行记录校验格式修正，未放宽生产校验。

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
CUDA_VISIBLE_DEVICES= python -B -u -m scripts.DFG.dfg_v2.l1_build --output scripts/DFG/experiments/artifacts/dfg_v2/l1_build/final_route_audit
~~~

上述构图命令是本轮实际执行命令；该目录已经存在，重跑须显式换新输出路径，不能覆盖。入口另支持--manifest、--baseline-summary、--max-iterations，未虚构原脚本参数。最终每任务含hcg.gpickle、audit/inputs/acceptance/model_schema/manifest/summary JSON；批次含summary.csv/json、run_inputs.json和receipt.json。输入图/源码/manifest/P0摘要、运行前后代码SHA均核验。原write_bundle会写旧adapter/version，本步在v2入口独立包装正确的v2 manifest，未修改旧工具。

完整测试log/XML、两次构图日志、route修正前后比较和最终validation在prompt2_v1。最终源代码与产物路径/摘要由该收据绑定，不把首轮旧route报告当作最终审计。11077个受保护文件SHA不变，三文档旧字节前缀一致。代码与三文档按共享约定本地提交，未stage图/锁文件或其他历史资产。

**41.10 停止点**

本轮完成Prompt 2的L1扩展、全部要求测试和四任务真实构图/模型注册验收，无方案替换待批。按共享约定本地提交后停止，未自动push、未启动Prompt 3/4/7/8或任何模型训练。实施、复核与记录AI：Codex。


## 42. 2026-10-24 DFG v2 Prompt 3：L2状态变量声明中转关系（Codex）

**42.1 起点、授权与修改边界**

本轮按最新PROMPTS.md第4.1共享上下文和Prompt 3实现。工作树为/home/zhao/SmartContract/ge-sc-llm-ddg-v11，分支dfg-v2，起点80afa66681ba46f848472895eae6871957a3c7ec；只读核验远端同一HEAD。before.json保存起点、11087个受保护已跟踪文件SHA、三文档原始字节数/SHA、l1_access.py原SHA和已有未跟踪清单。本轮不改PROMPTS、不改冻结DDG/HGT/tokenizer/训练代码，不覆盖旧图、标签、折或产物。实现、复核与记录AI均为Codex。

范围为在P2最终L1图上旁路添加L2；L2不依赖L1成功，不新建state节点，不实现L3、控制依赖或训练。旧HCG的节点集合、顺序、属性、标签和token，原CFG/CG边/key/属性及L1 DATA_DEF_USE边/证明属性均严格保留。模型仍由P1/P1b的G2R adapter生成独立REV关系，NetworkX中只存正向。

**42.2 文件清单与修改原因**

以下均在scripts/DFG/dfg_v2/：

| 文件 | 动作 | 核心职责/原因 |
| --- | --- | --- |
| projection_view.py | 新建 | 复制SourceView构造逻辑并注明原路径/SHA；只去掉scope_mode，mode=None，保留预处理token校验及raw/compat映射 |
| units.py | 新建 | AST精确投影并划分语句自己的表达式区域；有独立节点的for子表达式自己负责，缺投影的语句不得上挂父节点 |
| access_shape.py | 新建 | 抽取P2实际grammar的前缀delete/update访问链识别纯函数，L1/L2共用 |
| l1_access.py | 最小修改 | 原内联形状识别改调共享函数；6行增加、21行删除，四任务重建证明计算不变 |
| state_binding.py | 新建 | callable级保守局部遮蔽、C3/当前合约唯一状态绑定、常量排除、受限storage别名及接收者类型证据 |
| state_access.py | 新建 | 各Unit区域内READ/WRITE提取；赋值/复合/update/delete/tuple/index/确认数组push-pop及alias |
| l2.py | 新建 | 旁路加两种关系、去重、证据索引、分类回退与不变量检查 |
| l2_projection_audit.py | 新建 | 全部真实文件投影等价、声明锚点及恢复文件审计 |
| l2_build.py | 新建 | 绑定P2最终产物，四任务构图、L1回退独立覆盖、Top10度、固定抽边、CPU G2R注册、manifest/receipt |

新增测试8个：test_access_shape.py、test_projection_view.py、test_units.py、test_state_binding.py、test_state_access.py、test_l2.py、test_l2_projection_audit.py、test_l2_build.py，分别24/10/11/25/47/13/11/21项，合计162项。三份已有文档只追加本轮记录，所有原文保持。

**42.3 审查中确认的选择、用户批准与修复证据**

1. 用户明确批准push/pop类型核验。审批问题ID为call_813c0a5a2e4e40c890a79d25c61b0f9a，回复“同意，只对确认的数组记录 push/pop 写入（推荐）”。原模板按方法名识别，会把合约对象target.push(1)/target.pop()误判为写target。现只对接收者实际类型为动态数组或bytes记录READ+WRITE；固定数组、bytesN、string、合约和未知类型按普通调用读取可确认根及参数，记录跳过写入的理由。bytes是动态字节数组的实现口径，不泛化到所有字节/字符串类型。不增加完整类型系统或调用摘要。
2. 类型核验使用访问链选中后的类型，不只看状态根类型。struct.array、mapping[key]、多维数组元素逐层识别；alias初始化/重绑定保留指向位置类型，再解释alias后续访问链。union中有不同目标，分别依据证据判定。
3. legacy无数据位置的隐式storage只用于符合版本和类型证据的局部引用；参数/返回值不能仅因legacy就视作storage。memory/calldata不建storage别名；重复局部名禁用别名推断，名字仍用于保守遮蔽。这些是模板“局部p”的落实，不扩大支持范围。
4. 实际grammar的revert_arguments包装节点原先会漏遍历状态读取，已在新增L2提取器中修复并回归。原HCG无对应revert节点时，该读取被审计为unmapped，不猜测挂到相邻节点。
5. push/pop最小反例修复前定向测试2项失败，修复后相关state_binding/state_access共72项通过。证据在prompt3_v1/push_pop_fix/{before.log,after.log,after.xml,regression.json}，保存命令、前后SHA，不删除关键断言或更改错误期望。
6. 初次push_pop_review.json的顶层source字段被探针后续读取的Wallet源码覆盖，审计发现后保留原文件，新增push_pop_review_corrected.json。新记录绑定旧件SHA、正确反例源码SHA、旧反例事件、修复后重探结果和当前runtime；重新校验70处语料出现的源码SHA/字节跨度。明确旧事件与修复后事件不相同，不伪造“修复前输出”。该问题仅影响探针说明字段，未用于L2输入构图。
7. 原模板与实际既有代码无其他需要替换的方案。本轮未修订PROMPTS原文；批准的收紧在三文档与证据中记录，后续需按这些约束解释L2。

**42.4 语义、投影和失败处理**

局部遮蔽收集整个callable的参数/返回值/局部声明（包括出现在引用之后的声明）；按声明身份绑定，非同名即连边。C3必须获得唯一state_variable_declaration；ClosedScopeJ不支持时仅检查当前合约体内唯一声明，记录回退依据。this.x、Contract.x和a.x的属性x不会单独当状态；默认排除constant。

Unit中if/while/do只分析条件，for按现有独立HCG节点归属；callable节点只分析modifier实参，不吞入函数体。state声明只分析初始化表达式。分析器读取源码/元数据与AST，不从token/标签/预测提取关系。statement或state声明不能精确投影时记录unmapped/anchor_missing，保留样本，不按最近行号补边。

显式storage和有证据的legacy局部引用只接受状态根初始化/整体重绑定，可能目标取并集；不追踪alias-of-alias，不分析被调函数修改，不处理精确storage slot。L2本身流不敏感：跨函数“写→声明→读”表示共享状态上下文，不能解释为读必然读取该写的值。每个(src,dst,relation)只保留一条边，state_vars排序，via_alias取OR，evidence_indices保留所有对应事实；不加声明自环，不删除同端点其他关系。


**42.5 投影视图和L1无变化验收**

| 任务 | SourceView成功文件映射一致数 | P0 Supported锚点 | 本轮ProjectionView锚点 |
| --- | ---: | ---: | ---: |
| 重入合约 | 136 | 2360/2369 | 2369/2369 |
| 访问控制合约 | 102 | 872/922 | 922/922 |
| 重入节点 | 69 | 1788/1788 | 1788/1788 |
| 访问控制节点 | 55 | 403/403 | 403/403 |

四任务合计362个原SourceView成功文件实例，mapping/compat_ids/compat_nodes完全相同。R合约2个、AC合约6个原版本作用域受阻文件恢复9+50个声明锚点；ProjectionView失败文件为0。这里100%是已有状态声明的投影命中率，不是所有状态访问或语义的支持率。L1仍按既有SupportedSourceView策略，不因ProjectionView而放宽。

共享prefix helper提取后，四任务重新运行L1，完整graph_fingerprint和computation_fingerprint均与P2 final_route_audit逐项一致，DATA_DEF_USE仍为5659/5713/3419/3889条。L1复核耗时约31.15/22.74/20.34/12.62秒；未覆盖P2图。绑定证据在prompt3_v1/l1_equivalence/receipt.json和各任务记录。

**42.6 四任务真实L2构图与模型接入**

| 任务 | 文件 | 原节点 | 新WRITES | 新READS | 总L2 | L1回退函数有L2/总数 | 回退函数贡献边 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 重入合约 | 142 | 18312 | 3108 | 4314 | 7422 | 182/276 | 480 |
| 访问控制合约 | 114 | 13432 | 1609 | 2208 | 3817 | 224/357 | 707 |
| 重入节点 | 71 | 12036 | 2254 | 3070 | 5324 | 51/85 | 195 |
| 访问控制节点 | 57 | 7710 | 767 | 1091 | 1858 | 72/102 | 284 |

| 任务 | 跨callable写读对 | alias边/占L2比例 | unmapped出现 | L2 canonical含REV | 模型参数 | 构图及验收秒 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 重入合约 | 10667 | 231 / 3.1124% | 219 | 16 | 5003026 | 63.5195 |
| 访问控制合约 | 7009 | 148 / 3.8774% | 228 | 18 | 5019442 | 42.0626 |
| 重入节点 | 7692 | 223 / 4.1886% | 101 | 16 | 4847074 | 38.6041 |
| 访问控制节点 | 3974 | 148 / 7.9656% | 93 | 18 | 4937362 | 21.0660 |

cross_callable_pairs按同一声明的唯一写语句/读语句对统计，且callable不同；状态初始化不作为callable对。不代表跨函数控制流或可行路径。unmapped是访问出现数，不是文件数或节点数；四任务anchor_missing均0。L2 callable统计含modifier，不能拿它直接当L1函数支持率分母。

Top10 READS出度和WRITES入度逐声明完整列在各任务summary.json（变量/文件/节点/度）。例如spank_chain_payment.sol的Channels在重入任务READS出度85；热点未截断。每个新增canonical及正向/REV边数在model_schema.json；同一正反关系边数逐项相等。只构造四个CPU G2R模型并验证schema，inside_token维度512；没有真实图forward、fit或optimizer step，不据此宣称GPU显存或训练表现通过。

绑定unresolved主要为state_name_missing，四任务分别2340/2529/1550/1744次；state_name_ambiguous为96/51/18/17次。这里包括无法归到状态声明的普通调用名字，不等同全部是错误或漏掉的实际状态访问。别名未确认原因包括重复局部声明、RHS被局部遮蔽、非链式RHS、版本证据不足；详细分布及排除项分别存summary/audit，避免合并为一个“失败率”。

**42.7 测试、样本复核与证据强度**

先通过模块定向测试与push/pop前后回归，再完成全v2与旧DDG回归。最终v2 344 passed、0 failed/errors/skipped、8条warning、8.18秒；旧DDG＋tests/test_graph_utils.py为223 passed、0 failed/errors/skipped、29条warning、3.52秒。合计567项通过（不重复计入此前定向执行），不是全仓库测试全集。警告为既有DGL/NetworkX等弃用提示，无新增失败。

测试覆盖if/for/modifier/initializer单元边界、前缀delete/update、storage/memory/legacy及遮蔽、继承回退、状态重绑定、未知类型push/pop、缺失语句不误投影、标签/token干预不影响事实、图边去重及原始属性保留、错误输入摘要和重复输出目录拒绝。L1四图重建是独立于单元测试的计算不变证据。

每任务排序后random.Random(0)抽20条唯一L2边，四任务共80条。独立Codex复核80条边对应85处源码出现，含5条alias边；源码SHA、AST跨度、绑定、Unit归属和读写方向均核对，未发现具体错误。PROGRESS附各任务固定样本前5条共20条完整端点源码；完整80条在各任务edge_sample.json和prompt3_v1/manual_edge_review.json。此为AI辅助源码检查，尚无领域专家独立标注和外部solc编译验证。

最终另行只读复核355个当前runtime SHA、4任务manifest/file SHA和P2链式绑定，352个唯一输入/源码/产物路径、384个任务内源码实例和172个元数据路径实例均通过。原HCG与L1/新L2的节点、基础边、L1 key/属性再次逐项核验，80条样本审查身份仍一致。

**42.8 实际命令、产物与恢复**

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
CUDA_VISIBLE_DEVICES= python -B -u -m scripts.DFG.dfg_v2.l2_projection_audit --output scripts/DFG/experiments/artifacts/dfg_v2/prompt3_v1/projection_audit
CUDA_VISIBLE_DEVICES= python -B -u -m scripts.DFG.dfg_v2.l2_build --l1-directory scripts/DFG/experiments/artifacts/dfg_v2/l1_build/final_route_audit --output scripts/DFG/experiments/artifacts/dfg_v2/l2_build
~~~

这些输出目录已存在，重跑必须使用新输出目录，入口拒绝覆盖。测试完整log/XML保存在prompt3_v1，构图入口无resume训练含义。新图按l2_build/<task>/hcg.gpickle保存，配套audit、inputs、acceptance、model_schema、edge_sample、manifest、summary JSON；批次summary.csv/json、run_inputs.json、receipt.json绑定运行代码、源文件与输入SHA。include_constants默认False，可显式配置；本轮四任务均为False。

运行期间原图、原P2 L1产物和历史文档正文没有改动。最终保护校验、测试XML摘要与三文档追加前缀证明写入prompt3_v1/validation.json；本地提交SHA另写commit_receipt.json，避免文档嵌入自身提交哈希循环。产物不加入本轮Git提交，原有未跟踪资产/lock保留。

**42.9 限制、未执行事项和停止点**

当前L2为保守、流不敏感的状态基变量关系，字段/数组元素汇总到声明，alias多目标取并集可能增加过近似；不支持完整指针/引用分析、被调用函数摘要和精确存储位置。无版本证据只影响需要版本判定的alias分支，不以无版本为理由删整个文件。缺原HCG emit/revert等节点的事实仍未接入模型。构图正确不代表噪声和新增聚合参数不会影响后续训练。

本轮未下载/安装/执行新的solc，Solidity样例只进行了当前解析器和语义/投影测试，不能称编译验证通过。未启动Prompt 4/L3、环境节点、正式或smoke训练，没有新增F1结论。按共享上下文本地提交Prompt 3后停止，未自动push。后续Prompt 4可复用ProjectionView/Units，但须单独按其要求实施验收。


提交前补充：对新增文件执行暂存区格式检查时，发现 l2.py、projection_view.py、tests/test_l2.py 各多一个文件末尾空行；未发现其他格式问题。为保持已验收源码与四任务产物的 SHA 绑定，不再改动这三个文件。最终格式检查仅在该次命令中关闭 blank-at-eof 提示（未修改 Git 配置），其余空白错误检查仍启用；默认检查输出及此处理记入 staging_validation.json。这是格式提示，不涉及计算或测试结果。


## 43. 2026-10-24 Prompt 4.0：L2三个正确性修订与独立重建（Codex）

按更新后的PROMPTS.md（47f3f2c）先完成Prompt 4第0部分，未改变方案，也未提前加入L3文件。修改state_access.py让struct_field_assignment只访问value字段，避免把call选项名value/gas误读为状态；state_binding.py把精确string/bytes类型计入有版本证据的legacy局部storage引用，bytes1…bytes32不纳入；units.py增加try_statement的attempt区域，缺HCG节点计unmapped，不挂函数节点。l2.py/projection_view.py/tests/test_l2.py仅删除末尾多余空行。

新增test_prompt4_zero.py共20项，实际grammar先行核验。相同测试修复前10 failed/10 passed；修复后连相关既有测试126 passed。最终全v2 364 passed、旧DDG+graph_utils 223 passed，共587项，0失败/跳过，8/29条既有弃用warning。测试包含版本不确定、显式memory/calldata、var字符串/字节引用、名字字段和接收者读取、try独立归属及图不变量。仅解析器/语义测试，未执行solc。

四任务已重建至artifacts/dfg_v2/l2_build_r1/，原l2_build/只读保留。逐任务新增/删除边均0，边属性变化均0，完整图fingerprint全部一致。unmapped仍219/228/101/93，alias绑定仍45/29/42/29，WRITES/READS仍3108/4314、1609/2208、2254/3070、767/1091。说明这些反例缺陷确实已由回归覆盖，但本批真实图未触发改变投影结果的情况；不能据“图相同”认为修复无效。

后续L3及G2R使用l2_build_r1/。不重跑L1：本次修改的units/state_binding/state_access不在L1导入路径，l1*.py与其旧依赖SHA均保持，EOF清理无计算改变。P2最终L1作为输入仅核验manifest/SHA，不覆盖。原标签/token、CFG/CG、HGT和训练逻辑保持。

实际命令（环境同§4.1）：
~~~bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
CUDA_VISIBLE_DEVICES= python -B -u -m scripts.DFG.dfg_v2.l2_build --output scripts/DFG/experiments/artifacts/dfg_v2/l2_build_r1
~~~
输出已存在，禁止覆盖重跑。证据在artifacts/dfg_v2/prompt4_v1/p4zero/，包括grammar_probe、before/after、全回归日志/XML、rebuild.log和逐任务comparison.json（边差异证据列表为空）。本阶段单独本地提交“Prompt 4.0”，随后才实现第1–5部分；未push、未训练。实施、复核与记录AI：Codex。


## 44. 2026-10-24 Prompt 4 L3实施中：等待一项已确认的AST适配决策（Codex）

阶段4.0已提交71f19dc，后续实现目前尚未提交、未封存L3正式产物。新增env.py/tokens.py/l3.py/l3_build.py/l3_forward.py及test_env.py/test_tokens.py/test_l3.py/test_l3_build.py。已完成14键/18写法、词法遮蔽和明确import别名、辅助节点旁路叠加、离线冻结token编码、L2链式绑定及隔离CPU前向验收入口。未修改HGT、tokenizer原逻辑、训练脚本或原图标签。

独立定向测试：env 63项、tokens 42项、archive/forward guards 24项通过；L3集成除下述待决策反例外23项通过（1项明确deselected，不计作全套通过）。重入合约原图token离线抽样20/20逐位一致。首次集成测试另有5项因共享合成夹具正例缺category而失败，现仅补齐新测试夹具schema；没有修改真实标签、模型或降低断言。真实L3四任务构图和8次CPU前向尚未执行，无训练。

阻断反例：实际grammar把msg.gas + gasleft()解析成call_expression(function=binary_expression(...,gasleft))；this.balance + address(this).balance的最外member对象也可能是binary_expression。按文档仅识别裸function/direct object会漏识别合法写法。完整20例探针在prompt4_v1/env/call_precedence_probe.json。保留test_spellings_merge_per_file_and_edge_not_per_occurrence的失败断言，没有用改写源码或删测试掩盖问题。

已通过异步问题请求用户批准“受限AST后缀适配”：仅沿已确认的未加括号binary右侧/unary参数恢复已知ENV调用/成员，继续检查遮蔽；不越过显式计算括号，不修改grammar、源码、HCG或模型。此项超出文档字面AST匹配规则，按用户“替代方案须先征求同意”要求暂未应用。备选是保留规则并明确漏识别限制。待答复后继续完成测试、真实图验收、详细记录和Prompt 4第二次提交。状态证据在prompt4_v1/pending_decision.json。实施与记录AI：Codex。


## 45. 2026-10-24 Prompt 4 L3完成：环境源节点、ENV_FLOW与双向前向验收（Codex）

**45.1 起点、授权与历史关系**

本条是第44节“等待决策”的完成续记；保留第44节及 pending_decision.json 的原始内容，不把历史待审批状态改写成已获批。Prompt 4起点为47f3f2c7a12aa10fec740b17d80f1421179ffc63，已完成pull --ff-only与共享§4.1核对。第0部分已独立提交71f19dc6848e88fc24fb38be5759d1ebd0fcb326，本次第1–5部分随后单独本地提交，未push。没有自动开展Prompt 5。

用户通过 call_a73e5a2e373d45e8984d39d0f0d288e0 明确批准“同意增加受限 AST 适配（推荐）”。批准记录另存 prompt4_v1/approved_decision.json。修改理由是当前实际grammar的后缀优先级形状导致文档裸callee/direct receiver规则漏掉合法环境读取；并非为了增加图边数或改变标签。

**45.2 文件清单、复用与未变范围**

本次新增5个生产文件和4个测试文件，均在 scripts/DFG/dfg_v2/：

| 文件 | 职责与关键实现 |
| --- | --- |
| env.py | 固定14个ENV_KEYS、18种SPELLINGS；EnvExtractor只遍历Unit regions；整callable局部名/合约成员/文件级显式声明遮蔽；已确认grammar后缀适配与审计。 |
| tokens.py | TokenEncoder复用原TOKENIZER/REVISION/cached_tokenizer/encode_ids；冻结recipe与完整资产SHA校验，离线编码，不加载LLM权重。 |
| l3.py | augment_l3、strip_aux、输入与原图不变量；先在原节点图投影，后统一分配文件级环境节点及ENV_FLOW。 |
| l3_build.py | L2→L1→原任务输入链式只读核验；四任务构图、特征重编码对比、覆盖/抽样、CPU独立worker、manifest/receipt。 |
| l3_forward.py | 每profile一次CPU eval/no_grad前向；每层环境表示按键跨文件比较，输出shape/finite、canonical、参数量、RSS、时间和零差异文件对。 |
| tests/test_env.py | 84项环境键、写法、遮蔽、声明位置、assembly、实际AST及后缀边界回归。 |
| tests/test_tokens.py | 42项编码流程、类型/长度/特征recipe、资产绑定与加载前后核验。 |
| tests/test_l3.py | 24项辅助节点/边、原图不变量、别名合并、缺节点不误投影、同文件合并、监督池化排除和小图梯度。 |
| tests/test_l3_build.py | 24项归档链、拒绝错误输入/重复输出、token抽样一致性和按类型内行身份比较。 |

旧代码无本阶段修改：原process_graphs/sco_models、HGT、tokenizer生成逻辑、训练脚本、所有已冻结DDG模块与旧图/标签/折/产物保持。P4.0的7个代码/测试文件在本阶段也保持该提交的SHA。只追加HANDOVER.md、本训练文档及PROGRESS.md。未改PROMPTS.md。新产物保存在未跟踪artifacts/dfg_v2，不加入源码提交。

**45.3 获批解析调整与边界**

实际解析器将 msg.gas + gasleft() 的调用function置为整个binary_expression；this.balance + address(this).balance 的object也可能包含二元表达式。适配只沿原始未括号包围的 binary.right / unary.argument，并要求 child.end_byte 与父表达式结尾对齐，最后仍须匹配已有已知ENV写法。禁止穿越显式复合括号、三元表达式或任意计算callee；(a+msg).sender、(1+gasleft)() 不猜测。普通裸callee规则与遮蔽判定保持；this/address按模板作为保留语法处理。

每次适配记录 grammar_shape_recovered、原AST跨度、leaf跨度/文本、路径、checked_name及shadow_reason；EnvOccurrence接口不变。仍遍历左操作数和调用参数，避免恢复右侧时丢失其他读取。以相同最终test_env.py断言验证：修复前13 failed/71 passed，修复后84 passed；加test_l3原合并写法断言共108 passed。未删除测试、替换成错误期望或给源码加括号掩盖缺陷。证据 env/postfix_recovery_v1/receipt.json 与原20例AST探针均保留。

其他实现选择沿用文档：显式import alias只作为文件级已知遮蔽名，不读取外部文件；普通now名字字段、member property、类型名不当成环境值；builtin revert参数的当前grammar包装被遍历，自定义error名不当成值；assembly只计数不解释。Unit边界/ProjectionView/StateBinder直接复用P3，L1是否回退不阻止独立L3事实。绑定不明确或投影不到的事实审计丢弃，样本与原图保留。

**45.4 图、特征与监督约定**

一个(source_file,ENV_KEY)最多一个env_source，仅至少一条已投影用途时生成。按文件词典序及固定ENV_KEYS顺序，自最大原整数ID+1连续追加。每个(env,unit)一条正向ENV_FLOW；同语句多次读取合并为一条边，spellings排序、evidence_indices保留所有出现。因此“出现数”和“边数”不是同一统计。原节点、节点顺序、全部原属性、CFG/CG/L1/L2边及key/属性均逐项保持，strip_aux后fingerprint与输入完全一致，文件之间无连接。

新节点属性恰为9个原键加dfg_v2_aux；method为空、node_source_code_lines为空、node_info_vulnerabilities=None，没有伪造源码位置/标签。NetworkX只存正向；G3R通过既有模型输入adapter增加独立REV_ENV_FLOW，G3与G3R共用同一个NetworkX图。监督按env_source类型排除、合约_pool_rows排除；合约bookkeeping可包含辅助行，但不参与池化或损失。训练读取路径不调用需要source_path的get_function_boundaries，故无需额外添加属性。

原token实际类型为numpy.ndarray/float32/(512,)；保留原图code原样（含原存储引号），tokenizer取完整input_ids并包含special tokens，然后使用原encode_ids取前512、右补0；不启用truncation=True，不加载完整语言模型。固定TOKENIZER/REVISION/本地资产集合及SHA写入audit，加载前后和构图后再核验。四任务seed=0各抽20个原节点，80/80逐位一致且重复编码一致。访问控制合约抽样曾出现683>512的tokenizer提示，这是先完整分词再截512的预定流程；没有把超长序列传给LLM模型，最终形状与原特征严格一致。

**45.5 四任务真实验收统计**
| 任务 | 文件 | 原节点 | env节点 | ENV_FLOW | unmapped出现 | L1回退中有ENV的函数/回退总数 | 回退贡献ENV边 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 重入合约 | 142 | 18312 | 298 | 3857 | 288 | 56/276 | 108 |
| 访问控制合约 | 114 | 13432 | 261 | 2536 | 314 | 97/357 | 160 |
| 重入节点 | 71 | 12036 | 187 | 3200 | 126 | 26/85 | 42 |
| 访问控制节点 | 57 | 7710 | 182 | 1948 | 121 | 37/102 | 58 |

| 任务 | profile | 参数量 | 输出形状 | 前向秒（含hook） | 进程峰值RSS MiB | 两层同键跨文件最大差异 |
| --- | --- | ---: | --- | ---: | ---: | --- |
| 重入合约 | G3 | 5004308 | [142, 2] | 3.2534 | 2034.66 | 0.00000000 / 0.00000000 |
| 重入合约 | G3R | 5283380 | [142, 2] | 4.2754 | 2167.25 | 0.49534172 / 0.49247390 |
| 访问控制合约 | G3 | 5004308 | [114, 2] | 2.4988 | 1806.25 | 0.00000000 / 0.00000000 |
| 访问控制合约 | G3R | 5299796 | [114, 2] | 3.1733 | 1899.18 | 0.43592823 / 0.42361152 |
| 重入节点 | G3 | 4840148 | [12223, 2] | 2.3031 | 1734.73 | 0.00000000 / 0.00000000 |
| 重入节点 | G3R | 5111012 | [12223, 2] | 2.7119 | 1835.71 | 0.44532990 / 0.43481565 |
| 访问控制节点 | G3 | 4922228 | [7892, 2] | 1.8451 | 1561.85 | 0.00000000 / 0.00000000 |
| 访问控制节点 | G3R | 5217716 | [7892, 2] | 1.9676 | 1610.03 | 0.36489880 / 0.36927533 |

上述unmapped均来自原作者图缺少对应emit_statement节点的出现，不挂到函数节点，不创建孤立环境节点；均非丢弃文件。四任务无file/projection fallback、shadowed与unknown_env_member均为0；这些路径另有合成回归，不意味着所有真实源码不存在其他不支持语义。跳过assembly分别15/14/12/9处。获批AST恢复实际触发20/22/14/14次，均记录原跨度与恢复路径。

完整14键统计（包括零出现项）、各写法数量、unmapped AST类别、shadow原因、各文件与L1回退函数明细在每任务summary/acceptance/audit。ENV新增canonical：重入合约5正向+5反向、访问控制合约5+5、重入节点4+4、访问控制节点5+5；不是将14个ENV键分别注册为14种关系。环境键通过各env_source的code/token区分。

**45.6 真实模型前向与证据边界**

每任务G3与G3R各一次CPU、eval、torch.no_grad前向，共8次；没有loss、backward、optimizer或训练。小图单元测试的反传与真实图验收严格区分。节点输出包含辅助节点行，原监督mask仍排除这些行；合约输出是每文件两类logits。默认原HGT计算结构、512输入、128hidden/2层/8头保持。前向时间包含hooks与跨文件比较开销，RSS是独立worker进程峰值，不是GPU显存。

四任务两层G3同键跨文件最大差异全部为0；G3R两层最大差异见表，确认REV_ENV_FLOW让环境节点表示受使用处上下文影响。这是未训练初值上的消息接入证据，不是F1提升或纯语义因果效果。只有一个文件使用某键时没有跨文件可比对，不把它记为失败。

每个键和文件对的零/容差内差异均列入G3R_forward.json：同一incoming关系和上一层源表示集合是已确证解释；集合不同时保留“聚合碰撞/对称性未解析”分类，不伪造注意力因果。额外静态复核只读图、token和模型输入关系，不追加forward或训练；结论另附于下方及prompt4_v1/zero_pair_static_review/。部分不同邻域在1e-6内相同的确切数值原因仍未确定，不据此宣称所有文件表示都不同。

**45.7 测试、完整性与真实抽样**

最终DFG v2全集538 passed（相对P4.0新增174项），0 failed/error/skipped，8条既有DGL/NetworkX弃用warning，11.47秒；旧scripts/DFG/tests及tests/test_graph_utils.py为223 passed，0 failed/error/skipped，29条既有弃用warning，3.06秒。合计761项，通过数不重复叠加此前定向执行。新增样例按当前parser健壮性/语义边界测试理解，未执行Solidity编译验证。

初次L3合成集成测试另有5项因共享合成夹具正例缺category失败，仅在新test_l3夹具补齐该字段，不修改真实标签/模型。最初6失败和23 passed/1 deselected记录仍保留；当前最终全套无跳过。L2归档审查补充summary.all_acceptance_passed必须为True，错误来源/摘要/资产/图特征/重复任务/重复输出均拒绝。

冻结11095个既有受保护文件SHA未变；P4.0代码SHA未变；L3构建365个runtime SHA在开始、结束与提交前核对一致。三文档原文prefix保留。各任务receipt/manifest/input/graph/feature/source链式校验通过，原标签与特征不重新生成；新的token只用于新增环境节点。

独立最终复核final_independent_review.json已accepted：四任务祖先链/manifest、365个runtime文件、全部原图不变量、8份CPU收据通过；80条固定边共84处出现均验证源码SHA、字节区间、AST区域和精确原节点投影，复核没有再次运行模型。

四任务每任务seed=0抽20条ENV_FLOW，80条完整key、spellings和目标语句原code写入PROGRESS，完整source SHA和evidence在对应edge_sample/audit/inputs。复核是AI辅助源码检查，不等同独立专家Oracle或编译器证明。

**45.8 命令、输出与停止点**

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
CUDA_VISIBLE_DEVICES= python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
CUDA_VISIBLE_DEVICES= python -B -u -m scripts.DFG.dfg_v2.l3_build --l2-directory scripts/DFG/experiments/artifacts/dfg_v2/l2_build_r1 --output scripts/DFG/experiments/artifacts/dfg_v2/l3_build
~~~

上面构图命令已执行，输出目录存在时拒绝覆盖，勿直接重复。最终数据在artifacts/dfg_v2/l3_build/；测试日志/XML、批准前后证据、独立复核、提交收据在artifacts/dfg_v2/prompt4_v1/。本地正式图不自动上传GitHub。

仍保留范围限制：环境键是源码中的环境量类别，不是记录动态运行时取值；只实现文档14键，assembly不解释；不进行跨文件连边、完整Solidity类型/版本验证、调用语义总结或缺失HCG节点补建。旧P3全L2图此次P4.0重建虽逐图完全相同，反例修复仍有必要。L3新增关系是否有收益须留给后续既定训练阶段，本轮未训练、未测F1、未做GPU显存验收、未执行solc、未开始Prompt 5或推送。实施、复核与记录AI：Codex。

**45.9 零/容差内文件对静态补充（不再前向）**

原前向报告中未解析的1,970个“任务×层×键×文件对”里，900对满足token与canonical归一化邻域的参数无关充分条件，解释精确算术下的表示等价；另外1,070对仍未解析。此计数不是独立实验次数，也不是所有零差异对的总数。每对及原forward SHA保存在zero_pair_static_review/，原forward JSON保持不变。

| 任务 | 第一层：静态充分条件 / 未解析 | 第二层：静态充分条件 / 未解析 |
| --- | ---: | ---: |
| 重入合约 | 0 / 68 | 7 / 4 |
| 访问控制合约 | 435 / 44 | 11 / 435 |
| 重入节点 | 0 / 65 | 4 / 4 |
| 访问控制节点 | 435 / 105 | 8 / 345 |

例如访问控制buggy_11与buggy_14的this.balance分别接7条、4条相同token的_recipient.transfer(address(this).balance);，同canonical消息值相同，softmax加权和不会仅因重复次数改变。这适用于第一层，不能直接推广至第二层；其余不同输入但输出≤1e-6的情况可能涉及注意力集中、聚合或数值消差，但本轮没有保存attention权重，不将推测写成已证原因。900对的静态充分条件也不等于浮点计算的逐位因果证明。

Per-key coverage (nodes / ENV_FLOW / occurrences / unmapped; spelling counts):

#### 重入合约 / reentrancy_author_contract

| key | nodes | edges | occurrences | unmapped | spellings |
| --- | ---: | ---: | ---: | ---: | --- |
| msg.sender | 136 | 3381 | 4141 | 267 | {"msg.sender": 4141} |
| msg.value | 50 | 107 | 121 | 11 | {"msg.value": 121} |
| msg.data | 5 | 5 | 5 | 0 | {"msg.data": 5} |
| msg.sig | 0 | 0 | 0 | 0 | {} |
| tx.origin | 3 | 3 | 3 | 0 | {"tx.origin": 3} |
| tx.gasprice | 0 | 0 | 0 | 0 | {} |
| block.timestamp | 48 | 130 | 151 | 10 | {"now": 136, "block.timestamp": 15} |
| block.number | 4 | 10 | 10 | 0 | {"block.number": 10} |
| block.difficulty | 0 | 0 | 0 | 0 | {} |
| block.coinbase | 0 | 0 | 0 | 0 | {} |
| block.gaslimit | 0 | 0 | 0 | 0 | {} |
| blockhash | 2 | 2 | 2 | 0 | {"blockhash(...)": 2} |
| gasleft | 0 | 0 | 0 | 0 | {} |
| this.balance | 50 | 219 | 219 | 0 | {"address(this).balance": 217, "this.balance": 2} |

#### 访问控制合约 / access_control_author_contract

| key | nodes | edges | occurrences | unmapped | spellings |
| --- | ---: | ---: | ---: | ---: | --- |
| msg.sender | 112 | 979 | 1468 | 292 | {"msg.sender": 1468} |
| msg.value | 22 | 49 | 60 | 10 | {"msg.value": 60} |
| msg.data | 6 | 14 | 14 | 0 | {"msg.data": 14} |
| msg.sig | 0 | 0 | 0 | 0 | {} |
| tx.origin | 42 | 1114 | 1114 | 0 | {"tx.origin": 1114} |
| tx.gasprice | 0 | 0 | 0 | 0 | {} |
| block.timestamp | 22 | 85 | 98 | 11 | {"now": 84, "block.timestamp": 14} |
| block.number | 3 | 8 | 8 | 0 | {"block.number": 8} |
| block.difficulty | 0 | 0 | 0 | 0 | {} |
| block.coinbase | 0 | 0 | 0 | 0 | {} |
| block.gaslimit | 0 | 0 | 0 | 0 | {} |
| blockhash | 1 | 1 | 1 | 0 | {"blockhash(...)": 1} |
| gasleft | 0 | 0 | 0 | 0 | {} |
| this.balance | 53 | 286 | 287 | 1 | {"address(this).balance": 277, "this.balance": 10} |

#### 重入节点 / reentrancy_author_node

| key | nodes | edges | occurrences | unmapped | spellings |
| --- | ---: | ---: | ---: | ---: | --- |
| msg.sender | 70 | 2814 | 3310 | 111 | {"msg.sender": 3310} |
| msg.value | 36 | 81 | 88 | 6 | {"msg.value": 88} |
| msg.data | 2 | 2 | 2 | 0 | {"msg.data": 2} |
| msg.sig | 0 | 0 | 0 | 0 | {} |
| tx.origin | 2 | 2 | 2 | 0 | {"tx.origin": 2} |
| tx.gasprice | 0 | 0 | 0 | 0 | {} |
| block.timestamp | 33 | 87 | 102 | 9 | {"now": 97, "block.timestamp": 5} |
| block.number | 3 | 9 | 9 | 0 | {"block.number": 9} |
| block.difficulty | 0 | 0 | 0 | 0 | {} |
| block.coinbase | 0 | 0 | 0 | 0 | {} |
| block.gaslimit | 0 | 0 | 0 | 0 | {} |
| blockhash | 1 | 1 | 1 | 0 | {"blockhash(...)": 1} |
| gasleft | 0 | 0 | 0 | 0 | {} |
| this.balance | 40 | 204 | 204 | 0 | {"address(this).balance": 204} |

#### 访问控制节点 / access_control_author_node

| key | nodes | edges | occurrences | unmapped | spellings |
| --- | ---: | ---: | ---: | ---: | --- |
| msg.sender | 56 | 459 | 646 | 106 | {"msg.sender": 646} |
| msg.value | 14 | 33 | 40 | 6 | {"msg.value": 40} |
| msg.data | 4 | 11 | 11 | 0 | {"msg.data": 11} |
| msg.sig | 0 | 0 | 0 | 0 | {} |
| tx.origin | 42 | 1114 | 1114 | 0 | {"tx.origin": 1114} |
| tx.gasprice | 0 | 0 | 0 | 0 | {} |
| block.timestamp | 13 | 41 | 51 | 9 | {"now": 46, "block.timestamp": 5} |
| block.number | 3 | 8 | 8 | 0 | {"block.number": 8} |
| block.difficulty | 0 | 0 | 0 | 0 | {} |
| block.coinbase | 0 | 0 | 0 | 0 | {} |
| block.gaslimit | 0 | 0 | 0 | 0 | {} |
| blockhash | 1 | 1 | 1 | 0 | {"blockhash(...)": 1} |
| gasleft | 0 | 0 | 0 | 0 | {} |
| this.balance | 49 | 281 | 281 | 0 | {"address(this).balance": 273, "this.balance": 8} |


## 46. 2026-10-25 DFG v2 Prompt 5.0：注意力与 grammar 只读诊断（Codex）

### 46.1 范围、输入与实施选择

从 dfg-v2 分支 3379d2e7c281b7b9cbf389b4c979135510c0ffe9 开始；已执行 git pull --ff-only origin dfg-v2，读取更新后的 §4.1 与 Prompt 5。仅新增 attention_probe.py、grammar_shape_audit.py 及对应两份 tests；三份文档只追加。未修改旧分析器、HGT、tokenizer、图、标签、划分或训练程序。Prompt 5.0 与之后统一入口按要求分开本地提交，不自动推送。

用户已批准两项后续接口调整（call_5b82ed0af4c443a8ad73d74579bde566）：现有各层内部独立解析，故改为任务源码清单只加载/校验一次、各层各调用一次并复用中间图；通用类别验收由不足以执行5/10折的3文件改为20个小型合成身份。真实分析器和划分函数均保持，批准不等于允许修订 L1/L2/L3。

### 46.2 注意力诊断实现与事实

attention_probe 用 forward hook 捕获每层输入/输出，以 frozen HGT 自身参数重算 k/q/v、relation变换、dst softmax、sum、跨关系 mean、a_linear、skip 和 norm；只做 CPU eval/no_grad，无 loss、反传、优化器。每任务一次真实前向，四任务共4次，8个层输出的最大重算误差全部0（门槛1e-5）。1070/1070历史文件对重现1e-6容差内接近。单邻居权重1不作为饱和证据，报告多邻居目标/head分布；另保留同h/value邻居组的合计权重，避免重复邻居稀释单边权重导致误读。

| 任务 | 第一层 REV_ENV_FLOW max>=.99 | READS_STATE | next_line | 历史对 | RSS MiB | 诊断秒数 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 重入合约 | 85.82% | 98.62% | 98.91% | 72 | 2179 | 29.88 |
| 访问控制合约 | 62.04% | 99.29% | 98.23% | 479 | 1911 | 23.53 |
| 重入节点 | 76.48% | 99.76% | 98.26% | 69 | 1841 | 18.79 |
| 访问控制节点 | 54.68% | 99.77% | 96.35% | 450 | 1627 | 8.81 |

第二层三类关系的多邻居 max>=.99 比例均为0%。第一层各类型h的abs_mean约111–1309，abs_max约14522–17001；第二层abs_mean约0.774–0.878、abs_max约5.95–6.06。adapt_ws只执行一次，第二层输入是前层归一化输出，不能声称每层重新投影token ID而持续饱和。

1070对中70对的各canonical消息与残差输入逐位相同；269对最高邻居value相同但只是解释证据，不能都归因为one-hot；其余731对全部在第二层，真实输出差均非零，仅为1.192e-7–9.537e-7的容差内接近。这731对完整canonical消息差最大4.029e-6，自身上一层输入差最大2.384e-7。未保存逐pair的skip前后/pre-norm张量，不把所有差异归因某单一步骤。重算完整输出吻合，未发现新关系未接入或模型计算错误。

模板中的“全部1070对由one-hot解释”及“G0同样存在”不能直接当作实测结论：本次测的是G3R中的ENV、READS_STATE及原next_line；G0使用同类原始token ID和计算机制，但未额外执行G0诊断。保留为可能机制，不更改特征或归一化，不声称F1收益。

### 46.3 grammar 普查与审查修正

按L3输入收据/图bundle/源码SHA，扫描四任务384个文件实例、256个唯一source path+SHA。直接后缀槽为binary/unary的次数依次363/296/218/164；被吞push/pop成员调用全部0，表达式位置user_defined_type全部0，解析失败0。真实类型/继承位置单独排除，不把解析成功称作Solidity编译通过。没有触发模板要求的分析器修订门槛。

独立复核后，仅修正新审计器两项健壮性：环境前缀允许点号周围空白；直接核验metadata引用的版本CSV/源码资产，避免版本回退吞掉输入漂移。旧分析器不变，原诊断保留，新结果写grammar_shape_audit_r1。详细逐文件证据、候选和SHA均在prompt5_v1，不按名字猜测源码。

### 46.4 验证与产物

最终测试数量与保护文件核验见本节末尾执行补记。警告仅已有DGL distutils、NetworkX gpickle弃用；未安装依赖或执行solc。attention_probe_tests保存17项定向测试及源码seal；attention_probe/保存4任务完整JSON、pair_summary.csv、summary/seal；grammar_shape_audit_r1为最终扫描。前一版grammar_shape_audit及phase0_v2_tests记录保留，不覆盖。

实际命令（mando环境，§4.1环境变量）：
~~~bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
python -B -m scripts.DFG.dfg_v2.grammar_shape_audit --output scripts/DFG/experiments/artifacts/dfg_v2/prompt5_v1/grammar_shape_audit_r1
python -B -m scripts.DFG.dfg_v2.attention_probe --bundle <l3_build的任务目录> --static-review scripts/DFG/experiments/artifacts/dfg_v2/prompt4_v1/zero_pair_static_review --output <该任务的新诊断目录>
~~~

已有输出目录不得覆盖。以上真实诊断已完成，不是要求重复执行。下一步仅组合已有层与输入/图存储，不训练。实施、复核与记录AI：Codex。


Final verification: v2 597 passed (8 existing warnings), legacy DDG/graph_utils 223 passed (29 existing warnings); 820 passed, 0 failed/skipped. Grammar targeted 42 passed, attention targeted 17 passed. Logs: prompt5_v1/phase0_final_v2.log and phase0_final_legacy.log. All 11114 protected tracked file SHAs and all three original document prefixes verified unchanged. Grammar r1 task JSON SHAs equal the prior scan; only audit input guards improved.


## 47. 2026-10-25 DFG v2 Prompt 5 第1–5部分：统一入口与封存图存储（Codex）

### 47.1 基线、范围与文件

第0部分先独立提交d6c7007，随后才开始本部分。新增pipeline.py、tasks.py、inputs.py、store.py、cli.py、EXTENDING.md、tests/test_pipeline.py、tests/test_tasks.py、tests/task_fixtures.py、tests/test_cli.py，均位于scripts/DFG/dfg_v2/。原分析器、原模型、训练代码、tokenizer、标签、旧实验产物均不修改；三份主文档只追加。这里只构图和验收，不启动Prompt6–8或新实验。

### 47.2 决策、接口实际差异与理由

1. 用户批准的“加载一次”指输入源码文本每任务加载一次、每个augment仅调用一次、F2接F1/F3接F2；现有L1/L2/L3内部仍各自解析。没有伪称跨层共享单次AST，也没有为缓存去修改冻结分析器。
2. 通用类别验收按用户批准使用20个合成文件身份（10 clean/10 buggy；节点任务仅10 buggy），完整经过注册、原5/10折、构图、两粒度G3R小图前向。真实源码和冻结折不为测试而改动。
3. 原任务manifest不内嵌后来核验的版本元数据，因此注册表额外固定source_metadata_manifest及SHA；这是保留现有SupportedSourceView输入所需的实际接口补全，不猜编译器版本。
4. make_folds严格重建并逐字段核验已冻结nested文档，不能把新inputs SHA替代原prepared SHA，也不能误取旧paper_kfold路径。新类别第一次生成折的bootstrap调用原protocol.make_fold_document并拒绝覆盖，然后注册SHA；EXTENDING明确此顺序，未假称本轮已有run plan训练入口。
5. --graph-keys只保存显式请求的层与F0，所需前置层仍只计算一次但不额外保存；默认四任务F1/F2/F3对应20次CPU模型构造。F0没有新hcg文件，直接原路径和SHA。G3与G3R共用F3文件，REV只由原v2 adapter在模型输入时生成。
6. store额外单文件封装便于CLI复用。verify重新检查图和schema而不创建HGT模型，不比较当前源码runtime是否等于构建时runtime。构建开始与结束仍要求同一runtime。RSS注明为截至任务结束的进程累计高水位，不能写成各任务独立进程峰值。

### 47.3 核心实现与不变量

pipeline.build/iter_build只组合已有augment。图键由PROFILES正向集合推导，未来G1/G2无须加第二份映射；非法关系组合、未知关系名、非连续层、输入已有v2/REV、原图跨文件连接会拒绝。每层验证原节点ID/顺序/全部属性、原边key/属性/顺序和graph属性不变；所有新增边无自环/重复/跨文件，且证据端点、关系、投影状态和引用全集一致。F3去除env节点后与F2完整指纹相同。缺源码清单项是显式fallback，不删除原图；已登记源码消失或SHA改变则报错，不将输入漂移当fallback。

输入manifest绑定原HCG、源码逐文件path/SHA/metadata、graph labels、原nested折、原prepared身份及完整feature和tokenizer资产。版本metadata引用的原源码和CSV双SHA、唯一行、准确版本字符串也核验；不会让StateBinder吞掉错误后静默降级。构图分析器不读取标签/预测/token；输入与结果校验会检查标签和特征不变，这是验收用途。

store绑定manifest/seal、逐层图SHA/full fingerprint/computation fingerprint、audit SHA、正向关系、剖面方向、canonical schema与参数量、实际构建参数和runtime。G0使用已准备作者拓扑/作者标签、带本地冻结512维token IDs的原HCG；不把这些向量称作作者发布的token特征。默认真实模型检查仅CPU构造+validate_registration，无forward/loss/backward/optimizer。

### 47.4 测试、失败记录与修正

新增定向：pipeline43、tasks31、CLI/store28，全部通过。包括未来剖面映射、缺源码保留、证据损坏拒绝、构图确定性、真实四份nested逐字段一致、20身份完整链、源/CSV/标签/特征/schema/图/seal篡改拒绝、只新增无关py仍可verify、构图中runtime变化拒绝。CLI测试对classifier.forward设陷阱，默认20次模型构造仍通过；verify额外HGT构造0。

CLI首次26 passed/2 failed原因是测试格式假设：seal JSON末尾空白不改变其任何绑定语义，改为篡改store_sha256；argparse帮助自动折行，改为规范空白后核验原短语。没有放宽图、证据或schema关键断言。原失败日志保留于prompt5_v1/cli_tests/first.log。

最终全v2 699 passed、旧DDG+graph_utils 223 passed，共922 passed，0 failed/0 skipped；分别8/29条既有DGL distutils/NetworkX gpickle弃用warning。日志/XML在prompt5_v1/phase1_final_v2.*及phase1_final_legacy.*。未升级依赖、未执行solc；合成测试不宣称完成Solidity编译验证。

### 47.5 真实构图验收

四任务源码清单共384个实例（142/71/114/57），无缺源码；inputs与store分别独立seal。F0四项均为原路径与原文件SHA直引，未新建F0的hcg文件。默认构建得到12张新图+4个F0引用，共16项，记录20个CPU模型schema；无真实图前向、loss或训练。构图开始/结束runtime一致。独立读取12张新图的两种指纹均与历史P2/P3/P4参照一致，4/4 F3去辅助节点后精确等于F2；原节点、原边与各前层属性逐项保持。历史bundle/receipt/图SHA也重新核验，原产物没有覆盖。

实际每任务耗时包含加载、分析、序列化和schema构造；RSS为同一进程截至任务结束的累计高水位，不是各任务独立峰值：

| 任务 | 总秒数 | 进程累计峰值 MiB |
| --- | ---: | ---: |
| reentrancy_contract | 280.51 | 2293.73 |
| reentrancy_node | 175.84 | 2293.73 |
| access_control_contract | 200.96 | 2293.73 |
| access_control_node | 99.88 | 2293.73 |

验收绑定与产物：

- `inputs/manifest.json`: `a5d7f7a080a617dcda1ffc56804e581fa5b6ce2850c8d82f62ee47be75d23edf`
- `inputs/manifest.seal.json`: `81d36660f044ebc71921aaf98f165104a880bb2e3eced14354f2b4afe4d5c786`
- `graphs_v1/store.json`: `43e45227f7ccd9ebcbb034cb9e64b2cf430acf2c81dfb458b6ceadc344c67d5b`
- `graphs_v1/store.seal.json`: `ca6c7ea13cc7304a2de863c14ed9e6fbbac31ec554350894d61a5839197d46fb`
- `prompt5_v1/independent_graph_comparison.json`: `a5ed87cfd41d72cab51a05d55cf8f395e904aae9cdc636ceba980305e0145513`

完整build_summary.csv（与封存文件同内容，cumulative_seconds为该任务从开始到该层的累计耗时；new_canonical为对应剖面的最大新增数，方向区别见new_canonical_by_profile）：

~~~csv
task_id,graph_key,profiles,nodes,edges,DATA_DEF_USE,WRITES_STATE,READS_STATE,ENV_FLOW,env_nodes,new_canonical,new_canonical_by_profile,L1_functions,L1_supported,L1_support_fraction,state_declarations,anchored_state_declarations,state_anchor_fraction,cumulative_seconds
reentrancy_contract,F0,G0,18312,19267,0,0,0,0,0,0,"{""G0"": 0}",0,0,,0,0,,44.49224733401206
reentrancy_contract,F1,G1R,18312,24926,5659,0,0,0,0,42,"{""G1R"": 42}",3404,3128,0.918918918918919,0,0,,110.59969158700551
reentrancy_contract,F2,G2R,18312,32348,5659,3108,4314,0,0,58,"{""G2R"": 58}",3404,3128,0.918918918918919,2369,2369,1.0,177.51898770302068
reentrancy_contract,F3,"G3R,G3",18610,36205,5659,3108,4314,3857,298,68,"{""G3"": 34, ""G3R"": 68}",3404,3128,0.918918918918919,2369,2369,1.0,278.6237832000188
reentrancy_node,F0,G0,12036,11710,0,0,0,0,0,0,"{""G0"": 0}",0,0,,0,0,,24.43905459198868
reentrancy_node,F1,G1R,12036,15129,3419,0,0,0,0,42,"{""G1R"": 42}",2045,1960,0.9584352078239609,0,0,,65.26113055300084
reentrancy_node,F2,G2R,12036,20453,3419,2254,3070,0,0,58,"{""G2R"": 58}",2045,1960,0.9584352078239609,1788,1788,1.0,109.0333901779959
reentrancy_node,F3,"G3R,G3",12223,23653,3419,2254,3070,3200,187,66,"{""G3"": 33, ""G3R"": 66}",2045,1960,0.9584352078239609,1788,1788,1.0,174.89089208998485
access_control_contract,F0,G0,13432,15538,0,0,0,0,0,0,"{""G0"": 0}",0,0,,0,0,,30.342772722011432
access_control_contract,F1,G1R,13432,21251,5713,0,0,0,0,44,"{""G1R"": 44}",3148,2791,0.886594663278272,0,0,,79.46025053001358
access_control_contract,F2,G2R,13432,25068,5713,1609,2208,0,0,62,"{""G2R"": 62}",3148,2791,0.886594663278272,922,922,1.0,127.71584202800295
access_control_contract,F3,"G3R,G3",13693,27604,5713,1609,2208,2536,261,72,"{""G3"": 36, ""G3R"": 72}",3148,2791,0.886594663278272,922,922,1.0,199.33407922001788
access_control_node,F0,G0,7710,8840,0,0,0,0,0,0,"{""G0"": 0}",0,0,,0,0,,14.905203856003936
access_control_node,F1,G1R,7710,12729,3889,0,0,0,0,44,"{""G1R"": 44}",1958,1856,0.947906026557712,0,0,,38.528895382012706
access_control_node,F2,G2R,7710,14587,3889,767,1091,0,0,62,"{""G2R"": 62}",1958,1856,0.947906026557712,403,403,1.0,62.25203139000223
access_control_node,F3,"G3R,G3",7892,16535,3889,767,1091,1948,182,72,"{""G3"": 36, ""G3R"": 72}",1958,1856,0.947906026557712,403,403,1.0,99.24081490701064
~~~

11114个开始前受保护文件SHA和三份历史文档前缀均保持。新代码摘要见phase1_code_inventory.json；独立验收见independent_graph_comparison.json。具体输入/构图/verify命令日志在prompt5_v1/，完整schema与参数量在graphs_v1/store.json。

### 47.6 实际命令与后续使用

在mando环境、工作树根目录、§4.1环境变量下执行：
~~~bash
python -B -c "from scripts.DFG.dfg_v2.inputs import build_manifest; build_manifest('scripts/DFG/experiments/artifacts/dfg_v2/inputs')"
python -B -u -m scripts.DFG.dfg_v2.cli build \
  --manifest scripts/DFG/experiments/artifacts/dfg_v2/inputs/manifest.json \
  --tasks reentrancy_contract,reentrancy_node,access_control_contract,access_control_node \
  --graph-keys F1,F2,F3 \
  --output scripts/DFG/experiments/artifacts/dfg_v2/graphs_v1
python -B -m scripts.DFG.dfg_v2.cli verify \
  --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v1/store.json
~~~

输入与图存储已生成，不应对已有目录重复build；程序会拒绝覆盖。后续步骤使用新的inputs/manifest与graphs_v1/store，不再把历史l1_build/l2_build_r1/l3_build当作运行入口；它们作为本次等价验收参照原样保留。

### 47.7 限制与停止位置

本轮证明的是统一入口不改变既有构图结果，不等于完整Solidity数据流分析或预测精度改善。L1/L2/L3已有支持范围、精确投影缺口与回退保持；注意力诊断限制见第46节，不因第一层集中而修改token ID或归一化。未运行正式训练、GPU显存预检、新seed、其他五类或下一Prompt。按要求第二次本地提交，未自动push。实施、交叉审查与记录AI：Codex。


Final acceptance: cli build exited 0; independent cli verify exited 0 (16 graph entries, 20 recorded schemas, 0 verification HGT constructions/forwards). Actual runtime SHA map still matches build-time; original 11114 protected files and historical document prefixes verified unchanged. Proof: prompt5_v1/final_acceptance.json.


## 48. 2026-10-25 DFG v2 Prompt 6：独立 Oracle 与正确性验证（Codex）

### 48.1 任务边界、版本与提交顺序

实施工作树：/home/zhao/SmartContract/ge-sc-llm-ddg-v11，分支dfg-v2。开始HEAD为f5e1260a3b017640f0795c49bc4cc98e0c15881d（Refine Prompt 6 after Prompt 5 review）；按更新后的PROMPTS第4.1和Prompt 6执行，git pull --ff-only origin dfg-v2返回已是最新。本轮没有checkout/reset、迁移旧实验或改动用户原有修改。

严格执行“先独立期望、后运行比较、最后文档”的三次提交：
1. aded5023a0adb759cb458b2e238ccdc480be1d35，Prompt 6.1 oracle expectations，仅20个.sol及20个.expected.json。
2. f80073f34d6747a9e94fa67c0a1fefa93e231bc9，Prompt 6.2 sealed correctness checks and manual review tools，仅验证工具/测试/SEAL/分类。
3. 文档提交：HANDOVER、training_changes、本PROGRESS及PROMPT6_REPORT，本节记录对应实施。

手写期望阶段不运行分析器、不从结果倒推期望。SEAL绑定第1次提交及各文件SHA，比较器核验工作树内容和Git blob一致。看到不一致后没有修改原.sol/.expected.json，也没有重写seal以制造通过。所有源码样例都明确标记未执行编译验证；本轮使用解析器与图验证，不能称已通过Solidity编译。

真实图只读graphs_v1/store.json并先调用verify_store；不再读取历史分层目录作为运行入口。原L1/L2/L3、pipeline、HGT、tokenizer、作者图/标签、原折和训练逻辑没有修改。

### 48.2 用户批准的选择与未擅自扩展的范围

发现模板tuple“x只到a”与当前语句级HCG粒度不一致：整个(a,b)=(x,y)是同一模型节点，语句间关系不能证明节点内部的逐元素值流。已明确询问，用户答复“同意按语句粒度验证并记录限制（推荐）”。

采用：验证x/y定义→tuple语句、tuple语句→a/b后续使用，检查声明身份、KILL与禁止边；不增加表达式/变量节点、不调整分析器。限制：该Oracle不能验证tuple内部逐元素来源，不把语句关系结果解释成表达式级证明。

其余模板语义保持：L1字段写是基变量弱定义；L2通过状态声明中转且流不敏感，读先于写也可能形成声明连接。相关期望显式带approximation并单独计数，不能冒充精确到达定义。

可选Slither存在证据限制：冻结L1 audit只保存已投影定义—使用端点，不能恢复所有未参与关系的局部def/use出现。工具明确标记L1对照为partial，而非完整事件级召回。本轮不为可选外部验证修改冻结分析器；要补全必须另行确定新审计接口。L2使用现有原始字节出现位置。实际没有可用编译器，外部对照未执行，未用partial结果宣称通过。

### 48.3 新增文件与核心逻辑

| 新增文件（均在scripts/DFG/dfg_v2/） | 用途与限制 |
| --- | --- |
| oracle/*.sol、*.expected.json（各20个） | 独立手写赋值/分支/循环/终止/tuple/modifier、状态与环境量用例 |
| oracle/SEAL.json | 绑定原始期望提交与文件SHA；核对成对文件及18–20例范围 |
| oracle/CLASSIFICATIONS.json | 最终报告SHA、逐项issue ID、类别、理由及语言/代码证据 |
| oracle_check.py | 生成合成HCG、调用冻结pipeline，比较关系事实/图边、禁止项、计数及属性 |
| validate_slither.py | 离线能力检查、精确版本和可信编译器门禁、可选对照及跳过报告 |
| review_sheet.py | 只读F3图，固定随机抽样，原源码位置/evidence导出和封存 |
| score_review.py | 只允许verdict/note修改，统计正确比例与Wilson95%区间 |
| tests/test_oracle_check.py | 删除/多加/禁止边、重复文本、封存、属性、错误完整性等回归 |
| tests/test_validate_slither.py | 无工具/无版本跳过、API/位置/输入保护等回归 |
| tests/test_review_sheet.py | 确定性、来源、空表、篡改拒绝与统计回归 |
| PROMPT6_REPORT.md | 本轮结果、限制、后续6b输入及人工填写入口 |

Oracle合成HCG复用与test_l1相同的原generate_cfg_from_source路径，token_encoder固定float32[512]；额外测试0与17000常量编码不会改变边。投影采用ProjectionView/Projector身份与raw源码，规范化完整语句文本；不按最近行猜测。重复规范化端点文本拒绝比较，env使用ENV:键。

关系事实按(relation,src,dst,var)比较，图边按(relation,src,dst)另报；还校验env计数、unmapped、spellings/via_alias等已指定属性。原节点、边key/属性及labels保持。执行错误单列、metrics_complete=false，不能把异常转换为空图“通过”或静默从分母删除。新增关系的REV仍属于已有adapter职责，本轮未调整方向策略。

复核器要求分类文件精确对应所有差异并绑定报告SHA；期望错误必须附语言依据，同时保存HCG投影代码依据。存在差异时CLI仍以非零结束，不能把“已分类”伪装成原始Oracle全通过。


### 48.4 Oracle实际结果、逐项归因与6b输入

最终输出：artifacts/dfg_v2/prompt6_v1/oracle_run_v2/summary.json。20例全部执行；17例完全匹配，3例有差异；85条期望关系事实，32条禁止项，禁止边违反数0。24个期望条目明确标记设计近似。

| 关系 | TP | FP | FN | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| DATA_DEF_USE | 47 | 4 | 3 | 92.16% | 94.00% |
| WRITES_STATE | 8 | 0 | 0 | 100% | 100% |
| READS_STATE | 15 | 0 | 0 | 100% | 100% |
| ENV_FLOW | 12 | 0 | 0 | 100% | 100% |

本批关系事实与图边级计数相同。这是对原始封存期望的原始比较，包含期望错误，不能用来宣称真实全语料准确率/召回率。8项差异分别如下，分类均已封存：

**04_for_update：6项expectation_error。** 手写期望认为i++没有独立HCG节点，把更新定义投到整个for。实际旧CFG_solidity.py在621–627、654–656创建并连接update_node_id；此例原始区间135:138对应节点32。实际7条关系反映更新的读/写、循环条件和退出使用。Solidity规定for更新发生于循环体之后，但模型节点粒度要由已有生成器判断。这里是期望中的投影假设错误，不能归咎于L1。保留原期望及SHA，通过分类说明，未调整代码或期望以强行通过。语言依据：[Solidity 0.5.17 control structures](https://docs.soliditylang.org/en/v0.5.17/control-structures.html#control-structures)。

**18_environment_synonyms：1项expectation_error。** 可选spellings属性期望写gasleft，而源码拼写是gasleft()；实际msg.gas与gasleft()都存在，合并为一个gasleft环境键。此项由新增属性断言检出，不能仅因ENV_FLOW边端点相同就认为两种语法都已覆盖。依据：[Solidity 0.4.26 block and transaction properties](https://docs.soliditylang.org/en/v0.4.26/units-and-global-variables.html#block-and-transaction-properties)。本轮未修改原封存期望。

**16_call_option_fields：1项implementation_error，属于覆盖缺口。** 例子先定义uint x = 1，再执行target.call{value: x}("")。L1的AccessExtractor.reads不支持此AST中的struct_expression，v2重试也未处理，最终函数级保守回退，漏掉x定义→调用的真实读取。定位scripts/DFG/access_extractor.py::AccessExtractor.reads（29–66）及scripts/DFG/dfg_v2/l1_access.py::V2AccessExtractor.reads（43–52）。该函数支持数0/1、partial_facts_published=false；原函数/HCG保留，没有基于不完整CFG发布部分DDG。L2正常读取target，不把value/gas/salt字段标签误当变量。调用选项中的value是表达式，x应被读取，参见[Solidity 0.6.12 external function calls](https://docs.soliditylang.org/en/v0.6.12/control-structures.html#external-function-calls)。

Prompt 6b应先针对该缺口补测试并修复，再用cli build输出新的graphs_v2、重跑Oracle和验收。不能修改graphs_v1、原SEAL或本轮报告。当前没有测量它在真实语料的恢复量，也没有依据称其造成历史F1停滞。本轮按验证限定未实现修复。

### 48.5 比较工具自身的复核与报告版本

初版oracle_run_v1检查边、禁止项和计数，18/20例匹配、7项差异。复核发现还需对期望指定的spellings/via_alias做断言，否则不同语法映射到同一边时可能掩盖漏识别。补充这些属性检查后，生成独立oracle_run_v2，变为17/20例、8项差异；v1未覆盖，原期望未改。

同时补齐：执行错误不能静默减少评分样本；源码/期望必须一一配对且数量合法；语句歧义拒绝；分类绑定最终报告。对验证程序自身的改进不改变被测L1/L2/L3。独立复核确认40个Oracle资产SHA未变，8个issue与CLASSIFICATIONS一一对应，最终报告摘要匹配，唯一实现缺陷描述准确。

### 48.6 Slither实际执行情况及限制

仅检查现有离线环境：slither-analyzer 0.8.0、crytic_compile 0.2.4可用；solc-select与获准的本地编译器资产不可用。没有下载、安装或运行新的solc。源码清单缺精确版本时不猜测pragma范围，也不借系统默认版本。

| 任务 | 文件数 | 有精确版本但无编译器 | 缺精确版本 | 比较数 |
| --- | ---: | ---: | ---: | ---: |
| reentrancy_contract | 142 | 27 | 115 | 0 |
| access_control_contract | 114 | 16 | 98 | 0 |

所有256个文件明确记录跳过；compilation_executed=false，编译失败0（因为根本未编译），Precision/Recall为null而非100%。结果/封存：prompt6_v1/slither/report.json、report.seal.json。不能把“工具具备可选入口”说成“已完成外部验证”。

未来启用时必须有准确metadata版本、可信编译器清单和现有授权。Slither API/源码映射缺失或无可比较CFG时不允许返回空集合成功；modifier内联、别名等差异独立列出。L2现有v2侧使用出现位置起始原始行，Slither侧来自CFG source mapping，粒度仍需解释；L1仅已投影端点partial，不能报告完整事件级覆盖率。

### 48.7 人工抽查表、原始位置与防篡改

真实F3图来自已verify的graphs_v1。seed=0，按稳定文件顺序R/AC各抽15个文件、每文件每关系最多5边，最终512行：R 254，AC 258；DATA_DEF_USE 132、WRITES_STATE 122、READS_STATE 129、ENV_FLOW 129。

交付目录scripts/DFG/experiments/artifacts/dfg_v2/review_v1/：
- review_sheet.csv：用户填写表，UTF-8 BOM。
- review_sheet.blank.csv：不可修改的空表参照。
- review_sheet.provenance.json：source SHA、原节点/边key、证据索引、原源码字节位置。
- review_sheet.seal.json：空表SHA与抽样参数。

CSV SHA：f274e5c0bcbbd0719a2622d71e662c2e52da57b9ae39ccda8c80d6301e438a62。
seal SHA：ff3bd40d23a03b52a9debacd2c3bee6d5b4d4ca3937b204fd86bdba73ae3a99d。

行号来自raw源码和字节证据，不使用预处理后的HCG行号；ENV源节点没有源码行则留空。L1证据标为statement_anchors，不能伪造标识符出现位置。grammar_recovered区分occurrence_confirmed、function_route_recorded、not_recorded，最后一类不等于已证明没有恢复。

只允许用户填写verdict（correct/wrong/unsure）和note。AI未填写任何判断；512行两列均为空。评分前核验封存参照、不可修改列、行数/顺序/唯一ID，拒绝篡改、删除/追加/重复行。每关系正确比例为correct/(correct+wrong)，报告Wilson95%区间；unsure与空白单列，不算分母。空表统计返回null，未将空白视为正确。人工审阅尚未完成。


### 48.8 实际测试、不变量、命令与编码处理

沿用mando、Python3.7.12与共享上下文环境，未升级依赖。Oracle定向19 passed，Slither定向19 passed，review定向28 passed，各4条已有warning。最终整套v2为765 passed（8 warning，约62.97秒），旧DDG＋graph_utils为223 passed（29 warning，约3.68秒），共988 passed、0 failed、0 skipped。warning为既有DGL distutils/NetworkX gpickle弃用提示。不要把测试框架通过与“被测Oracle完全匹配”混同；测试包含对正确检出不一致的断言。

本轮11128个受保护文件SHA未变；HANDOVER/training_changes/PROGRESS的任务前字节前缀保持。graphs_v1/store.json SHA仍为43e45227f7ccd9ebcbb034cb9e64b2cf430acf2c81dfb458b6ceadc344c67d5b。final_acceptance.json记录文件、空表、图store和测试结果；既有图、标签、token、折、checkpoint均未修改。

实际命令（工作树根目录；新输出目录已存在，不能直接覆盖重跑）：
~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2

python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests/test_oracle_check.py
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests/test_validate_slither.py
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests/test_review_sheet.py
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py

python -B -m scripts.DFG.dfg_v2.oracle_check \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt6_v1/oracle_run_v2
python -B -m scripts.DFG.dfg_v2.validate_slither \
  --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v1/store.json \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt6_v1/slither
python -B -m scripts.DFG.dfg_v2.review_sheet \
  --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v1/store.json \
  --output scripts/DFG/experiments/artifacts/dfg_v2/review_v1

# 用户填写后可执行；不会修改抽查表
python -B -m scripts.DFG.dfg_v2.score_review \
  --csv scripts/DFG/experiments/artifacts/dfg_v2/review_v1/review_sheet.csv \
  --seal scripts/DFG/experiments/artifacts/dfg_v2/review_v1/review_sheet.seal.json
~~~

Oracle存在差异的退出码1是正确检出结果；分类不将其改成全通过。所有构建/报告输出拒绝覆盖既有目录，复验应指定新目录并按新报告摘要记录分类。

文档初次写入时Windows PowerShell管道把本轮中文转为字面问号；提交前发现并修复。修复仅重写本轮尚未提交的新增段落，依据before.json验证三份历史前缀SHA，使用ASCII管道承载Unicode转义、UTF-8写入，未猜测或更改历史正文。新报告同样修复。此问题未影响ASCII代码、JSON证据或测试结果。

### 48.9 验收结论、未执行项与下一步

满足本Prompt“Oracle全部通过或逐项归类、Slither有结果或明确跳过、空表和seal交付”的验证限定；不能据此宣布完整Solidity DFG正确、全图无错或模型性能提升。剩余项：
1. Prompt 6b修复call选项引起的L1函数级回退，并新建graphs_v2复验；本轮只登记1项实现覆盖缺口。
2. 人工表尚未填写；无正确率结论。
3. 没有可用可信solc，未执行Oracle/真实源码编译和Slither实质对照；L1外部事件对照仍partial。
4. tuple内部逐元素流未验证，L1/L2既有近似/不支持范围没有扩大。
5. 未运行Prompt 7/8、真实模型训练、GPU预检、新seed或其余五类实验。

本轮三次本地提交完成后停止，按共享上下文不自动push。独立复核与实施记录AI：Codex。


## 49. 2026-10-25 DFG v2 Prompt 6b：调用选项读取修复与图存储复验（Codex）

### 49.1 任务边界、提交与历史保护

工作树ge-sc-llm-ddg-v11，分支dfg-v2；按共享上下文及Prompt 6b执行。6c另报。修复提交为 f270ed68d218160be56f8bafba19e070737dab5d。审计实现提交c09bbbc；本节文档提交以Git历史为准，不在正文自引用未来提交SHA。

冻结代码、模型、特征、标签、折与原训练器不变；旧标量成功结果继续复用。graphs_v1、原Oracle期望/SEAL/分类、review_v1和历史产物保留；未训练。

### 49.2 根因、最小实现与用户批准的new_expression补充

Oracle16的target.call{value: x}("")被解析为struct_expression；旧/v2读取器均不支持，函数回退并漏掉x依赖。

实际修改位于dfg_v2/l1_access.py::ExtendedAccessExtractor.reads。对struct_expression读取type字段代表的调用基表达式，再递归读取各struct_field_assignment的value字段。name仅是选项标签，不因存在同名value、gas或salt局部变量就把标签当作使用。未知子表达式、嵌套副作用继续沿既有规则回退，不产生跨函数摘要。

模板同时要求new C{value: v}(...)。实测只补struct_expression仍会在new_expression失败；已先说明并获得用户批准做最小补齐：确认name字段为type_name时，该类型名本身不产生变量读取；构造参数和选项值由外层call/options提取。不新增节点，不扩展完整类型系统，不改变编译版本，不把C误当同名局部变量。未知new-expression形状继续回退。

### 49.3 修复前后证据及Oracle复验

保留失败日志，不删除测试或修改原Oracle期望：
- 调用选项定向回归：修复前9项失败；补struct_expression后9项通过。
- 获准补new_expression后：未实现该分支时7项失败、原9项通过；补齐后16项全部通过。
- Oracle重跑结果为18/20例匹配；16_call_option_fields通过。剩余04_for_update与18_environment_synonyms对应7项既有expectation_error。
- 新建并验证CLASSIFICATIONS_v2.json，记录16为fixed，绑定上述修复提交；原CLASSIFICATIONS、期望文件及SEAL保持不变。
- 6b与6c共同最终回归：v2共886 passed，旧DDG＋graph_utils共223 passed，合计1109 passed。最终日志为prompt6c_v1/v2_final.log与legacy_final.log，8/29条既有DGL/NetworkX弃用warning；0失败/跳过，约59.02/3.77秒。

18/20不是原始期望全通过；解析器和图断言也不代替编译验证。

### 49.4 逐图审计与锚点增强

store_diff先验证旧新store及输入身份，逐F0–F3保留节点ID/顺序/属性、图属性及旧边key/顺序；消失边为0。新增仅限恢复函数的DATA_DEF_USE，附函数、回退原因、源码SHA/区间、语句和事实。

L2/L3边、属性及语义审计逐项相同。其invariants含上游L1边数等派生值，仅排除该派生容器的直接相等要求；边、出现位置、证据和canonical统计不放宽。

锚点独立复核：旧node_id＋Span完整条目按多重集保留，允许既有共享node_id；新增仅限恢复函数合法原始字节范围。补测未抽样锚点篡改、删除、越界新增及共享ID。

### 49.5 用户批准的两项审计规则调整

**调整一：只允许全局证据引用编号重排。** 实际新增事实插入全局evidence数组后，会改变旧边ddg_fact_indices，但原事实可以完全不变。首次严格diff在重入合约F1的10380→10381、key=1处失败：buggy_44.sol的success依赖由索引3849变为3869，完整解析事实相同。未静默放宽；经用户明确同意后，仅对DATA_DEF_USE使用证据身份核验。

旧新索引必须是唯一、有效、非布尔的整数引用；解引用后的事实同序、同重数、全部字段完全相同，端点及self_fact也须正确。逐边记录old→new映射、两侧属性摘要和事实摘要。其余属性、节点、标签、边key严格不变。人工表对应的evidence_indices采用同一受限规则；不能把原始属性字节相同与语义证据相同混为一谈。错误引用、重复、越界、丢失、事实改动仍拒绝。

新增两个正向回归在旧规则下均失败，见reference_identity_before_v2.log；实现后定向77项通过，见reference_identity_after.log。原失败日志和目录保留。

**调整二：单列仍回退函数的原因推进。** 补new_expression后，spank_chain_payment.sol字节4070、5410、6033处的3个函数仍回退；后续限制分别为嵌套写入、assembly、嵌套写入。重入合约和节点两任务均出现这3例。旧新事实均为空、计数0，partial_facts_published=false；仅最后回退原因及对应诊断变化。

r1严格整体记录相等检查因此失败。再次先说明并获得用户批准：仅两侧status均fallback、事实列表为空/计数0且不发布部分结果时，允许reason及唯一对应v2_function_fallback.reason变化，逐文件逐函数记录reason_changes。身份、路由、old_reason、其他元数据、诊断结构、锚点与已支持函数规则不变。

新正例先在旧规则失败，见fallback_reason_before.log；实现后完整定向90项通过，见fallback_reason_after.log。真实源码SHA、函数源码和旧新诊断保存在fallback_reason_examples_r2.json。没有把这3个仍失败函数算作恢复。

### 49.6 构图失败、独立重建与真实恢复量

首次graphs_v2构图末尾源码摘要检查失败：运行期间临时候选以.py扩展名进入scripts/DFG树，而既有_runtime()递归扫描全部.py。该次未完成可接受封存，目录和日志保留。候选改为staging_fix/*.py.txt，正式源码固定后另建graphs_v2_r1；不修改扫描器、不篡改旧seal、不覆盖失败批次。

graphs_v2_r1的cli verify已通过；四任务12张F1/F2/F3增强图的直接compare_graphs预检全部通过，F0保留输入引用。详细记录为preflight_all_graphs_r2.json：

| 任务 | 恢复函数 | 每张增强图新增DATA_DEF_USE | 引用换号旧边 | 仍回退原因变化 |
| --- | ---: | ---: | ---: | ---: |
| reentrancy_contract | 7 | 51 | 2709 | 3 |
| reentrancy_node | 4 | 50 | 1294 | 3 |
| access_control_contract | 6 | 60 | 2231 | 0 |
| access_control_node | 3 | 34 | 1147 | 0 |

每任务F1/F2/F3计数相同、消失边0；节点、非引用属性、旧事实、锚点及L2/L3通过。累计图不可重复计数，合约/节点也含重叠源码。

真实恢复函数的旧最终回退原因均为Unsupported expression: new_expression。本轮真实恢复量主要来自获准补齐的new_expression路径，不能把这些数字全部归因于现代call选项；Oracle则独立证明call选项缺口已经修复。

后续Prompt 7/8的输入应在完整验收通过后登记为graphs_v2_r1/store.json；首次graphs_v2仅保留失败记录，不作为有效训练入口。

### 49.7 人工表沿用、最终绑定与实际命令

最终store_diff_r2为accepted；512条原表边语义相同，76行仅引用换号；两个合约任务F3新增111条未抽样。--equivalence评分退出0，原表仍512行空白、完成数0，正确比例null，不能宣称人工精确率通过。

新store登记4任务、16图项和20个schema。build退出0，891.38秒，387个运行SHA前后一致；独立cli verify退出0，80.29秒；最终差异267.02秒，等价评分281.39秒。11,172个未授权修改的任务前跟踪文件SHA未变，三份文档历史字节前缀保持。完整证据在prompt6c_v1/final_acceptance.json。

以下SHA均为实际文件摘要：
- `graphs_v1/store.json`: `43e45227f7ccd9ebcbb034cb9e64b2cf430acf2c81dfb458b6ceadc344c67d5b`
- `graphs_v2_r1/store.json`: `ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4`
- `graphs_v2_r1/store.seal.json`: `c12cb77c0e4e311e0ac7410e268c50ab5f82c203c1a69ebbf7075f48a7943bde`
- `prompt6b_v1/store_diff_r2/store_diff.json`: `c2c5bb5bfa20f4fa1c500a44a201756d15c7cf5452d95069deb5866461e16232`
- `prompt6b_v1/store_diff_r2/store_diff.seal.json`: `d04cfffcee583ce9de534add717e140eac2de996bde4dcd006f7dc8d1a4234eb`
- `prompt6b_v1/score_review_equivalent_r2.json`: `6807a8773862c26d5ac0b4113aa68ad0071602099e7a2b4c1127fc6d4fffc183`


~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -B -m scripts.DFG.dfg_v2.cli build --manifest scripts/DFG/experiments/artifacts/dfg_v2/inputs/manifest.json --tasks reentrancy_contract,reentrancy_node,access_control_contract,access_control_node --graph-keys F1,F2,F3 --output scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1
python -B -m scripts.DFG.dfg_v2.cli verify --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json
python -B -m scripts.DFG.dfg_v2.store_diff --old-store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v1/store.json --new-store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json --review-seal scripts/DFG/experiments/artifacts/dfg_v2/review_v1/review_sheet.seal.json --output scripts/DFG/experiments/artifacts/dfg_v2/prompt6b_v1/store_diff_r2
python -B -m scripts.DFG.dfg_v2.score_review --csv scripts/DFG/experiments/artifacts/dfg_v2/review_v1/review_sheet.csv --seal scripts/DFG/experiments/artifacts/dfg_v2/review_v1/review_sheet.seal.json --equivalence scripts/DFG/experiments/artifacts/dfg_v2/prompt6b_v1/store_diff_r2/store_diff.json
~~~

以上是实际执行命令；build/diff输出目录已存在，复验须使用新目录。verify/score为只读可重复执行。Oracle runner没有--store参数：手写用例使用同一当前pipeline，真实图不变量单独核验；绑定见oracle_store_binding.json。

### 49.8 研究结论与停止边界

仅证明特定缺口修复及证据保留，不能宣称完整DFG正确或性能提升。6c另报；未训练，不自动启动Prompt 7/8、多seed或其余五类。实施及复核AI：Codex。



## 50. 2026-10-25 DFG v2 Prompt 6c：完整 IR 读写事件与 Slither 外部对照（Codex）

### 50.1 本轮目标、授权与记录状态

工作树：/home/zhao/SmartContract/ge-sc-llm-ddg-v11，分支 dfg-v2。依据更新后的 PROMPTS 第4.1节及 Prompt 6c，在 Prompt 6b 最小修复与新图验收之后启用真实 R/AC 语料的外部参照。Prompt 6c 不新增图关系、不构图、不改标签、tokenizer、HGT、划分、checkpoint 或训练逻辑。

正式工具与26个编译器准备、接口测试以及256文件的Slither尝试均已完成。239个文件可比较，11个solc编译失败，6个源码映射不完整不可比较。正式运行exit=0、219.89秒，结果封存在prompt6c_v1/slither_full/。实现提交7918427；没有把全部文件称为编译/比较成功。

更新模板原先要求“由用户本人安装，Codex不得自行安装”。本轮用户明确说“Prompt 6c may be need install solc verion, you can install and if needed you can download”，因此已获得下载与安装的任务授权；该指令覆盖模板旧限制。安装仍限定到当前 mando 环境所需工具和本地版本资产，没有全局切换 solc，没有因安装需要升级 Slither 或模型环境。

另经确认，版本选择继续严格保留仓库 auto_version_solc.py 的首个 pragma 匹配和无匹配默认0.4.25规则；将无 pragma 的6个文件明确标记为 fallback_default。没有偷偷改成选择最高版本、多 pragma 交集或编译失败后的第二版本。编译尝试版本不是原作者编译版本证明，也不写回源码元数据。

### 50.2 版本清单与来源分组

先 verify_store，再从输入 manifest 取得源码路径、源码 SHA 与原有 metadata。版本选择顺序为：
1. 已绑定源文件 SHA 的精确 metadata 版本。
2. 没有精确 metadata 时，仅调用仓库 get_solc_version 的只读规则；有正则匹配标 pragma_derived。
3. 没有匹配时沿用 DEFAULT_VERSION=0.4.25，标 fallback_default。

| 任务 | 文件数 | metadata | pragma_derived | fallback_default |
| --- | ---: | ---: | ---: | ---: |
| reentrancy_contract | 142 | 27 | 114 | 1 |
| access_control_contract | 114 | 16 | 93 | 5 |
| 合计 | 256 | 43 | 207 | 6 |

涉及26个不同版本。保存逐文件选择、原始 pragma 匹配列表、选择规则、来源类别、源码 SHA、auto_version_solc.py SHA 及版本清单 seal。不能把先前“213个缺 metadata”直接写为“213个 pragma 推导”；其中6个只是默认值。

例如重入0x966889549fe7b3b950063151f6e2ad7651becdb9.sol先出现^0.4.16，后面还有^0.4.20；旧规则仍选0.4.16。此规则可能导致编译失败，但本轮保留已指定的选择策略，失败原因如实记录，不为提高成功率改选其他版本。

### 50.3 安装、下载来源与二进制核验

mando 中仅新增 solc-select 1.0.4 和 pycryptodome 3.20.0。Slither 0.8.0、crytic-compile 0.2.4、Python3.7及模型依赖保持原版本。package_install_manifest.json 保存包文件、来源、版本和 SHA；environment_before.json、environment_after_install.json 用于核对环境变化。

Solidity 主下载端 binaries.soliditylang.org 返回 HTTP403。采用官方 ethereum/solc-bin 的 GitHub镜像清单与对应二进制；0.4.0、0.4.2、0.4.9使用 solc-select 原有 crytic/solc 旧版本来源。保存两份 list.json 及来源 SHA，不将 crytic 旧版来源误称为 Solidity 官方主站资产。

官方镜像清单 SHA256：b44c1d0e598ed0bcbf4ee49c86c5ae85b63718c1591689b02d12d7a11d45a2ac。
旧版清单 SHA256：a524a402d0657b7073ad967fedc4118f3dd758175124c93f181587e673a1db41。

下载后逐个核对清单 SHA256 和 Keccak256，再赋予可执行权限并运行 --version 核验。trusted_compilers_complete.json 绑定26个版本的绝对路径、SHA、来源和选择清单；compiler_version_checks.json 保存版本输出。没有运行 solc-select use 修改全局默认。

0.5.1曾发生一次下载失败，随后对同一 URL 重试下载并完成哈希校验。这是同一二进制的网络传输重试，不是源码编译失败后换版本，也不是重复实验或模型重训。

### 50.4 正式文件、接口与完整 L1 的准确含义

| 正式文件（scripts/DFG/dfg_v2/下） | 本轮作用 |
| --- | --- |
| l1_occurrences.py（新增） | 只读重建既有成功函数的 IR，导出完整事件读写、声明与函数身份、路由、入口初始化和不可达标记 |
| validate_slither.py（修改） | 版本清单、可信编译器门禁、Slither逐文件运行、完整L1/L2对照、分组统计、映射与异常审计 |
| tests/test_l1_occurrences.py（新增） | 没有DU边的定义、参数位置、同名声明、弱写、不可达、回退无残留等 |
| tests/test_validate_slither6c.py（新增） | 版本/身份/继承上下文/映射不完整/异常链、主入口与旧兼容接口验证 |

Prompt 6的L1候选只来自已投影的定义—使用端点，未用定义、无到达定义的读取、不可投影事件均可能缺失，因此当时不能计算完整出现层召回。此次复用 l1._analyze 确定真实路由：legacy已支持函数继续用原CFGBuilder；仅v2恢复函数用V2CFGBuilder。l1.analyze_file实际并不返回IR，不能假装它已有返回接口。

每个成功函数读取FunctionIR全部blocks/events的reads、writes及weak_writes；未形成DU关系的事件也保留。symbols记录声明字节区间、函数身份及名称，同名变量不能仅按名字混淆。失败函数不导出部分IR；重建成功函数的身份不符视为验证接口错误，不悄悄改成新回退。原始metadata保持原样，pragma/default选出的外部编译器版本绝不传给SupportedSourceView作为新版本证据。

“完整”限定为当前分析器支持函数的未投影IR事件—符号集合。Event本身会对同一语句中同一符号去重，所以x+x通常是一个USE事件项；这里不是逐token出现次数，也不是DATA_DEF_USE边的召回。普通事件使用原始源码语句anchor起始行，entry定义使用声明起始行。不可达事件仍保留并标记；完整出现集合不等同于可达DU边集合。

Slither端只收集实际CFG的local/state read/write集合，不补造参数或命名return的DEF来提高对齐数。v2入口初始化与Slither集合的差异作为entry_initialization筛查类别保留。弱写、别名、modifier、不可达事件等证据可追溯，不改变分析器语义。

主比较保持模板的(原始行,变量名,读/写类型)三元组；另附function/declaration字节身份、同一三元组多身份以及“共同三元组却没有共同声明”的审计。三元组匹配不等于证明声明绑定完全一致。L2继续只读冻结F3审计里的原始出现位置，不重新构建图。

### 50.5 分母、回退与外部参照限制

每个任务分别输出整体L1/L2precision/recall，同时按metadata、pragma_derived、fallback_default分组。L1还按Slither函数字节身份分为supported、fallback、unmapped：成功支持函数与整体参照分开；回退函数候选为空，Slither参考读写量单列；无法可靠匹配函数身份不按同名猜测，放入unmapped。

所有组同时保留原始参考三元组数量及排除上下文数量。只有模板已有alias、modifier_inlining从主错误计数排除，排除数必须可见。inheritance只是分类标签，不减主分母，不能把继承文件整体视为不可比或自动判对。

Slither的同一源码函数可能在多个继承上下文中出现。初始候选曾按源码span保留首个上下文，复核发现它可能让参考集合依赖遍历顺序。已修为收集所有上下文，再对三元组做set union；每条出现保留context_index、contract、declarer和继承标志，重复上下文另计。顺序置换和额外上下文事实不丢的测试已覆盖。

这些指标衡量的是当前v2读写事件相对于Slither集合的一致性，不是漏洞定位性能、完整Solidity语义正确率或图边召回。别名近似、入口语义、语句位置粒度、跨行表达式和声明身份歧义均可产生差异。每任务前20个不一致样例只是按稳定遍历顺序截取，保持requires_review；不得将其直接归为已确认实现缺陷，也不能当作随机代表性样本。

### 50.6 验证器自身的正确性复核

**部分映射不完整。** 初始候选将缺filename_absolute与真实foreign节点一起跳过；如果文件同时有有效节点，就可能拿部分参考集合报告完整P/R。现已区分有效foreign绝对路径、missing_filename、invalid_filename及缺失/非法start。任何不可靠CFG映射使整个文件为not_comparable，保留原因而不生成comparison；不能用其余可映射节点补成“完整”。真正foreign节点正常排除。函数或变量缺文件身份时保留None及unknown identity计数，不从当前上下文伪造target文件名。越界或不合法UTF-8字节位置显式报错。

**外部异常阶段。** Slither构造包含solc编译和后续分析两阶段。旧status=compile_failed仅为接口兼容，新增failure_phase、exception class/module和详情，区分solc_compile、slither_analysis、external_pipeline_unknown。Slither0.8会把InvalidCompilation包装为SlitherError，不能只看顶层异常类型。现优先遍历__cause__/__context__寻找InvalidCompilation，以对象身份集合防止循环链；找不到编译异常时再保留真正Slither分析错误或unknown类别。没有按错误文本猜测。

**暂存与摘要。** 6b构图运行时，已有_runtime会扫描scripts/DFG/**/*.py。6c候选因此转为artifact中的.py.txt；提前测试以内存加载方式接入，测试副本只放/tmp，避免新增候选进入6b运行摘要。正式接入在构图版本稳定后进行，四文件逐字节核对与候选一致。相关6b失败attempt及重建细节见第49节，旧产物未覆盖。

### 50.7 测试、日志与实际可用命令

候选接口先运行新测试与原Prompt6 Slither兼容测试。candidate_tests_01.log保留首轮46通过、1失败：候选文本替换误把inherited引用带入旧兼容helper，导致NameError。仅修复该验证器错误后candidate_tests_02.log为47通过；补完整runner集成用例后candidate_tests_03.log为49通过；补映射不完整负例后candidate_tests_04.log为58通过。各轮4条现有DGL distutils警告，无测试断言被放宽。

正式接入定向58通过；随后异常链分类补4项用例，failure_phase_directed.log中选中的6项通过、25项未选择，0警告。最终本轮全套v2测试886通过，旧DDG及graph_utils测试223通过，合计1109通过；测试统计包含本轮6b/6c新增验证，不能将其解释成真实源码全部能编译或Slither全部一致。

环境与工作目录：
~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2

python -B -m scripts.DFG.dfg_v2.validate_slither --help
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/dfg_v2/tests/test_l1_occurrences.py \
  scripts/DFG/dfg_v2/tests/test_validate_slither6c.py \
  scripts/DFG/dfg_v2/tests/test_validate_slither.py
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

以下是已实际执行的版本清单与正式比较命令；这些输出目录已存在，重跑需指定新目录，不得覆盖：
~~~bash
python -B -m scripts.DFG.dfg_v2.validate_slither \
  --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json \
  --list-versions \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/version_inventory

python -B -m scripts.DFG.dfg_v2.validate_slither \
  --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json \
  --trusted-compilers scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/trusted_compilers_complete.json \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/slither_full
~~~

当前正式CLI的--help已返回0，参数均实际存在。必须conda activate mando或将mando/bin置于PATH；仅指定Python绝对路径而未激活环境，会使工具清单中的shutil.which找不到solc-select。--list-versions不安装、不编译；可信编译器清单之外的版本不能执行。真实运行每文件只使用预先选定版本一次，异常不会换版本重试。

准备与候选记录集中在scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/：安装前后环境、包manifest、两份编译器来源清单、trusted_compilers_complete.json、compiler_version_checks.json、版本清单及seal、候选/正式测试日志、staging及本草稿。正式结果为slither_full/report.json及report.seal.json；版本清单为version_inventory/；摘要为results_compact.json，原始逐事件大报告保留本地。

### 50.8 真实Slither结果、诊断与证据绑定

整体指标按文件内集合计数后跨文件累加计算，是micro事件一致性；不是等权文件均值，不是漏洞F1或DDG边召回。

|任务|总文件|可比较|solc编译失败|Slither分析失败|unknown异常|不可比较|工具跳过|
|---|---:|---:|---:|---:|---:|---:|---:|
|reentrancy_contract|142|131|8|0|0|3|0|
|access_control_contract|114|108|3|0|0|3|0|

|任务/版本来源|总数/可比/编译失败/不可比|L1候选/参考/匹配|L1 P/R (%)|L2候选/参考/匹配|L2 P/R (%)|
|---|---|---|---|---|---|
|reentrancy_contract/all|142/131/8/3|11821/9693/8623|72.9465/88.9611|7105/8082/7027|98.9022/86.9463|
|reentrancy_contract/metadata|27/25/0/2|767/687/583|76.0104/84.8617|508/637/501|98.6220/78.6499|
|reentrancy_contract/pragma_derived|114/105/8/1|11054/9004/8040|72.7339/89.2936|6591/7439/6520|98.9228/87.6462|
|reentrancy_contract/fallback_default|1/1/0/0|0/2/0|null/0.0000|6/6/6|100.0000/100.0000|
|access_control_contract/all|114/108/3/3|13956/9613/8447|60.5259/87.8706|3587/4128/3526|98.2994/85.4167|
|access_control_contract/metadata|16/14/0/2|62/70/40|64.5161/57.1429|117/124/117|100.0000/94.3548|
|access_control_contract/pragma_derived|93/89/3/1|13894/9219/8407|60.5081/91.1921|3308/3819/3249|98.2164/85.0746|
|access_control_contract/fallback_default|5/5/0/0|0/324/0|null/0.0000|162/185/160|98.7654/86.4865|

L1差异解释（保留主指标，不用更有利口径替换）：
- 重入extra=3198，其中3153（98.59%）带入口初始化差异；访问控制extra=5509，其中5132（93.16%）。这些多为参数/返回值入口DEF，Slither CFG没有对应写入集合项；不能直接认定为错误DDG边。
- 重入missing=1070，其中1033（96.54%）来自L1回退函数；访问控制missing=1166，其中1136（97.43%）来自回退。仅支持函数的未匹配参考为37/30，supported-only召回分别8623/8660=99.5727%、8447/8477=99.6461%。这些是诊断子集，不替换主召回88.9611%/87.8706%。
- 回退函数数为可比文件内264/333；不与全任务构图的269/351混为同一分母。没有删掉模型样本。supported/fallback/unmapped原始与排除量均在报告中；excluded集合为两侧上下文的并集，不能简单当作仅reference被删除的计数。

已核验的L2实例：重入0x01f8…第13行MinSum声明初始化，Slither合成构造函数记WRITE，现L2写证据只覆盖函数内赋值；这是真实范围差别。重入0x123456…第140–142行return，Slither记首行140，L2读取在141/142行且投影边3327→3359存在；访问控制0x01a47…第303–304行赋值，Slither读记303，L2 RHS读记304且边9673→9695存在。后两例是位置粒度差异，不是没有提取关系。全文身份、源码SHA与审计证据在result_review_l2_examples.json。不能把少量例证推广为全部L2差异已解释。

6个not_comparable来自旧0.4.0/0.4.2/0.4.9输出在当前Slither中缺少CFG文件名；不猜来源、不以部分数据输出P/R。本轮没有扩展旧工具源码映射兼容。名单及阻断原因：
- reentrancy_contract/0x6817178368e30a0cd92662442a966b428e8f2d49.sol (0.4.0): {"status": "not_comparable", "blockers": {"missing_filename": 3, "no_target_cfg_nodes": 1}, "foreign_nodes_excluded": 0}
- reentrancy_contract/etherbank.sol (0.4.0): {"status": "not_comparable", "blockers": {"missing_filename": 10, "no_target_cfg_nodes": 1}, "foreign_nodes_excluded": 0}
- reentrancy_contract/simple_dao.sol (0.4.2): {"status": "not_comparable", "blockers": {"missing_filename": 9, "no_target_cfg_nodes": 1}, "foreign_nodes_excluded": 0}
- access_control_contract/0x0bec4767cd170242895d244d7ff73feaff6c2598.sol (0.4.2): {"status": "not_comparable", "blockers": {"missing_filename": 3, "no_target_cfg_nodes": 1}, "foreign_nodes_excluded": 0}
- access_control_contract/parity_wallet_bug_2.sol (0.4.9): {"status": "not_comparable", "blockers": {"missing_filename": 227, "no_target_cfg_nodes": 1}, "foreign_nodes_excluded": 0}
- access_control_contract/simple_suicide.sol (0.4.0): {"status": "not_comparable", "blockers": {"missing_filename": 2, "no_target_cfg_nodes": 1}, "foreign_nodes_excluded": 0}

11个编译失败均保留原版本和错误详情；元数据版本组没有编译失败，失败来自pragma_derived。原规则取首个匹配版本字符串matches[0]，不是求所有pragma的最低兼容版本。1个文件的后续pragma要求更高版本，另10个在选定旧版本下出现语法或名称解析错误（pure、constructor、emit、require及tuple声明等）。这不证明源码在其pragma允许的其他兼容版本下也无法编译；本轮未切换版本重试，也未修改源码。每任务first_20_mismatches保持requires_review，自动类别只作筛查。剩余other、身份歧义、初始化与位置差异不在本轮修改分析器。

正式报告与输入摘要：
- `prompt6c_v1/slither_full/report.json`: `db56b7066430813540e468c900283414bf49c5e7c1f519cded8a874a760fd2a6`
- `prompt6c_v1/slither_full/report.seal.json`: `91e054c9cdd2331b7f21bc48e195a394d6034ffe85f878daa8fb013c9431e49c`
- `prompt6c_v1/version_inventory/versions.json`: `fede2ce63cb3da7cd2cb1b6bab7d2176eb13de0360d759312a979166b5b663ad`
- `prompt6c_v1/trusted_compilers_complete.json`: `c836e07304aa94f6036fda7c9aae43ee8095066b94cf68a72b116302ba0a4c7e`

运行末尾已重新验证源码、F3图及audit、store和计算文件摘要；final_acceptance.json核验11,172个其他任务前跟踪文件未变、三文档原始前缀未变。机器读写比较报告约152MB，作为本地产物保存，不默认把二进制、图或大报告提交Git。

### 50.9 交付边界及后续事项

本轮解决的是Prompt6“没有编译器只能跳过、L1仅投影端点无法计召回”的验证入口问题。完整L1事件清单仍受当前分析器的支持范围限制；Slither本身及版本/源码粒度也有限制。外部一致性、Oracle语义用例、人工边抽查和最终检测效果是不同证据，不能互相替代。

不增加新的DDG语义，不根据Slither差异自动修改标签/图，也不以一个低召回值直接推断历史99%F1的原因。没有运行Prompt7/8、正式模型训练、新seed或其余五类实验。本轮239个可比较文件上的结果已记录，不代表其余17个文件的正确性；人工边表尚未填写，新增111条边也不在旧抽样范围内。实施与复核AI：Codex。


## 51. 2026-10-25 DFG v2 Prompt 6d：跨度对照、差异分类及图不变验收（Codex）


实施与复核：Codex；日期：2026-10-25；起始提交 f14194be329cae5eab236da3270afdfa8f1b74a8，分支 dfg-v2。

已先读取更新后的 PROMPTS.md §4.1 与 Prompt 6d，并执行 git pull --ff-only origin dfg-v2，返回已是最新。Prompt 6b/6c 已完成，本轮复用其最终图 graphs_v2_r1/store.json 和封存 Slither 报告，不重做6b、不扩展分析范围、不训练或开始 Prompt 7。

本轮增加外部对照验证工具。唯一分析器改动是文档明确允许的 new_expression 直接 call_argument 防御分支。四任务语料该形状计数均为0；最终图身份以文末实际重建验收为准。

结论的适用范围：固定 seed=0 抽样172条 other，逐条读原源码与两侧证据，未发现违反当前已声明支持范围的 v2_defect。未抽中的事件仍未完成人工语义证明；这不是“全部DDG正确”，不是漏洞F1，也不是人工边精确率。

### 51.1 比较口径与修正

6c原指标完全保留；新指标以字节跨度计数，不替换原来的行/变量名/读写集合指标。新指标主表包含全部可比较上下文；排除 alias/modifier 的附加口径另列，因此两套分母也不同，不能把数值相减解释为分析器改善。

- L1候选取封存IR事件的语句anchor；入口定义取声明范围。每个不同IR event_id保留，不能因同一anchor和symbol合并事件。
- L2候选取F3 audit的occurrence；参考取封存Slither CFG节点start/end。使用半开字节区间，边界相接但无交集不匹配。
- 在同文件、同变量名、同读写类型内按起点贪心一对一匹配；同起点优先实际事件，再处理entry初始化，随后按终点和ID排序。不复用已匹配事件。
- Slither内部的 _scope_N 重命名，仅在参考声明起点与唯一AST声明身份吻合、源码原名得到验证时规范化。保留原名和证明；不会简单删除字符串后缀。
- 机械归类按Prompt顺序取首个成立条件。delete既处理完整链，也处理occurrence只记录operand标识符的情形；后者必须证明其直接AST父链为delete，普通赋值/其他一元表达式不归入。
- L2的supported/fallback分层沿用6c的L1函数状态，不能解释为L2自身回退。L2仍可能在L1回退函数中提取状态关系。

保留的比较局限：L1结构anchor可能覆盖子语句；名字＋跨度匹配不等于完整类型/绑定证明，声明一致性另记录；L2词法重复出现与Slither按CFG节点变量集合去重的分母不同。没有为提高指标改变图、标签或分析器策略。

已保存 alignment_v1、v2、v3 三轮输出。v1→v2修复不同IR事件合并、scope名称、entry抢配与delete链；v2→v3补齐identifier operand的两个delete分类。最终版本为dfg-v2-slither-span-alignment-v3。

### 51.2 原6c与跨度附加指标

两类分别131/142、108/114个文件可比较，仍有8/3个编译失败、3/3个来源不可比较。文件及失败数没有变化。P/R是事件一致性，不是检测指标。

#### 6c主指标（原样保留）

|任务|层|候选|参考|匹配|P (%)|R (%)|
|---|---|---|---|---|---|---|
|重入|L1|11821|9693|8623|72.9465|88.9611|
|重入|L2|7105|8082|7027|98.9022|86.9463|
|访问控制|L1|13956|9613|8447|60.5259|87.8706|
|访问控制|L2|3587|4128|3526|98.2994|85.4167|

#### 新跨度主指标（含全部上下文）

|任务|层|候选|参考|匹配|P (%)|R (%)|
|---|---|---|---|---|---|---|
|重入|L1|12345|10215|8974|72.6934|87.8512|
|重入|L2|7658|8563|7368|96.2131|86.0446|
|访问控制|L1|14359|10024|8719|60.7215|86.9812|
|访问控制|L2|3994|4425|3802|95.1928|85.9209|

#### 排除alias/modifier的辅助口径

|任务|层|候选|参考|匹配|P (%)|R (%)|
|---|---|---|---|---|---|---|
|重入|L1|12042|9796|8709|72.3219|88.9036|
|重入|L2|7260|8291|7086|97.6033|85.4662|
|访问控制|L1|14136|9705|8527|60.3212|87.8619|
|访问控制|L2|3733|4191|3578|95.8478|85.3734|

#### 按原L1函数状态分组

L2的状态列沿用L1，不代表L2全部回退。unmapped包括独立modifier、合成初始化等未纳入L1普通函数状态的参考上下文。

|任务|层|状态|候选|参考|匹配|P (%)|R (%)|
|---|---|---|---|---|---|---|---|
|重入|L1|supported|12345|9009|8974|72.6934|99.6115|
|重入|L1|fallback|0|1162|0|—|0.0000|
|重入|L1|unmapped|0|44|0|—|0.0000|
|重入|L2|supported|7027|7034|6760|96.2004|96.1046|
|重入|L2|fallback|503|577|480|95.4274|83.1889|
|重入|L2|unmapped|128|952|128|100.0000|13.4454|
|访问控制|L1|supported|14359|8755|8719|60.7215|99.5888|
|访问控制|L1|fallback|0|1240|0|—|0.0000|
|访问控制|L1|unmapped|0|29|0|—|0.0000|
|访问控制|L2|supported|3212|3197|3044|94.7696|95.2143|
|访问控制|L2|fallback|663|756|639|96.3801|84.5238|
|访问控制|L2|unmapped|119|472|119|100.0000|25.2119|

#### 按版本来源分组

|任务|来源|层|候选|参考|匹配|P (%)|R (%)|
|---|---|---|---|---|---|---|---|
|重入|metadata|L1|878|765|654|74.4875|85.4902|
|重入|metadata|L2|648|682|549|84.7222|80.4985|
|重入|pragma_derived|L1|11467|9448|8320|72.5560|88.0610|
|重入|pragma_derived|L2|7004|7875|6813|97.2730|86.5143|
|重入|fallback_default|L1|0|2|0|—|0.0000|
|重入|fallback_default|L2|6|6|6|100.0000|100.0000|
|访问控制|metadata|L1|64|70|40|62.5000|57.1429|
|访问控制|metadata|L2|128|130|123|96.0938|94.6154|
|访问控制|pragma_derived|L1|14295|9626|8679|60.7135|90.1621|
|访问控制|pragma_derived|L2|3694|4099|3508|94.9648|85.5818|
|访问控制|fallback_default|L1|0|328|0|—|0.0000|
|访问控制|fallback_default|L2|172|196|171|99.4186|87.2449|

#### 行口径到跨度口径的匹配变化

第二数列要求旧extra与missing两侧均未匹配而现在匹配；它也包含经声明证明的名称规范化收益，不能全部称为跨行修复。

|任务|层|两侧起始行不同但匹配|旧双未匹配→新匹配事件对|
|---|---|---|---|
|重入|L1|6|31|
|重入|L2|58|57|
|访问控制|L1|0|25|
|访问控制|L2|51|51|


### 51.3 全部差异的机械分类

共13,857条未匹配事件，每条恰归一类；other为773条，非other为13,084条。以下每格为数量（该任务、层、方向差异中的比例）。零值类别也保留，不能把类别归属当作已证明分析器正确。

#### L1

|类别|重入FP|重入FN|访问控制FP|访问控制FN|
|---|---|---|---|---|
|entry_initialization|3347 (99.29%)|0 (0.00%)|5278 (93.58%)|0 (0.00%)|
|v2_fallback|0 (0.00%)|1162 (93.63%)|0 (0.00%)|1240 (95.02%)|
|unreachable_ir|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|
|named_return_implicit|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|
|declaration_without_initializer|9 (0.27%)|0 (0.00%)|10 (0.18%)|0 (0.00%)|
|tuple_or_var_declaration|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|
|other|15 (0.44%)|79 (6.37%)|352 (6.24%)|65 (4.98%)|

#### L2

|类别|重入FP|重入FN|访问控制FP|访问控制FN|
|---|---|---|---|---|
|constant_excluded|0 (0.00%)|342 (28.62%)|0 (0.00%)|363 (58.27%)|
|state_initializer|0 (0.00%)|613 (51.30%)|0 (0.00%)|158 (25.36%)|
|write_base_read|0 (0.00%)|185 (15.48%)|0 (0.00%)|70 (11.24%)|
|modifier_inlining|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|
|alias|155 (53.45%)|2 (0.17%)|72 (37.50%)|2 (0.32%)|
|v2_binding_unresolved|0 (0.00%)|53 (4.44%)|0 (0.00%)|23 (3.69%)|
|assembly|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|
|push_pop_skipped|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|
|other|135 (46.55%)|0 (0.00%)|120 (62.50%)|7 (1.12%)|

每个非空分类的前5例（不足则全部）、原始行、Slither节点文本、v2证据和机械判据见 [PROMPT6D_CATEGORY_EXAMPLES.md](../scripts/DFG/dfg_v2/PROMPT6D_CATEGORY_EXAMPLES.md)，共119例/25组。完整字节证据与全量差异在本地产物category_examples.json及alignment_v3/report.json；这119例不是随机人工审阅样本。


### 51.4 固定样本的逐条判断

最终共有773条other；按每任务、层、方向独立 Random(0)，排序 difference_id 后最多抽30条，不足全取，共172条。先后两轮抽样保留；最终v3与v2相同的165条完整事件证据逐字段相等后复用原判断，另7条由Codex逐条新核验。独立复核确认172条身份唯一完整、524项源码范围/上下文无错配。所有判断文件绑定源码SHA与最终selection。

172条均判为slither_convention（包括参考工具的IR口径与v2明确的保守支持范围差异），0条v2_defect、0条未修复comparator_artifact、0条unclear。它们主要是：

- 独立modifier体及其参数/局部变量被Slither纳入参考，而冻结L1不单独分析modifier体。原记录已是unmapped并带modifier标签，不能说成分析器普通函数漏提取。
- 循环条件上Slither额外记录DEF/WRITE；原条件中没有相应源码赋值。已只读检查安装的Slither SSA更新方法，支持控制流汇合记写的解释；封存报告未保留逐条IR，未宣称每个具体节点的Phi都已直接验证。
- 同一语句重复读取同一状态变量时，Slither按变量集合去重，v2保留不同词法出现。
- 局部数组/结构写入的基对象，v2 L1按既定粗粒度语义读取；Slither的对应IR写目标未必再记这个读取。
- 独立的 x; 及未真正调用的 to.call.value(amount);，源码遍历与操作IR的读取集合有差别。

访问控制剩余7条L2 FN全部检查：6条位于0x0a43edfe106d295e7c1e591a4b04b5598af9474c.sol，源码使用var局部别名，且无pragma/metadata版本依据；v2已记录legacy_alias_version_unconfirmed和callable_local_shadows_state。Prompt3只在确认legacy模式后支持这种隐式storage别名，而Slither使用fallback_default=0.4.25。此为已接受的保守范围限制，不把默认编译器当成源码真实版本，也不保证补版本后所有类型问题都会消失。另1条是rubixi.sol第72行纯while条件处的balance写入约定。

v2_defect模式清单：本次抽样未发现，因此没有新缺陷最小复现或受影响事件数量估计。不能将“0个抽样模式”写成“未抽样事件均无缺陷”。已有Oracle18/20的原始结果与期望问题保持，不重写为20/20。

### 51.5 六文件映射与小项加固

六个缺CFG filename文件均只用已批准的原版本编译器做映射证据检查；没有import但仍不足以证明来源。254个节点中76个表达式与源码精确一致、98个没有独立表达式、80个文本不一致。任一节点不满足即整个文件继续not_comparable，六文件全部保持；没有公布部分匹配P/R，也没有并入6c报告。主要阻断是ENTRY/END没有可核对的独立文本，以及Slither格式化表达式与源码非逐字相同。

new_expression改动仅遍历其直接call_argument，类型名不记USE，原nested write/未知形状回退仍保留。修改前四任务new_expression总数为11/7/6/3（重入合约/节点、访问控制合约/节点），直接call_argument均0。测试覆盖new uint[](n)、new bytes(len)、new string(len)、new C(a,b)、直接参数的合成AST分支及嵌套写入拒绝；解析器测试不等同于solc语言合法性验证。

新增review_v1b对两类合约F3新增的111条DATA_DEF_USE全量导出：重入51、访问控制60。沿用原CSV/seal和score_review，不抽样、不自动填verdict/note。人工分母为0，precision/Wilson为空，completed=false。原review_v1的512行和原seal不改，也没有把AI的172条事件判断混成人工边精度。

CSV SHA256：75b97a5e545c6b9f61304b274e94e6c0f61ccf41a13d913cf0ecdd90813e358a。


### 51.6 文件与测试

|文件|改动及原因|
|---|---|
|l1_access.py、tests/test_l1_access.py|唯一分析器改动：new_expression直接参数读取；防止合法语法树形状变化时漏USE|
|slither_align.py、tests/test_slither_align.py|跨度一对一匹配、确定性分类、全部差异与分层指标、原指标保留|
|slither_mapping.py、tests/test_slither_mapping.py|6个缺filename文件的整文件可证明映射，失败继续不可比较|
|slither_review.py、tests/test_slither_review.py|固定抽样、source/selection/decision绑定、缺陷与比较器未完成门槛|
|review_supplement.py、tests/test_review_supplement.py|111条新边全量空白人工表及旧图等价证据核验|

最终v2全部测试970 passed，旧DDG/graph_utils 223 passed；合计1193通过，0失败/跳过。分别8/29条已有DGL distutils、NetworkX gpickle弃用warning。定向比较器34、映射23、抽样工具16项通过；L1/补充表/旧表组合92项通过（有重叠，不另加总）。

初始fixture导入和Path类型错误、映射测试异常包装预期，以及抽样工具局部ID不够唯一的候选问题均在正式验收前修复，旧日志保留；没有删除测试或放宽语义断言。抽样程序验证身份和绑定，无法自动证明AI语义判断正确，证据正文由本次独立人工辅助交叉检查补足。

实际环境与命令（已有输出目录不可覆盖，重跑须另取新目录）：
~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
python -B -m scripts.DFG.dfg_v2.slither_align \
  --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json \
  --report scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/slither_full/report.json \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt6d_v1/alignment_v3
python -B -m scripts.DFG.dfg_v2.slither_review prepare \
  --alignment scripts/DFG/experiments/artifacts/dfg_v2/prompt6d_v1/alignment_v3/report.json \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt6d_v1/review_other_v3
python -B -m scripts.DFG.dfg_v2.slither_review validate \
  --selection scripts/DFG/experiments/artifacts/dfg_v2/prompt6d_v1/review_other_v3/selection.json \
  --decisions scripts/DFG/experiments/artifacts/dfg_v2/prompt6d_v1/review_other_v3/decisions.json
python -B -m scripts.DFG.dfg_v2.cli build \
  --manifest scripts/DFG/experiments/artifacts/dfg_v2/inputs/manifest.json \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt6d_v1/temp_graphs_verify
~~~

六文件映射与补充表的实际入口：
~~~bash
python -B -m scripts.DFG.dfg_v2.slither_mapping \
  --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json \
  --old-report scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/slither_full/report.json \
  --trusted-compilers scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/trusted_compilers_complete.json \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt6d_v1/mapping/six_files
python -B -m scripts.DFG.dfg_v2.review_supplement \
  --diff scripts/DFG/experiments/artifacts/dfg_v2/prompt6b_v1/store_diff_r2/store_diff.json \
  --output scripts/DFG/experiments/artifacts/dfg_v2/review_v1b
~~~


### 51.7 临时重建与不变量验收

cli build成功退出0，耗时842.47秒；其末尾verify_store真实读取图并复算完整/计算指纹和DGL schema。新旧实际文件SHA又单独核对；12张增强图两种指纹全部相同，4个F0原文件引用不变，20个模型schema/profile记录相同；16个图项的gpickle SHA也逐字节相同。

|任务|图|节点|边|完整指纹|计算指纹|文件SHA|
|---|---|---|---|---|---|---|
|reentrancy_contract|F1|18312|24977|相同|相同|相同|
|reentrancy_contract|F2|18312|32399|相同|相同|相同|
|reentrancy_contract|F3|18610|36256|相同|相同|相同|
|reentrancy_node|F1|12036|15179|相同|相同|相同|
|reentrancy_node|F2|12036|20503|相同|相同|相同|
|reentrancy_node|F3|12223|23703|相同|相同|相同|
|access_control_contract|F1|13432|21311|相同|相同|相同|
|access_control_contract|F2|13432|25128|相同|相同|相同|
|access_control_contract|F3|13693|27664|相同|相同|相同|
|access_control_node|F1|7710|12763|相同|相同|相同|
|access_control_node|F2|7710|14621|相同|相同|相同|
|access_control_node|F3|7892|16569|相同|相同|相同|

唯一分析器防御分支没有触发现有语料。原HCG节点/属性、标签/token、CFG/CG、L1/L2/L3关系及model schema保持，不更换正式输入。graphs_v2_r1/store.json是Prompt7/8沿用的最终图存储；这只说明通过本阶段门槛，不等同已完成人工精度或新训练验收。

按Prompt6d要求，只删除本轮新建的temp_graphs_verify：31文件、839,208,415字节（约0.84GB）。删除前核验精确绝对路径在工作树内、无符号链接、目录文件名单与大小完全一致，保留temporary_rebuild_comparison.json、执行日志及清理收据。没有清理C盘、旧图或其他历史产物；本项目仍写入位于E盘的WSL。

原11,188个跟踪文件中只允许本轮两个旧v2文件和三份文档变化；其余11,183个文件须逐SHA一致，三份文档原始前缀须完全保留。最终保护收据为prompt6d_v1/final_acceptance.json。


### 51.8 执行偏差、保留事项与停止点

本轮没有另提或实施需要替代原方案的设计；比较器修正属于Prompt6d明确要求的错误修复。前轮用户批准的new类型处理、证据索引重排、回退原因推进、默认编译器单列等决定继续沿用，未扩大解释范围。

必须记录一项执行偏差：辅助复核过程中，代理额外对访问控制buggy_43.sol执行1次、buggy_30.sol执行2次只读Slither探针，超出了本轮仅允许重跑6个映射文件的范围。发现后已立即停止；共2文件3次调用，使用已有可信编译器，无安装下载、无源码/图/标签修改。其结果没有并入正式6c/6d统计，也没有用来替换封存证据；命令和原始输出保留在review_other_v1/unplanned_read_only_verification.json。这项偏差不被表述为用户批准的变更。

另有一次人工辅助判断被纠正：旧5条modifier事件本来就标为unmapped/modifier_inlining；初读误认为_scope误判，复核封存SHA后撤回。旧判断与v1_modifier_correction.json都保留，原selection/report未改。不能据此前误读再改比较器。

仍未执行：完整Slither重跑、现代Oracle样例的新增编译验证、人工111边判定、全部other人工检查、训练、Prompt7/8和push。6c的11个编译失败与6个不可比较文件保持；不删除数据集样本。

本轮结束在Prompt6d验收。若未来发现支持范围内的提取错误，应单独进入6e，不能为通过当前比较而直接改分析器。

### 51.9 产物、摘要与后续入口

所有本轮机器产物位于scripts/DFG/experiments/artifacts/dfg_v2/prompt6d_v1/；review_v1b单独位于同级目录。大图与百MB级报告继续本地保存，不随代码提交。

|相对artifacts/dfg_v2的路径|SHA256|
|---|---|
|graphs_v2_r1/store.json|ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4|
|prompt6c_v1/slither_full/report.json|db56b7066430813540e468c900283414bf49c5e7c1f519cded8a874a760fd2a6|
|prompt6d_v1/alignment_v3/report.json|c1f68cd9ea37d00653700545d3cce322114f132ce29db127f6222f8ae6cbd22a|
|prompt6d_v1/review_other_v3/selection.json|50be18b44f273821bb9f37a82e12ea8037caa335059659b35909b2ebac743188|
|prompt6d_v1/review_other_v3/decisions.json|99554b42ba8e92df7638f857e0b2662254873711555a9b955bc2d88efbffd619|
|prompt6d_v1/temporary_rebuild_comparison.json|d546366f3b2bea1ad19618e4386101f7e00b8c6d32ec68f3f78a63e65f03ed93|

机器统计：alignment_v3_compact.json、category_counts.csv；抽样与逐条依据：review_other_v3/；六文件证明：mapping/six_files/；新增空表：review_v1b/。旧v1/v2报告与判断均保留，不能把候选版本混作最终统计。


文档选择记录：没有新增替代方案审批请求；仅实施模板明示的小项加固与比较器纠错。已有6b/6c批准项继续有效，本轮额外3次探针属于已公开记录的执行偏差，不追认为授权。全部修改在dfg_v2内；其他训练/模型/分析器代码不改。按共享约束仅本地提交，未push。


## 52. 2026-10-25 DFG v2 Prompt 6d.1：计数单位与标签拆分、全量判据和实证复核（Codex）

修改AI：Codex。基于2e7d215；本节为本轮详细追加，前51节原文不改。


实施与复核：Codex。记录时间：2026-10-25 14:15 UTC。起始分支 dfg-v2，HEAD 2e7d21554521cc81a06e815f708b035198b01e77；git pull --ff-only origin dfg-v2 返回已最新。已先阅读更新后的 §4.1 及 Prompt 6d.1；Prompt 6b 复用已完成结果，不重复实现。

### 结论与验收边界

本轮完成规定的验证工具修改、六例直接实证、旧172条重分类、剩余other全查及五类各5条抽查。**没有新确认的 v2_defect，分析器和已有图未修改；这不等于全部DDG语义已经证明正确。**

L2单位修正消除了255条能够明确追溯到“同语句重复计数”的旧FP：重入135、访问控制120。773条旧other由255条已解决重复、517条新机械判据和1条仍未解释的rubixi状态循环组成。全部13,553条当前差异有机械分类；规定的剩余other已查1/1，未查other为0，但该1条判定仍是unclear。

合并旧重分类、剩余other、新判据样例共198条审阅记录，包含不同审阅目的对同一事件的重复记录：60 comparator_artifact、50 v2_scope_limit、72 slither_convention、16 unclear、0 v2_defect。16条unclear对应15个独立差异身份。另有76条绑定差异独立逐条核验。当前13,553条差异中，去重后203条做过逐条审阅，**13,350条未逐条语义判定**；五类新判据517条中126条已逐条查看，391条只做了机械分类。不得把“other清空到仅1条”写成“全部差异均已人工验证”。

固定图存储继续为 graphs_v2_r1/store.json，是后续Prompt7/8的固定输入，不创建新图版本。但当前审查状态为 unresolved_analyst_findings，仍有下述证据缺口；未自动开始Prompt7/8或训练，也未宣称无争议语义验收。

### 实际改动

- slither_units.py：仅验证端将L2按(文件、Unit语句跨度/角色、callable、变量名、READ/WRITE)归并；同键不同声明报错。保留全部词法出现、原证据及旧ID→新Unit映射。优先语句区间，必要时用statement与occurrence并集回退；缺statement不猜最近节点。
- slither_align.py：v4.2复用封存6c输出，L1仍为IR事件；L2参考仍是Slither CFG节点的变量集合。保留v3指标并重放原FP身份，区分重复归并和跨度匹配变化；集成新类别和绑定原因。旧v3版本、同一6c报告SHA、store、源码、实证及seal均校验。
- slither_patterns.py：五类精确AST/声明谓词；不按变量名直接判断。只在旧类别未命中时应用；L1/L2循环实证独立门控。suggested_verdict仅是机械建议，不能替代审阅结果。
- slither_review.py：保留旧v1读取；新增prepare-followup和五类verdict。独立冻结旧重分类、剩余other及每谓词5例。绑定完整事件/邻近证据/源码SHA/旧判定；scope需文档原句，convention需固定探针JSON定位，已解决artifact需新报告精确映射。
- slither_conventions.py及convention_cases/：六个固定手写文件，已有可信solc 0.5.11，保存Slither 0.8.0节点集合、IR/SSA、源码与编译器摘要。
- 新增三份测试：test_slither_units、test_slither_patterns、test_slither_conventions；扩展test_slither_review。
- 本报告和三份历史文档只新增/追加。本轮未改L1/L2/L3、pipeline、HGT、tokenizer、标签、fold、训练脚本或旧报告/人工边表。

没有采用需要替换用户设计的方案；发现的两个工具错误在本轮允许的比较器范围内修复。原批准选择继续保留，没有执行新的分析范围扩展。

### 单位修正前后指标

下表是**读写事件集合一致性，不是Buggy-F1，不是DDG边precision/recall**。参考文件集合与6c相同：重入131/142可比较；访问控制108/114可比较。原11编译失败和6映射不可比文件仍按原记录排除比较，但模型图中的样本不删除。6c原行集合指标原封不动。

|任务|层|版本|候选/参考/匹配|FP/FN|Precision %|Recall %|
|---|---|---|---|---|---:|---:|
|重入|L1|v3|12345/10215/8974|3371/1241|72.6934|87.8512|
|重入|L1|v4.2|12345/10215/8974|3371/1241|72.6934|87.8512|
|重入|L2|v3|7658/8563/7368|290/1195|96.2131|86.0446|
|重入|L2|v4.2|7485/8563/7368|117/1195|98.4369|86.0446|
|访问控制|L1|v3|14359/10024/8719|5640/1305|60.7215|86.9812|
|访问控制|L1|v4.2|14359/10024/8719|5640/1305|60.7215|86.9812|
|访问控制|L2|v3|3994/4425/3802|192/623|95.1928|85.9209|
|访问控制|L2|v4.2|3863/4425/3802|61/623|98.4209|85.9209|

L1匹配数量和全部指标完全不变。L2重入词法候选减少173（7658→7485），访问控制减少131（3994→3863）；匹配数量及FN不变。旧FP总数482→178，净减少304。其中255条旧FP已明确对应一个原本有匹配词法事件的同一Unit；余49是仍未匹配的alias Unit内部的重复归并。**净减少304与已匹配语句内消除255是不同口径，不能混写。** 本批因扩大跨度单独解决的旧FP为0。逐项证据在每文件unit_comparison.old_fp_resolution及units中。

语句Unit的if/loop AST跨度可能包含子语句，因此跨度匹配本身不能证明绑定/依赖正确；报告保留这一限制。分类时读取/写入是否位于某语句，必须改用实际occurrence位置，不能用整个外层Unit跨度推断。

### 全量互斥类别

单元格为该任务、层、方向内的“数量（比例%）”。FP/FN只是相对于Slither参考的额外/缺失项，不自动表示v2语义错误。解释列区分候选原因与逐条判定，不把未审项强制赋成convention。

#### L1

|类别|重入FP|重入FN|访问控制FP|访问控制FN|标签/证据状态|
|---|---:|---:|---:|---:|---|
|entry_initialization|3347 (99.29%)|0 (0.00%)|5278 (93.58%)|0 (0.00%)|入口建模差异；未逐条赋最终语义标签|
|v2_fallback|0 (0.00%)|1162 (93.63%)|0 (0.00%)|1240 (95.02%)|回退范围诊断；不等于所有回退都已验证合理|
|unreachable_ir|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|未命中|
|named_return_implicit|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|未命中|
|declaration_without_initializer|9 (0.27%)|0 (0.00%)|10 (0.18%)|0 (0.00%)|声明建模差异；未新增专项实证|
|tuple_or_var_declaration|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|未命中|
|modifier_body_unanalyzed|0 (0.00%)|44 (3.55%)|0 (0.00%)|29 (2.22%)|v2_scope_limit（抽查5条）|
|loop_header_merge_write|0 (0.00%)|35 (2.82%)|0 (0.00%)|36 (2.76%)|标量局部实证支持；aggregate/storage循环仍unclear|
|aggregate_base_use|13 (0.39%)|0 (0.00%)|12 (0.21%)|0 (0.00%)|memory实证支持；storage引用仍unclear|
|bare_expression_use|2 (0.06%)|0 (0.00%)|340 (6.03%)|0 (0.00%)|slither_convention（抽查5条；限定已确认地址调用形状）|
|other|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|1条rubixi状态循环WRITE，unclear|

#### L2

|类别|重入FP|重入FN|访问控制FP|访问控制FN|标签/证据状态|
|---|---:|---:|---:|---:|---|
|constant_excluded|0 (0.00%)|342 (28.62%)|0 (0.00%)|363 (58.27%)|明确排除常量的范围差异；机械类别|
|state_initializer|0 (0.00%)|613 (51.30%)|0 (0.00%)|158 (25.36%)|状态初始化范围差异；机械类别|
|write_base_read|0 (0.00%)|185 (15.48%)|0 (0.00%)|70 (11.24%)|14 delete有实证；241成员写未获得对应最小实证|
|modifier_inlining|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|未命中|
|alias|117 (100.00%)|2 (0.17%)|61 (100.00%)|2 (0.32%)|别名关联口径；未逐条判定|
|v2_binding_unresolved|0 (0.00%)|53 (4.44%)|0 (0.00%)|23 (3.69%)|76条逐条核验为v2_scope_limit|
|assembly|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|未命中|
|push_pop_skipped|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|未命中|
|loop_header_merge_write|0 (0.00%)|0 (0.00%)|0 (0.00%)|0 (0.00%)|标量局部实证支持；aggregate/storage循环仍unclear|
|legacy_alias_unconfirmed|0 (0.00%)|0 (0.00%)|0 (0.00%)|6 (0.96%)|v2_scope_limit（旧6条＋新固定5条核验）|
|other|0 (0.00%)|0 (0.00%)|0 (0.00%)|1 (0.16%)|1条rubixi状态循环WRITE，unclear|

### 审查记录、实证及仍有争议项

旧172条只改新判定与解释，原selection、decisions、source/excerpt/primary/nearby完整保留。最终旧172为60 artifact、40 scope、61 convention、11 unclear；初稿把3条array/storage-reference循环与标量Phi混用，root交叉检查声明后收紧为unclear，草稿仍保留。新25条谓词抽查全部predicate_verified=true，但10 scope、11 convention、4 unclear，不能把“谓词成立”当作“约定机制已证明”。rubixi额外的1条判为unclear。

|手写实证|直接观察|可支持的范围|
|---|---|---|
|while/for局部i|IF_LOOP含local WRITE和SSA Phi|支持标量局部循环合并写；不自动推广到storage引用|
|while状态s|条件仅READ，无state WRITE/Phi|未证明L2循环合并写|
|m[k]=v|只写m|不能解释所有结构体成员写的base读取|
|delete m[k]|读＋写m|支持14条同形状delete差异解释|
|m[k]+m[k]、s+s|同CFG节点只记一次对应READ|直接支持语句级去重|
|memory a[i]=v|只写a，不读a|支持memory数组base-use口径差异|
|带参modifier|条件节点归属modifier自身|支持上下文区别；不证明v2已内联modifier|
|x; / 未调用to.call.value(amount);|前者不读x；后者读to、不读amount|限定裸表达式/已确认地址低级调用选项；真正调用会读to和amount|

六个固定.sol文件各运行一次，6/6编译及Slither成功；无真实语料Slither重跑、无安装下载、无全局solc版本切换。scoped_conclusions是同份报告的只读派生，额外Slither调用0。源码、所有节点、IR/SSA及编译器版本/SHA在slither_conventions/保存。一次编译器的最小实证不证明所有历史版本和所有类型都完全一样。

剩余不确定内容：
1. rubixi.sol（访问控制，metadata 0.4.15）while条件2456:2498记录balance WRITE；源码条件仅读，循环体后续有send及balance -=。本轮状态循环最小例无Phi，旧封存参考没有此节点SSA，不能以局部Phi推测替代直接证据。保持unclear，不把它断言为v2漏写。
2. 已审的storage数组/引用写以及array/storage循环合并写：谓词可证，完整参考机制尚缺专项实证，保留unclear。
3. 既有write_base_read的255条中，14为delete，241为状态结构体/成员链赋值。后者只是机械来源核验，不纳入“全部已证明convention”；不以普通mapping赋值的反例或delete正例直接泛化。
4. 全量alias等旧机械类别没有在本轮逐条完成语义审查；原人工512边表和新增111边表仍未填写。此轮审查是AI辅助事件差异分析，不是独立人工DDG边精度标注。

### 76条绑定差异

重入53、访问控制23，涉及116条同名且实际跨度/声明/callable对应的诊断，全部reason=state_name_ambiguous，逐条标v2_scope_limit，引用§3.3“找不到或有歧义，只跳过这一处出现，不放弃整个函数”。逐文件、变量、声明、源码SHA、原句和诊断在binding_review/final_report.json。

本批“ClosedScopeJ失败→只看当前合约→继承状态找不到”的实际命中为0；测试有该子型的正反例，但不把测试构造当成真实语料现象。未通过修改绑定器增加覆盖。

### 测试、失败记录和不变量

最终：v2 1075 passed、8条既有warning；旧DDG/graph_utils 223 passed、29条既有warning；合计1298 passed，0 failed/skipped。warning为DGL distutils与NetworkX gpickle弃用。无训练。

保留中间失败/修订：
- targeted_tests_r1：补丁换行转义导致3个收集错误，修复后149通过，未删除/放宽测试。
- alignment_v4.log：首次真实集成因binding_audits漏初始化NameError失败；补集成反例后重跑。
- alignment_v4：整Unit跨度让34条body写被条件READ影响分类；精确occurrence修正后v4_r1仅剩1 other，匹配指标不变。
- 独立审查补v3版本及同一6c report SHA校验；v4_r2为最终，任务统计和所有差异与r1逐项完全相同，有alignment_guard_only_equivalence.json证明。所有旧目录/seal未覆盖。
- 全套v2测试在各实质修订后分别1070、1071、最终1075通过，最终值不累加历史测试次数。

最终run已只读验证16个图项和20个登记schema；源码/输入/运行时摘要再核验。最终保护快照见final_acceptance.json：除本轮验证工具与文档，其他原跟踪文件及三份文档历史前缀不变；11个封存输入摘要不变。未重建图，未调用HGT前向训练来比较F1。

### 产物与实际命令

正式产物根目录：
scripts/DFG/experiments/artifacts/dfg_v2/prompt6d1_v1/
- alignment_v4_r2/report.json、report.seal.json：最终全量证据。
- metrics.csv、categories.csv、review_coverage.json：轻量结果。
- review_r2/selection.json、decisions.json、validation.json：198条目的完整审查。
- binding_review/final_report.json：76条完整绑定核验。
- slither_conventions/及scoped_conclusions：六文件直接实证。
- before.json、final_acceptance.json、日志：不变量及测试。中间版本均保留。

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py

python -B -m scripts.DFG.dfg_v2.slither_conventions --trusted-compilers scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/trusted_compilers_complete.json --output scripts/DFG/experiments/artifacts/dfg_v2/prompt6d1_v1/slither_conventions

python -B -m scripts.DFG.dfg_v2.slither_align --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json --report scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/slither_full/report.json --prior-alignment scripts/DFG/experiments/artifacts/dfg_v2/prompt6d_v1/alignment_v3/report.json --conventions scripts/DFG/experiments/artifacts/dfg_v2/prompt6d1_v1/slither_conventions_scoped_conclusions.json --output scripts/DFG/experiments/artifacts/dfg_v2/prompt6d1_v1/alignment_v4_r2

python -B -m scripts.DFG.dfg_v2.slither_review validate --selection scripts/DFG/experiments/artifacts/dfg_v2/prompt6d1_v1/review_r2/selection.json --decisions scripts/DFG/experiments/artifacts/dfg_v2/prompt6d1_v1/review_r2/decisions.json
~~~

上面的生成目录已经存在，不能原地重跑覆盖。新实验须另设目录并按需求授权；只读validate和pytest可直接运行。prepare-followup按API/CLI绑定旧v3 selection/decisions、最终alignment和两份conventions输入；全部SHA在selection里。

### 停止位置

本轮验证工作结束，不自动执行Prompt6e、7、8，不改变模型或标签以提高成绩。没有新确认缺陷模式需立即修复，但也不凭全绿测试解除上述语义不确定性。仍采用固定graphs_v2_r1，不覆盖或迁移旧实验。本地按共享上下文提交；本轮没有推送请求，不自动push。


## 53. 2026-10-25 DFG v2 Prompt 6d.2：定向实证、类别级验收与残留影响（Codex）

实施与审查：Codex；日期：2026-10-25。分支dfg-v2，开始HEAD 95775d3abee50c368070f33de48b6668fea8a8b7。按共享上下文pull --ff-only，从已完成6d.1的a32caa2前进到更新模板。本轮只增加验证工具和记录。

### 53.1 结论与验收范围

**通过用户批准后收紧的有界FN门槛：passed_with_bounded_FN_residuals。graphs_v2_r1/store.json确定为Prompt7/8最终图存储，携带本报告的10条残留及范围限制。** 这不是“所有差异清零”或“完整Solidity DDG已证明正确”。

原13,553条差异及alignment_v4_r2分类未改。按任务×层×方向×类别分28个非空组，各用独立Random(0)从排序身份抽10条/不足全取，共242条，逐条审阅机械判据。样本判断：129 slither_convention、110 v2_scope_limit、3 unclear。类别：25 accepted、3 accepted_with_residual。样本中3条未决对应全量10条，不能只报3条。

全量残留为9条聚合循环合并事件FN＋1条rubixi状态条件WRITE FN；当前弱定义抽象下定义覆盖/KILL及已有依赖影响已逐条核验，未确认v2_defect。分析器、pipeline、HGT、tokenizer、原图、token、标签、折、训练代码未改；无真实语料Slither重跑、依赖安装、图重建或正式训练。

原6d.1的16条unclear记录对应15个唯一事件：9个storage下标写获得实证解释；5个循环事件＋rubixi仍未解释。全量又纳入4个同类循环事件，最终残留10个；旧决定未覆盖。

图存储SHA：ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4。
原对齐报告SHA：487640ab0b6a0993615f7a1f9fb39ccde426f244e411e3a5da1e884a713244e4。

### 53.2 已征求并采纳的调整

|调整|原因与用户选择|实际执行|
|---|---|---|
|收紧残留门槛|用户同意：≤20且全FN外，还须核查定义覆盖/KILL和已有依赖；漏写可能使旧定义错误传播|对10条逐项核验，validator和反例测试均实现|
|增加声明控制|原五组机制未直接覆盖入口、无初始化声明和状态初始化；用户同意在原fixture补极小控制|参数、具名返回、未初始化局部、局部/状态显式初始化，原11个case/version身份不变|
|alias按实际READ细分|模板按WRITE解释，但178个FP全为READ；用户同意补引用读取及复合赋值|旧分类不改，新182条逐项审计，无伪造WRITE|
|补形状实证|struct成员写不是storage数组下标写；scalar Phi不能直接解释bytes循环|用户批准额外1个小fixture两版各一次；负观察照实保留，不重跑真实语料|

按28个分层而非把类别跨R/AC或FP/FN混合抽样，是较严格的实现；不换seed挑样本。只有上述四项实质调整需征求并已获得用户同意。

### 53.3 实际代码、文件和逻辑

新增7个验证.py，均在scripts/DFG/dfg_v2：

- slither_targeted_probes.py：固定fixture白名单和两个已有可信版本，保存源码/编译器SHA、节点读写、IR/SSA及声明元数据，拒绝覆盖。
- slither_composite_retry.py：只允许记录中的保留词失败两个版本，按字节约束修复后重试。
- slither_shape_supplement.py、slither_shape_retry.py：获准的补形状验证，以及唯一失败版本的受限转换语法修复。
- slither_alias_audit.py：182条alias事件的AST、声明、初始化来源、唯一状态根/重复局部名身份检查，不运行原分析器。
- slither_bare_audit.py：穷尽342条bare表达式的AST形状，区分option setter与实际外层调用。
- slither_category_audit.py：固定抽样和前10形状直方图，验证文档quote、探针JSON pointer/value、事件身份、源码清单、残留影响及最终门槛。

新增5个对应测试：test_slither_targeted_probes.py、test_slither_shape_supplement.py、test_slither_alias_audit.py、test_slither_bare_audit.py、test_slither_category_audit.py。convention_cases/p6d2下9个fixture含失败原件和修正件；未来默认入口只选择合法修正件。

validator不自动推断语义verdict。Codex逐条决定独立存JSON；测试覆盖源码/身份/quote/pointer/value篡改、抽样遗漏/重复、虚构residual或defect、隐藏unclear、FP残留、21个FN，以及缺少KILL/已有事实影响证据的拒绝。

仅新增报告PROMPT6D2_REPORT.md，并在HANDOVER、training_changes、PROGRESS末尾追加。原training_changes正文按before SHA快照引用，避免本轮追加使历史scope引用失效。

### 53.4 两版本实证和真实失败记录

**实际16次Slither尝试＝13次成功＋3次保留的语法失败；13个不同case/version成功身份；真实语料调用0、下载/安装0。** 使用可信清单中的0.4.24、0.5.11，legacy var只在0.4.24。

- 原11次中9成功、2失败：手写fixture函数名误用了保留词indexed。只改为arrayWrite，独立目录重试失败的两版，原9个成功未重跑。
- 批准的补充2次中0.4.24成功、0.5.11因byte(1)转换语法失败；仅改成bytes1(uint8(1))，只重试失败的0.5.11一次。没有改循环体来追求Phi结果。
- 最初两个shell/PATH preflight失败发生在实际编译前，不计16次；补齐已有mando PATH后继续，没有安装依赖。
- 原失败源、报告、异常、seal和执行版本SHA全部保留。执行源归档为.py.txt，避免被原_runtime()的*.py全树扫描当作计算模块；relocation记录旧→新路径，未改旧seal。
- 文档首次写入调用出现JS字符串语法错误，脚本未执行、无文件写入；修正调用后才写文档，不影响测试或实验。

|机制|0.4.24与0.5.11实测|结论边界|
|---|---|---|
|balance循环有send/无send|条件都没有状态balance WRITE|未复现rubixi猜测|
|storage引用p循环|局部p有Phi/WRITE，状态根无条件WRITE|仅对该形状成立，不外推records/out|
|s.f、m[k].f、arr[i].f、s.inner.g赋值|状态根READ＋WRITE|支持成员链write_base_read差异|
|scalar mapping赋值 / delete|前者仅WRITE，后者READ＋WRITE|保留两者差别|
|storage p.f=v|局部p READ＋WRITE，状态根WRITE|不能声称所有storage基变量都无READ|
|storage数组/bytes下标赋值|局部基变量WRITE但无READ|对应真实25条下标写base-use|
|records/out循环条件|只有计数器i的Phi/WRITE，无records/out|真实9条聚合条件合并事件继续unclear|
|引用读取/复合赋值|状态READ缺失，复合赋值仍记状态WRITE|支持实际178条alias READ差异|
|引用重绑定后写|只写second，不写first|实际数据中没有多根并集FP|
|bare identifier/无外层调用option setter|目标READ缺失|对应穷尽核查的342条形状|
|参数/具名返回/未初始化局部|有声明元数据，入口/未初始化处无对应DEF IR|与v2入口/隐式初始化事件口径不同|
|自身状态初始化|Slither合成构造器计WRITE|v2按既有政策不计自身声明写/自环|

结论只对绑定的版本和形状成立。能被Tree-sitter解析不等于编译成功；这里区分13个成功身份、3次失败原件和未重新编译的真实语料。

### 53.5 全量重点核对及类别分布

alias FP：R117、AC61，全为单根状态READ（227原始occurrences）；状态WRITE缺失FP0、多根并集FP0。位置、局部声明、初始化来源、唯一状态根逐条匹配。

alias FN：R2、AC2，都是各自buggy_24.sol::calcDynamicCommission。不同for块中有2个storage和1个memory同名user；当前binder按callable整体拒绝重复局部名。目标块实际唯一storage声明，因此这是§42.3已记录的保守范围，**不是Solidity语言自身歧义**。L2不执行RD/KILL，不会因此让L1旧定义传播。

bare342：AC340＝334条to.call.value(amount);（没有最后的外层调用括号）＋6个独立标识符；R2均独立标识符。零实际外层调用、零判据错误，未触发修改旧分类。334条均0.5.x；8个identifier中7个0.4.x、1个0.5.x，补实证覆盖两版本族。

state_initializer771：全部是明确RHS初始化对自身声明的WRITE，符合原“不计自写/自环”要求；包括初始化表达式不等于加自身写边。v2_fallback2402：精确函数、原因、零events/occurrences/facts、partial_facts_published=false均核对。接受范围不等于恢复这些函数。aggregate_base_use25：12个storage固定结构体数组＋13个memory bytes，都是下标写，已全量复核而非套用p.f结论。

76个绑定差异、705个constant排除、6个无版本依据legacy别名等按原scope及随机样本验收。没有伪造编译器版本或修改标签。模板前10种形状及数量见categories/selection.json.histograms；仅用于描述，不驱动分类或分析。

|任务|层/方向|类别|总数|随机检查|状态|残留|
|---|---|---|---:|---:|---|---:|
|AC|L1 FN|loop_header_merge_write|36|10|accepted_with_residual|4|
|AC|L1 FN|modifier_body_unanalyzed|29|10|accepted|0|
|AC|L1 FN|v2_fallback|1240|10|accepted|0|
|AC|L1 FP|aggregate_base_use|12|10|accepted|0|
|AC|L1 FP|bare_expression_use|340|10|accepted|0|
|AC|L1 FP|declaration_without_initializer|10|10|accepted|0|
|AC|L1 FP|entry_initialization|5278|10|accepted|0|
|AC|L2 FN|alias|2|2|accepted|0|
|AC|L2 FN|constant_excluded|363|10|accepted|0|
|AC|L2 FN|legacy_alias_unconfirmed|6|6|accepted|0|
|AC|L2 FN|other|1|1|accepted_with_residual|1|
|AC|L2 FN|state_initializer|158|10|accepted|0|
|AC|L2 FN|v2_binding_unresolved|23|10|accepted|0|
|AC|L2 FN|write_base_read|70|10|accepted|0|
|AC|L2 FP|alias|61|10|accepted|0|
|R|L1 FN|loop_header_merge_write|35|10|accepted_with_residual|5|
|R|L1 FN|modifier_body_unanalyzed|44|10|accepted|0|
|R|L1 FN|v2_fallback|1162|10|accepted|0|
|R|L1 FP|aggregate_base_use|13|10|accepted|0|
|R|L1 FP|bare_expression_use|2|2|accepted|0|
|R|L1 FP|declaration_without_initializer|9|9|accepted|0|
|R|L1 FP|entry_initialization|3347|10|accepted|0|
|R|L2 FN|alias|2|2|accepted|0|
|R|L2 FN|constant_excluded|342|10|accepted|0|
|R|L2 FN|state_initializer|613|10|accepted|0|
|R|L2 FN|v2_binding_unresolved|53|10|accepted|0|
|R|L2 FN|write_base_read|185|10|accepted|0|
|R|L2 FP|alias|117|10|accepted|0|

### 53.6 十条残留及逐项影响证据

下表为**事件级FN，不是漏洞预测FN**。显示原始源码行，完整身份另含任务、文件SHA、声明和字节跨度；两类同名文件不能互换。完整证据在categories/category_decisions.json.residuals。

|任务|文件:原始行|变量|difference_id|
|---|---|---|---|
|R|buggy_24.sol:584|records|bc2926a02d4819e771eb18df8cc5e8120e80d4da9a00dc5419b07d4c67220895|
|R|buggy_24.sol:603|records|67752ea17725fdf910124558b448965e7a9478d3509e2e2bed5e4fe9359b8ac3|
|R|buggy_24.sol:620|records|d4992669d5b84e89772f1a96ddce3d8abbc389f5a4bfdd751504d8dce31046de|
|R|buggy_44.sol:282|out|5a3ba584c12b02fd45be60d690984736aec3a36704cfc4fbe3716f18baa53163|
|R|spank_chain_payment.sol:174|result|fb9ff767395025afb989b3209b96e05f68becabe57ac3e80de853f57c76b8fbc|
|AC|buggy_24.sol:484|records|2536e13abf586058374adc721247526bd552ebc9dfd97662cd335acc05c17d8b|
|AC|buggy_24.sol:497|records|032fbd78293a5c0e6c6a007a7a60c61341f5878226a0b7916527ec79a3ec6b97|
|AC|buggy_24.sol:509|records|1befae2915f10cbb22a96faf871123cb74e874545fd4ea847fed4aaccc16cca5|
|AC|buggy_43.sol:162|out|e215076b432233f2e6d39b891b87077cb4e0fb8bc1319839d2b3922191fc299b|
|AC|rubixi.sol:72|balance|bdf6280be639984106343991a13d0856cf2a2c0e25f534010c61da49455ab5cf|

聚合循环9条：条件均纯比较；同一声明的真实body弱DEF已存在。9条都有到循环后读取的非自环事实并保留初始化定义；6条有非自环循环回传，3条memory bytes通过分析自事实体现回传（没有给模型加自边）。前驱union和弱GEN不KILL保留这些依赖，因此没有遗漏实际条件写或KILL的证据。**仅在当前基变量弱定义抽象内通过**，Slither真实条件合并原因仍未复现。详见aggregate_loop_residual_impact.json。

rubixi：真实条件无赋值/更新/delete/调用，body balance-=的READ/WRITE均已投影。冻结L1只处理_fee、payoutToSend；L2在其后独立加hub边，不把条件事件送回RD。F1/F2/F3完整L1 audit及5773条DATA_DEF_USE端点/key/属性相同。真实历史0.4.15的条件WRITE成因仍未知，本轮未重跑该文件。详见rubixi_residual_impact.json。

没有把缺边写成模型信息等价，L2缺少关系仍可能影响消息传播。未证明完整字段敏感storage alias语义，也没有把未解释事件强改为convention。

附加独立pickle读取被自动审批拒绝，理由是反序列化可能执行代码；该动作未重试或绕过，改用冻结JSON事实和图文件SHA。另一路此前完成的正式cli verify通过16图/20schema，日志独立保存，不用未执行动作冒充验收。

### 53.7 测试、不变量与绑定

- 新增84测试：alias17、bare16、category28、targeted14、shape9，全部通过。
- 全部v2：1159 passed，8条既有warning，60.97秒（进程61.66秒）。
- 旧DDG＋graph_utils：223 passed，29条既有warning，3.09秒（进程3.65秒）。
- 合计1382 passed、0 failed、0 skipped；warning仅既有DGL/distutils和NetworkX gpickle弃用。
- cli verify：4任务16图20记录schema通过，验证模型构造0、模型前向0、训练0。
- 写文档前原11211个跟踪文件SHA全部相同；最终只向3份文档追加，11208个其余旧文件不变，3份旧字节前缀不变。9个选定旧报告/seal输入SHA再核对；token/标签/折资产由原store/manifest验证器核验。
- 独立审阅与测试并非全数据逐条人工图边证明。原512/111人工边表未代填，原Oracle结果未改。

最终categories/validation.json及seal：
selection SHA 94e545c3a56c41b9fa1d3bc967af6b928c79a2c2edd5bd0126a801420255c678；
decisions SHA b40a967a0dd9d27b65c4c1dbc2fb75440d2f2a163357b4c7c2ea6637008e21a5；
categories SHA 247a2379a3d61a27f71edcfcaf3c1aa798d8f521345337c2b63ab11e3d0c20cd。

### 53.8 命令、产物与停止点

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2

python -B -m scripts.DFG.dfg_v2.slither_category_audit validate \
  --selection scripts/DFG/experiments/artifacts/dfg_v2/prompt6d2_v1/categories/selection.json \
  --decisions scripts/DFG/experiments/artifacts/dfg_v2/prompt6d2_v1/categories/decisions.json \
  --categories scripts/DFG/experiments/artifacts/dfg_v2/prompt6d2_v1/categories/category_decisions.json
python -B -m scripts.DFG.dfg_v2.cli verify \
  --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

实际生成命令：
slither_category_audit prepare --alignment <alignment_v4_r2/report.json> --output <O>/categories；
slither_alias_audit --alignment ... --output <O>/alias_identity_audit_r2；
slither_bare_audit --alignment ... --output <O>/bare_audit。
O即scripts/DFG/experiments/artifacts/dfg_v2/prompt6d2_v1。目录已经存在，生成器拒绝覆盖，不能原地重跑。

手写入口参数：--trusted-compilers <prompt6c_v1/trusted_compilers_complete.json> --output <新目录>；
两种受限retry另需--failed-report <原失败report.json>。实际批次为probes、probes_retry1、probes_shape_supplement、probes_shape_retry1。默认runner现在选择合法修正源，未来新批次不是原失败attempt的逐字重播。

新产物在O保留before快照、执行源、全部成功/失败报告、全事件审查、直方图、旧未决followup、两类impact、测试XML/log与final_acceptance。沿用仓库惯例：运行原件留WSL本地，代码/fixture/可读报告及三文档进入本地提交。

本轮停止，不开始6e/7/8、不训练、不push。下一步可基于同一graphs_v2_r1进入Prompt7接入；本轮没有声称已经实现或执行它。


## 54. 2026-10-26 Prompt 7：冻结图上的嵌套训练接入与显存门槛停止

修改AI：Codex。开始HEAD 44f714c，dfg-v2；用户要求读取更新Shared Context和Prompt7，方案替代必须先征求意见。已pull --ff-only确认已最新。以下为本轮详细实施记录，历史正文不变。

### 54.1 方案选择、范围和依赖

### 54.1. 先读后写：依赖与最小适配

|原依赖|不兼容点/核验结果|本轮处理|
|---|---|---|
|paper_run.py::fit_variant|paper train/val、CV validation评分、只审计DATA_DEF_USE|复制到experiment/trainer.py，头部记录源SHA；保留Adam/OneCycle/每轮单step/post-update eval/无权CE；切换三部分监督和全部v2关系审计|
|paper_runtime.Supervision|无v2辅助节点约束|复用已完成DfgV2Supervision，保留原HGT前向；env_source不监督、不池化、不输出预测|
|graph_schema_and_support|原reflect_graph，只有train/val|experiment/support.py用v2 materialize，按三个文件分区统计全部canonical|
|gradient_audit|只有DATA_DEF_USE|逐canonical统计四种正向及显式REV_*的msg/att梯度，训练有边与仅保留集有边分开|
|checkpoint.StopMonitor/save/restore/snapshot|通用ddg-controlled-v1适用；paper_checkpoint写死协议不适用|包装通用checkpoint，绑定协议/角色/图/标签/折/初值/schema/profile/reducer；不改原文件|
|model_validation.capture_model_input|env_source和REV_*可确定序列化；不会自行记录reducer|复用，补外部binding，测试特征/标签/字典/掩码/实际边不一致被拒绝|
|stage_f.initialize_pair|要求同节点类型及state_dict键，无法直接处理env_source|新initialize_family按节点名和canonical对齐；保存未经训练初值|
|RECON §5与历史task.json|合约、节点学习率不同|读取各任务已绑定config，不统一覆盖；constructor/fit种子规则保留并明确扩展seed公式|

源训练器文件SHA：babbc0fb0f3c040bcee1282973a01745d183a5fc47ffe650077d51daed20d3e0。
HGT源码、DDG分析器、tokenizer、原训练脚本、图、标签、折、旧plan/seal均不修改。

### 54.2. 用户明确批准的两处选择

1. 初始化要求存在“所有同名共同参数相等”与“新增行按各剖面整块Xavier范围”冲突。用户批准后者：**与G0共有参数逐张量完全一致**；新增关系使用独立语义随机数，按各自完整关系库的Xavier范围缩放。新增关系在两个增强剖面间可能不逐位相同，不能宣称完全相同。env_source同名参数仍可跨G3/G3R相同。初始化版本为dfg-v2-semantic-family-own-bank-v1，独立于协议版本。
2. 文档“仅8次训练”与CPU两次/GPU一次各3轮等价性检查冲突。用户批准三次短检查单列为数值验收、不计正式实验；先CPU等价性，再G3R显存门槛，再GPU历史对照及其余pilot。**显存门槛失败后停止全部后续GPU运行**。实际只完成两次CPU短检查，GPU历史对照未执行。

完整固定任务图前向会计算保留文件的表示；严格隔离的是监督行/目标/损失及选best。没有跨文件边，outer_test.targets/forward只在训练完成、last保存后调用。没有把全图前向伪称为只前向训练子图。

### 54.3. 新文件与实现

新增experiment/下：__init__.py、protocol.py、support.py、init.py、checkpoint.py、resources.py、trainer.py、run.py、equivalence.py、README.md。
新增tests/下：test_experiment_protocol.py、test_experiment_init.py、test_experiment_trainer.py、test_experiment_run.py、test_experiment_resources.py。

- run支持plan/execute/verify/select/summarize；仅合成测试API允许CPU，正式CLI固定CUDA。
- plan只读核验store，绑定代码、包版本、图/特征/标签/折、配置及逐任务未训练初值；不重采样。
- 单进程锁与单模型GPU执行；每个job恢复原fit seed。成功收据核验复用；失败保留完整attempt，显式--retry从同一初值重跑整次fit。
- verify检查实际checkpoint payload和sidecar、权重摘要、binding、best/last epoch，预测逐文件/原节点身份与冻结真值核对，再独立重算指标。不能仅检查CSV行数或指标自洽。
- select只读内层预测；summarize必须有封存selection。只有fold0/不完整候选的pilot不可触发补种子，不作F1改善结论。
- GPU显存0.5秒采样并在同步检查点核验；当前采样失败拒绝使用旧读数。资源检查不会降配或切CPU。

### 54.4. 冻结图、划分和初始化

最终store仍为graphs_v2_r1/store.json，SHA：
ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4。
cli verify通过4任务、16图、20记录schema；该核验不构造HGT、不前向、不训练。6d.2有界残留和既有范围限制继续保留。

|任务|inner_train/inner_val/outer_test文件数|G0/G3R参数量|G0/G3R canonical数|G3R训练新增关系边数（含REV）|
|---|---|---|---|---:|
|重入合约|90/23/29|4,526,962 / 5,283,380|165 / 233|23,060|
|重入节点|50/13/8|4,371,010 / 5,111,012|146 / 212|16,040|
|访问控制合约|72/19/23|4,510,546 / 5,299,796|163 / 235|15,032|
|访问控制节点|40/11/6|4,428,466 / 5,217,716|153 / 225|12,070|

合约initial_lr/max_lr/div_factor/weight_decay = 0.0005/0.01/20/5e-6；
节点为0.0002/0.005/25/0。共同：OneCycle总50步、final_div_factor=1、cycle_momentum=true、最多50轮、patience7、delta0.001，strict-min inner loss best。完整有效配置在plan与prepared中。

种子：constructor=10000+fold+(合约1000)+100000*(seed-1)，fit=constructor+1000000。当前seed1。每组G0共有语义参数摘要相同，G0不被改写，独立新增参数不依赖家族构造顺序/候选子集。

### 54.5. 实际测试与数值对照

|检查|结果|
|---|---|
|新增初始化|25 passed|
|新增协议/支持|33 passed|
|新增训练器/checkpoint|37 passed|
|新增runner|14 passed|
|新增资源门槛|4 passed|
|全部v2|1272 passed，8条既有warning，118.64s|
|旧DDG + graph_utils|223 passed，29条既有warning，4.66s|
|总计|1495 passed，0 failed，0 skipped|

警告为已有DGL/distutils和NetworkX gpickle弃用提示。初始化初次fixture遗漏TREE_SITTER_LIB_DIR曾出现invalid ELF设置错误；使用现有已记录库路径后通过，未安装依赖/更换解析器。

合成20文件完成plan→execute（2轮CPU）→verify→select→summarize；包括拒绝select前summarize、成功复用、失败保留/显式重试、payload/标签/身份/输入篡改、三分区mask、辅助节点排除。node/contract小图原/新引擎3轮损失≤1e-6，最终权重逐位相同。

真实R合约fold0 CPU对照使用历史113/29 paper划分，两引擎同初值、同fit seed、50步调度仅运行3轮；**每轮train/val损失最大绝对差=0.0**。这是一项数值检查，不是nested实验结果。历史未训练初值文件SHA 2f5c51836a12499cc0884f15431c5f87240285039ccaf79c33910834414814fe，tensor SHA 43ea285456a411190eaeaa46cf9bc1a03b0e5a0345efcfbf0bcc2228fdd57504。CPU best/last重载logits逐位一致。

### 54.6. GPU探针及停止原因

独立plan有8个job：四任务fold0，G0/G3R，seed1。唯一启动：
reentrancy_contract/0/1/G3R。

- 完成epoch0（第1轮），history中的轮耗时23.5301秒。
- Resources监控区间56.2470秒，包含GPU搬移/检查点/同步与采样等，不能把它当每轮纯训练耗时。
- peak allocated：3299.8477 MiB；peak reserved：3536 MiB。
- 整卡最低空闲：**12 MiB**；76次采样，采样错误0。
- epoch0后同步检查触发MemoryGateError；未报告CUDA OOM，未自动改模型/图/训练配置。
- 保留partial best.pt/best.json、history、binding、监督清单、资源与failure/started记录。没有last.pt、完整result或成功receipt；不能使用该partial best作为正式成绩。
- 外部只读监控也观察到16 MiB；尝试发送SIGINT前进程已自动退出，未实际发送任何信号/关闭其他程序。随后显存已释放。
- 0/8成功fit，1个失败attempt，0次重试；其余7个未启动，GPU三轮历史对照未启动。
- 每新canonical的GPU第一轮梯度明细在原实现完成fit后写出；本次提前停止未持久化完整梯度审计，不能宣称GPU全部新关系已通过非零梯度验收。CPU小图梯度集成测试已通过。

因此本轮没有8次F1比较结论，也没有依据更新150次主矩阵的可靠耗时估算。

### 54.7. 待用户决定的资源方案

模板中的选择保留，但不能假定一定有效：
- 关闭不需要的GPU程序后，明确授权从同一初值重试失败fit。Codex不会关闭用户程序。
- allocator的max_split_size_mb选项需先核实该旧PyTorch版本支持。对本地1.8.1的五个CUDA/c10库只读检查，未检出该选项或PYTORCH_CUDA_ALLOC_CONF字符串；这不是完整支持性证明，不能承诺设环境变量就有效。本轮未设置/升级。
- 每job独立进程有助于释放跨job上下文；本探针已经在独立execute进程且只有一个fit，因此它不能单独解决首次探针的固有峰值。
- 更大显存的兼容GPU可保持模型配置；迁移环境仍需另行验收。
- 混合精度、降维、减少层数/删边/采样会改变模型或数值，不属于本轮自动补救。

Prompt 7尚未全部验收；未经用户选择，不重试、不开展Prompt 8。


### 54.9 命令、产物、原件及停止点

O = scripts/DFG/experiments/artifacts/dfg_v2/prompt7_v1/。
其中before_tracked.json、store_verify.log、plan_acceptance.json、v2_tests/legacy_tests的log/XML、cpu_equivalence/、pilot/、gpu_probe.log、allocator_option_probe.json均保留在WSL。

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2

python -B -m scripts.DFG.dfg_v2.cli verify \
  --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py

python -u -B -m scripts.DFG.dfg_v2.experiment.equivalence \
  --manifest scripts/DFG/experiments/artifacts/paper_kfold/overall_cv_v1/prepared/reentrancy_author_contract/fold_0/task.json \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt7_v1/cpu_equivalence --device cpu

python -B -m scripts.DFG.dfg_v2.experiment.run plan \
  --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json \
  --tasks reentrancy_contract,reentrancy_node,access_control_contract,access_control_node \
  --profiles G0,G3R --seeds 1 --folds 0 \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt7_v1/pilot

python -u -B -m scripts.DFG.dfg_v2.experiment.run execute \
  --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt7_v1/pilot/plan.json \
  --only reentrancy_contract/0/1/G3R
~~~

上述输出已存在，不可覆盖。未经用户决定不加--retry。正式verify会因8个job未完成而拒绝完整验收，这是正确行为；只读verify(require_complete=False)可汇报进度。

只向三份记录文档追加；原11233跟踪文件写文档前SHA均不变，最终核验另存。代码/README/本报告/三文档本地提交；运行原件不加入Git，不自动push。


本轮实际新增9个experiment Python文件（含空__init__）、README与5个测试文件；另新增PROMPT7_REPORT.md并追加三文档。语义分析/消息传递/数值训练规则未改变。CPU诊断成功和GPU失败不混计为8个正式结果；失败best不进入任何主统计。修复期的fixture环境错误、标签格式测试收紧与内部审查发现的预测/checkpoint验收缺口均在最终测试前解决，没有修改已封存图或旧模型代码。


## 55. 2026-10-26 Prompt 7b：共享投影接入与 CPU 数值验收（Codex）

本节详细记录实施、批准选择、失败证据与停止原因。

日期：2026-10-26。实施、审查、测试与记录 AI：Codex。
基线：`dfg-v2@60aa23e`；已读共享上下文与更新后的 Prompt 7b，执行 `git pull --ff-only origin dfg-v2` 确认最新。

### 1. 结论与停止位置

**共享投影代码接入及回归测试完成，但 CPU 数值验收未通过；Prompt 7b 尚未全部完成。GPU 对照、显存探针、8 次 pilot 和 Prompt 8 均未启动。**

四组 mean 对照的初始逐层输出和 logits 逐位一致，逐参数梯度通过用户批准的门槛；但三轮 train/inner-val 损失差都超过原定 1e-6。随后 R 合约 G0 的 nonempty_mean 虽前向逐位一致，一个 query 权重梯度超标，按门槛停止，未训练该组，也未运行最后一组。

实际完成的是 **8 次 CPU 三轮数值诊断 fit（4 对，24 epoch）**，不是要求的 8 次 GPU pilot。后者为 0/8。代码测试 1366 项 v2＋223 项旧 DDG/graph_utils＝1589 passed，0 失败/错误/跳过，其中新增94项；测试通过不等于真实数值验收通过。

### 2. 实际修改文件与理由

- `hgt_layer.py`：新增 `HGTLayerSharedProjection` 和 `HGTLayerSharedProjectionNonEmptyMean`。直接继承构造器；每层每种节点类型只计算一次 k/v/q，再在各 canonical 中复用。关系 einsum、attention、聚合、残差、dropout、norm 保持原顺序。源码结构对照测试约束除投影放置外的 forward。原 `sco_models/model_hgt.py` 不改。
- `model.py`：新增 `layer_impl=original|shared_projection`，默认仍为 original；校验字段与实际层类相符。参数名/形状、构造时 RNG 均保持并有测试。
- `experiment/init.py`：记录 layer_impl，拒绝不同实现混在同一个初始化家族；语义共同初值算法不变。
- `experiment/checkpoint.py`、`trainer.py`：绑定实现，拒绝跨实现恢复；新增配置检查和结果字段，Adam/OneCycle/早停/best 数值循环不改。
- `experiment/run.py`：新增计划参数 `--layer-impl`，写入 plan/config/job/prepared/initial/receipt；旧文件缺省字段仅解释为 original，不修改或重封历史产物。
- `experiment/projection_validation.py`：独立 CPU/GPU 数值验收入口。复用 trainer.fit、冻结初值和划分，记录逐参数误差，拒绝 NaN/Inf、轮号错误和相互矛盾的汇总；资源记录覆盖 setup/fit/异常/退出。GPU 路径本轮未执行。
- 新增3个测试文件：`test_shared_projection.py`、`test_layer_impl_binding.py`、`test_projection_validation.py`；更新 experiment/README.md、本报告及三份实施记录。

没有修改 DDG 语义、tokenizer、原 HGT、图/特征/标签/fold、模型超参数或冻结训练规则。共享投影的数学定义等价，不代表浮点反向或多轮优化轨迹逐位相等。

### 3. 用户批准的选择与原失败证据

1. 用户明确要求执行更新后的 Prompt 7b，因此按第1部分实现可选共享投影层，保留 original 与全部历史批次。
2. 文档未定义“最大相对梯度差”的分母。用户批准按每个参数张量计算 `max(abs(new-old))/max(max(abs(old)),max(abs(new)))`，并另外记录逐元素相对差。两边都为零时比值为零，不用人为的大 epsilon 隐藏差异。
3. 小图纯相对门槛出现16项失败、25项通过；失败参数为近零 key bias，绝对差约1e-10～1.9e-9。原日志保留在 `shared_projection_original_gate.log`。用户随后批准固定公式：

```text
max_abs_gradient_difference <= 1e-8 + 1e-5 * max(max_abs_old, max_abs_new)
```

真实数据开始前已冻结上述公式。前向仍须 torch.equal，CPU三轮损失门槛仍为1e-6，GPU对照为1e-4，整卡最低空闲显存为100 MiB。本轮没有因真实结果失败继续提高这些阈值。

### 4. 真实 CPU 验收结果

| 任务 | 剖面 | reducer | 三轮最大损失绝对差 | 结果 |
|---|---|---|---:|---|
| reentrancy_contract | G0 | mean | 2.92062759e-06 | 轨迹门槛失败 |
| reentrancy_contract | G3R | mean | 7.03334808e-06 | 轨迹门槛失败 |
| access_control_node | G0 | mean | 8.82148743e-06 | 轨迹门槛失败 |
| access_control_node | G3R | mean | 2.31862068e-05 | 轨迹门槛失败 |
| reentrancy_contract | G0 | nonempty_mean | — | 梯度门槛失败，未训练 |
| reentrancy_contract | G3R | nonempty_mean | — | 此前门槛失败，未执行 |


所有已执行的5组静态对照，逐层输出与最终 logits 都逐位一致。四组 mean 梯度通过；R/G0/nonempty_mean 的失败参数是 `gcs.0.q_linears.7.weight`：绝对差1.5931533425828093e-8，梯度尺度2.279119689774234e-5，允许差1.0227911968977424e-8，张量相对差0.0006990214。因此在静态阶段停止，不能声称“所有梯度通过”。

四组 mean 每边各跑3轮，保留50-step OneCycle、patience7/delta0.001、原任务学习率、固定 nested fold0 和 fit seed；每边都从同一冻结未训练初值启动。8次诊断均完成 best/last 保存及 CPU 重载，logits 逐位一致。未使用诊断 F1 选择模型或宣称改善。

首个 AC/G0 的初版静态检查覆盖全体节点两层输出及监督行 logits；后来补充全部7710个节点的最终 logits，仍逐位一致，见 `first_full_forward_check.json`。没有重训，也没有覆盖原失败记录。补充脚本第一次因 PYTHONPATH 缺失在导入时退出，保留日志，显式项目路径后成功。

首组之后只收紧验收脚本的非有限值、历史身份和异常资源校验，并扩大静态 logits 覆盖，不改模型与 fit 数值规则。四组 mean 均完整收集，未选择性丢弃失败；nonempty_mean 静态失败时停止其训练和最后一组。报告生成脚本曾有一次 Python 引号语法错误，未写入任何报告/历史文件；随后直接按最终 JSON 生成记录，不影响计算。

### 5. 已排查的原因与结论边界

AC/G0 的只读证据见 `ac_g0_diagnosis.json` 与可复跑脚本：初值 digest 都是 `d03020d8...cb83`；三分区监督清单、optimizer_schedule、最终 Adam 参数组/step、标准化 scheduler 一致。binding 只在 layer_impl 和对应 config digest 上不同。未发现错图、错初值、错标签、错划分或优化器配置混用。

首次 backward 最大梯度绝对差2.9802322387695312e-8；362个参数中20个依靠绝对容差项通过。第三轮后265个参数张量有差异，最大参数差8.354708552360535e-4，位于 `gcs.0.q_linears.7.weight`。共享投影改变反向累加顺序，近零梯度可改变相对大小或符号；Adam 的 eps=1e-8，可能放大这种差异。这与观测相符，但没有逐步梯度/参数轨迹，不能证明它是唯一原因。

初始前向一致不能推出多轮训练满足1e-6；预测类别暂未变化也不能替代门槛。不能把这些数字直接解释为 DDG 标签/构图错误，也不能宣布整个实现已经通过等价性验收。

模板背景中“不是 v2 关系本身的代价”表述过强：重复投影可以优化，但新增关系仍有关系变换、attention、中间张量和参数成本。本轮未测共享实现 GPU 峰值，不能承诺已解决4GB显存问题。此处只记录分析，不擅自更换设计。

### 6. 测试、不变量与未执行事项

- 新增94项通过；完整v2 1366 passed（8条既有警告）；旧 DDG/graph_utils 223 passed（29条既有警告）；合计1589，0失败/错误/跳过。警告为 DGL/distutils、NetworkX gpickle 等既有弃用项。完整日志/XML留存。
- 允许修改范围外11061个已跟踪文件摘要一致；三份文档旧正文保留，只追加。旧 Prompt7 plan/seal/失败 attempt 保留，不在旧 plan 上切换实现或 retry。
- 固定图 cli verify 通过：4任务、16图、20个已记录 schema/model-construction；本次 verify 不构造模型、不前向。最终图仍为 `graphs_v2_r1/store.json`，SHA `ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4`。
- 未执行：nonempty_mean 两组三轮轨迹、最后一组静态对照、AC节点GPU历史对照、GPU新旧实现对照、R合约G3R显存探针、8次pilot、Prompt8。新pilot plan未封存；没有新的GPU峰值、完整梯度验收或可靠的Prompt8 GPU耗时估计。
- 没有实施第二级端点投影、批次化、AMP、降维/删边、优化器修改、依赖升级，未关闭用户程序。

AC节点历史记录已核验存在：51 train/6 val、constructor10000/fit1010000、原HCG与未训练初值；不能用本轮 nested 40/11/6 去比较历史损失。相关诊断代码已准备，但未真实运行 GPU。

### 7. 实际命令与产物

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2

python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
python -B -m scripts.DFG.dfg_v2.cli verify \
  --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json

python -u -B -m scripts.DFG.dfg_v2.experiment.projection_validation cpu-case \
  --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt7_v1/pilot/plan.json \
  --task access_control_node --profile G0 --reducer mean \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt7b_v1/cpu/access_control_node_G0_mean
```

上述输出已存在，不能覆盖；复查优先读取已有证据。其余实际 CPU 命令及顺序见 `run_cpu_remaining.py` 和日志，遇静态失败即停止。

产物：`scripts/DFG/experiments/artifacts/dfg_v2/prompt7b_v1/`。包含 cpu/、测试XML/log、批准选择、源码摘要、全输出补核、只读诊断、store_verify、final_acceptance。运行原件留 WSL，不写入 C 盘临时目录；代码和记录本地提交，不自动 push。

建议下一步先针对固定初值做一步梯度—Adam 更新追踪，定位数值分叉，再由用户决定保留严格门槛或修订新的验收协议。未经批准不改 eps、不调高损失阈值、不推进 GPU。本轮停止在 `implementation_tests_passed_cpu_numerical_gate_failed`。


## 56. 2026-10-26 Prompt 7b.1：float64严格门槛诊断与保留失败（Codex）

日期：2026-10-26。实施、复核、测试和记录 AI：Codex。
基线：dfg-v2@c079e3ac934111a8e1ac8777a46fd3d716e3eeec。已读取更新后的§4.1与Prompt 7b.1，执行git pull --ff-only origin dfg-v2，结果Already up to date。

### 1. 结论与停止位置

**新增float64验收工具和回归测试完成；本轮数值验收未通过，Prompt 7b.1整体未完成。**

DGL 0.6.1 CPU支持本轮要求的float64操作。正常实现的小图前向输出逐位一致；但严格的纯相对梯度门槛在数学梯度为零的key bias上失败。按照文档“任何一项不满足：停下报告，不放宽门槛”，正式预检在第一个mean/use_norm=True案例停止，未启动6组真实图、三轮float64训练、GPU噪声重复、GPU历史对照、显存探针、8次pilot或Prompt 8。

代码回归为1393 v2＋223旧DDG/graph_utils＝1616 passed，0失败/错误/跳过；其中新增27项是子集，不能重复相加。**这些测试确认验收工具正确拒绝失败，不表示原/新HGT通过了规定的数值门槛。**

### 2. 新建和修改文件

- 新建experiment/precision_validation.py：独立CPU-only float64小图预检；执行原始公式，不引入绝对容差、不跳过bias。记录全参数梯度、前向差、权重身份、环境与源码SHA；输出拒绝覆盖、首个失败停止。
- 新建tests/test_precision_validation.py：27项检查，覆盖阈值边界、非有限值、dtype/shape、None梯度、近零相对误差失败传播、漏关系负例、拒绝覆盖与停止顺序。
- 新建本报告；仅向PROGRESS.md、HANDOVER.md、docs/training_changes_2026-10-07.md追加记录。
- 没有修改hgt_layer.py、model.py、trainer.py、优化器、旧projection_validation.py、DDG、tokenizer、图、标签、fold、历史plan/seal/checkpoint。PROMPTS.md未改。

本轮没有替代方案的实施或新的阈值批准。故障注入只作用于隔离诊断图，生产模型不包含故障注入。

### 3. 严格公式与正式预检

前向：maxabs(new-old) <= 1e-12。
梯度：maxabs(new-old) / max(maxabs(old), 1e-30) <= 1e-10。
分母按文档的参考梯度old计算，不使用上一轮的双边尺度，不添加atol。
三轮轨迹1e-9门槛未修改，但本轮未进入该阶段。

小图固定seed114、CPU threads2、8维/2head、dropout=0；先构造float32权重再.double()，两份模型state_dict完全相同，特征float64。包括共享投影的多canonical、同关系名不同类型端点、空关系、纯源/纯目标类型；执行edge_softmax、v_dot_u、u_mul_e/sum与multi_update_all。无optimizer、无训练epoch。

| 正式mean/use_norm=True预检项目 | 数值 |
|---|---:|
| 各节点类型前向最大绝对差 | 0，torch.equal全部为true |
| 全参数最大梯度绝对差 | 1.5265566588595902e-16 |
| 唯一未通过的参数 | k_linears.0.bias |
| 该参数maxabs(Δg) | 2.7647155398380363e-18 |
| 该参数maxabs(g_original) | 2.076247160309741e-17 |
| 该参数maxabs(g_shared) | 1.7997756063259374e-17 |
| 严格相对差 | 0.13315926892950392 |
| 规定上限 | 1e-10 |
| 状态 | failed_static_gate |

独立小图单元测试还检查mean/no-norm和nonempty_mean近零bias被拒绝的真实行为；这不表示剩余真实图任务通过。主预检没有在失败后进入下一验收阶段。

### 4. 为什么不能据此判定模型实现错误

对同一canonical、目标节点和attention head，key线性层的bias经过关系矩阵后，对该目标所有入边的attention logit增加同一个常量。softmax满足softmax(z+c)=softmax(z)，因此这个bias的精确梯度为零。浮点相消留下约1e-17的残差；两份残差只差约1e-18，相除仍可得到0.13。double减小绝对误差，却不能保证相对于“应为零的数值残差”的比值趋于零。

模板中“任何float64门槛失败就说明不是舍入、而是实现问题”的推断过强。同样，小图前向一致和很小的绝对梯度差不足以证明全部真实图、训练轨迹或GPU行为正确。

本轮仍按原阈值判为失败，没有排除近零参数、没有因负例检出而宣布全部等价、没有把上一轮四组float32轨迹重新判为通过。

### 5. 人为漏关系负例与诊断测试修复

只在一次性诊断图的multi_update_all之前将指定canonical的v消息乘0。节点、关系列表和聚合槽位不变，模拟遗漏该关系消息贡献；退出作用域后恢复，原模型源码与初始权重不改。

| reducer | 最大前向差 | 未通过的非bias梯度张量数 |
|---|---:|---:|
| mean | 0.06951759444847261 | 9 |
| nonempty_mean | 0.10319109526590353 | 9 |

两组均同时被前向和梯度门槛拒绝，证明可检出这一指定的逻辑缺陷，不能据此推断能检测所有错误。

最初故障注入直接移除multi_update_all中的关系，造成nonempty_mean的stack槽位与mask不一致；首次新测试23 passed、1 failed，日志保留。修正仅限诊断注入：保留槽位并抑制消息。关键断言未改、未删、未xfail，最终27 passed。第一次正式小图失败也保留；最终工具另建small_preflight_final记录相同严格失败，不覆盖历史。

### 6. 后续真实图接入约束（本轮未实施）

只读复核发现，未来float64诊断需要显式处理以下问题，不能关闭原校验：

1. 冻结图token为NumPy float32数组；model.double()不会转换DGL inp。model.py和原model_validation.py仍检查它与冻结token的dtype和值完全一致。
2. 原节点/合约forward的hiddens使用未指定dtype的torch.zeros，诊断须保证中间dtype一致，退出后恢复环境。
3. trainer校验初值tensor digest；转换后的float64 digest不能冒用原float32初值，须同时保留冻结源身份与诊断转换身份。
4. 文档提到的experiment/equivalence.py当前只允许重入合约；访问控制节点已有历史核对入口是projection_validation.py::run_gpu_diagnostic。

本轮未改这些接口，未转换真实图token，未生成新的float64训练初值。后续适配需要先确认，不能弱化生产输入绑定。

### 7. 测试、身份与未执行项目

- 新测试：27 passed，4条既有DGL/distutils弃用警告，5.60s。
- 全v2：1393 passed，8条既有DGL/NetworkX弃用警告，93.01s。
- 旧DDG/graph_utils：223 passed，29条既有弃用警告，3.42s。
- 11251个旧跟踪文件（三份可追加文档除外）SHA一致；上一轮prompt7b_v1的164文件SHA一致；三份文档旧正文仅追加。
- graphs_v2_r1/store.json SHA仍为ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4。本轮没有重构图或重跑全图验收，摘要检查不等于新的图语义证明。
- 新增optimizer fit=0、真实图float64案例=0、GPU运行=0、pilot完成=0/8。没有新显存峰值、GPU噪声值、训练耗时估计或F1比较。
- P7b旧失败未覆盖/重新改为通过；P7旧失败attempt未重试。本轮不启动Prompt8，不自动push。

### 8. 命令和产物

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2

# 原首轮命令；目录已存在，复跑需指定新的空目录。
# 预期退出码1代表严格验收失败，不是训练成功。
python -u -B -m scripts.DFG.dfg_v2.experiment.precision_validation --output scripts/DFG/experiments/artifacts/dfg_v2/prompt7b1_v1/small_preflight

python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests/test_precision_validation.py
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

产物：scripts/DFG/experiments/artifacts/dfg_v2/prompt7b1_v1/。
包含small_preflight及small_preflight_final、fault_injection.json、small_probe初次失败和最终测试日志/XML、v2/legacy日志/XML、冻结文件及旧产物摘要、final_acceptance.json。
最终主预检acceptance SHA：dd10f2c786164961110ec27ac17751ae6223257d982991ef963868a2b1a22e1b。
故障注入证据SHA：7b9f97b6c76e75ed5ed9af85cf719e3666f917c0585f3d75deb930d33e1126b0。
运行产物保存在现有WSL工作树，未转存C盘。

### 9. 尚待用户决定的建议

建议事先固定float64混合绝对/相对误差规则，例如maxabs(Δg)<=1e-12+1e-10×maxabs(g_original)，保留全部参数原始纯相对误差和漏关系负例。**仅为建议，本轮未采用。** 再为真实图设计隔离、可审计的dtype转换，不改生产特征、模型或训练算法。确认后仍需完成六组真实图与GPU对照，才能决定是否推进8次pilot。

停止状态：strict_float64_small_gate_failed_tests_passed；不能称Prompt 7b.1全部完成。


## 57. 2026-10-26：Prompt 7b.2 全局梯度判据、真实float64诊断与CPU资源停止

实施、复核与记录AI：Codex。工作树ge-sc-llm-ddg-v11，dfg-v2，开始HEAD=a2957d6；先读更新§4.1/P7b.2、pull --ff-only已最新。本节只追加；详细数值/命令见scripts/DFG/dfg_v2/PROMPT7B2_REPORT.md。

### 57.1 授权选择与不变项

用户本轮模板直接授权G=maxabs(所有参考梯度)，逐张量门槛1e-12*G+1e-10*maxabs(g_ref)，参考近零者候选也须<=1e-12*G；纯相对差只报告。前向1e-12/轨迹1e-9不变。PROGRESS运行前已登记，不事后放宽、不排除bias。
隔离float64循环已获模板授权：生产float32构造/校验→深拷贝无损拓宽→双摘要；默认dtype正常/异常恢复。两种实现共用循环，结论不等于生产trainer的float64兼容认证。
既有HGT/model/trainer/model_validation/优化器/DDG/token、所有旧.py、图/标签/折及计划/产物不改。没有另行替换用户方案。

### 57.2 新文件与实现

新增experiment/precision_gate.py、precision_real.py、precision_gpu.py及三个对应test；新增报告，三文档追加。
gate保留旧raw判定并独立重算，缺失/非有限/异常拒绝，G=0/阈值边界有测试。
real绑定冻结初值/图/标签/split/seed/config；权重/DGL inp转换，NX token不变；逐层完整输出/梯度、监督行、RNG一致性核验。循环沿用Adam/OneCycle50step、train后eval inner_val；3epoch，无生产checkpoint/outer监督。
gpu需六CPU案例清单+seal并独立重算证据/源码/input绑定；GPU噪声门槛固定，最低100MiB/低于300提醒。pilot仍委托原fit与receipt。
审查发现noise汇总曾只信任checkpoint roundtrip标记，未查实际权重。已补best/last .pt及sidecar/model_input SHA/格式/绑定/epoch，13项篡改/缺失测试；这是新验收器纠错，不改训练。真实GPU未执行，CPU证据绑定源码未变化。

### 57.3 数值执行

小图旧strict失败保留，新判据通过（G=24.020718399476486），两个漏消息负例仍拒绝。
六静态最大梯度差依次R/G0 mean5.03142e-17、R/G3R mean1.00088e-16、AC/G0 mean1.69510e-16、AC/G3R mean5.55112e-17、R/G0 nonempty4.22853e-16、R/G3R nonempty1.24700e-16。所有层/logits逐位一致，diff/tolerance最高0.000253323，双端近零不一致0；12次静态forward/backward、0optimizer。
R/G0 mean原/共享3epoch各一次成功，train差0、val最高1.5543122344752192e-15；循环约68.88/26.20s不含构造，不作性能基准。
26身份核验后，原float32→64三轮最高差1.4534227625873086e-6；旧float32配对差2.9206275939941406e-6仍保留。不能以单例宣布全部GPU等价。

### 57.4 零梯度清单与额外取证

近零张量76/74/82/81/76/74，不只是key bias。逐项静态清单含拓扑/监督路径；不能仅据拓扑解释者标observed numerical zero。
完成3次no-grad前向：R/G0先按边、再按不同源；AC/G0一次。R额外14=4单源不变+10初始饱和，AC额外22=4单源+18饱和；非胜出源权重最高2.41e-13/1.20e-27。饱和近零非恒零。
AC/G3R取证约22.48s后按内存提醒主动终止，保留日志。其余4案例额外项动态解释未完，不能套用G0结论。取证0backward/0step，初值不变，与训练分开计数；zero_audit保存脚本/证据/attempt_inventory/resource_stop。

### 57.5 停止原因与未执行

轨迹R/G0 mean成功后，R/G3R mean在original执行期间-9；内核2026-10-26 04:43:42明确OOM killer，anon-rss7595332KiB≈7.24GiB；WSL7865MiB RAM+2048MiBswap。这是CPU内存，不是CUDA或数值失败。
original.json没写出，具体完成epoch无持久化证据不臆报，shared未开始；其他4对未启动。partial trajectory.json保留running现场，resource_failure.json绑定其SHA和coordinator/kernel证据，最终状态明确失败。
共2完整诊断fit/6完成epoch、1中断fit；无六案例CPU成功seal，无GPU/显存探针，0/8pilot，无新pilot plan/150fit耗时估算。按失败即停不跳过案例、不自动重试。
短暂WSL服务0x8007274c在释放内存后恢复；未重启/改WSL/关闭用户程序。宿主约16GiB，故障后free约4.14GiB，增加WSL资源须先确认Windows余量及用户授权。

### 57.6 测试、产物与历史保护

最终新138通过/4warning（gate53/real32/gpu53），全部v2 1531通过/8warning，旧DDG+graph_utils223通过/29warning；总1754，0失败/跳过，不重复加新138。warning均既有DGL distutils/NetworkX read_gpickle弃用。
命令：python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests；同命令路径scripts/DFG/tests tests/test_graph_utils.py。完整argv、XML/log见O/test_commands.json与*_tests_final.*；中间日志保留。
11,254旧非三文档跟踪文件、184旧7b/7b.1产物、固定store34引用SHA不变；16图/20schema不变。store SHA=ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4；三文档旧前缀单独核验。
O=scripts/DFG/experiments/artifacts/dfg_v2/prompt7b2_v1，运行原件留WSL。新代码/文档本地commit，未自动push，旧未跟踪产物不提交。

### 57.7 后续门槛

状态implementation_tests_passed_static_numeric_passed_cpu_trajectory_resource_stopped，非整体验收完成。
先确认资源方案并获用户同意，在新attempt重跑失败完整对/未执行案例，不覆盖旧证据、不叫epoch续训；四组额外近零解释待补。之后才CPU acceptance→GPU noise/history→显存探针→8pilot。本轮未放宽阈值、改hidden/layers/图、降精度或绕过原实现。


## 58. 2026-10-26：Prompt 7b.3 收窄CPU轨迹、完成GPU数值验收及pilot资源停止

实施、复核、记录AI：Codex。工作树ge-sc-llm-ddg-v11，dfg-v2，开始HEAD=07a0846。阅读更新§4.1／7b.3，pull --ff-only已最新。详细数值、命令、限制见scripts/DFG/dfg_v2/PROMPT7B3_REPORT.md。本节只追加，不改历史正文。

### 58.1 授权选择、审查与冻结范围

用户更新模板在执行前已授权：复用六静态及R/G0mean成功轨迹；只补AC/G0mean、AC/G3Rmean、R/G0nonempty三对；每2秒采RSS，>6.5GiB主动终止、记skipped_cpu_memory、不重试；R/G3R两reducer明确不运行；额外维度AC/G3R或R/G0nonempty至少一项完成。PROGRESS先登记，再执行，没有根据结果追加放宽。
数值门槛沿用7b.2：float64轨迹1e-9，GPU max(1e-4,3×original重复差)，历史重放1e-4，显存最低100MiB／低于300提醒。
没有替换文档方案，未另行扩大支持范围。审查只收紧证据：外部SIGKILL不可伪装成主动RSS跳过、实际数值失败优先保留、同名参数跨关系结构证明要覆盖全部相关关系、有限案例不能声称普遍数学证明。更新模板的近零说明不作为新的数值门槛。
hgt_layer.py、model.py、trainer.py、model_validation.py、sco_models／旧DDG、tokenizer、优化器和scheduler、图／标签／fold／旧计划/初始化/产物不变。未调整WSL内存、swap或系统设置。

### 58.2 文件与实现

新增experiment/precision_guard.py：仅允许三规定case，stdlib父进程＋独立precision_real子进程，绑定argv/cwd/输入/源码，启动前记录MemAvailable与swap，2秒采RSS，超限SIGTERM、10秒不退出再SIGKILL，保留采样与stdout/stderr。原始数值或执行失败不可转为skip；return -9仅当确有主动SIGKILL升级才可资源跳过。外部内核kill、监测错误按失败处理。实际仅SIGTERM，未强杀其他程序。
新增experiment/precision_policy.py：schema=prompt7b3-cpu-release-v1；新CPU清单及seal独立存放。重验六组raw静态、冻plan/seal/prepared/config/split/初值/sourcehash、成功轨迹raw输出；两策略skip区分prior_oom与not_run，无伪造argv/RSS；三受监护组必须有完整guard；缺失／非规定跳过／实际失败／覆盖不足拒绝。
precision_gpu.py仅新增6行新schema分派，旧无schema清单保持六静态＋六轨迹严格门槛；未知schema拒绝。
新增experiment/precision_zero.py：冻结NX／物化边、节点排序、canonical字典、训练可达路径与旧static SHA校验；没有模型构造、forward/backward/optimizer。共享k/q参数b类需全部相关关系满足单不同来源；c限末层目标q/a/norm，不误扩展到源k/v或全部env参数。
新增三个对应测试44／48／38=130项。新增PROMPT7B3_REPORT.md，本节与HANDOVER／PROGRESS追加，运行证据只写新prompt7b3_v1。

### 58.3 CPU执行与回退

AC节点G0mean原/共享各3轮成功，train/val最大差1.1102230246251565e-16，采样峰值RSS4.105278GiB。
AC节点G3Rmean原/共享各3轮成功，最大差2.5868196473766147e-14，RSS5.849632GiB。
R合约G0nonempty在58.07秒采样RSS6.953140GiB，超过6.5，脚本SIGTERM，return -15。总58.737s，未得到完整轨迹对，原partial保留，guard明确终止；非内核OOM／非数值失败，不重试。2秒采样不是严格硬内存配额，存在采样间超过阈值后被检测的余量。
本轮CPU完整fit4／12epoch、部分fit1；旧R/G0mean2fit只读复用；R/G3Rmean旧OOM失败保留，nonempty未尝试。新清单六行：成功3（含复用），内存策略/采样跳过3；通过AC/G3R覆盖条件，不能写成六轨迹全通过。
静态近零463个跨case张量观测：a198、b180、c18、d67。d只数值近零，可能初始饱和但未新增证明；旧动态证据原样引用。解释的是监督梯度，weight decay仍可能更新；不是463个独立实验。

### 58.4 GPU数值与历史重放

AC节点fold0，G0/G3R各original_1、original_2、shared三轮。两剖面original重复差均0，shared对两次原实现最大差分别7.62939453125e-6、3.5762786865234375e-7，门槛均1e-4，通过。
另1次GPU原实现历史paper配置与51/6划分重放，三轮train/val与历史逐项差0；该诊断不与nested划分混用，不称独立测试。
共7完整GPU诊断fit／21epoch，非pilot。重新核验原始history、seal/文件SHA、binding、配置、best/last磁盘文件与重载；gpu_execution.jsonl逐调用记argv/返回码/耗时。
G0原两次allocated920.462MiB／reserved1004，最低free999；shared561.415／608，free1367。
G3R原两次allocated1459.798／reserved1594，free413／407；shared850.383／946，free869。
历史重放free966。计时包含构造/设备转移/训练/评分/重载，不当作kernel性能对比。

### 58.5 新pilot计划与资源停止

独立pilot/plan.json、plan.seal.json封存8项（四任务、G0/G3R、fold0、seed1、shared_projection）。原fixed store16图/20schema检查通过；8组实际tensor_digest与旧Prompt7未训练初值相同，optimizer_steps=0、原fit_seed、图/支持/config/split一致，仅layer_impl标识不同；详情pilot_initial_alignment.json。
先执行reentrancy_contract/0/1/G3R，最多50epoch、原Adam/OneCycle/earlystop/best规则不变。第1轮训练与inner_val完成，存best，trainer.py:136资源check抛MemoryGateError：minimum_free66MiB<100。allocated1824.08642578125MiB、reserved2048、64采样无错误，资源计时44.327s。无CUDAOOM。
旧Prompt7原实现同case历史探针allocated3299.84765625、reserved3536、free12保留。共享投影峰值分配降低约1475.76MiB／44.72%，但整卡资源门槛仍不满足；外部/驱动占用不同，不能将整卡差异全部归因于这一实现。
只完成1个epoch，partial best、binding、model_input、history保留；无last/result/成功receipt。首轮gradient_history未到最终落盘，不推断完整canonical审计已通过。pilot_matrix_verification=0/8完成，其余7未启动，无自动retry／换CPU／降维／改图／关闭其他程序。
七次GPU诊断重载通过与未完成的pilot大图重载分开。没有本批可比较的完整F1，不做漏洞效果结论；150次Prompt8按任务时长估算缺完整fit，不从一轮外推，明确待办。

### 58.6 验证、不变量与记录

新130项包含于v2全量1661通过/8warning/97.44s；旧DDG+graph_utils223通过/29warning/3.09s，共1884，0失败/pytest跳过。warning为既有DGL distutils／NetworkX gpickle弃用，不改变依赖。定向中间测试日志保留。
命令：
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
实际命令/JUnit/log在prompt7b3_v1，CPUguard与GPUexecution记录完整argv。新代码在全量测试后冻结，没有为了GPU结果修改规则。
11264旧跟踪文件只允许三文档和precision_gpu.py变化，其余SHA相同；246旧诊断产物相同；固定store SHA ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4，三文档旧前缀保留。新运行产物留现有WSL，未删除历史数据。
final_acceptance状态cpu_policy_gpu_numeric_passed_pilot_memory_stopped；probe_stop_evidence绑定失败文件，完整矩阵明确未验收。按共享上下文本地commit，不自动push。

### 58.7 未执行与下一步边界

本轮到显存门槛即停：不运行剩余7pilot、不开始Prompt8／150次、多seed、其他五类或新关系/模型。
下一步需用户选择资源方案再显式新attempt。从同一未训练初值重跑，不称epoch续训。可评估非必要Windows GPU占用、单独授权allocator设置、或更大显存设备；本轮已经独立进程串行，不能再以此作为尚未做的优化。reserved−allocated约224MiB不是保证可回收量。不擅自混合精度/改维度/采样，不能以测试通过宣称资源问题已解决。


## 59. 2026-10-26：Prompt 7b.4 显存基线、归属澄清及新探针停止

实施、审查、记录AI：Codex。开始54f21b5，按更新模板pull --ff-only到c97d737，分支dfg-v2。先读§4.1及7b.4。完整报告scripts/DFG/dfg_v2/PROMPT7B4_REPORT.md；本节只追加，不覆盖旧数值验收或失败记录。

### 59.1 用户批准的选择及原假设纠正

用户明确同意：（1）原“进程外占用”更名为“PyTorch分配器之外的未归属占用估计”；原公式保留，另记基线、context前后值和近时间配对读数；（2）新策略每次--only一项、单独进程，外部串行调度；无策略的旧计划行为不变。先写PROGRESS/HANDOVER登记，再运行。
原因：旧resources缺少total，4096来自独立查询；peak reserved/min free不一定同时。P7b3前置used464/free3512与“首次任务前已经2GiB外部占用”不符。本进程CUDA/DGL/driver/lazy library不在Torch allocator内，也能进入差额。不得把本轮context1292倒扣旧记录或断言其他程序是唯一原因。
本轮只读WSL nvidia-smi没有计算进程；Windows另列dwm/Code/chrome等专用显存计数，不能跨计数口径求和。未替用户关闭程序，未修改驱动/系统设置。total-used-free=120MiB原样保留。

### 59.2 修改文件与实现逻辑

新增experiment/preflight.py：stdlib单GPU查询UUID/total/used/free并核验有限值；检查本进程CUDA未初始化；基线低于登记值写preflight_blocked并停止，查询异常写preflight_error并停止，不创建训练attempt。不成功时不偷偷降阈值。
初始化使用确定性1元素Torch CUDA tensor和1节点1边DGL CUDA graph，无RNG/HGT算术；同步释放并empty_cache后记录context差值。仅是阶段观测，不保证之后所有CUDA库都已初始化。
通过继承冻结Resources记录raw samples、allocator当前值、时间窗口、两种未归属残差；原0.5秒等待和100MiB合作式检查保留。summary锁避免采样线程与hash/count不一致，记录实际UUID并拒绝换设备。

新增experiment/resource_plan.py：--from-plan只读旧seal/plan/prepared/实际initial；_initial逐个核验optimizer_steps=0、task/fold/profile/fit_seed及tensor摘要。新计划仅runtime/git_head/resource_policy/resource_origin四个字段不同；只允许run.py及两个新资源模块在runtime变动，原计算变化即拒绝。不生成新初值，不创建新模型。
修改experiment/run.py最小接入：新plan强制--only；成功attempt核验复用；低基线记录独立于fit attempt；真正训练失败仍须显式--retry。preflight对象与磁盘收据、当前PID/job/plan/policy一致；context在构造CPU模型前落盘。成功/失败resources都带preflight、context、策略与PID。新增校验raw sample SHA/count/index/min/peak/公式和context身份，不接受错绑收据。
新增tests/test_preflight.py（41），test_resource_plan.py与test_preflight_integration.py（共23）；合计64。新报告及三份追加记录。HGT/shared层、model/trainer/resources原文件、DDG、tokenizer、图/标签/fold、优化器/学习率/早停一律未改。

### 59.3 新计划、输入与实际运行

新产物O=scripts/DFG/experiments/artifacts/dfg_v2/prompt7b4_v1，拒绝覆盖；旧P7b3 plan/seal/失败现场保留。
新pilot plan SHA e0ff577cd73f7fa1da841cf2f1fdd1e890ebc2ede27ac047cf369ff2db5c8344，8项与旧P7b3相同、shared_projection、fold0/seed1、原max50/每任务config。直接引用旧8份initial实际文件，source_plan_comparison逐项记录，不是重新初始化后只比较种子。
baseline_minimum_free_mib=3000，running_minimum_free_mib=100；旧图仍graphs_v2_r1/store.json SHA ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4。协议仍dfg-v2-nested-v1；inner_val选best，outer_test只计划最终评分，不混用paper_kfold。

先跑R合约G3R：baseline total4096/used450/free3526，通过3000。CUDA/DGL最小初始化后used1742/free2234，变化1292，Torch allocated/reserved均0。
训练peak allocated1824.08642578125/reserved2048，整卡minimum free76<100；60个采样、0错误，配对查询窗口0.202–0.378秒。原公式残差1972，减context观测后680；其中仍含基线570（used450+读数差120）及约110阶段差异，不将680全部叫其他程序。
退出后读4096/473/3503MiB。结合原始前后证据，更支持大量开销随本训练进程初始化和退出变化；不声称精确逐进程归属。

完成epoch0/显示第1轮，train_loss0.7187948226928711、inner_val_loss0.6839135885238647，epoch19.17s；guard42.999s，完整子进程119.563s。记录首轮学习率0.0005000000000000004与原OneCycle/Adam快照。失败为MemoryGateError，不是CUDAOOM。
partial best和sidecar保留；无last/result/成功receipt。梯度明细仅在正常结束后落盘，故首轮新canonical梯度验收本轮未完成；best/last重载及最终预测检查同样未完成，不用旧诊断通过代替。
pilot清点0/8成功、1失败、7未启动、0重试；严格完整矩阵verify应报错，另用require_complete=False如实清点，不把0/8叫验收通过。

### 59.4 历史公式重算与证据

O/historical_accounting.json绑定9份旧resources与旧启动查询。total统一参考独立4096设备记录，旧文件均无total字段。
原P7 R/G3R：3536reserved/12free/548残差；P7b3 AC G0 original两次1004/999/2093、shared608/1367/2121；AC G3R original1594/413/2089及1594/407/2095、shared946/869/2281；history1004/966/2126；R G3R shared2048/66/1982。
原算术可以重现，但不能据此判定多出1.5GiB一定来自其他程序，更不能保证清理后剩1.5GiB余量。本轮没有继续数值诊断或第二级模型优化。

### 59.5 测试与不变量

最终新增64通过/4warning；全v2 1725通过/8warning（114.45s），旧DDG+graph_utils223通过/29warning（3.50s）；总1948、0失败/跳过，64包含在1725中。警告为既有DGL distutils和NetworkX gpickle弃用，没有升级依赖。
实际argv、返回码、JUnit与日志在O/test_commands.jsonl、targeted_tests/v2_tests/legacy_tests.*。
11,271旧跟踪文件仅run.py和三文档可变化；538旧P7系列产物SHA保持；三文档原始字节前缀保留；原HGT/DDG/token/训练数学、store图与seal不改。源码hash在建plan后冻结，未因结果调整实现。
原始产物保留现有WSL（E盘承载），没有清理旧文件，没有向C盘写大模型日志。本地只提交本轮源码/测试/四份文档，产物不自动入Git、不自动push。

### 59.6 实际命令与后续边界

环境沿用mando/Python3.7、OMP/MKL2和原TREE_SITTER_LIB_DIR。详细可复制多行命令见PROMPT7B4_REPORT.md。
计划：python -B -m scripts.DFG.dfg_v2.experiment.run plan --from-plan scripts/DFG/experiments/artifacts/dfg_v2/prompt7b3_v1/pilot/plan.json --output scripts/DFG/experiments/artifacts/dfg_v2/prompt7b4_v1/pilot --baseline-min-free-mib 3000。
首项：python -B -m scripts.DFG.dfg_v2.experiment.run execute --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt7b4_v1/pilot/plan.json --only reentrancy_contract/0/1/G3R。
测试：python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests；旧路径scripts/DFG/tests tests/test_graph_utils.py；三个新测试另先定向执行。

用户明确最终完整实验在显存充足服务器运行；当前4GiB只是本地限制。服务器设备/环境尚待实际核验，不能改写旧环境绑定来静默兼容。此轮不降门槛、不--retry、不续跑7项、不做150fit时长估算、不启动Prompt8/七类/新seed/第二级k-v改造。建议下一步准备服务器的环境/路径/输入初值身份核验，再继续独立验收；不为本地资源继续扩大数学改动。


## 60. 2026-10-26：Prompt 7c 本地资源策略与8项完整pilot（修改AI：Codex）

起点3aac85f3243abf60b884e023a57c8010c897ccc7，dfg-v2；先读共享§4.1及更新§4.9g。报告scripts/DFG/dfg_v2/PROMPT7C_REPORT.md；新产物prompt7c_v1，旧计划、失败和封存文件不改。

### 60.1 用户批准、范围选择及事实限定

用户本轮明确回复：“暂时不考虑服务器，当前实验只是在本机，就是之前配置”，以及“同意按 local_dev_v1 完成本地 8 次 pilot（推荐）”。对应完整记录在新批次local_policy_approval.json，SHA绑定进新plan；不是把无回复当成授权。
开始时读取的Prompt7c还是服务器迁移版本；同步到3aac85f后第4.9g已经改成本地8次pilot，按新文档和用户回复执行。服务器迁移推迟到第4.9h，没有新增迁移或环境安装功能。
对模板背景说明作事实限定：不同时刻的peak reserved与另一轮context差值相加超过4096MiB，不能证明已发生换出；本轮不改旧文字或伪造证据。possible_memory_spill只是时长启发式，checkpoint写盘、初始化、CPU/磁盘负载等同样可导致变慢。第一轮能跑完也不是后续一定不会OOM的保证。
实施细节：提醒基线固定为前三轮，检查从第4轮开始；resource_policy保留running_minimum_free_mib=100字段，版本明确决定其是硬门槛还是提醒。新计划额外变化的git_head/resource_origin是来源登记，训练计算不变。

### 60.2 文件修改、逻辑与原因

- 新增 experiment/local_dev.py：继承现有资源观察器；只将运行期低空闲判定改为提醒。直接读取冻结trainer原有history.jsonl，每轮seconds及连续epoch身份必须有效。前3轮中位数固定，从第4轮开始严格超过2倍才标possible_memory_spill。少于3轮明确不足以形成基线。
- 修改 experiment/preflight.py：独立注册local_dev_v1；启动≥3000MiB，运行100MiB字段在新版本中为提醒阈值。旧DEFAULT策略和默认行为保持。工厂仅显式新策略时创建LocalResources。
- 修改 experiment/resource_plan.py：新增prompt7c-local-resource-plan-v1来源协议；P7c→P7b4→P7b3逐层只读验证。绑定用户批准JSON、旧plan/seal与8项身份；逐一核验旧initial文件SHA/tensor digest/optimizer_steps=0/fit_seed。仅允许资源编排相关5个运行文件变化。
- 修改 experiment/run.py：新增--resource-policy local_dev_v1及--approval-record；向资源观察器传policy/history，result和receipt绑定提醒标志，验收从原采样与history独立重算。失败任务阻止新进程跳过后继续批次，只能用户确认后显式--retry同一任务，从原未训练初值开始。
- 修改 experiment/precision_gpu.py：audit_pilot_result只在显式传入新策略时切换资源验收。新canonical梯度、heldout支持及checkpoint逐位重载要求不变，默认调用仍保留旧100MiB门槛。
- 新增tests/test_local_dev.py；追加test_resource_plan.py和test_preflight_integration.py。覆盖低显存继续/旧策略停止、基线、OOM保留与批次停止、时长突增、篡改证据拒绝、成功复用、初值/来源不一致拒绝等。
- 本轮未修改hgt_layer.py、model.py、experiment/trainer.py、experiment/resources.py、原sco_models、DDG分析器、图/标签/token/fold或任何训练数值规则。

### 60.3 实际冻结计划和参数

沿用dfg-v2-nested-v1，不是此前paper_kfold。完整固定任务图前向；inner_train监督更新参数，inner_val早停并按严格最低loss保存best，结束后才计算outer_test。外层标签不参与训练或选择，但由于全图特征/拓扑参与前向，不能称完全归纳的未知图测试。节点按原HCG节点计分，env_source不参与监督/池化评分/预测输出。
实际配置从原plan逐项继承：shared_projection、mean聚合、hidden128、2层、8头、dropout0.2、inside_token、seed1/fold0、Adam/OneCycle、每轮一次step、最多50轮、patience7、delta0.001。合约initial/max LR=0.0005/0.01、weight_decay=5e-6；节点=0.0002/0.005、weight_decay=0。没有统一误填学习率，不使用smoke或上次partial best起跑。
plan SHA 363814c88c3dd9e22aa61a9bf6e2f5ee5f59b7dfc7262d6685e671e287aa94e5；直接来源P7b4 plan SHA e0ff577cd73f7fa1da841cf2f1fdd1e890ebc2ede27ac047cf369ff2db5c8344；祖先P7b3仍只读。新plan只变化runtime/git_head/resource_policy/resource_origin，比较文件绑定进seal链。原8份initial逐一验证optimizer_steps=0/fit_seed/tensor摘要，沿用同一路径，不仅比较seed。
图store SHA ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4。protected原模型、DDG、tokenizer、数据、标签、fold、训练数学不动。

### 60.4 8次实际运行与验收证据

| 任务/剖面 | best/last轮 | 启动free | peak allocated/reserved | 最低free | 进程秒 |
| --- | --- | --- | --- | --- | --- |
| 重入合约/G0 | 8/15 | 3725 | 1229.7/1484 | 707 | 448.75 |
| 重入合约/G3R | 8/15 | 3538 | 1893.5/2148 | 81 | 415.64 |
| 重入节点/G0 | 17/24 | 3712 | 807.8/1002 | 1189 | 382.70 |
| 重入节点/G3R | 18/25 | 3709 | 1258.0/1494 | 662 | 455.54 |
| 访问控制合约/G0 | 9/16 | 3645 | 919.6/1118 | 976 | 316.81 |
| 访问控制合约/G3R | 9/16 | 3607 | 1401.1/1610 | 478 | 344.87 |
| 访问控制节点/G0 | 13/20 | 3611 | 561.4/640 | 1447 | 210.46 |
| 访问控制节点/G3R | 16/23 | 3601 | 850.4/946 | 1049 | 288.45 |

表显存MiB、轮次1起算；raw epoch仍0起算。8/8完成、0失败/重试；总进程耗时2863.21s。只有R合约G3R memory_tight=true（min81），8项possible_memory_spill均false，0采样错误/非有限/OOM。context前后差1284–1297MiB，不等于精确外部占用。
8项都从未训练初值开始，独立进程--only串行，先R合约G3R验收再其余7。best仍按严格最低inner_val loss选择；last保留停止时最后一轮，二者规则不变。全部checkpoint两评分角色重载logits逐位一致，env_source排除与原节点/文件/标签身份通过正式验收。

| G3R任务 | 训练支持canonical | 仅留出canonical | 非零训练梯度 | best/last重载 |
| --- | --- | --- | --- | --- |
| 重入合约 | 66 | 2 | 全部通过 | 全部逐位一致 |
| 重入节点 | 62 | 4 | 全部通过 | 全部逐位一致 |
| 访问控制合约 | 68 | 4 | 全部通过 | 全部逐位一致 |
| 访问控制节点 | 70 | 2 | 全部通过 | 全部逐位一致 |

四个G3R训练支持66/68/62/70，合计266个任务canonical检查非零；仅留出2/4/4/2共12个，监督梯度0。G0无新增relation。逐轮history、raw样本、preflight/context、resources、gradient_audit、binding、initialization_ref、checkpoint、预测、receipt完整保留。
对会话中断只核对后台状态，确认后台已完成8项，未重复启动。完整matrix JSON和逐项acceptance保存；再次CLI verify核验完整矩阵。

### 60.5 时长估算与限制

| 任务 | G0秒 | G1R估计秒 | G2R估计秒 | G3R秒 | G3估计秒 | 全折小时 |
| --- | --- | --- | --- | --- | --- | --- |
| 重入合约 | 448.75 | 428.30 | 420.51 | 415.64 | 432.19 | 2.98 |
| 重入节点 | 382.70 | 429.05 | 446.71 | 455.54 | 419.12 | 5.93 |
| 访问控制合约 | 316.81 | 333.96 | 340.97 | 344.87 | 330.84 | 2.32 |
| 访问控制节点 | 210.46 | 258.12 | 277.62 | 288.45 | 249.45 | 3.57 |

阶段A60fit约5.83h，阶段B90fit约8.95h，合计150fit约14.79h。中间3profile按canonical数在G0/G3R进程walltime线性插值，再乘任务折数；20个schema计数均复核。原公式及每项估计在prompt8_time_estimate.json。未扣除已跑8项，不自动假定可复用。
进程walltime含启动/fit/子进程验收，不含父验收；guard时间另存。单折早停/写盘/负载差异使估计不确定，不能用G3R总耗时更短证明计算优化。不作8pilot F1比较结论，不报告显著性或泛化证明。

### 60.6 测试、不变量、文档与存储

定向184 passed/4条既有warning；全v2 1792 passed/8条warning（112.49s）；旧DDG+graph_utils 223 passed/29条warning（3.13s）。合计2015通过，0失败/跳过；新增67项包含于1792，不重复相加。warning为DGL distutils及NetworkX gpickle弃用，未升级依赖。开发阶段新增篡改测试有3个fixture setup错误，修复为finally恢复共享合成fixture，未删除或放宽断言；最终上述三组均通过。
实际测试argv/返回码/耗时、日志及JUnit均在新批次。没有重新运行已验收的float64/CPU/GPU数值等价性短实验，也没有额外smoke。
11,277原跟踪文件、582旧P7产物与三文档前缀核验，最终invariants.json。hgt_layer/model/trainer/resources/sco_models不变。新增local_dev代码及测试在dfg_v2，其余原代码不改。
新PROMPT7C_REPORT、HANDOVER/PROGRESS及本节追加；不覆盖旧文。所有运行产物留现有WSL（E盘），没有清理历史/下载或C盘大型写入。源码/测试/报告按文档本地commit，不自动push。

### 60.7 实际命令与停止点

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64

# 已执行：目录存在时plan会拒绝覆盖
python -B -m scripts.DFG.dfg_v2.experiment.run plan --from-plan scripts/DFG/experiments/artifacts/dfg_v2/prompt7b4_v1/pilot/plan.json --resource-policy local_dev_v1 --approval-record scripts/DFG/experiments/artifacts/dfg_v2/prompt7c_v1/local_policy_approval.json --output scripts/DFG/experiments/artifacts/dfg_v2/prompt7c_v1/pilot

# 已执行8次：每次替换为execution_order.json中的一个身份，独立进程串行
python -B -m scripts.DFG.dfg_v2.experiment.run execute --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt7c_v1/pilot/plan.json --only reentrancy_contract/0/1/G3R

# 现在可运行的只读完整验收
python -B -m scripts.DFG.dfg_v2.experiment.run verify --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt7c_v1/pilot/plan.json

python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests/test_local_dev.py scripts/DFG/dfg_v2/tests/test_preflight.py scripts/DFG/dfg_v2/tests/test_precision_gpu.py scripts/DFG/dfg_v2/tests/test_resource_plan.py scripts/DFG/dfg_v2/tests/test_preflight_integration.py
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

仅完成本轮8个fold0 pilot，不报告F1比较结论，不据此认定DFG有效或无效。完整5/10折、额外seed、其他五类、Prompt8、服务器迁移均未运行。时长估计不是启动授权。
最终正式实验将按用户计划放到显存充足的服务器；目前4GiB是本机开发限制。具体服务器型号、依赖兼容性及资源尚未实测，不能把计划当作验收通过。当前按用户最新选择留本机完成pilot，下一阶段仍等用户确认。
后台采样偶发错误的旧行为未扩展：同步check采样失败立即停止，后台瞬时错误写sampling_errors；本轮8项均为0。命令中断后只读核对确认后台已完整跑完，未重启或重复任何fit。




## 61. 2026-10-26：Prompt 8 完整实验准备、分阶段控制器与统计（修改AI：Codex）

起点4f537d9cb35952201fc70338a0091b930e782ab8，分支dfg-v2；先读共享4.1和更新4.10。报告scripts/DFG/dfg_v2/PROMPT8_REPORT.md，新产物prompt8_v1/batch1。本节只追加，旧正文和产物保持。

### 61.1 实际状态

已完成Prompt 8计划、分阶段调度、统计、报告及必要接入。150项CPU准备：已完成并封存（准备2172.81秒，未执行fit）；plan SHA 07f1dbc950a8ca0098e60415f4c5564d89c1dcbde49ab486692dc6afe8ff02de；seal SHA 55aebf929cd578a4a9cd6df4956a4cc3816af010d1963b57a52a1559db5a59f8；实际初值验收 150/150份通过，30个完整家族，零优化步数、实际tensor摘要、各剖面与G0共同语义参数逐值相等；独立验收20.82秒。
正式训练0/150：阶段A 0/60，阶段B 0/90。本轮批准是准备计划，阶段A仍需用户审阅具体计划、磁盘和排期后确认；阶段B还需A中间报告后的确认。未读取或报告pilot F1作为本轮实验依据。旧run verify为前置完整性验收会内部重算指标，但不将pilot分数用于选型。

### 61.2 用户批准的调整

- “同意新增独立批次授权记录（推荐）”：Prompt 7c批准只绑定旧8项pilot。旧批准不改，作为local_dev_v1历史依据；新batch_authorization.json绑定本轮请求、150项及A/B，authorized_scope=prepare_batch1_150_only、execution_authorized=false。不会扩大旧批准的作用范围。
- “同意按实际统计条件报告（推荐）”：合约5折只作描述；0.0625只指通常非零差值精确双侧检验的下限，不适用于所有zsplit近似情形。节点仍双侧Wilcoxon、zsplit，A报告原始p，B四项vs G0齐全后再Holm。

训练、标签、主要终点和G*选择规则均未改变。没有未经批准的新模型设计。

### 61.3 修改文件和实现

新增experiment/batch_plan.py、batch.py、stats.py、reporting.py及四个对应test文件；experiment/run.py最小接入新计划/授权/完整汇总，experiment/README.md追加命令。
batch_plan冻结150项、A/B顺序、输入SHA、原fold、实际config、initial、初始化版本、主要终点、统计/敏感性规范及批准；已有目录拒绝覆盖。pilot只提供checkpoint/initial文件大小和既有耗时，不提供选型依据。
batch每项独立子进程，单GPU串行，顺序任务→折→剖面，同折配对相邻。成功结果完整verify后可复用。失败或中断即使只产生preflight/started、没有fit目录，仍锁住批次，不能跳过。新批准绑定失败job和证据SHA后，显式--retry从原未训练初值重跑，非epoch恢复、非新seed。
stats纯函数提供折均值/样本标准差、配对差、Wilcoxon、A12、10000次seed0配对bootstrap及四比较Holm；多seed先平均折，本轮仅seed1。
reporting独立核对file/source SHA/node identity与冻结标签，重算指标及OOF；完整报告独立复算inner选择；输出排他创建并记录SHA。best和last分开，env_source不计分。
集成发现并修复两项接口错误：verify_stage返回job/attempt/result/audit包装，interim仅提取result传reporting；真实调用链测试修复前失败、之后通过。run summarize必须先识别正式批次再进入完整reporting，避免旧pilot摘要分支；同样补真实接口回归。未削弱结果校验。
未改DDG分析器、HGT/hgt_layer、model、trainer、tokenizer、原训练脚本、图/标签/token/fold或训练数学。

### 61.4 矩阵、协议与初始化

| 任务 | K | A: G0/G3R | B: G1R/G2R/G3 | 总数 |
| --- | --- | --- | --- | --- |
| reentrancy_contract | 5 | 10 | 15 | 25 |
| reentrancy_node | 10 | 20 | 30 | 50 |
| access_control_contract | 5 | 10 | 15 | 25 |
| access_control_node | 10 | 20 | 30 | 50 |
| 合计 | 30任务折 | 60 | 90 | 150 |

G0=原作者固定HCG；G1R=标量依赖双向；G2R再加状态读写/REV；G3R再加ENV_FLOW/REV及env_source；G3为全部正向关系的方向消融。REV只在模型输入阶段生成。
所有剖面shared_projection、mean、inside_token、seed1。graph store SHA ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4。各任务原config逐项继承，不统一误填学习率。Adam/OneCycle、每轮一次step、最多50、patience7、delta0.001保持。
协议dfg-v2-nested-v1：inner_train更新，inner_val早停及严格最低loss选择best，训练结束后评估outer_test；last辅助。完整固定图参与前向，所以不是完全归纳的新图测试；G0也不能直接与旧paper_kfold或original层历史F1对比。
节点按原HCG节点计分，不是源码行去重指标；env_source不进入监督、池化目标和预测。
150份initial全部新生成且optimizer_steps=0，不用pilot、smoke或best/last。沿用已批准语义初始化：与G0共有参数逐值一致；新增关系语义种子一致，但按各profile自己的Xavier范围缩放，同名新增关系跨profile未必数值完全相同。未改此算法。

### 61.5 资源、磁盘和停止

A约5.83h，B约8.95h，共14.79h。中间三个剖面按canonical数在P7c G0/G3R耗时之间插值；早停、负载、写盘和稀疏结构导致不确定性，这是排期而非保证。150项全部新fit，不扣8pilot。
磁盘实数：checkpoint 23.42 GiB、初值估计2.93 GiB、总计26.35 GiB，两倍门槛52.70 GiB；准备时WSL内部空闲825.96 GiB。Windows CIM另核验承载盘E实际空闲248.15 GiB，WSL注册路径E:/Smartcontract/Ubuntu-22.04；两种容量口径分开，均通过。生成的初值实际2.73 GiB。逐任务取pilot G0/G3R实际best+last及initial最大字节，乘fit数量；准备前空闲至少是二者总估计2倍。余量用于JSON/日志/预测/临时写盘，不覆盖无限重试。CPU准备记录MemAvailable和5模型序列化权重上界；上界不含图/复制tensor/allocator，不等于RAM实测峰值。
RTX3050 4GiB，local_dev_v1启动free≥3000MiB；运行<100MiB仅memory_tight提醒；后续轮次>前三轮中位数2倍仅possible_memory_spill提示，不证明paging。OOM、非有限值、采样/验收错误仍停止；不自动缩图、降维、改超参、换CPU或关闭程序。
A报告后停止，用户确认才B；不因成绩好坏换折或改规则。失败保留，确认后整fit重试，不自动无限重试。

### 61.6 预登记统计与选择

主终点每任务best outer-test Buggy-F1的G3R−G0。A中间REPORT_INTERIM_A.md固定对比G3R/G0，不选G*，报告SHA写批次收据。
完整B后G*只读取inner_val best预测：各任务折均值后四任务等权；候选G1R/G2R/G3R/G3；与最优差<0.1pp按更少canonical、再profile名决定。所选G*−G0内层均值绝对差≥0.2pp仅记录补seed条件，不自动训练。完整报告必须有selection seal且独立复算一致，外层不参与选择。
按任务报告best/last、折均值±样本SD、配对提升/持平/下降、差值95%bootstrap、A12、原始及Holm p。G3R−G3方向消融单列。折共享训练数据，不能当独立seed；不将大量节点当独立试验。
pooled OOF与等权折均值分开，多seed各自列OOF，不复制样本充当额外独立数据。主结果始终不改标签、不删困难文件。
敏感性集合预登记六个category/file/source SHA：R buggy_18、buggy_36、0x627fa62ccbb1c1b04ffaecd72a53e37fc0e17839.sol；AC buggy_18、buggy_26、parity_wallet_bug_2。来自targeted_label_review_v1五文件与模板R buggy_36并集。同名文件不跨类别混淆；另列排除结果。若过滤后某fold空，明确完整K折均值不可用，不静默删折。
机制统计按实际消息方向、每个新增canonical，计算含该关系的≤1/≤2边路径终点中纠错/新增错误节点数；REV独立，env可为中间点但不计分。A用固定G3R，完整B用inner选的G*。只描述关联，不证明语义因果；关系参数、聚合和优化轨迹也变化。
review_v1/review_v1b仍空白，精确率写“未完成”。不把空白当正确，不再开启全面标签修改。

### 61.7 验证与限制

最终定向175通过（含在v2中）、全部v2 1967通过、旧DDG+graph_utils223通过，合计2190，0失败/跳过；警告依次4/8/29，为既有DGL distutils与NetworkX gpickle弃用。未升级依赖。命令、日志、JUnit、返回码在prompt8_v1/*_final.*。
前置store及P7c完整verify通过。新统计报告只经合成数据与真实调用接口测试，尚无本轮真实训练结果；未新增GPU smoke/等价性训练。
旧11280跟踪文件、817历史产物及三文档前缀最终核验：通过（原文件只允许run.py、experiment/README.md与三份记录文档改变；817个历史产物SHA及三文档原字节前缀不变），结果保存invariants.json。新产物在E盘承载WSL，未删旧文件、未向C盘写大模型。
最终实验按用户计划在显存充足服务器进行；4GiB是本机开发限制。尚未服务器部署/验收；迁移整批重新绑定/训练，不混本机成绩。
未执行A/B正式训练、聚合诊断、补seed、其他五类、服务器迁移、Prompt9。测试通过不代表DDG增益、完整Solidity语义或泛化已证明。

### 61.8 命令与后续

完整准备命令见experiment/README.md；包含旧资源批准ref、新batch_authorization、report_spec及全150矩阵，输出prompt8_v1/batch1。现有目录拒绝覆盖。
阶段A命令（未执行，需实际新批准）：
~~~bash
python -u -B -m scripts.DFG.dfg_v2.experiment.batch execute --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/plan.json --stage A --authorization-record <APPROVED_STAGE_A_JSON>
python -B -m scripts.DFG.dfg_v2.experiment.batch verify --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/plan.json --stage A
python -B -m scripts.DFG.dfg_v2.experiment.batch interim --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/plan.json --stage A
~~~
B完成后才run verify→run select→run summarize。当前完整run verify应报告训练矩阵未完成，不修改验收以伪造通过。
其他五类未来按EXTENDING.md：注册类别→锚点/token核验→封存fold→cli build→run plan(G0与R/AC内层选定G*)。不在新类别重新择优；当前不执行。
本轮停止于代码验收、真实计划准备及排期交付，等A确认；本地commit，不自动push。

详细实施补充：所有正式job的资源/数值/图特征标签/schema/initial校验继续调用原run和冻结trainer；新batch只负责串行进程、授权闩锁、成功复用、失败停止及报告分发。reporting不接受内层预测冒充outer、不按CSV行位置配对、不接受sourceSHA不同的同名文件，完整selection独立复算。测试记录包括interim包装接口修复前失败证据以及完整summarize真实接口验收。报告表格不挑有利fold/checkpoint，合约与节点、重入与访问控制分别展示。新增Python仅dfg_v2内4模块及4测试；原已有Python改动仅experiment/run.py，README和3交接/记录文档追加。参数、代码、初值在封存后不得根据结果改变。


实际配置补充：hidden=128、layers=2、heads=8、512维inside_token输入保持；合约initial/max LR=0.0005/0.01、weight_decay=5e-6；节点initial/max LR=0.0002/0.005、weight_decay=0。新计划只继承逐任务配置，不统一覆盖学习率。
全部150份初值、30份家族绑定和关系train/inner_val/outer_test支持量已验收/导出：prepared_acceptance.json与prepared_relation_support.csv。本轮未执行新的反向传播、正式梯度审计、best/last checkpoint重载或实际外层F1；这些须每个真实fit完成后再验收。
计划以起点HEAD加runtime逐文件SHA绑定本轮计算，随后仅追加文档并本地提交；提交哈希变化不等于计算文件变化，最终再次核对runtime。150份initial与plan/seal等运行产物留WSL，不把模型大文件自动加入Git。


## 62. 2026-10-26：Prompt 8A 阶段 A 执行启动与冻结验收（修改AI：Codex）

实施、审查与记录AI：Codex。本节为执行中记录；只登记已经完成的启动前验证、实际授权和已启动的执行流程，不将其写成60项训练完成或已经证明DDG增益。最终执行数量、成功/失败、统计与报告SHA将在结束或真实阻断后另行追加。

### 62.1 需求、代码起点与允许范围

用户要求读取更新后的PROMPTS.md §4.1共享上下文和Prompt 8A，基于现有实现执行阶段A；合理替代方案须先说明并征求同意，改变须留痕。还要求交接明确最终实验在显存充足服务器运行，目前只是本机资源限制。
按要求pull同步，运行起点为dfg-v2@6dd5d986bf6fa1fade1bc8b247a9fd3035712385。此次复用已完成的Prompt8控制器、训练器、验收与报告，不修改任何生产Python代码，也不改DDG、HGT、shared_projection层、tokenizer、图、标签、折、初始化算法、优化器、学习率、早停或best选择规则。
新增一次性辅助核验与进度脚本、启动收据和测试记录只放scripts/DFG/experiments/artifacts/dfg_v2/prompt8a_v1；正式fit仍按旧计划指定目录落盘，避免迁移或覆盖历史批次。

### 62.2 阶段 A 授权与计划身份

用户本轮要求执行Prompt8A的原文及时间已排他写入scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/stage_A_authorization.json。该文件绑定原plan/seal、60个A任务的精确身份与顺序、local_dev_v1；execution_authorized=true、stage_B_authorized=false。同时保留现有授权验证器要求的version、approved、plan ref、authorized_jobs、user_answer、recorded_at字段。没有改旧batch_authorization.json，旧准备授权也没有被当作新的执行授权。
原plan SHA：07f1dbc950a8ca0098e60415f4c5564d89c1dcbde49ab486692dc6afe8ff02de。
原seal SHA：55aebf929cd578a4a9cd6df4956a4cc3816af010d1963b57a52a1559db5a59f8。
整个计划仍150项；本轮只执行其中A的60项G0/G3R，B的90项G1R/G2R/G3仍未授权。每个任务沿原文件K折与seed1运行，合约5折、节点10折，不挑折、不更换seed、不复用旧pilot训练成绩。

### 62.3 已完成的前置检查与命令口径适配

已完成cli图store verify，固定输入仍为graphs_v2_r1/store.json；计划与runtime逐文件摘要一致。前置完整清点时正式结果为0/150，A60/B90。
Prompt8A写“batch verify应报告0/150”，但现有batch verify必须指定stage且要求该阶段全部完成；run verify的CLI也没有allow-incomplete参数。采用已有API run.verify(plan_path, require_complete=False)执行启动前只读清点，只输出任务总数/完成数等结构字段。最终仍必须执行batch verify --stage A通过60项，不修改验证器、不降低最终验收门槛，也不伪造CLI参数。
重新读取150份实际已保存untrained_initial，校验文件SHA、tensor digest、task/fold/profile、fit_seed与optimizer_steps=0；30个五剖面家族的G0共有节点类型和canonical语义参数逐值一致。没有重新随机初始化；新增关系仍保留既有各profile自身Xavier范围规则。
证据：prompt8a_v1/preflight_acceptance.json、authorization_acceptance.json、store_verify.command.json及对应日志。前置验收耗时约27.27秒，仅为核验，不是模型训练。

### 62.4 接入回归与资源条件

沿mando环境执行既有定向及全量回归，无依赖升级：

~~~bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests/test_batch.py scripts/DFG/dfg_v2/tests/test_batch_plan.py scripts/DFG/dfg_v2/tests/test_reporting.py scripts/DFG/dfg_v2/tests/test_stats.py
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

定向175通过，包含于全v2的1967项；旧DDG/graph_utils223项通过，独立计数合计2190，失败/错误/跳过均0。日志、命令JSON、JUnit及test_acceptance.json位于prompt8a_v1；没有用合成测试成绩代替正式实验。
启动前Windows E盘实际空闲264104554496字节；WSL虚拟盘空闲883910905856字节，二者分开记录，不能用虚拟盘容量替代宿主E盘空间。GPU启动前free3524MiB，通过local_dev_v1的3000MiB要求。资源事实保存在host_disk_preflight.json及前置收据。
产物继续放现有E盘承载的WSL，不向C盘写入新的大型模型产物，不清理或删除旧实验。

### 62.5 已启动流程、进度读取和异常边界

现有batch控制器按计划顺序，每项独立子进程串行执行A；不同时加载/训练多个模型。正式命令为：

~~~bash
python -u -B -m scripts.DFG.dfg_v2.experiment.batch execute --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/plan.json --stage A --authorization-record scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/stage_A_authorization.json
~~~

本节追加时训练已启动且仍执行中；故不写容易过时的已完成数量或任何F1。运行辅助脚本execute_stage.py保留命令/开始/退出证据，progress_only.py仅展示任务、epoch、耗时及memory_tight/possible_memory_spill等资源字段。
冻结trainer本来会在子进程文件日志/history中写inner-val指标；此次不改trainer日志行为。为遵守60项验收完成前不看成绩的要求，不直接展示或tail完整训练日志，不打开/汇总F1，不据结果改变执行。控制器内部固定完整性验证包含指标重算，这用于核验身份一致性，并非选型或提前比较。
资源策略继续local_dev_v1：启动前free≥3000MiB；运行free<100MiB仅记录memory_tight与耗时线索，不能据此断言显存换出。OOM、非有限loss、输入/数值/校验错误立即停止整批，保留attempt与失败证据，不自动重试；显式失败重跑必须另经用户确认，仍从原未训练初值开始，不称epoch续训。
成功任务由原验证器检查绑定、best/last文件与tensor摘要、原节点/文件预测身份、env_source排除、训练结束时逐位checkpoint重载证据、首轮训练支持新增canonical的非零消息梯度。heldout-only关系保留并按无训练支持审计，不删除折或关系。

### 62.6 结束验收与报告边界（尚待执行完成）

只有A全部60项成功且batch verify --stage A通过后，才运行batch interim --stage A生成REPORT_INTERIM_A.md与CSV，并将报告文件SHA写入批次收据。该报告固定比较G3R与G0，best为主、last独立辅助，合约/节点与两类别分别报告；不执行B、不计算G*。
沿用dfg-v2-nested-v1：inner_train监督，inner_val早停并选strict-min best，训练结束才评分outer_test；全固定图参与前向，不能写成完全归纳测试，也不与旧paper_kfold混写。节点口径保持原HCG节点，env_source不计分。
统计仍按预登记规则：等权折均值与样本标准差、逐折配对差/改善持平下降、配对bootstrap区间、A12；节点原始Wilcoxon zsplit p，5折合约只描述；四项Holm校正等B完整后再算。pooled OOF与折均值分开，争议文件敏感性表保持冻结身份，机制1/2跳只描述关联。
耗时说明：当前result.seconds覆盖fit中的训练、验证、checkpoint保存/重载和预测导出，并非纯forward/backward时间；独立子进程墙钟与控制器开销另记。测试通过、启动成功或梯度非零都不等于DDG一定提升。
用户要求最终实验在显存充足服务器整批重跑；RTX3050 4GiB只是当前本机限制。服务器尚未实际部署/验收，后续仍需核验环境与输入/初值身份，不混用本地与服务器成绩。当前不部署服务器、不启动更多seed/其他五类/新关系/额外模型训练。


### 62.7 2026-10-27：阶段 A 实际完成与结束验收（Codex）

前述执行中记录保留；本节更新实际结束事实，不回写启动时状态。60项正式G0/G3R均成功：重入合约10、重入节点20、访问控制合约10、访问控制节点20；0失败、0重试、全部attempt_001。没有重跑旧pilot成绩，没有跳过下降/持平fold。B未执行，全部150任务中本轮已完成60、其余90仍待另行授权。
stage_A_execute.command.json、stage_A_verify.command.json和stage_A_interim.command.json退出码均0。独立batch verify --stage A通过后才阅读完整F1并生成中间报告；执行期只看进度与资源，没有据分数改变训练。
原plan SHA 07f1dbc950a8ca0098e60415f4c5564d89c1dcbde49ab486692dc6afe8ff02de和seal SHA 55aebf929cd578a4a9cd6df4956a4cc3816af010d1963b57a52a1559db5a59f8保持，起点dfg-v2@6dd5d986bf6fa1fade1bc8b247a9fd3035712385；本轮生产代码零修改，新增辅助脚本和核验文件仍在prompt8a_v1。原150初值、30家族、frozen graph/features/labels/folds和runtime逐文件身份沿旧计划验证。
全部60fit的best/last文件摘要、tensor摘要、binding/schema/config/initial、预测原节点或文件身份、env_source排除、训练结束时两角色best/last逐位重载证据通过。新增canonical共有2080条任务折级审计记录，其中1986条inner_train_edges>0的首轮relation_msg梯度非零，94条仅在留出部分出现的关系梯度0且保留；该数量不是2080种唯一关系，也不是所有DDG语义已被证明正确。
本轮回归2190项独立测试通过：v2 1967、旧DDG/graph_utils223；定向175是v2子集，不重复相加。失败/错误/跳过均0，旧弃用warning未通过升级依赖消除。没有新增生产逻辑或改变测试断言来追求成绩。

### 62.8 实际四任务结果：best为主、last辅助

单位均为百分数；每任务独立等权折均值±样本标准差。dfg-v2-nested-v1沿用inner_train监督、inner_val早停和最低val loss选best、训练结束才评分outer_test。完整固定任务图仍参与前向，因此不能把本轮称为完全归纳未见图评估，也不使用旧paper_kfold的CV validation名称或直接对比其历史数字。节点口径为原HCG节点，env_source不计分，未改成文件＋源码行去重指标。

best主表：

| 任务 | 剖面 | Buggy-F1 | Macro-F1 | Precision | Recall |
| --- | --- | --- | --- | --- | --- |
| 重入合约 | G0 | 92.7326 ± 5.4566 | 92.9185 ± 4.9304 | 94.6429 ± 5.3571 | 91.8095 ± 10.9285 |
| 重入合约 | G3R | 94.1612 ± 6.3579 | 94.3471 ± 5.8561 | 96.0714 ± 5.7031 | 93.2381 ± 11.5490 |
| 重入节点 | G0 | 96.4276 ± 6.5918 | 96.5833 ± 6.2102 | 94.8838 ± 10.7762 | 98.7007 ± 1.6415 |
| 重入节点 | G3R | 96.9344 ± 6.6127 | 97.1078 ± 6.2497 | 95.2233 ± 10.8731 | 99.3820 ± 0.5444 |
| 访问控制合约 | G0 | 94.6066 ± 1.6532 | 94.7247 ± 1.9229 | 98.3333 ± 3.7268 | 91.2121 ± 0.4149 |
| 访问控制合约 | G3R | 95.4075 ± 3.2189 | 95.5599 ± 3.2156 | 98.1818 ± 4.0656 | 92.8788 ± 3.9944 |
| 访问控制节点 | G0 | 96.1753 ± 6.2062 | 96.9674 ± 4.6915 | 94.9521 ± 10.7185 | 98.1252 ± 2.0006 |
| 访问控制节点 | G3R | 95.9716 ± 6.1255 | 96.8294 ± 4.6304 | 95.0941 ± 10.7852 | 97.5893 ± 2.1300 |

last辅助表：

| 任务 | 剖面 | Buggy-F1 | Macro-F1 | Precision | Recall |
| --- | --- | --- | --- | --- | --- |
| 重入合约 | G0 | 92.1620 ± 3.0510 | 92.2508 ± 2.9311 | 93.1429 ± 4.7213 | 91.7143 ± 7.2422 |
| 重入合约 | G3R | 95.7037 ± 4.7257 | 95.7701 ± 4.5528 | 97.5000 ± 5.5902 | 94.5714 ± 8.7131 |
| 重入节点 | G0 | 97.0827 ± 6.6227 | 97.1932 ± 6.2630 | 95.6442 ± 10.9093 | 99.2563 ± 0.8098 |
| 重入节点 | G3R | 97.1568 ± 6.4290 | 97.2679 ± 6.0542 | 95.6345 ± 10.6607 | 99.3890 ± 0.6033 |
| 访问控制合约 | G0 | 86.6580 ± 6.9124 | 86.7857 ± 7.5300 | 89.5152 ± 9.0475 | 84.2424 ± 7.0132 |
| 访问控制合约 | G3R | 84.9255 ± 5.7693 | 85.0532 ± 6.5443 | 87.8485 ± 9.3157 | 82.5758 ± 5.6692 |
| 访问控制节点 | G0 | 93.9087 ± 5.7938 | 95.1391 ± 4.3016 | 93.7821 ± 10.2900 | 95.0205 ± 6.1706 |
| 访问控制节点 | G3R | 94.7086 ± 5.9949 | 95.6912 ± 4.5592 | 93.5437 ± 10.8126 | 96.7570 ± 3.9015 |

best配对方向与差值：

| 任务 | G0 Buggy-F1 | G3R Buggy-F1 | G3R−G0（pp） | 提升/持平/下降折 |
| --- | --- | --- | --- | --- |
| 重入合约 | 92.7326 ± 5.4566 | 94.1612 ± 6.3579 | +1.4286 | 1/4/0 |
| 重入节点 | 96.4276 ± 6.5918 | 96.9344 ± 6.6127 | +0.5068 | 10/0/0 |
| 访问控制合约 | 94.6066 ± 1.6532 | 95.4075 ± 3.2189 | +0.8009 | 1/3/1 |
| 访问控制节点 | 96.1753 ± 6.2062 | 95.9716 ± 6.1255 | -0.2037 | 2/5/3 |

last配对方向与差值：

| 任务 | G0 Buggy-F1 | G3R Buggy-F1 | G3R−G0（pp） | 提升/持平/下降折 |
| --- | --- | --- | --- | --- |
| 重入合约 | 92.1620 ± 3.0510 | 95.7037 ± 4.7257 | +3.5417 | 3/1/1 |
| 重入节点 | 97.0827 ± 6.6227 | 97.1568 ± 6.4290 | +0.0741 | 8/0/2 |
| 访问控制合约 | 86.6580 ± 6.9124 | 84.9255 ± 5.7693 | -1.7325 | 0/3/2 |
| 访问控制节点 | 93.9087 ± 5.7938 | 94.7086 ± 5.9949 | +0.7999 | 3/2/5 |

best统计（G3R−G0）：

| 任务 | best ΔBF1均值±样本SD（pp） | 95%配对bootstrap区间（pp） | A12 | 原始p |
| --- | --- | --- | --- | --- |
| 重入合约 | +1.4286 ± 3.1944 | [0.0000, 4.2857] | 0.6000 | 不作检验 |
| 重入节点 | +0.5068 ± 0.5033 | [0.2515, 0.8416] | 0.6400 | 0.001953125 |
| 访问控制合约 | +0.8009 ± 4.6092 | [-2.5974, 5.0000] | 0.5800 | 不作检验 |
| 访问控制节点 | -0.2037 ± 0.7030 | [-0.6734, 0.0950] | 0.4650 | 0.605576616 |

重入节点best的10/10折改善，均值+0.506835pp，95%配对折bootstrap区间[0.251500,0.841574]，原始Wilcoxon p=0.001953125。last只+0.074054pp、8升2降、p=0.322265625；这说明checkpoint口径会影响观察到的增益大小，不能用较有利者替换预登记best。
重入合约best仅1升4平，+1.428571pp来自fold2；访问控制合约best为1升3平1降，均值+0.800866pp，区间包含0。访问控制节点best为2升5平3降、−0.203717pp，p=0.6055766163；last虽+0.799890pp，但3升2平5降且p=1.0。当前证据支持“重入节点best在本固定seed/folds上有方向一致的小幅收益”，不支持“两个漏洞、两种粒度全部稳定改善”。
合约5折不做推断性p检验；节点为双侧zsplit，含零差值时保存库给出的近似/警告。Holm四项比较家族尚未完整，继续pending_full_family；本轮原始p不宣称已通过多重校正。bootstrap按配对折10000次seed0；折共享训练数据，区间/SD是描述性，不是独立seed不确定性。A12为两组折分数交叉比较，不是提升折比例。
pooled OOF、冻结争议文件敏感性、逐文件错误/概率变化及方向正确的1/2跳机制分解均保存在原报告和对应CSV。主结果没有删困难文件或改标签。机制覆盖仅描述关联；新增参数、聚合和优化轨迹也改变，不能把全部分差解释为纯依赖语义贡献。

### 62.9 实测耗时、显存及重复完整性核验成本

控制器execute墙钟33548.077秒（9.319h）；60项result.seconds合计16202.666秒（4.501h），后者包括fit内部验证、checkpoint保存/重载和预测导出，并非纯GPU训练时间。独立verify208.231秒，interim432.694秒；interim内部再次verify并独立重算所有报告。与最初约5.83h排期相比实际控制器更久，不能归咎于每轮打印一条文字日志。
只读审计repeated_verification_timing_audit.json发现：每个新子进程正式attempt开始前对前面所有成功job做两遍完整验收，纯新鲜60项批次的这部分计数为2×sum(k−1)=3540次；未包括当前job的收尾/父控制器验收、最终verify/report。每次涉及图/文件SHA、CPU checkpoint加载及tensor校验等，累计工作随批次大小二次增长。本轮保持封存代码、门槛和顺序，不跳过这些核验。
其中定点计时只覆盖前31项：attempt前观察区间合计4310.602秒，子进程墙钟合计15966.277秒。该区间还包含进程导入、计划核验、锁/预检和系统负载，缺少逐函数计时，不能全部精确归因到某一个重复调用或把前31数据当作全60测量；context文件mtime也不是纯CUDA初始化时间。
后续若获用户授权，可设计不削弱篡改/恢复检测的验收复用或合并同进程重复检查，另封存计算批次并测试。当前只是诊断与未来建议，没有改本批数值或绕过验收，不承诺未经测量的提速幅度。
全批峰值allocated1893.4678MiB、reserved2148MiB，最低整卡空闲18MiB。5个memory_tight全部来自R合约G3R的fold0–4（最低分别51/39/46/18/41MiB）；1个possible_memory_spill为其fold2。该标志由后续epoch耗时超过前3轮中位数两倍触发，只是耗时线索，不证明GPU换出，保存和系统负载也可解释。无OOM、非有限loss或资源验收失败；仍按原local_dev_v1执行。

### 62.10 交付、限制与停止位置

完整中间报告目录：scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/interim_A/。
- REPORT_INTERIM_A.md SHA256：55933fa880ef9e4f26c6c1d502f4f959d469d0a8fc7aba734403d8a589443b51
- report.json SHA256：7501eecd75a5326bb50618dba0b9a693a24d6f5df70172242bfe9accc53b80c1
- report_receipt.json绑定报告及各表；batch1/batch_records/interim_A.json SHA256：d0cc6f8f2d778a27b194c46891c789eb23a457041de06dbfaf6af78587ba695d，status=complete、completed_jobs=60、selected_profile=null、next_stage_execution_authorized=false。
- 15份CSV包括fold_metrics、file_metrics、pooled_oof、error_changes、changed_predictions、mechanism、sensitivity_fold_means、best_fold_means、last_fold_means、paired、holm、fit_resources、relation_support_and_gradients、disputed_file_metrics、manual_dependency_review。

报告用排他新目录生成，旧报告、旧plan/seal/attempt未覆盖。新增易读摘要为scripts/DFG/dfg_v2/PROMPT8A_REPORT.md；本节、HANDOVER、PROGRESS只追加，保留启动记录与旧正文。
review_v1的512条和review_v1b的111条人工边判断仍为空，人工precision为“未完成”；不能将Oracle/测试通过等同人工标注完成。阶段B、G*、Holm完整校正、额外seed、聚合/方向细分实验、其他五类、服务器迁移均未执行。此A比较不能单独分离L1/L2/L3或反向边的因果贡献。
最终实验将在用户安排的显存充足服务器整批重跑；目前RTX3050 4GiB只是本机限制。服务器尚未实际部署或验收，届时需核验软件/硬件、输入/初值与新批次身份，不能混用本机和服务器成绩。本轮已停在60项A验收和中间报告完成，不自动启动90项B；下一阶段需要另行授权。实施、复核及记录AI：Codex。

### 62.11 GitHub结果归档（2026-10-27，Codex）

用户明确授权推送已完成结果。新增docs/github_archive_prompt8a_2026-10-27.json/.md，逐字节归档prompt8_v1与prompt8a_v1的1721个文本文件（321382664字节），包括全部60次fit的预测、history、梯度、资源及验收记录和阶段A报告。按原.gitignore排除270份.pt（12254508170字节；150初值、120 best/last）及1个空锁，权重SHA均保留在清单。原图/特征未上传，不能将此称为完整二进制复现包；原产物、模型计算和seal不变。只精确暂存清单内文件及本次归档说明，不带入无关旧目录。


## 63. 2026-10-27：DFG v2 Prompt 8B.0 执行器性能修订（Codex）

### 63.1 范围与版本

日期：2026-10-27（America/New_York）。实施、复核与记录AI：Codex。起点dfg-v2 @ 2d826c22160380760c375501fb0fb3a61dc16a8d；开始时pull --ff-only确认已同步。

**结论：两项真实证明与历史阶段A逐位一致，2331项测试及A的60项完整验收通过；阶段B未启动。** 本轮仅优化编排和校验。


原plan SHA 07f1dbc950a8ca0098e60415f4c5564d89c1dcbde49ab486692dc6afe8ff02de、seal SHA 55aebf929cd578a4a9cd6df4956a4cc3816af010d1963b57a52a1559db5a59f8保持。初值不重新生成；图/标签/token/folds、DDG、HGT/shared层、监督、Adam/OneCycle/早停/best选择和统计算法均未改。

训练计算指定17个文件（8个v2计算文件+9个sco_models文件）SHA与计划逐字节一致；修订检查还保护原runtime中全部其他文件。新增报告前，开始时13013个跟踪文件中13005个完全不变，只有4个编排/校验生产文件与4个测试适配文件改变；历史结果和原图相关跟踪文件均未改。三份记录文档只追加并另验旧正文前缀。

### 63.2 修改文件及理由

| 文件 | 本轮修改与理由 |
| --- | --- |
| experiment/acceptance_cache.py（新增） | 完整验收后排他封存缓存；可信 seal SHA 由活跃父控制器 ticket 传递；核对 receipt、小文件 SHA、大文件 size/mtime。变化时完整诊断并拒绝继续。 |
| experiment/input_guard.py（新增） | fit 的 start / after_training / after_evaluation 三个完整边界；保存、重载前后检查输入张量、mask、标签、schema、binding；边索引副本内容比较。 |
| experiment/amendment.py（新增） | 限定8个编排/校验文件的独立修订与 seal；其余 runtime 不允许变更；绑定精确证明、原 plan/seal 与用户原文。 |
| experiment/proof_performance.py（新增） | 仅允许指定2个AC节点fold0证明任务；复用保存初值/fit seed；输出目录必须在旧批次外；严格比较数值与预测。 |
| experiment/batch.py | 父控制器建立独立验收缓存代次与进程ticket；串行子进程复用验收；最终verify保留完整核验；不修改旧批次授权。 |
| experiment/run.py | 显式 --amendment / ticket 接入；消除重复启动扫描；仅新路径启用guard；verify/select/summarize完整验收，选型仍只读inner_val指标。 |
| experiment/checkpoint.py | 包装内按guard切换快速校验；保留文件SHA、binding、state digest、格式和加载规则；未启用guard走原路径。 |
| experiment/reporting.py | 仅新增amendment_path参数及向_load_plan传递，统计正文不改；修订验收将这两处还原后核对旧整文件SHA。 |
| tests/test_acceptance_cache.py、test_input_guard.py、test_amendment.py、test_runtime_optimization.py、test_proof_performance.py（新增） | 缓存/20文件流程、张量漂移、修订白名单、旧结果与失败恢复、输出范围和新旧接口回归。 |
| tests/test_batch.py、test_batch_plan.py、test_experiment_run.py、test_reporting.py | 适配新可选参数和完整验收前置；保留数值/选择关键断言。outer_test可被完整性检查读取，但不能进入_selection决策。 |

| 文件 | 原SHA256 | 新SHA256 |
| --- | --- | --- |
| scripts/DFG/dfg_v2/experiment/acceptance_cache.py | 新增 | a6afa11d40334cdbe49abed55e04129246a41ba6eeca8edf344f000544eae145 |
| scripts/DFG/dfg_v2/experiment/amendment.py | 新增 | 5623d85f55eeb2a170ce31ef7858cfe97ee9f0cbf8c0e2b6609eed781caa51d0 |
| scripts/DFG/dfg_v2/experiment/batch.py | 66356c9fc5d37277fcd898573a222abb8b6379326c6f86ffe3ec552efb618c5e | b03543950bd08761cfce181e96bf5841946408a01073400f354b9678ce542a45 |
| scripts/DFG/dfg_v2/experiment/checkpoint.py | ffd47875d23855e6b9889cece1067a01e41d60144d652f8e1a753527b92c607c | 96311a8f8bd2d064d84a396cd2923923c1b4c45cbf5932b865107aaaff4fa3bd |
| scripts/DFG/dfg_v2/experiment/input_guard.py | 新增 | 9b0259334c41b0905605e1af83c6f270b78c5aa0a8423169026fa95ea33413fc |
| scripts/DFG/dfg_v2/experiment/proof_performance.py | 新增 | e6d72edc13ff3125d1ec8cf68173292a5c017dbbc6c1f48079dd4613a904101b |
| scripts/DFG/dfg_v2/experiment/reporting.py | ab1819b6c57a36a67eec30493be9bf565a73dba6e4acb9fdbe9a4d6762488626 | 4d4064d6ed1420a835b804261eb9c7612b9bc3daeeade3f6424e6f085003a4b2 |
| scripts/DFG/dfg_v2/experiment/run.py | ca18d0c73eaf5c12610d378cce0af52ac1d3e231be7f166727213075dc1594e2 | 3670d4e6b7e953ec705e9863e5011b518a111bf74007be2a3a4e5833a3e5da2c |


### 63.3 用户选择与具体实施

1. 用户已批准：DGL 0.6.1 的边视图共享内存但不共享 PyTorch _version，单凭指针/版本会漏掉端点修改。因此增加启动副本与 torch.equal 内容比较，不重建图、不改消息传递；批准原文“同意增加边索引内容比较（推荐）”，完整问题和本轮请求在 user_decisions.json。
2. 缓存只跟随实际完整验收依赖。开发期实测发现泛化递归追踪历史授权中的所有路径，会误把历史 PROMPTS.md 内容要求套到本轮已更新文档。已改为精确依赖清单；没有修改旧授权，也没有一概排除 Markdown：阶段B依赖的 interim 报告仍必须核验。
3. 成功结果之后出现新的不完整/失败 attempt 必须报错，不能让旧成功缓存掩盖；此前失败、后来显式重试成功可以验收。没有无限重试、没有epoch续训。
4. 缓存不把磁盘自报SHA作为可信根。父进程保存seal SHA，ticket绑定进程PID与启动身份、计划、授权、修订和job；过期、错任务或直接绕过控制器的调用被拒绝。
5. “文件哈希一次”只指guard生命周期。计划加载、冻结trainer原有read_labels和最终验收仍按原逻辑核验。target代理仅记录原targets()返回值，没有提前读取outer_test监督或评分。
6. 原native checkpoint不改；包装复制的restore路径在文件头记录来源SHA 7ccef05371f0324271986dce7d274f3a81a45a9af0e3fe10e08c018dcdd2fb99。checkpoint保存格式、每次严格更低val loss保存best、last辅助、8次重载规则均保持。
7. 可选GPU采样对照未执行，采样间隔保持0.5秒。未增加额外旧代码重跑：两次证明已直接与历史A逐位相同，无需触发允许的legacy对照。
8. 快速元数据缓存不是防恶意篡改系统：同时恢复大小与mtime的内容变化可能不被该快速分支发现；最终完整SHA验收仍执行。普通Tensor通过.data绕过_version也不保证即时捕获，三个完整边界仍核对输入指纹；DGL已知视图漏洞单独用内容比较处理。

### 63.4 等价性与完整验收

仅运行 access_control_node/0/1/G0、access_control_node/0/1/G3R 两项新目录证明，复用原未训练初值与fit seed，没有重训正式A或启动B。G0运行20轮（0-based best=12、last=19），G3R运行23轮（best=15、last=22）。

两个任务六项比较全部为true：history损失/学习率/Adam beta/patience/best保存事件、epoch、best state、last state、inner_val预测、outer_test预测；最大损失绝对差均为0.0。binding、initialization_ref、effective_config、model_input相同；预测按完整身份及全部内容比较，不按行数猜测。四个state_dict摘要与旧A一致，见equivalence_result.json。没有放宽阈值，也未触发legacy重跑。

最终batch.verify_stage(A, amendment_path=...)绕过缓存重新核验60/60，耗时200.22秒；正式结果仍G0=30、G3R=30、B=0。新增两项是proof_only/formal_result=false，不进入正式指标。

### 63.5 性能测量与阶段B预算

| 指标（秒） | G0 | G3R |
| --- | ---: | ---: |
| 旧阶段A子进程总耗时 | 537.595 | 582.927 |
| 新证明命令总耗时 | 100.263 | 136.503 |
| 旧进程启动→attempt记录 | 339.232 | 344.231 |
| 新worker入口→fit之前（不含导入） | 10.174 | 9.724 |
| 旧result.seconds | 170.856 | 205.172 |
| 新result.seconds | 67.727 | 103.101 |
| 新result加计时器外首尾完整校验 | 73.154 | 109.781 |
| 旧保存轮−非保存轮均值差（仅代理） | 3.672 | 4.055 |
| 新best保存函数均值（实测） | 0.443 | 0.549 |
| 新训练后评估窗口（实测） | 9.070 | 11.922 |

两项各13次best保存、1次last保存、8次重载，guard均为3次完整校验、46次快速检查。G0/G3R最低整卡空闲1202/864MiB，无OOM、非有限值、memory_tight或possible_memory_spill；G3R的70条训练支持canonical消息梯度验收通过，2条heldout-only保留并不要求非零训练梯度。

旧进程在阶段A第41/42项位置承担此前结果的重复验收，新proof只独立核验旧参照，不承担正式controller的全部工作；新before_fit还排除Python导入。因此上表不能证明所有阶段B任务有相同倍数提速。新result.seconds不包含guard启动与结束深验，已另列加回值，避免通过移动计时边界夸大收益。旧日志没有独立保存/评估函数计时：保存轮差值受训练和系统负载影响，只作代理；旧result减轮次合计的74.673/73.560秒还包含其他工作，不能称为精确旧评估耗时。旧last.pt→result.json mtime间隔也不当纯评估计时。

独立真实缓存微测：完整验收1.8614秒，连同排他seal创建2.0013秒；三次命中为0.002231/0.002056/0.002447秒，32个依赖、185558538字节，不加载GPU。它直接测量缓存路径，未将全部旧启动时间归因到单个函数。

阶段B仍是原90项。按两个20/23epoch AC节点proof简单外推，90项同规模约2.51–3.41小时；其他任务、剖面、早停轮数和4GiB资源负载尚未实测。暂作工程预算3–6小时，最终完整验收与报告另留15–30分钟，保守预留6–8小时；不是测得的90任务时长或保证上界。等待阶段B独立授权，不改变配置以迎合估计。

### 63.6 测试命令、失败处理与最终结果

最终冻结代码测试命令（mando环境，PYTHONDONTWRITEBYTECODE=1、OMP_NUM_THREADS=2、MKL_NUM_THREADS=2及原TREE_SITTER_LIB_DIR）：

```bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
```

- v2：2108 passed，0 failed/errors/skipped，128.40秒，8条既有弃用警告。
- 旧DDG与graph_utils：223 passed，0 failed/errors/skipped，3.05秒，29条既有弃用警告。
- 合计2331项；前期定向测试包含于全量，不重复计数。警告是DGL的distutils版本比较与NetworkX gpickle弃用，未升级依赖。
- 合成20成功job与20文件实际CPU流程涵盖缓存命中、size/mtime/删除变化后完整诊断并报错、seal/可信锚篡改、失败attempt阻断、旧失败后成功，以及阶段结束verify/select/summarize仍完整核验。独立input_guard测试验证_version、schema、mask/标签、DGL端点内容变化与懒targets。
- 开发期间有旧测试mock接口及新增完整验收前置不匹配的失败；已修复fixture并保留选择/数值断言，失败日志保留。真实缓存benchmark第一次因历史PROMPTS的过宽依赖追踪失败，未生成成功seal；修正后v2 benchmark通过。没有掩盖训练失败或放宽数值容差。
- 实际argv、JUnit与输出为v2_frozen.command.json/.xml/.log、legacy_frozen.command.json/.xml/.log。

### 63.7 修订封存、运行入口与停止位置

- stage_B_amendment.json SHA256：d2c255fb50636f91066cd2a7503715619f5bdb422af3c884727557d261631c8f
- stage_B_amendment.seal.json SHA256：6d4bc3298d89f3fdc5d133dd4871b5f3b91a37327e824bcad5ef29575bd862b1
- proof/equivalence_result.json SHA256：a220362634e3a238e04017d4b42bd880265535544c2d14e4341704a0e6462b43
- performance_summary.json SHA256：dac88d56e4825d015881e88748dbabebfb211a6c895591bdd5f01fbea71c9439
- stage_A_final_full_verification.json SHA256：b57f65c2e0140a37dc7409543c16148a0521399aa365c18a5c6c71e3e33452a7

stage_B_amendment在新prompt8b0_v1目录排他创建，execution_authorized=false；旧plan/seal与历史A保持只读。完整报告PROMPT8B0_REPORT.md；本节与HANDOVER、PROGRESS按原格式追加，不替换旧文。

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
PLAN=scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/plan.json
AMENDMENT=scripts/DFG/experiments/artifacts/dfg_v2/prompt8b0_v1/stage_B_amendment.json
python -B -m scripts.DFG.dfg_v2.experiment.amendment verify --plan "$PLAN" --amendment "$AMENDMENT"
python -B -m scripts.DFG.dfg_v2.experiment.batch verify --plan "$PLAN" --stage A --amendment "$AMENDMENT"
```

本轮两次证明的实际入口为 proof_performance worker --plan <原plan> --output <新proof任务目录> --job access_control_node/0/1/G0 或 G3R；没有--legacy，保存完整argv，不应对已存在证明目录重复执行。随后proof_performance summarize封存equivalence_result。

后续阶段B入口已支持 batch execute --plan <原plan> --stage B --amendment <本次修订> --authorization-record <新的B授权记录>。新的授权文件本轮尚未创建，也未执行该命令；不能用阶段A或8B.0证明授权替代。成功任务验收后复用，失败需明确处置，不自动重试。阶段结束仍使用带--amendment的verify/select/summarize；selection只按原inner_val规则。

最终正式实验按用户安排在显存充足的服务器整批运行；当前RTX3050 4GiB只是本机开发限制。服务器尚未部署或实际验收，未来仍需核验环境、输入、初始化与独立批次身份，不混合服务器和本机成绩。当前停止在8B.0验收与修订登记：未执行90项B、未选G*、未做完整Holm、额外seed、其他五类或模型改造。按共享上下文仅本地提交，不自动push。


## 64. 2026-10-28：DFG v2 Prompt 8B 阶段B正式执行（Codex）

### 64.1 开始版本与授权

工作树/home/zhao/SmartContract/ge-sc-llm-ddg-v11，分支dfg-v2，起点220d258f284dacd52374ba95c7284f461005a23e，git pull --ff-only为Already up to date，原跟踪工作树干净。已完整读取共享上下文及更新4.10c；只读双路复核未发现执行接口阻断，无需修改生产代码或改变方案。新授权路径prompt8_v1/batch1/stage_B_authorization.json，SHA 5437695492ebacfde65f111275cb4d5ad0e60e7a86c3f609fb8f7fbbd8558f41。授权原文为本轮用户完整请求；version=prompt8-stage-execution-authorization-v1，approved=true/stage=B/90项，包含原顺序authorized_jobs、plan/seal/SHA、8B.0 amendment及seal、interim_A收据、资源策略和时间。旧准备/A授权、plan/seal、8B.0修订均不覆盖；B授权是独立文件，未伪造旧修订为执行批准。

### 64.2 冻结与资源前提

原plan07f1dbc9…、seal55aebf92…；修订d2c255fb…（8B.0已证明2项逐位一致）通过验证；现存B attempt=0，controller_failures为空。150任务列表与保存初值、图、标签、token、fold、inside_token/shared_projection/mean、学习率、Adam/OneCycle、50轮上限、patience7、delta0.001、严格val loss best均不改。B只执行G1R/G2R/G3，首项reentrancy_contract/0/1/G1R，末项access_control_node/9/1/G3。

预检GPU记录：NVIDIA GeForce RTX 3050 Laptop GPU, 4096 MiB, 467 MiB, 3509 MiB；E实际空闲235186520064字节，WSL虚拟可用另记preflight.json，二者不混淆。资源仍local_dev_v1：每项新进程、启动free≥3000MiB，运行memory_tight仅提醒，OOM/非有限值/校验失败停止，0.5秒采样不变。产物在E承载的WSL中，不清理旧数据、不向C盘写大型结果。

### 64.3 执行与结果读取边界（启动记录）

新prompt8b_v1/before.json记录开始时全部跟踪文件SHA和runtime；preflight.json登记身份/资源。先运行v2全部测试与旧DDG回归，成功后原batch execute --stage B --amendment ... --authorization-record ...；实际argv和输出独立保存stage_B_execute.started.json/.command.json/.log。父进程先完整验收既有A并建立新缓存代次；每个B fit独立子进程单GPU串行，失败保留且不自动retry；当前没有完整结果，不提前报告F1。

结束依次batch verify B、run verify 150、run select、run summarize，均显式带amendment。全部验收后才读成绩；独立核验A旧receipt和G3R−G0表格一致。Holm由pending转为完整家族、机制表改用G*属于预定变化；补seed条件从selection记录，本轮只报告不执行。协议dfg-v2-nested-v1，inner_train训练、inner_val早停/选G*、outer_test训练后评分；全固定图前向，并非新的外部来源独立测试，不沿用旧paper_kfold称谓。

最终服务器显存充足是用户后续安排；当前4GiB仅本机限制，服务器未部署/验收，后续整批运行且不混本机成绩。本节是开始记录，完成或失败结论另行追加；未运行聚合诊断、额外seed、其他五类或服务器迁移。修改与记录AI：Codex。


### 64.4 正式完成、全部验收与收尾命令（2026-10-28，Codex）

阶段B固定90项全部attempt_001成功，无失败、无重试、无删折；阶段A60项只读复用，完整矩阵150/150。控制器返回0，执行耗时16611.179秒（4.614小时）；阶段结束后另外完成batch verify B、run verify150、run select、run summarize，均显式使用原amendment，完整SHA检查没有省略。没有把8B.0的两次证明或此前smoke计入正式150项。

| 记录名 | 退出码 | 实际秒数 |
| --- | --- | --- |
| stage_B_execute | 0 | 16611.18 |
| stage_B_final_verify | 0 | 361.22 |
| all_150_verify | 0 | 542.51 |
| select | 0 | 745.36 |
| summarize | 0 | 1358.12 |
| v2_final | 0 | 143.96 |
| legacy_final | 0 | 7.69 |

收尾命令的完整argv/日志/退出码在prompt8b_v1/<记录名>.command.json/.log。select和summarize各自仍包含完整验收及身份核对，收尾时间另列，不算新增训练或GPU fit时间。

### 64.5 主结果和辅助结果

本轮为dfg-v2-nested-v1：inner_train更新参数，inner_val选择best和全局G*，outer_test只作结束评分；完整固定任务图前向，节点按原HCG节点计分且排除env_source。不是旧paper_kfold的CV validation，也不是新的外部独立数据测试。G0是作者下载图在本地冻结协议下训练所得基线，非论文表格原始数字。

G1R=局部DATA_DEF_USE及显式REV；G2R再加状态读写锚点关系及REV；G3R再加ENV_FLOW/REV及env_source；G3为三层全部正向的方向消融。反向关系在模型输入层生成，不修改原NetworkX原边。生产代码、DDG算法、模型、标签、token、折、原初值和超参数本轮均零改动，复用8B.0已批准的编排修订。

best主终点Buggy-F1，百分数，等权折均值±样本标准差：

| 任务 | G0 | G1R | G2R | G3R | G3 |
| --- | --- | --- | --- | --- | --- |
| 重入合约 | 92.7326 ± 5.4566 | 94.8490 ± 6.3676 | 94.8490 ± 6.3676 | 94.1612 ± 6.3579 | 94.8490 ± 6.3676 |
| 重入节点 | 96.4276 ± 6.5918 | 96.4492 ± 6.6020 | 96.9420 ± 6.6318 | 96.9344 ± 6.6127 | 96.8842 ± 6.6348 |
| 访问控制合约 | 94.6066 ± 1.6532 | 95.4037 ± 0.2268 | 95.4075 ± 3.2189 | 95.4075 ± 3.2189 | 95.4733 ± 0.3447 |
| 访问控制节点 | 96.1753 ± 6.2062 | 96.0510 ± 6.0462 | 95.6227 ± 5.9501 | 95.9716 ± 6.1255 | 95.9405 ± 6.0831 |

last辅助结果，不能替换best：

| 任务 | G0 | G1R | G2R | G3R | G3 |
| --- | --- | --- | --- | --- | --- |
| 重入合约 | 92.1620 ± 3.0510 | 94.9699 ± 4.2352 | 94.9699 ± 4.2352 | 95.7037 ± 4.7257 | 94.3262 ± 4.1789 |
| 重入节点 | 97.0827 ± 6.6227 | 96.8179 ± 6.6368 | 97.3801 ± 6.6268 | 97.1568 ± 6.4290 | 97.3428 ± 6.5011 |
| 访问控制合约 | 86.6580 ± 6.9124 | 84.2008 ± 5.6772 | 84.8065 ± 5.9793 | 84.9255 ± 5.7693 | 83.9763 ± 5.2135 |
| 访问控制节点 | 93.9087 ± 5.7938 | 94.1699 ± 6.4748 | 95.4570 ± 5.7513 | 94.7086 ± 5.9949 | 94.7351 ± 6.0385 |

BF1之外的Macro-F1、Precision、Recall和每折混淆矩阵、逐文件结果、pooled OOF、配对bootstrap区间/A12/Wilcoxon/Holm、方向消融、错误变化、争议文件敏感性、G*的1/2跳邻域机制表均在scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/。mean/std是折的描述统计，不是独立seed方差；不把节点数当作独立实验次数。

### 64.6 选型与结论边界

预注册主要对比保持为G3R−G0的best outer-test Buggy-F1；选择G*=G2R不能取代该终点。G3R−G0的四任务差值依次+1.4286/+0.5068/+0.8009/−0.2037pp，重入节点10折全提升、该task/checkpoint/metric家族Holm p=0.0078125；访问控制节点没有收益。自动REPORT前言保留通用的“阶段A等待阶段B补Holm”说明，完整表中的32个家族已经补齐/标明合约描述性状态，不表示本批统计仍待完成；旧封存报告正文不改。

selection.json按全部inner_val.best BF1先任务内折均值、再四任务等权选择，G*=G2R。内层均值G0=95.66258751，G2R=96.49445093，差+0.83186342pp。完整候选/矩阵为true、outer_test_used=false；未按outer_test选更有利剖面。selection SHA 4c78edc2a1921cc9d4c08d5bcb571efe4c4855580beedee6c8f70bc59253bdad，封存150份收据；选择结果与独立公式重算一致。

additional_seed_condition_met=true，但additional_seed_execution_authorized=false。本轮只报告条件，不开启新seed、聚合诊断、其余五类、推理或服务器迁移。G*是所有折内层分数汇总的全局剖面，不是每个外层折重新选型；无新增外部独立测试。

收益混合：重入节点G2R/G3R/G3相对G0均10折提升；G2R均值约+0.5145pp。访问控制节点best四个增强剖面均下降，G2R约−0.5526pp；两项合约提升集中少数折。last方向并不总一致，尤其访问控制合约全部低于G0，而访问控制节点last均值转正，不能择优替换终点。统计仅在对应task/checkpoint/metric的四项对G0家族内作Holm，方向消融单列，不作所有指标总体显著的宣称。

G2R相对G0的best节点错误：重入353→292，纠正79、新增18；重入buggy_18为221→219。访问控制207→243，纠正8、新增44；AC buggy_18仍94、buggy_26仍42，parity_wallet_bug_2为3→2。同名文件按类别/源码SHA区分；“错误”均指相对冻结作者标签，不能直接当作真实漏洞裁定。新增参数、聚合与优化轨迹也变化，不能把差值全部解释为纯依赖语义因果贡献。

### 64.7 资源、梯度与代码不变量

新B90项fit内部累计8743.099秒（2.429小时，含fit内部验证/保存/重载/导出），控制器整体4.614小时；不将二者差额全部归因于打印日志。B峰值allocated/reserved=1829.03/2026MiB，整卡最低free=53MiB，7项memory_tight，0项possible_memory_spill。全部150项累计fit内部24945.765秒，峰值1893.47/2148MiB、最低free18MiB（来自历史A），12项memory_tight、1项时长提醒；均无OOM或非有限值失败，时长提醒不证明显存换出。

全部150项保存的best/last在inner_val和outer_test逐位重载一致，无评分时创建新参数、无outer标签参与优化。首轮5923条fit×新增canonical记录有训练支持且消息梯度非零；287条没有训练支持，按策略保留，不要求非零监督梯度。这不是5923种全局不同关系。来源resource_invariant_audit.json。

298个运行源码SHA与开始快照完全一致；原plan、seal、amendment及阶段A原产物不变。只追加三份文档、新建PROMPT8B_REPORT.md和旁路审计/统计产物；未修改任何训练计算。

### 64.8 独立复核与测试

- 最终全v2：2108 passed、8条警告，旧DDG/graph_utils：223 passed、29条警告；共2331项不同测试通过，0失败/错误/跳过。前置与结束运行同一套，不累计为4662个不同测试。警告为既有DGL distutils和NetworkX gpickle弃用提示。
- 独立JSON审计对150项、256份源码SHA、冻结划分/节点身份/监督mask/跨profile目标一致性复算；独立二分类公式得到600逐折、3840逐文件、80 pooled OOF及320均值/标准差记录；600逐折、3840逐文件、80 pooled及best/last各80条均值/标准差已逐项对照正式报告，最大绝对差2.842170943040401e-14。合约target直接对冻结graph_labels.json；独立脚本的原图pickle直接读取被自动审批拒绝，改用JSON核验，不绕过。节点原图直接标签对照由官方full verify的_validate_predictions承担（read_graph→get_node_label→按source_file/original_node_id严格比target），不把两条证据链混写。
- 阶段A18份旧报告文件及60收据/120预测SHA不变，13张共同表5371行精确一致（含32组G3R−G0配对原始统计）；完整报告增加Holm家族及G3R−G3，机制表从中间固定G3R换到已选G2R，属于预登记变化。详细逐项审计见prompt8b_v1/independent_stage_a/audit.json。
- 独立指标脚本及comparison.json位于prompt8b_v1/independent_metrics/。未重写生产指标函数，浮点比较容差1e-10，历史A共同表要求精确一致。
- 人工512/111条依赖边抽查表仍未填写，报告明确“未完成”；自动Oracle、事件审计或模型梯度不能替代人工精确率。未宣称完整Solidity DFG/语义正确性或跨语料泛化已证明。

### 64.9 产物与停止点

正式报告：scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/REPORT.md；结构化report.json及15份CSV由report_receipt绑定。本轮说明：scripts/DFG/dfg_v2/PROMPT8B_REPORT.md；交接和PROGRESS同步追加，修改AI均标Codex。新核验记录在prompt8b_v1，旧A不覆盖；原150项计划、各best/last checkpoint仍在原目录。仅在验收完成后按共享上下文本地git commit，不自动push。

可只读核验（保持mando环境及原TREE_SITTER_LIB_DIR、OMP/MKL=2）：

```bash
PLAN=scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/plan.json
AMENDMENT=scripts/DFG/experiments/artifacts/dfg_v2/prompt8b0_v1/stage_B_amendment.json
python -B -m scripts.DFG.dfg_v2.experiment.batch verify --plan "$PLAN" --stage B --amendment "$AMENDMENT"
python -B -m scripts.DFG.dfg_v2.experiment.run verify --plan "$PLAN" --amendment "$AMENDMENT"
```

select/summarize已经成功且排他封存，不对原目录重复执行或覆盖。完整实际命令见command.json。最终实验将按用户安排在显存充足的服务器整批运行；当前RTX3050 4GiB只约束本机。服务器尚未部署或实际验收，后续不能混合本机与服务器成绩。 本轮在150项完整报告与文档交付处停止，没有自动继续更多训练或修改模型。


**64.10 2026-10-28 Prompt 8B GitHub归档补记（Codex）**

用户在结果完成后明确要求推送GitHub。已核对dfg-v2本地HEAD=22a57fc，已跟踪工作树无其他修改；实时远端仍为220d258。复用阶段A归档方式，范围限prompt8_v1新增文件、prompt8b0_v1和prompt8b_v1中的结果与验收文本。共2811个文件、871490009字节；新增正式result.json为90份，G1R/G2R/G3各30，A60不改不重训。逐文件原路径/大小/SHA256见docs/github_archive_prompt8b_2026-10-28.json。

summary.json（306458598字节）和stage_A_final_full_verification.json（101952163字节）保留原文件，另建确定性gzip副本（mtime=0），实际解压SHA与源文件完全相等，上传副本均低于90MiB。此为归档表示调整，不改变任何实验算法、数据或结果；旧收据仍绑定原JSON。其余选中文本保持原字节，拒绝密钥/token样式文本、符号链接和意外格式，模型权重、临时锁以及既有输入二进制不提交。

WSL直连失败原因为github.com DNS解析；采用项目已验证的Windows Git联网与WSL gh凭据助手，临时配置且不读出凭据、不改全局Git/DNS/代理。仅正常push origin HEAD:refs/heads/dfg-v2；远端SHA必须与本地一致才能报告完成。没有生产代码变更，因此本轮不重复2331项已通过的算法/训练测试；执行逐文件摘要、压缩回读、归档范围和Git检查。Git归档不等同完整权重/图资产云备份；人工依赖证据审阅未完成的限制继续保留。

归档核验：2811个Git暂存blob的SHA256与清单及原文件逐一相同，三份文档保持旧正文前缀不变。默认git diff --check对既有CSV的CRLF、历史测试日志/XML中的行尾空白和已封存自动报告末尾空行提出格式提示；为保持封存SHA，不修剪原产物。新写说明文档的diff --check单独通过。


## 65. 2026-10-28/29 Prompt 8C：完整诊断与实施记录（Codex）


实施与复核：Codex。工作树 `ge-sc-llm-ddg-v11`，分支 `dfg-v2`，起点 `ad2c8fe`。依据更新后的 PROMPTS §4.1、§4.10d。日期：2026-10-28/29。

本轮没有新训练、没有修改 DDG/HGT/tokenizer、冻结图/标签/折、150项历史结果、原 plan/seal/selection 或阶段 A/B 报告。新增逻辑均在 `diagnostics8c/`，新产物均在 `scripts/DFG/experiments/artifacts/dfg_v2/prompt8c_v1/`。E 的20次拟合仅有计划，仍未授权。

### 65.1 用户已批准的三项口径调整

1. 150项全部验收；100项节点结果做 orig/C1/C2，50项合约结果仅原标签分层参考，不把节点标签推断套到合约标签。
2. Wilson95%区间仅用于 pooled Precision/Recall，BF1只给点估计；非SolidiFI不计算折均值。节点/文件/克隆相关性使区间仅为描述。C1/C2不是已验证的漏洞真值。
3. G0P保留G0节点/特征/类型，只匹配原目标类型在G3R中的canonical数量，不新增env_source；证明限于相同输入的一层mean分母，不称最终logits固定倍数缩放。

其余调整均是诊断接口与正确性修复，没有改变上述实验方案，详见第8节及 training_changes §65。

### 65.2 A：标签证据

|项目|重入节点|访问控制节点|
|---|---:|---:|
|审计文件/节点|71/12036|57/7710|
|疑似截断文件|buggy_18|buggy_18、buggy_26|
|规则为正但冻结标签为0|214|93、42|
|非截断规则一致率|10467/10467|6755/6764|
|orig→C1正例数|6570→6784|2977→3112|
|溢出候选|0|30|
|C2排除节点|230|421|

候选规则严格按文档：非容器范围与映射后的BugLog行集合求交，contract_declaration只查起始行；library保持范围规则。C2的容器排除包括contract/library；仅作为评分视图排除，不从图或数据集中删除。

三个文件的已标正节点起点边界换回原始行分别为111、89、103，与首个重叠CSV条目的起始行一致。但节点附带的作者漏洞行列表仍存在后续高行号，最大为840、687、687，其中41、23、19行超出cleaned文件。因此“截断”指观测到的缺失正例模式，不能据此证明作者转换代码遇到重叠就停止，也不能说附带列表在73/55/83行字面结束。节点覆盖末行、节点起始行、附带标注最大行分别保存。

80份CSV均与SolidiFI固定commit `4b0573e1b3f7031396de6f48f7f3e7380222ad3a` 的Git对象逐字节相同；128份源码按manifest SHA核验，19746个节点直接对照冻结HCG target/source/type/coordinates。源码坐标转换用去注释、去空白后的顺序匹配，字符串内的注释符保留。

parity_wallet_bug_2的17行cleaned视图与原始注释226/233，以及0x627fa62…的raw94调用与changeOwner标签证据均单列在A/audit.json；不据此直接修改原标签。溢出仅为注入名称范围之外的候选，未经人工语义确认。

与参考审查脚本逐项对照424项：422项一致。两处差异都是buggy_35的未映射行计数：本实现0，参考1；参考脚本先处理块注释，将 `//*****` 中的字符错误识别为块注释开头，吞掉后续library SafeMath。保留差异与最小回归证据。截断清单、规则一致率和各剖面TP/FP/FN一致。

### 65.3 B：冻结预测的敏感性重评分

150/150原指标独立复算通过，最大浮点差 `1.421e-14`。G0是作者图结构/标签配合本地冻结token特征与协议训练的基线，不是论文原始数字。指标按HCG节点计分，不是按源码行去重后的指标。原标签仍是主结果；下表为诊断视图的best节点BF1等权折均值（%），不替换旧报告：

|任务/视图|G0|G2R|G3R|不学习的标识符规则|
|---|---:|---:|---:|---:|
|重入C1|98.49374|99.02494|99.01731|99.44418|
|重入C2|98.61818|99.10896|99.14177|99.48635|
|访问控制C1|98.76959|98.21754|98.56587|98.97434|
|访问控制C2|99.43359|98.86686|99.21690|99.62866|

补全疑似缺失标签提高绝对分数，却没有改变访问控制增强图落后于G0的方向。仅检查txorigin/re_ent名称的无学习规则已接近99%，表明合成注入特征使该评价具有很强的词法可预测性。

nonSolidiFI原标签pooled：访问控制G0/G2R/G3R均TP=0、FN=20，G1R为TP=1/FN=19；重入G0 TP/FP/FN=16/25/17、G2R=15/20/18、G3R=17/23/16。样本少、标签含争议，不宣称精确泛化水平；也不能把总体接近99%理解成真实合约上已接近完美。

B输出820条折指标、138条pooled、92条折均值、304条指标配对汇总及2720条配对折指标。没有增加Holm家族、重新选择G*或替换best/last规则。

### 65.4 C：实际模型图的结构

实际训练图中，重入193项、访问控制218项modifier_invocation语法均没有独立HCG调用节点；其中唯一绑定到modifier定义的178/195项，基类构造语法9/9项，无法确认6/14项。也核对了调用AST全部后代及节点文本，未发现遗漏的独立锚点。因此应报告“没有节点”，不能误称“节点入出度0”。

原NX图没有对应函数到modifier定义的直接或两跳路径。模型反射图中90/109项存在结构性两跳路径，常经合约容器；这不证明modifier执行/守卫语义已编码，且五个剖面相同。

G0原节点孤立数：重入1360/12036，访问控制513/7710；G2R/G3R为223/12036、233/7710。新增边改善连接覆盖，不等于所有连接具有正确漏洞语义。

cross mean每个目标类型的canonical数量（G0/G1R/G2R/G3R/G3）：
- expression_statement：两个任务均18/29/31/32/25。
- new_variable：重入16/26/36/37/24，访问控制15/25/36/37/23。参考表仅吻合访问控制，不宜直接套给重入。
- 实际schema没有全局空关系，但单节点没有某关系入边时仍得到零帧。
- 已保存安装DGL0.6.1的reduce_dict_data源码与SHA，确认stack后对关系帧mean。

### 65.5 D：只改注入标识符的checkpoint诊断

100项best置换前向全部完成，另有1项未改写门槛前向；本轮训练0次、optimizer更新0次。门槛argmax及float32正类概率与归档逐位一致，差值0；原归档不含logits，不声称比较了归档logits。

节点BF1等权折均值（%），每个剖面覆盖冻结10折：

|任务|剖面|orig未改名|orig改名后|C1未改名|C1改名后|分类改变节点数|
|---|---|---:|---:|---:|---:|---:|
|重入|G0|96.42758|35.61360|98.49374|35.97023|5274|
|重入|G1R|96.44921|38.12496|98.51904|38.55483|5151|
|重入|G2R|96.94204|36.83743|99.02494|37.08333|5301|
|重入|G3R|96.93441|38.48659|99.01731|38.88253|5169|
|重入|G3|96.88416|37.33155|98.95103|37.57524|5232|
|访问控制|G0|96.17531|10.70292|98.76959|10.85192|2859|
|访问控制|G1R|96.05098|11.47891|98.64649|11.63313|2845|
|访问控制|G2R|95.62274|19.88883|98.21754|19.78187|2686|
|访问控制|G3R|95.97159|10.52591|98.56587|10.65489|2852|
|访问控制|G3|95.94051|14.69410|98.53520|14.68959|2797|

G0重入Precision/Recall由94.88375/98.70072变为90.39494/22.65301；访问控制由94.95208/98.12521变为73.10469/6.28023，主要增加漏报。五剖面完整逐折、pooled、P/R/Macro-F1、概率变化和文件分布见D/summary的7张CSV。

原分数与B的80项指标完全一致。非SolidiFI在五剖面合计重入5725、访问控制2595行预测，分类及概率均逐位不变。19746原节点文本预检通过：重入5678、访问控制2328节点含目标标识符。

100worker内部合计2324.03秒（38.73分钟，含加载/校验/编码/前向，不是纯GPU时间），另门槛34.67秒；子进程启动开销另计。最大allocated/reserved572.07/588MiB，无OOM/非有限值/正式worker失败或自动重试。

相同文件按原始源码中标识符首次出现顺序映射为idN，跳过已有idN冲突；字符串、注释和其他文本不变。只重编码outer_test的原HCG节点；env_source及其余特征、图结构、标签、权重都保持原样。所有图仍作完整固定图前向。该测试测量词汇置换敏感性，也带来测试时分布变化，不能单独证明“模型只学名称”或分数差异的纯因果来源。

### 65.6 E：G0P计划与停止点

已生成20项未来节点拟合计划及独立seal、授权模板，`execution_authorized=false`、实际fit=0。每折绑定原G0未训练初值SHA、optimizer_steps=0证据、原fit_seed/配置/划分。保留G0节点与特征，重入新增62个、访问控制新增67个空canonical，不新增env_source。

CPU同输入单层证明：mean消息分母公式最大误差1.86e-9，经过原residual/norm的输出公式误差0。共有参数语义对齐完全相同，空关系未用参数确定性零/priority1，不消耗额外训练RNG。多层隐藏状态与attention会继续变化，因此不声称最终logits固定比例缩放。

20fit的历史参考约81–85分钟，未含额外编排/完整验收开销，不保证G0P实际吞吐。本轮不启动该训练，保持授权边界。G0P尚未接入正式训练器白名单；这里只准备了计划、构造辅助函数与数值证明，不声称现有训练CLI已经支持G0P参数。

### 65.7 F：重复样本与未来分组折

256个源码身份、32640对比较，得到2对精确重复、38对近重复、22个近重复连通簇。两个类别各自的buggy_22/buggy_36完全重复，且均跨外层折。

|任务|近重复对|跨外层折对|
|---|---:|---:|
|重入合约|26|17|
|重入节点|21|19|
|访问控制合约|7|7|
|访问控制节点|5|4|

近重复使用去注释、去空白后的SequenceMatcher ratio>=0.98，保持默认autojunk=True并记录排序方向；它是启发式源码相似度，不等同语义等价。连通簇是传递闭包，不表示簇内每对均过阈值。

F提供每簇四任务fold位置、inner train/val暴露和未来服务器分组折方案。当前折没有改变。未来按簇先分组再切外层/内层，可避免已知克隆穿越监督边界；需单独冻结批次，不与当前分数混合。

### 65.8 实施、验证与不变量

新增10个Python模块、README及8组测试；没有修改生产DDG/HGT/tokenizer/训练代码。三个既有记录文档只追加。150项原产物均只读。

开发期问题均单列，未悄悄调整门槛：
- 首次旧全量验证在第2项因新增诊断模块被视为runtime漂移而停止。新增只读历史清单适配，先逐文件核对旧计算SHA，再用原amendment/seal/proof验证；不修改旧seal，不赋予训练权限。之后150/150通过。
- A预检曾将attempt sidecar误当目录、遇None标签元数据；在成功审计前修复，失败记录保留。
- 代码复核发现pydot不会双重转义普通反斜杠；原诊断解码可能误判字符串边界。现只逆转pydot实际转义，加入反斜杠/字符串禁止改写回归。已完成首个诊断的每个最终改写文本SHA重新核对完全一致后复用，无挑分重跑。
- D汇总遇到manifest与冻结TokenEncoder对“原样code”的描述文字不同，仅接受两个已知精确字符串，仍拒绝normalization；未改变配方。首次2231项v2通过后，为新增回归重新运行最终全套。

最终测试：2232 v2 + 223旧DDG/graph_utils = **2455 passed**，0失败/错误/跳过。37条警告为既有DGL distutils/NetworkX gpickle弃用提示。测试子进程隐藏GPU，未与D推断竞争。原tokenizer先全长编码再按冻结规则截取512，日志中的长序列提示不代表此流程发生索引异常。

结束复查3480个受保护输入/产物引用和298个历史计算文件SHA，全部一致；文档追加前旧已跟踪文件零改动。详见protected_integrity.json、final_crosscheck.json。

### 65.9 当前结论与后续边界

本批证据最支持先解决评价可信度：注入词法标记、克隆跨折与标签疑点均有实际证据。DDG在重入的原协议下有小幅增益，但不能据此证明真实漏洞泛化改善；访问控制增强图下降也不能简单归因于DDG关系错误。下一步若获批准，可执行已准备的G0P对照；服务器正式批次应重新冻结分组评估，并明确词法处理和标签口径。

仍未完成：G0P20fit、独立外部测试/分组折训练、额外seed、其余五类、既有512/111条人工依赖证据表。不扩展新关系、状态分析或控制依赖。

最终实验将按用户安排在显存充足的服务器整批运行；当前RTX3050 4GiB仅是本机限制，服务器尚未部署/实测，本机和服务器结果不能混合。

实际命令和API见 diagnostics8c/README.md；完整数字见A/B/C/D/E/F结构化产物。本轮按共享上下文本地提交，**不推送GitHub**，停在E授权点。

### 65.10 文件、命令与实施边界

新增diagnostics8c模块：__init__.py、common.py、labels.py、scoring.py、structure.py、placebo.py、duplicates.py、inference.py、inference_batch.py、inference_summary.py；新增README、PROMPT8C_REPORT.md。新增8组test_prompt8c_*测试：labels/scoring/structure/placebo/duplicates/inference/inference_summary/common。原生产Python文件没有修改。

common只读适配历史验收；labels独立实现并对比参考输出；scoring独立公式复算；inference复用make_model/restore_checkpoint/DfgV2Supervision/TokenEncoder，eval/no_grad，不调用fit或optimizer；batch固定100项串行，首项当前文本SHA相同后复用；summary拒绝缺失/重复/错位/混合来源；structure直接核查实际图；placebo只准备计划；duplicates不改折。

用户三项答复已记录在本节和before.json。没有另改模型方案。诊断代码的pydot转义、历史清单和配方描述适配属于对实际接口的正确性修复，原计算与数值门槛不变。文档首次长脚本跨系统UTF-8传输失败在Python解析阶段，未写文档；改为WSL文件中保存UTF-8脚本执行，未猜测恢复文字。

实际命令/API见diagnostics8c/README.md。最终测试命令：
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
沿用mando及原TREE_SITTER_LIB_DIR，PYTHONDONTWRITEBYTECODE=1，OMP/MKL=2；测试子进程CUDA_VISIBLE_DEVICES=''，推断原CUDA，不切CPU。日志/JUnit在prompt8c_v1/tests。首次2231项v2通过日志保留，新增回归后最终2232项重跑；旧223项不重复累计。

之前只读环境覆盖评述没有产生代码变更；本轮没有扩展环境键、modifier节点或控制依赖。当前诊断不能替代原512/111条人工语义审查。产物写在WSL工作树，没有新checkpoint副本。仅本地提交、不push；E20fit需后续授权及独立接入。


## 66. 2026-10-29 Prompt 8D：300次诊断与分组基准准备（Codex）

日期：2026-10-29；实施与核验：Codex。起点 dfg-v2 @ dd70fb966b64df43ac9e75a6f94f0b675fcaa593。读取更新后的 §4.1/Prompt8D，git pull --ff-only 已同步；未切换、重置或迁移历史实验。

### 66.1 范围和保留项

新增分析位于 diagnostics8d/，新分组基准准备位于 benchmark_v2/，测试位于现有 v2/tests。旧DDG、HGT、tokenizer、原训练器与冻结150项实验均不改。8D产物在独立 prompt8d_v1/，旧8C和失败开发尝试保留。没有新增依赖安装、编译器下载、外部数据上传。

diagnostics8d：__init__.py、renaming.py、prepared.py、inference.py、inference_batch.py、inference_summary.py、stratification.py、line_provenance.py、keyword_baselines.py、README.md。
benchmark_v2：__init__.py、feature_view.py、grouping.py、prepare.py、equivalence.py、README.md。
新增7组test_prompt8d_*测试：readonly、renaming、inference、summary、grouping_plan、benchmark_feature、equivalence。

inference.py只复制调整原8C前向的输入视图装配，头部绑定原文件SHA；继续调用原make_model、restore_checkpoint、DfgV2Supervision、eval/no_grad。原模型数学与512维inside_token配方不变。当前特征是浮点存储的tokenizer ID序列，不是CodeT5隐藏状态。

### 66.2 用户批准的调整与依据

原C要求普通名称与全部标记名称等量、同token长度；80个SolidiFI文件实例均无法满足。用户批准保留B_full100次，另做B_matched100和C_matched100，共300次推断。匹配按文件内唯一名称数量和孤立名称token长度直方图；不把出现频率、修改节点数量说成已匹配。10个AC文件无可匹配名称，仍以恒等映射保留。

未增加新模型、关系、标签修正或正式训练。F仍停在用户选择标签策略、seed集合和本机/服务器的位置。用户先前最终服务器显存充足的安排已记录；本机RTX3050 4GiB只是当前开发限制，尚未核验服务器环境，禁止混合两地成绩。

### 66.3 逐节点改名验收

候选词表固定、确定性生成；检查原源码全部名称碰撞。普通对照名称要求AST可识别的用户声明并排除关键字、内建/全局名及标记名称。字符串和注释不改。
除了孤立标识符token数，还核验每个完整节点文本的未截断长度、每个编辑位置的token区间，以及编辑区间外全部token ID。之后按冻结规则截断/填充512。prepared视图封存源码SHA、文件/节点身份、原/新code和向量摘要、位置证据；每次worker重新核对映射及预期改名节点集合。

80文件共18082个SolidiFI节点。全量标记名称R2585、AC2222；匹配每侧R100、AC146。B_full修改代码节点R5678/AC2328；B_matched310/224；C_matched845/393。两侧修改节点和词法出现数量不同，必须与分数一起解释。
独立CPU审计重新编码6视图的9778条修改文本记录，所有未截断位置与512向量完全一致。部分修改在512之后：R三视图分别1/8/15条、AC1/1/11条文本改变但向量不变，计入代码修改、不计入特征修改。

### 66.4 执行、绑定和失败策略

新执行plan/seal绑定原计划、原150结果验收、原8C门槛、本次GPU恒等门槛、准备视图、用户批准和4个worker源码SHA。固定300任务，单GPU进程串行，每个任务独立进程，错误停止、不自动重试、不切CPU；失败日志不能当作成功复用。

每个worker只替换outer_test文件的输入行，其他特征、原NX属性、全部基础/新增边和模型权重保持。保存原/新概率与argmax，身份按task/fold/file/source SHA/original node ID。最终汇总拒绝缺失、重复、错位、错误收据、过期代码、错图/初值/标签/特征；额外核验当前环境门槛与实际checkpoint/state。该校验只强化证据，不重新跑模型。

原8C的idN、B_full和两匹配子集使用同一已训练best checkpoint；不是中性输入重新训练后的成绩。B_full与idN同时改变替代词token值及位移，不能把差值全部定量归于位移。匹配对照也不能消除词频、语义角色和修改节点暴露的差异。

### 66.5 F：只准备分组基准

256源码身份合并为227个已知近重复/精确重复连通组，保留单例与全部文件。
R合约142文件124组/5折，R节点71文件57组/10折；
AC合约114文件107组/5折，AC节点57文件52组/10折。
30个外层折及各自inner train/val均按组隔离；每文件恰好一次outer，合约各部分均有两个类。分组优先于精确分层，不换seed挑结果。已知文本克隆隔离不等于消除了所有注入模板或语义重复；完整固定任务图前向仍是transductive。

新idN特征视图覆盖全部训练/验证/测试原HCG节点，51490行全部独立重新编码一致；env_source和非SolidiFI保持原输入。40次原/中性视图模型装配核验保持节点/顺序/边/非token属性。原磁盘图不改，只在深复制的图上绑定独立token视图。

L-orig使用冻结作者target。L-audit使用C1 target并将C2排除节点从loss和主评分掩蔽，不删除图节点，不把排除项改成负例。两策略都另报全体原HCG节点的orig辅助分数；合约标签不变。C1/C2仍为诊断假设，不应宣称为确证真值。

170任务=5剖面×30折+G0P×20节点折，默认建议seed1；execution_authorized=false，实际label/seed/location均null。初值须在后续授权执行计划中重新封存，不能复用旧训练权重。配置逐任务沿用实际LR/Adam/OneCycle/50轮/patience7/delta0.001/最低inner_val loss选best，last独立。G0P采用原8C零边分母设计，不新增env_source。
既有训练CLI尚未支持这个完整新计划；未来需要明确feature/label/split/G0P接入测试，不能现在声称已有可执行170训练命令。

### 66.6 数值等价性与开发记录

F特征接入验收使用原G0和恒等视图各1个CPU epoch，共2个optimizer更新、0正式fit。前向、loss、参数、Adam、scheduler数值与best/last评分逐位相同。train loss=0.6978223323822021，inner val loss=0.6693451404571533。
第一次报告只因反序列化scheduler bound-method实例地址不同判失败；原报告保留。新checker核对实际__func__身份及全部数值字段，用保存checkpoint复核通过，额外更新0，未放宽数值容差、未重训。

A初次有38个synthetic else-if节点归属未解析；复用原CFG的return_if_root构造规则补齐准确AST身份，不按最近行猜映射。最终19746节点全部归属可解释。
renaming预检v1-v5均保留：缺少下划线候选；遗漏transfer排除测试；空格前缀token签名；任务feature描述字典差异；长文候选检查性能问题。固定候选库/明确排除/按实际tokenizer配方/安全前缀签名缓存修正后v6全80通过；最终节点全文校验从未放宽，没有正式GPU失败重试。
最终summary额外绑定当前GPU恒等门槛，17项针对篡改的回归通过。2643唯一测试通过（2420v2+223旧），0失败/错误/跳过，8/29条既有DGL/NetworkX弃用警告。第一次2403v2通过记录保留，不重复累计。

### 66.7 资源和未执行事项

历史本机任务中位耗时对应新170任务约8.2791小时，仅计划参考，另需编排、验收和早停变化余量。服务器硬件未指定，1x/2x/4x只是8.279/4.140/2.070小时的条件情景，并非实测预测。
不执行170正式fit、不加seed、不扩展其余5类、不新增关系、不改标签、不运行新的solc验证，不声称完整DDG语义或真实泛化已证明。既有512/111条人工依赖审查未在本轮补齐。

### 66.8 已完成结果与方法限制

|任务|剖面|原特征|8C idN|B全量同长|B匹配标记|C匹配普通名|
|---|---|---:|---:|---:|---:|---:|
|重入节点|G0|96.4276|35.6136|60.1317|95.3652|96.3192|
|重入节点|G1R|96.4492|38.1250|67.3088|95.4647|96.2647|
|重入节点|G2R|96.9420|36.8374|63.5171|95.7962|96.7517|
|重入节点|G3R|96.9344|38.4866|67.7559|95.8106|96.9344|
|重入节点|G3|96.8842|37.3315|62.7965|95.7675|96.3539|
|访问控制节点|G0|96.1753|10.7029|90.1299|95.9495|96.1753|
|访问控制节点|G1R|96.0510|11.4789|94.4348|95.9422|96.0008|
|访问控制节点|G2R|95.6227|19.8888|94.3651|95.5913|95.6382|
|访问控制节点|G3R|95.9716|10.5259|93.3903|95.7184|95.9526|
|访问控制节点|G3|95.9405|14.6941|93.5219|95.7997|95.9556|

**结果需要修正8C的简单解释。** 同长度、同位置改名明显高于原idN干预：重入G0/G3R分别从35.61/38.49到60.13/67.76；访问控制从10.70/10.53到90.13/93.39。因此，旧idN的剧烈降分不能全部解释为“删除注入名称线索”。两种处理的替代token值也不同，本轮未得到位移效应的独立因果估计。

**保持其他token位置不变后，重入仍明显退化。** B_full相对未干预BF1，重入G0/G3R下降36.30/29.18个百分点，访问控制下降6.05/2.58个百分点。这证明冻结模型对这些标识符取值敏感，不能推出它只依赖名称、完全没有学习语义。

|任务/剖面|B_full BF1|Macro-F1|Precision|Recall|
|---|---:|---:|---:|---:|
|重入G0|60.1317|67.6627|92.9512|45.7557|
|重入G3R|67.7559|72.8595|94.4532|53.9605|
|访问控制G0|90.1299|92.2052|94.8041|87.8965|
|访问控制G3R|93.3903|94.8194|95.1568|92.9752|

本小子集里，匹配标记改名比匹配普通名称改名影响更明显。重入G0：95.3652对96.3192；G3R：95.8106对96.9344。访问控制G0：95.9495对96.1753；G3R：95.7184对95.9526。只匹配了R100/2585（3.87%）、AC146/2222（6.57%）个标记名，C又修改了更多节点/词法出现，不能推广为所有普通名称都稳健或严格等剂量因果比较。

以orig pooled错误变化看，B_full的重入G0/G3R分别纠正123/111个旧错、新增3538/3032个错；AC分别纠正0/3、新增316/149。C_matched的重入G3R、AC G0虽然F1和分类都不变，仍分别有6047、2453个节点的正类概率发生变化。分数不变不等于输入没被读入，也不等于隐表示或概率不变。

G3R在B_full干预下高于G0，可描述为本次固定干预下较稳健；它不是重新训练后的外部测试，也不能证明纯DDG语义因果增益，不能据此重新选G*。

匹配保证每文件唯一名称数和孤立token长度直方图；不匹配出现频率、语义角色和受影响节点数。10个AC文件没有可匹配名称，原样保留，不删样本。

|干预|重入/AC唯一名称数|重入/AC修改代码节点数|重入/AC节点文本内改写次数|
|---|---:|---:|---:|
|B_full|2585/2222|5678/2328|14790/7777|
|B_matched|100/146|310/224|522/514|
|C_matched|100/146|845/393|2135/1115|

节点文本可嵌套包含同一源码；词法次数不等于独立源码位置。全部视图核验整段未截断token长度、每处编辑的token区间，以及区间外所有token ID。独立CPU重编码9778条修改记录，证明与512维冻结配方一致。R三组分别1/8/15条、AC1/1/11条改写在截断之外，代码变化但向量不变。

三组非SolidiFI预测逐位不变：每组五剖面共R5725、AC2595行，分类和概率变化均0。汇总按task/fold/file/source SHA/node identity对齐，拒绝缺失/重复/错位/混合来源，绑定当前环境门槛及原checkpoint与state。B_full相对8C idN同时改变替代词token值和位移行为；不能将分差全部当作位移的纯因果贡献。C匹配组的代码暴露量更大，不能把全部差异归结为“标记词特殊性”。



300个worker内部合计6563.23秒（109.39分钟，含加载、校验、前向），子进程墙钟合计7577.46秒；峰值allocated/reserved为572.06/588.00MiB。0失败、0重试、0正式训练。

### 66.9 新发现：F命名政策尚不能消除捷径

# F 选择性 idN 改名的残留标记风险

记录者：codex。本审计只创建本目录新证据，不修改 F 计划/特征、原图/标签、旧改名映射或运行中 B/C worker；无模型前向、无训练。

**已确认：只将注入标记名换成 idN，并没有消除可识别的注入标记类别，而是产生了新的规则性名称族。** F 的现有 feature_view.py 直接复用冻结 8C replacement_map/rewrite_code：仅 txorigin/re_ent 标记名称被改为 id0、id1……，普通名称不改。跨 train/val/test 一致执行可以消除“只在测试集改名”的分布差异，却仍允许模型重新学习 idN 与注入标签的相关性。按克隆组划分也不会自动消除这种跨组规则。

## 证据与复核

本审计读取 A_v2 精确作用域、旧 8C 的100份推理报告映射、原始图 code、已冻结源文件与 node_views。所有剖面的同文件映射必须一致；逐文件检查原 source SHA、映射与旧结果一致、idN 无命名碰撞。全部19,746节点的原 code 改写必须等于 A_v2；函数原文本由冻结 function_compat_span 从同一预处理源码提取，再核对改写后的精确文本，未用反向猜测或近邻行号。

识别规则为完整标识符 id[0-9]+（对应 idN 名称族，排除注释、字符串和长标识符中的子串）。原源码、原节点 code、原函数文本中此类名称均为0；所有新增命中都可追溯到标记名映射，未发现自然存在 idN 的混杂。

|任务/来源|文件身份数|新增名称数（按文件计）|原源码 idN 次数|改名后源码次数|改名后节点 code 次数|OR命中节点|
|---|---:|---:|---:|---:|---:|---:|
|访问控制/SolidiFI|40|2222|0|3333|7777|3160|
|访问控制/nonSolidiFI|17|0|0|0|0|0|
|重入/SolidiFI|40|2585|0|5517|14790|6860|
|重入/nonSolidiFI|31|0|0|0|0|0|

节点 code 计数可能重复原源码内容（例如容器/函数节点包含子语句）；不等于独立源码位置。文件身份总计128，含同名不同任务的独立身份；其中SolidiFI80。

## 无学习基线

预测：当前节点或其 AST 所属函数出现任意 idN 就预测正例。分别导出 node_text、function_text、OR；原始文本、改名后文本、仅新引入名称三个视图均保留。下表为改名后 OR 的 pooled HCG节点指标，不是等权折均值。orig/C1/C2 原样复用冻结诊断标签/掩码，不宣称 C1/C2 为真值。

|任务|来源|标签|评分节点|BF1|Precision|Recall|TN/FP/FN/TP|
|---|---|---|---:|---:|---:|---:|---|
|访问控制|SolidiFI|orig|7191|95.733203|92.658228|99.019276|4002/232/29/2928|
|访问控制|nonSolidiFI|orig|519|0.000000|0.000000|0.000000|499/0/20/0|
|访问控制|SolidiFI|C1|7191|97.952655|96.898734|99.029754|4001/98/30/3062|
|访问控制|nonSolidiFI|C1|519|0.000000|0.000000|0.000000|499/0/20/0|
|访问控制|SolidiFI|C2|7025|99.983625|99.967256|100.000000|3971/1/0/3053|
|访问控制|nonSolidiFI|C2|264|0.000000|0.000000|0.000000|244/0/20/0|
|重入|SolidiFI|orig|10891|97.589012|95.291545|100.000000|4031/323/0/6537|
|重入|nonSolidiFI|orig|1145|0.000000|0.000000|0.000000|1112/0/33/0|
|重入|SolidiFI|C1|10891|99.199177|98.411079|100.000000|4031/109/0/6751|
|重入|nonSolidiFI|C1|1145|0.000000|0.000000|0.000000|1112/0/33/0|
|重入|SolidiFI|C2|10755|99.977786|99.955582|100.000000|4001/3/0/6751|
|重入|nonSolidiFI|C2|1051|0.000000|0.000000|0.000000|1019/0/32/0|

原文本 idN 规则全部预测负例；改名后与“只检测新引入名称”规则逐节点完全相同。已独立用混淆矩阵重算全部108行 BF1，误差低于1e-12。规则无需训练便在SolidiFI C2上达到访问控制99.983625、重入99.977786，而非SolidiFI始终为0。

这证明 idN 变体仍有强烈的合成注入可识别性；**不证明某个 GNN 训练后一定取得上述分数**，也不是未来分组折中的正式成绩。函数 OR 使用完整词法作用域，不能等同于任意模型有限层消息可见范围；仍需保留 node_text/function_text 分解。C2排除了部分节点，不能把接近100的值当成未筛选任务性能。

## 对现有 F 计划的影响

- 现有准备产物应解释为“选择性标记名替换后的分组基准”，不可解释为已剔除全部注入词法捷径的基准。
- 旧8C测试时干预仍可用于判断原模型对原始标记拼写/特征的敏感性；本风险不否定已冻结的诊断结果。
- 若后续研究目标是去除标记捷径，应先向用户说明该风险并确认新的、对普通名称与注入名称一致适用的方案及审计标准。不得在已封存F计划内静默修改映射或重生成特征；本审计未实施任何替代方案。
- 在该决定前，不能用原有“中性化”措辞暗示已经完成 shortcut-free 验收；仍需明确标签视图、seed、执行位置和训练授权。

本目录提供 audit.py、risk.json、pooled_metrics.csv、file_counts.csv、totals.csv。本结果不使用 GPU，不影响运行中300次推理。

复现（已有产物拒绝覆盖）：

    cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
    PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. CUDA_VISIBLE_DEVICES='' python -B scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/F_naming_risk/audit.py

risk.json SHA256：335c349c222d0b171df7cc0871e1a066a5debfd3dc2fda2bbc0fb11fda267537
脚本 SHA256：5fb557bc560a526a6dfd338e8b90c475ed142bc3e0d9ea4839d6b1ff80740d8a


### 66.10 A/D/E及F完整验收

## 本轮范围与最重要结论

日期：2026-10-29；实施与核验：codex。起点为 `dfg-v2@dd70fb966b64df43ac9e75a6f94f0b675fcaa593`。本轮按更新后的共享上下文及 Prompt 8D开展原因诊断，复用既有模型与结果；新增代码在 `diagnostics8d/`、`benchmark_v2/`，新产物独立保存于 `prompt8d_v1/`。原 DDG、HGT、tokenizer、训练器、作者标签、旧图、旧划分及150项正式拟合不变。

**本轮最需要影响下一步决策的发现是：F 只把注入标记名换成 `id0/id1/…`，仍然留下非常容易识别的注入名称类别。** 全部训练/验证/测试一致改名，解决的是只改测试输入造成的分布差异，并不自动消除可学习的标记捷径；按近重复组划分同样不能消除跨组共享的名称规则。因此，F 的工程准备已完成，但“去除泄漏成功”的研究前提未成立。170次正式拟合尚未执行，也没有据此形成新的性能结论。应先说明风险并取得用户对替代方案的批准，不能在已封存计划内静默改名或重建特征。

A/D/E均已完成。B/C的最终模型推断数字在本报告相应结果部分单独列出；本节不以早期单折结果代替完整批次。节点指标按原 HCG 节点身份计算，不是注入点个数，也不是按文件与源码行去重后的指标；`env_source`不参加标签评分。同名文件必须携带任务、来源及source SHA身份。

## A：节点自身文本和所属函数上下文的影响

A只读复用8C的100项节点级best预测，按orig标签重新分层，无新前向或训练。三层互斥，优先a：a为当前节点code实际被改名；b为节点code不变但AST所属函数名改变；c为其余节点。函数归属按精确AST身份，不能按文本包含、最近行或图连通性代替。

最终访问控制7710节点（普通AST7495、合成控制节点215）、重入12036节点（10977、1059）全部完成归属，未解析0。初次审计遗漏38个synthetic else-if节点，原因是原图用根if起始行配合末端else-if代码。仅在新增审计器复用原构图的`return_if_root`身份规则补齐；未改图、标签或模糊匹配。初次产物保留，最终使用独立[A_v2](../scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/A_v2/stratification.json)。

下表仅SolidiFI、orig标签，数值为全部折预测拼接的pooled BF1（%），不是等权折均值；“改名后”为旧8C的idN输入干预。

|任务/剖面|a层节点/正例|a层BF1 原→改名后|b层节点/正例|b层BF1 原→改名后|b层预测翻转|
|---|---:|---:|---:|---:|---:|
|访问控制G0|2328/2133|97.5677→7.6646|832/795|97.7259→22.7074|711|
|访问控制G3R|2328/2133|97.1666→3.7718|832/795|97.7259→28.1481|682|
|重入G0|5678/5393|98.0324→14.4475|1182/1144|98.1912→90.8163|166|
|重入G3R|5678/5393|98.2562→17.8427|1182/1144|98.3663→90.8839|165|

访问控制b层节点自身输入不变，却发生大量翻转，说明影响不限于当前语句文本，图内上下文敏感性已有实际证据。这不能确定某一种边是唯一传播路径，也不能把差值当成DDG语义的纯因果贡献。8C idN同时改变token值、长度和后续位置；B/C继续区分这些因素，但其匹配也有暴露差异。c层两任务均4031节点，访问控制仅29正例、重入0正例；其低BF1应结合组成和误报解释。

## D：作者附带漏洞行集合的来源核查

D固定SolidiFI提交`4b0573e1b3f7031396de6f48f7f3e7380222ad3a`，读取重入、tx.origin各50份源码及CSV，逐份绑定SHA，共100对。按冻结8C的`[loc,loc+length-1]`规则展开并换算坐标；旧8C覆盖的80份文件换算集合逐条一致。

查询是作者正例节点附带的`annotation.lines`并集，**不是正例节点自身源码行的集合，更不是正例节点数量**。分别与同类50份CSV换算集合、合约图和节点图的正例节点端点集合比较；节点`[start,end]`只取两个端点，未扩成区间。

|焦点文件|附带行数/最高行|CSV最近候选/Jaccard|本文件CSV Jaccard|buggy_24 CSV Jaccard|本文件正例端点Jaccard|
|---|---|---|---:|---:|---:|
|重入buggy_18|82/840|buggy_39、49 / 0.225564|0.120235|0.063361|0.475610|
|访问控制buggy_18|46/687|buggy_32 / 0.180952|0.134503|0.053763|0.489362|
|访问控制buggy_26|47/687|buggy_26 / 0.269231|0.269231|0.064865|0.583333|

三个焦点在合约图、节点图的端点候选中均以本文件为第一。预先按任务轮转和数字ID选出的5个非截断对照，其附带行与本文件CSV映射均J=1.0，为提取与坐标复用提供检查。

没有证据认定异常集合误拷自buggy_24。重入buggy_24最高行恰好840，但与重入buggy_18仅交集23、并集363；访问控制buggy_24最高行686，也不等于687。当前只能确认这些作者附带集合与公开CSV换算不一致，不能恢复唯一历史原因。本轮未修正作者标签或删除困难文件。详见[D行来源报告](../scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/D/line_provenance.json)。

## E：去除原标记拼写后的无学习规则

E使用冻结8C idN文本，排除注释、字符串后，访问控制检测`tx.origin`；重入检测`.call.value(`、`.send(`、`.transfer(`，允许空白。主规则为“节点或所属函数文本命中”，另存两者单独结果。它不训练、不选checkpoint、不调阈值，也不声称send/transfer必然为漏洞或已完成所有成员调用绑定。

|任务|来源/标签|评分节点/正例|BF1（%）|Precision（%）|Recall（%）|
|---|---|---:|---:|---:|---:|
|访问控制|SolidiFI/orig|7191/2957|95.6238|92.4534|99.0193|
|访问控制|SolidiFI/C1|7191/3092|97.8431|96.6846|99.0298|
|访问控制|SolidiFI/C2|7025/3053|99.8692|99.7386|100.0000|
|访问控制|nonSolidiFI/orig|519/20|14.2857|25.0000|10.0000|
|重入|SolidiFI/orig|10891/6537|85.0708|89.7031|80.8934|
|重入|SolidiFI/C1|10891/6751|86.3672|92.6378|80.8917|
|重入|SolidiFI/C2|10755/6751|87.0973|94.3341|80.8917|
|重入|nonSolidiFI/orig|1145/33|18.1269|10.0671|90.9091|

这是pooled HCG节点指标，不是折均值。结果说明合成注入标签有很强的词法与函数范围可预测性；非SolidiFI并未呈现相同表现。重入非SolidiFI的高Recall伴随低Precision，不能只报召回。C2进行了评分筛选，访问控制99.8692不能作为未筛选原任务成绩。C1/C2仍是诊断视图，未被确立为真实漏洞标签。Precision/Recall给Wilson描述区间，F1不套Wilson，节点相关性仍限制解释。详见[E规则与完整指标](../scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/E/keyword_baselines.json)。

## F：分组基准的准备结果与新发现的命名风险

F新协议为`dfg-v2-grouped-nested-v1`：外层合约5折、节点10折，各外层训练部分再固定inner train/val；inner val用于早停和best选择，outer留作最终评分。它有独立计划与目录，不覆盖或冒称原paper_kfold结果。完整固定图前向仍是transductive。

已将256个源码身份并为227个已知精确/近重复连通组，保留所有单例和样本。分组优先于完美分层，不更换seed挑结果。

|任务|文件|组|外层折|
|---|---:|---:|---:|
|重入合约|142|124|5|
|访问控制合约|114|107|5|
|重入节点|71|57|10|
|访问控制节点|57|52|10|

全部30折的inner train、inner val、outer test组间隔离，每个文件恰好一次outer，合约每个部分均含两类。已知文本克隆隔离不等于消除所有模板、语义相似性或跨组注入规律。

准备的170任务为5剖面×30折=150，加G0P×20个节点折。G0P延续8C的空关系分母对照，保留G0节点、不新增env_source；未假设旧CLI已支持该新计划。`execution_authorized=false`，实际标签/seed/位置均为空；默认建议L-audit、seed1不等于授权。新初值及feature/label/split/G0P执行绑定还需明确接入与测试，不存在现成可直接执行170次的新训练命令。

标签策略：

- L-orig保留冻结作者target。
- L-audit使用C1 target，并把C2排除项从loss及主评分掩蔽；不删除图节点，不把它们改成负例。重入掩蔽230、访问控制421节点。
- 两者都另报全部原HCG评分节点的orig辅助指标，包含被L-audit掩蔽者；合约标签始终不变。标签支持和计划要求已准备，尚未有新执行器运行验证。
- 各任务LR/Adam/OneCycle/50轮/patience7/delta0.001及最低inner-val-loss选best沿用实际配置；last独立。Holm比较族保留原定义，所选标签为主、orig为辅助，不能择优混报。

工程上，全部原HCG节点的51490行原始/选择性idN特征均独立重新编码一致，20个profile绑定、40次原/改名图装配检查通过。特征仍是512维浮点存储的tokenizer ID序列，不是CodeT5隐藏状态；未改变原tokenizer或HGT。只对深复制NX图绑定独立token视图，原磁盘图、节点、标签、边和其他属性不变，env及非SolidiFI特征保持原样。

但新增只读风险审计确认：原源码、原节点和原函数文本中的完整标识符`id[0-9]+`均为0；选择性改名后，访问控制新增2222个文件内名称、源码出现3333次，重入2585个名称、出现5517次。它们全部源于注入标记映射，普通名称没有同步改名。节点或所属函数出现idN就预测正例，无需训练得到：

|任务|SolidiFI orig BF1|C1 BF1|C2 BF1|C2 TN/FP/FN/TP|
|---|---:|---:|---:|---|
|访问控制|95.7332|97.9527|99.9836|3971/1/0/3053|
|重入|97.5890|99.1992|99.9778|4001/3/0/6751|

两任务nonSolidiFI该规则BF1始终0。108行指标已从混淆矩阵独立复算。这证明规则性新名称仍携带强烈注入身份信息，不证明某GNN重训后必然达到这些分数；函数OR可见完整词法范围，也不能等同于有限层模型的可见范围。C2筛选限制同样适用。

因此，[F独立复核](../scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/F_final_review/review.json)的通过仅指输入、分组、标签mask支持和实现绑定正确，**不构成对“去捷径基准”研究有效性的验收**。后续[F命名风险报告](../scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/F_naming_risk/CAVEAT.md)补充了这一实质限制；原F计划、seal和特征未被改写。可以考虑对普通及注入用户标识符一致适用、带声明绑定与碰撞核验的规范化方案，但这会改变已冻结输入，必须先征求用户并建立新版本。本轮没有擅自实施替代方案。

## 数值验收、保护与剩余边界

特征接入等价验收使用真实重入节点G0，原路径与恒等视图各1个CPU epoch，共2次optimizer更新、0次正式拟合。前向、loss、模型参数、Adam及scheduler数值、预测完全一致；train loss均0.6978223323822021，inner-val loss均0.6693451404571533。初次报告仅因反序列化bound-method实例地址不同判失败，原件保留；后续核对实际`__func__`实现与数值字段，用同一保存checkpoint复核通过，额外更新0，没有放宽数值容差或重训。证据见[等价复核](../scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/F/equivalence_review/equivalence.json)。

F独立复核检查334个引用摘要及全部30划分，并再次独立重新编码所有特征。全项目本轮最终测试2643个唯一用例通过（v2 2420、旧项目223），0失败/错误/跳过；两套分别8/29条既有DGL/NetworkX弃用警告。初次2403项v2通过记录保留但不重复累计。文档更新前保护核验4071个历史引用、298份历史运行源码，差异0、旧受保护tracked改动0，见[保护核验](../scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/protected_pre_documentation.json)。

本轮没有新增正式训练、多seed、其余五类、关系扩展、作者标签修改或新的solc验证。先前512/111条人工依赖审查未在本轮补齐，不能声称完整Solidity DDG已验证。已有checkpoint输入干预揭示敏感性，不能代替改名后重训性能；pooled结果、折均值、诊断标签及外部泛化应分别解释。

用户已说明最终实验会在显存充足的服务器运行，当前RTX3050 4GiB限制只针对本地开发。服务器型号、软件栈与实际性能尚未核验，不能据此承诺耗时或混合本机/服务器结果。历史本机中位耗时推算170任务约8.2791小时，只是未含编排与变化早停的参考；1x/2x/4x服务器情景约8.279/4.140/2.070小时，均非实测。

当前应先确认F新的命名方案及验收标准，再明确标签策略、seed集合和执行位置，封存新执行版本并补接入测试。已准备的[计划/seal与命令记录](../scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/F/execution_command.json)保留；生成命令拒绝覆盖已有F目录，查看应使用只读核验。不能因准备完成而自动启动170次拟合，也不能把旧诊断中的高F1直接作为DDG泛化已获证明的结论。


### 66.11 收尾记录

实际命令完整记录在diagnostics8d/README.md和benchmark_v2/README.md。300份推断收据、指标重算及非SolidiFI不变核验通过。4071历史引用和298计算SHA一致，三份文档旧正文只保留并追加。新增代码14模块、7组测试、2README及报告；不提交大权重或改变旧归档。F170仍未授权，命名策略需先讨论、标签/seed/位置尚未选定。本轮本地commit，不自动push。


Actual test commands in the existing mando environment (PYTHONDONTWRITEBYTECODE=1, OMP/MKL=2, existing TREE_SITTER_LIB_DIR):

    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py


### 2026-10-29 Prompt 8D GitHub结果归档（Codex）

按用户推送请求，在5f31a66代码/报告提交之后，追加1176个Prompt8D文本结果和证据文件（约431.50MiB），覆盖300推断、汇总、审计、测试、候选分组计划及idN命名风险；文件清单见docs/github_archive_prompt8d_2026-10-29.json，说明见同名.md。原文件逐字节保留，4个CPU验收checkpoint和14个特征NPZ留在本地，不修改旧seal/图/标签或重跑模型。三份文档只追加。本次WSL Git直接连接GitHub已成功，正常推送dfg-v2，最终以本地/远端SHA核验一致为完成依据。F170仍未授权，命名替代方案尚需讨论。最终实验使用显存充足服务器的安排保持，当前本机限制与服务器结果不混用。


## 67. 2026-10-29 Prompt 8E：真实名称替换与泄漏门槛验收（Codex）

本节为详细实施记录。用户已批准的接口调整选择为“同意使用仅供验收的内存副本（推荐）”；没有批准改变名称池、门槛或失败后重测。源代码/诊断完成与基准可训练性分别验收。

日期：2026-10-29；修改 AI：Codex。分支：dfg-v2；起始 HEAD：70a37495f800f994812714c0c811a3a3d5a9dc87。

**结论：N-real 的代码、源码/事实核验和命名探针已执行，命名验收未通过，按 Prompt 8E 停止。没有生成可训练的新 170-fit 计划，没有正式训练。** 这不是“全部 8E 后续步骤已经通过”，也不是 DDG 模型的新成绩。

产物目录：[prompt8e_v1](../scripts/DFG/experiments/artifacts/dfg_v2/prompt8e_v1/)。
验收记录：[acceptance_decision.json](../scripts/DFG/experiments/artifacts/dfg_v2/prompt8e_v1/acceptance/acceptance_decision.json)；
完整探针：[summary.json](../scripts/DFG/experiments/artifacts/dfg_v2/prompt8e_v1/probes/summary.json)；
实际命令：[PROMPT8E_README.md](../scripts/DFG/dfg_v2/benchmark_v2/PROMPT8E_README.md)。

### 67.1. 范围与已批准的接口调整

先读取最新 §4.1、Prompt 8E、8D/F 计划与源码；本轮开始的 git pull --ff-only origin dfg-v2 返回 Already up to date。

新增五个旁路模块：

|文件|职责|
|---|---|
|benchmark_v2/real_names.py|七类角色名称池、证据、按出现频率加权的确定性映射、无碰撞与语法核验|
|benchmark_v2/prepare_real.py|绑定 128 份源码、A_v2、旧分组折；预先封存名字和探针定义，执行三个视图|
|benchmark_v2/leakage_probes.py|P1、inner-train 名字记忆 P2、按文件/已知重复组隔离的字符 LR P3|
|benchmark_v2/rename_parity.py|临时 code 改写副本，复用冻结分析器，核验归档/原文/改名事实与端点|
|benchmark_v2/acceptance_real.py|从逐节点预测重算指标、独立秩公式重算 AUC，失败关闭的验收记录|

新增两组测试、独立 README、本报告；三份旧记录只追加。原 DDG/HGT/tokenizer/训练器、图/节点属性/边/标签、特征、分组折及历史结果均不修改。未修改 PROMPTS.md。

**用户批准：** L2/L3 会严格核对源码与 HCG code，改名源码直接配原图会报文本不一致。用户明确同意仅创建内存验收副本，只改副本 code，保持初始节点、边、标签和 token 不变，复用原分析器检查后丢弃。验收过程中依赖层的临时输出也不落盘、不作为训练图。本轮没有重新生成原 CFG/CG。

旧 8D/F plan、seal、特征保持字节不变；“superseded”仅记录在新目录 naming/supersession.json。旧文件本身没有改状态。N-real 失败不使旧 idN 方案重新获得可训练资格。

### 67.2. 名称池、固定映射和语法

128 个源码身份：重入 71、访问控制 57；其中两类各 40 个 SolidiFI 文件。以 source SHA 区分同名文件。沿用 A_v2 精确函数 AST 作用域，所有归档的注入函数范围均有精确匹配，额外仅 AST 可见而旧图无对应的注入函数数为 0。

|角色|可用普通名称数|
|---|---:|
|合约函数|414|
|modifier|34|
|事件|95|
|状态变量|231|
|参数|372|
|局部变量|141|
|结构体字段|112|

名称必须有注入范围外的对应角色声明证据，出现频率按注入范围外词法出现次数计。相同拼写具有多个普通声明角色时分别计入有证据的角色池，不声称实现了所有引用的绑定解析。排除关键字、内建/全局名称、txorigin/re_ent 以及 idN。字段正确采用当前 grammar 的 struct_member；初步开发清点漏了该节点类型，定向测试前已补齐。未受影响的四类实际标记映射没有因此变更；早期清点文件保留为开发记录，不作为正式封存输入。

全部 4,807 个文件内标记名（重入 2,585，访问控制 2,222）成功映射。按文件 source SHA 和版本串导出随机种子，固定排序后整数权重抽样；同文件一对一，排除文件中全部已有标识符。没有追加后缀冒充真实名称，也没有耗尽池后静默回退。不同文件合计使用 872 个不同替换拼写。

80 个改写文件均通过冻结 grammar：ERROR=0、missing=0；函数/modifier/状态声明数量一致，完整 AST 节点类型与拓扑一致。非 SolidiFI 源码不改，字符串和注释内同形内容不改。

这只是语法和当前分析器支持域的验证；未运行 solc。公共函数名变化会改变外部 ABI 拼写，因此不宣称重写后合约具备完整部署行为等价性。本任务准备的是输入特征干预，原始合约文件没有被修改。

### 67.3. L1/L2/L3 事实与投影核验

在四个任务分别检查 40 个 SolidiFI 文件，共 **160/160** 通过：

1. 当前原文分析结果对归档 F3 证据；
2. 改名副本对当前原文分析结果；
3. 按未改变的 AST 拓扑建立严格字节坐标对应，将新符号拼写还原，仅作证据身份比较；
4. 比较证据多重集合、每函数支持状态/事实数、状态读写与环境键计数；
5. 原节点端点和关系逐项相等；env 端点按“文件＋环境键”比较，因为单文件临时分析的整数分配位置与全图不同；
6. 恢复临时 code 后，副本的原节点/边/标签/token 等全部属性指纹与输入一致。

|每类在单个检测粒度上的 40 文件|L1 原始事实|L1 投影证据|L2 证据|L3 证据|DATA_DEF_USE 边|READS_STATE 边|WRITES_STATE 边|ENV_FLOW 边|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|重入|3940|3567|4860|3425|2862|2724|1968|2923|
|访问控制|5522|5149|1789|2053|3853|945|676|1854|

同一类别的合约图和节点图都得到表中数值。事实、投影证据、去重边不是同一计数单位。表只覆盖发生改名的 40 个文件，不冒称整个任务总数。

事实量和证据保持说明本次重命名没有破坏当前已实现的依赖层；它不证明当前 DDG 已完整覆盖 Solidity，也不保证名称分布已消除预测线索。

### 67.4. 预先封存的探针定义

在查看任何探针分数前封存 naming/manifest.json、manifest.seal.json、映射和 probe_protocol.json。三视图共用同一协议，没有根据结果选择替换名、调整随机种子、参数或门槛。

- **P1**：替换拼写必须在普通名称池中有原始源码证据；同时分别统计替换名、全部池名称和未被选中池名称在注入/普通区域的词法出现比例。
- **P2**：支持数是“出现该拼写的不同 HCG 节点数”，同节点出现多次只计一次。只从旧分组折的 inner-train 学习；support≥3 且正类占比≥0.5。outer 节点自身或精确所属函数包含正类名即预测正。orig 与 C1 分别从对应 inner-train 标签学习。门槛按每任务/标签的 SolidiFI pooled OOF 比全正基线高不超过 5pp，另存全部逐折结果。
- **P3**：独立诊断分类器，样本为去重的“文件/角色/名字/注入声明状态”。区分注入作用域中的用户声明（包括未带原标记的声明）和普通声明，不把重复引用当成独立样本。沿用旧重复连通组身份，GroupKFold 5 折；char 2–4 gram、大小写保留；TF-IDF 只 fit 训练组；LR C=1、liblinear、balanced、max_iter=1000、seed=1。门槛为全部 128 文件 pooled OOF AUC≤0.60；每类别 AUC 另报。
- P3 共 3×5=15 次 CPU 逻辑回归拟合；HGT 正式训练、前向和 optimizer 更新均为 0。单元测试中的小型模型计算不属于新实验。
- 名称池按文档使用全部 128 文件，包含 outer 文件的无标签词汇；这是预先固定的 transductive 词汇准备，不能称未知词汇/外部数据泛化测试。
- P2/P3 是命名线索诊断，不等同于证明训练代码直接读取了 outer 标签；本轮源码构造不读取标签。

### 67.5. 探针实际结果

P1：原名、idN 的普通名称证据率均 0；N-real 为 **872/872=100%**，通过。N-real 中替换拼写共出现 31,218 次，注入区域 11,284 次，占 36.1458%；全部池名对应比例为 35.5988%，未选中池名为 32.2856%。100% 普通来源不意味着两个区域中的分布完全相同。

下表为 **SolidiFI pooled HCG 节点 BF1（%）**，不是 HGT 训练成绩、不是等权折均值，也不是去重源码行指标：

|任务/标签|全正基线|原名 P2|idN P2|N-real P2|N-real−全正（pp）|验收|
|---|---:|---:|---:|---:|---:|---|
|重入/orig|75.0172|95.1598|95.0834|64.7050|−10.3122|通过|
|重入/C1|76.5333|96.7677|96.7677|67.8373|−8.6960|通过|
|访问控制/orig|58.2775|85.0348|85.0348|67.7445|+9.4670|未通过|
|访问控制/C1|60.1381|87.2138|87.2138|69.4994|+9.3613|未通过|

|N-real P2|Precision（%）|Recall（%）|TN/FP/FN/TP|
|---|---:|---:|---|
|重入/orig|62.6127|66.9420|1741/2613/2161/4376|
|重入/C1|65.4636|70.3896|1633/2507/1999/4752|
|访问控制/orig|55.4074|87.1491|2160/2074/380/2577|
|访问控制/C1|57.6203|87.5485|2108/1991/385/2707|

P3 使用 10,347 个声明身份样本：

|视图|总体 AUC|重入子集 AUC|访问控制子集 AUC|
|---|---:|---:|---:|
|原名|0.999430|0.999808|0.999030|
|idN|0.998474|0.998750|0.998179|
|N-real|**0.643159**|0.666356|0.617017|

N-real 已明显削弱字符可识别性，但仍高于预先规定的 0.60。因此 P2 两项和 P3 一项阻断，未重采样或调参重测。

独立复核从导出的节点身份、冻结标签和分组 outer 名单重新核对，重算 12 份 P2 总表和 120 份折指标；P3 用与 sklearn 不同的 Mann–Whitney 秩公式重算三份 AUC，全部一致。复核通过表示结果可信，不代表验收门槛通过。

### 67.6. 关键字基线

N-real 下重新计算“节点或函数”规则，数值与旧 E 一致，因为内建环境和调用拼写没有改动：

|任务/SolidiFI 标签|BF1（%）|Precision（%）|Recall（%）|
|---|---:|---:|---:|
|重入/orig|85.0708|89.7031|80.8934|
|重入/C1|86.3672|92.6378|80.8917|
|访问控制/orig|95.6238|92.4534|99.0193|
|访问控制/C1|97.8431|96.6846|99.0298|

非 SolidiFI 只作 pooled 描述：重入 TN/FP/FN/TP=844/268/3/30，访问控制=493/6/18/2。原始机器记录保留 P/R/F1 供核算，但不把这些小子集当作足量独立泛化实验证据。

这些关键字具有语义含义，但仍只是词法规则；调用出现不等于真实漏洞被确认。C1 是诊断标签假设。本轮没有调整作者标签，也没有把这些基线变成训练标签。

### 67.7. 停止位置与未执行事项

当前状态：blocked_by_preregistered_leakage_gate，execution_authorized=false、ready_for_training=false。

已保存：名称池/固定映射/封存协议、160 项事实核验、P1/P2/P3/关键字明细、独立复核、acceptance_decision/seal、不可据此开训的 authorization_template。

**未执行：**

- N-real 全 HCG TokenEncoder 重编码、NPZ 特征生成、恒等/新视图装配验收；
- 新 170-fit 可运行计划及其 seal；
- N-anon；重新抽样名字、改阈值、再跑另一套探针；
- 新 HGT 拟合/新 seed/其余五类漏洞/新依赖关系或模型模块；
- 新编译验证。

这些后续步骤因文档明确的失败停止条件而未开展，不能把本轮 decision seal 当作训练 plan seal。旧 170 任务、分组折、标签方案和耗时参考被只读引用，没有扩大或替换其授权。旧本机中位耗时估算仍约 **8.2791 小时/170 fit**，不是 N-real 实测，也不是当前可以启动的承诺。

预先登记的解读规则保持：访问控制节点只作描述；主 DFG 依据为重入节点和两类合约；非 SolidiFI 只报 pooled 计数。即使之后允许 N-real 继续，它也应明确称“真实名称替换的敏感性/稳健性基准”，不能在门槛失败后称已去除命名线索。

若讨论替代方案，可讨论对普通及注入标识符一致适用的 N-anon 或重新界定研究问题；本轮没有擅自选择或实现。先讨论新协议及验收定义，再决定标签方案（文档默认建议 L-audit）、seed 数和位置，不能反复挑名称直到过门槛。

### 67.8. 测试、历史保护与记录

- 定向 27 项通过，包含七角色、无碰撞、确定性、AST 语法、P2 inner-train 隔离、P3 组隔离、证据/边篡改拒绝。
- 全部 v2 2,447 项通过；随后新增验收防篡改/边界测试 8 项通过。唯一 v2 测试共 2,455。
- 原项目回归 223 项通过。合计 **2,678**，失败/错误/跳过均 0；全 v2 与旧套件分别 8/29 条既有 DGL/NetworkX 弃用警告。首次 24 项和随后 27 项定向运行不重复累计。
- 337 个旧计划/源码等绑定引用核验通过；历史实际运行版本采用已批准 8B.0 amendment 后的 298 文件摘要，差异 0。
- 首次直接比对初始 Prompt 8 plan 的 294 文件列表时出现四个已存在的 8B.0 修订文件差异；初检原件保留，随后明确改用归档的真实运行版本核验。不是本轮修改旧训练器，也未改旧 seal 来迎合检查。
- 起始 HEAD 的既有 tracked 代码不变；三份旧文档保留原字节前缀后追加。新增模块和测试位于指定目录；本地源码/报告提交，不自动 push。

本轮仍未完成此前 512/111 项人工依赖核验，也不宣称实现完整 Solidity 语义。用户安排最终正式实验在**显存充足的服务器**完成；当前 RTX3050 4GiB 是本机开发限制。服务器配置与环境尚未实际验收，不能混合两处运行结果或把历史本机耗时当成服务器实测。

详细运行命令保存在 scripts/DFG/dfg_v2/benchmark_v2/PROMPT8E_README.md；各执行 argv 和输出日志保存在 prompt8e_v1。正式训练次数 0，P3 诊断 LR 15 次，二者不得混淆。本轮未自动推送 GitHub。


### 67.9. 2026-10-29 GitHub 代码与结果归档（Codex）

用户要求“推送github”。先核验当前 dfg-v2、本地代码提交 96aa742060cb4e9aad760ab57d4bc0bb6ebd577f、远端 70a37495f800f994812714c0c811a3a3d5a9dc87，tracked 工作区干净且暂存区为空。确认目标为用户拥有的私有仓库 cappuccinnuo/ge-sc-llm-private，具备 push 权限；作者 upstream 不作写入目标。

本次仅追加归档与文档，不改计算代码、不重跑实验。prompt8e_v1 共 64 个 JSON/日志，101824681 字节，逐文件 SHA256 和范围见 docs/github_archive_prompt8e_2026-10-29.json；无需压缩，文件均小于 16 MiB。包含早期开发证据、最终命名映射、160 项语义核验、P1/P2/P3、关键字规则、独立重算、acceptance_decision、测试日志和本地提交收据。历史 pushed=false 收据保留原字节，表示其生成时尚未推送。

归档检查：UTF-8 解码、JSON 解析、常见凭据模式检查通过；名称 manifest、探针 summary、验收 decision 的三份 seal 对应 SHA 核验；暂存 blob 对照归档清单逐项复核。三份旧文档只追加。旧图、标签、token、权重、计划、seal 和结果未重写；无关未跟踪文件不纳入本次提交。实现阶段 2678 测试通过的记录保留，本次不把格式/SHA 检查算作新增模型测试。

目标仅 origin/dfg-v2，正常非 force 推送，并以实时远端 SHA 等于本地 HEAD 验收完成。命名验收仍为 blocked_by_preregistered_leakage_gate；没有将停止决定改为训练计划，没有生成新 NPZ/权重或执行 170-fit。最终实验使用显存充足服务器的安排保持，本机资源限制不改变实验协议。


## 68. 2026-10-29 Prompt 8F：声明绑定 N-anon 与全语料一致性核验（Codex）

### 68.1. 请求、起点和实施范围

用户要求按更新后的PROMPTS.md先读§4.1，再执行§4.10g Prompt8F；替代设计须先征求用户并记录。另要求清理本轮生成的无关数据，以及注明最终实验会在显存充足的服务器运行。

起始HEAD为a204ba16b3800f999ea0f096bf54eccc82db748a，分支dfg-v2；git pull --ff-only origin dfg-v2返回已最新。初始tracked工作树干净。before.json保存683个既有源码/文档SHA；原模型、训练器、图、标签、token、冻结折及历史seal不改。

本轮实施绑定、改名、源图事实核验和明确停止入口；未因部分成功而生成可执行训练计划。所有新增逻辑在scripts/DFG/dfg_v2/benchmark_v2，实验证据在scripts/DFG/experiments/artifacts/dfg_v2/prompt8f_v1。

### 68.2. 两项先征求用户的选择

1. 真实语料有51处旧式构造函数：contract C与function C必须同名。文档的“每声明独立编号”直接用于这两者会改变语义。用户批准构造函数名称作为所属合约的绑定引用，共用合约匿名名；其他可确认声明仍独立编号，不自行扩展重载和覆盖规则。
2. 全256个身份预检有159个整文件回退。原文保留会形成部分匿名、部分原名的混合视图。用户批准“先完成核验，回退阻止全量计划封存”，因此先保存全部来源与失败证据，阻止P2/P3、特征和170-fit新计划。不得删样本、把原名回退算作成功、或用小子集验收代替全量。

这两项不是执行时自行改规则；具体选择已写入naming/policy.json及接受决定。复杂绑定扩展另行确定。本轮没有通过调匿名名、换seed或修改门槛争取通过。

### 68.3. 文件与关键逻辑

|新增文件（相对scripts/DFG/dfg_v2）|修改目的与逻辑|
|---|---|
|benchmark_v2/anon_binding.py|受限声明/作用域解析、固定保留表、唯一字节绑定、确定性匿名排列、构造函数共名和无残留整文件回退|
|benchmark_v2/anon_parity.py|原HCG内存code副本、准确AST对应、归档/原文/改名三方L1/L2/L3数量/证据/端点比较|
|benchmark_v2/prepare_anon.py|names/semantic/decision入口；来源与seal核验；固定256源码/384任务引用；排他输出与全量停止|
|tests/test_prompt8f_anon_binding.py|18个绑定、遮蔽、成员、保留名、构造函数、碰撞及回退测试|
|tests/test_prompt8f_anon_parity.py|17个投影、语义字段规范化、篡改拒绝、源码绑定与完整性门槛测试|
|PROMPT8F_REPORT.md、benchmark_v2/PROMPT8F_README.md|结果、限制、批准记录、实际执行命令和禁止混合视图的使用说明|

HANDOVER.md、PROGRESS.md及本节只在旧正文后追加；不更改PROMPTS.md。没有改原DDG/HGT/tokenizer或既有训练逻辑。

匿名化以声明字节身份区分同名变量；作用域模式复用原版本证据，不将范围pragma伪装成确定编译器版本。有限支持同文件类型/成员、结构体具名字段、明确对象和using库扩展；覆盖/重载/未知receiver/super/assembly等不能证明时整文件回退。声明角色共用v前缀，source SHA派生固定随机排列，不按首次出现顺序编号，避开原文件已有vN。固定保留名含用户自定义transfer等同名项；保留清单与每文件计数可审计。

替换仅作用于绑定的identifier字节区间，字符串/注释不改；回退的rewritten等于原文、edits/bindings为空。不读取标签、预测或token决定绑定。当前解析器不是完整Solidity类型系统，tree-sitter通过不等于编译通过；本轮未运行solc。

### 68.4. 全量身份与绑定结果

256表示类别/文件/源码身份；同一源码用于合约及节点任务，384表示task×file引用。不能将二者当成相同分母。

|范围|源码身份|绑定可改写|整文件回退|依赖与投影通过|投影阻断|
|---|---:|---:|---:|---:|---:|
|重入|142|56|86|47|9|
|访问控制|114|41|73|40|1|
|合计|256|97|159|87|10|

97个可改写文件有4025个声明级匿名映射（各文件内唯一），9594处绑定替换。256份原文grammar无ERROR/missing；97份改名文grammar无ERROR/missing且AST拓扑相同。其余文件不计为匿名化成功。

97份成功改名的原/新关键字子串计数相同：msg.sender1172、tx.origin192、.call.value(140、.transfer(197、.send(102。这里只是字符串不变量，不是重新运行漏洞预测基线。

回退原因按“含该原因的文件数”统计，可重叠：覆盖/隐藏/重载107、引用绑定不唯一45、表达式类型不明37、super调度19、assembly17、版本证据不足/冲突8、复杂调用目标7、同作用域重复/重载6、遮蔽初始化4。unresolved_import_or_assembly类实际17个均为assembly，不能误报新增导入文件。这些表示转换器支持边界，不代表源文件已被证明错误。

两类各40个SolidiFI源码，均9个绑定通过、31个回退；重入这9个随后全部被合成节点投影阻断。不能据此宣称已覆盖重入注入数据，或用87个成功文件代替原256文件运行完整基准。

### 68.5. 图投影和依赖事实核验

|任务|task×file数|通过|绑定回退|投影阻断|
|---|---:|---:|---:|---:|
|重入合约|142|47|86|9|
|重入节点|71|21|41|9|
|访问控制合约|114|40|73|1|
|访问控制节点|57|24|33|0|
|合计|384|132|233|19|

通过132项同时要求归档、当前原文和改名副本的L1/L2/L3事实数量、规范化完整证据、投影端点/关系计数严格一致；原HCG fingerprint相同。副本仅在内存改code，恢复code后其他所有属性/节点/边完全相同；未写出正式新图或token。

原源码版本metadata先按source SHA核验；不得将其冒作改名源码的编译证据。改名临时分析只用未改的pragma，若因此支持范围或事实变化同样判失败。最终没有以放宽此条件保住通过率。

19项投影阻断对应10个独立文件、36个end_if/end_loop合成节点。此类节点没有保存唯一AST ID，同一原文本在多个函数中出现，声明不同则匿名名不同。例：重入buggy_15.sol原图节点17044的if(!success){revert();}有三个精确候选（兼容AST ID464/1114/1230），匿名success分别为v48/v2/v25，不能靠最近源码行猜选哪一个。

9个重入文件为buggy_15/19/2/29/3/39/49/6/7.sol；访问控制文件为0x00c8162c86a977edc10c641636bdff1c59327983.sol。projection_blockers.json保存完整类别、source SHA、节点、候选AST/行号和改写文本。这里是code副本映射失败，不是删除原CFG节点/边，也不直接证明原DDG事实错误。

### 68.6. 检查器开发修正与可追踪证据

旧8E的normalize_evidence可对所有字符串做逆名称替换；N-anon的v2恰好与固定analysis_path=v2冲突，导致把审计路径当匿名变量还原。新检查器借用原位置/env规范化，但inverse传空，仅在L1 symbol/definition末尾名称、L2/L3 state/statement的明确name字段恢复声明拼写。分析路径、角色、关系及其他证据不改。

首轮semantic_parity为68通过/233回退/83失败；中间semantic_verified为95/233/56；补齐状态初始化声明name规范化后semantic_final为132/233/19。剩余19均投影阻断，没有残留事实差异。变化来自新验收器修复，冻结分析器、标签和图未改；不是靠删除关键断言通过。

三轮目录均保留。implementation_snapshots及index.json保存早期/中间/最终实际模块内容和SHA，解决运行收据引用路径后来指向新检查器的问题；不重写旧manifest/seal。篡改端点/证据和审计路径测试确保新规范化没有掩盖这些变化。

### 68.7. 测试、首次失败和最终验收

最终定向35项通过。全v2最终2490项通过，8条既有警告；旧回归223项通过，29条既有DGL/NetworkX弃用警告。合计2713个唯一测试，0失败/错误/跳过，定向测试包含在全量中，不重复累计。

首次全v2为1886通过/603个fixture errors，旧回归204通过/19个fixture errors：原因是指定--basetemp的父目录遗漏。补建本轮临时父目录后完整重跑；未改断言或生产实现解决这些setup errors。首批日志和命令退出码原样保留。最终v2用时148.33秒，旧回归3.30秒；这是测试用时，不是训练时间。

采用既有mando、TREE_SITTER_LIB_DIR、PYTHONDONTWRITEBYTECODE=1、OMP_NUM_THREADS=2、MKL_NUM_THREADS=2、CUDA_VISIBLE_DEVICES=''。实际命令：

    python -B -m pytest -q -p no:cacheprovider --basetemp scripts/DFG/experiments/artifacts/dfg_v2/prompt8f_v1/_test_tmp/v2_final scripts/DFG/dfg_v2/tests
    python -B -m pytest -q -p no:cacheprovider --basetemp scripts/DFG/experiments/artifacts/dfg_v2/prompt8f_v1/_test_tmp/legacy_final scripts/DFG/tests tests/test_graph_utils.py

命令argv、环境、耗时、退出码分别保存在v2_final.command.json/legacy_final.command.json；定向结果见targeted_final。临时父目录已清理，复跑应建立新专用目录。README记录names→semantic→decision的确切命令及排他输出行为，不覆盖已完成产物。

### 68.8. 保护、清理、停止点和后续边界

追加文档前683个起始tracked源码/文档SHA一致，旧8E归档64个文件SHA一致；三文档追加前字节长度/SHA单独保存。原计算代码、PROMPTS及历史数据未改。完成文档后再校验旧字节前缀和冻结内容，收据保存在本轮目录。

按用户仅删除不重要自产数据的要求，删除本轮专用_test_tmp：20504个普通文件共214195220字节、737个临时链接；以及被正式逐文件命名清单取代的binding_development_audit.json（794648字节）。共214989868字节，约205.03MiB。先核验绝对路径位于本批目录且任务已结束，未跟随链接删除外部内容。cleanup.json保留路径、数量、原因和冗余汇总SHA。重要日志、失败证据、正式结果、旧实验、原源码及用户其他文件不动；未清理未知来源C盘文件。

最终acceptance/acceptance_decision.json及seal状态blocked_by_binding_or_semantic_gate；ready_for_probes、ready_for_training、execution_authorized均false。authorization_template不能用于启动；这不是新的170-fit plan/seal。

本轮没有运行P2/P3或分角色AUC、重新计算关键词预测基线、生成TokenEncoder NPZ、模型装配/恒等验收、新170-fit计划、HGT训练、编译验证。正式HGT拟合0、诊断分类器拟合0。旧170项矩阵、分组折、两种标签策略及约8.2791小时本机历史估算只读引用，不是新N-anon实测或已授权开训。

下一步建议先讨论有证据的同文件接口/覆盖声明共同绑定，以及合成节点能否凭原图结构证明唯一来源；不退回字符串替换，不扩展不确定绑定，不训练混合视图。即使这些通过，随机编号仍可能保留文件规模/声明数量信息，保留名仍存在，须继续按预定P2/P3门槛核验，不能先宣称消除了命名线索。此前512/111条人工依赖审查也不因本轮通过子集而视为完成。

用户计划最终实验放在显存充足服务器整批运行；当前RTX3050 4GiB只是本机开发限制。本轮停止原因是正确性，不是显存。服务器配置/环境尚未验收，不混合本机与服务器结果，不用历史本机耗时替代服务器实测。

按共享上下文完成源码、报告与三份文档的本地提交；本轮不自动push。新运行产物保存在现有WSL批次，推送归档另按用户指示进行。


### 68.9. 2026-10-29 GitHub 推送归档（Codex）

用户本轮明确请求“推送github”。先核验本地dfg-v2@9ab9080a886dfcb2cd604807d9572cf463d44989，tracked工作树与暂存区干净；实时远端为a204ba16b3800f999ea0f096bf54eccc82db748a。本地实现提交尚未推送，目标是用户私有origin（cappuccinnuo/ge-sc-llm-private），不向作者upstream写入。

追加归档prompt8f_v1全部322个JSON/日志/源码快照，共18097340字节（约17.26MiB），最大单文件684494字节。详单docs/github_archive_prompt8f_2026-10-29.json逐项记录路径、大小、SHA；同名.md说明范围。包括256源码命名结果、384任务文件最终核验、前两版检查及确切源码快照、36个合成节点阻断证据、测试/清理/完整性记录和停止seal。不修改原字节，不压缩替换原文件，不纳入其他批次未跟踪文件。

检查UTF-8、JSON解析和常见凭据模式（未匹配）；命名/语义/接受决定seal、256源码和逐文件决定、最终实现摘要、全部源码快照、64个旧8E归档摘要均核验。三份记录旧正文保持，新增归档说明。暂存严格限322个产物、两份新归档文档、三份记录追加；逐项比对暂存blob与清单再提交。源码和35个新增测试已含于9ab9080a；本轮不新增算法修改、不重跑2713测试或任何模型。

历史local_commit_receipt的pushed=false表示生成时未推送，保留原样；实时状态以push返回及远端分支SHA一致为准。正常非force推送origin/dfg-v2，不reset、不覆盖历史seal。当前仍87个源码通过、159个绑定回退、10个投影阻断，接受状态blocked_by_binding_or_semantic_gate，P2/P3、NPZ和新170可运行计划未做，HGT/诊断分类器拟合均0。不能将归档完成当作全量匿名化或训练门槛已通过。

最终实验按用户安排在显存充足服务器整批运行，本机4GiB限制不改变本轮正确性结论。服务器尚未实际验收，仍不混用本机/服务器结果。

归档格式补充：完整git diff --check检出早期pytest失败日志v2_tests.log中的行尾空格。这是原始诊断输出，保留原字节以保证SHA，不修剪日志；非日志文档/源码快照的差异检查单独通过。没有忽略代码或文档的空白错误。


## 69. 2026-10-29/30：Prompt 8G 全量 N-anon-s 特征、依赖核验与170项准备计划（Codex）

### 69.1. 请求、版本、范围与方案选择

用户要求“实现8g”，中断后要求继续完成。读取更新后的 PROMPTS.md §4.1/§4.10h，在 dfg-v2@62b73866c2b8fa488a087cc1839255f2f232ed18 开始，git pull --ff-only origin dfg-v2确认已最新。2026-10-29开始，2026-10-30完成恢复验收。修改/复核AI：Codex。

8F采用声明绑定，存在159个整文件回退及36个合成节点文本歧义；8G由用户更新的文档明确改为“同一文件内按AST identifier拼写建立双射”。这不是本轮未征求意见而替换设计，也不意味着补齐了8F Solidity绑定器。旧8F代码、322份归档、失败决定和seal全部只读保留，旧结果不会被新结果覆盖。

本轮仅新增匿名化与验收/特征/计划旁路，不修改原DDG/HGT/tokenizer/训练器/冻结图/标签/历史fold及已有checkpoint。新的170项计划在独立prompt8g_v1封存，execution_authorized=false，不训练。没有自动扩展到其他五类、追加seed或服务器迁移。

没有另外提出或实施改变本轮方案的替代策略，没有放宽语义/探针门槛。实际结构上的约束如“准备计划不能直接交给旧CLI”“语法identifier不等于全部语言名字”单独如实记录。

### 69.2. 文件、代码逻辑与复用

新增六个模块，全部位于scripts/DFG/dfg_v2/benchmark_v2/：

|文件|主要职责|
|---|---|
|spelling_names.py|按真实AST identifier选中位置；固定保留表；source SHA随机双射；精确字节/语法/拓扑/关键词复核；失败整文件无残留回退|
|spelling_parity.py|复用冻结构图器与8F证据规范化，比较归档/原文/改名L1/L2/L3事实、证据、端点；内存code副本检查|
|prepare_spelling.py|全256源码/384任务文件清单与seal；逐文件结果；历史36合成节点候选核验；完整性门槛和失败停止入口|
|spelling_probes.py|复用8E P2/P3及阈值、分组；相同OOF角色AUC、关键词基线和独立指标复算|
|spelling_features.py|冻结TokenEncoder生成新旧NPZ；跨剖面身份/label/特征/边schema绑定；CPU零步初值装配与G0恒等前向|
|spelling_plan.py|只重绑已验收特征；170项矩阵/配置/折/评分规则严格继承；新plan/seal、未授权模板和只读verify_plan|

新增tests/test_prompt8g_{spelling,parity,gate,probes,features,plan}.py，共83项。新增PROMPT8G_REPORT.md与benchmark_v2/PROMPT8G_README.md。三份原记录只追加，不修改旧正文。

特征适配文件头记录被参考的feature_view.py及SHA 390a16c62b9b2126b4301e8a347581dc034ec426abe921b555f66de2b306365b；旧接口仅针对SolidiFI，新适配明确对全部来源执行，并用恒等输入证明保持原行为。不改冻结函数globals/字节码，不复制重写完整训练器。

### 69.3. 命名规则与版本依据

规则版本prompt8g-spelling-bijection-v1。选中冻结grammar中类型严格等于identifier且不在8F保留表/固定类型正则中的节点；包括外部未声明成员。保留表与8F policy逐项核验，msg/sender/tx/origin/block/now/this/super/call/send/transfer等固定语义名字保留。字符串、注释、其他语法类型原字节不变，逐文件记录保留名次数。

按排序后的文件内不同拼写分配vN，编号由SHA256(version:sourceSHA)确定的随机排列产生；不是按首次出现顺序，所有角色共用v前缀，并避开原文件已存在的vN。同一拼写在不同作用域/声明处共用匿名名；这是有意保留拼写相等结构，不声明恢复了符号身份。

验证重新解析原文及改名文，ERROR/missing均0；类型拓扑相同；改写字节集合恰为已选中的identifier；不同拼写映射互异；字符串/注释等非选中片段不变。五类保留子串tx.origin、msg.sender、.call.value(、.send(、.transfer(数量相同。

原源码带版本metadata的身份共43个：重入27、访问控制16。原metadata先核验source SHA；改名临时分析不冒用原源码编译身份，只依据未改pragma。虽然移除该metadata可能影响受限分析器，本次384项实际比较全部一致；没有为保住通过率伪造编译器版本。本轮没有solc编译验证。

### 69.4. 全量数量与合成节点恢复

|类别|源码身份|不同拼写映射（逐文件累计）|identifier替换次数|回退|
|---|---:|---:|---:|---:|
|重入|142|9134|35018|0|
|访问控制|114|8025|31195|0|
|合计|256|17159|66213|0|

“256源码身份”以类别/文件/source SHA区分；“384”是合约/节点任务中的文件引用，不能把二者当相同分母。重入合约142、重入节点71、AC合约114、AC节点57，全部通过归档/原文/改名的L1/L2/L3数量、完整规范化证据、投影端点/关系计数比较。恢复code后原HCG所有属性、节点顺序和边fingerprint相同。

8F此前36个end_if/end_loop合成节点，在同文件同拼写映射下，所有精确AST文本候选得到同一改写文本；36/36通过，候选AST ID集合与历史证据相同。没有按最近行号选择候选，没有声明来源唯一的额外结论，也没有删除原合成节点。

命名目录同时保存原8F manifest和supersession新记录；旧8F阻断状态仍保留。原图仍是模型的语义结构；匿名源码只作为特征视图和分析一致性检查输入，不将改名图替换正式图。

### 69.5. P2/P3门槛与关键字证据

在命名/语义门槛通过后，先封存probe_plan与冻结PROTOCOL，再使用唯一固定映射执行，不调阈值或挑seed。P2使用旧inner_train规则、同组隔离折与全部原节点身份；C1仅诊断标签，不改输入图。

|SolidiFI任务/标签|P2 pooled BF1（%）|全正BF1（%）|差值pp|≤5pp|
|---|---:|---:|---:|---|
|重入orig|22.64879357|75.01721368|−52.36842011|通过|
|重入C1|27.46626687|76.53327287|−49.06700600|通过|
|AC orig|23.36633663|58.27749310|−34.91115647|通过|
|AC C1|24.28630534|60.13809200|−35.85178666|通过|

P3总体AUC=0.5261014389269172，≤0.60通过；重入/AC子集AUC=0.5349815789197857/0.515403308751046。10347个名称样本、冻结5折，只拟合5次CPU逻辑回归诊断，正式HGT拟合0。

角色统计使用同一pooled OOF预测的子集，不额外训练、没有新增角色门槛：
function 3875样本/2230正例/AUC0.53023716；
local 609/214/0.48257423；
parameter 2916/1311/0.52364678；
state 2176/1292/0.54144588；
event336/0、field318/0、modifier117/0的AUC未定义，不能写成0.5或通过独立角色分类验收。
独立复算P2每折及pooled混淆矩阵/指标、样本/源码/折身份完整性；用Mann–Whitney秩公式独立复算P3，结果一致。

关键词基线原/新每个节点预测完全相同。SolidiFI orig/C1 BF1：重入85.07078507/86.36723074，AC95.62377531/97.84310593；非SolidiFI原标签分别18.12688822/14.28571429。高关键词分数仍在，P2/P3通过不等于排除了所有模板/语义线索。预登记解释不改：AC节点仅作描述；主要DFG任务为重入节点、重入合约、访问控制合约。

### 69.6. TokenEncoder特征与模型装配

全部原HCG节点生成原文/匿名两种独立NPZ，四任务共8个数组：

|任务|总行数|匿名token实际改变|原token重编码逐位一致|
|---|---:|---:|---:|
|重入合约|18312|17101|18312|
|重入节点|12036|11224|12036|
|AC合约|13432|12766|13432|
|AC节点|7710|7436|7710|
|合计|51490|48527|51490|

每行绑定原node_id/file/source SHA/node_type/code SHA/旧新向量SHA，四任务与五剖面图fingerprint、标签/原边/节点顺序相符；只在模型内存副本替换原节点token，env_source原特征保持。向量仍为512维float32 tokenizer IDs，不是新语言模型embedding；不下载/加载CodeT5权重。冻结编码器先完整tokenize，再取前512个ID并补零；长文本警告不代表越界送入CodeT5模型，也未改截断策略。

最终model_proof_attempt2检查四任务×G0/G1R/G2R/G3R/G3=20项。G0分别执行direct、original恒等、anonymous；其他剖面anonymous一次，共28次完整CPU eval前向。加载旧存档零步初值只是接口验收，逐项检查kind=untrained_initial、optimizer_steps=0、文件SHA/tensor digest，前后state_dict摘要相同。四个G0 direct/original logits逐位一致；20个匿名视图全部输出有限，原监督节点口径不变。没有更新权重。

恢复执行时发现原model_proof日志停在第3任务末尾，无summary和命令退出收据，进程已不存在；确切退出原因无法追溯。保留3份已完成任务JSON（15剖面、21次有记录前向）及原日志，另建model_proof_attempt2完整重跑，不覆盖或假称epoch续训。独立复核3份旧任务记录与新记录完全相同。28只表示最终完整收据的次数，不把所有尝试累计冒报为28；未落盘的中断工作量不猜测。interruption_20261029.json如实记录恢复状态。

### 69.7. 170项新plan/seal与未授权模板

新目录prompt8g_v1/plan/含plan.json、plan.seal.json、verification.json、acceptance_decision.json、authorization_template.json。plan SHA256为be66792cbd43978588761393f354f1df89f1a181104bbee5d567252aae57536a。

以8D/F旧计划SHA为来源，全部jobs、fit_count、protocol、label_policies、统计/选型/初始化规则、fold/population/config/graph引用严格相同，仅将每任务特征指向已验收N-anon-s新视图。旧feature_equivalence等引用转为historical_*保留；新特征/命名/语义/探针/model proof和六个准备代码SHA均绑定，不修改旧plan或seal。

拟议一个seed=1：5个剖面×两个漏洞×(5合约+10节点折)=150，G0P只用于两个节点任务另20，总170。两种标签是待选择方案，当前不是同时跑两套。selected_label_policy、selected_training_seeds、selected_execution_location都为null，所有jobs及模板execution_authorized=false。

协议仍dfg-v2-grouped-nested-v1，冻结重复组和文件划分；inner_train更新、inner_val早停/选best/G*、outer_test最终评分，full_fixed_task_graph前向为transductive。不是paper_kfold的CV validation，也不是外部独立测试。best严格最低inner_val loss，last辅助，节点按原HCG节点而非去重源码行。

L-orig=作者原标签；默认建议L-audit=节点C1标签+C2_include损失/指标mask，不删图节点、不把排除节点改负例，合约标签不变；总是另报全部原节点的原标签评分。L-audit仍为诊断标注策略，不声明新的可信真值。初始化仍要求各fold fresh zero-step states、语义共同参数完全相同、新关系按各剖面原Xavier范围，G0P共用G0初值和历史空关系规则。

计划状态prepared_awaiting_label_seed_location_and_executor_binding。**尚非旧CLI可执行格式**，执行前还需明确匿名特征/选定标签mask/新分组折/G0P的运行绑定、生成新初值并完成接入验证；旧CLI没有新参数时不能假装已支持。该边界与8D原准备计划一致。本轮没有重写训练器或自动开始170fit。

本机历史每任务/剖面中位数之和29804.8006秒=8.2791小时，控制器开销另计；匿名特征与分组折会改变早停，此为预算参考，不是实测保证。最终实验按用户安排在显存充足服务器整批运行；当前RTX3050 4GiB仅限制本机开发，服务器尚未部署/实测，不把显存充足等同固定加速比，也不混用本机/服务器成绩。

### 69.8. 测试与实际命令

83项新增定向测试分批全部通过，包含在最终v2全套2573项中；旧回归223项通过，合计2796个唯一测试，0失败/错误/跳过。最终v2用时197.17秒、9条警告；旧回归3.48秒、29条警告。警告为DGL distutils及NetworkX gpickle弃用，新增探针测试调用冻结gpickle使v2比之前多一条同类警告，无算法异常。

实际mando环境：TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64，PYTHONDONTWRITEBYTECODE=1，OMP_NUM_THREADS=2，MKL_NUM_THREADS=2，CUDA_VISIBLE_DEVICES=''。命令argv/env/退出码/耗时见批次*.command.json；完整入口次序见benchmark_v2/PROMPT8G_README.md。

    python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests --basetemp scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/_test_tmp/v2_final
    python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py --basetemp scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/_test_tmp/legacy_final

这些临时目录测试结束后已清理；重跑应新建专用父目录。之前的v2 2538通过是在补齐探针/特征/计划测试前的中间记录，不与最终2573重复计数。

names、semantic、probes、features用时分别11.76、641.88、35.51、81.66秒；模型验收重跑和计划耗时见model_proof_attempt2.command.json与plan.command.json。这些是准备/诊断时间，不是HGT训练时间。

### 69.9. 独立复核、清理与交付

独立final_review.py重新核验语义门槛、20项装配记录/28前向、G0直接与恒等logits摘要、原初值文件、20个剖面/特征引用、6模块实现SHA、旧计划矩阵、新计划false授权、NPZ8个、全部51490行和48527改变量、各命令成功收据，结果final_review.json passed=true。三份中断任务记录与重新验收结果相同。

追加文档前，694个既有受保护文件（690 Python+4文档）SHA无变化，旧8F322归档SHA一致。追加后再次按before.json字节长度检查三个旧文档前缀，PROMPTS不改；只提交新六模块、六测试、两份报告/README和三份记录追加，不包含不相关未跟踪文件。新增运行产物保留WSL批次，本轮不自动push，后续归档按用户要求进行。

只删除本批专用_test_tmp：34850普通文件、1090临时链接，共354114729字节=337.71MiB；在两套测试完成后验证绝对路径属于prompt8g_v1，不跟随链接删除外部目标。cleanup.json记录范围，所有日志、正式NPZ、旧产物、中断证据、用户其他文件不动；未清理未知来源C盘文件。

### 69.10. 已知限制与停止点

1. 全256文件通过的是规定identifier范围，而非全部Solidity名字。冻结grammar有39个enum_value、75个yul_identifier不属于选中类型，114处中100处拼写也在普通identifier中出现；声明/引用改名可能不一致。按文档原规则保留，没有悄悄扩大AST选择范围。
2. 未声明外部成员也改名，外部ABI可能不保留；字符串/注释不改；不声明改名源码可编译、可部署或完整语义等价。L1/L2/L3验收只能证明当前受限分析输出不变。
3. 固定保留名、模板、结构、文件长度和匿名编号范围等仍可能有预测信息。P3 AUC通过只对应预登记探针；高关键词基线继续报告，AC节点维持描述性。
4. 原标签正确性、此前512/111条人工依赖检查仍未因本轮自动解决；不修改争议标签。
5. 本轮正式HGT fit=0、真实模型验收optimizer steps=0、P3 CPU诊断LR fit=5；没有N-anon-s新HGT F1或依赖增益结论。
6. 170计划已封存但未授权。下一次执行前用户需选择标签方案（默认建议L-audit）、seed数量（默认拟议1）及位置，再完成新运行绑定/初值验收。本轮不启动新训练、其余五类、多seed或新模型模块。


### 69.11. 2026-10-30 GitHub代码与完整文本结果归档（Codex）

用户本轮明确要求“推送github”。开始时本地dfg-v2@68e6ce122a06bb4b6003b875a9a8817583852de7，tracked工作树与暂存区干净，未改代码或重跑实验。源码、83新测试、报告、README和三文档实施记录已在该实现提交中。

新归档清单docs/github_archive_prompt8g_2026-10-30.json逐文件绑定349项、118831490字节（113.33MiB），同名.md解释内容与复现限制。范围含331 JSON、17日志和1份独立审计Python脚本：256源码改名映射、384依赖/投影检查、36合成节点恢复、P2/P3逐样本预测/角色AUC、关键词、8份特征manifest、20项完整模型检查和中断尝试、170项plan/seal/未授权模板及全部测试/核验/清理/提交记录。最大文件12027366字节，原样归档，不截断或替换原文件。

8份实际特征NPZ共2977008字节（2.84MiB）按历史方式留本地，路径、SHA、大小放入excluded_local_feature_files；这些不是被删除或漏记。原图、tokenizer资产和存档初值仍依照既有manifest提供；单独克隆仓库不等于取得全部本地模型/数据。其他阶段未跟踪文件不纳入。

归档前只读验证：plan/seal、冻结170矩阵与false授权、256源码及384项语义证据、36合成恢复、六模块源码摘要、特征和模型引用、旧8F322归档字节不变；全部文本UTF-8、331JSON能解析，常见凭据模式未匹配。所有正式文本按原字节保存，暂存blob逐个核对清单，再提交归档。三份记录仅追加，不改变历史正文；实施阶段2796测试通过沿用，本轮无额外前向、探针或训练。

WSL Git直连报Could not resolve host: github.com；Windows已有代理127.0.0.1:7897，WSL网关访问超时、WSL自身127.0.0.1连接拒绝。使用同一工作树的实际Git目录，由Windows Git走已有代理，并调用WSL既有gh auth git-credential；首次绝对/usr/bin/gh被MSYS路径转换造成找不到命令，改用gh命令后读取远端成功。没有更改代理/Git全局配置，没有新建或输出凭据，没有关闭用户进程。实时远端为62b73866c2b8fa488a087cc1839255f2f232ed18，属于本地历史；正常非force推送用户origin/dfg-v2，不向作者upstream推送，也没有分支保护策略拒绝。

local_commit_receipt中的pushed=false是实现提交完成时的历史事实，不为归档而改写；实时完成以push返回和远端refs/heads/dfg-v2与本地HEAD一致为准。新归档提交在实现提交之后，源码/报告/结果连续可追溯。

本轮正式HGT fit仍0、P3诊断LR fit仍5，170准备计划尚未授权；后续需要标签、seed、位置选择及执行器接入验收，不因推送而自动启动。最终用户计划在显存充足服务器整批运行，本机4GiB只是开发限制，服务器未实测且两地结果不混报。


## 70. 2026-10-30 Prompt 8H：N-anon-s + grouped-nested + L-audit执行接入（修改AI：Codex）

### 70.1. 来源、用户授权与冻结范围

从dfg-v2@39801a87开始，WSL实际工作树/home/zhao/SmartContract/ge-sc-llm-ddg-v11。先读取最新4.1共享上下文与4.10i Prompt8H；核对无中断后仍运行的实验。用户授权原文为“标签方案 L-audit，seed=[1]，运行位置为本机，资源策略 local_dev_v1。”新目录prompt8h_v1排他创建，authorization绑定8G plan/seal和当前PROMPTS源SHA、170项任务。旧8G plan仍execution_authorized=false，不把准备记录改造成新授权。

起始before.json保存707项tracked源码及四文档摘要。原DDG/HGT/tokenizer/原训练器、图/标签/NPZ、8D分组折、8G匿名映射和全部历史产物保持不改。新增代码全部位于scripts/DFG/dfg_v2/benchmark_v2及该目录的tests旁路。最终服务器显存充足是用户规划，本轮仍明确授权在本机RTX3050 4GiB执行，不能把本机约束描述为最终模型要求，也未声称已经实测服务器。

### 70.2. 经用户批准的设计调整

旧experiment.run._code_refs枚举整个DFG目录，8B.0 amendment要求其运行清单逐项相同。因此“新增执行器”和“直接用当前全部文件运行旧verify”冲突。用户明确同意：只读归档核验实际的旧绑定源码SHA、旧计划/修订/输入/收据，新8H代码另行绑定；不改旧seal，不放宽旧训练入口。archive.py保留旧_verify_attempt及授权检查主体，只将历史amendment验证的current_runtime限定为其已绑定清单，同时逐文件核对当前实际字节；新增文件不假装属于旧运行版本。150项旧结果已完整通过。

G0P沿用此前已批准口径：保持G0节点/特征，无env_source；空关系只匹配原目标类型的canonical数量。同输入、单层只有mean分母变化；经过多层非线性后不能声称最终logits只差恒定倍数。C2屏蔽指直接监督logit梯度为0，不是删除节点或要求消息传播中这些节点完全无影响。这两点是已有约定的明确实施，不是扩大功能。

### 70.3. 文件和核心实现

- protocol.py：新的dfg-v2-grouped-nested/v1标识及三分区身份；execution.execute按protocol分派，旧dfg-v2-nested直接委托旧execute，不修改旧路径。
- audit_supervision.py：用(task、file、original_graph_node_id、type、orig标签)核对冻结label_view，C1作为target，C2_include合并文件mask；单独保留all_full_ids，原model.node_labels和nx标签不改。原标签辅助指标包括被主mask排除的节点，env_source仍不监督/计分。
- runtime_model.py：普通剖面直接调用原model.make_model/validate_registration；G0P复制新鲜G0共同参数，新增确定的零边canonical；额外attention/message设0、priority设1。原节点/类型/输入不改，不在推断时创建关系参数。G0P注册验证另核对空schema、原端点和特征。
- support.py：在实际materialized DGL图上按冻结文件分区统计node/canonical支持量；记录无train支持关系；复用梯度审计，额外检查空关系三组参数梯度为0。
- trainer.py、checkpoint.py、input_guard.py：注明旧函数文件SHA的旁路适配；优化循环保持Adam、OneCycle、一次step/epoch、post-update eval、严格最低val loss best、patience7/delta.001。适配新监督及checkpoint身份，沿用每fit三次deep、tensor identity/_version、DGL端点torch.equal检查；增加label_view/feature manifest/NPZ文件绑定和audit target/include tensor保护。主预测和全部原节点orig辅助预测分别导出，best/last分开。
- acceptance_worker.py、acceptance.py：原输入CPU/GPU回放与只读历史归档验证，不把回放/短检查当正式结果。
- real_acceptance.py：真实重入节点三分区mask数值检查和G0P一轮CPU smoke，零正式fit。
- execution.py：冻结170矩阵、新初值与SHA、独立plan/seal、serial worker、local_dev_v1启动门槛/资源观测、两正式试点复用、失败保留停止、8B.0验收cache、新结果完整独立校验。新初值从constructor重新构建，未借用训练/历史best/last/smoke状态。
- reporting.py：只能在完整170收据验收后进入；先仅根据inner_val best选G*；外层主L-audit、orig全节点及last分别统计，4项vsG0 Holm，方向/安慰剂对照单列不加入该家族。nonSolidiFI只报pooled计数和P/R Wilson区间，不给F1套Wilson；关键字按同一C1/C2范围重新计分。旧8B原名结果只作描述性对照。

### 70.4. 已完成的开训证明与开发期更正

1. 首次CPU旧分支完成2轮，新分支因acceptance_worker漏import DfgV2Supervision在优化前失败；补显式import，旧证据保留cpu/，在cpu_attempt2/重新执行两分支。新旧loss/history数值、参数、optimizer、scheduler及预测完全一致。首次不属于正式训练，也不冒称成功。
2. GPU完整历史重入节点fold0 G0完成，best epoch一致、inner_val/outer_test的best/last所有预测类别一致；history浮点差异逐轮保存，未放宽门槛。正式fit计数为0。
3. real_mask.json：真实节点图三个分区，屏蔽位置直接logit梯度为0，翻转这些位置标签不改loss、best判定或主metrics。graph节点仍存在。
4. placebo_smoke.json：G0P一轮CPU训练、各空canonical参数梯度0且值不变，checkpoint重复加载预测一致；按层数值分母证明通过。
5. 29项新增定向测试通过，含node/contract完整短fit、aux全节点计分、排除标签改变的数值不变、错identity/label/type拒绝、6类文件SHA变化拒绝、audit tensor版本变化拒绝、G0P注册破坏检测、旧协议分派、失败批次禁止启动worker和nonSolidiFI口径。首次pytest因basetemp父目录未建出现20 setup errors，随后建立专用父目录重跑通过；没有删测试或放宽断言。

### 70.5. 当前执行状态与待追加交付

目前运行全套v2和原项目回归，同时准备170份零步初值；此段为过程记录，不能当完成的正式170结果。随后先执行两个正式试点：重入合约fold0 G0、重入节点fold0 G3R；通过后在全矩阵复用，不重新挑成绩训练。批次运行期间只输出进度/耗时/资源，不汇总F1。任何正式fit失败立即停止、保留attempt，必须用户确认才重试。计划封存后不改计算代码、hyperparameter、标签、fold或seed。

WSL虚拟盘剩余容量与宿主E盘均已检查；宿主E盘约204GiB空闲、C盘约21GiB空闲。产物继续留WSL，不另写C盘。仅清理本批专用_test_tmp中可复建测试文件及明确无用缓存；正式weights、receipt、history、必要审计与用户其他文件不删。最终测试计数、正式任务数量、结果、清理量和提交状态另行追加。


### 70.6. CPU零步初值准备优化、授权与验证（Codex，2026-10-30）

**问题与原过程**：按每折每剖面重新装配固定图，CPU准备约12分钟仅完成3个重入合约折。第一轮prepared/保留三个完整fold manifest及partial状态；修正新执行器与旧训练器必须共享.training.lock后停止并保留源码快照prepare_attempt1_source.py、停止原因。第二轮prepared_attempt2/在用户批准优化后停止，记录prepare_attempt2_stop.json，未封存plan、未进行正式fit。不是训练失败自动重试或接着epoch训练。

**用户选择**：对“仅在CPU准备阶段复用从未训练的剖面模型结构，再按原种子和语义规则重新写入全部参数；先证明与逐折新建参数逐位一致”明确答复：“同意先证明逐位一致，再复用未训练结构（推荐）”。此为本轮第二项获批调整；之前只读归档核验批准仍有效。没有把这项批准扩大为修改训练器、模型、初始化算法或学习率。

**实施位置与逻辑**：新增benchmark_v2/initial_preparation.py，版本prompt8h-untrained-cpu-structure-reuse-v1。每任务内部固定graphs/config，缓存G1R/G2R/G3R/G3四个CPU模型；get仅接受四种增强剖面，要求零optimizer steps且无gradient，禁止GPU结构。每折G0仍按原constructor seed重新构造；缓存模型交给未修改的experiment/init.initialize_family，从G0语义复制共有参数、按原独立语义随机种子及自身bank Xavier重写新增参数，未知parameter仍报错。所有state tensors逐折clone封存，未训练状态不会被下一折原地修改。G0P仍按每折G0新建。正式execution.construct/fit进程不采用该cache，仍严格加载各自SHA绑定初值并恢复fit seed。

**证明策略**：使用prepared/第一轮原逐折新建的重入合约fold0/1/2 G0/G1R/G2R/G3R/G3共15份真实初值，只读校验文件SHA、state digest、task/fold/profile/constructor seed/fit seed及optimizer_steps=0，逐参数torch.equal比较新生成状态；这些权重不被load进待生成模型。证明引用旧准备源码快照和初始化实现SHA。acceptance/structure_reuse.json未通过时create拒绝封存。新执行输出独立prepared_attempt3/；旧两次结果不覆盖。

**测试及更正**：新11项=8种task/profile等价组合+3种拒绝条件；等价测试在第二折先将缓存所有参数填成123，再用原初始化完整重写并与新建逐位比较，确保不只是碰巧沿用旧值。首次8项失败由测试使用不同节点类型集合的small_graph独立fixture造成，改用已有test_model.hcg/augment同源fixture，未改变生产算法或放宽等价断言。重跑共41项通过、0失败/跳过、4条既有DGL distutils弃用警告，日志reuse_tests.log及reuse_tests_fixed.log均保留。新增共享GPU锁测试已单独通过，使用旧.training.lock阻止新旧协议并发；不是更改训练计算。

**边界**：此阶段只减少CPU结构装配，不承诺减少GPU每轮时间或显存。真实证明及后续170正式结果另行追加；本条不声称正式训练完成。未来服务器显存充足的安排保持，本轮按授权本机local_dev_v1运行。


### 70.7. CPU结构复用实证通过（Codex，2026-10-30）

acceptance/structure_reuse.json已通过：真实重入合约fold0/1/2各G0/G1R/G2R/G3R/G3共15项；5562个state tensor、74068122个参数元素，均与原逐折新建封存参照torch.equal逐位一致，文件SHA与state digest复核通过。引用权重只作比较，没有加载到新生成模型；全部optimizer_steps=0。随后启用批准的CPU复用，并在prepared_attempt3开始最终准备；尚未启动正式fit。原训练种子、semantic算法和Xavier尺度均不变。


### 70.8. 优化后的完整回归与清理（Codex，2026-10-30）

v2完整套件最终2614 passed、9 warnings、221.04秒；旧回归223 passed、29 warnings（其源文件未变，沿用本轮已完成结果），总2837唯一测试，0失败/跳过。41项定向测试包含在2614内，不重复相加。核验起始清单实际为703个Python+4个Markdown，共707项；703个原Python SHA全部未变。final_regression_tests.json记录最终计数。

两次清理仅本轮pytest basetemp：_test_tmp 224732666字节；_test_tmp2 241591053字节，总466323719字节（约444.72MiB），符号链接仅删除链接本身，不遍历外部目标；两份cleanup清单保存。正式初值、原图/NPZ、checkpoint、history、收据、失败证据及其他用户文件不删。prepared_attempt3仍在准备，未汇总F1、未将准备数量写成正式fit数量。


### 70.9. 最终初始化与执行计划封存（Codex，2026-10-30）

prepared_attempt3/四任务30折170份零步初值全部生成，stage执行plan.json/seal排他封存。plan SHA：cb8daf22ed9fb9cd81fe575548d338408a5420f62e7a6da529d402c148eb8a2c。绑定原8G plan/seal、L-audit、N-anon-s、分组nested折、seed1、local_dev_v1、所有初值/特征/标签/schema/runtime以及六个验收门槛（历史150归档、CPU两轮、完整GPU历史回放、真实mask、G0P smoke、结构复用逐位证明）。旧准备plan和旧false授权字段不改。

CPU准备完成后，orchestration.command.json记录的串行调度进入pilots，先重入合约fold0 G0，再重入节点fold0 G3R；各自独立进程。任何失败会停止，不自动重试。试点通过后复用计入170并按plan顺序继续；全矩阵170/170验收后才运行reporting。此段只记录开始试点，不表示任何正式fit已经完成；源码封存后不修改计算代码，不在运行中提交Git。


### 70.10. 首个正式fit成功、验收缓存接口阻断并停止（Codex，2026-10-30）

**实际完成**：reentrancy_contract/fold0/seed1/G0完成19轮；best zero-based11（第12轮），last18（第19轮），best/last的inner_val与outer_test重载全部一致。worker收据及原始产物完整。重新在未修改代码上调用verify_one完整只读验收通过；结果cache_failure_diagnosis.json。正式完成1，未开始169；无任何fit自动重试，第二个试点未启动，没有全矩阵F1统计。

**错误位置与证据**：新execution.fit_one保留trainer在资源采样器活跃期间写出的result.json，又在采样器退出后写final_result.json；旧experiment/acceptance_cache.py::_dependencies固定读取result.json，随后又加入相邻完整memory_samples.jsonl。中间记录raw SHA=b42367719a11c6dc88be383e0da78b7cd5cff6edbf0a5c35dbc0b64f4d44230a，最终记录与实际文件均=d37dcf6f805e1d4013f1dd25dde1f09d40dcc21707c6ae6f48a918e6d7c8bdd0，故触发Conflicting or changing dependency。这是本轮新增缓存接口缺陷，测试遗漏了异步资源采样关闭与旧缓存创建的组合；不是模型/标签/DDG问题，也不是数据被篡改。没有以测试全过掩盖此实运行阻断。

**资源与停止**：peak allocated 1230.83837890625MiB、reserved1410MiB、整卡最小free400MiB，memory_tight=false。GPU已释放；orchestration_status标stopped/pilots/exit1，requires_user_review_before_fit_retry=true。精确耗时/原始资源摘要在诊断和final_result中。成功fit不会因为控制器失败变成需要重训；修复后应复用。

**待批准方案**：仅对8H缓存依赖收集改用采样结束后的final_result.json，保持全部收据文件/原始日志SHA校验；旧cache、旧plan/seal不改，另封存运行版本修订及批准记录。补充该实际接口回归、篡改拒绝测试后复用首个结果，继续169。用户明确要求失败后经确认才恢复，已提问，当前未修改冻结运行代码/未实施修订/未继续训练。详见PROMPT8H_REPORT.md。旧两次CPU准备、全部重要日志和成功收据均保留。


### 70.11. 用户批准缓存接入修复与恢复169项（Codex，2026-10-30）

用户明确答复：“同意修复缓存接入并继续剩余169次（推荐）”。批准原问及答复存cache_fix_v1/approval.json，绑定旧plan/seal和cache_failure_diagnosis；首个成功fit不重训。旧停止状态记录不覆盖，恢复另用独立运行状态。

**最小代码调整**：新增benchmark_v2/acceptance_cache.py，复制原experiment/acceptance_cache.py并在头部记录来源SHA a6afa11d40334cdbe49abed55e04129246a41ba6eeca8edf344f000544eae145；仅新协议依赖收集读取final_result.json，并保留result.json作为receipt绑定的中间产物，原始采样日志仍严格SHA核验。旧协议依赖直接委托旧函数，旧文件完全未改；seal身份、库存、mtime/size和最终全量SHA规则不放宽。新增runtime_amendment.py只允许execution.py元数据/缓存接入变化及上述两个新增模块，所有其他运行文件必须与旧plan SHA一致。

execution.py仅改五处：导入修订核验、load核验独立修订、started增加benchmark_runtime_amendment、verify_one核验启动版本、controller导入新缓存。数值函数/训练循环不改；字符串精确变换证明保存dependency_proof.json。首个旧收据列为唯一legacy_success，不修改其启动记录或receipt；新拟合必须绑定新修订。新修订用runtime_cache_fix_v1.json及独立seal，不重签旧plan/seal。before executor逐字节保存在cache_fix_v1/execution_before.py。

**实证与测试**：真实首个fit重现旧缓存摘要冲突，新依赖收集35项全部SHA通过，训练目录文件前后完全一致。新增test_benchmark_cache_fix.py覆盖旧失败/新通过、旧协议完全一致、采样/中间/最终/权重/receipt篡改拒绝、缺final拒绝、修订越权/错seal/错批准/错proof/旧收据改变拒绝、新fit缺版本绑定拒绝。定向加旧缓存/执行器共96通过、4条已有DGL警告；223旧回归通过、29警告；v2全套正在运行，最终计数与封存恢复状态另追加。没有新正式拟合，没有修改训练超参/图/标签/特征/折/初值。


### 70.12 2026-10-30 Prompt 8H 缓存修复验收通过、获批恢复（修改 AI：Codex）

用户已明确批准“修复缓存接入并继续剩余169次”。定向/相关96通过（包含在全量内），v2全量2632通过、原项目223通过，共2855项唯一测试，0失败/跳过。警告分别为4/9/29条既有依赖/弃用警告，完整日志与SHA保存在cache_fix_v1/equivalence_proof.json。真实首个fit完整verify_one、final_result依赖缓存创建及缓存命中全部通过，new_fits=0；没有重训或修改该结果。

独立修订runtime_cache_fix_v1.json SHA：7a1e4ed3a280a40b881332ba0abbd01a5c9e5e3813c1c89c2b6660f4b37c0b22。原plan SHA仍为cb8daf22ed9fb9cd81fe575548d338408a5420f62e7a6da529d402c148eb8a2c，原seal、缓存及停止现场保留。修订仅允许execution.py五处接入/审计调整和两个新模块；数值循环及原模型/数据/初值未变。旧成功收据仅限清单中首个结果可没有新修订字段，后续fit必须绑定修订。

接下来串行执行pilots，再all，最后reporting。首个重入合约fold0 G0复用；第二试点重入节点fold0 G3R通过后进入剩余矩阵。总目标170，恢复时已完成1，不将恢复称为完成169。新控制器日志/状态使用resume_v1名称，旧停止记录不覆盖；失败停止且不自动重试。完整验收前只记录进度，不汇总F1。运行期间冻结Python文件，不自动push。

最终实验按用户安排在显存充足的服务器执行，本批仍按明确授权在本机local_dev_v1运行，不混用两个环境结果。

测试命令（mando；CPU；OMP/MKL=2；原TREE_SITTER_LIB_DIR）：

```bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
```

本次修复新增test_benchmark_cache_fix.py的18项，检查旧资源SHA冲突可重现、final_result正确绑定、旧协议依赖不变、篡改资源/结果/权重/收据拒绝、运行修订限制、首个成功收据限定复用等。cache_fix_v1/dependency_proof.json记录五处准确文本转换与numeric_functions_unchanged=true；real_cache_acceptance.json记录真实验收证据。各测试日志及proof已绑定修订，不清理。


Prompt 8H正式恢复进度（Codex，2026-10-30）：独立修订和代码提交00c731e6生效；原首个成功fit完整复用，第二试点重入节点fold0 G3R通过，acceptance/pilots.json已封存。控制器已进入全部170项串行矩阵，目前2项完成；这是启动进度记录，不是最终结果。旧orchestration_status保留失败历史，新状态为orchestration_resume_v1_status.json。另清理本批cache_fix_v1/_test_tmp可重建临时树211615457字节（约201.81MiB），未跟随600个符号链接，不删除正式产物；cleanup_test_tmp.json留证。运行期无计算源码修改，尚未push。


### 70.13 2026-10-30 Prompt 8H 外部中断后的显式恢复准备（修改 AI：Codex）

用户在获知训练中断后明确要求“继续训练”。已完成71/170（重入合约25、重入节点46）全部重新完整verify_one通过；第72项重入节点fold7/G3的attempt_001停在第32轮，无成功receipt。Windows有约80分钟睡眠记录，末次采样仍有984MiB空闲；未找到OOM/Python异常/明确退出码，终止原因尚不确定，不将睡眠或显存认定为已证实根因。

现有执行器硬编码attempt_001并拒绝任何未完成尝试。为落实本次明确恢复指令，新增retry.py，最小调整execution的尝试选择、reporting的唯一成功收据定位、acceptance_cache依赖和runtime_amendment的修订链。原训练数值try主体、construct/binding_parts/prepared的AST保持一致；原trainer/DDG/HGT/tokenizer/特征/标签/折和初值不改。旧attempt_001及全部路径不迁移、不覆盖；仅指定失败任务可从封存零步初值重跑为attempt_002。已有71个成功结果复用，剩余99个正式结果待生成；不是从第32轮续训，也不是新seed。

resume_v2保留用户授权、71成功收据、全部中断文件SHA、4份修改前源码与精确编辑清单。将建立独立runtime_resume_v2.json与seal，引用原plan和旧cache修订，不重签旧文件。新尝试一旦再失败仍立即停止，无自动第三次尝试。80项定向测试通过，全套回归进行中；本条尚不是恢复训练已启动声明。最终显存充足服务器安排保持，本轮仍为已授权的本机批次。

实现细节：successful_attempt要求只有一份成功receipt且无其后的未完成start；next_attempt只对授权的task/fold/seed/profile和旧现场哈希完全匹配时返回attempt_002，任何第二次start/残留002/第三次start均拒绝；首次任务仍使用001。重试单独写G3_attempt_002_worker.log，原G3_worker.log保持。preflight原函数自动编号新收据，继续真实CUDA前基线检查。

运行版本修订只准4个接入模块变更和新增retry.py，绑定所有旧源码SHA、71个成功收据、原cache修订与回归证明。历史start只允许已封存71收据引用旧版本；新结果必须绑定恢复修订。reporting只修正成功attempt定位，不变更G*、指标、best/last、统计或任务顺序。缓存新增依赖覆盖恢复授权、旧现场和历史成功收据。验收测试包含重复成功拒绝、错job/未授权重试/旧现场篡改/重试残留拒绝、数值源码未变等21项新增。

恢复控制器采用独立会话的后台进程和新orchestration_resume_v2日志/状态，保留旧running状态文件的历史原文；不依赖当前交互终端存活。用户电脑仍须保持唤醒；不更改系统电源配置。训练期不改或提交计算源码，尚未启动额外seed、漏洞类别或新模型。


Prompt 8H显式恢复验收完成（Codex，2026-10-30）：80项定向测试已含于2653项v2全量，原回归223项，总2876唯一通过，0失败/跳过；警告分别4/9/29条既有依赖警告。原71个成功结果完整核验通过；重试初值SHA和tensor digest匹配、optimizer_steps=0、原fit_seed=1010007，真实旧结果的新修订缓存创建/命中通过。runtime_resume_v2.json独立封存，SHA f18dd07d04d4cc00e5a232818a65febe6ea4d413e4e8e81d044504ae2e1d96b4；旧plan/cache修订及其seal未改。新增21项测试确保只有被授权的002可重跑，训练数值try主体和构造/监督绑定函数AST不变。即将启动独立会话控制器，先复用71，再重跑第72项与后续任务；不是已完成99次的声明。实际进度见orchestration_resume_v2_status.json和full_matrix_resume_v2.log。


Prompt 8H恢复控制器补记（Codex，2026-10-30）：本地提交02db061c后，首次恢复控制器在只读验收到16/170时退出；新fit尚未启动，attempt_002.start不存在。原因是我同时清理已结束pytest的临时树，旧_code_refs会先rglob遍历artifacts再过滤，遇到已删除目录触发FileNotFoundError。这是操作并发冲突，不是训练数值/缓存错误；已保留full_matrix_resume_v2.log及resume_v2/controller_scan_race.json，71成功receipt和全部中断文件SHA重新核对未变，运行版本核验通过。

清理仅涉及resume_v2/_test_tmp共211184809字节（约201.40MiB），599符号链接仅删除链接、未跟随目标，正式证据和用户文件均保留。清理已结束，后续运行期间不再删除任何目录。原runtime_resume_v2修订、计划和计算源码完全不变；根据本次“继续训练”授权重新执行只读验收并继续尚未消耗的一次attempt_002，不自动重试任何新失败fit。独立后台进程新日志/状态为orchestration_resume_v3_status.json、full_matrix_resume_v3.log，原v2停止现场保留。此处v3仅表示控制器启动记录，训练计算版本仍为runtime_resume_v2。


Prompt 8H已实际恢复训练（Codex，2026-10-30）：orchestration_resume_v3控制器完成71份历史结果复用验收后，已启动第72项reentrancy_node/fold7/seed1/G3，worker PID 1333914，输出attempt_002；新start绑定runtime_resume_v2，仍使用原fit_seed=1010007。原attempt_001及其32轮历史、best.pt和日志保留原路径。后台supervisor PID 1333862采用独立会话；后续99项按原矩阵顺序串行、每项独立进程，失败停止。新计算接入已提交本地02db061c，未push；训练期间不修改代码、不再清理目录。此条只确认恢复，不代表170项完成，最终统计仍须全部验收后生成。


### 70.14 2026-10-31 Prompt 8H 全部170项完成、最终验收与结果（修改 AI：Codex）

完成状态：170/170 正式拟合已全部验收，complete.json 的 passed=true，orchestration_resume_v3_status.json 的 status=complete，reporting 已结束；本次检查未发现 benchmark_v2 / orchestration_resume 活动进程。按任务为重入合约25、访问控制合约25、重入节点60、访问控制节点60；节点任务包括每类10次G0P。恢复前71项成功结果只读复用，恢复后99项完成，其中重入节点fold7/G3使用获准的attempt_002，从同一封存零步初值开始，原attempt_001仍完整保留。不得将170个成功结果与中断尝试混为额外随机种子实验。

本次收尾仅追加文档与独立完成核验记录；没有改计算源码、图、特征、标签、划分、初值、学习率或早停规则，没有重训、换seed或删除结果。原plan/seal与runtime_cache_fix_v1、runtime_resume_v2均保留；训练运行版本仍为02db061c / runtime_resume_v2，v3只是控制器启动记录。本次逐一复核170份成功收据SHA、16份汇总产物SHA及报告绑定的plan/complete，并复核旧中断现场所有文件SHA。记录在prompt8h_v1/final_review_2026-10-31.json。

本批主口径为N-anon-s特征、L-audit节点标签视图、冻结分组nested划分：inner train更新，inner val选best/早停，outer仅评分，完整固定图前向。节点主指标排除C2_include=false，不是去重源码行F1；orig-all在全部原HCG节点上以原标签独立报告。合约标签维持原值。外层评价仍为同一数据集上的交叉验证，且完整图前向有传导式设定，不能称独立外部测试或已证明跨项目泛化；L-audit是诊断标签视图，未确立真实漏洞金标准。

**best主结果：各折等权Buggy-F1均值（%）**

| 任务 | G0 | G1R | G2R | G3R | G3 | G0P |
|---|---:|---:|---:|---:|---:|---:|
| 重入合约 | 93.6807 | 95.1111 | 95.0159 | 95.0159 | 95.1526 | — |
| 访问控制合约 | 91.0199 | 92.0589 | 92.0589 | 93.0075 | 93.0075 | — |
| 重入节点 | 98.0885 | 98.2683 | 99.1376 | 99.1246 | 98.9613 | 98.0312 |
| 访问控制节点 | 97.7105 | 97.7369 | 98.2142 | 98.3536 | 98.1856 | 97.5643 |

G0是同批匿名特征、分组划分及标签口径下的原HCG基线，不是论文表格数字。best严格取最低inner val loss，并非最高outer F1。

G3R−G0的配对BF1差值：重入合约+1.3352个百分点（2升/2平/1降）；访问控制合约+1.9876（2升/3平/0降）；重入节点+1.0361（10升/0平/0降）；访问控制节点+0.6431（9升/1平/0降）。合约5折仅描述性报告，不给显著性结论。预先指定主终点仍为重入节点G3R−G0：差值样本标准差0.6317个百分点、折bootstrap区间[0.6815,1.4253]、双侧Wilcoxon原p=0.001953125、四对照Holm后p=0.0078125。只有单seed，交叉验证折共享训练数据，这些统计不能解释成独立seed方差或以节点数夸大独立实验数量。

G*按预先固定的inner validation、各任务/折等权规则选择为G3（95.0935）；未使用outer指标选型。G*与主终点G3R是不同角色，不能因G2R重入节点均值略高而事后替换主终点。G2R重入节点99.1376与G3R99.1246接近，当前结果不能写成每新增一层关系都必然改善。G3R−G3在重入节点仅+0.1634个百分点，双侧p=0.193359375；不能据此断言双向总优于正向。

**last辅助结果（G0 → G3R，BF1均值%）**：重入合约91.8755→97.1921；访问控制合约79.1319→84.0331；重入节点98.2460→99.3010；访问控制节点97.9105→98.3999。方向与上述best一致，但last绝不替换best主结果。orig-all辅助best节点结果：重入95.8174→97.0159，访问控制93.5150→94.5056；不能与L-audit主表混用。

**关键词与外推限制**：同一L-audit pooled口径下，重入关键词BF1=85.5696，G3R=99.1158；访问控制关键词BF1=99.5114，G3R=98.3736。因此访问控制仍有明显关键词可解性与天花板，不能因模型均值改善就声称已摆脱数据捷径。访问控制nonSolidiFI仅20个正例，G0 TP=0/FN=20，G3R TP=2/FN=18；仍有困难真实样本未解决。小子集按预注册只给计数与P/R描述性Wilson区间，不给F1置信区间；pooled与等权折均值分开报告。图关系参数、消息聚合和优化路径都变化，不把差值全归因为纯依赖语义的因果贡献。

资源：170个成功fit记录的训练耗时合计17329.67秒（约4.81小时），不含准备、完整验收、先前中断fit和睡眠等待。峰值allocated=1895.21MiB，reserved=2094MiB，整卡最小free=44MiB；13次标记memory_tight，成功fit中possible_memory_spill=0。后者只是采样规则未触发，不能据此证明没有分页。local_dev_v1允许低显存记录而不中止；全部checkpoint重载检查通过。最终实验仍按用户计划在显存充足的服务器运行，本批是本机RTX3050 4GiB结果，不自动混入未来服务器结果。

测试沿用正式恢复前已完成验收：v2 2653通过＋原回归223通过＝2876项唯一测试，0失败/跳过；80定向包含在全量内，警告分别4/9/29为既有依赖/弃用警告。本次只追加文档与只读SHA核验，没有再运行训练或重复整套测试。缓存冲突修复、32轮外部中断、临时目录清理与只读扫描并发冲突的历史现场均保留，详见70.11—70.13，不抹去失败历史。

交付目录：scripts/DFG/experiments/artifacts/dfg_v2/prompt8h_v1/reports/，含REPORT.md、report.json、selection.json、逐折/均值/配对差值/Holm、best/last、orig-all、pooled OOF、关键词、错误概率变化、关系支持/梯度、资源及历史名称描述性对照共16项绑定产物；reports/receipt.json绑定它们的SHA。此次停止在完整170项及汇总，不启动更多seed、其他五类漏洞或模型扩展；未自动push。


### 70.15 2026-10-31 Prompt 8H GitHub archive (Codex)

User authorized pushing the completed work. Archive all 4959 text result
and evidence files, including 170 successful fits, together with the three
implementation/fix commits. Two oversized reports have verified lossless
gzip copies; 542 .pt files and one runtime lock remain local. Original
artifacts and seals are unchanged. Scope, SHA inventory and binary
limitations: docs/github_archive_prompt8h_2026-10-31.md and adjacent JSON.
Use existing Windows Git/proxy plus WSL credentials for a normal push to
origin/dfg-v2, then verify remote HEAD. No extra training, deletion or model
changes. Final sufficient-VRAM server plans remain; this batch is local.


## 71. 2026-11-01 NodeSem NS-P0：输入侦察与载体接入核实（修改 AI：Codex）

### 71.1 任务、依据与范围

用户要求开始scripts/node_sem/PROMPTS.md的NS-P0，并先读第一Prompt之前的全部介绍、设计与5.1共享上下文。起始分支node-sem、HEAD 489cebe29181bddbd9fa6170fc4498f082fc9ac7；按文档执行pull --ff-only origin node-sem，Already up to date。PROMPTS原文SHA、每份源码和输入SHA在recon.json中绑定。本轮仅做只读侦察和接口断言，不实施特征、Adapter、执行器或新训练。

仅新增scripts/node_sem/RECON.md、recon.json、recon/inputs.py、carrier_probe.py、text_ast.py、cfg.py、run.py、PROGRESS.md；已有HANDOVER与本文件仅追加。原scripts/DFG目录没有新增或修改，原HGT/tokenizer、图节点/边/标签/512维特征、折、初值、历史结果、plan/seal不变。产物留WSL项目目录，没有写入C盘新的运行日志。

### 71.2 实施方式和重要选择

inputs.py沿8H plan/seal→8G source preparation与命名清单→图store/seal→F0/F3及特征manifest/NPZ读取，按引用SHA核验，不猜文件名。完整核验60份G0/G3R成功收据，覆盖四任务30折，每份声明产物SHA、effective_config、prepared初值、binding一致；共2137个唯一文件SHA。四任务文件/分组为142/124、71/57、114/107、57/52，合约5折、节点10折；具体配置逐项原样写入RECON，未把节点学习率0.0002/0.005与合约0.0005/0.01混用。

初值安全核验：先前只读探查包含torch.load，被自动审批以pickle可执行反序列化风险拒绝，命令未执行。随后改为文件SHA、ZIP/pickletools非执行原始头核验，确认untrained_initial、optimizer_steps=0及task/fold/seed/profile/constructor_seed/fit_seed；state_sha256在prepared、initialization_ref和binding间一致。没有绕过拒绝、没有重载历史模型、没有本轮独立重算tensor digest；此限制在报告和机器记录中明确。NS-P0要求的路径/身份可确认，不能扩大表述成全面checkpoint重新验收。

carrier_probe.py构造小fixture与真实重入节点G3R；后者经原assemble得到匿名512维特征，深拷贝后为所有节点（含env_source）赋固定随机float32[600]。冻结make_model与validate_registration原样调用；B仅将17个adapt_ws替换成Linear(600,128)，通过runtime注册和build_binding/validate_binding。临时合成JSON/NPZ放WSL /tmp且退出即删；对临时manifest故意改变一个字节时校验正确拒绝。临时引用是接口证明，不是新的正式特征或checkpoint。

C用G0小fixture、600维、layers=0，节点与合约分别前向、交叉熵反向、gradient_audit；另独立重算gelu(adapter)→分类/文件池化，结果逐位一致。参数值未改变，无optimizer.step或trainer.fit，原图指纹保持。A/B没有真实600维HGT前向，未来NodeSemAdapter/融合、FitInputGuard和实际GPU预算仍须后续阶段验证。配置传值须区分None与0，不能用layers or default吞掉0层。

text_ast.py使用原node_code_view和匿名ProjectionView+Projector，按类型记录抽样、pydot引号、原整子树对比、条件/循环头/签名/合约头。end节点用现有synthetic_owner、else-if记录return_if_root，输出END哨兵而非猜最近行。注释按AST字节范围空白化以保留分隔与换行，复解析并比对执行token；无源码写回。函数首次出现编号的词法去重单列含体/无体与modifier等，不作为最终LLM缓存等价类。

cfg.py复用legacy及V2CFGBuilder，统计后继/入口、角色投影、modifier绑定与受限prefix执行。只观察CFG构造，不执行新支配算法，不把构建成功视为完整RD分析。全部图加载在SHA确认后使用现有restricted safe_graph，不使用普通pickle.load。独立审查另补图store/seal链、资源CSV对报告收据预期SHA及170个唯一任务矩阵的严格核验。run.py组织四部分，只输出JSON并在前后核对冻结运行版本和CUDA未初始化；无新功能。

### 71.3 实测与数据结论

真实重入节点G3R共12223节点（12036原节点+187env）、23703边。512维构造8.462秒、5111012参数；600维9.494秒、5302500参数；差191488=17×88×128，注册和替换通过。单次CPU计时非稳定性能承诺。零层节点/合约反向骨干梯度L1为649.073739/694.396043，分类头18.313421/20.411260，有限且非零；无DDG支持是预期，不要求不存在的关系梯度。

四任务原节点匿名文本全覆盖18312/12036/13432/7710；普通Projector节点17080/10977/13069/7495，其余主要合成end身份。所需AST子范围提取通过；while分别7/7/9/9，不足10如实记录。注释4299/2249/2848/1210；处理前后ERROR/MISSING均0，执行token不变。函数总数4035/2283/3761/2206（含modifier与无体声明），含体3569/2101/3306/2019，词法归一化去重1273/604/1138/593。仅解析核验，没有新增编译验证。

CFG支持按不含modifier定义的含体函数统计：3135/3404、1964/2045、2797/3148、1859/1958，入口可投影3081/1928/2760/1835；全部事件锚点可投影1947/1067/2315/1657。缺失主要原图无emit/revert/fallback节点，不删分析中间块。HCG CFG端点精确属于不同函数的边88/1/147/67，故不能直接把整图当函数内支配图。modifier调用AST609/193/613/218，绑定549/178/528/195，其中继承266/88/283/86；受限prefix执行仅285/537、107/171、261/549、111/197。绑定和可执行覆盖不是同一指标，调用语法还可能包含基类构造。

F3四类正向边按重入合约/节点、访问控制合约/节点：DATA_DEF_USE 5710/3469/5773/3923；READS_STATE 4314/3070/2208/1091；WRITES_STATE 3108/2254/1609/767；ENV_FLOW 3857/3200/2536/1948。环境节点298/187/261/182。F3保存正向，G3R运行时加显式反向，不可重复反射。边实例、方向、属性、每文件环境数量和全部引用在recon.json。

### 71.4 用户批准、原文差异与待确认设计

用户明确批准：NS-P0只允许侦察脚本，而共享上下文要求运行不存在的NodeSem测试目录；本轮用侦察断言与两套已有回归，专用tests目录留到NS-P1，未提前扩展范围。

旧plan.runtime与当前_code_refs字面不相等，是8H已批准cache/resume修订造成；当前与runtime_resume_v2完全相等，原execution.load只读通过，原plan/seal不改。此处使用已有有效批准链，不新签seal或放宽入口。

下列建议仅登记为待后续用户确认，本轮不修改方案：
1. 原Projector为AST身份读取结构性label，与未来特征白名单的全面禁止有接口冲突；需明确身份对齐边界，目标标签仍不得进入特征并需扰动验收。
2. DATA_DEF_USE所有边不直接带变量拼写，只有ddg_fact_indices；变量名在已封存F3 audit.layers.L1.evidence。M2需明确sidecar SHA依赖，原名经8G文件内映射；不可泄漏symbol身份中的文件路径/绝对行号。
3. if/while条件支配语句不等于守卫通过，当前语义CFG后继无分支极性、require/assert无显式异常出口。NS-P3具体守卫字段需先定义支持规则，回退/缺失保持未知，不能当成无守卫。

### 71.5 验收、资源、未执行事项与停止

mando CPU命令（PYTHONDONTWRITEBYTECODE=1，CUDA_VISIBLE_DEVICES为空，OMP/MKL线程2，原TREE_SITTER_LIB_DIR）：
- python -B -m scripts.node_sem.recon.run：全量169.64秒，断言通过。
- python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests：2653通过、9警告、171.91秒。
- python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py：223通过、29警告、4.16秒。
总2876项唯一测试，0失败/跳过；5新脚本Python3.7 AST语法通过。警告为既有DGL/distutils与NetworkX gpickle弃用；回归内部合成fixture训练不计作新增真实训练。

历史170项资源CSV已绑定报告SHA和唯一矩阵；N-A180/N-B90/N-C120/N-D60的fit计算参照约4.814/2.473/3.475/1.738小时，未含构造校验、编码器/LLM、教师/蒸馏、新适配器及早停变化；N-B零层以G0两层耗时占位。这不是总工期承诺，NS-P4应实测。

最终实验按用户安排在显存充足的服务器执行；当前RTX3050 4GiB限制仅属本机开发条件。本轮没有新GPU训练、下载、安装、特征算法、完整Adapter或正式计划，没有修改原运行产物，也没有自动push。完成NS-P0本地提交后停止，不推进NS-P1。完整结论和引用见scripts/node_sem/RECON.md及recon.json。


## 72. 2026-11-01 NodeSem NS-P1：载体、共享嵌入、执行器与 S0 等价验收（修改 AI：Codex）

### 72.1 输入、范围与 r4 决策

本轮从 node-sem 分支 HEAD 27ea6617fd9fc81d9d60cf068122b8d8c996d930 开始，pull --ff-only origin node-sem 返回 Already up to date。先完整阅读更新后的 PROMPTS.md 开头、第1—4节设计、5.1共享上下文，再实施5.3 NS-P1。PROMPTS 原文未修改；原始SHA、三份记录追加前的长度/摘要和批准详情保存于 scripts/node_sem/artifacts/ns_p1_acceptance/decisions.json。

r4 已正式纳入上轮 NS-Q1/Q2/Q3：结构性 DOT label 只由冻结 Projector/node_code_view 读取用于 AST 身份，不作为漏洞目标或特征文本；未来 M2 的标量名字来自封存 L1 evidence 中的 Symbol.name/kind，经 ddg_fact_indices 对齐并经过8G文件内映射，不从符号id、路径、跨度或原始type_name取特征；未来守卫采用文档列出的AST词法规则与分支极性/未知状态，不把HCG支配关系当成守卫成立。本轮只记录后两项依据，没有提前实现 M2/guard。S1 采用一份模型级共享 EmbeddingBag(V,64)，每类型仅加 Linear(64,128)，不建17份表，也不展开 N×512×64 张量。

全部新增核心代码、配置、测试和产物在 scripts/node_sem；只有 HANDOVER、本文件和 NodeSem PROGRESS 追加既有文档。scripts/DFG、作者模型、HGT、tokenizer、图、匿名NPZ、标签、折、旧初值与8H计划/seal/收据保持不变。没有下载、安装、GPU任务或正式训练。

### 72.2 用户批准的反序列化边界与60份初值补验

NS-P0 曾因 PyTorch pickle 风险被自动审批拒绝，因此没有独立重算初值张量摘要。本轮按照新文档第0节重新征询，用户明确回复“批准，仅按上述范围和SHA核验边界执行”。范围限定：8H prepared_attempt3 零步初值、8H runs checkpoint，以及 NodeSem 自己生成并封存的文件；每次 torch.load 紧接着核对文件SHA。承认 torch1.8 没有 weights_only，SHA证明身份，不能把 pickle 描述为安全反序列化。

新增 checkpoint_io.load_checked：解析真实路径、限制批准目录、检查封存path/SHA格式，在同一个打开的文件句柄上流式SHA、seek回起点后加载；有state_dict时再独立重算 tensor_digest，同时核对payload与引用的state_sha256。越界路径/符号链接、篡改文件和张量摘要有负例测试。冻结入口本身已有紧邻SHA的加载沿用；不 monkeypatch 冻结模块。

60/60 G0/G3R 零步初值全部加载并独立摘要通过，耗时7.25秒；每项同时核对prepared、initialization_ref、binding及收据，kind=untrained_initial、optimizer_steps=0、task/fold/seed/profile和constructor/fit种子一致。记录在 artifacts/ns_p1_initial_digests/digests.json 与 authorization.json。旧NS-P0“不曾重算”原文保留，本节补充本轮完成的验证，不改写历史。

### 72.3 实现文件与关键逻辑

新增 __init__.py、feature_spec.py、carrier.py、adapter.py、model.py、init.py、execution.py、checkpoint_io.py、equivalence.py、equivalence_resume.py、configs/S0.json、configs/S1.json，以及专用tests。两个配置模板的manifest为空，正式装配前必须填入带SHA的真实引用，不能把模板直接当有效输入。

FeatureSpec兼容Python3.7：有序模态、严格字段、规范JSON摘要、存在位与列区间、carrier_dim，以及显式None/0层数语义。S0只能是单一TOKEN_IDS/raw_linear/512维且无存在位；S1为存在位+512个ID，即513维。尚未实现的多模态融合、gated、dropout明确拒绝；S1的单模态线性路径沿用concat配置标识，不宣称已完成多模态concat。

carrier逐项验证manifest/NPZ/source SHA、版本/视图/任务、原节点ID或env:<file>:<key>行身份与顺序、code SHA、维度/dtype/有限值、逐行向量摘要及存在位。token模态必须来自冻结 spelling_features.assemble；env节点原token保持。只写内存深拷贝，逐行生成载体记录；恢复副本token后与输入整图指纹比对，并再次确认输入原图指纹未变。write_carrier排他创建NPZ和manifest。结构锚点由冻结ProjectionView+Projector检查，不按最近行猜测。

S1在模型级注册唯一 nodesem_shared.token_bag；适配器用非注册引用访问它，每种节点类型独立Linear。ID转long前验证float32、精确非负整数、词表上界、连续右填充、存在位一致。只把非零ID打平成EmbeddingBag输入，空bag为零；线性输出交给原作者forward的gelu，空输入经过线性层可以得到类型bias。词表来自本地已核验TokenEncoder，真实V=32100。

make_nodesem_model复用冻结make_model，仅S1替换adapt_ws，S0保留原Linear；构造顺序与原种子一致，spec.layers=None才回退config.layers，0不会被吞掉。validate核对载体、适配器数量/类型/布局、共享表唯一性与实际层数，再调用冻结validate_registration。S1新增参数确定性初始化：按constructor种子、参数全名、task/fold/profile/spec摘要派生独立生成器；Linear权重Xavier、bias零，EmbeddingBag N(0,0.02)且第0行零，LayerNorm 1/0。gcs/classify精确复制同折同剖面的8H零步初值；S0全部参数精确复制。执行器再次核对S1共享骨干与封存8H初值，而非只信新payload自己的摘要。

execution文件头记录原执行器路径/SHA；有独立VERSION、plan/seal/authorization，runtime为原_code_refs与NodeSem生产Python的并集。任务绑定spec、载体、图、标签、划分、schema/support、初值与实际配置；旧训练器、监督、FitInputGuard、checkpoint、资源策略与共用GPU锁原样import。S0只读verify历史收据；S1未有formal授权时拒绝训练。控制器按任务独立进程串行，成功核验后复用，失败保留并要求明确的独立重试授权。没有放宽旧8H入口或旧seal。

### 72.4 两项验收口径调整、问题处理与保留证据

用户批准把“输入完整性”与“特征不变性”拆开验证：冻结assemble会检查包含标签属性的整图指纹，因此原manifest应拒绝被扰动图。仅测试用临时manifest重绑定扰动图指纹，NPZ、行身份、code与source引用不变，验证type_label/node_info_vulnerabilities/method或结构label前缀改变后载体逐位不变；破坏AST锚点仍由冻结Projector拒绝。正式manifest、旧代码和数据完全不改。调整记录在decisions.json及扰动测试。

准备阶段的两个目录接入问题均已修复并补回归：代码审查发现冻结trainer只做dest.mkdir，不会创建上级目录；实际准备又发现冻结prepare.write也不创建specs目录。后者发生在任何计划封存或fit之前，生成文件为0；只在核验路径和确认为空后移除本轮空目录，失败摘要留在preparation_failure_001.json，没有删除历史结果。

首组重入两个CPU fit均完成2轮，初值、inp、字典、非特征binding、每轮损失、最终参数和预测比较已通过，随后在scheduler.anneal_func对象比较处停止。实证该字段是PyTorch1.8 OneCycleLR绑定方法，所属实例不同导致直接==为false；函数实现和数值状态相同。用户明确批准改为核验同一OneCycleLR类和同一_annealing_cos函数实现，其余scheduler字段、Adam、参数、预测仍零容差。负例拒绝换函数、换所属类和微小数值差异。

原计划/seal、failure.json、38个重入CPU产物、修复前equivalence.py均原样保留。另建acceptance_revision1计划，runtime仅允许equivalence.py验收比较变化及新增equivalence_resume.py；execution.load的旧保护不改。旧重入不重训：重新构造零步模型核对checkpoint输入/binding，再读取原best/last、optimizer/scheduler/history/predictions复验。明确初始内存快照原来没有持久化，此次是重新构造验证；最终状态对应冻结训练器评分结束恢复的last。只补尚未执行的访问控制两个CPU fit。本次不是新seed重复或epoch续训。

### 72.5 实测、测试与CPU等价结果

四任务×G0/G3R×S0/S1共16次真实载体检查通过，原图指纹和节点身份保持。原图/增强图节点：重入合约18312/18610、重入节点12036/12223、访问控制合约13432/13693、访问控制节点7710/7892。全部token为词表内整数和右侧填充；最大ID重入31899、访问控制合约31922、访问控制节点31899。真实重入节点G3R S1共17节点类型，唯一嵌入表2054400参数，总参数6190564，相对S0的5111012增加1079552；CPU有限值前向通过，未做S1正式优化或GPU显存试验。carrier_probe.json如实注明探针运行及后补防御断言的时间顺序。

60/60历史S0结果通过新执行器完整只读验收，包括120份best/last权重SHA/张量摘要、收据、配置、标签、schema、资源和既有预测指标独立重算，耗时76.90秒；不是新增60次训练。NodeSem验收计划引用这60项，不修改其历史结果。

CPU等价只选择重入节点fold0/G3R、访问控制合约fold0/G0。两侧均复用benchmark_v2.trainer.fit，每侧2轮，配置只把maximum_training_epochs改为2，schedule_epochs仍50；原配置device字段保留用于比较，实际构造设备明确为CPU，CUDA不可见。constructor与fit种子分别恢复。核对初始参数、各类型inp、canonical字典、原节点ID、非特征binding、每轮loss/学习率、最终参数、best/last、Adam、scheduler数值状态和inner/outer预测；仅运行耗时不比较，scheduler方法按上述已批准的实现身份比较。完整结果见 artifacts/ns_p1_equivalence/equivalence.json，以下追加最终实测摘要。


最终验收：两任务均通过。初始参数/输入/canonical字典/原节点ID/非特征binding、两轮train与inner-val loss、best/last参数、Adam全部状态、scheduler全部数值字段、inner_val/outer_test及orig-all辅助预测均逐位一致；scheduler绑定方法按批准核验同类同实现。

| CPU检查任务 | 原入口构造/秒 | NodeSem构造/秒 | 原入口fit/秒 | NodeSem fit/秒 |
|---|---:|---:|---:|---:|
| 重入节点 fold0 G3R | 15.969 | 30.813 | 35.177 | 35.032 |
| 访问控制合约 fold0 G0 | 15.040 | 31.461 | 31.393 | 31.885 |

构造计时包含NodeSem新增SHA、载体与AST身份检查，单次测量不作为稳定性能结论。两个任务每轮(train loss, inner-val loss)：重入(0.7502492666244507,0.721899688243866)→(0.717499315738678,0.6863310933113098)；访问控制(0.7030845880508423,0.680452287197113)→(0.648896336555481,0.6425345540046692)。这些是短检查证据，不能用其F1评估S1效果。共4次真实CPU验收fit，每次2轮，无重复重入fit、无正式fit。60份历史复用完整核验另有historical_reuses.json；修订完成时复查其收据身份并引用之前完整验收，不声称又重新载入了全部历史权重。

实际命令（mando、CPU、CUDA_VISIBLE_DEVICES为空、PYTHONDONTWRITEBYTECODE=1、OMP/MKL线程2、既有TREE_SITTER_LIB_DIR）：
- python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests：2653通过，9警告，155.24秒。
- python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests scripts/DFG/tests tests/test_graph_utils.py：修订前386通过，其中NodeSem163、原回归223，29警告，5.58秒。
- 批准scheduler修订后 python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests：184通过，4警告，5.21秒；新增21项修订验收测试。
- python -B -m scripts.node_sem.equivalence prepare；python -B -m scripts.node_sem.equivalence run：原准备和首组检查，停在方法对象比较处。
- 经明确批准后 python -B -m scripts.node_sem.equivalence_resume prepare；python -B -m scripts.node_sem.equivalence_resume run：独立修订通过，旧产物保留。
最终唯一测试184+2653+223=3060，0失败/跳过，不把重复定向测试计入总数。警告为既有DGL/distutils及NetworkX gpickle弃用。冻结源码未变，修订后只重跑受影响NodeSem套件。当前生效验收计划在ns_p1_equivalence/acceptance_revision1/batch/plan.json；最初batch/plan.json只作为归档来源，不能拿它冒充修订后的运行计划。

### 72.6 遗留范围与停止

本轮完成NS-P1骨架与验收，不等于完成NodeSem整套创新。尚未实现NS-P2的M1编码、M2上下文/守卫/行为画像、LLM教师与学生蒸馏、多模态融合、GPU显存预检或正式K折。现有通用载体严格要求行集合与当前图一致；未来若从F3为G0产生上下文特征，必须明确该profile的行视图，不能默默丢弃辅助节点。暂不自行更换方案。

最终实验仍按用户安排在显存充足服务器运行；本机RTX3050 4GiB限制仅属开发条件。本轮全部产物保存在WSL项目中，没有新增C盘运行日志、安装或联网下载；服务器尚未部署实测。三份历史文档只追加；完成本地NS-P1提交后停止，未自动push或推进NS-P2。


## 73. 2026-11-01 NodeSem NS-P1b：运行版本核验拆分与共享归一化（修改 AI：Codex）

### 73.1 范围、依据与保留边界

输入为 node-sem@0b1152b3083f068d94308f6244c47807a5f01c50，已通过 git pull --ff-only 同步，阅读 r5 的介绍、5.1共享上下文、5.3b NS-P1b和5B审查记录。r5指出的两项问题与源码吻合：NodeSem旧runtime遍历所有非tests/artifacts Python（包括recon和验收脚本），会阻断后续新增生产者之后的历史只读核验；r4 S1按文档使用N(0,0.02)，池化后的适配输入尺度很小。这是本轮明确批准的方案修正，不是根据S1分数反向挑参数。

新增和修改均在scripts/node_sem，原scripts/DFG/**、作者模型/特征/训练代码、图、标签、折、8G/8H与NS-P1历史产物不变。开始前对ns_p1_initial_digests、ns_p1_acceptance、ns_p1_equivalence（含acceptance_revision1）共118个文件记录SHA；不覆盖、不重签旧plan/seal。新产物仅artifacts/ns_p1b。延续已批准的本地torch.load来源边界，每次用同一打开文件立即核对SHA；没有下载、安装、GPU或正式训练。

### 73.2 文件与接口

修改__init__.py、execution.py、adapter.py、model.py、init.py；更新原adapter/model/init测试，新增test_runtime.py、test_p1b_acceptance.py；新增p1b_acceptance.py和NS_P1B_REPORT.md。FeatureSpec、carrier、tokenizer、任务监督和HGT算子均未改。三份已有记录文档只追加。

RUNTIME_MODULES显式列出8个训练模块：__init__.py、feature_spec.py、carrier.py、adapter.py、model.py、init.py、checkpoint_io.py、execution.py。runtime_refs仍含冻结experiment.run._code_refs，NodeSem部分仅取上述文件，缺文件即报错。未来训练模块必须显式加入；text_view/facts/offline等生产者不纳入训练runtime，其实现SHA由模态manifest绑定；该生产者实现工作属于后续Prompt，不在本轮假装完成。

执行版本nodesem-execution-v2。load(path, mode="execute")为默认，执行启动、worker和all要求当前runtime与封存一致；v1一律拒绝执行。mode="verify"不比较当前NodeSem源码，而校验plan/seal/authorization/输入绑定，并检查已有成功fit的started runtime与plan完整字典一致及收据/产物SHA。v1历史字典仍包括当时的recon/验收脚本，不删键适配新清单。verify_one继续检查完整结果、best/last、监督身份、资源和独立指标重算；返回current_code_equality="not_required"。这不是取消8H自身核验：S0复用仍加载8H有效修订runtime_resume_v2并验证历史收据。

新v2成功收据增加独立receipt.seal.json，绑定receipt SHA与plan，避免只改未参与数值计算的收据字段仍被接受；创建失败纳入原失败处理。旧v1收据原样保留。失败/重试/独立进程/GPU锁等规则不改，本轮未调用正式worker。

### 73.3 S1 r5 架构和初值

全模型仅注册一份nodesem_shared.token_bag和一份token_norm。前者为EmbeddingBag(V,64,mean)，后者为affine LayerNorm(64)。各NodeSemAdapter仅保留未注册引用及本类型Linear(64,128)。先校验精确整数ID、词表范围、右侧连续padding和存在位，池化非零ID，再只对非空行做共享LayerNorm。空行保持零向量，即使norm.bias非零也不影响空行，其适配输出仍为Linear.bias。GELU仍由原forward施加。

嵌入按原parameter_seed来源生成N(0,1)，第0行置0；norm.weight=1、norm.bias=0；Linear保持Xavier uniform、bias=0。初始化版本单独升为nodesem-semantic-initialization-v2，不改变8H共同参数复制或随机种子来源。S0保持原Linear(512,128)，不注册nodesem_shared；layers=None/0回退逻辑不变。

真实V=32100、17节点类型：S1 r5共6190692参数，r4为6190564，多出的128为共享LayerNorm；没有为17种类型各加嵌入或归一化。真实零步嵌入非padding权重经验std=0.9995733499526978，第0行非零数0，norm初值核验通过。S1初值重复生成逐位相同、共享参数单次注册及全局RNG不变的测试继续成立。

### 73.4 CPU尺度诊断与用户批准的范围解释

独立p1b_acceptance入口使用新plan/seal，单独封存验收脚本SHA；旧NS-P1的acceptance_revision1保持原样。S0来源为原8H零步初值；S1 r5新建零步初值。r4仅诊断复现：无token_norm，按同参数名/语义种子normal_(0,0.02)，保留原gcs/classify；不注册为正式可选模型。r4实现来源提交792ebeed及源码SHA写在文件头，所有初值保存SHA与tensor digest。

发现文档“完全不读取标签”与冻结模型装配不符：model._node_labels和validate_registration原本就读取图内标签作装配/完整性检查。用户原答：“同意保留冻结装配，诊断统计不使用标签（推荐）”。选择保留冻结模型，不另造诊断模型；尺度、注意力统计及r5门槛不使用标签，也不读取预测评分。diagnostic_scope_approval.json及seal在scale启动前记录。init_scale里的labels_read/metrics_read、probe的score_or_label_access=false仅指诊断计算，不能解释为冻结装配完全未读取标签。这是本轮唯一额外征询的方案边界；审批等待记录progress_pending.json保留，最终状态以completed.json为准。

在reentrancy_node fold0 G3R，每个零步模型一次eval前向，使用第一层hook与原attention_probe._relation/_attention_summary方法；记录各类型h0=gelu(adapt_ws(inp))的均值、总体std、abs p99及第一层LayerNorm前后std；参数摘要前后相同，无optimizer。h0所有类型/元素总体std：S0 673.8922729492188，r4 0.002195640467107296，r5 0.4590340852737427。各类型范围：

| 量 | S0 | r4 | r5 |
|---|---:|---:|---:|
| h0标准差 | 161.273–1981.992 | 0.001617–0.004121 | 0.433297–0.540383 |
| 第一层归一化前std | 43.373–533.391 | 0.034600–0.040775 | 0.122679–0.149280 |
| 第一层归一化后std | 1–1 | 0.995850–0.997006 | 0.999657–0.999774 |

r5所有17类型满足[0.05,5]预定门槛，才进入后续短训练。head最大权重≥0.99按canonical目标节点/head统计：多入邻居30680项，S0为88.8918%，r4/r5均0%；含单邻居291984项，分别98.8328%/89.4926%/89.4926%。单邻居必然权重1，不能拿全体比例直接证明饱和程度。完整逐canonical数据在init_scale.json。

对模板解释保持边界：0.02/√L只是独立token近似，实际重复token、HGT偏置与归一化都影响传播；r4经过第一层后std已接近1。本轮确认初始适配尺度很小，但不证明它无法学习、必然早停或检测不公平；没有r4/r5训练效果比较。r5方案决定在任何S1拟合前固定，不由上述数值或评分选型。

### 73.5 等价、冒烟及历史核验

S0旧/新入口均重做2轮CPU，直接复用原trainer.fit及已批准的scheduler方法身份核验。只改maximum_training_epochs=2，schedule_epochs仍50；构造设备CPU，配置其余字段保留。初值/输入/字典/原节点ID/非特征binding、每轮loss/lr、最终/best/last参数、Adam、scheduler数值及inner/outer/orig-all预测逐位一致。初始tensor SHA c9c0f88acd64377a409c9513d05f89d81bd85b2d21e1f82af7ecfc7f70c5f294，最终9896a96832f33edabbd39ded1213933b7252ebcd81e349d151b9941eaebc9068，与NS-P1对应检查也相同。两轮(train,val)分别(0.7502492666244507,0.721899688243866)、(0.717499315738678,0.6863310933113098)。原/新构造16.693/30.823秒，fit37.330/34.629秒，仅单次诊断计时。

S1 r5原冻结trainer单轮CPU冒烟：maximum_training_epochs=1，其余配置不变。gcs/classify初值逐位等于8H。train loss=0.8548415899276733，inner-val loss=0.8260999917984009，有限。共享bag.weight梯度L1=3.562380075454712，norm.weight/bias为0.41773587465286255/0.4902971088886261；17个Linear的weight/bias也均非零有限，共37个参数张量通过。该折17种类型均有训练节点。best/last在inner_val/outer_test的checkpoint重载全部一致。没有用这些短检查F1报告S1改进。

旧NS-P1 acceptance_revision1以新verify模式完整核验60/60历史S0结果：权重、产物SHA、监督身份、资源与评分核验继续成立，不重新训练历史模型。所有旧产物保持SHA不变。本轮仅3次CPU fit、共5个epoch，无GPU/正式训练，没有追加seed或推进NS-P2。

### 73.6 回归、证据和停止

实际mando命令，CUDA_VISIBLE_DEVICES为空、禁写pyc、OMP/MKL=2、既有TREE_SITTER_LIB_DIR：
- python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests：198通过，4警告，8.41秒。
- python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests：2653通过，9警告，165.42秒。
- python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py：223通过，29警告，5.48秒。
唯一总计3074通过、0失败、0跳过；警告为既有DGL/distutils、NetworkX gpickle弃用。初次新增空行测试把批量Linear与单向量Linear做逐位比较，因运算形状的舍入差异失败（195通过/1失败）；修复测试为同一批量形状，仍严格torch.equal且空行精确等于bias，不放宽容差、不改变生产算法，保留unit_failure_001.json。

已执行python -B -m scripts.node_sem.p1b_acceptance prepare、archive、scale、s0、smoke；每阶段有独立started，已有阶段拒绝覆盖/自动重试。prepare与archive先执行；scale在标签边界获批后启动，随后S0和S1依次通过。只读复验命令：python -B -m scripts.node_sem.execution verify --plan scripts/node_sem/artifacts/ns_p1_equivalence/acceptance_revision1/batch/plan.json。

新文本证据及代码本地提交，初值/NPZ/短检查checkpoint保留本地WSL，不自动push。最终实验按用户计划使用显存充足服务器，当前RTX3050 4GiB只是本机开发限制；未部署或实测服务器。M1/M2生产者、融合、LLM、GPU和正式效果评估留后续；尤其生产者泄漏扰动验收不能被本轮载体复制测试替代。


## 74. 2026-11-01 NodeSem NS-P2：M1 文本、离线编码与验收（NS-P2b 校正，修改 AI：Codex）

### 74.1 校正范围与来源

2026-11-02 按 NS-P2b 原位替换本节字面问号损坏内容。完整原字节及 SHA、原文件起止位置见 artifacts/ns_p2b/corrupted_docs/index.json；此前追加的第 75 节保持不变。本节是依据实际 JSON/CSV/manifest 和实现重述，不是从问号恢复原句。

### 74.2 实施内容和接入边界

新增 text_view.py、p2_acceptance.py、offline/asset_registry.py、offline/encode.py、offline/assets.json/seal、依赖锁和 README、configs/S2.json，以及 test_text_view.py、test_p2_acceptance.py、offline_checks.py；修改 carrier._aligned 与对应配置测试。模型权重与 NPZ 保留本地，不纳入 Git。

文本使用冻结 ProjectionView/Projector/node_code_view 的兼容 AST 身份截取。if/while 为条件、for 为头部；函数/构造器/modifier 为签名，合约/库/接口为头部，语句和 struct 为对应完整片段。end 节点使用占位符，env_source 使用环境键。空白规范化；锚点损坏直接拒绝，不猜行号。原/匿名两视图切片模式一致，逆改名后原文相同。

carrier._aligned 允许以 F3 为全集的 manifest 供 F0/F3 共用：F0 只省略经身份核验的辅助行，其余严格按原图顺序。原 TOKEN_IDS/S0/S1 保持。CODE manifest 含 dtype/shape、row_key、file、source/code/vector SHA、presence、F0/F3 图指纹、生产者和资产引用；产物与源码摘要不符则拒绝。S2 只注册 CODE/256/concat，真正 concat 训练仍留 NS-P4。

离线编码使用冻结 CodeT5、eval/inference_mode、GPU fp16、输出 float32、max_length=128、batch_size=32，模型自身输出归一化的 256 维向量；按模型摘要＋长度＋pooling＋文本去重，再按长度排序分批。GPU 使用既有 .training.lock，不与训练并行。没有修改 DFG/HGT/tokenizer、图、标签、折或训练计算。

### 74.3 用户决定、环境安装和清理

用户明确批准 Codex 创建独立 nodesem 并安装依赖，覆盖模板原先要求用户自行准备环境的限制；模型下载也已授权。实际 Python 3.10.21，torch 2.6.0+cu118，CUDA runtime 11.8，transformers 4.46.3，sentence-transformers 3.3.1。来源为本地官方快照及逐文件 SHA 校验，安装/下载记录在 artifacts/ns_p2/environment/，大文件位于 E 盘承载的 WSL；mando 不改。

安装初期 pip 看到了 Python 3.10 user-site，移除了 filelock 3.32.6, tqdm 4.70.1, typing_extensions 4.16.0；已按原版本与校验 wheel 恢复。后续统一 python -s/PYTHONNOUSERSITE=1；nodesem 激活禁用 user-site，encoder 拒绝在 user-site 启用时运行。此副作用不得写成“从未触及用户环境”，详细见 installation_scope.json 与 restore_user_site2.log。WSL 网络不稳定时经既有 Windows 代理获取下载文件，截断或摘要错误不能算完成。

清理记录仅删除 8 个自己产生的重复安装/临时文件，共 161907029 字节；模型/特征删除数为 0。没有删除用户其他资料。

| model | revision |
| --- | --- |
| BAAI/bge-small-en-v1.5 | 5c38ec7c405ec4b44b94cc5a9bb96e735b38267a |
| Salesforce/codet5p-110m-embedding | d9f3a534af4252f04b10cd9f78e05037542d10f6 |
| microsoft/unixcoder-base | 5604afdc964f6c53782a6813140ade5216b99006 |

加载 local_files_only=True，CodeT5 自定义代码文件也核验 SHA，权重使用 weights_only=True。只有 CodeT5 完成全量编码，UniXcoder 的 masked mean 有单测但未做全量对照，BGE 留到后续教师阶段。

### 74.4 文本与特征

| task | F0 | env | F3 | header | full | signature | condition | placeholder | fallback |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reentrancy_node | 12036 | 187 | 12223 | 214 | 7614 | 2247 | 1089 | 1059 | 0 |
| access_control_node | 7710 | 182 | 7892 | 177 | 5074 | 2182 | 244 | 215 | 0 |
| reentrancy_contract | 18312 | 298 | 18610 | 543 | 11587 | 3981 | 1267 | 1232 | 0 |
| access_control_contract | 13432 | 261 | 13693 | 474 | 8730 | 3723 | 403 | 363 | 0 |

表中 full 包含环境节点。单视图 52418 行，两视图共 104836 行。F0/F3 的 9 个规定原属性及全部原节点属性一致，全部原基础边保留。4 任务×2 视图×3 项生产者扰动共 24 项：禁止属性和 DOT 前缀不影响输出，损坏锚点被拒绝；8 组均为 0 截取回退。文件名/行号只用于对齐元数据，不拼进特征文本。

| task | view | rows | unique | dedup % | truncated | seconds | peak MiB | bitwise | max error |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reentrancy_node | original | 12223 | 2846 | 76.716 | 4 | 23.938 | 419.496 | True | 0.0 |
| reentrancy_node | anonymous | 12223 | 7223 | 40.906 | 3 | 28.778 | 392.980 | True | 0.0 |
| access_control_node | original | 7892 | 2567 | 67.473 | 4 | 16.761 | 380.050 | True | 0.0 |
| access_control_node | anonymous | 7892 | 5115 | 35.188 | 3 | 23.355 | 408.177 | True | 0.0 |
| reentrancy_contract | original | 18610 | 5636 | 69.715 | 4 | 28.952 | 418.792 | True | 0.0 |
| reentrancy_contract | anonymous | 18610 | 12014 | 35.443 | 3 | 40.036 | 372.825 | True | 0.0 |
| access_control_contract | original | 13693 | 4762 | 65.223 | 4 | 23.729 | 404.237 | True | 0.0 |
| access_control_contract | anonymous | 13693 | 9484 | 30.738 | 3 | 33.388 | 367.049 | True | 0.0 |

8 组均进行了两次独立完整编码，repeat_bitwise=true，最大误差为 0；没有优化器更新。原名视图每任务 4/4/4/4 行超过 max_length，匿名每任务 3/3/3/3 行；截断属于已记录输入限制。总墙钟 218.936 秒，包含编码流程，不是纯 kernel 时间；PyTorch peak allocated 为 367.049–419.496 MiB，仅对应离线编码，不等同于 HGT 显存。

### 74.5 测试、命令与未实现范围

| suite | passed | failed | skipped | warnings | seconds |
| --- | --- | --- | --- | --- | --- |
| node_sem | 216 | 0 | 0 | 4 | 6.610 |
| dfg_v2 | 2653 | 0 | 0 | 9 | 167.190 |
| legacy | 223 | 0 | 0 | 29 | 3.580 |
| offline | 18 | 0 | 0 | 0 | 1.900 |

NS-P2 原载体验收为 8 个模态加载、16 个 F0/F3 选择对齐通过；8H execution.load 与 _code_refs 对批准的 runtime_resume_v2 运行版本一致。原测试命令、时间、警告和日志引用见 artifacts/ns_p2/validation.json；这些是历史结果。本轮新的测试和只读复验另记 NS-P2B 报告，不修改旧 JSON。

完整命令见 scripts/node_sem/offline/README.md；主要入口为 mando 的 python -B -m scripts.node_sem.p2_acceptance texts/verify，以及 nodesem 的 python -s -B scripts/node_sem/offline/encode.py --texts <path> --model codet5p-110m-embedding --max-length 128 --pooling model_default --batch-size 32 --device cuda --out <new-dir>。旧目录排他保存，不能直接覆盖重跑。

未运行 HGT 训练，无 F1 或收益结论；M2、concat、LLM 和蒸馏未实现。代码节点文本是按既有 AST 与 8G 文件级拼写双射产生，不能声称完成 Solidity 语义绑定/编译验证，或跨文件编号不变性。

最终实验按用户计划在显存充足服务器执行；当前 RTX3050 4 GiB 仅为本地开发限制，服务器尚未部署实测。复现命令见 offline/README.md；所有旧输入只读，新跑必须使用新目录，修改生产者后必须新生成特征，不能更改旧 manifest 来绕过校验。


## 75. 2026-11-02 NS-P2 文档字节损坏核验、可读重述与匿名编号检查（修改 AI：Codex）

### 75.1 范围、证据和根因

用户要求核查截图中“NS-P2 中文变成问号、JSON 完整、同原语句可能对应不同匿名文本”的说法。检查基线为 node-sem@f049d18e83cded0d1b3a555cf37d936b4ca5d978，开始时已跟踪文件无修改。本轮不是新 Prompt 实现，不变更方案、匿名规则、特征、HGT、图、标签、划分、初值或既有封存记录。

严格 UTF-8 解码成功，但 NS_P2_REPORT.md 只有 0 个中文字符、2,058 个 U+003F 问号。PROGRESS/HANDOVER 的 NS-P2 新增段落及本文件第 74 节同样损坏，均与 Git blob 一致；offline/README.md 的单个章节符号也变为问号。其他已提交源码没有发现连续问号破坏。字节一致不等于原意完整，前次 final_review 未覆盖这一点。

当前 PowerShell $OutputEncoding.WebName 为 us-ascii。将 [char]0x4e2d 与 [char]0x6587 组成的字符串经 WSL od 读取，结果为 3f 3f 0d 0a（问号＋换行），复现非 ASCII 中文的丢失机制；没有写探针文件。不能从问号逆推出原句，因此本次按源码和已封存 JSON/CSV 重新陈述，而非声称恢复了原文。

### 75.2 修订策略和实际文件

- NS_P2_REPORT.md：改为可读中文，逐项注明实现范围、用户批准、环境副作用、数字、匿名编号边界和历史测试口径。
- offline/README.md：仅把损坏的“PROMPTS ?5.4”改成“PROMPTS section 5.4”。
- HANDOVER.md、PROGRESS.md、本训练变化文档：严格保留当前完整前缀，仅追加更正；旧损坏记录不删除，读者应以更正节和修订报告为准。
- 新增 artifacts/ns_p2_review_20261102/audit.json 和 correction_validation.json，保留损坏文档 SHA、字节探针、封存检查与本次写入检查结果。
- 不修改 PROMPTS.md，不改任何 .py、text.jsonl、原 manifest/seal、NPZ、checkpoint 或旧验收 JSON。原损坏报告可从 f049d18e 的 Git 历史取回。

本次文件写入经 JSON Unicode 转义成为纯 ASCII 载荷，在 WSL json.loads 后使用 UTF-8 明确编码。回读检查中文数量、U+FFFD 和连续问号，并逐字检查三份文档旧前缀。本轮只修文档，未另造特征版本；代码 SHA 与原生产者 manifest 保持相同。

### 75.3 NS-P2 实施内容的可读重述（替代第 74 节损坏文字）

NS-P2 依据 r6 共享上下文与第 5.4 节，在既有 8G/8H 输入上实现节点文本 M1。text_view.py 复用 ProjectionView/Projector/node_code_view，以兼容 AST 身份截取；if/while 使用条件，for 使用头部，function/constructor/modifier 使用签名，contract/library/interface 使用头部，普通语句和 struct 使用完整片段；end_if/end_loop 使用占位符，env_source 使用固定环境键。连续空白规范化，cut_mode 明确记录。锚点损坏是身份错误，拒绝输入；实际 8 组无截取回退。

匿名 identifier 仅允许冻结文件双射中的名称或保留名。两视图切片一致，逆向改名后文本逐字相同；源码、文件名和行身份单独存为对齐元数据，不放进编码文本。carrier._aligned 的改动仅允许 F3 manifest 为 F0 的受控超集，省略的必须是辅助行。9 个规定原节点属性以及全部原属性、原基础边均核验保持。

offline/asset_registry.py 封存三个本地模型资产；offline/encode.py 以 local_files_only=True 加载，核验全部模型与自定义实现 SHA。CodeT5 eval/inference_mode、requires_grad=False、GPU fp16，使用自身 256 维投影/归一化输出，保存 float32。max_length=128、batch_size=32；按模型摘要＋长度＋pooling＋文本去重，再按长度排序分批。每组做两个完整前向遍历，无优化器。GPU 使用原 .training.lock，与训练互斥。

S2.json 仅登记 CODE/256/concat，当前验收只加载模态；concat 真正接入仍属于 NS-P4。本轮和原 NS-P2 均无 HGT fit/F1。

### 75.4 用户选择、安装与清理记录

原要求用户创建 nodesem，用户在会话中明确批准 Codex 新建并安装依赖；模型下载亦已获批。因此使用独立 Python 3.10.21、torch 2.6.0+cu118、transformers 4.46.3、sentence-transformers 3.3.1、NumPy 1.26.4，mando 保持原状态。下载过程有网络截断与代理问题，记录以文件 SHA 校验为准；错误/截断内容未当作模型资产使用。

初始 pip 读取了用户 Python 3.10 user-site，移除 filelock 3.32.6、tqdm 4.70.1、typing_extensions 4.16.0；随后按官方校验 wheel 恢复相同版本。后续安装使用 python -s，nodesem 激活设置 PYTHONNOUSERSITE=1，encoder 对启用 user-site 直接拒绝。installation_scope.json 与 restore_user_site2.log 保存了范围和恢复记录。这是已经发生并处理的安装副作用，不隐去、不声称从未触及用户环境。

三个 revision 分别为 CodeT5 d9f3a534af4252f04b10cd9f78e05037542d10f6、UniXcoder 5604afdc964f6c53782a6813140ade5216b99006、BGE 5c38ec7c405ec4b44b94cc5a9bb96e735b38267a。只有 CodeT5 运行本轮全量编码；UniXcoder 备选路径有单测，BGE 留后续。权重/NPZ 保存在本地，非 Git 跟踪内容。原清理仅涉及自己产生的 8 个重复安装/临时文件共 161,907,029 字节，不清理用户其他数据；本次没有新的删除操作。

### 75.5 结果数字和测试口径

F0/F3 行数：重入节点 12036/12223，访问控制节点 7710/7892，重入合约 18312/18610，访问控制合约 13432/13693；单视图合计 52418、双视图 104836。截取分布按 header/full/signature/condition/placeholder 为：214/7614/2247/1089/1059；177/5074/2182/244/215；543/11587/3981/1267/1232；474/8730/3723/403/363，全部无 fallback。

原名去重后数量依上述任务顺序为 2846/2567/5636/4762，匿名为 7223/5115/12014/9484。对应原名重复比例 76.716/67.473/69.715/65.223%，匿名 40.906/35.188/35.443/30.738%；每任务原名截断 4 行、匿名截断 3 行。8 组两遍编码全部逐位相同、最大误差 0；墙钟合计 218.937 秒，peak allocated 367.049–419.496 MiB，只针对离线编码。

历史测试命令及结果：
- mando，CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests：216 通过，4 警告。
- mando，同前缀 scripts/DFG/dfg_v2/tests：2653 通过，9 警告。
- mando，同前缀 scripts/DFG/tests tests/test_graph_utils.py：223 通过，29 警告。
- nodesem，PYTHONNOUSERSITE=1 python -s -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests/offline_checks.py：18 通过，无警告。
总计 3110 通过、0 失败/跳过、42 警告，以上数字来自原 validation.json，不是本轮重跑。旧第 74 节若有无法辨认或冲突数字，以 JSON 和本更正为准。

原验收包含 24 项生产者扰动、8 模态加载/16 次 F0/F3 行对齐、冻结 8H execution.load 和 _code_refs 运行版本核验。本次另外核查 75 个已提交 JSON/JSONL 文件（104903 个 JSON 文档/行记录），0 解析错误；33 个文本/向量/naming 相关引用 SHA 一致。104836 行 manifest 与 JSONL 相同，逐行 text SHA 和原名/匿名身份相同；8 个 NPZ 文件 SHA 与 seal 引用一致。未重新编码或跑训练，不重新执行无关全套回归。

### 75.6 匿名编号疑问的独立核查

spelling_names.anonymize 基于整个 source SHA 派生固定种子，将当前文件的非保留拼写映射到置换后的 v 数字编号。因此跨文件相同语句不保证同匿名文本；这不是 NS-P2 随机重新编号，也不是 declaration-level 全类型绑定。

按“节点类型＋原文本”聚类（排除 env_source），四任务的重复文本组为 989/814/1498/1234，其中对应多种匿名文本的组为 735/561/1155/893，涉及行数 8052/4922/11247/8069。同一 source SHA、节点类型、原文本对应多个匿名文本的冲突全部为 0。按 source SHA＋row_key 统计跨任务重复节点身份 19746 组，原名/匿名结果冲突为 0。

例：访问控制节点的 receiver.transfer(amount); 出现 258 次、40 种匿名文本。buggy_19 为 v23.transfer(v1);，buggy_31 为 v44.transfer(v21);。文件名仅用于审计身份，不进入特征。该规则减少显式漏洞名称线索，保留文件内拼写一致性；但不保证跨文件 alpha-renaming 不变性，也不能假设预训练编码器对 v 编号完全不敏感。

这是需要披露的研究限制，当前证据不足以定量判断效果方向。若以后采用不同规范化方式，须先征求用户意见，建立新视图/特征版本并进行对应核验；本轮不擅自替换冻结 8G 或重算已封存产物。

### 75.7 停止位置

修正文档与新增复核证据后停止。本轮没有训练、推送、删除历史结果或启动下一 Prompt。最终实验按用户安排在显存充足服务器执行，本机 RTX3050 4GiB 只是开发资源限制；未部署或实测服务器。文档修订不会将 NS-P2 未实现的 M2、concat、LLM 或蒸馏描述为完成。


## 76. 2026-11-02 NS-P2b：损坏文档原位校正与编号影响诊断（修改 AI：Codex）

### 76.1 版本、授权和范围

执行前保留上一轮五个文档改动与 ns_p2_review_20261102 证据，git pull --ff-only origin node-sem 返回 Already up to date，当前 e5aab8d2/PROMPTS r7。新批次 artifacts/ns_p2b 排他创建。started.json 保存起始 tracked 文件摘要和两项用户批准，preexisting_document_edits.patch 保存既有可读更正。

本轮不修改 NS-P2 的 text_view、encoder、carrier、匿名化、特征、环境或旧 seal，也不改 DFG/HGT/tokenizer/标签/划分/训练；不用 GPU，不训练。新增 doc_check.py（不入训练 runtime）和必要测试；只读分析脚本放在新批产物中供复核。

### 76.2 原因、保护与两项已批准调整

已确认 f049d18e 中报告为 2,058 个字面 U+003F 问号、0 个中文字符；三份历史记录的 NS-P2 节也损坏。写入通道为 Windows PowerShell 字符串脚本经 stdin 到 WSL Python，调用形态是 `$s=@'…Python script…'@; $s | wsl.exe -d Ubuntu-22.04 -- python3 -`。项目未保存当时完整脚本文本，因此不能逐字复原原始命令。当前 $OutputEncoding=us-ascii；把 U+4E2D/U+6587 组成字符串经同一路径传给 od，得到 3f3f0d0a，复现了替换机制。此前核验只检查本地/Git 字节一致，没有检查中文可读性，这是 Codex 的验收遗漏。

本轮只用 ASCII 的 JSON Unicode 转义或 Base64 载荷通过该通道，在 Python 里解码并以 UTF-8 写文件。所有修订中文必须再经 doc_check --expect-cjk，不能以可解码或哈希一致代替内容检查。

用户已批准两项最小调整并予以记录：(1) 实际损坏节后已有上一轮可读更正，归档后只替换损坏节，前缀与后缀均逐字保留；(2) “标题原本应有中文”不能由纯英文内容推断，用 --expect-cjk 显式声明，本轮四份中文文档强制启用。没有改变匿名化、模型或特征设计。

doc_check 的完整 UTF-8 检查不能被 since_bytes 绕过；since_bytes 只限制问号/替换符/中文检查范围，并拒绝负数、越界、bool、非整数或切断多字节字符。默认允许英文，中文内容显式 --expect-cjk，不依赖标题猜测。新增 21 项定向测试覆盖正常中文、字面问号、非法 UTF-8、旧段不参与新增检查、命令行失败码、Windows 路径冒号和训练 runtime 排除。

先归档 f049d18e 四处原字节、源文件偏移和摘要，再只替换指定节。新报告依据原 JSON/CSV/manifest 生成四任务 cut_mode 表与八组编码表；three historical sections (prefix/suffix checks) 以前/以后字节都断言不变。旧的第 75 节更正照旧保留。本节追加在其后。NS-P2 历史测试 3110 含 offline 18，与本轮三套回归口径不同。

### 76.3 编号相似度口径与结果

按节点类型＋原名文本分组，要求出现在两个以上文件中；排除 env_source 与 END 占位文本。分裂组内对每个唯一匿名文本选一份已封存向量，计算全部无序两两 cosine；不同匿名文本的频次不会重复加权。总体统计按 pair 加权，另保存等权组均值。原名对照检查同原文向量逐位相同，cosine 数值误差 <1e-12。

随机对照在同节点类型中选原文不同的两个文本组，再各取匿名变体；每任务固定 RandomState(1)、有放回抽样、每类型对数与组内完全一致。这只是诊断种子，没有新增训练 seed；“原文不同”不等于语义无关，不将其解释为严格负例。

| task | split/shared | pairs | within mean | median | p05 | control mean | median | p05 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reentrancy_node | 735/841 | 75457 | 0.903835 | 0.912406 | 0.804697 | 0.601283 | 0.594306 | 0.381917 |
| access_control_node | 561/669 | 36939 | 0.922279 | 0.927494 | 0.848926 | 0.624942 | 0.635369 | 0.388834 |
| reentrancy_contract | 1155/1269 | 99042 | 0.902175 | 0.912087 | 0.799734 | 0.615706 | 0.612720 | 0.386796 |
| access_control_contract | 893/1005 | 60230 | 0.912641 | 0.921694 | 0.813855 | 0.637461 | 0.643771 | 0.405901 |

不同文件的 vN 编号使向量不再相同，但同原句变体的平均相似度仍高于同类型不同原文对照。结果量化了编号敏感性，没有证明检测 F1 会提升或下降，也不构成改变 r7 冻结编号决定的依据。原名上限全部通过：同一原文的向量逐位相同，cosine 为 1（容许浮点舍入）。不把大量语句对当作独立实验做显著性宣称。

使用原节点文本和原/匿名 CODE NPZ；按 row_key/file/source SHA/type/cut_mode 对齐。载体 load_modality 全量验证源文件、生产者、模型资产、逐行向量 SHA，再取得已封存向量。每组不同匿名文本仅取一份向量，重复文本的向量要求逐位相同；原名视图各组也逐位相同。float64 归一化后计算 cosine，数值裁剪到 [-1,1]，原名误差 <1e-12。

随机对照与组内按节点类型逐项匹配对数：先均匀取两个不同原文组，再在各组内均匀取匿名变体，允许有放回；每任务固定 numpy RandomState(1)，类型和文本有确定排序，保存抽样行对摘要。该 seed 是只读诊断种子，不是新增训练 seed。报告 pair-weighted 汇总，同时保留 equal-group mean 与每组/每类型细项，防止把重复模板行数当作独立实验证据。不计算夸大的显著性检验。

统计口径补充：原模板的跨文件共享语句数不包括 END_IF/END_LOOP 两个占位文本。若把它们计入，四任务都会多 2 组；本轮明确排除 placeholder 和 env_source 后复算，与 841/669/1269/1005 和分裂 735/561/1155/893 完全一致。

### 76.4 剩余名称的 AST 诊断

对冻结完整匿名源码 AST 按原切片身份统计，四任务均为 0 个非 vN 且不在保留表中的代码名称，re_ent/txorigin 原文标记匹配均为 0。字符串字面量中的普通词单列，它们不是变量名，不隐去也不误计为匿名化失败。

文档列举的 data、number、min、max、sig、interfaceId、encodePacked 在实际 grammar 中确实出现为 identifier，且 reserved(name)=true；它们未改名的原因是保留表，而非“不是 identifier”。例如 data 在 parameter、call_argument、member_expression 等上下文保留，说明保留规则是拼写级而非只保留内建绑定。此为冻结 8G 的范围限制，本轮只记录，不修改；不同任务具体次数与 grammar_type/parent_type 见 residual_names.json。

| task | checked statements | nonreserved code occurrences | marker matches | reserved identifier type groups |
| --- | --- | --- | --- | --- |
| reentrancy_node | 10977 | 0 | 0 | 78 |
| access_control_node | 7495 | 0 | 0 | 80 |
| reentrancy_contract | 17080 | 0 | 0 | 91 |
| access_control_contract | 13069 | 0 | 0 | 92 |

对完整匿名源码的 compat AST 按冻结 Projector/node_code_view 的身份投影，调用既有 cut_span 取得原切片边界并断言与封存 text 完全一致。没有把不完整函数签名单独 parse 后的错误树当作语法证据。树叶词按 grammar_type/parent_type 计数；vN、保留词、字符串词汇和数字字面量分开，报告保留词的出现次数和语法上下文。冻结映射器会读结构性 DOT 锚点，但统计不使用漏洞标签或预测结果。

### 76.5 验收、命令和未执行事项

| suite | passed | failed | skipped | warnings | seconds |
| --- | --- | --- | --- | --- | --- |
| node_sem | 237 | 0 | 0 | 4 | 6.313 |
| dfg_v2 | 2653 | 0 | 0 | 9 | 152.547 |
| legacy | 223 | 0 | 0 | 29 | 3.650 |

8 份 CODE manifest 均经 carrier.load_modality 重新通过源文件、实现、资产和逐行向量校验；8H 计划 load 与生效 runtime_resume_v2 相等。未重新编码，不使用 GPU、不读取评分或预测文件。最终完整性检查与 doc_check 日志见 artifacts/ns_p2b/final_validation.json、doc_check.log；原文归档与替换字节边界见 corrupted_docs/index.json、document_rewrite.json。

实际命令（仓库根目录，mando，CUDA_VISIBLE_DEVICES=''、PYTHONDONTWRITEBYTECODE=1、OMP/MKL=2、既有 TREE_SITTER_LIB_DIR）：

```bash
python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests/test_doc_check.py
python -B -m scripts.node_sem.artifacts.ns_p2b.run_diagnostics numbering
python -B -m scripts.node_sem.artifacts.ns_p2b.run_diagnostics residual
python -B -m scripts.node_sem.artifacts.ns_p2b.run_diagnostics legacy
python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
python -B -m scripts.node_sem.doc_check --expect-cjk scripts/node_sem/NS_P2_REPORT.md scripts/node_sem/NS_P2B_REPORT.md scripts/node_sem/PROGRESS.md HANDOVER.md docs/training_changes_2026-10-07.md
```

诊断输出使用排他创建；复验需新建输出批次或只读检查现有 JSON，不能直接覆盖本批结果。

所有新增/修订中文文档与追加段落通过 doc_check --expect-cjk，英文 README 通过通用检查；corrupted_docs 和 preexisting patch 是刻意保留的原始损坏证据，不将其冒充新撰写中文。最终记录逐个保留旧输入 SHA，旧计划/产物不覆盖。通过后本地提交 NS-P2b，不 push、不推进 NS-P3。

本轮没有重新生成向量、运行 CodeT5 前向、加载训练权重或执行任何 HGT fit。最终实验按用户安排使用显存充足服务器，当前本机 4 GiB 仅是开发限制，未部署或实测服务器。


提交前补充：通用 `git diff --cached --check` 对原始 `preexisting_document_edits.patch` 的空白上下文行报尾空格。这是原始 diff 语法的一部分；为保留归档字节，仅该历史归档免于尾空格格式检查，其 SHA 与暂存字节仍严格核验。其余新增代码、可读文档和 JSON 的暂存格式检查通过。原失败与限定复核记录保存于 artifacts/ns_p2b/commit_validation.json；未改算法或实验产物。


## 77. 2026-11-02 NodeSem NS-P3a：原名语句事实、声明绑定与投影验收（修改 AI：Codex）

### 77.1 输入、范围与用户口径

输入 node-sem@e62d56e536e0c2d07a43a050a0916aaa0198daa8，PROMPTS.md r9；开始按共享上下文快进同步，已是最新。已读取设计介绍、共享上下文 §5.1 与 NS-P3a。实施只在 scripts/node_sem/，不修改 scripts/DFG、作者代码、模型、tokenizer、标签、图或任何历史训练产物。

用户本轮明确要求不再开展匿名化，后续使用原名。因此新 facts.extract 只接受 original，anonymous 直接拒绝；没有运行文档旧版的双视图比较或匿名名字白名单。旧 8H 仅作为固定原图、原始源码和已封存 L1/L2/L3 语义证据的来源，不读取匿名源码/向量/历史分数。新 EXPERIMENT_POLICY.md 记录该覆盖关系。旧执行器配置没有在本轮改写，后续 NS-P4/P5 必须显式绑定 original 并建立原名 S0，不能直接以匿名 8H 得分作为配对基线。

### 77.2 具体新增文件与接口

- facts_schema.py：StatementFacts、枚举与分组适用性、validate；缺失、未知、不适用分开。状态声明 K、函数 L、合约 M 均有完整性状态。
- facts_ast.py：按 AST 声明/作用域绑定标识符；调用目标、金额、参数、是否真正调用、返回值处理、算术/类型/汇点、数组变化、环境表达式、语法袋、函数上下文。版本归一化依据现有解析结构，未新增 solc 依赖。
- facts_guards.py：词法 guard 规则 1–6、分支极性、提前退出、modifier 解析与继承、同文件唯一内部检查、一层运算结果检查摘要。未知条件不伪装为授权证明。
- facts_cfg.py：优先冻结 legacy CFGBuilder，再既有 V2CFGBuilder/SupportedSourceView；IR 仅用于分析。保留 eventless 和未投影块，不使用模型中的反射 CFG 边算顺序。按完整 AST 身份映射 CFG 事件，计算 reachability/dominance、最近前序调用；无映射保留 unknown，不能猜最近行。
- facts_io.py：从固定 plan/store 取得原始来源，先核对 seal、图 SHA、源码 SHA、layer 标签排除声明。边证据索引/端点/关系/状态变量身份均严格核验。
- facts.py：extract_source、extract、AstBackend/FactBackend、K/L/M 汇总、原始行序与 env 辅助行、统计、facts/audit/manifest/seal 独占写入。产物含 row_key/provenance 供身份校验，绝对位置和文件名不进入特征分组。
- facts_acceptance.py：四任务抽取与另外五类固定源码抽样。类别名仅位于验收编排，语义生成器不按漏洞类别分支。
- facts_verify.py：独立逐行核验 text_v1/original 的实际 manifest/input_text，SHA/行身份/顺序/来源、8H 有效运行版本与开始快照；写 runtime_closure、final_validation 与 verification seal。
- tests/test_facts_{ast,guards,integration,oracle,policy,schema,verify}.py；38 个手写 Solidity fixture、手写 expected.json 与 README；behavior_coverage.md 逐字段说明与七类相关性；EXPERIMENT_POLICY、NS_P3A_REPORT。
- 代码通过 import 复用冻结模块，没有重写 HGT/训练器或新增 DDG 边。

### 77.3 已征求并接受的选择

1. guard 极性：例如 if(sender!=owner && ready)return 不能推断继续执行时 sender==owner。用户同意只记录可证明的相等原子，存在守卫与证明授权分开；正极性拆分 conjunction，负极性按 ! 与比较反转，不能证明的组合不生成授权相等。
2. 一层结构摘要：用户同意同文件、唯一绑定、非递归的内部/库函数运算检查；必须校验运算结果的声明身份进入条件，而非同时存在算术和 require 就认定 checked。重载或无法可靠绑定记未知，不依赖 SafeMath 名字。
3. L1 实际接口：sealed symbol 是身份字符串，并无 Symbol 对象。用户同意按 analysis_path 复建原 SymbolTable/ExtendedSymbolTable，完整 ID 精确查找，输出 name/kind/类型类别；不拆字符串、不重新计算 DDG。真实数据 24,681 次查找全通过。
4. 金额与返回处理：用户同意无法解析函数返回金额、同句多个调用处理不同则记录 unknown 与原因，不能写成无金额或任取第一个调用。
5. 继承共享声明：用户同意基类声明节点按同文件中确认的声明身份汇总派生授权用途；B/L/M 和语句保留作用域，无关同名 owner 不混淆。首次事实保留，重新生成并验收。

decisions.json 独立保存这些选择。本轮的原名覆盖来自用户直接指令，不是 Codex 擅自换方案。

### 77.4 审查修复与失败边界

独立复核暴露并修复：已确认 using-for 库方法误归外部调用；未知 modifier 误计无保护；缺少唯一状态写投影时 K 汇总误报零写入完整；继承声明的完整性未传播派生投影缺失；遗漏 ++/--/delete 的顺序失效传播；以及 CFG 支持但 L2 storage alias 写入证据缺失仍报告 call_then_write=false 的问题。现在缺失写入证据明确 order unknown，不重新分析别名、不加边。require 内建名称的只读诊断单独不会使完整写入顺序失效。

新增正/反例检查原图指纹，真实语义 CFG 不受 HCG 人工反向边影响；未知 modifier 不等于确定无保护；相同变量拼写不等于相同声明；删唯一写节点和未知 alias 不等于无写入。若 status unknown，布尔 false 不能解读为安全或不存在。保留已确认的部分事实，但不会宣称完整支持。

Oracle 均使用真实 tree-sitter。38 个 fixture 覆盖模板 a–hh 与边界；完整 DFG/顺序依赖由图集成测试验证。现代 {value:} 用现代语法版本 fixture，旧 throw/sha3/suicide/now/.value 归一化有对应测试；没有执行 solc，样例均不声称编译合法性已验证。

statistics 同时给出 nonempty、positive、field_applicable，默认字符串占位不会被当成语义正例；guard unknown 的统计分母为全部行，DFG/order/state 按适用组行数。源代码依赖完整摘要由独立 runtime closure 补充，不改变历史 seal。

### 77.5 验收产物、恢复量与统计

首次 artifacts/facts_v1/original、smoke_probe 及首轮日志保持不变，supersession.json 说明替代原因；最终版本为 artifacts/facts_v1/accepted_attempt2，CURRENT.json 指向该目录，NS-P3b 必须读取该指针而非旧根 original。

| task | 文件 | 原节点+env=行数 | DFG unknown | order unknown | state unknown | L1 精确查找 |
| --- | ---: | --- | --- | --- | --- | ---: |
| reentrancy_contract | 142 | 18312+298=18610 | 1073/10067 | 941/10067 | 6627/10067 | 7445 |
| reentrancy_node | 71 | 12036+187=12223 | 439/6635 | 475/6635 | 4350/6635 | 4200 |
| access_control_contract | 114 | 13432+261=13693 | 1417/7858 | 1254/7858 | 5947/7858 | 7868 |
| access_control_node | 57 | 7710+182=7892 | 534/4664 | 548/4664 | 3774/4664 | 5168 |

全量 52,418 行原名事实，183.048 秒，0 GPU/fit。文件数按任务，不作为跨任务独立样本数。原名 text_v1 对齐、schema、证据索引/SHA、全部来源与图摘要通过。guard unknown 18/18610、12/12223、59/13693、12/7892；授权 K 正例90/35/87/45。state unknown 高来自冻结 L2 绑定/别名限制和函数级保守传播，并不表示确认的全部状态事实为空。访问控制两任务各334个 uninvoked_call_value 不被当成实际外部调用；不据此读取/调整标签。

重新生成与首次版本逐行比对：1183 行变化，仅 state_decl.auth/status、order.status 与 unresolved 原因。1 个授权声明标记、34 个声明完整性、604 个顺序状态改变；真实依赖、名字、节点身份、调用/环境事实不变。逐行证据保存在 revision_comparison.json，没有覆盖首次事实。

另五类各固定10个文件（文件名排序，buggy_与其他各5）：arithmetic 412函数/1475行、denial_of_service406/1568、front_running506/2133、time_manipulation401/1614、unchecked_low_level_calls373/1226；总50文件、2098函数单元、8016行、0异常/解析失败，16.296秒。纯源码模式所有图/DFG/CFG依赖按unknown；未读取图或标签，不冒充这五类完整特征验收。

### 77.6 测试、封存与实际命令

mando，CUDA_VISIBLE_DEVICES=''、PYTHONDONTWRITEBYTECODE=1、OMP_NUM_THREADS=2、MKL_NUM_THREADS=2，沿用 TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64。最终：
- python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests：496通过，4警告。
- python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests：2653通过，9警告。
- python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py：223通过，29警告。
- 合计3372通过、0失败、0跳过；42条既有依赖弃用警告。原库未升级。

抽取：python -B -m scripts.node_sem.facts_acceptance tasks --out scripts/node_sem/artifacts/facts_v1/accepted_attempt2；冒烟同入口 mode=smoke；核验 python -B -m scripts.node_sem.facts_verify --out 同目录。上述目录已封存，不应再次向其写入；复现用新目录。完整参数/时间与日志在 final_tests.json、tasks_execution、smoke_execution、verify_execution。

8H execution.load 与 runtime_resume_v2 一致；开始快照23168已跟踪文件中，22813冻结文件字节未变。独立核验不反序列化图/checkpoint、不解析标签/评分；生产者的冻结 Projector 可读取结构label做身份对齐，特征不消费label文本，按已批准的扰动/完整性分开验收。新 runtime closure 独立绑定完整依赖与四份manifest；不改旧计划来通过验证。

文档写入仍使用纯 ASCII JSON转义经管道、Python UTF-8；新增及追加区间必须 doc_check --expect-cjk，保留三份历史文档前缀字节并记录SHA/偏移。

### 77.7 剩余范围与停止

未做 NS-P3b 的 M2/CTX、M3a/STATIC、向量编码、模型融合、LLM、蒸馏、HGT训练或F1比较；未下载/安装新模型或solc。不能把通用事实接口通过等同于完整Solidity语义系统或模型效果提升。

最终实验按用户安排使用显存充足服务器，本机RTX3050 4GiB只是开发限制；服务器尚未部署实测。本轮CPU，产物在WSL，未新增C盘大型运行日志。完成本地NS-P3a提交后停止，不自动推送、不推进下一阶段。

## 78. 2026-11-02 NodeSem NS-P3a2：精确未知、完整汇总与析取守卫（修改 AI：Codex）

### 78.1 输入、范围与定位

node-sem@a2792968，PROMPTS r10，前置实现bed6223f。按用户明确指示沿用EXPERIMENT_POLICY original；模板中早期匿名主视图段落不能覆盖该指示。本轮不调用匿名产物，不重训、不运行GPU、不下载模型、不推进NS-P3b。

根因：原_bind_layers将所有L2 unresolved/fallback扩散给函数全部state语句；state_name_missing既包含真实无法绑定值，也包含require/assert/keccak256/now。原_summaries只看图上节点，缺失emit/revert可污染整个函数/合约完整性。旧“所有析取均不计入有效相等”规则还漏掉常见的发送者允许集合。

### 78.2 用户决定与具体实施

1. 同意unknown_fields方案：旧K/L/M只有整组status；新字段列明真正未知位，status保留概览，其他事实继续可用，后续向量编码必须按字段处理。schema版本为nodesem-statement-facts-v1.1，strict validator拒绝非法字段/重复字段/supported带未知字段。
2. 同意允许差异增加order.status及诊断：正文要求修改写不确定和顺序传播，但比较清单未列。变量/形状/读写数量严格相同，auth允许随新守卫回填。旧每行state_*诊断计数仍逐项相同，不能把统计改善伪装成删除诊断。
3. 同意NodeSem内部受限布尔适配：实测grammar把第二个msg.sender的member后缀挂到前一个二元表达式，直接加OR分支无法通过ii/jj。新facts_boolean依据原AST token、括号与布尔优先级复原分组，再使用原声明身份。没有修改原语法/源码/图；混合非发送者项、非相等或无法证明者不认定。负极性处理De Morgan，守卫记录新增disjunctive。
4. 原名口径延续既有批准；仅fixture用确定性nN双射，原拼写逆映射只供I组大小写差异位。变量名字载体也通过逆映射还原比较，provenance源码SHA单列变化，不把来源摘要等同语义事实。

### 78.3 实现文件与算法

新增facts_state.py按AST角色/位置分类，区分裸callee与成员接收者值，处理类型/全局/别名/assembly；位置缺失只读调用冻结StateBinder与StateAccessExtractor，不可恢复时保守未知。语句只消费自己regions中的问题；未知写对拥有函数的C顺序和相关汇总掩码生效。原行diagnostic广播数作为历史诊断保留，不再直接决定状态。

新增facts_summary.py。K通过全部封存L2证据按声明/函数身份去重，未投影写仍有计数并明确掩码；未受保护写必须有已知守卫状态。L与M使用完整函数/合约AST，包括缺失图节点的emit、fallback。没有call/write组合时顺序false可由结构确立；有组合而CFG/写覆盖不足时只将顺序字段未知。没有把后续读写改造成新的数据流边。

新增facts_revision_audit.py逐行身份/顺序比较；K shape/public/constant/initializer、M kind、原调用/env/arith/syntax/DFG和读写var/shape/population严格不变。新增facts_boolean.py如上。修改facts.py接入支持分类与summary，facts_guards.py接入有效OR，facts_ast.py仅增加测试用原名字映射，facts_schema.py增加字段与验证。旧DFG、HGT与所有训练入口未改。

新增test_facts_precision/test_facts_names和6个手写Oracle；expected.json先写期望后实现。旧测试对缺失投影写的K计数zero改为one，另加强unknown_fields断言；guard fixture补新schema字段，未削弱其他核心断言。初始3个旧预期/fixture失败以及2个新测试导入错误均记录，修复后全部通过。

### 78.4 结果与逐行对照

| 任务/图行数 | state未知：旧→新/分母 | K未知：旧→新/分母 | L未知：旧→新/分母 | M未知：旧→新/分母 |
| --- | --- | --- | --- | --- |
| 重入合约/18610 | 6627 -> 78 / 10067 | 2299 -> 410 / 2369 | 2951 -> 68 / 3981 | 503 -> 13 / 543 |
| 重入节点/12223 | 4350 -> 32 / 6635 | 1767 -> 299 / 1788 | 1764 -> 29 / 2247 | 204 -> 8 / 214 |
| 访问控制合约/13693 | 5947 -> 75 / 7858 | 851 -> 139 / 922 | 2981 -> 65 / 3723 | 437 -> 15 / 474 |
| 访问控制节点/7892 | 3774 -> 29 / 4664 | 401 -> 86 / 403 | 1857 -> 26 / 2182 | 172 -> 8 / 177 |


变化行43216/52418包含schema新增字段，不能视为43216处语义修复。非允许差异0；DFG未知数及guard未知数不变，原state_*逐行诊断计数不变。析取记录14/14/23/16、新授权K节点2/2/4/4（顺序同上）；记录可在多个目标节点复现，跨任务存在源码重叠，不当作独立条件/样本相加。

K/L/M具体计数、unknown_fields分布、未解问题原因、旧新字段值与row_key见accepted_attempt3/{revision_comparison,precision_summary}.json。未知状态恢复并不等于检测收益；本轮没有F1。重入reentrancy_bonus.sol的8行前后证据单列，含源码SHA。

五类固定冒烟：arithmetic412函数/1475行、denial_of_service406/1568、front_running506/2133、time_manipulation401/1614、unchecked_low_level_calls373/1226；50文件、2098函数、8016行，0异常/解析失败。无图模式DFG/CFG支持依然未知，不宣称完成五类实验。

### 78.5 测试、旧结果保护与命令

最终node_sem587通过/4警告，dfg_v22653通过/9警告，legacy223通过/29警告；合计3463通过、0失败、0跳过、42既有警告。44个Oracle的AST双射与6个图证据双射通过。夹具未编译，不把tree-sitter通过当成solc通过。

CPU/mando命令与环境同§77.6。pytest三组命令不变；运行facts_acceptance tasks/smoke --out scripts/node_sem/artifacts/facts_v1/accepted_attempt3，随后facts_revision_audit --old .../accepted_attempt2 --new .../accepted_attempt3 --out .../accepted_attempt3/revision_comparison.json及facts_verify --out .../accepted_attempt3。完整命令、耗时、返回码、日志在artifacts/ns_p3a2。抽取201.235秒、smoke17.813秒、compare10.450秒、verify39.26秒。

facts_verify校验52418行与原名text_v1身份/顺序/源码SHA、封存图和证据、代码依赖；22813冻结文件字节未变，8H execution.load与生效runtime_resume_v2一致。旧attempt2全36文件额外核对SHA不变。新产物封存后才更新CURRENT，旧attempt2及更早根original仍保留superseded；不修改任何旧seal。新报告NS_P3A2_REPORT，三份记录只追加、保留旧前缀并做doc_check --expect-cjk。

### 78.6 停止与限制

不扩展完整Solidity别名/跨函数/类型系统，unknown_fields不是新模型功能；NS-P3b必须落实字段掩码。保守残留含声明歧义、真实未知值、storage别名、缺失投影、assembly。源代码完整汇总与已有图节点证据覆盖不同，这一差异显式报告。

原名生产政策不变，后续需匹配的original S0基线；匿名8H得分不能直接当本轮配对对照。无模型训练/编码/新seed/七类训练，本地提交NS-P3a2后停止，不自动push。最终实验按用户安排使用显存充足服务器，本机RTX3050 4GiB仅为当前开发限制；服务器尚未部署实测。产物保存在WSL项目目录，未新增C盘大型日志。

## 79. 2026-11-02 NodeSem NS-P3a3：合取守卫与状态汇总精度修正（修改 AI：Codex）

### 79.1 前置、目标与边界

输入为node-sem@9c78d0e8，PROMPTS.md r11已先读取§5.1及NS-P3a3；前置实现e2d7e195。git pull --ff-only origin node-sem核对已最新。只在scripts/node_sem实现和测试；不修改scripts/DFG、作者模型/tokenizer、图节点/边/标签、源码、冻结折/特征/初值/checkpoint/计划/seal，不训练、不使用GPU、不推进NS-P3b。EXPERIMENT_POLICY的original原名口径继续生效，旧匿名产物不作为新输入或配对成绩。

根因有五项：facts_boolean启动条件遗漏正极性&&；旧grammar把throw解析为identifier而非状态语义导致误报；K/L/M对确定true/many仍加unknown；未知标识符、storage alias和assembly的targets过宽；facts_cfg支配树遍历依赖根条目存在。本轮分开修复分析正确性与支持范围，未扩展DFG或模型能力。

### 79.2 用户选择与文档冲突

1. 实证反例：(x==p)&&ready与!(x!=p)原有state_param，(now==deadline)&&ready原有time_state_param。模板“合取只保留发送者相等组合”会删除它们，与“非误解析条件新旧一致”矛盾。向用户说明后批准保留能够证明的原有组合；发送者位仍只由直接发送者比较决定，析取规则不放宽。facts_guards拆出_ast_equalities供原有原子比较类别使用，facts_boolean负责布尔分组，不创建虚假AST身份。

2. 首次真实一致性检查找到buggy_21的数组后缀跨越&&：msg.sender==feeAddress && tokendetails[tokenAddress].status==false。模板仅检查member.object为binary，没有识别object中的array_access.base为binary这一形状。用户批准补充数组base跨逻辑运算的判据；保存原判据每任务1处差异、源码SHA、条件跨度、完整AST和旧新值。最终正确分组条件差异0，不能声称原判据本身原样通过。

3. 适配原子比较时发现refs[msg.sender]==0中的下标环境量不能代表被比较结果是sender。加入禁止例，非直接sender原子只保留非env相等组合，不生成授权声明。第一次候选比较产生的该错误及修复过程保存在boolean_consistency_first.json，最终输出不含该错误。

4. 新schema的unknown iff unknown_fields非空要求与旧默认unknown+[]不兼容。new_facts对未分析K/L/M先掩码全部适用字段，实际summarize替换为精确掩码；不把未分析默认值改成supported。无需改字段集合或重建旧产物，仍为v1.1结构，具体运行版本由实现SHA和attempt绑定。

5. 三条旧测试要求“已有封存确定写入的函数state_write仍unknown”，与新三值规则直接冲突。按本轮要求改成state_write=true且不在掩码；保留auth_write、相关顺序或语句本身未知的断言，未删除测试。纯源码Oracle不能证明K的L2计数/完整性，state_decl.status/unknown_fields与原计数检查一起留给封存图证据测试。

6. uu使用嵌套同名Rec storage别名触发冻结绑定器实际不支持路径；没有通过修改绑定器或伪造无歧义源码来制造未知。全部8个新增Solidity样例明确为parser_only_not_compiled，未执行编译验证。

用户确认详见artifacts/ns_p3a3/decisions.json。其他选择属于满足新接口的不扩大范围实现，并非新增模型方案。

### 79.3 文件、核心逻辑及审计方式

- facts_boolean.py：去外括号后，只要顶层&&/||或前缀!即进入原token布尔分组；分支按极性和De Morgan判断。非相等项不否定合取中的确定sender证据；析取仍需要每个分支限制sender。原子名称和状态声明仍取冻结的声明身份，不按字符串相同跨作用域连边。
- facts_guards.py：保留原有效类别计算；_equalities先选布尔适配，否则旧AST路径。既有D1操作数、规则编号、极性、距离不变。
- facts_state.py：throw加入非状态关键字集合。每个问题记录显式targets；同名标识符只涉及同作用域同名状态声明；未知alias只涉及潜在引用类型。mapping、数组、string、动态bytes及潜在struct保守保留，整数/address/bool/fixed bytes和确认的contract/enum值类型不受此alias污染；未知自定义类型不以“找不到”当作值类型。scoped_states沿同文件继承候选收集声明身份，不选择重载/override；外部未知基类不创造节点。file_fallback/unlocated保留全潜在作用域。assembly按yul_evm_builtin的指定存储操作区分read/write；不含这些操作则无state问题，原CFG未知仍可保留。throw_supported_rows只记已确认恢复的直接语句行。
- facts_summary.py：mark实现存在性true和many饱和计数的三值规则。已知普通函数写使only_constructor_writes已知false；精确unguarded_write_functions/auth_state_count仍在可能增加时未知。相关不确定只影响对应字段。summary_precision是诊断，不进入StatementFacts：记录精确目标下的三值消除字段，以及同一确定事实和三值规则下宽目标与窄目标的掩码差异。
- facts_cfg.py：immediate_dominators后setdefault(entry,entry)，不更换语义CFG、网络库或模型边。测试模拟返回缺根字典，与原结果完全相同；未在NetworkX3.x环境另行安装/实测。
- facts_schema.py：严格校验unknown状态与非空掩码等价。facts.py仅增加summary_precision接入。
- facts_revision_audit.py：增加--revision ns-p3a3，禁止K读写函数数/constructor-only值、L调用字段、M构造字段等未授权变化；旧ns-p3a2默认仍保留。
- 新facts_consistency.py：SHA验证后加载独立旧GuardAnalyzer及旧boolean参考，旧模块内部引用旧依赖；不monkeypatch生产/冻结模块，不用FunctionType重绑定字节码。检查全部Oracle和四任务条件的eq_pairs/sender，报告原/新判据。引用代码和sha.json仅供CPU验收。
- 新test_facts_corrections.py、oo–vv夹具与先写的expected.json；更新test_facts_oracle和precision中上述精确断言。其余框架/模型测试保持原样。

### 79.4 四任务验收与影响范围

| 任务/行数 | state未知：旧→新/分母 | K未知：旧→新/分母 | L未知：旧→新/分母 | M未知：旧→新/分母 |
| --- | --- | --- | --- | --- |
| 重入合约/18610 | 78→68/10067 | 410→105/2369 | 68→52/3981 | 13→13/543 |
| 重入节点/12223 | 32→22/6635 | 299→85/1788 | 29→18/2247 | 8→8/214 |
| 访问控制合约/13693 | 75→43/7858 | 139→33/922 | 65→52/3723 | 15→15/474 |
| 访问控制节点/7892 | 29→21/4664 | 86→15/403 | 26→18/2182 | 8→8/177 |

合计52418行；538/413/278/171个任务内行发生允许变化，合计1400；非允许差异0。调用、env、算术、语法、DFG、读写变量/形状/数量严格不变；原图指纹、标签、样本身份和顺序不变。M整组unknown计数不变不代表字段没有改善：确定auth_state已解除掩码，auth_state_count仍可能未知。

| task | 守卫及授权实际变化行 | throw直接恢复语句 | 三值解除掩码行 | targets收紧解除掩码行 |
| --- | ---: | ---: | ---: | ---: |
| reentrancy_contract | 21 | 10 | 97 | 210 |
| reentrancy_node | 21 | 10 | 85 | 133 |
| access_control_contract | 21 | 32 | 26 | 43 |
| access_control_node | 21 | 8 | 13 | 36 |

上述影响不互斥：守卫列为旧新事实变化；throw不计间接K改善；三值是在当前精确问题作用域下计算；targets对照保留当前确定事实和三值规则。不得相加当独立修复总数或推断F1。各字段与row_key清单在precision_summary及audit。

buggy_2/3的changeOwner在四任务全部恢复sender保护；断言后的owner=newOwner由false/[]变为true/[env_state]/disjunctive=false。owner原有auth=true；unguarded_write_functions从2→1，unguarded_writer仍true，因为另有未保护写入。重入写入row_key为5134/3515、声明5042/3415；访问控制写入3277/2336、声明3212/2267。同名源码按cohort/source SHA区分，完整SHA和代码前后表见NS_P3A3_REPORT。未改变漏洞标注或节点数。

条件一致性：Oracle正确分组27条件、重入合约4203/节点3195、访问控制合约2926/节点1963，最终差异全部0。原判据漏识别的buggy_21各任务1项单列；Oracle亦保留原/新分母，未隐去误解析。枚举require/assert、if/循环条件及else/early-exit负极性，不当作独立统计样本。

另外五类各固定10原名源码，合计50文件、2098函数单元、8016行；0异常/解析失败。纯源码冒烟不等于五类真实图、编译或模型训练验收。

### 79.5 测试、失败证据与执行命令

mando，沿用TREE_SITTER_LIB_DIR、PYTHONDONTWRITEBYTECODE=1、OMP_NUM_THREADS=2、MKL_NUM_THREADS=2、CUDA_VISIBLE_DEVICES=''。没有环境/依赖升级。

- node_sem：650通过，0失败/跳过，4警告，10.942秒（XML）。
- dfg_v2：2653通过，0失败/跳过，9警告，166.812秒。
- scripts/DFG/tests＋tests/test_graph_utils.py：223通过，0失败/跳过，29警告，3.699秒。
- 合计3526通过，42条既有DGL distutils/NetworkX gpickle弃用警告。

首轮定向26测试20失败、6通过，修复后全过；后续新增禁止例、作用域和真值表也通过。保存before_tests.xml、corrections_first.xml、related_first.xml、boolean_consistency_first.json等失败/中间收据；没有删除关键断言。最终三套XML及test_summary.json绑定SHA。NodeSem中间639通过后补11项真值/回退验证，最终650通过，以final为准。

实际入口：
1. python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
2. python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
3. python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
4. python -B -m scripts.node_sem.facts_consistency --out scripts/node_sem/artifacts/ns_p3a3/boolean_consistency.json
5. python -B -m scripts.node_sem.facts_acceptance tasks --out scripts/node_sem/artifacts/facts_v1/accepted_attempt4
6. 同入口smoke --out同目录。
7. facts_revision_audit --revision ns-p3a3 --old .../accepted_attempt3 --new .../accepted_attempt4 --out .../accepted_attempt4/revision_comparison.json。
8. python -B -m scripts.node_sem.artifacts.ns_p3a3.reporting，生成precision_summary。
9. python -B -m scripts.node_sem.facts_verify --out scripts/node_sem/artifacts/facts_v1/accepted_attempt4。

本轮实际命令用绝对mando python路径与等效的PYTHONDONTWRITEBYTECODE=1；以上-B形式可复现。封存目录拒绝覆盖，复现请指定新的目录，并调整报告脚本的输出引用。

### 79.6 完整性、文档与停止

facts_verify通过四任务52418行与原名文本身份、顺序、源码SHA、图/证据/实现摘要；8H只读load与生效runtime_resume_v2一致，22813冻结文件保持原字节。accepted_attempt3全23文件单独SHA复核通过。CURRENT仅在验收完成后切换，旧attempt3/2和更早结果保留。首次用冻结create-only write更新已有CURRENT被拒绝，没有覆盖；改用仅针对允许更新的CURRENT的原子替换，记录在current_switch.json，不修改旧seal。

NS_P3A3_REPORT、HANDOVER、PROGRESS与本节采用Python UTF-8、纯ASCII转义传输；后三份只追加，前缀长度及SHA来自before.json。运行doc_check --expect-cjk检查新增范围，避免历史问号问题。验收产物约85.6MiB，保存在WSL项目目录；没有向C盘下载新模型或堆积训练日志，也没有删除用户文件或历史证据。

仍是受限的静态事实方案，不是完整Solidity别名/类型/跨函数系统；无GPU、训练、向量编码、solc验证、F1或新类别实验。下一阶段NS-P3b必须按字段使用unknown_fields，且遵循original及匹配原名S0基线。最终实验计划使用显存充足服务器，本机RTX3050 4GiB只是当前开发限制，服务器未在本轮部署实测。完成本地NS-P3a3提交后停止，不自动推送、不自动进入NS-P3b。


## 80. 2026-11-02 NodeSem NS-P3b：CTX与STATIC全量实现（修改 AI：Codex）

### 80.1 输入、范围与已批准选择

基于e77d42d3/PROMPTS r12，读共享§5.1及§4.5/4.6/5.5b。git pull因DNS未成功，使用本地版本如实记录。只读CURRENT→accepted_attempt4/original事实v1.1、原名text_v1及固定F0/F3引用，先校验seal/validation/闭包/SHA，再做新字段和向量；原DFG/HGT/tokenizer、图/标签/折、旧facts/CODE/8H均不修改。所有新增逻辑在scripts/node_sem。

1. 用户批准独立encode_ctx.py，保持旧encode.py不变，因为旧M1清单绑定其SHA，直接新增--ctx会使旧产物验收失败。
2. 用户批准只读AST辅助信息：封存facts/text没有FUNC签名及完整STMT/FROM标识符位置；原Projector精确对齐、声明角色与明确IDENT回退，不从symbol身份字符串截名字、不改旧事实。
3. 用户批准原七级之后的第8级限长：长FROM/TO可能令STMT清空后仍超过256。按固定优先级缩字段内容，所有标签保留，单列次数，不依赖tokenizer从尾部删除DEF/USE。
4. 原编码及回归进程/会话消失，没有失败或结束证据，原因未确认。用户批准保留现场，验收复用首份成功结果，新resume_attempt2只完成其余7项，并补完中断回归；不换参数、不自动无限重试。

用户最新要求保留匿名接口以备后续对比，原有VIEWS、text/CODE/carrier及匿名历史保持，不将旧8H匿名成绩作为原名基线。本轮仍original，masked仅本节点内部占位，未生成匿名facts/匿名CODE；后续视图选择需明确计划。generic“一位独热”与逐字段未知全0存在字面冲突，本轮以明确未知规则为准：取值位全0+N，其他确定字段正常，不增新方案。

### 80.2 文件、实现与实际维度

- ctx_alignment.py：冻结ProjectionView/Projector精确AST身份连接，补FUNC签名、声明角色及标识符跨度；临时sidecar不改facts/DFG/图，不按最近行猜测。兼容AST同跨度包装identifier只处理一次。
- ctx_fields.py：固定字段顺序和适用性，UNKNOWN逐字段处理，FROM/TO各最多2条并按相对距离选取；original保留拼写，masked按本节点首次出现和声明角色分配STATE/PARAM/LOCAL/FUNC/TYPE/IDENT占位名，保留内建/关键字和字面量。
- static_profile.py、behavior_schema.json：声明式列区间、适用性、独热/多热、未知位、encode/explain往返；K/L/M清单从facts_schema派生，不依赖变量拼写、文件身份、pragma版本或标签。
- p3_prepare.py：先验收CURRENT、seal、validation、闭包、源码/文本/图身份，再排他创建字段/STATIC及清单；STATIC float32二值、present全true。
- offline/encode_ctx.py、ctx_budget.py：独立CTX入口，复用旧encode.py的冻结加载配置、池化、锁、去重及重复编码函数；逐级限长、记录每行证据。
- p3_acceptance.py：独立重算STATIC、全量masked词法扫描、检查编码/载体身份、32次装配、旧CODE及8H运行闭包。
- tests/test_ctx_static.py、test_p3_acceptance.py、offline/test_ctx_budget.py：语义/未知、52 Oracle改名重抽、扰动、预算、漏名和封存篡改拒绝。

STATIC243维由schema生成，包含35个N位（5组级+30逐字段）。A3/F/H等保留此前已接受unknown枚举，额外不适用默认避免把非适用当否定。原名和masked共享同一渲染逻辑，名字之外不改变语义字段；文件/绝对跨度只在身份元数据，特征只使用相对offset。载体只在深拷贝token上拼接：S3=514，S4=758，无HGT构造或trainer接入修改。

### 80.3 实际编码与统计

CodeT5p110m revision d9f3a534af4252f04b10cd9f78e05037542d10f6，fp16冻结、batch32、256token、256维、model_default池化；同旧M1资产/池化/精度，M1原128token不变。无下载/安装/升级。原名+局部masked共104836行，STATIC52418行。

| 任务 | names | 行数 | 去重后文本 | 去重率 | 总秒数 | 最终截断级别 0/1/2/3/4/5/6/7/8 |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| access_control_contract | original | 13693 | 6267 | 54.23% | 195.082 | 13463/68/3/47/49/8/51/4/0 |
| access_control_contract | masked | 13693 | 4876 | 64.39% | 151.631 | 13490/76/0/56/36/5/25/4/1 |
| access_control_node | original | 7892 | 3199 | 59.47% | 98.433 | 7718/52/3/34/37/6/38/4/0 |
| access_control_node | masked | 7892 | 2601 | 67.04% | 86.388 | 7733/57/0/39/33/3/22/4/1 |
| reentrancy_contract | original | 18610 | 7129 | 61.69% | 188.556 | 18340/89/3/56/51/8/56/7/0 |
| reentrancy_contract | masked | 18610 | 5380 | 71.09% | 156.525 | 18361/92/0/67/43/7/33/6/1 |
| reentrancy_node | original | 12223 | 3536 | 71.07% | 104.831 | 11985/75/3/50/42/8/53/7/0 |
| reentrancy_node | masked | 12223 | 2805 | 77.05% | 89.663 | 12007/78/0/55/38/5/33/6/1 |

8份两遍编码逐位相同、误差0、隐式尾截断0。四个masked任务各1个buggy_35任务实例七级后仍261token，第8级缩TO到256，标签保留，原名0次。每字段非空/unknown率、每维1比例、不按标签分组的统计及完整截断史见stats.json、encoded_text和fallback_examples。
成功编码合计1071.108秒；单进程peak allocated最大677.321MiB。含模型加载/文本限长/双遍推理/输出与校验，不是单纯GPU计算时间；peak不是整卡或未来训练峰值。未完成旧attempt无完整耗时，不补造数值。

### 80.4 验收、失败与恢复

最终NodeSem 727通过/4警告，DFG v2 2653通过/9警告，原DDG+graph_utils 223通过/29警告，离线6项OK；合计3609通过，0失败/跳过，42条既有DGL distutils / NetworkX gpickle弃用警告。

52 Oracle双射改名后重抽facts，STATIC逐位和masked CTX逐字一致；独立逆字典序改名样例也一致。标签/漏洞元数据与DOT前缀扰动不改变新特征；损坏精确AST锚点拒绝。52,418行masked词法扫描无残留用户identifier，字符串和数值字面量不误作标识符，合法schema枚举保留。

8CTX、4STATIC、4旧原名CODE全量载体验收通过，行身份/顺序/源码/code SHA、向量和实现/资产SHA一致；4任务×2种CTX×2图×S3/S4共32次装配通过，原图节点/边/属性不变，只在深拷贝中写token。8H load及runtime_resume_v2一致，22,813冻结历史文件字节不变。读取图的完整性路径仍核对含标签的指纹，但标签不进入特征或统计。

开发期修正并留档：同跨度Yul包装/子identifier重复替换；截断测试不合法role夹具；扫描词表缺少合法one/many/zero/param_local/scalar枚举；独立审查发现CTX具名seal被错误按通用manifest.seal读取；该篡改测试又误用create-only write，导致1失败726通过。后者仅改为有意覆写临时夹具后，727通过；拒绝断言未改。旧失败、探针、被中断日志均保留，未删除测试或放宽关键断言。

最终验收读取全部8CTX/4STATIC/4旧CODE清单，32组合不变式通过；facts精确身份和STATIC独立重算一致。原8H图/源码/运行引用仅作为冻结来源，不读取历史评分来生成特征。GPU离线锁沿用原.training.lock，串行且与训练互斥；新恢复索引严格记录首份复用+7新结果，未称作训练断点续跑。

原长任务被中断的根因无法从日志确定，没有据此宣称OOM、模型错误或训练完成。用户授权后仅新目录继续；旧encoding_status、未完成started及截断的测试日志保留。测试夹具和验收器修复没有改生产向量，也没有删测试、放宽未知/身份/数值断言。

### 80.5 命令、文档与归档

mando：PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64；tests/acceptance用CUDA_VISIBLE_DEVICES=''。实际命令：

    python -B -m scripts.node_sem.p3_prepare --task <task_id> --ctx-out <新CTX目录> --static-out <新STATIC目录>
    /home/zhao/miniconda3/envs/nodesem/bin/python -s -B scripts/node_sem/offline/encode_ctx.py --fields <ctx_fields或ctx_fields_masked.jsonl> --out <新输出目录>
    python -B -m scripts.node_sem.p3_acceptance --encoding-index scripts/node_sem/artifacts/ns_p3/resume_attempt2/encoding_index.json --out <新验收目录>
    python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
    python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
    python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
    /home/zhao/miniconda3/envs/nodesem/bin/python -s -B -m unittest discover -s scripts/node_sem/offline -p test_ctx_budget.py

生产入口拒绝覆盖已有目录。四任务实际路径在preparation_runs.json；首个成功命令在encoding_runs.json；恢复7项在resume_attempt2/runs.json；测试/验收命令和结果各有run记录。nodesem GPU编码用原.training.lock非阻塞锁且串行，未与训练并发。

产物CURRENT连接acceptance_v1验证与seal、stats和恢复编码索引。源码、可审查字段、清单、统计/命令/失败及通过日志入本次提交；NPZ、权重、HF缓存按旧规则本地保留。三历史文档只追加，document_before保存旧长度/SHA；新增报告与追加范围做doc_check --expect-cjk，避免中文问号损坏。实际产物在WSL项目目录，不向C盘额外复制模型或训练日志。

### 80.6 未完成项与停止位置

- 本轮主视图仍original；保留旧anonymous配置、text/CODE/carrier接口和历史文件供后续比较。本轮不读匿名产物、不生成匿名facts；masked只是局部CTX对照，不是8G/8H整文件匿名视图。匿名事实到CTX全流程尚未接通；后续是否比较需另行明确绑定。
- 已批准的checked_call一层运算摘要未列入本轮§4.5/4.6表，故暂未编码。supported且result_condition_check=true的任务内行数AC合约/节点214/103、重入合约/节点271/105；不能声称所有已提取语义均已进入特征。未临时扩维使本批失效，证据unconsumed_facts.json。
- 仍继承受限AST/声明/别名/调用分析能力，unknown不等于否定；没有新的Solidity编译验证。原名CODE和字符串捷径未被局部masked CTX消除；未来需要匹配原名S0，不能将旧匿名8H得分当作配对基线。
- 截断文本是编码特征，不保证保留完整语法，不回送语义分析器。本轮没有HGT正式/冒烟训练、新F1、NS-P4融合或后续批次。
- 最终实验按用户安排使用显存充足服务器，当前RTX3050 4GiB只是本机开发限制；本轮没有部署或实测服务器。产物在WSL工作树，不额外向C盘写模型或训练日志。

完成本地NS-P3b提交后停止，不自动推送、不开始下一阶段。


## 81. 2026-11-02 NodeSem NS-P3b2：STATIC补项/三值与CTX入口来源（Codex）

### 81.1 输入、范围与实施选择

输入 node-sem@e06b983d、PROMPTS r13（文档日期2026-11-03），已按共享§5.1快进同步；实施与记录：Codex。本轮仅NS-P3b2，不训练、不推进NS-P4。original为主、局部masked CTX为对照；不切换匿名主视图。

- static_profile.py / behavior_schema.json：schema版本nodesem-static-v2，243→245维；G新增arith.checked_by_helper，N新增unknown.checked_call。严格要求supported且result_condition_check=true；歧义unknown时值为0、N为1，适用范围复用checked_call。
- B多热、C、D/D1/D2由字段unknown_policy=keep_true控制；未知时保留确定true、同时N=1。D的none用unknown_exclude排除；B读写数量独热与其他zero策略保持不变。没有按字段名硬编码未知保留分支。
- ctx_alignment.py只在已有精确投影sidecar加入node_kind；ctx_fields.py依据函数入口身份与参数声明角色生成entry，非入口或无法确定来源仍unknown，局部相对距离不变。constructor/fallback沿用事实function类别，modifier沿用modifier。
- p3_prepare.py分开统计entry与unknown，原始facts、代码文本、DFG、图、标签、折不改。新目录attempt_b2排他创建，旧ns_p3产物和seal保留，旧CURRENT先复制归档。
- p3_acceptance.py增加显式新目录/快照参数并保留默认入口；新增p3b2_acceptance.py，以旧schema列名重对齐、逐列审查STATIC、逐字符审查CTX，核验旧实现SHA与aa81bcde Git blob。旧产物不能用当前变更后的producer冒充同一运行版本；归档核验不改旧seal，新载体验收仍使用当前实现严格SHA。
- tests/test_p3b2.py新增检查函数/歧义、三值、入口身份/反例、独立差异拒绝测试；test_ctx_static按新245列契约更新维度及策略断言，保留原Oracle、扰动、身份与未知检测。

### 81.2 数据变化与编码

| 任务 | 行数 | 检查运算=1 | 检查运算未知 | CTX变化行（每套） | FROM unknown旧→新 | FROM entry |
|---|---:|---:|---:|---:|---:|---:|
| access_control_contract | 13693 | 214 | 80 | 4602 | 6010→1452 | 4569 |
| access_control_node | 7892 | 103 | 35 | 3118 | 3647→566 | 3091 |
| reentrancy_contract | 18610 | 271 | 115 | 3671 | 4706→1102 | 3615 |
| reentrancy_node | 12223 | 105 | 35 | 1942 | 2353→468 | 1896 |

| 任务 | 名字 | 去重文本 | 截断级别变化行 | 秒数 |
|---|---|---:|---:|---:|
| access_control_contract | original | 6267 | 0 | 170.648 |
| access_control_contract | masked | 4876 | 0 | 143.807 |
| access_control_node | original | 3199 | 0 | 94.271 |
| access_control_node | masked | 2601 | 0 | 85.489 |
| reentrancy_contract | original | 7129 | 0 | 198.484 |
| reentrancy_contract | masked | 5380 | 0 | 162.607 |
| reentrancy_node | original | 3536 | 0 | 103.969 |
| reentrancy_node | masked | 2805 | 0 | 86.849 |

每列映射与计数见attempt_b2/comparison/summary.json；逐行文本差异仅unknown→entry，所有非许可差异为0。成功编码1046.126秒，peak allocated最大677.321MiB，不代表全图训练显存。

### 81.3 测试、身份核验与失败现场

实际恢复的行数（B多热/C全部五位/D-D2，按任务内去重）：{'access_control_contract': {'state.': 11, 'order.': 35, 'guards.': 7}, 'access_control_node': {'state.': 5, 'order.': 35, 'guards.': 2}, 'reentrancy_contract': {'state.': 8, 'order.': 39, 'guards.': 2}, 'reentrancy_node': {'state.': 5, 'order.': 35, 'guards.': 2}}。C若只数前四位为31/31/35/31，与背景计数一致；包含文档明确要求的ext_call_in_loop后每任务增加4行。状态存在读写条目也不一定对应多热位，例如标量读取的数量独热仍因unknown保持0，不把原始条目数当恢复行数。

CodeT5p110m revision d9f3a534af4252f04b10cd9f78e05037542d10f6；资产SHA 2e4c548e3ebeb2f8a1c05cbe0197f8381c9f3249682e14dccb827c1827f55140；pooling=model_default，precision=torch.float16，max_length=256。沿用原资产和离线环境，未下载/安装或修改tokenizer。

746 NodeSem + 2653 DFG v2 + 223 原DDG/graph_utils + 6离线预算测试，共3628通过；最终0失败、0跳过，4+9+29=42条既有DGL distutils/NetworkX gpickle弃用警告。52 Oracle改名重抽、STATIC与masked不变、标签/元数据/DOT前缀扰动和坏锚点拒绝继续通过。新增唯一helper与同名歧义均有AST实证；样例未在本轮执行Solidity编译。
8份CTX每份两遍逐位相同、误差0、隐式尾截断0；模型、revision、资产SHA、池化、fp16、256token与两遍规则不变，原encode_ctx.py及ctx_budget.py没有改动。8CTX+4STATIC+4旧CODE全载体验收、32次真实装配通过；S3=514，S4=760，G0/G3R均等于FeatureSpec.carrier_dim()。
8H execution.load及runtime_resume_v2核验通过；22813冻结历史文件不变，本轮开始快照中除授权文件与三份追加文档外无变化。事实CURRENT仍accepted_attempt4；不读取训练分数或以标签分组。

开发期失败记录未删除：首轮4失败/90通过，测试误用不存在的constructor/fallback事实枚举；改为实际function统一类别后，另发现modifier夹具的既有L1不支持，不能期待entry，改为明确断言unknown且保留支持构造函数测试。随后94项通过。全套首次1失败/744通过，新差异测试夹具缺少file元数据；补齐身份及额外STATIC篡改拒绝测试后746通过。生产算法与验收关键断言未因这些夹具问题放宽；正式准备/编码无失败或重试。

### 81.4 命令、归档与未完成边界

    python -B -m scripts.node_sem.p3_prepare --task <task> --ctx-out <新目录>/fields/original/<task> --static-out <新目录>/static/original/<task>
    /home/zhao/miniconda3/envs/nodesem/bin/python -s -B scripts/node_sem/offline/encode_ctx.py --fields <字段jsonl> --out <新编码目录>
    CUDA_VISIBLE_DEVICES='' python -B -m scripts.node_sem.p3b2_acceptance --base scripts/node_sem/artifacts/ns_p3/attempt_b2
    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
    /home/zhao/miniconda3/envs/nodesem/bin/python -s -B -m unittest discover -s scripts/node_sem/offline -p test_ctx_budget.py

- 背景段提到checked_call未进入STATIC和CTX；本轮具体§1只要求STATIC补列，§2/§3只允许CTX unknown→entry。因此检查摘要已进入STATIC，未另加CTX字段；没有擅自扩展文本方案。
- 重入节点FROM含unknown仍468/6635（7.05%）：439行L1不支持，29行循环更新表达式被既有facts归为other且offset=None。来源节点存在，但冻结的相对距离没有定义；不是参数入口，不能全改entry，更未改facts来追求低unknown率。11行同时有entry和unknown，两个计数不可当互斥分类相减。
- 局部masked不等于8G全文件匿名，也不能去掉原名CODE中的名字捷径。沿用原名主视图和历史匿名接口，后续比较需匹配原名S0，不借用8H匿名成绩作配对基线。
- 仍是受限AST事实后端，没有完整Solidity绑定/别名系统；新增位描述经检查的算术，不是安全性证明，没有新增F1结论。
- 最终实验按用户安排在显存充足服务器执行；当前RTX3050 4GiB仅是本机开发限制，服务器未在本轮部署或实测。模型/产物在WSL工作树，不额外向C盘复制。

无新的方案偏离或未确认替代；按用户本轮授权实施r13三项修正。旧producer SHA从aa81bcde核验、新版本单独绑定；不改旧seal、不把旧243维与新245维混用。验收后CURRENT切到attempt_b2，旧CURRENT已保存；三文档只追加，详见NS_P3B2_REPORT.md、decisions.json。只本地提交，不推送、不启动NS-P4。


## 82. NS-P4 融合与单轮验收（修改 AI：Codex） (2026-11-03)


实施者：Codex；日期：2026-11-03。按 PROMPTS r14 / §5.1 / §5.6 实施，起点 node-sem@d9f7eb24。结果位置：scripts/node_sem/artifacts/ns_p4/attempt2；本轮仅非正式单轮验收，不启动 NS-P5 或完整实验。

### 82.1. 本轮实现

- concat：连续 CODE/CTX 经各自 LayerNorm 与无偏置投影，STATIC 直接投影，各模态按存在位求和，最后加共享融合偏置。TOKEN_IDS 混合配置复用共享 EmbeddingBag；旧单 TOKEN 的 S1 参数名与 p=0 算术路径保留。
- gated：在各模态投影后计算门控；缺失模态权重为0，全缺失输出偏置。避免全负无穷 softmax 产生 NaN；last_gates 为脱离计算图的 CPU 张量。
- 模态 dropout：仅训练生效；使用绑定 fit 身份的局部 CPU Generator 与 forward 计数，不消耗全局随机数。正式多模态配置 p=0.1；p=1 只用于必须覆盖的全缺失测试。评估不递增计数。
- layers=0 显式保留，只允许 G0；节点和合约的前向、反向均经过测试。HGT 核心与训练器未改动。
- 登记原名 S0o/S1o、S2/S3/S4/S4g/S4-noG，以及 CTX 局部 masked 对照 S3m/S4m。S3m/S4m 的 CODE 仍保留原名，不能称为完整匿名实验。
- 新增专用 p4_acceptance / p4_verify，复用冻结 fit、监督、InputGuard、checkpoint 和资源监测。旧 execution.py 的正式白名单保持原样，本轮入口不开放正式训练。
- 初值从对应8H零步初值复制共同 gcs/classify，新增参数按已有语义初始化算法生成；S0o复制全部参数。未使用训练后、best/last 或 smoke 权重作为新 fit 初值。

文件：adapter.py、model.py、init.py、feature_spec.py；configs/ 与 NS_P4_INDEX.json；p4_acceptance.py、p4_verify.py；tests/test_fusion.py、test_p4_acceptance.py 及旧接口测试。原 DFG、作者模型、tokenizer、图、标签、划分和特征文件均不修改。

### 82.2. 用户批准及模板调整

1. 不同 GEMM 累加顺序不能保证 float32 逐位一致。原宽度探针最大绝对差为3.814697265625e-05，输出尺度113.99011993408203。用户批准改用 float64 参考与 atol=1e-6、rtol=1e-5 的验证；同一实现重复运行仍严格逐位一致。没有更换文档的融合计算。
2. 用户批准 CPU 验收通过后，对重入合约 fold0/G3R 的原名 S1o、S4 各执行1个GPU epoch。独占同一 GPU 锁，启动空闲至少3000MiB，运行最小空闲低于100MiB或OOM立即停止，不自动重试或降配。
3. p=1 是模板明确要求的测试边界，因此 FeatureSpec 从[0,1)扩展到[0,1]；生产配置没有改为p=1。
4. 沿用上一阶段已验收的STATIC245维，不使用旧243维。S3=2+256+256=514，S4=3+256+256+245=760；存在位包含在载体宽度内。
5. 原名主视图遵循用户最新指令与EXPERIMENT_POLICY。旧匿名S0/S1及接口保留，原8H匿名成绩不作为原名实验的配对成绩。

### 82.3. 输入、初值与CPU结果

四任务分别对G0/G3R核验S0o载体与原图token逐位一致，共8项。原名token来自8G准备清单记录的original视图，并核对来源SHA，未从匿名token反推。重入节点fold0/G3R的S0o全部参数tensor digest与历史8H S0一致。每个冒烟配置共同参数也独立逐张量核验。

下面仅为实现检查；一轮loss或预测不能用于选型或声称提升。配置沿用各任务实际冻结参数，唯一训练配置覆盖是maximum_training_epochs=1，CPU仅为执行设备。

| Config | D | Parameters | Construct s | Fit/check s | Train loss | Inner val loss | Tensor subtotal MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| S2 | 257 | 4562660 | 16.77 | 25.84 | 0.751504 | 0.713549 | 82.33 |
| S3 | 514 | 5128420 | 23.46 | 30.94 | 0.718943 | 0.651452 | 102.94 |
| S4 | 760 | 5661540 | 29.72 | 36.53 | 0.826441 | 0.752259 | 122.55 |
| S4g | 760 | 5681175 | 29.62 | 37.60 | 0.805638 | 0.753528 | 122.85 |
| S4-noG | 760 | 1569026 | 27.09 | 22.70 | 0.864160 | 0.768438 | 59.19 |
| S3m | 514 | 5128420 | 22.98 | 31.10 | 0.658910 | 0.593325 | 102.94 |
| S4m | 760 | 5661540 | 29.54 | 36.79 | 0.773311 | 0.746789 | 122.55 |

8H measured construction: 18.237s. S4 exceeds 3x: False.

构造时间直接测量make_nodesem_model，包含载体验收；fit时间还包含重载、评分与落盘，不能等同纯GPU计算时间。张量估计仅含参数、梯度、两份Adam矩、输入和边端点，不含激活、attention缓存、DGL结构缓存、CUDA上下文及分配器峰值，不能据此断言4GiB足够。

CPU每组都检查有限loss、各模态投影存在非零训练梯度、共同初值相同、输入未变、best/last及inner_val/outer_test重载预测一致。gated全缺失、缺失掩码、归一化和dropout确定性另有单元测试；独立验收重查SHA、输入身份、配置、初值与checkpoint绑定。

### 82.4. GPU资源探针

| Config | Resource gate passed | Peak allocated MiB | Peak reserved MiB | Minimum free MiB |
|---|---|---:|---:|---:|
| S1o | False | 1852.9716796875 | 2074.0 | 88.0 |
| S4 | False | not run | not run | not run |

S1o stopped: MemoryGateError('Whole-card free memory below 100 MiB: 88.0 MiB')

GPU accepted: 0/2; formal fits: 0.

本轮GPU验收未通过：S1o已完成1轮训练/inner_val计算并保存best，但在随后资源检查处因最低空闲88MiB停止；last、最终评分及重载一致性验收尚未完成。PyTorch峰值allocated=1852.972MiB、reserved=2074MiB，启动前空闲3456MiB；未发生已记录的OOM。S4按规则未启动，未重试。完整现场和111次采样保留，gpu_stop_audit.json只证明停止规则正确，不代表GPU模型验收通过。

因此当前结论是“代码和CPU验收完成，GPU资源验收受阻”，不能称NS-P4全部验收通过；后续在合适资源环境中经明确安排补验，本轮不解除阈值或自动重跑。


### 82.5. 测试与冻结边界

最终 NodeSem 784、DFG v2 2653、原DDG/graph_utils 223，共3660项通过，0失败、0跳过；42条既有DGL distutils / NetworkX gpickle弃用警告。包含线性参考、同实现逐位确定性、局部RNG、all-missing、混合token、层数0、原名全参数复制、配置/梯度/初值/重载拒绝测试。未以删除测试或放松身份断言换取通过。

开发失败记录保留：fusion_final_tests中1个测试夹具使用list+tuple导致TypeError，改为显式列表转换后全套通过；首次prepare因新任务spec目录未创建而停止，发生在模型构造/训练之前。修复mkdir接入后使用独立attempt2，不覆盖首次现场；不是训练失败重跑。旧NS-P4准备记录与已封存历史结果均未删改。

最终只读8H execution.load及生效runtime清单核验、git授权路径检查、三份文档追加前缀SHA与UTF-8/CJK校验见final_checks.json和doc_check.log。冻结源码未改，计划单独绑定NodeSem runtime及本轮driver。PT/NPZ保留在本地WSL，提交代码、报告及轻量审计收据，不将大模型/训练权重塞入Git。

### 82.6. 实际执行命令与下一步边界

mando环境，PYTHONDONTWRITEBYTECODE=1，OMP_NUM_THREADS=2，MKL_NUM_THREADS=2，TREE_SITTER_LIB_DIR沿用原路径。CPU使用CUDA_VISIBLE_DEVICES=''；GPU探针恢复CUDA可见性。

```bash
python -B -m scripts.node_sem.p4_acceptance prepare --out scripts/node_sem/artifacts/ns_p4/attempt2
python -B -m scripts.node_sem.p4_acceptance cpu --only <S2|S3|S4|S4g|S4-noG|S3m|S4m> --out scripts/node_sem/artifacts/ns_p4/attempt2
python -B -m scripts.node_sem.p4_verify --out scripts/node_sem/artifacts/ns_p4/attempt2 --device cpu
python -B -m scripts.node_sem.p4_acceptance gpu --only <S1o|S4> --out scripts/node_sem/artifacts/ns_p4/attempt2
python -B -m scripts.node_sem.p4_verify --out scripts/node_sem/artifacts/ns_p4/attempt2 --device gpu
python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
```

以上是已执行或受门槛控制的命令形式，不是允许覆盖旧目录的重跑指令；每个任务的实际开始/完成/失败标记和退出码均保留。GPU独立验收只在两项资源门槛都通过时执行；若中止，表中注明未执行项。

合理的后续边界：NS-P5需在原名基线上封存正式计划，不能借用匿名8H成绩当作配对基线；一轮冒烟不足以判断融合是否有分类收益。S4-noG消除的是HGT消息传递，CTX/STATIC仍有DFG与语义信息；局部masked CTX也不消除原名CODE捷径。本轮不增加新模型模块、重新提取特征、修改DFG、开展正式K折或推进NS-P5。

最终实验将按用户安排在显存充足服务器运行；本机RTX3050 4GiB只是当前开发限制，不能据此削减最终方案。本轮未部署或实测服务器。本轮本地提交，不自动推送。


## 83. 2026-11-03 NodeSem NS-P4b：按类型dropout种子与GPU功能验收（Codex）

### 83.1. 目标、修改与决定



- adapter.py：modality_dropout 的种子增加 ntype。不同节点类型不再共享相同伯努利序列；同类型/同计数仍逐位可复现，eval 不推进计数，全局 RNG 不受影响。
- p4_acceptance.py：仅增加可选输出目录、设备准备和阶段观察接口；默认 NS-P4 路径及其历史规则保留。冻结 fit、HGT、监督、优化器、scheduler、特征、图和标签未改。
- p4b_acceptance.py：独立14项验收入口，CPU6项、节点GPU6项、合约GPU2项。复用已有封存零步初值，补建缺少的节点S1o零步初值。每项共同参数与对应8H零步状态精确核验，绝不使用旧训练权重。
- tests/test_p4b.py：覆盖种子、矩阵、数值口径、资源提醒、历史身份、门控、阶段日志和历史证据篡改。

新计划位于 artifacts/ns_p4/attempt3；恢复后有效计划与结果位于 attempt3/resume2。旧 attempt2 的274个文件逐一保持SHA与大小不变。运行入口分开是为了避免修改旧100MiB批准记录或旧plan/seal，不是改变模型。

## 决策与保留记录

用户批准 logits 相对差使用 max|GPU−CPU| / max(max|CPU|,max|GPU|)，同时要求最大绝对差≤1e-4、张量尺度相对差≤1e-4；逐元素相对差仅另行报告，两个全零张量相对差记0。模型仍在float32计算，差值统计转换float64。

首次CPU S3在训练前因阶段记录误用只创建一次的write函数而失败；没有创建fit目录、没有optimizer step。修复为追加式JSONL，18项定向回归通过后经用户批准，在resume1封存新计划，引用原计划及失败记录。旧计划、失败和初值均保留，14项任务和训练runtime未因日志修复改变；无自动重试。

## 显存口径

本轮仅将低于100MiB改为memory_tight提醒，启动仍要求≥3000MiB；OOM/CUDA错误以及数值、输入、checkpoint错误仍停止，不降配、不切CPU、不自动重试。每个GPU检查独立进程，持有原GPU锁。

已独立核对8H资源CSV的SHA与历史报告收据一致。重入合约G3R五折reserved均2094MiB，最小空闲44–74MiB，证实旧绝对门槛也会阻止历史成功运行。相同任务/fold/profile的reserved比值>1.25仅标记“显存需求明显增加”。跨运行差值是描述性对照，受epochs、视图、库缓存和其他占用影响，不能证明纯特征增量的显存因果；S4-noG与G0历史模型的层数也不同。启动空闲≥3000MiB不是其他进程不存在的证明。


## TF32 诊断与第二次明确恢复

恢复1的S1o/S2 GPU已成功；S4在零步默认精度前向验收失败，最大绝对差0.00106704235、张量尺度相对差0.000577034082，尚未执行训练，后五项未启动。用户授权独立诊断：1次CPU和3次GPU eval，无优化器。默认GPU重复结果逐位一致；关闭TF32后绝对差8.34465027e-7、相对差4.51261152e-7，参数digest不变，原TF32设置已恢复。这支持本例差异主要来自精度设置，不能据此宣称所有CUDA运算逐位等价。

用户先误选“停止”，随后明确更正“刚才点错了，按照你推荐的方式进行”。依据更正授权，新resume2计划保留旧失败、plan/seal及精确旧driver源码，复用6CPU和2GPU成功收据，只继续6项剩余GPU。1e-4的绝对/张量相对门槛仍保持，但验收前提改为同初值CPU与临时关闭TF32的GPU eval。默认TF32下的差异单列，不能称默认GPU也通过该门槛。训练前用finally恢复matmul/cudnn的原TF32设置（均true），完整fit后再次核验；训练计算、参数、随机种子、模型及数据保持原样，未把训练改成禁用TF32。

独立诊断入口p4b_parity_diagnostic.py未调用训练器。参数、原计划和证据保留；零步诊断与单轮fit分别计数，不作为新的seed实验。若诊断或fit出错仍停止，未自动放宽容差。

### 83.2. 实测、数值口径与回归

## 验收结果

修复前两个dropout回归均失败；修复后55项定向测试通过。最终全套805 NodeSem + 2653 DFG v2 + 223原项目回归 = 3681项通过，0失败/跳过，42条既有DGL distutils与NetworkX gpickle弃用警告。阶段日志修复后的18项定向测试、原始失败和最终回归分别留档。

CPU 6项和节点GPU 6项均通过：训练loss有限、各模态有非零投影梯度、共同初值精确一致；best/last保存、inner_val/outer_test评分及重载预测一致，outer_test未参与优化。门控仅对有可用模态的行要求和为1，全缺失行保留0，符合已有定义。历史8H load和354项生效源码摘要通过，未改变冻结源码。

Contract GPU passed: 2; allowed OOM: 0. Formal fits: 0.

| CPU config | Parameters | Train loss | Inner val loss | Construct s | Fit/check s |
|---|---:|---:|---:|---:|---:|
| S3 | 5128420 | 0.722186 | 0.651478 | 22.97 | 37.87 |
| S3m | 5128420 | 0.658538 | 0.592991 | 28.02 | 32.39 |
| S4 | 5661540 | 0.827695 | 0.752278 | 30.88 | 37.72 |
| S4g | 5681175 | 0.803666 | 0.753580 | 30.64 | 38.96 |
| S4m | 5661540 | 0.775206 | 0.746771 | 30.19 | 38.21 |
| S4-noG | 1569026 | 0.862285 | 0.768413 | 27.93 | 23.71 |

| GPU task / config | Result | Allocated MiB | Reserved MiB | Min free MiB | Delta allocated | Delta reserved | Delta free | Reserved/8H | Wall s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| reentrancy_node / S1o | PASS | 1215.66 | 1348 | 337 | -43.47 | -88 | -2 | 0.939 | 123.56 |
| reentrancy_node / S2 | PASS | 1195.29 | 1344 | 345 | -63.84 | -92 | +6 | 0.936 | 82.18 |
| reentrancy_node / S4 | PASS | 1236.05 | 1434 | 321 | -23.07 | -2 | -18 | 0.999 | 132.73 |
| reentrancy_node / S4g | PASS | 1288.07 | 1434 | 257 | +28.94 | -2 | -82 | 0.999 | 134.37 |
| reentrancy_node / S4m | PASS | 1236.59 | 1414 | 343 | -22.54 | -22 | +4 | 0.985 | 131.22 |
| reentrancy_node / S4-noG | PASS | 161.22 | 208 | 1544 | -647.35 | -724 | +390 | 0.223 | 108.41 |
| reentrancy_contract / S1o | PASS | 1852.97 | 2074 | 81 | -42.23 | -20 | +27 | 0.990 | 150.35 |
| reentrancy_contract / S4 | PASS | 1884.88 | 2194 | 44 | -10.32 | +100 | -10 | 1.048 | 205.08 |

显存表中的耗时是每项独立进程的完整墙钟时间，含装配、完整性检查、训练、评分与验收；不能当作单纯GPU计算时间。fit/check秒数另见summary.json，原始采样、上下文/启动前读数、内存紧张标记在resources目录。超过1.25的条目仅作显存需求明显增加提醒。

| Zero-step eval | Default TF32 max abs | FP32 max abs | FP32 tensor relative | FP32 elementwise relative | FP32 passed |
|---|---:|---:|---:|---:|---|
| S4 | 0.00106704235 | 8.34465027e-07 | 4.51261152e-07 | 0.0059099246 | True |
| S4g | 0.00120931864 | 1.07288361e-06 | 6.0520468e-07 | 0.00549828179 | True |

### 83.3. 执行命令与后续边界

## 实际命令

```bash
# mando，CPU时 CUDA_VISIBLE_DEVICES=''；其余沿用OMP/MKL=2和原TREE_SITTER_LIB_DIR
python -B -m scripts.node_sem.p4b_acceptance prepare
# 首次日志接入失败后的明确批准恢复；以下目录已经存在，禁止覆盖重跑
python -B -m scripts.node_sem.p4b_acceptance resume-prepare --out scripts/node_sem/artifacts/ns_p4/attempt3/resume1
python -B -m scripts.node_sem.p4b_acceptance run --only cpu_reentrancy_node_S3 --out scripts/node_sem/artifacts/ns_p4/attempt3/resume1
# CPU其余S3m/S4/S4g/S4m/S4-noG；GPU使用gpu_<task_id>_<name>，确切命令见controller.json
python -B -m scripts.node_sem.p4b_parity_diagnostic
python -B -m scripts.node_sem.p4b_acceptance precision-resume-prepare --out scripts/node_sem/artifacts/ns_p4/attempt3/resume2
python -B -m scripts.node_sem.p4b_acceptance verify --out scripts/node_sem/artifacts/ns_p4/attempt3/resume2
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
```

命令用于说明已执行过程；运行入口拒绝同一身份再次启动。每项完整命令、退出码和墙钟耗时在cpu_controller.json/gpu_controller.json中，失败现场和修复前测试另存。

## 限制与停止位置

上述均为fold0、seed1、最多1 epoch的实现验收，不以这些F1/loss选型，也不据此声称分类提升、泛化或完整训练稳定。当前STATIC245维，S4载体760维保持原样。原名主实验仍需原名S0配对基线，旧匿名8H成绩只能作历史参考。

最终实验将按用户安排在显存充足的服务器运行；RTX3050 4GiB限制仅来自当前本机开发环境。本轮没有部署或测量服务器。正式全尺寸资源仍需在目标服务器实测；若合约探针OOM，必须作为下一阶段资源前提保留，不能据此缩减最终方案。

没有新增关系、重编码、下载依赖、修改原HGT/tokenizer/训练器或重写旧实验。产物保留在WSL工作树，不另行复制至C盘。本轮按共享上下文本地提交，不自动推送，不推进NS-P5。


## 84. 2026-11-03 NodeSem NS-P5 N-A original plan (Codex)

本轮只准备和验收，**正式训练0次**。240是后续待授权的新fit计划数量。完整决定、逐项实现与命令另见training_changes§84。

### 84.1 计划及产物

输入node-sem@042c3c77347f83347a057d074af2421e39f53739，PROMPTS r16 SHA为bab1c93501f47a03ef054e99f67de81977944fcddb354e1b3b9e35e4fb310ed6。最新r16和EXPERIMENT_POLICY的原名要求优先于旧共享段残留的匿名文字。

| 任务 | 折数 | 图 | 特征 | 新fit计划 |
|---|---:|---|---|---:|
| reentrancy_contract | 5 | G0/G3R | S0o/S1o/S2/S4 | 40 |
| access_control_contract | 5 | G0/G3R | S0o/S1o/S2/S4 | 40 |
| reentrancy_node | 10 | G0/G3R | S0o/S1o/S2/S4 | 80 |
| access_control_node | 10 | G0/G3R | S0o/S1o/S2/S4 | 80 |

四配置各60个任务，seed1。S0o是原名token ID经原linear；S1o是原名token经可学习嵌入；S2是原名CODE；S4是原名CODE+CTX+STATIC。载体维数512/513/257/760，含相应可用性位；STATIC是245维。

独立目录：`scripts/node_sem/artifacts/batch_NA_v1/`。新增batch_na.py、p5_prepare.py、tests/test_batch_na.py；不修改旧执行器或冻结算法。

- 32套载体和manifest，来源SHA及行身份核验。
- 240份独立零步初值，逐一CPU strict reload、文件SHA与tensor digest验收，optimizer_steps=0。
- 32组额外fresh fold1模型证明：复用未训练结构与新建模型所有参数逐位一致。
- 16组S0o/S1o原token逐位一致；S0o全部参数与对应8H零步状态一致，其他配置gcs/classify共同参数一致。
- 所有折的schema、canonical relation、train/val支持与固定图一致；dropout身份包含ntype。
- 准备加深度验收约52.6分钟；未初始化CUDA或执行前向。

plan SHA：`fa880ce2a7d97187c4805adb35189e323b4332e7cb8e9a77b21d2271bebf8cb2`。验证记录：verification.json、preparation_audit.json、ns_p5/final_check.json。240份PT和32份NPZ留在WSL，以SHA引用，不提交大文件、不另复制C盘。

### 84.2 冻结协议与解释边界

沿用8H的dfg-v2-grouped-nested-v1、8D分组折、L-audit、完整固定任务图前向与原监督。inner_val早停并按严格最低loss选best；outer_test仅训练后评分。best/last分开，节点按HCG节点评分。该内部外层评分不是独立外部测试，也不是旧paper_kfold同val选型和评分。

实际配置逐任务读取历史manifest，不统一覆盖学习率。主终点：重入节点/G3R/S4−S0o的L-audit best外层BF1；Holm四比较S4−S0o、S1o−S0o、S2−S0o、S4−S2。S*仅在G3R候选S1o/S2/S4中，以最低inner_val loss checkpoint的inner_val BF1，任务内折均值再四任务等权选择；同分较小载体，不能用outer_test选择或替换预登记S4。

按buggy_文件名前缀分层，成员划分不用标签，评分使用冻结标签。非SolidiFI节点正例只读核对为重入32、访问控制20，后续逐节点概率表及重入全部非SolidiFI误报均预登记。Wilson区间用于P/R，BF1点估计；节点相关性、折重叠与单seed限制必须披露。

**G0+S4仍含DFG生成的CTX/STATIC，不能称完全无DFG对照。** 交互项描述特征和图边进入模型的组合效果，不是纯语义因果贡献。原名CODE/CTX仍可能带注入名字线索；旧匿名8H分数只历史参考，不能充当本批原名配对基线。

### 84.3 批准事项与资源

用户批准登记本机RTX3050先导，最终服务器另建批次；批准先证明逐位一致，再复用32组未训练结构，但240份初值仍独立封存。decisions.json保留选择。

同一任务全部折、图和配置绑定同一设备/torch/CUDA/TF32。当前GPU为RTX3050 Laptop 4096MiB，torch1.8.1+cu111/CUDA11.1；matmul/cudnn TF32均true。P4b临时关闭TF32仅用于eval等价验收，不改正式训练默认设置。

240fit名义估算8.03–8.68小时，依据8H对应60fit实测、本轮构造时间及S4的1.1–1.5倍假设。**不是实测ETA或上限**：原名视图可能改变早停，S2没有完整耗时测量，系统占用/显存回退可能显著拖慢。

P4b已有单轮数据：节点S4 reserved1434/minfree321MiB；合约S4 2194/44、S1o2074/81MiB。单轮成功不保证完整训练稳定。local_dev_v1启动≥3000MiB，运行低空闲仅提醒；OOM/CUDA/非有限值/输入/checkpoint错误仍整批停止，不自动重试或降配。迁服务器必须另建整任务全部配置的比较批次，不能仅移动失败配置混用。

最终实验将按用户安排在显存充足服务器开展；当前4GiB限制仅为本机开发限制，服务器本轮未部署或实测。

### 84.4 验证与命令

846 NodeSem＋2653 DFG v2＋223原回归＝**3722通过，0失败、0跳过**，42条既有弃用警告。定向首轮38通过，后补3项已计入全量NodeSem，不重复计数。覆盖矩阵、篡改、输入SHA、runtime、设备/TF32混用、视图及未授权启动。

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
CUDA_VISIBLE_DEVICES='' python -B -m scripts.node_sem.p5_prepare verify
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
```

prepare已执行，命令和exit记录在ns_p5/run_prepare.py、prepare_exit.json；排他目录拒绝覆盖，不应重复运行prepare。check-launch预期拒绝，是保护验收。旧8H只读load、生效354源码、旧P4的274文件及三文档字节前缀核验通过，UTF8/CJK检查通过。

当前authorization.template.json仍false，训练0次，无新F1。旧execution.py仅支持匿名S0/S1，本轮不改白名单；NS-P5A另绑正式worker和用户授权，不改当前seal。沿用NS-P1b显式runtime清单，共364源码归档，特征生产者由manifest绑定。未下载模型/重编码/编译/启动服务器或下一阶段。本地提交NS-P5，不自动推送。

### 84.5 实施选择与历史接口说明

本轮不是新增模型能力，而是将已通过NS-P4b验收的特征组合落实为不可变计划。S0o/S1o的token来自原图已封存原名视图，不从匿名特征反推；S2/S4取ns_p3/CURRENT所指accepted attempt_b2，STATIC245维，不使用旧243维产物。CURRENT内容另存不可变快照，以免将来移动指针破坏本批来源；PROMPTS与EXPERIMENT_POLICY也归档原始字节。

用户原答复分别为“登记本机先导批次，服务器另建批次（推荐）”和“先证明逐位一致，再复用未训练结构（推荐）”。第一项解决运行位置歧义，第二项避免240次重复图装配而不改变初始化。证明使用额外fresh fold1构造器、相同semantic seed和对应8H零步锚点，逐参数torch.equal；证明后每折仍独立生成state_dict、保存和CPU严格加载。没有使用旧训练结果初始化，也没有因某折支持少而重新选seed。

当前模型构造、监督、训练算法均沿用原实现；本轮没有任何optimizer step。构造器耗时按同组测量估算未来每fit装配时间，不把当前准备的结构复用误当作未来GPU训练内存共享。

原runtime“遍历所有Python”的文字在NS-P1b已被明确修订：RUNTIME_MODULES只列实际训练模块，producer在模态manifest绑定。本轮继续该已批准边界，并加入batch_na/p5_prepare两份源码，共364归档；不修改旧354冻结列表。read-only模式核对归档SHA，启动模式要求当前runtime一致，不通过修改旧seal迎合变化。

旧匿名执行器的白名单没有覆盖本批新配置，因此本轮只交付准备和核验入口；正式worker留NS-P5A，这是计划阶段与执行阶段的边界，不是假装旧参数已经可用。未来新增worker后必须独立绑定运行版本及授权；成功结果复用、失败attempt保留、初始化恢复等仍需正式执行器验收。

统计中的Wilson仅P/R沿用8C已批准规则，无需把不适用F1的区间硬套到BF1。原始正例计数从冻结label_views只读核验，未读取预测，也未修改特征。S*名称虽写inner_val best BF1，具体以已冻结“最低inner_val loss checkpoint的BF1”为准，不另挑最高BF1 epoch。

### 84.6 实际记录与未执行项

完整测试命令、退出码、warnings和耗时在ns_p5/{nodesem,dfg_v2,legacy}.json/.log；首次定向测试38通过，扩充后三套最终3722通过。准备前快照before.json记录三份文档字节数/SHA，文档完成后核对旧前缀完全不变；所有新中文通过doc_check --expect-cjk。

最终追加记录：准备52.6分钟，planSHA为fa880ce2a7d97187c4805adb35189e323b4332e7cb8e9a77b21d2271bebf8cb2，名义运行估算8.03–8.68小时。所有重产物留WSL且SHA引用，不复制至C盘。文档辅助写入曾因Windows命令长度限制和UNC直接写入受限未启动/未落盘；改用短ASCII脚本、Unicode转义写UTF8模板，没有影响准备进程、图、初值、测试或seal。

未执行240次训练、GPU前向、服务器部署、NS-P5A、额外模型下载/编码/编译、新关系或更多seed；不以计划完整声称实验完成。新授权模板execution_authorized=false，标签L-audit/seed[1]/original/local_dev_v1预填，run_location/user_request等待执行授权。按用户服务器意图和共享上下文本地提交NS-P5，未推送。


## 85. 2026-11-03 NodeSem NS-P5A N-A 执行接入（修改 AI：Codex）

### 85.1 范围与冻结边界

按 node-sem@b7d8ef883e75b207f8655d1cd58469fc3938425c 的 PROMPTS r18 执行，文档SHA为5e2f57a41f2a91d979ecba895f23511ef5b1f4ed2b0985e4d8c3af0394f2a198。本节为实施中记录，正式结果验收将在后续小节追加；不能把下述测试通过当作240次训练已完成。

继续使用NS-P5已封存的batch_NA_v1/plan.json，SHA为fa880ce2a7d97187c4805adb35189e323b4332e7cb8e9a77b21d2271bebf8cb2。旧plan/seal、240份零步初值、32套载体、图、标签、折及旧执行器均不改。新增na_carrier、batch_na_worker、batch_na_controller、p5a_acceptance、reporting、na_attention及两组测试；原DFG、HGT、tokenizer、冻结trainer不修改。

主视图original；L-audit、分组嵌套、seed1、默认TF32、50轮上限、原Adam/OneCycle/早停规则全部逐job沿用。S0o原始token linear、S1o可学习token嵌入、S2原名CODE、S4原名CODE+CTX+245维STATIC；载体维数512/513/257/760。旧匿名8H只提供已封存零步锚点、协议和历史参考，不能作为本批原名配对基线。G0+S4仍包含DFG派生CTX/STATIC。

### 85.2 用户批准的执行选择

r18“先完成两个正式pilot”和“主终点40项优先”存在顺序歧义，用户批准“同意先完成两个 pilot，再完成主比较40项（推荐）”。执行顺序为：重入节点G3R/S4/fold0、重入合约G3R/S4/fold0，然后剩余39项重入节点G3R主比较，再执行其余任务。两个pilot计入240，不重训；仅execution_revision记录新顺序，旧plan不变。

用户批准“允许确认属于外部中断时最多重跑一次（推荐）”。实现限定为控制器实际观察到SIGTERM/SIGHUP，且没有Python异常、OOM/CUDA错误证据，保留attempt_001后从同一零步初值开始attempt_002。SIGKILL可能来自内核OOM，不能仅凭没有Python日志认定外部中断；原因不明则停止。任何数值、输入、checkpoint或资源错误仍停止整批，不降维、不切CPU、不无限重试。机器睡眠不等于自动继续计算。

本轮实施请求原文与两项答复写入decisions_P5A.json；授权另建authorization.json，绑定plan、seal、execution_revision、240任务、original/L-audit/seed1/local_RTX3050。旧authorization.template仍false。用户此前明确最终实验使用显存充足服务器，本批按已批准方案为本机先导；服务器另行封存、按同一预先登记复现，不合并或择优，若结论不一致须同时报告。本轮未部署或测量服务器。

### 85.3 执行器与验收设计

na_carrier直接读取已封存NPZ/manifest，分别核对文件SHA、原图指纹、spec、行身份及顺序、维数/有限性，再把向量安装到图副本。正式路径不重复AST锚点、assemble或逐行向量SHA。开训前32组逐位比较carry现算载体，并额外核对同种子模型参数、输入与schema；S0o另核对原token。原图和冻结构造器不变。

worker复用P4/P4b路径，但去除1epoch覆盖、额外梯度hook和零步精度诊断；正式effective_config必须完整等于封存job.config。仅从封存零步文件加载，SHA+tensor digest核验；每fit恢复原fit seed及按任务/折/图/spec/节点类型隔离的dropout状态。FitInputGuard和冻结fit继续承担监督、checkpoint及重载预测核验。冻结trainer本身的关系梯度审计保留；删除的是验收专用额外hook。

新增独立CPU验收：重入节点G3R/S4新旧路径各1轮；重入节点G3R及访问控制合约G0的S0o原始linear基线与新路径各2轮，共6次非正式CPU拟合。只在验收中改epoch上限，比较每轮loss、best/last参数、Adam/调度器状态及全部预测；墙钟字段不要求数值相同。两实例OneCycleLR绑定方法沿用NS-P1已批准的“同类、同函数实现”比较，其他字段严格逐位。

控制器由tmux独立进程启动，串行调度，每fit独立子进程并持有原全局GPU锁；status/progress原子替换，训练期间不访问网络。成功收据重验后跳过。运行日志每轮一行；inner_val仍每轮评估，best/last和outer_test按原格式只导出一次。记录启动、载体、构造、初值、训练/评分及写出耗时；fit内部子项包含重叠时间，报告注明不直接相加。前4个重入节点fit外推仅是初期估计。

power_check记录已接交流电、100%电量，Windows交流睡眠/休眠索引均为0（从不），没有更改Windows设置；WSL磁盘尚余约746GiB，GPU初始空闲3300MiB。local_dev_v1启动门槛3000MiB，运行低于100MiB仅提示，OOM仍停止。大产物留WSL，不另写C盘。

最终报告先仅用inner_val封存S*，再读取outer_test；按身份重算指标，分开best/last、折均值/pooled OOF、L-audit/原标签。Holm只应用预登记主比较家族；其他任务描述性报告。注意力在全部正式拟合完成后，用120个G3R best checkpoint各1次eval，逐关系/head区分单邻居恒为1与多邻居饱和，不增加训练。N-A没有gated配置，门控分布应明确“不适用”。

### 85.4 当前测试与待完成项

最终单元回归883 NodeSem＋2653 DFG v2＋223原项目＝3759通过，0失败/跳过，42条既有弃用警告。额外定向37项属于上述集合，不重复累计。完整合成240项汇总测试发现空分层不能调用原metrics；新报告将其记为n=0、指标null，未改变非空统计算法；首次失败及修复后通过日志保留。PowerShell首次读取电池受沙箱权限限制，未写产物；用获准的只读调用后得到真实记录。

命令与日志在batch_NA_v1/acceptance、carrier_gate.log和cpu_gate.log。此时载体/CPU实证仍在完成中，未启动正式GPU训练、未产生正式新F1。后续仅在所有门槛通过后封存execution_revision与授权并运行两个正式pilot，结果和全部任务进度继续追加；不自动开始N-B、多seed或新模型模块。


## 2026-11-04 NS-P5A 正式批次运行中（修改 AI：Codex）

开训门槛现已全部通过：32/32 封存载体与现算载体、同种子模型逐位一致，6/6 非正式 CPU 等价 fit 通过；3759 单元回归通过，0 失败/跳过，42 既有警告。此记录补充前一时间点“尚未开训”的状态，不改旧文。

正式运行已封存 execution_revision 与独立 authorization；旧 plan/seal 未改。两个正式 pilot 均验收通过：重入节点 G3R/S4/fold0 约179.5秒，22轮，最小空闲397MiB；重入合约 G3R/S4/fold0 约218.2秒，17轮，最小空闲74MiB。两者 best/last 重载预测一致，默认TF32保持开启，计入240次。74MiB按local_dev_v1记录memory_tight，不触发未经批准的降配或停止。

截至本次追加，控制器已验收40/240次，正在重入节点G3R/S1o/fold9；进度以batch_NA_v1/controller_status.json为准。前4个重入节点fit平均约162.66秒，外推整批拟合10.84小时仅为初期估计，不包括120次训练后注意力eval；不得据此保证完成时间。训练期间不汇总F1。

训练在tmux nodesem-na-v1中单GPU串行执行，与Codex会话和网络独立；Windows已接电、交流睡眠/休眠为从不，设置未被修改。失败停止且保留现场；仅已批准并确认的外部SIGTERM/SIGHUP最多重跑一次。当前没有训练失败记录。

新增独立finish_delivery.py仅在controller complete、240个正式收据、120个注意力结果及全部引用SHA通过后写NS_P5A_REPORT并追加三份最终记录、按显式小文件清单本地提交；不启动训练、不读取中途F1、不push。收尾源码和文档前缀另由delivery_revision记录；若用户随后改变文档、HEAD或暂存区，收尾拒绝自动提交，保留结果供核对。该脚本不属于正式计算路径，不改变已封存运行源码。

最终服务器实验使用用户安排的充足显存设备，另建批次并保持相同预登记；本机RTX3050 4GiB只是当前开发限制，两批不合并、不择优。原名为主，匿名8H仅历史参考和零步锚点；本轮不运行N-B、多seed或服务器实验。产物留WSL，不另复制到C盘。


### 85.6 正式启动与独立收尾记录

本次独立执行修订SHA为965bdb41efac286e2fc8f8207731479247cc4045f2940da3728010ae70f67f42；授权SHA为5e9050fefc3b27870065bf909ecd89632fe9b39e70a3b6ba44f5e22919a452c4。已冻结364个原计算源码引用和5个新增正式模块；收尾脚本仅处理已完成产物，另记录来源而不修改execution_revision。

验收正式CPU结果：S4新旧路径各1轮，两个S0o基线组各2轮，两路径history/模型/Adam/调度器/预测严格等价。Comparator来源代码与输入HEAD相同；OneCycleLR方法对象沿用既有批准的函数实现比较。6次验收拟合与240正式拟合分开，不计入正式结果。

收尾脚本已做两项纯CPU自检：真实未完成批次必须拒绝结束；合成负差值结果可正确呈现符号、提升/持平/下降数量、参考选型及UTF-8中文。这是文档收尾检查，不增加正式训练或推断，不重复计入3759项单元回归。它还检查并发文档/source变更，拒绝吞入用户新修改；只允许预先列明的代码、三文档、报告和小型证据本地提交，PT/NPZ/大型日志不提交。


## NS-P5A N-A 全量完成（修改 AI：Codex）

<!-- NS-P5A_FINAL_DELIVERY_V1 -->

240/240 原名正式 fit、120/120 G3R best 注意力 eval 已验收；两个正式 pilot 计入 240，不重复训练。32 组载体/模型逐位证明和 6 次 CPU 等价 fit 已通过；3759 单元回归通过，0 失败/跳过，42 既有警告。正式配置与计划逐字段相同，全部 checkpoint/预测重载和设备/TF32 一致性通过。

主终点重入节点 G3R 的 S4−S0o 为 +0.1474 个百分点，提升/持平/下降 8/0/2 折；Holm 校正 p=0.0742188。S*=S2 仅按 inner_val 选择；best/last、折均值/OOF、原标签与 L-audit 分开。完整表、统计边界和命令见 NS_P5A_REPORT.md 与 batch_NA_v1/reports。

最终服务器另建批次并按相同预登记复现；本机 4GiB 仅当前限制，两批不混合、不择优。本轮没有 N-B、多 seed、七类扩展或服务器运行；没有自动 push。

### 85.5 最终验收补充

{
  "input_head": "b7d8ef883e75b207f8655d1cd58469fc3938425c",
  "formal_fits": 240,
  "attention_evals": 120,
  "fit_wall_seconds": 37733.730776786804,
  "max_allocated_mib": 1958.70068359375,
  "max_reserved_mib": 2386.0,
  "min_free_mib": 34.0,
  "memory_tight_fits": 20,
  "failures": 0,
  "external_interruptions": 0,
  "finalized_utc": "2026-11-04T16:19:38.584562+00:00"
}

本节追加到先前“验收/训练尚未开始”的时间点之后，不改历史状态。execution_revision SHA=965bdb41efac286e2fc8f8207731479247cc4045f2940da3728010ae70f67f42；原 plan/seal SHA 保持 §85.1 所记录值。正式失败与外部中断数量包含保留现场，重跑不计新 seed。收尾脚本仅在 controller complete 且 240/120 索引与文件 SHA 均通过后写报告、追加文档和本地提交；不会训练、修改旧产物或启动下一批。


## 2026-11-04 NS-P5A 收尾核验补充（修改 AI：Codex）

240次正式训练和120次注意力eval全部完成，失败/外部中断/重试均为0。独立收尾脚本已经生成报告及三文档最终记录，但本地提交在git diff --cached --check处退出：冻结CSV使用标准CRLF，Git默认将行末CR提示为trailing whitespace。使用仅本次命令的git -c core.whitespace=cr-at-eol diff --cached --check复查通过；未转换CSV、未修改训练/报告统计源码、旧seal或结果字节，也未重训。保留delivery_failure_295895.json和旧日志，另写delivery_recovery.json，再完成本地提交；不自动push。

结果解读：G3R上的S4相对S0o，重入合约/访问控制合约/重入节点/访问控制节点best折均BF1分别增加1.6789/0.3284/0.1474/0.0076个百分点。主终点重入节点8升2降，Holm p=0.07421875，不能声称通过0.05的校正显著性标准。仅CODE的S2在重入节点达到99.8265%，高于S4的99.7721%；inner_val选出的参考S*也是S2，因此现有证据未证明CTX+STATIC联合增强优于CODE。

非SolidiFI节点pool单列：重入S0o→S4为TP20→25、FP11→7、FN12→7，BF1 63.49%→78.13%；访问控制为TP0→2、FP3→10、FN20→18，BF1 0%→12.5%，仍然漏掉18/20个正例。总体99%以上不能等同真实来源文件已解决。该分层是小样本诊断，并非独立重复。best预登记主结果不因last更好而替换；重入节点last的S4−S0o为-0.0326个百分点，与best的小正向不同。


## 86. 2026-11-04 NS-P6：N-B原名消融计划封存（修改 AI：Codex）

### 86.1 范围、来源与阶段边界

读取node-sem@a4145f3017471054ed6d0e1bbe4a4249a17c02b2的PROMPTS r19、§5.1共享上下文、§5.9 NS-P6、EXPERIMENT_POLICY及N-A完成报告。开始时WSL DNS不能解析GitHub，使用既有Windows代理/Git只读同步后确认Already up to date；未切换分支、未覆盖用户文件。

r19要求先准备与封存，再单独取得训练授权。本轮完成N-B准备门槛，训练0次、GPU前向0次、CUDA未初始化；不是N-B训练结果完成。120项固定矩阵：四任务30折×{S3、S4g、S4m、S4-noG}；合约5折/节点10折。S3/S4g/S4m用G3R，S4-noG用G0且明确layers=0。没有重跑N-A、修改DDG/HGT/tokenizer/数据/标签/折、重新编码或下载模型。

batch_NB_v1独立排他创建，plan SHA=df62bc0ab3e1ce6719d0739005edc54a7b629bc693057df82dbae9db6a993c0a，seal SHA=955d13d4803e4740b5f5eab4efc62abbf32a2ae0d44510ad2036667a7c83ce7a。authorization.template.json为false；没有正式授权/执行修订。输入Git HEAD与实际计算源码摘要分开记录，共374个运行源码归档，后续本地提交不会假装与准备时HEAD相同。

### 86.2 两项方案差异与用户明确选择

第一项：N-A worker/controller及计划只允许240项与原配置/授权格式，无法用N-B120项直接执行。向用户说明并获批“同意新增独立 N-B 适配，复用原训练核心（推荐）”。因此新增batch_nb_worker/controller，不修改旧白名单；直接import原construct、formal_config、run_core、verify_attempt，保留原optimizer、scheduler、fit、监督、checkpoint和评分算法。调度只处理新矩阵、授权、目的绑定和收据；新binding purpose=formal_NB。失败/成功恢复沿用原规则，训练不因指标下降中断。

第二项：r19把S3−S2同时列为预登记与事后。用户获知重复后选择“同意按历史来源区分并记录（推荐）”。整体S3−S2仍是此前计划的描述性对照；新增分层与逐节点解读标为r19事后，不重复计算，不作显著性推断。所有N-B比较只作描述，不加Holm，不更换主结果或按outer_test选配置。

精确答复见ns_p6_checks/decisions_verbatim.json，计划引用decisions.json。先前批准的“证明逐位相同后复用未训练结构”继续适用，不再次请求。每组用fold1 fresh模型与复用结构比较全部初始化张量和字典；通过后各折仍从对应封存零步锚点独立写入所有参数，未继承已训练权重。

### 86.3 实际实现与输入绑定

新增batch_nb.py负责120项完整矩阵、S4m/零层规格、SHA递归校验、初值/common参数、设备比较和统计身份。nb_history.py只读核验N-A240份收据、产物及报告，保存有SHA的引用索引；历史提交/HEAD不同不被当作计算相同的充分依据。p6_prepare.py复用NS-P5准备方法并保留来源SHA，封存16套载体、120份初值、源码、特征来源和资源估计。

batch_nb_worker.py复用N-A训练核心；batch_nb_controller.py是独立串行调度适配。未复制训练算法。所有配置原cfg字典与N-A逐字段一致；S4-noG的有效0层由既有FeatureSpec.layers覆盖，不能用“0 or cfg.layers”的错误表达。原cfg仍保留2层字段作为冻结来源，实际模型gcs长度为0，两者在证据中分别记录。

S3=CODE256+CTX256+2存在位=514；S4g/S4m/S4-noG=CODE256+CTX256+STATIC245+3存在位=760。STATIC采用P3b2已验收245维，非早期243维。S4m仅CTX来自masked，CODE是original；其他配置均original，未恢复全量匿名主视图。

全部共同HGT/分类器参数与对应8H零步来源逐位相同；S4-noG只比分类器，禁止残留gcs参数。新adapter参数沿用nodesem-semantic-initialization-v2，种子含完整spec，故跨配置新投影参数不承诺相同。dropout身份按task/fold/profile/spec/node_type固定，正式fit前恢复原fit seed。不得把后续分数差异全部解释为纯语义因果。

### 86.4 真实准备与回归证据

120/120初值CPU严格重载，文件SHA、tensor digest、task/fold/profile/spec、optimizer_steps=0、共同参数全部通过；16/16 fresh结构逐位证明和16/16封存载体快路径的输入/参数证明通过。原图指纹、schema/support保持不变。准备41.01分钟；正式fit=0、CUDA initialized=false。

N-A240/240成功收据、所有收据引用和报告引用SHA只读核验；N-B每项的图、标签、折、split、config、seed、零步来源和设备政策与N-A匹配。354个冻结DFG/作者源码和8H生效runtime_resume_v2/load通过，374个N-B运行源码与新归档一致。旧计划/seal、源码和结果未重写。

单元回归925 NodeSem＋2653 DFGv2＋223原DDG/graph_utils＝3801通过，失败/跳过0，42条现有DGL/distutils和NetworkX弃用警告。新增42项N-B定向覆盖矩阵及非法类型、对照顺序、零层/CTX边界、历史初值、文件篡改、跨批输入/精度错配、授权拒绝、N-A旧入口拒收N-B，以及训练核心函数身份不变。中间915项与定向复跑不重复累计；日志保留。

在mando中设置CUDA_VISIBLE_DEVICES=''、PYTHONDONTWRITEBYTECODE=1、OMP_NUM_THREADS=2、MKL_NUM_THREADS=2及既有TREE_SITTER_LIB_DIR后执行：
- python -B -u -m scripts.node_sem.p6_prepare prepare --decisions scripts/node_sem/artifacts/ns_p6_checks/decisions.json
- python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
- python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
- python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py

prepare末尾独立load(deep=True)重验120项，不以生成成功代替验证。最终日志ns_p6_checks/regressions_final.json复制成新batch_NB_v1/regressions.json；旧中间记录保留。只读复查入口p6_prepare verify；不要重复prepare覆盖目录。

### 86.5 后续执行与报告要求

独立批准后才生成execution_decisions、execution_revision和authorization；开训前重新检查交流供电、睡眠/休眠、可用显存。重入节点40项优先，其后重入合约20、访问控制合约20、访问控制节点40。每项独立进程、单GPU、旧锁；成功验证后复用。确认外部中断最多同初值重跑一次需要本次授权再次明确，其他错误立即停止。重新运行失败项不称新seed或epoch续训。

保持dfg-v2-grouped-nested/L-audit/seed1、完整固定图前向、inner_train监督、inner_val早停/最低loss best、outer_test最终评分、best/last分开。保留N-A各任务真实学习率、Adam/OneCycle、最大50轮、patience7/delta0.001。torch1.8.1+cu111、RTX3050、matmul/cudnn TF32=true与N-A同族；不同设备不能混合配对。

统计清单封存S4−S3、S3−S2、S4g−S4、S4−S4-noG并补G0上的S4对照、S4−S4m。事后S4g−S2、S4m−S2、S4−S1o、S2−S1o及分层/非SolidiFI32/20正例逐节点概率单列。报告包括逐折与样本标准差、pooled OOF/混淆矩阵、错误变化、关系支持和资源；不混合不同任务或标签，Wilson仅P/R，BF1点估计。

S4g门控按节点类型与可用模态统计，S2没有可学习门控，不造门控数值；S4-noG无注意力，报告不适用。N-B专用结果汇总和门控/注意力评估尚需执行阶段接入及绑定，本轮未实现完成报告的假象。控制器120fit齐备仅标complete_training_pending_NB_report，不能用它代替最终验收。

### 86.6 资源、局限与交接

N-A同任务同图S4总耗时给出120fit的0.8–1.5倍情景估计4.93–9.25小时，非置信区间，不含准备/门控/注意力评估；N-B尚无实测。历史整卡最低空闲34MiB，local_dev_v1低空闲只提醒，OOM仍停止；不开新GPU预检/训练来绕过单独授权。

产物约2.43GiB（PT/NPZ约2.29GiB）留WSL，不写C盘副本；只把源码、文档、摘要/小型审查元数据加入Git，不提交权重、模型下载或载体。无必要依赖升级或下载。详细入口见NS_P6_README，完整准备报告NS_P6_REPORT。

最终实验按用户明确安排将在显存充足的服务器开展；本机RTX3050 4GiB仅开发限制，服务器尚未部署实测。本地与服务器另建批次，不混合、不择优替换困难折。未执行120次训练、训练后评分/诊断、NS-P7、多seed或新关系扩展。三文档只追加、旧前缀SHA核验及doc_check后本地提交；本轮不自动push。


### 86.7 2026-11-05 用户授权选择性清理N-A非正式CPU权重（Codex）

用户先询问上一批PT能否清理，获知正式模型与初值应保留、验收短检查可作为候选后，明确要求“按照推荐不需要的权重删除”。本次按该范围清理，不扩展至其他历史批次、预训练模型或用户文件。

候选目录为scripts/node_sem/artifacts/batch_NA_v1/acceptance/cpu/下old_worker、new_worker、reentrancy_node_baseline、reentrancy_node_nodesem、access_control_contract_baseline、access_control_contract_nodesem。每项仅best.pt与last.pt，共12个，984,787,764字节，约939.17 MiB（0.917 GiB）。这些是1轮或2轮的CPU等价验收，formal_fits=0，不是240项N-A正式实验。

删除门槛：cpu_proof.json为passed、6次CPU验收且与旧执行修订中的SHA一致；每个result.status为complete，轮数不超过2，checkpoint文件SHA与原result一致；检查N-A/N-B JSON结构化路径引用未发现指向候选PT的引用；所有目标解析为指定WSL目录内普通文件，拒绝符号链接、名单外路径和已变更inode/mtime/大小。先保存逐文件SHA与审计清单，再逐文件unlink，不做递归删除或目录移动。

保留并逐字校验：所有非PT CPU验收文件、cpu_proof、NA/NB原plan/seal/execution_revision/authorization/verification；NA正式best240、last240、prepared初值240仍存在。结果中的checkpoint摘要继续作为历史记录，不因清理改写为新摘要或伪造可重载。原CPU测试模型不再可直接重载，因此未来若要复演该短检查，需要另行运行；当前正式结果、NB输入和训练不依赖这些测试文件。

证据目录：scripts/node_sem/artifacts/cleanup_NA_cpu_weights_20261105/。audit_before.json为审计与保护清单，deleted.jsonl为逐文件删除记录，complete.json为删除后验证。只做文件完整性和心跳验证，不为存储清理重复训练或跑全量回归；三份文档严格UTF-8追加并执行doc_check。

另外记录执行状态：用户已在准备验收后单独授权“训练”，NB的execution_decisions/authorization/execution_revision及launch_execution已另存，原plan/seal不变。清理后NB控制器与worker仍运行，48/120完成，当前重入合约S3 fold2，无错误。此记录不把训练启动或部分完成称为最终报告完成，也不修改已封存计算版本。未自动commit/push。

删除释放的是WSL内部可复用空间；未停训练、关闭WSL或压缩宿主VHD，宿主盘不会保证立刻回收相同容量。最终实验仍按用户安排在显存充足服务器另建批次，本机RTX3050限制不改变冻结模型/超参数。


### 86.8 对照必要性、混杂因素与后续范围（2026-11-05，Codex）

用户要求保持独立思考评估S0o/S1o/S2/S4及N-B四配置是否过多。逐项核对结果：S0o为本地原始inside_token整数序列经Linear的基线；S1o为学习EmbeddingBag/池化并非预训练模型；S2为冻结CODE语义，S4为CODE+CTX+245维STATIC。S0o只是特征配置，只有G0/S0o对应本地基础图+原特征，G3R/S0o已经使用增强图。均不是直接照抄论文成绩。

N-A为4特征×2图×30任务折=240fit，N-B为4特定图/配置×30折=120fit；总360fit不代表360次独立随机重复。保留两个漏洞、合约/节点粒度合理，二者评价目标不同；可以缩减未来方法分支，但不能挑折、删困难任务或只报告有提升结果。

核心比较应包括原始处理、简单学习型输入、强CODE基线和完整方法；S3是当前最重要的组件诊断。S4g是融合候选而非必然需要的新主模型；S4m是附加名称敏感性检查；S4-noG只需用于回答消息传递是否必要。图交互不必将所有诊断都乘G0/G3R，可针对CODE强基线和最终方法，组件消融固定G3R。这里只给建议，无新计划或额外训练授权。

实质混杂1：configs/S2.json第14行modality_dropout=0；S3第20行和S4第26行为0.1。adapter._drop_presence在训练时逐节点模态随机置零，不是共同HGT dropout=0.2。故S3−S2和S4−S2既变特征也变正则化。固定最大epoch/Adam/OneCycle有利于受控预算比较，不代表各变体均已达到各自最佳调参上限；不应把当前差异称纯信息量的因果效果。

实质混杂2：init.py第69行identity包含spec.digest，第82行据此生成参数种子；共同gcs/classify来自同一历史零步状态，但新adapter跨spec不保证相同。S4m与S4即使形状相同，也不能默认全部共同adapter初值相同；S4g新增门控参数及优化变化进一步限制纯语义解释。重入合约G3R fold0训练参数量：S2=4,735,028；S3=5,300,788；S4=5,833,908；S4g=5,853,543；S4m=5,833,908。这不使系统比较无效，但必须区分系统包比较与单因素消融。无需为每个差别都新开训练，只有要主张相应机制时才另行提出必要修订。

边界：S4−S3只说明CTX已存在时STATIC的条件增量，没有CODE+STATIC便不能分离完整交互；当前没有理由为凑矩阵扩展该项。S4-noG layers=0仍使用依赖派生CTX/STATIC，不是完全无DFG；G0/S4也不是纯无依赖信息。S4m只遮蔽CTX，CODE保留原名；分差反映局部名称处理与配置变化，既不能直接证明注入标记泄漏，也不能排除其他名称通道。

实证：已完成N-A G3R best等权折均中，S4相对S2在四任务均较低：重入合约96.5977对97.2348（−0.6371pp），访问控制合约92.2245对92.9578（−0.7333pp），重入节点99.7721对99.8265（−0.0544pp），访问控制节点99.5074对99.5595（−0.0520pp）。只说明当前完整配置没有超过强CODE基线；不能据此判定CTX/STATIC普遍无效。原名SolidiFI高度饱和及非SolidiFI正例仅32/20意味着评估区分度有限。应继续分层报告，避免总体99%掩盖真实来源漏检；不临时换主终点。

建议保留正在执行的固定120fit，完成后停止扩展。论文呈现分主结果、核心消融、辅助诊断；已有完整结果都保留，可把非关键表移附录，不能选择性隐去下降。服务器阶段不必将所有开发试验再次机械铺开，优先关键基线/方法的独立复现与未反复用于设计的评估；若仅换硬件和重复同一数据，属于复现而非新独立泛化证据。当前不自动启动新seed、统一dropout、改变初始化或删任务。

外部方法学参考仅支持评估原则：Shchur等指出数据划分与训练规则可改变GNN模型排序（https://arxiv.org/abs/1811.05868）；Errica等使用统一评估及不利用图结构的基线核查结构贡献（https://arxiv.org/abs/1912.09893）。本项目S4-noG仍有结构派生特征，因此不能直接等同其完全structure-agnostic基线。没有把外部论文结论当作本项目收益证据。

所有本轮意见为只读评估建议，未修改实验协议和封存文件。训练继续按原授权，无中途外层成绩选型；历史文件保留，三文档UTF-8追加并doc_check，未提交/推送。


## 87. 2026-11-05 NS-P6执行验收和完整汇报（Codex）


## 2026-11-05 NS-P6 正式执行与汇报完成（Codex）

本节为准备报告之后的完成记录，原记录保留。用户后续已明确授权训练；本轮“完成汇报”没有新增fit。N-B120/120正式结果验收，按封存收据引用N-A240个历史结果，共360个正式结果、720组best/last指标。另完成90次只读best前向，其中30次提供S4g门控，没有参数更新。

### 1. 协议与配置

主视图original，L-audit标签，8D固定分组折，seed=1。合约5折、节点10折；inner_train更新参数，inner_val早停并以严格最低loss选best，outer_test仅在训练结束评分。这里是完整图传导式grouped outer evaluation，不是早期paper_kfold的同一验证集评分，也不是独立外部测试。节点指标按HCG节点计算。Adam/OneCycle、各任务实际学习率、最多50轮、patience7/delta0.001和默认TF32保持；best为主、last单列。

S2=CODE；S3=CODE+CTX；S4=CODE+CTX+STATIC拼接融合；S4g为门控融合；S4m仅遮蔽CTX名称，CODE原名保留；S4-noG使用G0且0层，但保留DFG派生CTX/STATIC。STATIC为冻结245维。S4-noG不是完全无依赖信息基线。

### 2. best折均Buggy-F1（%，±样本标准差）

|任务|S2|S3|S4|S4g|S4m|S4-noG|
|---|---:|---:|---:|---:|---:|---:|
|重入合约|97.2348 ± 1.5550|97.2414 ± 1.5421|96.5977 ± 2.3579|97.1903 ± 1.5746|96.5517 ± 0.0000|97.2414 ± 1.5421|
|访问控制合约|92.9578 ± 2.4789|92.9578 ± 2.4789|92.2245 ± 3.3468|90.2767 ± 3.5966|91.0606 ± 0.3388|93.5893 ± 2.4525|
|重入节点|99.8265 ± 0.1151|99.8308 ± 0.1441|99.7721 ± 0.1885|99.7663 ± 0.1384|99.8437 ± 0.1010|98.1741 ± 0.6996|
|访问控制节点|99.5595 ± 0.2334|99.5758 ± 0.3270|99.5074 ± 0.3519|99.5715 ± 0.3023|99.5976 ± 0.3168|99.4514 ± 0.5903|

逐折BF1/Macro-F1/Precision/Recall及混淆矩阵见reports/fold_counts.csv；全部G0对照也保留。等权折均与pooled OOF另表，不混用。

### 3. 配对差值：best/last分开

|任务|左减右|best均差pp|升/平/降|last均差pp|
|---|---|---:|---|---:|
|重入合约|G3R/S3−G3R/S2|+0.00659|1/3/1|+0.00000|
|重入合约|G3R/S4−G3R/S3|-0.64368|0/4/1|-2.70754|
|重入合约|G3R/S4g−G3R/S4|+0.59259|1/4/0|+2.70754|
|重入合约|G3R/S4−G3R/S4m|+0.04598|1/3/1|-2.75862|
|重入合约|G3R/S4−G0/S4-noG|-0.64368|0/4/1|-3.49754|
|访问控制合约|G3R/S3−G3R/S2|+0.00000|0/5/0|-0.24845|
|访问控制合约|G3R/S4−G3R/S3|-0.73333|1/2/2|+0.86580|
|访问控制合约|G3R/S4g−G3R/S4|-1.94783|0/3/2|-3.60640|
|访问控制合约|G3R/S4−G3R/S4m|+1.16390|2/2/1|+3.74779|
|访问控制合约|G3R/S4−G0/S4-noG|-1.36480|2/1/2|+0.62394|
|重入节点|G3R/S3−G3R/S2|+0.00428|3/5/2|+0.00639|
|重入节点|G3R/S4−G3R/S3|-0.05866|3/2/5|-0.05801|
|重入节点|G3R/S4g−G3R/S4|-0.00580|3/3/4|+0.05639|
|重入节点|G3R/S4−G3R/S4m|-0.07156|2/2/6|-0.09340|
|重入节点|G3R/S4−G0/S4-noG|+1.59808|10/0/0|+1.57454|
|访问控制节点|G3R/S3−G3R/S2|+0.01637|3/5/2|-0.01389|
|访问控制节点|G3R/S4−G3R/S3|-0.06841|2/4/4|-0.01677|
|访问控制节点|G3R/S4g−G3R/S4|+0.06403|4/3/3|-0.01780|
|访问控制节点|G3R/S4−G3R/S4m|-0.09018|2/5/3|-0.01304|
|访问控制节点|G3R/S4−G0/S4-noG|+0.05601|3/4/3|-0.00153|

N-B全部只作描述，不做显著性检验或Holm。S3−S2整体保留历史登记身份，r19新增分层/逐节点分析为事后，只计算一次。折间SD不是独立seed方差。

### 4. 非SolidiFI节点子集

|任务|配置|TP|FP|FN|pooled BF1 %|
|---|---|---:|---:|---:|---:|
|重入节点|G3R/S2|25|5|7|80.6452|
|重入节点|G3R/S3|24|5|8|78.6885|
|重入节点|G3R/S4|25|7|7|78.1250|
|重入节点|G3R/S4g|24|6|8|77.4194|
|重入节点|G3R/S4m|24|6|8|77.4194|
|重入节点|G0/S4-noG|25|99|7|32.0513|
|访问控制节点|G3R/S2|2|9|18|12.9032|
|访问控制节点|G3R/S3|3|5|17|21.4286|
|访问控制节点|G3R/S4|2|10|18|12.5000|
|访问控制节点|G3R/S4g|1|3|19|8.3333|
|访问控制节点|G3R/S4m|4|4|16|28.5714|
|访问控制节点|G0/S4-noG|2|3|18|16.0000|

固定正例重入32、访问控制20个按task/fold/file/source SHA/node身份对齐，概率见nonSolidifi_positive_nodes.csv；误报也单列。这些是正例节点数，不是独立漏洞数。Wilson仅P/R，BF1只报点估计；L-audit不宣称金标准。

### 5. 门控和注意力

90/90 G3R best只读前向、0 optimizer step、权重摘要前后相同。S4g30个模型按节点类型和模态统计可用行均值、标准差、分位数及权重≥0.9比例；不把缺失行混入均值。S2没有可学习门控，不编造CODE门控值；S4-noG没有注意力，标为不适用。

|任务|CODE平均权重|CTX平均权重|STATIC平均权重|CODE≥0.9占比|
|---|---:|---:|---:|---:|
|重入合约|0.4505|0.3640|0.1855|37.53%|
|访问控制合约|0.4820|0.2487|0.2693|32.87%|
|重入节点|0.4954|0.3771|0.1275|39.33%|
|访问控制节点|0.3570|0.4413|0.2017|24.87%|

以上为可用节点×模型观测加权汇总，同一节点在不同折模型重复出现，不作为独立样本。逐类型分布见gates.csv。注意力沿用已验证的首层观察器，单邻居权重1是结构结果，多邻居目标单列；门控/注意力不等于因果贡献。

### 6. 完整性、恢复与复现限制

N-B120份成功收据与全部产物SHA通过，240个best/last文件当前可验证；训练期checkpoint重载/预测一致性通过。诊断加载前核对best SHA，再核对state digest和binding。原plan/seal、图、特征、标签、折、初值和训练代码不改。

唯一正式失败：访问控制节点S4m fold8 attempt_001的显存采样读数失败（15轮记录，cuda_oom=false），不是OOM、数值错误或指标下降。用户独立授权“从中断启动后面的”，manual_resume_20261105_v1封存授权；attempt_002从同一零步初值重跑，之前115项成功复用，失败现场保留。恢复worker计算主体AST与原worker相同，不称新seed或epoch续训。

本轮额外深验N-A当前checkpoint失败：240个best与240个last均不在原路径，原因未查明。N-A收据、预测、配置、资源及全部非checkpoint产物SHA通过，按NS-P6的receipt SHA历史引用要求独立复算指标；不能声称现在可重载N-A。此前cleanup_NA_cpu_weights_20261105只删除12个非正式CPU权重，其结束记录曾确认正式480个权重仍在，不能据此认定本次缺失由该清理造成。本轮没有删除权重，也不重训补造。首次失败analysis_checks/audit.*保留，historical_weight_availability.json列明全部缺失引用。

### 7. 实现、验证和命令

新增nb_diagnostics.py（冻结观察器与门控）、nb_reporting.py（复用冻结指标和标签对齐）、nb_finalize.py（独立分析封存与串行调度）、tests/test_nb_analysis.py。训练核心和旧验收入口不改；analysis_revision.json单独绑定新分析源码。

CPU回归：NodeSem961、DFGv2 2653、原DDG/graph_utils223，共3837通过，0失败/跳过、42条既有DGL/distutils与NetworkX弃用警告。36项定向包含于961，不重复累计。额外N-A权重审计失败单列，不把所有尝试写成零失败。8H load170项、354冻结源码与生效修订完全一致。

在既有mando环境和共享上下文变量下实际执行（CPU测试带CUDA_VISIBLE_DEVICES=''）：

    python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests/test_nb_analysis.py
    python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
    python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
    python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
    python -B -m scripts.node_sem.nb_finalize audit
    python -B -m scripts.node_sem.nb_finalize seal
    python -B -m scripts.node_sem.nb_finalize run
    python -B -m scripts.node_sem.nb_diagnostics --root scripts/node_sem/artifacts/batch_NB_v1 --verify

已有seal/report拒绝覆盖，不应重跑audit/seal/build生成命令；verify只读核对已有诊断。PT/NPZ留WSL，不上传权重或写入C盘副本。

### 8. 结论与停止位置

CTX相对CODE当前收益很小且不稳定；加入STATIC后S4四任务best均低于S3，完整拼接没有超越强CODE基线的证据。门控也未一致改善。重入节点S4相对零层版提高1.5981pp、10折均升，说明当前配置需要图消息传递，但不能单独归因为新增DFG边。

S4m两个节点任务微升、两个合约任务下降；CODE仍原名，不能写成全量匿名化更好或排除命名捷径。非SolidiFI访问控制仍大量漏检，总体99%不能遮盖。best/last方向有不一致，按预定best报告，不择优替换。

边界：S2 modality_dropout=0而S3/S4=0.1；新增adapter种子含spec.digest，共同HGT/分类器相同不保证adapter跨配置相同。这是系统配置比较，不是纯语义因果消融。S4−S3仅回答已有CTX时STATIC的条件增量。保留此前inner_val选出的S2参考，不依据本批outer结果重新选型；下一阶段先明确必要机制证据，不机械新增更多配置。

最终实验按用户安排将在显存充足服务器开展，当前RTX3050 4GiB仅本机限制；服务器尚未实测，另建批次且不混合择优。本轮不进入NS-P7、新seed、新关系或服务器训练。


### 9. 正式运行资源

|任务|fit数|拟合小时|进程累计小时|峰值allocated MiB|峰值reserved MiB|整卡最低free MiB|
|---|---:|---:|---:|---:|---:|---:|
|重入合约|20|0.821|1.320|2044.7|2386.0|40.0|
|访问控制合约|20|0.616|0.978|1514.3|1704.0|92.0|
|重入节点|40|1.493|2.116|1360.8|1586.0|318.0|
|访问控制节点|40|1.667|2.117|919.7|1036.0|673.0|

仅统计120成功结果，失败attempt、准备、排队和90次诊断单列；累计进程时间不是自然墙钟训练时长。参数量/epoch逐折见resources.csv，支持与梯度见relation_support_gradients.json。


### 10. 关系训练支持复核

90个G3R模型的已有梯度日志中，按轮次×canonical relation计：134870条有训练支持且非零梯度，6516条没有训练支持，1730条有支持但当轮零梯度。全部梯度数值有限。这些是重复观测计数，不是独立关系/样本数；不把零梯度单项自动当作错误，也不把非零梯度当作有效性的证明。

每折v2训练边（含既有正反关系）范围：重入合约21594–22650、访问控制合约14912–15942、重入节点16858–17664、访问控制节点10722–11586。已注册但无train支持的canonical关系保留；不删折、删边或评分时建参。完整逐折证据见analysis_checks/support_summary.json及reports/relation_support_gradients.json。


### 11. 概率变化与离散错误变化

访问控制合约S3−S2：114个样本的best概率全部改变，但离散预测0改变，所以F1逐折完全相同。重入合约该比较142个概率改变、4个分类改变（纠正2、新增错误2）。这不是重复使用同一预测文件。

重入节点S3−S2：11806个概率改变，12个分类改变（纠正6、新增错误6）；访问控制节点7289个概率改变，13个分类改变（纠正7、新增错误6）。S4−S3的重入节点纠正6、新增错误14；访问控制节点纠正4、新增错误8。高分背景下少量节点就可改变差值方向。完整各文件/source SHA分布和其他比较见prediction_change_summary.csv、file_error_changes.csv和prediction_changes.jsonl。


### 12. 门控结论与首层注意力汇总

S4g没有普遍退化为仅使用CODE：四任务CODE平均门控权重约0.357–0.495，CODE权重≥0.9的观测比例约24.87%–39.33%；CTX和STATIC仍有明显权重。但这没有转化成稳定F1收益，不能把门控数值直接当成有效性证明。

下表仅统计首层、每个canonical relation内入度≥2的目标，给出最大注意力权重≥0.99的“模型×关系×目标×head”观测比例。排除了单邻居必然为1的情况；同一目标可重复出现，不作为独立样本。

|任务|S2|S3|S4|S4g|S4m|
|---|---:|---:|---:|---:|---:|
|重入合约|0.7112%|1.1792%|1.0118%|0.1318%|2.1029%|
|访问控制合约|0.0000%|1.2498%|0.0370%|0.0000%|0.0000%|
|重入节点|2.8237%|6.7904%|5.0665%|0.8527%|7.2014%|
|访问控制节点|6.1971%|19.0375%|22.2237%|7.2277%|33.6008%|

S2/S4使用N-A已封存注意力摘要（逐项SHA核验），没有重载缺失的N-A权重；S3/S4g/S4m来自本轮90次读取。证据见analysis_supplement/attention_summary.json及CSV。注意力饱和比例不是性能/因果指标，不能据此修改当前模型。

另外独立复核360份history/best/last元数据，全部best等于严格最低inner_val loss所在轮，loss有限、last与日志最后一轮一致；selection_audit.json留证。这里是日志复核，不把它说成当前重载了480份缺失N-A模型。


## 2026-11-05 NS-P6c 权重来源更正（修改 AI：Codex）

根据用户提供的 PROMPTS.md r20 §5.9c 中的说明，N-A 的480个正式 best.pt/last.pt 是用户本人为节省空间主动删除的。此前“原因未查明”记录保留为当时检查事实，本条补充后续确认的原因，不追溯修改旧文。删除的具体时刻未提供，不编造时间。N-A的收据、预测和指标仍有SHA绑定，已报告数值不因删除权重而改变；注意力诊断在删除前已完成并封存。当前不能重载N-A模型，服务器批次需重新训练。batch_NB_v1/historical_weight_availability.json保持原样，新说明在artifacts/ns_p6c/na_checkpoint_note.json。


## 88. NS-P6c 模态贡献、移除与冗余诊断（2026-11-08，Codex）

# NS-P6c：模态贡献与冗余诊断（Codex）

门控机制在工作，门控权重与投影范数的乘积已逐模型核验。同时去掉CTX和STATIC时，四任务共改变476个外层预测，其中非SolidiFI正例节点改变9个；是否使用这些输入应看各任务干预敏感性，不能只看门控权重。STATIC与CODE/CTX的可线性预测程度、非SolidiFI额外信号见下表；这些是条件性描述证据，不是语义因果证明。 STATIC位的折均AUC≥0.95数/可估位数为重入合约: code 92/118, ctx 107/118；访问控制合约: code 84/119, ctx 99/119；重入节点: code 89/115, ctx 103/115；访问控制节点: code 75/111, ctx 87/111。非SolidiFI的CODE+STATIC相对CODE平均BF1差为重入节点: 2.1818pp (10/10可估折)；访问控制节点: -0.3968pp (9/10可估折)；不能用少量可估折证明稳定增益。

本轮新增HGT训练0、参数更新0；30个N-B S4g best模型，各4次eval，共120次。S4属于N-A，其30份best已由用户删除，本轮未执行、未替代、未重训。逻辑回归属于文档明确要求的CPU诊断探针，实际拟合27708次系数，不计入HGT正式实验次数。

## 1. 来源、协议与已批准调整

依据PROMPTS.md r20 §5.1/§5.9c与c6310b6d。原名original、冻结L-audit、8D文件分组嵌套折，合约5折/节点10折，inner_train拟合探针，inner_val选C/阈值，outer_test只评分。旧N-A/N-B图、标签、折、特征、计划、收据及批次报告均不修改；报告为事后机制诊断。

用户批准三项澄清：只评估可用S4g，S4缺失单列；保留<0.1%分类变化且非SolidiFI正例不变的判据，结论收紧为未观察到明显分类敏感性；C解释为L2强度倒数，空/单类别划分不借用测试集补齐。原回复在decisions.json。当前输出排他创建，不覆盖旧批次。

N-A480个正式best/last的缺失原因已根据用户提供的文档更正为用户主动删除；具体删除时间未提供。封存预测、收据、指标和删除前注意力诊断仍保留；当前无法重载N-A，服务器批次需重新训练。旧historical_weight_availability.json未改，新说明见na_checkpoint_note.json。

## 2. 门控与有效贡献

下表先按每个任务/折/模型计算，再等权平均折。g为有该模态节点的门控均值；share为g×L2(P(normalized x))除以三模态此量之和的节点均值。没有纳入共享bias；零分母单列，不把范数份额解释为最终logit贡献，向量方向与抵消、GELU/HGT会继续影响输出。逐节点类型的完整分布、可用数量和分位数见contributions_by_type.json。

|任务|模态|g折均|有效范数折均|范数份额折均|
|---|---|---:|---:|---:|
|访问控制合约|code|0.4820|7.6052|0.5327|
|访问控制合约|ctx|0.2487|4.5452|0.2832|
|访问控制合约|static|0.2693|0.9421|0.1841|
|访问控制节点|code|0.3570|6.9627|0.3693|
|访问控制节点|ctx|0.4413|9.1019|0.4711|
|访问控制节点|static|0.2017|0.8167|0.1596|
|重入合约|code|0.4505|10.6105|0.4663|
|重入合约|ctx|0.3640|9.7396|0.3810|
|重入合约|static|0.1855|0.9396|0.1527|
|重入节点|code|0.4954|8.7748|0.5088|
|重入节点|ctx|0.3771|7.2181|0.3896|
|重入节点|static|0.1275|0.4653|0.1016|

## 3. 推理时移除

仅在内存DGL local_scope中把存在位置零，向量本身不改；门控按实际缺失重新计算。与训练modality dropout的缺失处理等价测试通过；模型为eval，无反向，无优化器。full预测与各封存best导出逐身份核对，最大概率误差为0.000000000；30个参数摘要前后相同。

|任务|条件|BF1折均 %|分类改变/评分数|非SolidiFI正例改变|概率MAE折均|
|---|---|---:|---:|---:|---:|
|访问控制合约|code_only|85.7096|13/114|5|0.123345|
|访问控制合约|full|90.2767|0/114|0|0.000000|
|访问控制合约|no_ctx|87.8954|8/114|5|0.083312|
|访问控制合约|no_static|91.2187|3/114|1|0.047906|
|访问控制节点|code_only|97.5178|130/7289|3|0.023752|
|访问控制节点|full|99.5715|0/7289|0|0.000000|
|访问控制节点|no_ctx|99.3493|20/7289|1|0.004727|
|访问控制节点|no_static|99.5543|5/7289|3|0.001421|
|重入合约|code_only|89.3319|10/142|6|0.094019|
|重入合约|full|97.1903|0/142|0|0.000000|
|重入合约|no_ctx|93.6292|6/142|2|0.059798|
|重入合约|no_static|95.3519|5/142|1|0.028907|
|重入节点|code_only|97.5653|323/11806|6|0.032991|
|重入节点|full|99.7663|0/11806|0|0.000000|
|重入节点|no_ctx|99.1251|115/11806|4|0.011751|
|重入节点|no_static|99.7155|10/11806|3|0.001865|

逐折指标及改变比例见removal_folds.csv。nonSolidifi_changes.json保留全部重入32、访问控制20个正例，及任一条件下出现的非SolidiFI误报，包含文件、source SHA、节点身份及四种概率。这里的数量为HCG节点或合约文件，不是独立漏洞个数。

移除干预改变了训练后模型的输入条件，不等于重训后的组件消融。分类不变仍可能有概率变化或冗余补偿；分类变化也不单独证明该模态提供了额外、正确的漏洞语义；存在位置零还会重归一其余模态的门控权重，因此测量包含模态内容移除与融合比例变化的联合效应。原<0.1%规则按每个模型记录，不据此修改配置。

## 4. STATIC冗余探针

每任务STATIC可用行中取1比例在[1%,99%]的位；这是文档指定的全任务无漏洞标签筛选，属于传导式特征审计，不冒充纯归纳特征选择。标准化只在inner_train拟合。liblinear L2逻辑回归，C∈{0.01,0.1,1,10}，tol=1e-4、max_iter=1000、seed=1；按inner_val AUC选C，平局取较小C。不把inner_val并回训练；测试BA阈值0.5。单类别train/val不可估，单类别test的AUC/BA为null。所有位的逐折结果在本地probes目录，Git以SHA索引与生成命令归档。

|任务|输入|符合比例的位|至少一折可估|折均AUC≥0.95位|占可估位比例|所有折可估位|
|---|---|---:|---:|---:|---:|---:|
|访问控制合约|code|119|119|84|0.7059|119|
|访问控制合约|ctx|119|119|99|0.8319|119|
|访问控制节点|code|111|111|75|0.6757|97|
|访问控制节点|ctx|111|111|87|0.7838|97|
|重入合约|code|118|118|92|0.7797|117|
|重入合约|ctx|118|118|107|0.9068|117|
|重入节点|code|115|115|89|0.7739|110|
|重入节点|ctx|115|115|103|0.8957|110|

各A–N父组见redundancy_groups.csv；A1/D3等原子组在redundancy_bits.json保留。高AUC按该位可估折的等权均值判断，同时披露可估折数；不是把重复节点当独立样本。状态计数：{"ok": 6800, "outer_test_single_class_auc_undefined": 70, "not_estimable_inner_val_single_or_empty": 20}。
高可预测性支持表示冗余解释，但不证明目标漏洞信号已被模型有效利用；低线性可预测性也不能证明没有非线性冗余。

## 5. 非SolidiFI信号探针

仅两个节点任务的L-audit包含行，CODE/STATIC共有可用节点，固定文件折。C仍按inner_val AUC选择；BF1阈值在inner_val最大化，平局距0.5最近、再取更小阈值。空/单类别折不从outer_test借样本或调参。详细逐折AUC/BF1、阳性数、状态、阈值、C和预测在signal_results.json。

|任务|输入|有BF1折数/10|BF1折均 %|有AUC折数/10|AUC折均|
|---|---|---:|---:|---:|---:|
|重入节点|code|10/10|87.0563|10/10|0.9338|
|重入节点|static|10/10|89.2381|10/10|0.9727|
|重入节点|code_static|10/10|89.2381|10/10|0.9730|
|访问控制节点|code|9/10|15.8730|9/10|0.5804|
|访问控制节点|static|9/10|30.1852|9/10|0.7224|
|访问控制节点|code_static|9/10|15.4762|9/10|0.7829|

|任务|CODE+STATIC−CODE BF1平均差pp|有效配对折|AUC平均差|有效配对折|
|---|---:|---:|---:|---:|
|重入节点|2.1818|10/10|0.0392|10/10|
|访问控制节点|-0.3968|9/10|0.2024|9/10|

样本少，某些折没有足够正例，不能把可估子集的均值写成完整10折成功验证。BF1与AUC方向可能不同，不能挑其中更有利者。逐折差见signal_paired.csv，只有描述统计，无显著性检验。

## 6. 代码、验证与不变量

新增p6c_core.py、p6c_run.py、p6c_probes.py、p6c_report.py、p6c_finalize.py、p6c_parallel.py、两个仅报告修订入口和tests/test_p6c.py。冻结NodeSemAdapter、载体装配、模型构造与checkpoint_io直接复用；训练路径和DFG/作者源码零修改。

定向16项包含在NodeSem977项中，不重复计数；DFGv2 2653、原DDG/graph_utils223，合计3853通过、0失败/跳过、42条既有DGL/distutils及NetworkX弃用警告。8H load170项及354份冻结源码与生效修订一致。三份记录及NS_P6_REPORT只追加，旧字节前缀核验。

本次N-B成功best120份逐文件SHA核验并保留；S4g每次加载前核验文件SHA及tensor digest，binding与封存收据相符，full前向复现历史预测，干预前后参数摘要不变。S4未执行为已批准的缺失项；不补跑N-A，不更改旧availability。

## 7. 实际命令与存储

在原mando环境、项目根目录，设置PYTHONDONTWRITEBYTECODE=1、TREE_SITTER_LIB_DIR、OMP_NUM_THREADS=2、MKL_NUM_THREADS=2、OPENBLAS_NUM_THREADS=2。CPU命令另设CUDA_VISIBLE_DEVICES=''。

~~~bash
python -B -m scripts.node_sem.p6c_run prepare
python -B -m scripts.node_sem.p6c_run eval --only <plan中的job_id>  # 30个，GPU串行
CUDA_VISIBLE_DEVICES='' python -B -m scripts.node_sem.p6c_probes --task <task_id>  # 首次串行attempt，现场保留
CUDA_VISIBLE_DEVICES='' python -B -m scripts.node_sem.p6c_parallel prepare
CUDA_VISIBLE_DEVICES='' python -B -m scripts.node_sem.p6c_parallel run  # 经用户批准的29折调度修订
python -B -m scripts.node_sem.p6c_finalize_v2
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

以上生成命令拒绝覆盖；重现应指定新的--out，并重新封存而不是写入本批目录。本批未训练新权重、未重编码特征；CPU调度生成了只读特征缓存，缓存和逐行/逐折明细留WSL，用artifact_inventory.json记录路径、大小和SHA。Git只归档代码、计划、封存、收据、报告、紧凑汇总与索引，不改写历史。运行前共享Git目录为809223604字节（771.74 MiB）。

最终实验按用户安排在显存充足服务器开展；本机4GiB仅当前限制，服务器尚需实测并另建批次。不合并设备结果、不自动进入NS-P7、不启动新HGT训练、新seed或新模型。


报告拼装修订（2026-11-08，Codex）：首个报告入口因metrics和预测变化统计都含样本数n而报重复关键字错误。失败发生在写出汇总前，不涉及评估或探针。原入口、原plan/seal与finalization_binding保留；v2报告入口先断言两边n相同，再合并字段，对样本数不一致及意外重叠字段补回归。仅重新执行报告生成，未重跑任何模型或探针。报告修订绑定见reporting_revision.json。


CPU调度修订：用户批准保留首轮现场，复用已完成的访问控制节点fold0，其余29折并行执行。原plan/seal与p6c_core.logistic_probe不变；特征缓存逐位相同，调度入口输出与原函数逐项相同测试通过。旧4个串行CPU进程经明确授权终止，未完成的中间计算不进入结果；表中探针拟合次数仅指进入最终报告的已完成C候选。修订、原进程与文件SHA、日志在cpu_parallel_revision/，不称新seed重复或HGT续训。


## 89. NS-P6c2 适用节点探针修正（2026-11-08，Codex）

# NS-P6c2：适用节点冗余探针与非SolidiFI敏感性分析（Codex）

按适用节点计算，CODE折均AUC≥0.95的STATIC位数/可估位数为：访问控制合约 66/136（48.53%，合格136位）；访问控制节点 67/134（50.00%，合格137位）；重入合约 81/142（57.04%，合格142位）；重入节点 85/136（62.50%，合格137位）。当前探针较弱的语义父组（组内位的折均AUC中位数最低三组）为重入合约: H=0.8214, D=0.8641, M=0.9001；访问控制合约: H=0.7761, I=0.8771, D=0.8787；重入节点: H=0.8613, D=0.9023, I=0.9106；访问控制节点: H=0.8331, C=0.8678, D=0.8921。这些低值不能证明CODE中不存在该信息；不可估组也不能称为无法预测。只保留非SolidiFI语句/条件节点后，重入节点 static minus code：BF1 2.1429pp，AUC 0.0681（10/10折）；重入节点 code_static minus code：BF1 4.1429pp，AUC 0.0442（10/10折）；访问控制节点 static minus code：BF1 -1.8519pp，AUC 0.0485（9/10折）；访问控制节点 code_static minus code：BF1 -1.0582pp，AUC 0.0650（9/10折）。这是小样本、固定seed的描述性诊断，不能直接当作HGT增益或确定的因果结论。

原名original视图；CPU执行；新增HGT训练0、HGT模型加载0、GPU任务0。30个原文件折全部完成，12390个冗余探针结果、60个敏感性结果；实际完成48360个C候选逻辑回归拟合，属于诊断计算。

## 1. 审查修正与实现

原NS-P6c没有限定字段适用人群，节点种类与不适用位可抬高AUC；这是旧探针口径的遗漏。本轮逐字段读取冻结behavior_schema.applicable，与已封存facts.node_kind按row_key和文件、代码身份对齐。CODE与STATIC存在位取交集，在该人群内计算[1%,99%]门槛。CTX必须在同一人群可用，不能静默换样本。one-hot的not_applicable位在适用人群内不变时自然不合格；某些稀有语义在适用人群内则新变为合格。

主分析仅CODE。CTX来自同一套facts，结果只称编码保真度，不作为独立冗余证据。额外对照只含facts.node_kind独热和冻结syntax字段；不读名称、漏洞标签或其他STATIC字段。J组目标已直接包含在对照输入中，其高AUC是结构性结果；N组描述分析支持/未知性，不等于漏洞语义。

直接复用未修改的p6c_core.logistic_probe、split_indices、原折、C={0.01,0.1,1,10}、seed=1。标准化与模型只拟合inner_train，C/阈值只由inner_val选择，outer_test仅评分。单类别或空折仍保留不可估，不借测试数据。全任务适用人群的比例筛选使用无漏洞标签数据，属于传导式特征审计。

新代码仅p6c2_core.py、p6c2_run.py、p6c2_report.py、p6c2_finalize.py与tests/test_p6c2.py。旧ns_p6c产物、源代码、图、标签、特征、初值、N-A/N-B计划与结果全部只读。CPU特征缓存复用上一轮SHA核验的文件；新目录只保存种类、对照输入、计划与诊断结果。

## 2. CODE：旧全部行与新适用人群

高AUC按每个位可估折的等权均值≥0.95；比例以可估位为分母，同时列出合格位数。新旧合格集合不同，不能只比较一个百分比；old_new.csv列出全部父组/原子组，paired_groups.csv另给同位同折的变化。

|任务|旧高AUC/可估位|新高AUC/可估位|旧/新合格位|新AUC中位数|
|---|---:|---:|---:|---:|
|访问控制合约|84/119|66/136|119/136|0.9472|
|访问控制节点|75/111|67/134|111/137|0.9509|
|重入合约|92/118|81/142|118/142|0.9618|
|重入节点|89/115|85/136|115/137|0.9660|

|任务|父组|合格/可估位|高AUC位|AUC中位数|全部折可估位|
|---|---|---:|---:|---:|---:|
|访问控制合约|A|14/14|11|0.9885|14|
|访问控制合约|B|10/10|6|0.9721|10|
|访问控制合约|C|4/4|1|0.8967|4|
|访问控制合约|D|31/31|10|0.8787|30|
|访问控制合约|E|7/7|7|0.9970|7|
|访问控制合约|F|4/4|3|0.9840|4|
|访问控制合约|G|8/8|3|0.9214|8|
|访问控制合约|H|2/2|0|0.7761|2|
|访问控制合约|I|9/9|2|0.8771|9|
|访问控制合约|J|5/5|4|0.9926|5|
|访问控制合约|K|18/18|12|0.9955|17|
|访问控制合约|L|8/8|3|0.9331|8|
|访问控制合约|M|7/7|3|0.9267|6|
|访问控制合约|N|9/9|1|0.8215|3|
|访问控制节点|A|14/14|11|0.9917|12|
|访问控制节点|B|10/10|6|0.9583|8|
|访问控制节点|C|4/4|1|0.8678|4|
|访问控制节点|D|29/29|10|0.8921|21|
|访问控制节点|E|8/8|7|0.9966|7|
|访问控制节点|F|4/4|3|0.9854|4|
|访问控制节点|G|9/9|2|0.8960|8|
|访问控制节点|H|2/2|0|0.8331|0|
|访问控制节点|I|9/9|2|0.9275|7|
|访问控制节点|J|5/5|4|0.9817|4|
|访问控制节点|K|18/18|11|0.9903|12|
|访问控制节点|L|9/9|5|0.9527|6|
|访问控制节点|M|7/7|3|0.9385|3|
|访问控制节点|N|9/6|2|0.9150|3|
|重入合约|A|17/17|15|0.9957|17|
|重入合约|B|10/10|7|0.9716|10|
|重入合约|C|4/4|1|0.9327|4|
|重入合约|D|26/26|8|0.8641|26|
|重入合约|E|8/8|8|0.9975|8|
|重入合约|F|7/7|5|0.9760|7|
|重入合约|G|9/9|7|0.9680|9|
|重入合约|H|2/2|0|0.8214|1|
|重入合约|I|9/9|2|0.9105|8|
|重入合约|J|7/7|7|0.9892|7|
|重入合约|K|18/18|13|0.9994|18|
|重入合约|L|7/7|5|0.9530|7|
|重入合约|M|7/7|3|0.9001|7|
|重入合约|N|11/11|0|0.6971|7|
|重入节点|A|17/17|15|0.9971|17|
|重入节点|B|9/9|7|0.9657|9|
|重入节点|C|4/4|1|0.9440|4|
|重入节点|D|25/25|10|0.9023|21|
|重入节点|E|8/8|8|0.9976|8|
|重入节点|F|6/6|6|0.9820|6|
|重入节点|G|7/7|5|0.9553|6|
|重入节点|H|2/2|0|0.8613|0|
|重入节点|I|9/9|2|0.9106|7|
|重入节点|J|7/7|7|0.9876|7|
|重入节点|K|18/18|14|0.9982|14|
|重入节点|L|8/8|5|0.9636|7|
|重入节点|M|7/7|3|0.9191|5|
|重入节点|N|10/9|2|0.8806|2|

## 3. 节点/语法对照与CTX保真度

CODE减去对照使用同一位、同一折、两者均可估的AUC，先按位平均折，再汇总位；不把折或节点当作独立重复。完整父组差值见paired_groups.csv；全部逐折差值留本地产物并以SHA归档。

|任务|CODE−种类/语法 AUC差均值|匹配位数|匹配位折数|
|---|---:|---:|---:|
|访问控制合约|0.1669|136|660|
|访问控制节点|0.1738|134|1248|
|重入合约|0.1614|142|702|
|重入节点|0.1628|136|1264|

|任务|CTX高AUC位/可估位|CTX AUC中位数（由facts生成，仅编码保真度）|
|---|---:|---:|
|访问控制合约|87/136|0.9672|
|访问控制节点|80/134|0.9678|
|重入合约|105/142|0.9763|
|重入节点|102/136|0.9778|

## 4. 非SolidiFI：只含语句/条件的敏感性分析

|任务|原正例种类分布|原/限定正例数|原/限定节点数|
|---|---|---:|---:|
|访问控制节点|condition:7, function:8, statement:5|20/12|264/147|
|重入节点|condition:24, function:1, statement:7|32/31|1051/635|

|任务|人群|输入|BF1均值%|BF1可估折|AUC均值|AUC可估折|
|---|---|---|---:|---:|---:|---:|
|重入节点|all_nodes|code|87.0563|10/10|0.9338|10/10|
|重入节点|all_nodes|static|89.2381|10/10|0.9727|10/10|
|重入节点|all_nodes|code_static|89.2381|10/10|0.9730|10/10|
|重入节点|statement_condition|code|86.0952|10/10|0.9262|10/10|
|重入节点|statement_condition|static|88.2381|10/10|0.9943|10/10|
|重入节点|statement_condition|code_static|90.2381|10/10|0.9704|10/10|
|访问控制节点|all_nodes|code|15.8730|9/10|0.5804|9/10|
|访问控制节点|all_nodes|static|30.1852|9/10|0.7224|9/10|
|访问控制节点|all_nodes|code_static|15.4762|9/10|0.7829|9/10|
|访问控制节点|statement_condition|code|7.4074|9/10|0.5233|8/10|
|访问控制节点|statement_condition|static|5.5556|9/10|0.5718|8/10|
|访问控制节点|statement_condition|code_static|6.3492|9/10|0.5882|8/10|

两种人群的节点总数和正例数不同，这是敏感性分析，不是对相同样本的新增模型收益。不删除困难文件、不调整标签或文件折。按inner_val AUC选C，再在inner_val选BF1阈值；AUC与BF1可能方向不同，二者均保留，不选更有利的指标。原分析从NS-P6c收据只读引用，未重算。

## 5. 验证、限制与下一步

3973项测试通过，0失败，42条既有弃用警告；新增测试覆盖全部字段的适用范围、比例计算、源码身份、对照列边界、拟合/选择隔离、节点种类混杂反例、汇总分母与配对身份。
计划和来源SHA在执行前封存；每折有输入划分摘要、独立收据和不可估原因。旧354份DFG/作者运行源代码与8H生效修订继续核验。文档只追加，doc_check --expect-cjk通过后提交。

不把CTX可预测STATIC写成独立的冗余证明，不把较低线性AUC写成信息不存在。小幅移除敏感性也不能直接证明模型未使用STATIC；尺度差异与训练样本构成仍是待验证假设。本轮不改变STATIC尺度、匿名化视图、模型融合、训练损失或数据配比。NS-P7继续暂缓。

最终实验按用户安排在显存充足服务器另建批次；本机4GiB仅当前开发限制。本轮为CPU诊断，不受该显存限制，不混合本机与服务器结果。

## 6. 命令与归档

使用原mando环境，设置PYTHONDONTWRITEBYTECODE=1、TREE_SITTER_LIB_DIR、OMP_NUM_THREADS=2、MKL_NUM_THREADS=2、OPENBLAS_NUM_THREADS=2、CUDA_VISIBLE_DEVICES=''。

~~~bash
python -B -m scripts.node_sem.p6c2_run prepare
python -B -u -m scripts.node_sem.p6c2_run run
python -B -m scripts.node_sem.p6c2_finalize
python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

排他创建artifacts/ns_p6c2；重复运行须另设--out并重新封存。CPU 12进程仅改变调度。失败保留并停止，不自动重试。Git仅归档代码、计划、报告、紧凑表格、收据与SHA索引；逐行预测、对照数组、逐位候选明细留WSL，不上传权重或大缓存。运行中追加的日志不纳入结果身份清单；测试日志由tests_final单独绑定。报告入口在首次执行前收紧了这项归档规则，原源码与绑定保留在checks/finalizer_before_inventory_fix.py及reporting_binding.json，新绑定为reporting_binding_v2.json。


## 90. 2026-11-08 NS-P7 实施与选择记录（Codex）

# NS-P7：LLM 行为描述本机试点报告

50个函数试点已经完成，但没有通过预先封存的语义一致性门槛。当前不能进入全量describe/judge生成、教师向量或学生训练。教师向量能否被CTX+STATIC重建、是否提供超出STATIC的信号，本轮尚无结果：这些只读诊断位于试点通过后的阶段，未执行。

## 1. 本轮实际范围与输入

执行2026-11-08读取的PROMPTS r23 §5.1、§5.10。文档只有NS-P7，无单独NS-P7A；用户请求中的NS-P6按已完成阶段的旧模板文本处理。本轮按NS-P7第4节在50函数试点后停止。

facts来自CURRENT的accepted_attempt4，行身份来自text_v1原名视图。四任务共384个文件实例、254个唯一源码SHA；12,285个任务函数实例对应7,670个唯一源码函数，去重为4,485个提示。没有超过120行的真实函数；分段逻辑由合成测试验证。

原图、作者标签、文件折、CODE/CTX/STATIC、HGT和既有训练配置均未改变。按r23仅在LLM提示层将非保留标识符改成a1、a2等；原名保留在本地prompt_map，不切换实验特征视图。保留名表仍沿用NS-P2，因此如balance/value等保留拼写不改。原名双射还原、AST精确对齐及标签/坐标扰动测试通过。

## 2. 资产、环境和执行

使用Qwen/Qwen2.5-Coder-3B-Instruct-GGUF的Q4_K_M。revision为f74adce6aa16316c625447af059dbebe4983757c；GGUF为2,104,932,800字节，SHA256为724fb256bec1ff062b2f65e4569e871ad2e95ab2a3989723d1769c54294730b7。许可证、模型卡和BGE原登记摘要均已核验。模型与大产物只保存在WSL项目目录，不进入Git。

用户明确批准下载模型及安装必要推理后端。只在nodesem新增llama-cpp-python 0.3.19和diskcache 5.6.3；CUDA12运行库、cuBLAS安装到本批独立backend_runtime目录，通过单进程LD_LIBRARY_PATH接入。所有原有nodesem包版本不变，mando及现有PyTorch均未改动。首次wheel下载HTTP504、初次导入缺少CUDA12库的记录保留；均发生在正式试点前，没有失败后偷偷换模型或重跑试点。

资产登记最初版本保留为预检记录；v2将CUDA后端发现也置于既有.training.lock内。正式试点仅使用v2资产seal。temperature=0、top_k=1、seed=0、n_ctx=4096、n_gpu_layers=-1、n_batch=128、n_threads=4、max_tokens=2048、repeat_penalty=1.0，JSON schema约束。所有输入最长2,472 token，中位数396，50次实际prompt token数与预检逐条一致。超出完成预算时不得截断语义后伪装成功；本次没有触发格式重试。

试点由setsid独立进程执行，15秒心跳，GPU锁与HGT互斥，启动前核验交流供电、自动睡眠和休眠计时均关闭。50次生成全部完成，JSON重试0次，OOM/运行异常0次，总墙钟约242.35秒；每单元平均4.776秒。输入19,580 token、输出6,627 token。

运行前空闲显存3,418MiB，运行中一次采样空闲861MiB、已用3,115MiB；未持续采样，不能把该值称作峰值。较小上下文的llama警告属于固定4096相对模型训练窗口32768的提示；词表预检的n_ctx_train=0警告不表示真实提示溢出，实际usage与预检一致。

## 3. 固定样本与通过门槛

seed=1，四任务分层：两个合约任务各6个非SolidiFI+6个SolidiFI；两个节点任务各7+6，总计26个非SolidiFI、24个SolidiFI。包含10个有非SolidiFI正例节点的函数；抽样前核验访问控制20、重入32个原有正例节点身份。标签只用于抽样，未进入提示或后处理的事实比较。

|验收项|结果|预定要求|结论|
|---|---:|---:|---|
|JSON解析成功|50/50，100%|≥95%|通过|
|可核验节点faithfulness中位数|0.6667|≥0.7|未通过|
|全部目标节点faithfulness≥0.5|80/123，65.04%|≥80%|未通过|
|描述黑名单命中（语句节点）|2/123，1.63%|≤5%|通过|
|external_call声明与事实一致|9/12，75.00%|≥80%|未通过|
|state_update声明与事实一致|34/47，72.34%|≥80%|未通过|

123个语句/条件目标中112个可核验，11个facts unknown。按用户批准：unknown保留、faithfulness为null、存在位0，并计入“未达到0.5”的总分母；中位数只在可核验节点计算。另有49个可投影函数节点，其中48个intent有效；第50个源码函数没有对应的函数级HCG目标，未新增节点。

role门槛按用户批准采用“可核验且模型声称该角色”的准确比例，同时报告召回率与unknown。external_call召回9/26=34.62%，state_update召回34/35=97.14%；没有可核验预测不能自动通过。分层语句有效率：SolidiFI 41/60，非SolidiFI 39/63；两组faithfulness中位数均0.6667。原始三份完整提示/响应样例保留在pilot_report.json。

## 4. 具体问题与结论边界

真实样例包括：将uint256 c = a / b这样的局部计算归为state_update；外部调用描述未列出实际读取的金额/目标；把对象成员调用说成事件或状态更新；buggy_50的若干摘要对应到错误的目标行。部分reads/writes使用下标或成员路径，而封存事实使用抽象变量根，现有Jaccard并不是完整别名等价判定。因此数值是与当前静态参考的一致性，不是人工判定的绝对语义正确率。

试点有2个源码行分别对应2个HCG节点，严格保留一行到多个节点的映射；同一行摘要会分别接受各节点事实检查，未按最近行号猜测或新增表达式节点。函数内提示没有所有被调函数、继承和类型定义，不能要求模型凭空恢复缺失上下文。

发现一处本轮报告代码问题：原access_check诊断用guards（保护本节点的条件）代替了self_condition（本句的条件），原0/26不得解释成LLM的授权检查识别准确率。该项不在通过门槛中，其他门槛和本轮未通过结论不受影响。
只读修订已准备并通过4个反例测试，当前尚待用户确认；未替换原报告或在真实样本应用该修订。

## 5. 已确认的调整与尚未执行的建议

本轮批准并记录了：必要后端安装；role一致率固定分母并公开召回/缺失/unknown；未知静态事实不冒充空集合且保守计入门槛。独立GGUF登记入口复用原资产校验，不改旧asset_registry.py，从而保持旧CODE/CTX/BGE产物的实现SHA有效。

建议下一轮先统一读写名称的抽象口径和role含义，特别是持久状态写与局部赋值的区别，再决定是否在服务器改用更大的模型。需另建模板版本和新试点，不能覆盖本批或下调门槛。当前没有证据支持直接进行全量教师生成或学生训练。

另有两个后续设计问题仅列出、不自动修改：judge_v1按文档原文保留了“never assess security”，却又允许security_note；且当前教师编码公式不包含security_note，不能把该对照解释为直接输入判断文本的收益。未来执行judge对照前应先确认其含义。函数/状态提示缺少部分调用定义和旧式构造函数的合约名关联，单纯扩大模型无法保证弥补这些信息。

按describe试点吞吐粗略外推4,485个唯一提示约5.95小时；judge只能暂用同速参考，约另5.95小时，实际可能因多输出字段更慢。分层试点不是按全量token加权抽样，此估计不是运行承诺，也不是已获全量授权。

## 6. 完成项、未完成项与测试

已实现并运行：源代码提示对齐/局部编号、完整模板与缓存身份、独立资产登记、固定抽样与seal、离线GPU生成/心跳/一次JSON重试、后处理、保守忠实性与试点报告。原实现和旧运行产物保留。

按失败停止规则，尚未执行全量describe/judge、教师384维BGE编码、教师冗余/信号探针、HGT或学生训练；也未接入S5–S8。teacher_encode与完整教师诊断的后续接入留待新的方案与授权，不能称为已完成全部NS-P7或证明教师有增益。

3993项最终测试通过，0失败、0跳过；42条既有弃用警告（DGL/distutils、NetworkX gpickle等）。NodeSem 1117、DFG v2 2653、原DDG/graph_utils 223。8H只读load及354份运行源码哈希一致。新增测试20项覆盖提示不变性、分段、精确映射、格式重试、缓存篡改、黑名单、成员路径不混同、unknown分母、固定抽样及诊断反例。

## 7. 已执行命令与产物

mando环境运行（CUDA_VISIBLE_DEVICES为空，TREE_SITTER_LIB_DIR沿用现有路径）：

~~~bash
python -B -m scripts.node_sem.llm_inputs --out scripts/node_sem/artifacts/llm_v1/inputs --asset-sha 724fb256bec1ff062b2f65e4569e871ad2e95ab2a3989723d1769c54294730b7 --parameters scripts/node_sem/artifacts/llm_v1/parameters.json
python -B -m scripts.node_sem.llm_pilot prepare --inputs scripts/node_sem/artifacts/llm_v1/inputs/manifest.json --assets scripts/node_sem/artifacts/llm_v1/llm_assets_v2.json --power scripts/node_sem/artifacts/llm_v1/power_check.json --approval scripts/node_sem/artifacts/llm_v1/authorization.json --out scripts/node_sem/artifacts/llm_v1/pilot_plan.json
python -B -m scripts.node_sem.llm_pilot report --plan scripts/node_sem/artifacts/llm_v1/pilot_plan.json --run scripts/node_sem/artifacts/llm_v1/pilot_run1 --out scripts/node_sem/artifacts/llm_v1/pilot_report
python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

nodesem环境设置本批独立CUDA库的LD_LIBRARY_PATH，实际完整命令与PID见launch.json；离线入口为：

~~~bash
python -s -B scripts/node_sem/offline/llm_describe.py --plan scripts/node_sem/artifacts/llm_v1/pilot_plan.json --assets scripts/node_sem/artifacts/llm_v1/llm_assets_v2.json --out scripts/node_sem/artifacts/llm_v1/pilot_run1 --cache-dir scripts/node_sem/artifacts/llm_v1/cache/describe_v1
~~~

以上是已执行命令记录，目标目录排他创建。不要原样重复执行或复写旧目录；当前门槛未通过，不自动启动新尝试。只读报告来自既有缓存，格式重试之外没有自动重试。

Git仅提交代码、报告、计划、资产引用、紧凑结果与SHA索引；模型、wheel、CUDA库、完整提示/原始响应缓存和逐行教师文本留在WSL。三份交接/训练变化/进度文档按原格式只追加，UTF-8及doc_check --expect-cjk通过后提交；本轮不push。

## 8. 后续资源安排

最终正式实验按用户安排将在显存充足的服务器另建批次；当前4GiB仅本地开发条件，不能据此判断方案的最终资源上限。此次GPU推理完成，停止原因是预定语义验收未通过。服务器上的数值与本机试点分别记录。


## 91. 2026-11-08 NS-P7b 实施与选择记录（Codex）

# NS-P7b：修正度量与模板后的第二次试点

第二次50函数试点已完成，未通过预先封存门槛。按PROMPTS r24，无论结果如何均在此停止；未执行全量生成、judge生成、教师向量编码、HGT或学生训练。第一次试点的未通过结论及全部产物保持不变。

## 1. 版本、范围和来源

基于node-sem@3c084f7ca77e7a76d85a186b39e48e91f03b9db8，先ff-only同步并阅读共享上下文§5.1、NS-P7b §5.10b和§5R审查。本轮新增llm_protocol_v2、llm_inputs_v2、llm_cache_v2、llm_post_v2、llm_pilot_v2及独立offline v2入口；旧模块不改。三份文档只追加。模型继续使用已封存Qwen2.5-Coder-3B-Instruct Q4_K_M（revision f74adce6aa16316c625447af059dbebe4983757c），后端、CUDA库和全部推理参数不变，没有安装或下载新模型。

输出位于scripts/node_sem/artifacts/llm_v2，metrics_contract.json先于旧响应重算及新生成封存；新pilot_plan和seal绑定模板、度量、源码、输入、抽样、电源及旧资产seal。第1轮不改判，事后重算与新试点分别存放。

## 2. 按文档执行的修正

两侧读写表达式统一为根标识符，下标内的变量/环境量另计读取；msg.sender与msg.value等保持不同原子。沿用冻结L3的别名关系：now→block.timestamp、msg.gas→gasleft、address(this).balance→this.balance、block.blockhash→blockhash。未知或损坏路径保留原声明，不猜成已知变量；这不是新的状态/别名分析。

external布尔作为外部调用主指标，external_call/value_transfer角色并集作辅助指标；state_update对照状态写；access_check改查本句self_condition，有已确认相等约束的析取也适用。保护后续语句的guards不再被当成本句检查；不透明条件保持unknown。忠实性仍为读/写Jaccard和external一致性的三项平均；unknown仍为null、存在位0且保守计入全部节点分母。

describe_v2逐字加入文档规则6–9，并增加共享编号的contract头，保留旧式构造函数与合约名的相同/不同关系。judge_v2删除禁止安全判断的开场冲突，登记security_note字段及包含note的教师文本公式；本轮没有运行judge或编码。规则和SHA见metrics_contract.json。

## 3. 第一次响应的事后诊断

这部分仅重算已有50份响应，不构成第一次试点通过。相同节点中36项得分上升、1项下降；涉及下标路径35项，其他成员/环境根2项。逐条旧/新集合、分量及原因在posthoc_v1/change_decomposition.json。

忠实性中位数0.6667→0.8333，≥0.5为80/123→102/123；外部调用改用bool后召回9/26→18/26，精确率仍75%，角色并集精确率72%。状态写精确率仍34/47=72.34%。原access_check的0/26使用了错误字段；本句参考下为11/21=52.38%，另5个声明为unknown，不将原0%解释为模型能力。

下降项buggy_48（重入合约，源码SHA 1eacdda7fa2de58517083454d8de92932b7a0dec0eccfa1ac3a3081c085bf887）原本错误声称写balances[msg.sender]；归一同时补入msg.sender读取后，读集合也被扣分，0.6667→0.5。这说明修正并非单向抬分。

## 4. 第二次抽样、资源与结果

抽样seed=2，LLM生成仍seed=0；50个不同源码函数；26非SolidiFI、24 SolidiFI，满足至少10个非SolidiFI正例所在函数。按去注释、等长空白替换后的原函数UTF-8字节SHA排除第一次函数；不仅跨任务排除，也排除跨文件相同函数。实际重叠0，未使用文档允许的正例不足回退；无需换seed、删难例或重抽。四任务各12/13函数，完整分层及五个完整样例（至少两个非SolidiFI正例函数）见pilot_report.json。

384个文件实例、254个唯一源码SHA、7,670个唯一源码函数仍形成4,485个唯一提示；图/facts/text来源和所有节点身份与v1相同。全体提示最长2,617 token，中位542，均小于4096；50份响应的首轮实际prompt token与预检逐一相同。

推理墙钟402.17秒，均值7.976秒/函数，JSON重试1次；输入26390、输出11190 token。启动前GPU空闲3411 MiB；该值是启动读数，不是运行峰值。GPU锁、独立后台进程和15秒心跳沿用旧入口；没有自动错误重试。

|指标|第1轮原指标|第1轮事后重算|第2轮预定指标|门槛|
|---|---:|---:|---:|---:|
|解析成功率|100.00%|100.00%|98.00%|≥95%|
|忠实性中位数|0.6667|0.8333|1.0000|≥0.7|
|全部节点忠实性≥0.5|65.04%|82.93%|70.00%|≥80%|
|描述黑名单比例|1.63%|1.63%|4.00%|≤5%|
|外部调用精确率|75.00%（单role）|75.00%（bool）|66.67%（bool）|≥80%|
|状态写精确率|72.34%|72.34%|70.00%|≥80%|

第2轮未通过项：faithfulness_ge_half、external_call、state_update。两轮样本不同且模板不同，跨轮差异不能当作配对提升或单独的模板因果效应。

|角色指标|精确率|召回率|可核验声称数|unknown声称数|
|---|---:|---:|---:|---:|
|external_call|66.67%|77.78%|21|0|
|external_role|72.22%|72.22%|18|0|
|state_update|70.00%|97.67%|60|3|
|access_check|36.67%|100.00%|30|4|

|语料层|目标节点|可核验|忠实性中位数|有效描述|
|---|---:|---:|---:|---:|
|solidifi|76|58|1.0000|55|
|non_solidifi|74|56|0.8333|50|

所有指标针对冻结静态参考，而非人工完整语义真值；真实模型遗漏、根变量抽象、分析unknown和一行多个HCG节点的限制分别保留。分层与新/重叠样本单独统计，未用有效描述过滤来缩小门槛分母。

本次35个目标的静态读写事实不可核验：32个DFG unknown、3个facts.node_kind=other而读写组不适用；另有1个模型漏行，所以实际取得忠实性分数114/150。仅由静态参考决定的理论最高比例为115/150=76.67%，已低于80%门槛。这是当前固定样本与保守unknown规则的可达到性限制；更大LLM本身不能消除静态unknown。本轮不删样本、不改门槛、不改判。下一批应先经用户确认如何分别衡量可核验覆盖与有参考时的描述质量，再封存新的规则。

具体错误：to.call.value(amount); 只是调用配置而未执行后续调用，模型仍描述为转账（如重入buggy_18/25/45）；return true、return a - b及uint free = 1等被标为state_update；throw被声明为外部调用。完整节点、源码SHA、原句、模型输出和参考事实见pilot_report/error_evidence.json，共7个可核验external误报、18个state_update误报、9个低于0.5的节点（类别可重叠）。这些错误与静态unknown分别统计。

另1个接口声明函数（重入合约buggy_23，源码SHA 0ea2e8d84a5c1f18db073809e603c2c5743af4f0f139dd613c168982b339fa56）没有目标语句，模型两次都耗尽2048输出token而JSON不完整，按规则记parse_failed，无第三次重试。该项耗时约149.29秒，已纳入总耗时和98%解析成功率；约9.94小时的全量粗略外推因少量长尾而不稳定。

## 5. 独立思考与后续边界

发现文档规则8的最后一句“同合约函数调用不是外部调用”过宽：this.f()仍是外部消息调用。全量候选有2个此类提示，本次固定50函数中0个；本轮按要求保留已登记逐字模板，将该边界记录为未来全量前需确认的修正，不临时改模板。函数提示也不能提供完整继承/被调函数/类型定义，模型输出只能按现有上下文审查。

第二次仍未通过；本机不继续调整模板或更换样本。建议下一阶段在服务器上评估更大的代码模型，并先确认模板与静态参考的剩余边界；须另建计划，不能覆盖本批。

最终正式实验按用户安排将在显存充足的服务器运行并另建批次；当前RTX3050 4GiB只限制本机开发。此次未通过时，应与语义门槛及样本证据联系，不能归因于未发生的OOM，也不能据此认定DFG或LLM整条路线无效。

## 6. 测试与验收

4033通过、0失败、0跳过；42条既有弃用警告。NodeSem 1157，DFG v2 2653，原DDG/graph_utils 223。新测试40项包含路径正反例、角色双指标、自身检查与受保护语句区别、旧式构造函数名、改名/标签扰动、分段、重试和缓存篡改、抽样重叠限制。

8H只读load通过、354份冻结源码SHA一致；旧llm_v1的256份产物及9个实现文件逐一哈希不变。输入身份核验通过；旧plan/seal/报告未改。中文doc_check对新报告及三份文档追加部分强制expect-cjk。

~~~bash
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

真实输入命令见inputs_execution.json；GPU命令、独立CUDA库路径和PID见launch.json；计划pilot_plan.json、模板/度量metrics_contract.json、旧响应重算posthoc_v1/、新结果pilot_report/、逐节点CSV与验收记录finalization/。目录排他创建，不原样重复运行；这不是全量授权。

Git仅保存新增代码、模板、计划、报告、紧凑结果和SHA索引；模型、运行库、安装包、完整提示和响应缓存继续留在WSL。未进入NS-P8，本轮不push。


## NS-P7c 全量执行准备与继续记录（Codex，2026-11-08；进行中）

## 2026-11-08 NS-P7c 全量执行中（修改 AI：Codex）

按 PROMPTS r26 和用户“暂时继续当前的训练”的指令，继续现有 NS-P7c 批次，保留当前分组内外层划分、L-audit 和原名主输入设置。当前 GPU 工作为冻结 3B LLM 的 describe_v2 推理，不是 HGT 或 LLM 参数训练。两次试点未通过的结论保持，用户知情后决定全量运行。

独立后台生成 PID 718695；后续控制器 PID 719581 等待生成正常结束，再串行完成后处理、BGE 教师向量编码、CPU 岭回归与逻辑回归诊断和报告。失败停止，不自动重试、不进入 NS-P8a。当前尚未完成全量结果，不提前报告诊断分数。

本轮回归：NodeSem 1190、DFG v2 2653、旧 DDG/graph_utils 223，共4066项通过；8H只读装载与354份冻结源码核验通过。用户已批准岭回归alpha网格和逐任务teacher.npz/manifest＋总索引的接入方式。最终实验将在显存充足服务器另建批次，本机RTX3050 4GiB是当前开发限制。

实施与选择：

- 基于 node-sem@05bff064，先读更新后的共享上下文与 NS-P7c；历史 llm_v1/llm_v2 保留原文件，504份历史实验文件列入SHA清单，模型与后端继续用原资产seal。
- 4485个唯一提示中284个无函数体且无目标的单元跳过，47个旧同模板有效响应只读复用，需新增4154次推理。优先重入节点相关单元；temperature0/top_k1/seed0/n_ctx4096/max_tokens2048/一次JSON格式重试保持。生成程序、输入、资产、授权与电源检查已独立封存。
- 准备阶段首次尝试在构造函数/modifier片段的独立解析上失败，尚未加载模型；现场 llm_v3_setup_attempt1 保留。仅为函数体判定增加合约语法容器，真实提示文本不变；1064个裸片段解析不适配的实例在容器中可解析。
- 教师存在规则按r26：静态参考unknown且描述有效的行允许存在，同时标unverified；已核验且忠实性<0.5仍缺失。输出仅summary＋function_intent，不编码role字段，同时保留旧存在规则的统计数字。
- 用户批准：旧NS-P6c2没有岭回归alpha网格，现预先固定{0.01,0.1,1,10}；仅inner_train标准化/拟合和计算同类型教师均值，inner_val平均余弦选alpha，outer_test只评分。训练未见类型单列不可估，并给出共同可估节点上的对照。
- 用户批准：carrier每份manifest只允许一个task_id，四个任务F3行集合不同，故 teacher/<task>/teacher.npz 与各自manifest分别保存，另有总索引；384维＋存在位，G0/G3R共用，不改载体或训练配置。
- 已验证四个任务F3与旧诊断缓存行身份和顺序，教师后处理对真实历史响应可运行；BGE本地CPU接口及两次编码逐位一致的快速检查通过。正式全量BGE编码仍等待LLM生成完成，不能把该接口检查当作全量向量验收。
- 新的后续控制器 pipeline/plan.json 独立绑定18个实现文件与各阶段命令；生成期间不改已封存代码，后续GPU编码要等生成进程结束并获得同一GPU锁。CPU诊断只拟合预定探针，不启动HGT或学生训练。
- 完整测试：1190＋2653＋223＝4066项通过，42条既有弃用警告；33项本轮定向测试已包含在全量结果中，不重复累计。原NodeSem1185项中途记录保留，最终日志为regressions/nodesem_final.log。
- 本轮尚未完成：全量生成、四份教师向量、30折可重建性及节点非SolidiFI信号诊断、最终报告与本地提交。当前没有推送GitHub，没有自动启动NS-P8a。

进度证据：scripts/node_sem/artifacts/llm_v3/run1/heartbeat.json；阶段接续证据：pipeline/heartbeat.json、pipeline/plan.json；运行解释器、命令与PID分别见launch.json和pipeline/launch.json。


## 92. 2026-11-08 NS-P7c 实施与选择记录（Codex）

# NS-P7c：当前3B模型全量描述、无role教师向量与必要诊断

access_control_contract 岭回归余弦 0.8790 / 同类型均值 0.8181；access_control_node 岭回归余弦 0.8772 / 同类型均值 0.8298；reentrancy_contract 岭回归余弦 0.8784 / 同类型均值 0.8162；reentrancy_node 岭回归余弦 0.8854 / 同类型均值 0.8254。access_control_node STATIC+TEACHER−STATIC：BF1 1.4815pp，AUC 0.0730；reentrancy_node STATIC+TEACHER−STATIC：BF1 2.7143pp，AUC -0.0196。两次50函数试点均未通过；本次全量运行是用户在知情后按PROMPTS r26作出的决定，不改写旧结论。

## 1. 范围与实际改动

基于node-sem@05bff064d991ed2c8a8f4f30f1b8006f26a08d34，读取最新共享上下文及NS-P7c。使用原describe_v2、Qwen2.5-Coder-3B-Instruct Q4_K_M及已封存参数，未更换模型或下载新权重；不运行judge、不训练HGT或学生。本轮CPU岭回归和逻辑回归拟合只用于诊断。
新增llm_full、offline/llm_full调度，llm_teacher后处理，teacher_vectors、offline/teacher_encode，teacher_diagnostics、p7c_diagnostics、p7c_report和必要测试。旧模板、LLM试点、DFG、HGT、图、标签、特征与划分保持不变。

## 2. 全量生成与教师覆盖

4,485个唯一提示逐个有收据；无函数体且无语句目标的单元跳过，有函数体但无目标仍生成函数意图。重入节点优先；历史同模板响应按SHA只读复用。后台进程独立于对话与网络，15秒心跳，整体解析失败率按已完成推理单元计算、排除跳过项；超过5%停止。其他执行或输入完整性错误也停止，不自动重试。
最终单元状态：{"ok": 4197, "parse_failed": 4, "skipped_no_body": 284}。本轮生成阶段墙钟 7.45 小时。
教师只编码summary与function_intent，不把role字段拼入文本；这只适用于当前3B模型。静态参考未知但描述有效的节点保留并标unverified，已核验忠实性<0.5或黑名单描述仍缺失。unverified不代表已证明正确；自由摘要与函数意图没有被读写集合检查完整验证。

|任务|全部行|教师存在|旧规则存在|unverified语句|可核验语句中≥0.5|
|---|---:|---:|---:|---:|---:|
|access_control_contract|13693|10232|8927|1454|91.0299%|
|access_control_node|7892|6140|5660|588|92.9195%|
|reentrancy_contract|18610|12397|11404|1134|90.1062%|
|reentrancy_node|12223|7918|7533|493|90.9839%|

解析、黑名单、忠实性、unverified与role精确率/召回率的SolidiFI/非SolidiFI分层详见finalization/quality.json；本轮不以role质量作为继续生成的门槛。去掉role字段不能保证自然语言summary不再包含相同的错误判断。

## 3. 编码与载体

复用已登记BAAI/bge-small-en-v1.5（revision 5c38ec7c405ec4b44b94cc5a9bb96e735b38267a），本地加载、冻结、384维、归一化，两遍编码逐位一致。每任务F3全集按身份和顺序对应，缺失写零向量＋存在位0；G0/G3R共用该模态。TEACHER在原FeatureSpec白名单已存在，本轮验证384＋1布局，不新增训练配置。

## 4. 两项诊断与解释边界

全部30折逐任务报告；岭回归仅在教师/CTX/STATIC存在的节点拟合，标准化与拟合只用inner_train，inner_val平均余弦选择alpha={0.01,0.1,1,10}，outer_test仅评分。同类型均值只用inner_train；训练未见节点类型单列不可估，同时给出共同可估节点上的岭回归结果。
非SolidiFI信号只用原语句/条件节点集合，两个特征对照样本一致；教师缺失用零向量及存在位表示，不删除困难节点。C={0.01,0.1,1,10}、seed1及逻辑回归算法沿用NS-P6c2，inner_val选C和阈值；空或单类别划分按原规则不可估。合约任务没有相应节点标签终点，因此仅做可重建性诊断。
|任务|岭回归余弦|同类型均值余弦|共同可估节点岭回归余弦|未见类型节点|
|---|---:|---:|---:|---:|
|access_control_contract|0.8790|0.8181|0.8790|1|
|access_control_node|0.8772|0.8298|0.8773|4|
|reentrancy_contract|0.8784|0.8162|0.8784|1|
|reentrancy_node|0.8854|0.8254|0.8855|1|

|任务|STATIC BF1|STATIC+TEACHER BF1|差值pp|STATIC AUC|STATIC+TEACHER AUC|BF1/AUC可估折|
|---|---:|---:|---:|---:|---:|---:|
|access_control_node|5.5556|7.0370|1.4815|0.5718|0.6448|9/8|
|reentrancy_node|88.2381|90.9524|2.7143|0.9943|0.9747|10/10|

以上为等权可估折均值，完整逐折、缺失与配对差值在finalization/results.json、folds.csv。它们是冻结划分上的描述性CPU诊断，不是HGT收益或新增独立数据集的泛化证明。高余弦说明线性可预测程度高，不能严格推出学生不可能改善下游优化；高均值基线也提示嵌入共性方向的影响。

## 5. 实施选择、失败与限制

用户批准两项接入澄清：(1)旧NS-P6c2没有岭回归网格，本轮预先固定alpha和无泄漏规则；(2)carrier要求每份manifest唯一task_id，故teacher/<task>/teacher.npz逐任务保存并提供总索引，未修改载体。
封存前第一次准备因构造函数/modifier片段脱离合约上下文解析失败；保留llm_v3_setup_attempt1/failure.json，尚未加载模型或生成响应。只在判断函数体时增加语法容器，真实提示字节不变；1,064个该类函数实例在容器中均可解析，修复后完成准备。
保留describe_v2第8条this.f()已知边界、external只能布尔导致unknown表达受限、单角色和根变量抽象限制；按本轮明确要求不改模板。函数意图和摘要仍可能错误，移除role并不等于解决全部语义错误。
最终实验将在显存充足的服务器另建批次；本机RTX3050 4GiB只限制当前开发。本轮不自动更换更大模型、不自动进入NS-P8a。

## 6. 测试与实际命令

测试：4066通过。各套日志摘要：["1190 passed, 4 warnings in 22.57s", "2653 passed, 9 warnings in 172.59s (0:02:52)", "223 passed, 29 warnings in 3.71s"]。
旧实验记录SHA核验数量：504；8H只读装载与冻结源码核验通过，详见frozen_audit.json。模型/后端继续按原资产seal核验。

~~~bash
python -B -m scripts.node_sem.llm_full prepare
python -B -m scripts.node_sem.llm_full seal
python -s -B scripts/node_sem/offline/llm_full.py --out scripts/node_sem/artifacts/llm_v3
python -B -m scripts.node_sem.llm_teacher --out scripts/node_sem/artifacts/llm_v3
python -s -B scripts/node_sem/offline/teacher_encode.py --out scripts/node_sem/artifacts/llm_v3
python -B -m scripts.node_sem.p7c_diagnostics prepare
python -B -m scripts.node_sem.p7c_diagnostics run
~~~

实际解释器、环境、PID和命令见launch.json与后续阶段执行记录；已存在目录拒绝覆盖，以上不是可原地重复执行的命令。Git仅归档代码、计划、报告、紧凑统计和SHA索引；权重、完整响应、向量留在WSL。


## 93. 2026-11-08 NS-P8a N-C1准备与实施选择（Codex）

# NS-P8a：N-C1 准备、初始化核验与封存报告

日期：2026-11-08（America/New_York）；执行与修改：Codex。依据 PROMPTS.md r27（Git b357441b）及用户批准的两项澄清。

**当前状态：准备通过、计划已封存，正式训练 0/30；等待独立训练授权。** 本批是本机 RTX3050 的 3B 教师向量先导实验。S6 的分数和是否继续 NS-P8b 均尚不可判定，不能以 NS-P7c 的逻辑回归结果替代。

## 1. 实验范围与冻结内容

N-C1 使用原名 S4（CODE＋CTX＋STATIC）增加 TEACHER，融合为 concat，仅 G3R，单个原固定 seed。30 次拟合按下表顺序执行。原图、节点、标签、分组划分、L-audit、HGT、optimizer/scheduler、epoch 上限、早停和 best 选择沿用对应 N-A 任务的实际配置，不统一改写学习率。best 按最低 inner_val loss，outer_test 仅评分；last 辅助单列。当前协议是既有分组内外层验证，不称原论文 paper_kfold 的完全同协议复现。

载体从760维扩展到1145维：CODE 256＋CTX 256＋STATIC 245＋三份存在位，另加 TEACHER 384＋存在位1。维数来自已封存 manifest/spec；没有根据本轮分数改变静态 schema。教师缺失仍保留原节点，以零向量和存在位0表达。

|执行顺序/任务|折数|载体行数（含辅助节点）|S6参数量|历史S4合计小时|历史S4最低整卡空闲MiB|
|---|---:|---:|---:|---:|---:|
|reentrancy_node|10|12223|6510180|0.527|232|
|access_control_node|10|7892|6616884|0.510|743|
|access_control_contract|5|13693|6698964|0.246|299|
|reentrancy_contract|5|18610|6682548|0.314|44|

四任务均新增848,640个参数。载体行数不是漏洞数量，也不是去重源码行数。

## 2. 初始化与历史复用

30/30 份 N-A S4/G3R 的零步初值都存在，SHA、task/fold/spec、optimizer_steps=0 和 tensor digest 全部核验。**本次没有重建 S4、没有重训 S4。** 60份对应的历史 best/last 已按用户先前清理决定缺失；本轮只读复用封存预测、指标和收据，不宣称能够重新加载这些已删除权重。

S6 只新增教师 LayerNorm/投影参数。全部原 S4 参数（包括 CODE/CTX/STATIC 适配器、HGT 和分类器）从该折真实初值逐张量复制；不能直接用 S6 spec 重新随机生成共同适配器。新教师参数沿用现有语义种子初始化。30份S6文件都为零步，保存、重载和共同参数逐位比较通过。

代码也支持文档要求的缺失初值路径：仅在原文件不存在时，用原初始化实现及原spec/8H锚点确定性重建，并强制匹配 N-A 已封存的完整 tensor digest。失败即停止；重建文件只能写入新批次目录。本轮仅对该路径做了合成回归，真实30折均走已有文件路径。

CPU准备复用4组未训练模型结构；每个任务另用 fold1 新建结构验证参数逐位相同、快路径载体与完整装配逐位相同。4份group_proof全部通过，原图指纹、节点身份、S4各模态与存在位、关系支持量均不变。没有CUDA初始化、GPU前向或optimizer step。

共同初值一致不保证相同训练轨迹：既有模态dropout种子含spec摘要，S6新增一个模态；参数数目及优化也改变。S6−S4不能全写成教师语义的纯因果贡献。

## 3. 接入代码与获批选择

新增 batch_nc1、nc1_history、nc1_init、p8a_prepare、batch_nc1_worker、batch_nc1_controller 和49项定向回归。运行核心直接引用冻结的 batch_na_worker.construct/run_core/formal_config/verify_attempt；载体采用已验证快路径。N-A/N-B入口、旧plan/seal及历史产物保持不变。

用户已批准：

1. N-A调度器硬编码240项及旧白名单，改为独立N-C1调度接入；仅调整批次准入、身份和顺序，不复制或修改训练算法。本轮先准备与封存。
2. 保留两个数值继续条件，未达时写“按预登记规则停止本机学生阶段”；不宣称学生数学上不可能更好。

原名 CODE/CTX/STATIC 不改为匿名主输入。TEACHER只引用NS-P7c已封存文本与向量；历史LLM提示层a_k映射不重新生成或扩展。教师文本不含role，但摘要/意图仍可能有误；静态不可核验而保留的教师仍按原manifest记录unverified，不能把它们写成已证实语义。

## 4. 预登记比较与停止规则

主比较只有 reentrancy_node / G3R / S6−S4 / L-audit / best outer BF1，10折双侧Wilcoxon，沿用既有zsplit等约定，本批一个检验。四任务分别报告逐折差值、等权折均值与样本标准差；best/last分开；SolidiFI与非SolidiFI分别pooled TP/FP/FN/BF1；重入32个、访问控制20个非SolidiFI正例节点按源码SHA与节点身份列出S4/S6概率。

仅读取两个预登记数值：重入节点折均BF1差、重入节点非SolidiFI pooled BF1差。任一个严格大于0则建议继续；两者均不满足则按资源规则停止本机学生阶段。缺失或非有限数值不得当作0。即使建议继续，也需下一批独立计划和授权，不自动执行NS-P8b。折间差异是固定seed的描述，不是独立seed方差；使用这些outer结果指导后续研究属于探索性决策。

## 5. 资源与执行边界

30次历史S4共约1.597小时。按历史1–2倍列出的情景范围约1.60–3.19小时，**不是S6实测、置信区间或完成承诺**；新增模态、早停轮数和显存压力都可能使其更长。S6显存峰值尚未测量；重入合约的历史44MiB余量提示可能OOM，不能由CPU准备通过推断本机一定可完成。

设备族绑定原RTX3050 Laptop 4096MiB、PyTorch 1.8.1+cu111和原TF32设置。单GPU锁、逐任务独立进程串行，local_dev_v1：启动前空闲门槛沿用原3000MiB，运行中低于100MiB只记录memory_tight；OOM/非有限值/输入/检查点错误停止，保留attempt，不降配、不切CPU、不自动重试。旧成功结果核验后复用。

准备前电源检查为插电、禁睡眠、禁休眠，未改变Windows设置；正式启动时仍须重新记录。若某任务OOM，只报告已完成部分；受影响任务的S4与S6应在未来服务器新批次一起运行，不能只把S6换设备后与本机S4配对。

**最终实验按用户安排在显存充足的服务器开展；当前限制只是本机开发资源。** 服务器另建批次并核验环境，不与本机结果混合或择优。

## 6. 验收、产物与当前停止位置

CPU准备与深度核验共约11.12分钟。三套回归：NodeSem 1239、DFG v2 2653、旧DDG/graph_utils 223，共4115通过；42条既有警告。8H只读装载、354份冻结源码核验通过；N-C1绑定375份运行源码，准备前后摘要一致。

49项新增测试覆盖任务矩阵/白名单、计划篡改、历史SHA、设备/TF32、共同初值与重建摘要、教师缺失、旧训练核心复用、授权拒绝和继续条件。开发阶段两次合成断言失败已保留在development_checks.json：不同carrier布局float32计算不能要求输出逐位相同；直接传float64载体也违反冻结float32接口。最终采用同计算的float64函数参考及明确容差核验零教师行为；生产数值设置、共同参数逐位要求和真实验收标准均未改变。这不是正式训练失败或重试。

关键产物位于 artifacts/batch_NC1_v1/：

- plan.json / plan.seal.json、authorization.template.json（false）；
- na_result_index.json（30个S4历史引用及权重缺失说明）；
- prepared/ 下4组载体、30份零步初值、逐折preparation与4份group_proof；
- preparation_audit、verification及seal、regressions、resource_estimate；
- local_artifact_index.json：大文件路径/大小/SHA。权重、NPZ、完整行manifest和运行源码副本留在WSL，Git只收紧凑计划、核验记录及索引。

计划SHA256：`a92c7577daedcc70c7c64262e8ba9cc24cfa70d88b35ed57d5ab6704f577f552`。
实际命令和授权后入口见 [NS_P8A_README.md](NS_P8A_README.md)；日志与批准记录在 artifacts/ns_p8a_checks/。本轮本地提交，不自动推送。

PROMPTS.md §5.11明确要求：“写授权模板（execution_authorized=false），停下等用户。”因此当前交付完成的是准备与封存；30次正式拟合、结果汇总与继续判定尚未执行。

### 补充实施来源与归档

开始时检查node-sem@b357441b及工作树；Windows Git经已有本地代理对origin node-sem执行ff-only更新，确认已是最新版本。WSL直接DNS和网关代理连接不可用，不修改网络/代理全局配置。历史未跟踪运行产物保留，未纳入批量add或清理。

CPU准备采用mando、CUDA_VISIBLE_DEVICES空值、2个CPU线程，不创建CUDA context。通过已有SHA边界加载本地8H和N-A零步文件；PyTorch 1.8的pickle限制按既有批准边界执行，不加载外部新权重。没有模型下载、LLM重新生成或额外GPU探针。

新计划独立记录NS-P7c教师总索引及每任务manifest、N-A父plan/seal/revision/complete和30份收据；准备源码及输入文档有本地只读快照。common初值覆盖全部S4参数，不能只对齐HGT后将适配器差异遗漏。缺失重建只可与旧state_sha256逐位对应，不能用“同seed”代替摘要核验。

独立交付核验在ns_p8a_checks/delivery_audit.json：30份已有初值模式、4任务分组证明、375份新运行源码和历史不变性通过；训练授权/执行修订/runs均尚不存在。UTF-8/CJK文档检查对新增报告和三份追加内容执行，保留旧字节前缀。正式训练和后续统计属于授权后的执行阶段，本次没有分数可报告。


## 2026-11-08 NS-P8a N-C1获授权并后台启动（修改 AI：Codex）

用户明确授权“授权训练，可以在后台训练就行”。已新建execution_decisions、execution_revision与authorization，绑定原30项plan/seal；原authorization.template=false保持不变。后台控制器PID 725002，独立WSL会话、日志重定向、单GPU锁串行；已进入重入节点G3R/S6 fold0。此处记录为启动状态，尚非30项完成或效果结论。

启动前确认插电、禁睡眠、禁休眠，GPU空闲约3391MiB；没有修改Windows电源设置。训练沿用冻结配置和零步初值，OOM等错误停止并保留attempt，不自动重试、不启动NS-P8b。进度看scripts/node_sem/artifacts/batch_NC1_v1/controller_status.json，逐项日志与收据在runs/。正式服务器实验仍另建显存充足批次，本机限制不改变本轮计算。

记录时刻（America/New_York）：2026-11-08T20:47:18.537014-05:00。启动命令为mando解释器 -B -u -m scripts.node_sem.batch_nc1_controller run --root batch_NC1_v1（完整绝对命令见launch.json）。通过subprocess.Popen(start_new_session=True, stdin=DEVNULL, stdout/stderr=controller.log)独立运行，移除CPU准备时CUDA_VISIBLE_DEVICES空值覆盖，2线程、离线模型环境保持；不依赖当前工具会话持续轮询。

授权范围仅30个S6/G3R fit，原S4结果只读参照；external_interrupt_retry_once=false，未把历史其他批次的一次中断重试授权迁移过来。seal入口已重新检查历史引用、输入、375份运行源码、准备门槛、4115项回归记录和新鲜电源记录。训练开始后不修改运行源码或旧计划；新增授权、日志和文档不会重写冻结计算版本。启动版本d0e1df5a，原计划SHA a92c7577daedcc70c7c64262e8ba9cc24cfa70d88b35ed57d5ab6704f577f552。

启动不是训练完成。控制器在每次成功验收后进入下一项；全部30项训练验收后标记complete_training_pending_NC1_report，S6−S4统计与继续判定仍须完成独立报告。本轮未推送GitHub，未新增LLM生成或学生训练。


## 94. NS-P8a授权执行与最终报告（2026-11-09，Codex）
# NS-P8a：N-C1完成报告——S4增加教师向量

2026-11-09，修改与执行：Codex。

**本机RTX3050、3B模型教师向量先导批次已完成30/30次S6训练并验收；预登记判定为“可以继续NS-P8b”，但尚未启动学生阶段。** 重入节点best折均BF1差为 **−0.0490个百分点**，不满足条件(a)；非SolidiFI pooled BF1差为 **+0.6629个百分点**，满足条件(b)。主比较双侧Wilcoxon **p=0.9592**，没有观察到整体显著提升。触发继续规则不等于证明稳定收益，更不等于证明教师是学生的严格性能上限。

## 1. 实际完成范围

新增30次S6/G3R，引用30份原名N-A S4/G3R历史结果；合约各5折、节点各10折，固定seed。没有重训S4、LLM或学生，没有修改图、CODE/CTX/STATIC、教师向量、标签、划分或训练参数。30份共同零步初值在准备阶段逐张量一致；此次每折均从对应封存初值启动。

30份S6成功收据、60个best/last权重及非权重产物完成SHA核验，checkpoint往返一致记录通过，失败0、重试0。设备族和TF32与N-A一致。N-A对应60份best/last曾由用户删除，本轮只按封存预测、指标及收据复用，不宣称可重新加载这些历史模型。

评分使用原名视图、分组内外层划分与L-audit：inner_val选择best，outer_test只在拟合后评分；完整固定图前向，属于图上的转导式分组评估，不是独立外部测试。L-audit仍是诊断标签视图，不能称已确认的漏洞金标准。作者原标签辅助分数另表，不能与主结果混算。

## 2. Best主结果：等权折均值

|任务|S4 BF1均值±样本SD|S6 BF1均值±样本SD|S6−S4（pp）|提升/持平/下降折|
|---|---:|---:|---:|---:|
|重入节点|99.7721 ± 0.1885|99.7231 ± 0.2728|-0.0490|4/3/3|
|访问控制节点|99.5074 ± 0.3519|99.6691 ± 0.2264|+0.1617|6/3/1|
|访问控制合约|92.2245 ± 3.3468|92.1607 ± 1.9882|-0.0638|2/1/2|
|重入合约|96.5977 ± 2.3579|97.2414 ± 1.5421|+0.6437|2/2/1|

四项指标（BF1、Macro-F1、Precision、Recall）的逐折数值、混淆矩阵、配对差值及样本标准差见 reports/fold_counts.csv、paired_folds.csv、best_fold_means.csv 和 report.json。pp为百分点；fold SD不代表多seed方差。

唯一推断检验是预登记的重入节点best BF1：10折，zsplit、双侧、mode=auto，统计量27，p=0.9592477380。有零差/并列，SciPy 1.7.3自动使用近似法，原警告保留在report.json；其他任务与last只描述，不另做检验或事后扩大检验族。原统计函数输出的paired bootstrap区间仅作描述，不作新的决策门槛。

## 3. 非SolidiFI：pooled OOF（与折均值分开）

|任务|样本/正例|S4 TP/FP/FN|S6 TP/FP/FN|S4→S6 BF1（%）|差值pp|
|---|---:|---:|---:|---:|---:|
|重入节点|1051/32|25/7/7|26/8/6|78.1250 → 78.7879|+0.6629|
|访问控制节点|264/20|2/10/18|5/4/15|12.5000 → 34.4828|+21.9828|
|访问控制合约|74/17|13/5/4|13/5/4|74.2857 → 74.2857|+0.0000|
|重入合约|102/31|30/4/1|30/3/1|92.3077 → 93.7500|+1.4423|

两种来源的全部pooled TP/FP/FN/BF1在pooled_oof.csv；这张表按每个样本外层预测合并，不能与等权折均值互换。P/R的Wilson区间仅为描述性比例区间，不能当成F1区间或独立节点的推断证据。

重入节点的微小提升来自一个漏报恢复，同时净增加一个误报：TP25→26、FP7→8、FN7→6。全子集6个分类翻转，3个旧错误被纠正、3个新错误；错误总数不变，F1因错误类别变化而小幅提高。唯一新检出的正例位于simple_dao.sol，原图节点16637，正类概率0.062282→0.648837。32个正例逐一保留，未删除困难样本。

访问控制节点非SolidiFI的改善较明显：TP2→5、FP10→4、FN18→15。新检出的3个正例分别位于incorrect_constructor_name1.sol、incorrect_constructor_name2.sol、incorrect_constructor_name3.sol，原图节点7886、8372、8497；概率约0.00516→0.97840、0.00698→0.98753、0.00536→0.96542。仍有15/20正例漏报，不能写成该类漏洞已解决，也不能将相近错误构造函数样本当作三个独立重复实验。

全部32＋20个非SolidiFI正例的best/last概率、预测、fold、源码SHA及原图节点ID见nonSolidiFI_positive_pairs.csv；报告中的文件简称仅为阅读方便，CSV中的完整身份用于比较。

## 4. 分类变化、困难文件与Last

Best全体样本：重入节点纠正5、新增错误12（17次分类翻转）；访问控制节点纠正13、新增错误3（16次翻转）；重入合约纠正3、新增错误2；访问控制合约纠正2、新增错误2。大量节点只有概率改变，不能把每个微小概率差都当作检测收益。

重入buggy_18.sol（SHA b9e23563…）纠正1个节点错误；重入buggy_36.sol、访问控制buggy_18.sol（d8505eec…）和buggy_26.sol（129a0b43…）没有best分类变化。它们仍有概率变化，不能据此宣称困难文件问题全部解决。完整文件级变化见file_error_changes.csv。

Last为辅助结果，不能替换best：

|任务|S4 BF1均值±样本SD|S6 BF1均值±样本SD|S6−S4（pp）|提升/持平/下降折|
|---|---:|---:|---:|---:|
|重入节点|99.7562 ± 0.1872|99.7348 ± 0.1868|-0.0214|1/6/3|
|访问控制节点|99.5859 ± 0.2732|99.6338 ± 0.3044|+0.0479|3/5/2|
|访问控制合约|91.8361 ± 4.0156|89.7512 ± 6.5032|-2.0849|1/0/4|
|重入合约|94.4335 ± 3.1136|95.8588 ± 2.8939|+1.4253|2/3/0|

四任务折均差的方向与best一致，但幅度不同。关键的重入节点非SolidiFI pooled BF1在last由79.3651%降至76.9231%，差−2.4420pp，与best的微升方向不同；不能挑last或best中更有利的一种重新制定继续规则。访问控制节点非SolidiFI的last BF1由14.2857%升至40.0000%，仍只是本批小样本描述。

## 5. 关系支持、显存与耗时

本批只增加节点教师模态，不增加DFG边；S4/S6相同fold的图、schema、关系训练/验证/外层支持量与原计划一致。已有正反关系和训练未见关系均保留。每fold各canonical关系的支持、最大梯度、非零梯度epoch数及参数更新见relation_support_gradients.json；这不证明每条关系对分数有因果贡献，也不因监督未见而删除关系。

|任务|S6训练轮数范围|拟合总墙钟分钟|peak allocated MiB|peak reserved MiB|整卡最低空闲MiB|
|---|---:|---:|---:|---:|---:|
|重入节点|20–28|32.85|1355.66|1690|122|
|访问控制节点|18–37|31.08|920.93|1014|660|
|访问控制合约|15–21|16.84|1508.03|1694|72|
|重入合约|14–23|22.00|2031.81|2422|42|

控制器从启动到30次验收完成约1小时45分41秒（各fit墙钟合计约102.78分钟，其余为调度/验收开销）。重入合约最低空闲42MiB，未OOM；按已批准local_dev_v1记录紧张，不因低于100MiB自动改参或停止。没有降维、删图、换CPU或混用设备。

每个S6模型相对S4增加848,640个参数；载体760→1145维。共同初值一致，但S6的spec使原有模态dropout随机流不同，新增参数也改变优化，因此结果不是教师语义的纯因果贡献。摘要/函数意图仍可能错误，去掉role不保证教师完全忠实；unverified存在规则沿用NS-P7c未改。

最终实验按用户安排在显存充足服务器另建批次；本机4GiB只限制当前开发。服务器与本机不能混合或择优报告；此次本机全部完成，不需要因OOM迁移某个单边结果。

## 6. 实施、验收与结论边界

独立N-C1调度、收紧“学生不可能改善”的措辞均按用户批准实现；本轮报告没有再改门槛。新增nc1_reporting.py只读取结果，复用原标签对齐、scored、配对描述和统计函数；独立reporting_revision.json绑定报告源码与原plan/执行修订，未修改375份封存运行源码或旧seal。

24项报告定向测试通过，新增后全套NodeSem1263＋DFG v2 2653＋旧模块223＝**4139项通过**，42条既有警告。完整性、原名/L-audit独立复算、跨fold OOF唯一身份、相同源码/标签/设备与32/20正例数核验通过。没有新增模型加载或前向，报告失败0。

本批最有价值的观察是访问控制非SolidiFI节点上的漏报和误报同时减少；主任务重入节点总体没有收益，继续条件依赖一个正例与一个误报的净变化，且last不支持同一子集方向。按预登记规则保留进入学生验证的资格，但尚不能认定教师信息提供稳定的普遍增益，更不能把后续学生验证当作已经成功。后续若开展NS-P8b，仍须独立计划与授权，本轮不自动启动。

产物入口：artifacts/batch_NC1_v1/reports/report.json、receipt.json、integrity.json；全部逐折/分层/错误/资源表在reports/。计算报告、训练收据、初值和权重均保留。权重/NPZ/完整变化明细/大关系明细留在WSL，Git保存紧凑表、收据和SHA索引。准备阶段报告已原样保存到final_checks/report_before_finalization.md；运行命令与重建约束见NS_P8A_README.md。

只读报告实际命令：mando环境下 `CUDA_VISIBLE_DEVICES='' python -B -u -m scripts.node_sem.nc1_reporting`。该入口拒绝覆盖已有reports，不能原地重复执行。完成后本地提交，不自动推送。


## 2026-11-09 NS-P8a N-C1完成（修改 AI：Codex）

30/30次S6正式训练与收据验收完成，失败0、重试0；只读引用30个S4，60份S6 best/last完整。总墙钟约1小时46分钟。best BF1折均S6−S4：重入节点−0.0490pp（主比较p=0.9592）、访问控制节点+0.1617pp、访问控制合约−0.0638pp、重入合约+0.6437pp。

预登记继续条件由重入非SolidiFI pooled BF1的+0.6629pp触发：TP25→26且FP7→8，FN7→6；错误总数不变，不能宣称稳定增益，last该子集反降2.4420pp。访问控制非SolidiFI节点BF1 12.50%→34.48%，TP2→5、FP10→4，但仍漏15/20正例。32/20正例已按源码SHA和节点身份逐一对齐，学生阶段未启动。

只读报告入口与24项回归新增，全套4139项通过；375份运行源码、旧图/输入/计划不变，UTF-8记录检查继续执行。完整数字与边界见scripts/node_sem/NS_P8A_REPORT.md及batch_NC1_v1/reports/。最终服务器实验另建显存充足批次，不混合本机结果。准备报告已原样归档；本轮本地提交，不自动push或NS-P8b。


报告源码独立绑定到reporting_revision.json，复用reporting.aligned_rows/read_artifact、nb_reporting.paired_rows/paired_descriptive、冻结scored/aggregate_metrics/paired_comparison。主检验仅重入节点best；零差/并列使SciPy auto使用近似法，警告原样保留，没有新增其他p值检验或改变继续规则。原标签辅助结果、L-audit主结果、best/last、fold mean/pooled OOF分别导出。

完整性重验30个新收据及60个新权重SHA、S4历史非权重产物SHA；历史S4权重缺失不被伪装成重载通过。原预测按task/fold/file/node对齐，并从冻结标签复算；统计拒绝缺失/重复身份、错源码SHA、错标签、非有限概率和混合设备。没有训练、teacher生成、模型前向或参数更改。

报告24项定向检查后运行三套回归：1263＋2653＋223＝4139；报告新入口一次成功，未发生训练或报告重试。主结果变化与非SolidiFI的继续条件不是独立新测试集上的确认；当前同一数据上连续研究仍属探索性。通过继续条件不证明教师严格上限，也不保证学生能保留这些收益。

更多具体证据：重入simple_dao.sol节点16637从漏报变正确；访问控制3个incorrect_constructor_name文件各一个正例恢复。重入buggy_18纠正一个节点；重入buggy_36及访问控制buggy_18/buggy_26分类未改变。完整文件SHA和概率在CSV，不能混合同名文件。S6最低显存余量42MiB发生在重入合约，未OOM；local_dev_v1按既定规则记录紧张，不修改配置。


## 95. NS-P8b按折学生与N-C2准备（2026-11-09，Codex）

# NS-P8b：按折学生蒸馏与 N-C2 准备报告

2026-11-09，修改与执行：Codex。依据 PROMPTS.md r28 §4.8、§5.1、§5.11b。

**30/30 个 CPU 学生已经训练、导出并验收；30项S5与30项条件S8已准备载体和零步初值，计划已封存。正式 HGT 训练为0次，等待本批独立授权。** 这里的“准备完成”不等于S5/S8的检测实验已经完成。

## 1. 为什么继续以及本轮实际范围

N-C1的预登记继续条件(b)满足：重入节点非SolidiFI pooled BF1增加0.6629pp；整体best折均差反为−0.0490pp，主比较p=0.9592。沿用该资源决策，不能将微弱的继续依据写成教师已经稳定有效。

本轮主输入保持原名。图仍为冻结G3R（作者HCG上的CG/CFG与DFG增量），不重新构图、增加关系、改标签或折。沿用既有256维CTX和245维STATIC，共501维学生输入；245维来自已封存模态，本轮没有新增静态位。HGT的S5为S4+384维STUDENT及一个存在位，载体760→1145维；S8只对该STUDENT做固定置换。未重新生成LLM描述或教师向量。

每个任务/外层折独立CPU学生：CTX逐维标准化后拼接STATIC，501→512→384，GELU、Dropout0.1；AdamW lr=0.001、weight_decay=0.0001，batch1024，最多30轮，patience5，严格最低inner_val余弦损失保存最佳学生。仅使用1−cos损失，不使用role头、分类标签或漏洞预测。

训练与早停均只使用各自文件分区内teacher存在的节点；CTX均值、总体方差只从这些inner_train节点估计并保存，零方差scale取1。学生导出所有节点，包括辅助节点和teacher缺失节点，STUDENT存在位全部为1。outer_test教师仅在最佳学生已经选定、向量导出后计算诊断，绝不用于拟合、早停或选超参。

## 2. 学生诊断：并非漏洞检测分数

|任务|折数|每折导出节点|学生 outer 余弦均值±样本SD|原岭回归均值|运行轮数范围|
|---|---:|---:|---:|---:|---:|
|访问控制合约|5|13693|0.890789 ± 0.007542|0.878952|27–30|
|访问控制节点|10|7892|0.890985 ± 0.015278|0.877167|30–30|
|重入合约|5|18610|0.888804 ± 0.009710|0.878424|30–30|
|重入节点|10|12223|0.895862 ± 0.018435|0.885437|30–30|

上表为等权外层折均值与样本标准差。原岭回归与学生的inner_train/inner_val/outer_test节点身份逐折摘要完全相同；没有另跑岭回归或重新挑选其alpha。这些有效节点数指有教师向量的节点，不是漏洞正例数。逐折训练/早停/外层教师节点数、best epoch、余弦和耗时见student_diagnostics.csv及各fold的diagnostics.json。

四任务学生比岭回归更接近教师，幅度约0.010–0.014余弦；嵌入本身与同类型均值的余弦也很高，不能由0.89推导“保留89%的漏洞知识”。这不是BF1、准确率或独立测试集上的检测收益。

教师向量只覆盖其描述有效的节点，而学生覆盖全部节点；因此后续S5−S6还包含覆盖差异，不能作为纯压缩损失。S6只是经验参照，并非数学性能上限。仅在S6−S4为正时给出描述性保留比值；为零或负时该比值不作解释，直接报告百分点差。

## 3. 初值、对照与执行规则

30份N-A S4零步初值仍可核验，S4共同参数逐位复制；缺失时的确定性重建及原digest门槛仍保留，不允许用训练后的S4或S6启动。S5仅新增STUDENT投影/归一化参数，按语义种子生成。S8复制同折S5的全部零步参数；两个payload各自绑定真实spec，张量摘要完全相同。

S5/S8的fit种子与模态dropout随机身份一致。冻结run_core每次都会重新设置dropout，故N-C2只在S8构造后将适配层的随机身份设为同折S5；实际S8 spec、向量、载体、checkpoint身份不变。相关前向重复与随机流一致性测试通过。S5与历史S4的模态数及随机流仍不同，因此S5−S4不是纯教师语义的因果贡献。

S8置换限定在同一任务、同一折、同节点类型内，可跨该折文件分区；这保持了模板的置换定义，不使用标签。每折保存完整映射，不重新采样有利置换。

固定顺序为重入节点10折、访问控制节点10折、访问控制合约5折、重入合约5折。先验收全部30项S5，再仅根据重入节点best外层BF1的S5−S4等权折均差决定：严格大于0才跑完整30项S8，否则全部跳过。不是按某个有利fold或非SolidiFI子集启动S8。执行控制器和直接worker均有门槛，不自动无限重试。

主比较双侧Wilcoxon为重入节点S5−S4；若执行S8，S5−S8与S5−S4共同做Holm校正。按结果触发S8仍属探索性选择，Holm不能消除该选择过程。best/last、原标签/L-audit、折均/pooled、两个漏洞及两种粒度分别报告；32/20非SolidiFI正例逐节点对齐要求不变。

## 4. 用户批准的三项调整

1. 模板的2文件不足以构成互不相交且非空的三路分区。已批准使用3文件、2个玩具外层折，保留全部节点导出、防泄漏和逐位确定性测试。
2. 特征manifest参与原初始化种子；S8置换后若照常独立初始化，会同时改变参数。已批准S8复制S5完整零步初值及训练随机起点，使该对照仅改变学生向量排列。
3. 已批准复用封存S4载体和未训练模型结构以减少重复解析。四任务分别对S5/S8完整装配与快路径做8次逐位核验；每任务fold1新建模型与复用结构的初值做4次逐位核验。每fold仍独立保存spec、载体、初值和proof，正式fit仍独立进程。

原student_plan与decisions不回写；第三项记录在独立preparation_decisions.json。来源与选择全部保留，不覆盖旧N-A/N-C1或8H计划。

## 5. 成本与资源

|项目|本轮是否新增|已记录成本|
|---|---|---:|
|NS-P7c 3B生成：4485单元，4197成功、4解析失败、284无函数体跳过|否，沿用既有结果|7.4479小时|
|BGE教师编码：7960唯一文本，两次逐位一致核验|否|30.69秒|
|30个CPU学生拟合、导出前诊断|是|累计289.23秒|
|S5/S8正式HGT拟合|尚未授权|0次|

学生累计秒数不包含大部分输入SHA读取、载体装配与HGT初值封存，不能当作本轮总墙钟。历史LLM成本不会因复用而消失，但本轮LLM调用与教师重新编码均为0。

HGT设备族沿用本机RTX3050及N-A/N-C1的TF32配置，local_dev_v1和OOM停止规则不变。最终实验会在显存充足服务器另建批次；当前4GiB限制仅来自本机开发，不混合设备结果、不自动单边迁移。

## 6. 验收与停止位置

定向测试57项通过；完整回归NodeSem 1320、DFG v2 2653、旧模块 223，共4196项通过。8H只读装载及有效修订354份源码一致；N-C1原375份运行源码不变。学生不读取标签的输入白名单、outer教师/特征扰动不改变训练参数、outer节点注入拒绝、同seed逐位重复、类型内置换和S8唯一门槛测试通过。

另以独立读取核验30对S5/S8 NPZ与置换映射，确认全部节点身份、存在位不变，向量严格为类型内排列。60份预备HGT初值严格加载与tensor digest核验、30对S4共有参数及S5/S8完整参数一致性通过。固定输入、schema、支持量与S4一致，原图保持不变。prepare/学生失败0、自动重试0；没有正式HGT fit或GPU初始化。

新plan SHA256：c5777ad85298f966d5127fc0667bb9175886cf49078348938776a6eda9a089ef。运行源码绑定388个文件。授权模板仍为false；没有execution_revision或authorization。按§5.11b“先计划与封存，写授权模板并停下”，当前停在这里。S5是否改善检测、S8是否需要运行、S5−S6实际差距尚无新结果，不能提前给结论。

命令见NS_P8B_README.md；完整权重、向量、载体与证据保存在WSL。Git只提交代码、测试、文档、紧凑诊断、计划及SHA索引，不提交大型权重或特征缓存。详细实施记录同步到HANDOVER.md、training_changes_2026-10-07.md和PROGRESS.md。

详细实现清单：student.py为纯CPU、无标签MLP及严格split检查；student_artifacts.py按已封存CTX/STATIC/TEACHER身份加载并输出state/scaler/manifest；p8b_students.py封存30项学生计划；nc2_carrier.py复用S4矩阵并与完整carry比较；nc2_init.py严格复制共同参数且绑定S5/S8随机身份；batch_nc2.py校验独立计划、旧收据与输入；p8b_prepare.py独立保存60项载体和零步初值；batch_nc2_worker/controller复用冻结训练核心，nc2_gate.py从已验收预测与冻结标签重算唯一S8终点。没有复制训练算法或修改旧运行入口。

CPU学生通过后，逐任务图仅作为HGT装配与完整性核验输入；学生核心只接收向量、teacher存在位、文件分区和派生种子，不接收标签或预测。完整图装配仍按冻结实现检查标签元数据，此点不应误写成整个准备流程完全没有接触标签。新增代码都位于node_sem，原产物和已封存学生计划只读。

代码中的S8 spec_digest随机身份适配只在构造阶段改变适配层用于reset_dropout的身份；model.nodesem_spec、nodesem_spec_sha256及载体内容仍为实际S8。S5正常路径原样调用冻结construct/run_core；compute body与已验收worker除purpose外一致的测试通过，且S5/S8相同输入及权重时随机前向逐位相同。真正正式HGT执行与checkpoint往返验收仍待授权后完成，准备验收不能代替正式fit成功。

30个学生使用相同原fold不同派生种子，属于一套固定seed的交叉验证，不是30次独立seed重复。S8每类型固定置换保存映射；不按指标重选或删困难节点。大权重和NPZ留在WSL，不删除历史模型。


## 96. 2026-11-09 NS-P8b N-C2执行授权与后台启动（Codex）

### 授权范围与封存身份

用户原文“授权执行”，对应上一轮已明确的30次S5及按预登记条件最多30次S8。execution_decisions.json单独记录授权，不修改plan.json、plan.seal.json或authorization.template.json。jobs=60表示固定矩阵容量，不是无条件运行S8。external_interrupt_retry_once=false，任何失败均保留原attempt并停止，未授权自动重试。

plan SHA256为c5777ad85298f966d5127fc0667bb9175886cf49078348938776a6eda9a089ef；新execution_revision SHA256为5855a925774498987898b390d818fed8ce525613cf1de2864a48fe2b708766c7；authorization SHA256为29537f273a4c03c7389fa9b16057ecb73d62a77b321b6e2d05b8c83cf94097e4。seal入口重新核验封存源码、输入及准备/4196项回归证据后成功。无计算文件变更。

### 启动检查与实际命令

2026-11-09T06:22:01Z电源检查：System.Windows.Forms.SystemInformation.PowerStatus为Online；powercfg只读查询交流睡眠/休眠超时均0；没有改Windows电源设置。RTX3050总4096MiB、启动检查空闲3514MiB，driver527.99。首次在受限工具环境尝试Add-Type编译电源API被权限限制，未写成有效记录；随后用系统已有Forms接口成功读取真实状态。这是启动检查工具限制，不是fit失败或重试。

mando环境执行python -B -m scripts.node_sem.batch_nc2_controller seal。随后以subprocess.Popen、start_new_session=True、stdin=DEVNULL，stdout/stderr写到batch_NC2_v1/controller.log，后台启动python -B -u -m scripts.node_sem.batch_nc2_controller run --root /home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/node_sem/artifacts/batch_NC2_v1。控制器PID743872，首个worker PID743876；launch.json记录命令、时间和SHA。不设置CUDA_VISIBLE_DEVICES覆盖，OMP/MKL线程数为2，模型缓存离线。

### 运行边界与后续交付

先完成30份S5及收据，再由nc2_gate从冻结标签、对齐节点预测重算重入节点best外层BF1等权折均S5−S4；严格大于0才运行30份S8。节点/合约、best/last、SolidiFI分层继续分别报告。S5/S8初值及随机起点配对不变；不会按有利折补跑，不改early stopping或最大轮数。保持local_dev_v1资源策略，运行中低空闲仅记录，OOM/数值/输入/checkpoint错误仍停止，不降配或切CPU。

本节是启动记录，不提前声称正式训练完成或学生带来提升。30/60次是否执行完及最终统计以收据和后续NS_P8B_REPORT为准。最终显存充足服务器实验另建批次，本机RTX3050 4GiB只是当前开发限制。当前不自动推送。


## 97. 2026-11-09 NS-P8b N-C2完整训练与汇总完成（修改 AI：Codex）

60/60次正式拟合及验收完成（S5/S8各30），失败0、重试0，后台墙钟约3小时35分钟。原名G3R/L-audit，30个S4及30个S6只读参照；best折均BF1的S5−S4：重入节点+0.008145pp、访问控制节点+0.177842pp、访问控制合约−0.948617pp、重入合约−0.045977pp。主比较Holm p=0.645603，S5−S8为0.273677，没有稳定主任务改善的证据。

非SolidiFI节点best：重入TP仍25、FP7→9，BF1下降；访问控制TP仍2/20、FP10→0，主要减少误报，仍漏18/20。S5未保留教师的召回收益；best与last部分方向不同。完整表、逐节点变化及资源见NS_P8B_REPORT.md和batch_NC2_v1/reports/，原准备报告已原字节归档。

新增只读nc2_reporting.py及21项报告测试；完整4217测试通过。8H/N-C1/N-C2冻结源码及旧计划不变，S4删除的60份历史权重不宣称可重载。最终显存充足服务器另建批次，本机4GiB仅开发限制；本轮停止，不自动下一阶段或push。

详细实施：新增N-C2只读汇总入口复用已验收的N-C1指标重算、节点对齐、OOF去重、资源及梯度审计逻辑，未修改训练算法。reporting_revision.json绑定新增来源SHA、原plan/execution_revision/complete和21项测试证据；原运行seal保持不变。report_complete.json记录独立报告收据，与训练完成记录分开。

S8门槛按封存的重入节点best等权折均S5−S4严格大于0独立重算，得到+0.0081449258pp，与训练后的s8_decision逐位规则一致；不是按有利子集或fold决定。两项Wilcoxon分别p=0.645603、0.136838，Holm后0.645603、0.273677；其他比较不加检验。折间bootstrap、警告、A12均随原算法保留，不能挑bootstrap正区间替代Wilcoxon结论。

输出120个模型结果的best/last对照（本批60+历史60），240条折指标记录；主L-audit与orig辅助分开，三组S5−S4/S6/S8配对、三类来源分层pooled、逐文件纠错和概率变化、32/20非SolidiFI正例身份对齐、关系支持/梯度及资源齐全。历史S4文件缺失明确记录60份，当前仅引用其封存预测；S6和本轮文件SHA均实核。

S5 best对S4的纠正/新增错误分别为重入节点6/5、访问控制节点11/0、访问控制合约0/1、重入合约2/2，多数变化仅为概率。S5/S8均student全节点覆盖，S6覆盖有效描述节点；与教师的差距不纯粹代表压缩损失。教师增量非正时不计算保留比值。当前不建议把学生增强写成已证明稳定有效。

完整回归：1341+2653+223=4217，42条既有警告。新增报告测试21项先通过再进行正式只读汇总；后续完整回归复核。后台运行日志、60份收据、120份新权重及全部特征仍留WSL；Git只提交代码/文档/紧凑结果/SHA，不上传大权重或向量。最终checkpoint选择仍为最低inner_val loss的best，last仅辅助，未事后换终点。


## 98. 2026-11-09 NS-P9 本机NodeSem只读汇总与持续漏报审查（修改 AI：Codex）

### 范围与来源

按PROMPTS.md r29 §5.1/§5.12开展，已在开始前核对node-sem真实HEAD a5702240与远端（ff-only同步，无新变更）。本轮是阶段汇总，不是继续训练；原名original、L-audit、8D分组嵌套CV、seed=1、best主last辅，四任务独立。N-A240+N-B120+N-C1 30+N-C2 60=450次已有正式拟合，900条best/last主指标；跨报告660条历史重复引用逐位一致。NS-P6c、6c2、7c只读引用既有结果，不重跑探针、LLM或模型。

用户明确批准两处清单修正：S3m没有正式结果，标记未运行，不补训或替代；S4-noG实际是G0且layers=0，保留真实身份，不标成G3R，也不等同于NA的G0/S4。最终报告只列S0o/S2/S4/S5/S6基线候选及依赖/成本，不替用户选型。

### 实现与数据完整性

新增summary.py、summary_cases.py、summary_edges.py、summary_report.py及tests/test_summary.py。代码仅位于scripts/node_sem，采用import复用冻结aggregate_metrics、validate_records、aligned_rows、ProjectionView/Projector、static_profile.explain及model_input.materialize；不改DFG、HGT、训练器、标签或模型结构。

summary_NS_v1排他创建。对来源plan/seal、complete、report receipt、逐fit receipt、实际用到的预测、图、源码、STATIC/facts等做SHA核验。四项指标直接取fold_metrics，来源聚合用冻结纯统计函数复核binary64逐位一致，不采用打印后四舍五入值比较。原Holm家族及原始/校正p原样引用，标注来源SciPy1.7.3，不重新做Wilcoxon、bootstrap或Holm，不跨批次合并家族。原标签辅助结果与L-audit分开；NA原标签记录额外含样本数/混淆矩阵，辅助四指标按validate_records规范化后核对，主结果记录仍严格逐项一致。

正例宽表按task/fold/source SHA/source_id/file/HCG ID对齐，不按CSV行号。重入32、访问控制20个非SolidiFI正例×六配置，best/last分开，共104条宽表；与NC1已有104条、NC2已有312条配对记录的预测与概率逐位一致。访问控制S5相对S4减少的10个非SolidiFI FP逐条列出函数/类型/源码行/概率。

### 案例审查与结论

六配置均漏报的best正例为重入6个、访问控制15个。21例的orig与L-audit均为1，C1沿用非SolidiFI作者标签，C2保留；这是标签来源证据，不是重新确认漏洞真值。函数节点/语句节点可能同属一个漏洞位置，不能把21节点写成21个独立漏洞。

每例保存原源码SHA、AST精确跨度、raw_lines和graph_stored_lines、现成STATIC激活位及facts、图边/最短消息路径、各fold inner_train同类型非SolidiFI正例数。使用冻结materialize还原G3R反向消息，不把REV_*解释成反向执行依赖；完整图跨文件边为0，逐文件路径有效。没有重新生成特征、调用模型或改变任何输入。

初步分类为a1、b5、c10、d5，分类不排他且不作因果断言。etherbank的throw与外部调用共用原行，存在标注位置/范围解释问题；modifier_reentrancy已有连接却没有显式modifier应用顺序，函数摘要不包含其外部调用效果；reentrancy_bonus已有函数级CG边，但callee调用到caller后续写为3跳。reentrancy_dao的call_then_write等局部信息已经存在。访问控制多例已有授权状态写/无守卫或selfdestruct事实；不能统一归因缺边。FibonacciBalance缺少delegatecall库/调用者storage上下文连接；mapping_write的普通声明相邻路径不是存储别名边。spank_chain_payment两种transfer共用粗事实类别、存在投影/守卫局限，当前不能证明其造成漏报。

主终点（重入节点G3R best BF1）：S2−S0o +0.201793pp、Holm p=0.0390625；S4−S0o +0.147412pp、Holm p=0.07421875；S4−S2 −0.054381pp、p=0.221272。S6−S4 −0.049008pp、单一p=0.959248；S5−S4 +0.008145pp、Holm p=0.645603；S5−S8 +0.060519pp、Holm p=0.273677。N-B只描述，不另做显著性检验。

非SolidiFI best pooled：重入S0o/S2/S4/S6/S5/S8的TP为20/25/25/26/25/25；访问控制为0/2/2/5/2/1。S5访问控制FP10→0但仍漏18/20；教师S6能识别5/20但不是主终点成功。局限修正：SolidiFI不是全部配置/检查点FN=0（重入S0o best/last各4，S6 last为2）；合约重入28–29文件/折，访问控制22–23，单文件对accuracy约100/n百分点而非对BF1固定3.4pp。

### 成本、失败记录与交付

成功fit小时NA/NB/NC1/NC2分别7.6805/4.5967/1.1355/2.3011；成功进程小时10.4816/6.5309/1.7129/3.4624，整卡最低空闲34/40/42/34MiB。两类时间不能相加，未计失败attempt或控制器等待。LLM历史生成26812.33秒、教师编码30.69秒、学生CPU拟合诊断289.23秒，均为旧记录共享成本，不按任务重复计费。

保留本轮开发收集失败：attempt1对orig辅助记录的附加字段过严；attempt2重复传入metrics已有的n字段；cases首次把env_source的图ID直接当row_key。均修正新汇总器接入，保留现场，无旧来源SHA异常、无正式训练失败。有效结果为collection_attempt3、cases_attempt2和edge_review，最终只复制成功产物到reports。加入缺源/SHA篡改、重复身份、跨来源数值差异、节点身份/目标/折不一致、输出覆盖拒绝、反向消息语义等测试。回归结果与冻结/文档检查见verification和complete.json。

交付NODESEM_REPORT.md、summary_NS_v1/README.md、机器CSV/JSON、来源清单和本地提交。HANDOVER/PROGRESS本节追加，旧前缀逐字节保留。8H只读load通过，354份冻结计算源码与runtime_resume_v2一致。N-A权重仍为已删除状态，不宣称本轮可重载。最终实验将在显存充足服务器另建批次；本地4GiB仅开发条件，不把本机与服务器结果混合。本轮不自动推送、不启动下一阶段。

验收补记（Codex）：最终1353+2653+223=4229项回归通过，新增NS-P9测试12项；独立summary_verify.py重新核对899份来源（1,982,269,021字节）、原节点身份及折、概率、旧文档前缀和354份冻结计算源码。新增验证入口未加载任何正式模型；合成回归中的前向不计为新增正式实验。


## 99. 2026-11-10 EdgeSem EP0只读侦察与接口边界（修改 AI：Codex）

### 范围、版本与用户选择

NodeSem结果暂时封存后，用户明确要求执行scripts/edge_sem/PROMPTS.md的EP0，先读共享上下文。本轮开始分支edge-sem/7692bc88，已跟踪工作树干净；原本存在的模型、旧运行目录和锁文件均不删除。共享上下文要求git pull --ff-only origin edge-sem，首次被自动审批以“未单独授权远程同步”拒绝；用户明确选择“授权快进同步edge-sem分支”。WSL原命令DNS失败，随后Windows Git经已有127.0.0.1:7897代理完成同一ff-only同步到ce8fa93a，只更新PROMPTS r2→r3，未强推、reset或覆盖历史。

本轮范围仅EP0：输入SHA与历史轮数、边/方向/参数统计、CFG/guard/调用可行性、73属性来源审计、CPU A/B/C探针和报告。未批准D1改匿名主视图、D2取消早停或D3七类冻结规则；侦察复用8H匿名输入不等于改变NodeSem原名主视图。没有实现EP1生产materialize、F4新关系、边特征或EdgeAwareHGT，未开始任何正式拟合/GPU任务。

### 输入与统计实现

新增scripts/edge_sem/recon内的只读程序，使用Python3.7/mando、CUDA_VISIBLE_DEVICES为空、禁用pycache、OMP/MKL各2线程。输入从8H plan、graphs_v2_r1/store及各任务prepared引用获取；通过N-A S4 spec定位最终已验收STATIC/facts，仅作事实来源，不沿用N-A模型或训练权重。每个使用的文件先验SHA；安全图读取器复用，所有模型探针从新鲜构造器开始，不加载历史pt。

四任务共384个task/file引用（不是384份去重源码），F0/F3、特征manifest/NPZ、labels/label_view、grouped folds、source metadata和L1–L3来源均在inputs.json。30个历史G3R成功收据逐一核对final_result、history、effective_config；best/last原0基与报告1基分开记录。节点任务实际initial_lr=.0002/max_lr=.005/div_factor25，合约.0005/.01/20；其余保持8H封存值。PROMPTS §1.4简写是合约配置，不能直接填到节点任务。

反射前、作者基础反射后、G3R merge和typed全部canonical/边数逐项保存。同类型合并与异类型反向撞正向分别统计，稀疏<20关系保留。重入节点212→220、访问控制节点225→234；每层新增32832/36936，公式ΔR×(2×8×16²+8)。typed仅是探针内存字典，没有写回图。

CFG复用FileCFG的legacy→v2回退、版本元数据和精确事件锚点；从入口可达子图计算支配，目标支配源才算自然回边。投影只跨越无事件块，不依据源码行号。后支配仅以真实出口接虚拟出口，覆盖有限退出路径；不能证明无限执行的终止性。四任务mapped next_line回边分别重入合约26、重入节点26、访问控制合约32、访问控制节点29，全部不足50，cf_back禁用。完整函数支持率、事件锚点缺失与AST语句缺失逐文件留证。

### 关系可行性与重要差异

节点两任务MOD_APPLY调用187/204，唯一绑定并有图端点178/195；经继承88/86，与GuardAnalyzer.audit对照。CALL_SITE唯一内部绑定182/188，图端点180/186；另有重载13/13与super3/3无法绑定。最初粗扫把未分类的require等算入unknown，补充calls.py使用冻结builtin判别与声明身份排除内置/事件/库/转换，最终以call_classification.json分母为准；这项统计纠正没有新增解析能力。

GUARDS记录6956/4537，可映射6340/3822，去重正向边6305/3787；modifier记录616/715全部未映射。已复核源码facts_guards._modifiers传给_guard的是invocation，_guard原样保存为_anchor，而不是文档宣称的modifier体内条件节点。原函数没有暴露该源节点；不能把调用位置近似投影到函数头充当守卫。后续建议在EdgeSem增加只读来源适配，但本轮不实现，需要先确认。

73位来源逐项列于recon.json.attribute_slots，真实枚举列于attribute_sources.json。L1 evidence没有strong/weak字段，第15位依模板恒0。实际dfg.kind为local/parameter/return，文档四类缺少return规则；dfg变量记录没有类型字段。state.writes.shape代表根声明类型（integer/address/mapping等），不等于scalar/struct_member的写入访问方式；syntax也未直接区分全部decl/param/incdec。READS_STATE源端为声明，不能直接作为函数内def来定义跨外部调用路径。这些是后续属性来源与适用性问题，未静默补类别或猜值。

匿名源码由8G封存edits在内存恢复；直接配原图code会被Projector拒绝。使用已有node_code_view修改临时副本code，384/384文件的compat AST ID到HCG节点身份完全一致，原图不变，不输出匿名源码或匿名特征。此证明仅覆盖投影身份，不宣称EP5全部新边/属性已经通过名字不变性。

### CPU接入与性能边界

A：重入节点fold0按封存constructor seed10000构造G3R锚模型，深拷贝并原样重建DGL/layers，state digest和eval logits逐位相同，max_abs=0。

B：typed220关系、5176676参数，非关系与映射关系行逐位复制；用冻结L-audit inner_train8518节点作一次交叉熵反向，有限loss/梯度通过，optimizer step0。gradient_audit的浅层schema路径能验证实际typed字典和支持；但深度registration在dfg_profile=G3R报Graph/schema mismatch，在G3R-T报Unknown DFG v2 profile。因此浅层通过不是checkpoint接入通过。旧checkpoint.validate_binding绑定profile/task/reducer/layer_impl、registered schema/canonical、aux policy及graph/folds/labels/label_view/feature_view/feature_npz引用；必须另外设计EdgeSem绑定适配，不能只改一个profile字符串，也不能伪装G0P。源码行范围与SHA逐函数归档。

C：仅用相同文件内随机端点模拟当前可映射新关系规模，274关系、60732边、5619908参数；train-mode CPU前向保留autograd，耗时2.216秒，RSS前1541013504字节、峰值3017945088、增量1476931584、高水位3026731008。无modifier缺失边、未来属性激活、backward或Adam状态；普通新关系构造器初值仅作规模估计，不是r3语义初始化验收。这个CPU数值不能证明4GiB GPU一定足够。

### 验收、记录与停止位置

开发脚本错误已保留：STATEMENTS误导入、run的--分隔符、辅助节点空dfg、mando未装psutil（改用/proc而非安装依赖）、split字典包含fold等元数据，以及emit语法夹具预期修正。均发生于新侦察代码/测试接入，未修改冻结源码或重试正式拟合；成功产物不覆盖。最终EdgeSem11、NodeSem1353、DFG v2 2653测试通过，共4017；实际命令、退出码和日志SHA见execution目录，最终verification.json核对旧8H.load、_code_refs、全部冻结源码、输入引用与文档旧字节前缀。

RECON.md、recon.json、独立ep0_v1产物与三文档一并本地提交（EP0前缀），未自动push。EP0侦察已完成，但modifier来源、typed checkpoint适配、属性来源/适用性存在设计边界，报告供审查后再决定EP1。最终实验将在显存充足服务器另建批次；当前RTX3050 4GiB只是本机开发条件，服务器没有在本轮部署或验收，也不混合设备成绩。

最终交付补充：recon/verify.py独立核对冻结源码、输入引用、旧文档字节前缀、CPU/回归收据和UTF-8。PROMPTS.md工作树CRLF与HEAD的LF规范化后正文完全相同，保留现有字节及inputs.json所记SHA，不将纯换行差异提交。

最终检查记录：第一次git diff --check将PROMPTS既有CRLF当作行尾空白而退出；已保留该日志。仅在检查命令中声明cr-at-eol，继续检查实际行尾空白，不改文件；核验正文等价和原始SHA仍保持。


## 100. 2026-11-10 EdgeSem EP0b来源等价与调用覆盖（修改 AI：Codex）

### 版本、授权和范围

用户要求完成EP0b。先读PROMPTS r4、共享上下文与各项要求；输入edge-sem@0ddbb07e，沿用已批准的git pull --ff-only origin edge-sem，Windows Git经既有代理返回Already up to date。未改主视图D1、训练协议D2或D3状态。独立ep0b_v1排他写入；旧EP0、DFG、NodeSem、作者代码与封存输入保留，RECON只追加第9节。无HGT拟合、GPU、历史权重加载、新图或属性向量。

### 守卫来源实现和验收口径

guard_source.py头部注明facts_guards.py第333–383行及SHA bb2bad3e65aab2e35a88955b7cc33d53ec324471156cca2f6987b377d24fbda5。复制仅_modifiers控制步骤，调用冻结_scope、_bindings、_lexical、_require、_guard及children/unwrap/walk。保留规则1/2/3并按原规则构造5/5p；record剔除内部字段，额外返回invocation和inner_anchor。required list接口不携带全局计数，另用inspect_modifier_guards返回unresolved/audit，不写原analyzer.audit或modifier cache。无语义替代设计。

逐函数public记录的顺序、字段、条数、unresolved与audit增量比较：重入节点2283、访问控制节点2206、重入合约4035、访问控制合约3761，共12285，全部相等。每个for_node的modifier子序列也按顺序对齐。按模板取内层anchor后全部映射：616/715/1346/1398条记录；去重modifier正向边616/715/1344/1397，与非modifier6305/3787/8828/6701合并为6921/4502/10172/8098。按modifier独立anchor/应用记录/预计边数及每语句入边分布保存，节点最大13条。多placeholder、缺失绑定及参数不符继续原有回退。

### CALL_SITE诊断、修订和门槛

沿用EP0的STATEMENTS、owned_nodes和classify/resolve_callable，不扩展内部调用集合。182/188个唯一绑定表达式得到180/186个语句级边，和EP0相同。每条HCG多重边(f,g,key)按精确owner及callee图身份核对，不能按同名猜匹配。

首轮gap诊断直接读取callee名字；抽查源码发现冻结grammar将取反/组合上下文包进callee，部分真实表达式被误记为无表达式。保留call_diagnostic_v1.py及calls_*.json；仅诊断定位改用冻结sem._postfix，新测试通过后生成calls_refined_*。重入66条、访问控制55条（含external_call）由无表达式改为其他，其中internal_call30/31条；覆盖布尔、EP0候选和门槛完全不变。旧/新源码SHA与逐条变化封存于revisions和call_category_changes.json。这是测量脚本纠错，不是生产绑定扩展，没有重跑任何模型。

最终重入internal_call464条覆盖178（38.36%）；缺口重载18、super2、modifier10、库/using38、无表达式76、多个同名声明75、其他67。访问控制591覆盖197（33.33%）；对应缺口18/2/8/27/76/150/113。状态初始化与modifier参数类别本批均0。只扣除无表达式后178/388=45.88%、197/515=38.25%，两者均低于预登记80%。外部调用单列7/707、6/688；主要超出内部调用子集，不作为内部解析准确率。

函数级去重对为396/530，覆盖146/164，与语句级180/186分母不同；并行边和多语句调用同一函数会改变计数。同名候选仅供诊断，成员调用不一定指向HCG同名目标，这些不确定项仍在分母。无表达式表示AST/冻结后缀定位未找到对应callee，不宣称证明作者HCG错误。代表性源码、文件和行号只在artifacts；raw byte anchor/source SHA可复核，保存的HCG行坐标与实际表达式行坐标明确区分。

### r4属性可行性与限制

DATA_DEF_USE通过FileCFG.symbol按完整身份查冻结符号表，不截取symbol字符串猜变量。随后按r4使用语句匹配同名标识符并root_binding；L2由封存证据取得变量名，写边用源语句。多声明或任一未解析匹配保留unknown；本次多声明0。
按变量证据的解析成功数：重入DATA_DEF_USE4150/4200、READS_STATE3042/3187、WRITES_STATE2142/2254；访问控制5118/5168、1105/1185、687/767，比例89.57%–99.03%。分母是边变量证据，不是单纯图边；别名/无同名出现或绑定类型未知不猜测。成功率不等于完整别名/类型系统正确性证明。

def_kind（decl_or_param/assign/compound/incdec_or_delete/unknown）重入3770/263/73/47/47，访问控制4857/200/7/55/49；唯一“定义节点+变量”另报。write_access按L2 occurrence精确AST：plain/indexed/member重入1036/972/246，访问控制352/277/138，other/unknown均0。write_op assign/increase/decrease/other为1783/236/209/26、680/36/36/15；x=x+1仍为assign，其他复合运算不猜增减。

shape_safe仅在侦察模块实现r4的精确address/address payable判断，mapping/array优先级保留。addressBook等反例测试通过，真实两任务与旧shape不同的类型名集合为空，不宣称本批有类型恢复收益。没有修改facts_ast或生成73维向量。

### 回归、记录及停止位置

新增测试覆盖继承、参数、早退、无/多placeholder、constant、类型、赋值语义、调用归属、重载和callee后缀；最终EdgeSem34、NodeSem1353、DFG v2 2653，共4040通过。execution保存命令/耗时/退出码/log SHA；verification.json验冻结文件、输入、_code_refs、8H.load、EP0产物及四文档旧字节前缀，doc_check确认UTF-8。

EP0b测量交付完成，但CALL_SITE门槛失败，停止后续调用边落地，不自动进入EP1/EP2或训练。建议下一步先审查范围排除、可绑定但AST形状不支持的调用与HCG对应争议，再由用户确定EP2修改；本轮只记录，不实施、不调整80%。最终实验会在显存充足服务器另建批次，本机RTX3050 4GiB只用于开发，未部署服务器。本轮代码/证据与三份记录文档本地提交，不自动push。


## 101. 2026-11-10 EdgeSem EP0c调用解析与类型参照集（修改 AI：Codex）

### 请求、版本与封存范围

用户要求实现EP0c。阅读PROMPTS r5前言、方案及§4.1/4.2c；输入edge-sem@8b5463e6（EdgeSem plan r5），使用已获授权的Windows Git既有代理执行git pull --ff-only origin edge-sem，返回Already up to date。没有切分支、reset或覆盖已有实验。新增产物ep0c_v1排他创建；before.json记录PROMPTS、8H plan/seal、旧输入、冻结源码、DFG _code_refs、EP0/EP0b全部产物和三文档/RECON的原始SHA与字节数。

只实现一个生产模块call_resolve.py及EP0c只读侦察/验收脚本，不生成F4或边属性、不运行HGT/LLM、不读取历史权重，不调整标签、fold、特征、模型和训练协议。NodeSem、DFG及原作者代码保持冻结。EP1及后续不在本轮范围；共享上下文要求完成后本地commit，push仍等待用户另行指令。

### 解析实现与明确选择

call_resolve.py头部绑定scripts/node_sem/facts_ast.py SHA 644ca31a1dd890f67ac850e28fa68b9ae6b585cb0be019a6611aba154fc1d5a5，复用AstSemantics.resolve_callable/root_binding/resolve_identifier/members/scope/arguments/builtin_call/_postfix及AST函数。接口返回status/kind/target并补reason供审计；已解析status为resolved，target是同文件AST声明对象。

先采用冻结唯一绑定，定义位于library时kind=library，其他合约中则inherited，否则internal。冻结绑定失败、callee为裸标识符、scope可确认、绑定不是变量且同名成员全部为多个function_definition时，比较直接parameter数与call_argument数。恰好一个匹配记overload_arity；同参数个数的类型重载继续overload_unresolved。没有按实参类型或名字模式猜重载，没有新增super分派。

未绑定调用按确定证据分类：精确address/address payable声明、未遮蔽msg.sender/tx.origin及address/payable转换可支持地址内置；其他直接接收者由root_binding得到声明类型并匹配同文件contract/interface；this和确认为类型转换的成员单列。复杂成员/数组接收者无法证明最终接收者类型时unknown，避免拿根声明类型误判末端成员。builtin继续冻结遮蔽/作用域检查，事件/结构体无函数依赖目标。库kind只描述定义归属，不将其一律解释为已证明的EVM内部跳转。

首轮开发测试4失败/16通过：address转换AST没有预想的type字段，payable是独立payable_conversion_expression，emit是emit_statement而非call_expression；另有一条测试源误含顶层表达式导致语法错误。保留development/*_v1.py.txt及resolver_tests_v1日志，修正新模块对模板已经要求支持的AST形状和无效夹具，未改grammar/旧分析器/方案。emit语句本身无依赖目标，但其参数中的内部调用仍枚举。20项定向测试通过后，补复合callee保持unknown、emit内调用、结构体、函数返回接收者不冒充转换和参照身份等5项边界测试。

本轮未更改用户方案或门槛，因而没有以“更合理替代”为由静默扩展解析。裸内部调用的复合callee（!f()、x+f()、条件组合中最后的f()）仍按冻结resolve_callable结果处理；_postfix仅用于既有候选诊断与非目标分类，不用于凭空返回内部target。扩大此范围只作为后续建议。

### 参照集重建与历史身份核验

recon/ep0c_calls.py复用EP0b contexts/file_views及原Projector，以原F3图和对应源码逐文件分析。逐边单位为(source_node,target_node,edge_key)，分别保存task/file/source SHA；每个候选的AST锚点、status/kind/target/原因和目标可见性保留在JSON。候选名单逐条等于EP0b calls_refined版本。site_census复算EP0原范围，全部语句记录与旧产物相等；EP0已投影边集合必须是r5候选集合子集。

参照优先规则严格按r5：存在精确目标为HCG目标的候选→internal_confirmed；有候选且全部属于明确排除的类型→not_internal；解析到其他定义→rebinding；其余未知→undetermined；没有匹配表达式→no_expression。未知项不被悄悄删除；混合解析/未知情形有专门标志。语句候选去重按原图(source,target)，归属按AST owner精确映射，不用行号或同名定义替代。

最终原HCG internal_call：
- 重入464：internal_confirmed221、not_internal105、rebinding8、undetermined54、no_expression76。
- 访问控制591：229、225、8、53、76。
- not_internal中地址内置99/219，其余可确认外部/转换6/6。
- 8条rebinding含buggy_17/20的同名不同定义和buggy_24的3条不同参数数目SafeMath调用；保存旧HCG目标与实际定义身份，旧图不改。

r5开头粗计数208/329没有逐边清单。本轮按相应三组复算为76+99+6=181、76+219+6=301，外部组分别少27/28；这不是已经知道这27/28条具体旧标签再作纠正。不能从汇总数倒推出原逐边成员，也不能把未找到表达式当成已证明非内部。rough_comparison对全部1055条边保存原EP0b类别、最终分类、状态和原因；gap_review提供全量已排除/未知/错绑/无表达式清单。无法精确重放未提供的粗分类成员关系，是明确记录的验收资料限制，未虚构对照。

### 覆盖、增量与停止条件

分母改为internal_confirmed是r5在看过EP0b结果后的方案调整，本轮明示这一历史来源，没有改80%阈值。EP0在同一分母下178/221=80.54%、197/229=86.03%；r5为219/221=99.10%、227/229=99.13%。但未知/已确认54/221=24.43%、53/229=23.14%，超过20%，所以总门槛两者均失败。

这个99%是同一resolver筛选参照集后的投影率，主要检查已绑定事实能否映射到图，不是有独立Oracle的完整语义召回/精度。两任务各2条已绑定调用在buggy_43/44的emit参数中，函数端存在，emit语句源端精确投影缺失；不强行接到函数头或附近节点。

未知项按边计：重入复合callee38、参数数目无法消歧12、super2、接收者仍无法确认2；访问控制39/12/2/0。完整原表达式、字节锚点和来源SHA均可追溯。遵守r5停止规则，不自动进入EP1；建议后续审查受限callee绑定适配和粗分类来源，但本轮不实施，不通过重分类未知项追求门槛。

唯一语句候选重入322、访问控制321：
- internal173/180，inherited7/6，library139/132，overload_arity各3；
- 原EP0候选180/186完全保留，增量142/135全部由library139/132和overload_arity3/3组成；
- 修饰器体内已解析调用表达式7/9，按原owner归属处理；modifier应用仍是独立关系范围；
- 原HCG没有对应函数级internal_call的候选138/125，其中library各111、internal20/8、inherited7/6。只报告对应关系，不宣称这些都是真实新增语义或原图错误。
以上仅统计，production_edges_written=graphs_written=0。

### 验收、交付与后续边界

新增模块及脚本：call_resolve.py；recon/ep0c_common.py、ep0c_run.py、ep0c_calls.py、ep0c_report.py、ep0c_verify.py；tests/test_call_resolve.py。产物before.json、calls_<task>.json、gap_review.json、summary.json、verification.json及execution命令/日志/收据；首轮开发失败源码/记录保留。

实际命令通过mando、CUDA_VISIBLE_DEVICES为空、PYTHONDONTWRITEBYTECODE=1、OMP/MKL=2、原TREE_SITTER_LIB_DIR执行：
python -B -m scripts.edge_sem.recon.ep0c_common；
ep0c_run包装两次ep0c_calls --task <节点任务>、三套pytest -q -p no:cacheprovider、ep0c_report、doc_check与ep0c_verify。
完整命令和耗时以execution/*.started.json及*.json为准。

CPU回归EdgeSem59、NodeSem1353、DFG v2 2653，共4065通过；新增25项解析/参照测试。独立验收从保存候选重新计数分类、分母、覆盖、增量与HCG缺失对；核对750份冻结源码、354项DFG计算引用、旧8H.load、历史输入/产物及文档原始字节前缀。所有中文文档UTF-8追加并按共享要求doc_check。没有正式模型失败重试；回归中的合成计算不计为新增实验。

最终实验将在显存充足服务器上另建批次，本机RTX3050 4GiB只是当前开发限制，本轮没有部署或验收服务器。D1主视图、D2 P2和D3七类规则未被本次只读任务批准。完成EP0c交付后本地提交并停止，不自动push或开始EP1。


## 102. 2026-11-10 EdgeSem EP0d复合callee解析与门槛通过（修改 AI：Codex）

### 起点、授权与产物边界

用户要求完成EP0d；先读取PROMPTS r6前言、§4.1共享上下文和§4.2d。当前edge-sem@099174edec6fea60751ce5844c519e6acddfd019，git pull --ff-only origin edge-sem沿用既有授权和Windows Git既有代理，返回Already up to date。没有自动切分支、reset、修改旧seal或覆盖旧实验。

在scripts/edge_sem/artifacts/ep0d_v1排他创建产物，before.json记录原HEAD、PROMPTS、8H plan/seal、750份冻结源码、354项_code_refs、196份EP0/EP0b/EP0c旧产物、29份其他EdgeSem源码和四文档原SHA/字节数。call_resolve.py及test_call_resolve.py的EP0c版本另存baseline/*.py.txt。原图、标签、折、特征、初始化、checkpoint均保持；本轮不建图、不生成属性向量、不训练或使用GPU。

### 实现细节与复制边界

原AstSemantics.resolve_callable仍最先调用，已经成功的目标不经新路径。只有原绑定失败且unwrap后的callee类型为unary_expression或binary_expression，才由冻结_postfix取得callee后缀。新增EdgeSem本地_resolve_callee(sem,call_node,callee)，按冻结facts_ast.py第189–205行复制绑定规则，文件头明确来源SHA256 644ca31a1dd890f67ac850e28fa68b9ae6b585cb0be019a6611aba154fc1d5a5。

identifier分支要求绑定kind=function、作用域存在、members中唯一且声明身份与binding完全相同；member分支只能是原同文件library成员或冻结_using_callable可唯一确认的目标。不新增类型推断或动态分派；裸标识符同名重载继续既有参数个数规则，唯一才绑定。成功reason固定postfix_callee，kind按原定义归属为internal/inherited/library或overload_arity。_resolved仅抽取原kind判定，旧成功行输出逐字段相等。

无monkeypatch、冻结模块赋值或字节码重绑；无按漏洞类别或函数名字模式决定是否加边。声明名只用于原词法绑定，改名夹具核验结构身份不变。

### 用户确认的方案调整与失败记录

模板要求!msg.sender.send(v)保持address_builtin。首次39个开发测试中：1 failed、36 passed、2个真实语料测试未选。真实AST显示外层callee是member_expression，其object为unary_expression，取反挂在msg.sender上，所以仅外层callee适配无法覆盖此用例。

按用户确认“同意增加受限接收者分类适配（推荐）”，只在_address_receiver中对一元/二元接收者使用冻结_postfix；后续精确address/address payable类型、作用域、导入/遮蔽检查保留。只返回分类布尔，不增加函数target，也不改变_contract_receiver。新增遮蔽msg和uint接收者反例，防止按send名字误连同名内部函数。

批准记录为adjustment_approval.json（question_id call_7cab29425d0b48cfb024710290cfaba9）；首次失败execution/targeted_tests.*及development修复前源码保留，批准后targeted_tests_receiver为39 passed/2 deselected。正式真实输入中address_builtin/not_internal计数没有因该修正增加。验收脚本生成过程的写入前compile还拦截了一个多余括号，修正后才创建脚本/开始正式验收；没有因此重跑语料、训练或覆盖产物。

### 真实语料等价与变化明细

ep0d_equivalence逐文件读取同一contexts/file_views，验证原call_expression字节锚点集合等于EP0c。对全部原始identifier/member_expression callee调用比较冻结resolve_callable与本地_resolve_callee的完整AST声明身份（含双方None），重入3420/3420、访问控制3287/3287完全相同。原始调用总数3834/3342；其他形状414/55属于新增路径或不适用检查，未混入普通形状等价率。71/57为任务文件实例数，跨任务可能复用同一源码。

逐调用差异：重入40个、访问控制35个unknown解析为resolved，reason均postfix_callee；旧已解析行逐字段不变。重入另1条modifier_reentrancy.sol表达式仅原因从unsupported_callee_shape细化为unbound_or_unsupported_identifier，仍unknown、无target，不当作恢复成功。

逐HCG多重边以task/file/source SHA/source node/target node/key对齐，总数1055不变，旧候选表达式集合与目标端点不变。ep0c_comparison.json给出全部迁移与77条改变边的完整前后记录。重入38条、访问控制39条undetermined变internal_confirmed；变rebinding=0、变not_internal=0；其余类别全部不变。原调用表达式、作者图函数级平行边、去重语句候选分别计数，不能将40/35、38/39、38/33混成一个单位。

### 门槛、候选增量及r5/r6来源

原HCG internal_call重入464、访问控制591。重算类别：
- 重入internal_confirmed259、not_internal105、rebinding8、undetermined16、no_expression76；
- 访问控制internal_confirmed268、not_internal225、rebinding8、undetermined14、no_expression76。

门槛继续使用覆盖至少80%、undetermined/internal_confirmed至多20%，没有调参：
- 重入覆盖257/259=99.23%，未确定16/259=6.18%；
- 访问控制覆盖266/268=99.25%，未确定14/268=5.22%；
- 两任务均通过。原EP0分子178/197不变，在新增确认后的分母上为68.73%/73.51%；下降仅是参照集扩大，不是删除原边。

r6已将r5的conversion_new_or_wrapper粗排除纠正：可确认外部组各6，而非33/34。当前对应三组仍为76+99+6=181、76+219+6=301。census的rough_expected/rough_delta刻意保留原r5粗数作历史对照，summary.coarse_count_provenance明确其来源；不覆盖EP0c或伪造r5未提供的逐边清单。no_expression不等于证实非内部。

语句级候选360/354，较EP0c322/321增加38/33：
- internal196/205（新增23/25）；
- inherited7/6（新增0/0）；
- library154/140（新增15/8）；
- overload_arity各3（新增0/0）。
两任务新增候选各涉及15个文件实例。原EP0的180/186对全部保留，累计增加180/168。原HCG无相应函数级internal_call的候选151/132，较EP0c增加13/7且均为库调用，不将“不对应”自动解释为旧图错误。

剩余未确定HCG边：同参数个数重载12/12、super2/2、接收者/成员2/0。两任务各2条已绑定调用仍在emit参数，缺精确语句源端投影；来自buggy_43/44，未接到邻近节点。8/8条rebinding、76/76条无对应表达式继续保留，gap_review.json列完整清单。约99%是同一解析器定义的已确认集合内投影率，不能宣称独立语义召回、精度、全语言覆盖或漏洞检测提升。

### 回归、只读核验、交付

修改：scripts/edge_sem/call_resolve.py、tests/test_call_resolve.py。
新增：recon/ep0d_common.py（不可变基线）、ep0d_run.py（排他执行收据）、ep0d_calls.py（同口径分类）、ep0d_equivalence.py（全量普通callee等价）、ep0d_report.py（逐边/逐调用差异）、ep0d_verify.py（独立重算与哈希验收）。

实际执行使用mando、CUDA_VISIBLE_DEVICES为空、PYTHONDONTWRITEBYTECODE=1、OMP_NUM_THREADS=MKL_NUM_THREADS=2、原TREE_SITTER_LIB_DIR。ep0d_run记录python -B的完整命令、日志SHA、退出码及墙钟：
- ep0d_calls --task reentrancy_node 与 access_control_node；
- -m pytest -q -p no:cacheprovider scripts/edge_sem/tests：75 passed；
- 同命令scripts/node_sem/tests：1353 passed；
- 同命令scripts/DFG/dfg_v2/tests：2653 passed；
- ep0d_report；doc_check --expect-cjk <四文档:追加前字节数>；ep0d_verify。
合计4081项完整CPU回归通过，解析模块41项（含2个真实全量等价测试），比EP0c净增16项。pytest原有依赖弃用警告保留，不修改环境。

验收从保存原始调用及端点身份重新计算分类/分母/覆盖/候选集和EP0c迁移，不用CSV行号推断。核对750冻结源码、354项计算引用、697份旧输入、196旧产物、29其他EdgeSem源码、原8H.load及四文档旧字节前缀；修改前2份源码快照核验原SHA。execution失败日志与成功收据均保留，输出排他创建。RECON追加§11，HANDOVER与PROGRESS只追加，中文通过UTF-8/CJK检查。

EP0d交付后按共享上下文本地commit并停止，不自动push或EP1；准入门槛通过不等于本轮批准后续训练。D1/D2/D3等设计决定在后续阶段明确。最终实验会在显存充足服务器另建批次，RTX3050 4GiB只是本机开发限制，本轮未部署或验收服务器，不混用设备成绩。


## 103. 2026-11-10 EdgeSem EP0e接收者类型实现、独立库候选召回未达门槛（修改 AI：Codex）

### 起点、同步与范围

用户授权执行最新 `scripts/edge_sem/PROMPTS.md` 的 EP0e，先读取 §4.1。按既有授权快进同步 edge-sem：从 EP0d `23de2f35` 到 r7 `6e95c9d7`，仅模板更新。Windows Git 通过 UNC 执行 merge 缓慢，核对进程身份后仅停止本次自己的 merge 子进程，再由 WSL Git 对同一已取得的提交完成快进；没有 reset、覆盖或迁移旧产物。同步现场记于 `ep0e_v1/development_notes.json`。

本轮仅 EdgeSem 源码与四份追加文档；不训练、不建图、不生成边属性向量，不改 NodeSem、DFG、作者代码、标签、特征、折和旧 seal。独立产物目录 `scripts/edge_sem/artifacts/ep0e_v1/` 拒绝覆盖。准备脚本最初仍指向旧 ep0d_v1，exclusive mkdir 在任何写入之前拒绝；仅修正新脚本的 OUT 路径，旧产物保留并逐项核验。

### 实现与明确选择

修改 `call_resolve.py` 和原测试文件；新增 `recon/ep0e_common.py`、`ep0e_run.py`、`ep0e_using.py`、`ep0e_calls.py`、`ep0e_examples.py`、`ep0e_report.py`、`ep0e_verify.py`。后两者只读汇总和完整性核验，不再次运行或改变绑定规则。

receiver_type 按声明类型和结构处理括号、映射/数组单层剥离、唯一结构体字段、未遮蔽环境值、确认地址/数组属性、单返回值函数调用、原始类型转换、指定二元运算及数字；无法确认返回 None。使用原 scope/root_binding/canonical_type，不从业务变量名猜类型。真实解析器把类型转换表示为 type_cast_expression/payable_conversion_expression，依实际 AST 接入。using 复制冻结事实模块的遍历和匹配，源码头保留原路径、SHA、行范围；未 monkeypatch 冻结函数。

resolve_call 的原成功规则优先，新 fallback 才调用 typed_receiver。call_option 仅分类中间 value/gas，不返回函数目标；未遮蔽 ABI 内置同样不返回目标。未确认的 call_option 不被新增为 HCG not_internal 的快捷排除依据。复杂外层调用、不能绑定的外部返回类型仍保持未知。

### 用户批准的通配修正与保留的失败

首次定向测试发现冻结 `_using_callable` 将 `any_source_type("*")` 与具体类型比较，无法满足文档支持通配的要求。异步问题 `call_982fd66328c84073a4f93e960177fb2d`，用户选择“同意修正通配 source，并单列等价例外（推荐）”。EdgeSem 只对该 AST 类型的星号跳过 source 比较，库函数首参数类型仍精确匹配，方法名唯一性、同文件库唯一性及参数数目不变。

首轮 1 failed/34 passed 的日志与修正前源码留存于 execution/ 和 development/；批准后定向 36 passed，随后完整回归。合成测试明确冻结 None→本地绑定的获批例外，同时测试首参数不匹配仍拒绝；两任务真实语料均无通配例外、无其他等价偏差。冻结源码本身完全不动。

### 预登记分母与实际结果

运行前 `audit_plan.json` 绑定 r7、解析器、候选审计脚本及用户批准 SHA。库候选按可见 using 库中的唯一“同名＋实参加一”函数确定，排除直接库调用，不按 receiver_type 或绑定成功率删候选。对多目标候选另行计数并阻止验收，本次为 0。候选集外绑定限定同文件库扩展调用，不把普通内部调用混进该指标。

重入/访问控制各为 347 个候选、312 个目标匹配、35 个未解析，**89.9135447% < 90%**，候选集外绑定 0。本轮综合准入为 false。没有把结果向上取整通过，没有看结果后改候选集、门槛或匹配规则。

按形状，各任务均为：identifier 114/131，mapping 134/134，array 4/4，parenthesized 11/11，chained 19/33，struct_member 30/30，other 0/4。任务与源 SHA/AST 锚点各自保存，不能因数字一样就合并不同源码身份。

旧 EP0d 已 resolved 的 364/358 条记录完全保留；普通 callee 等价 3,420/3,287，using identifier/原数组接收者等价 439/743，均全通过。调用 unknown→library 各194；5条投影到已有对，189条合并为188个新对。语句级候选 360→548、354→542，新增均为 library。新剖面 kind 数重入 internal196/inherited7/library342/arity3；访问 internal205/inherited6/library328/arity3。只是候选统计，没有生产图新边。

中间 option 实测 353/337，其中地址确认351/334、未确认2/3；ABI builtin30/19。r7 引言粗数不是验收目标。访问控制仍有1条前缀包装 option 未识别，详细 AST 证据已保存；不在看到召回失败后继续扩展此规则。

### 门槛区别与剩余问题

旧 HCG 参照 464/591 条，confirmed259/268，not_internal105/225，rebinding8/8，unknown16/14，无表达式76/76。1,055条边身份及类别不变。投影覆盖257/259、266/268（99.23%、99.25%）；unknown/confirmed6.18%、5.22%，均满足 EP0d ≥80%/≤20%。旧门槛通过不代表独立库候选召回通过。

每任务残留35：18条同名重载（候选可按参数数目唯一，但被冻结方法名唯一规则拒绝）；6条限定结构体类型与短类型字符串不等；11条接收者类型未知，其中外部返回类型4、内层重载影响的链式4、跨布尔的下标 AST2、根声明未绑定1。另有一个访问控制 prefix option 分类缺口。证据按 task/file/source SHA 保存于 residual_evidence.json、gap_review.json 和 ep0d_comparison.json。

有意义的后续建议仅列出、不自行实施：若需要放宽同名库重载，须另行确定唯一性和歧义检查；结构体类型应按声明身份核对，不能简单删除前缀；AST 适配要有真实形状反例。独立候选定义本身是结构过近似，不能据此声称语义精度或模型收益；全语料匿名改名不变性仍留 EP5。

### 回归、封存与实际命令

mando CPU、CUDA_VISIBLE_DEVICES 为空、PYTHONDONTWRITEBYTECODE=1，OMP/MKL各2线程。完整套件：EdgeSem115、NodeSem1353、DFG v2 2653，共4121。沿用：
`python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests`，
以及 `scripts/node_sem/tests`、`scripts/DFG/dfg_v2/tests`。
所有执行经 `python -B -m scripts.edge_sem.recon.ep0e_run --name <name> -- -m <module>` 保存 started、日志、退出码和耗时；真实普查使用 `scripts.edge_sem.recon.ep0e_calls --task reentrancy_node` / `access_control_node`，报告与核验分别为 `ep0e_report`、`ep0e_verify`。

只读核验 750冻结源码、354项_code_refs、697输入引用、239旧产物、35其他EdgeSem源码、8H load及图指纹；四份文档前缀字节不变，doc_check --expect-cjk 按追加前字节数验收。summary.gate_pass=false 与 verification.passed=true 不冲突：后者只证明记录完整与重算一致，不证明阶段准入。

本轮到 EP0e 停止，本地提交、不自动push或进入EP1。最终实验会在显存充足的服务器进行，RTX3050 4GiB只是当前本机开发限制；本轮全部CPU，不借此改训练配置。产物写入WSL，不另占C盘大型缓存。


## 104. EdgeSem EP1：关系注册、typed反向与CPU等价验收（Codex，2026-11-10）

### 范围与来源

从edge-sem a71b2bc16f1edd7c8f298209c8a2a9b0b862eab3读取最新r8（PROMPTS SHA ece6f1798c549d9275a95a812b0627af43d7677008c6328ecfae554ffc5ddc2f），先读§4.1并执行ff-only同步，已为最新。本轮只实现§4.3 EP1。r8允许方向与模型接入独立于EP0e调用覆盖推进；312/347=89.9135%的90%历史门槛仍失败。没有以本轮请求替代EP2前所需的解析选择审批。

新增materialize.py、init.py、model.py及test_materialize.py/test_model_equivalence.py；修改原占位__init__.py；新增recon/ep1_common.py、ep1_run.py、ep1_report.py、ep1_verify.py。独立证据目录artifacts/ep1_v1，报告EP1_REPORT.md。旧call_resolve/guard_source、冻结DFG/NodeSem/作者代码和所有既有输入/产物保持不变。

### 具体实施选择

1. 八个profile登记direction_mode、cf_back、new_relations、edge_features、placebo。EP0实测各任务回边不足50，因此cf_back一律false并拒绝传入cf_back边。recursive_method_call为structure；MOD_APPLY按应用调用归call，真正守卫关系GUARDS归guard。该分类没有把modifier应用解释成授权证明。
2. merge基础边完全复用reflect_graph；typed基础边各自保留正向和显式REV_，顺序/重复边不去重。DFG全部交给冻结materialize处理，保留已有双向规则。原始REV_拒绝；新关系键不得与已有键冲突。
3. 文档同时要求二元materialize返回值和key_map，故在rel_meta已有base/reverse/family之外附anchor_key，并通过parameter_key_map提取非空映射。typed反向映射到原G3R的反射承载键；DFG和merge为同名键。merge的reverse=false只指无REV_前缀，不表示承载边单向。这是接口落实，没有修改方向设计。
4. 复制器参考diagnostics8c/placebo.py，来源SHA写在文件头。全部非关系参数逐位复制；有来源的relation_att/msg/pri逐行复制；缺来源只允许E1及其REV_。规范键字符串固定为compact ASCII JSON三元数组，种子int(SHA256前16个十六进制字符)。每关系局部CPU Generator依次生成att和msg，范围±sqrt(6/((H+R_anchor)*dk²))，pri=1，不消耗全局随机状态。保留每层复制数量、范围和种子格式收据。
5. 构造器以10000+fold（node）、11000+fold（contract）生成新鲜G3R，fit种子加1000000仅记录未使用。深拷贝原模型，再重建DGL、inp副本、canonical顺序、关系id、共享投影层和metapath；原前向、池化、归一化及dropout代码复用。CPU构造置于fork_rng，不加载旧训练权重。未来传入E1边时先在私有副本移除它们构造G3R锚，再在派生副本接入；本轮不生成E1语义边。
6. dfg_profile=G3R只保留锚来源，edge_profile表达实际剖面。G3R委托旧深校验；typed复用中立浅校验并在EdgeSem内独立核对身份、监督掩码、标签、pooling、特征、schema、端点和metadata映射。原深校验拒绝typed是预期测试，未修改旧入口或伪装checkpoint身份；正式适配留EP7。
7. 属性/安慰剂剖面当前只完成注册；模型构造明确报未实现，避免误用无属性层。带属性剖面要求未来真实EdgeAwareHGTLayer，不接受仅类名相同的其他层。没有启动EP6。
8. 真实验收沿用EP0的8H历史N-anon-s夹具和图/特征SHA，只回答关闭增强是否复现同一输入，不选择匿名作为新主视图。收据config原样记录历史cuda:0配置；实际为CPU、CUDA_VISIBLE_DEVICES为空、cuda_initialized=false。typed反向用mean(logits²)，不用标签定义目标；原装配仍核验标签完整性。

以上均为模板指定行为或接口表示的明确化，没有采用需替换方案的新设计。首轮定向测试发现现有合成CFG使用if_true/if_false而注册表只列真实图的pos_next/neg_next，导致19通过、2失败、9错误、4未选；仅EdgeSem补两个control别名。保存修复前源码和失败日志，修正后30通过、4未选，再执行完整套件。这是新注册表缺项修复，不改变冻结CFG、真实图或实验口径。

### CPU结果

| 任务/剖面 | fold | canonical关系数 | 参数量 | 构造秒数 | 验收 |
|---|---:|---:|---:|---:|---|
| reentrancy_node/G3R | 0 | 212 | 5,111,012 | 20.860 | 逐位等价 |
| reentrancy_node/G3R | 9 | 212 | 5,111,012 | 20.976 | 逐位等价 |
| reentrancy_node/G3R-T | 0 | 220 | 5,176,676 | 20.178 | 有限前后向 |
| access_control_node/G3R-T | 0 | 234 | 5,291,588 | 8.446 | 有限前后向 |

G3R两折规范键、端点、全部参数和eval输出逐位相同，最大绝对差0；fold0 state digest还与EP0 cpu_A一致。G3R-T完整关系分布与EP0 typed逐项相同；每层复制220/234行，全部有来源，有限值前后向成功。重入typed比merge共增加65,664参数（2层）；参数增加来自独立反向关系行，不是新增节点特征。访问控制typed参数5,291,588。所有原图fingerprint不变。

构造时间为本机单次CPU总入口时间，包含重建与校验，不作为GPU估计。两任务低于20边的关系分别94/114，PROGRESS.md本节逐条给出；没有删除、共享或重初始化这些关系。typed改变关系分组及均值聚合分母，后续分数差异不能只归结为方向语义。

### 验收、文件身份与命令

EdgeSem149、NodeSem1353、DFG v2 2653，共4155通过。新增34项EdgeSem测试包含两个真实G3R折、两个typed任务、合成node/contract等价、RNG独立、重复顺序与键冲突、篡改端点/ID/特征/掩码/映射/层类型拒绝。全部CPU，训练0、optimizer step0、GPU运行0，没有新checkpoint或生产图。

before.json绑定750份冻结源码、354项_code_refs、43份其他EdgeSem源码、287份历史产物、8H plan/seal与三文档原始字节。ep1_verify还只读检查697项输入引用、8H.load和每个收据/日志SHA，最终结论在verification.json。audit_plan.json在最终全量套件前绑定核心源码及选择；summary.json同时绑定报告/验收脚本与全部CPU探针。原文档追加前字节分别HANDOVER290093、training_changes1068848、PROGRESS11776，UTF-8/CJK检查只验新增内容，旧前缀逐字节保留。

实际环境mando，CUDA_VISIBLE_DEVICES为空、PYTHONDONTWRITEBYTECODE=1、OMP/MKL各2线程、冻结TREE_SITTER_LIB_DIR。执行：
- python -B -m scripts.edge_sem.recon.ep1_common
- ep1_run --name unit_tests / unit_tests_control_aliases 包装定向pytest，失败和成功均独立保存
- ep1_run --name edge_tests / nodesem_tests / dfg_tests -- -m pytest -q -p no:cacheprovider <相应tests目录>
- ep1_run --name collect_report -- -m scripts.edge_sem.recon.ep1_report
- ep1_run --name doc_check -- -m scripts.node_sem.doc_check --expect-cjk <三个路径:上述字节数> scripts/edge_sem/EP1_REPORT.md
- ep1_run --name verify -- -m scripts.edge_sem.recon.ep1_verify

ep1_run均通过python -B -m scripts.edge_sem.recon.ep1_run调用，完整argv/耗时/日志SHA保存在execution。首个正式EdgeSem测试设置EDGESEM_EP1_RECEIPTS=<批次>/probes并排他写入四份成功收据，常规测试不设此变量。没有重跑成功实验以改善结果。

### 停止位置

本轮交付EP1并本地提交，不自动push、EP2、新语义边构建、GPU或训练。历史EP0e gate仍false，EP1结构gate为true，两者口径不同。EP2中的库重载及outer call_option调整未实现，其他待审批设计不在本轮默认通过。最终实验将在显存充足服务器另建批次；本机RTX3050 4GiB只约束当前开发。产物写入WSL，不向C盘新增大型缓存。


## 105. EdgeSem EP2：受限调用修正与MOD_APPLY/CALL_SITE增量（Codex，2026-11-10）

### 任务来源与实施选择

before.json绑定r9 HEAD 799865ec79f085ab100d009aadd8fed7a9a048f7与PROMPTS SHA 362d1d6462c39adaf16b10aef56f7c78386f76f8dafcce992f0cf04a02436455。开始时ff-only同步已为最新。每任务manifest绑定原F0/F3、plan、store、audit、源码、实现文件及JSONL/Audit SHA；不把文件名相同当作身份相同。

最终ep2_verify.py核对750份冻结源码、354项DFG _code_refs、51份其他EdgeSem源码、321份旧产物、697项输入引用与8H只读load；逐条验证新边端点AST锚点、来源证据及调用审计。将内存副本新增边移除后，整图指纹必须与原图相同。三文档原字节前缀不变，追加内容及新报告通过UTF-8/中文检查。通过收据保存在verification.json；summary.json与两份probes保存计算结果。

- 修改 call_resolve.py；新增 build_f4.py。
- 新增 tests/test_call_fix.py、test_build_f4_calls.py、test_build_f4_model.py、fixtures/ep2_calls.sol；只收紧更新 test_call_resolve.py 的 r9 例外断言。
- 新增 recon/ep2_common.py、ep2_call_fix.py、ep2_run.py、ep2_report.py、ep2_verify.py。
- 新增 EP2_REPORT.md 和 artifacts/ep2_v1；只追加三份既有记录文档。

1. r9 已明确要求两项修正：库方法先按“形参个数=实参+1、首参数规范类型=接收者类型”筛选再要求唯一；外层 call_option 只分类 address_builtin/call_option，不制造函数目标。同首参类型仍有多个候选就保留不确定。
2. 用户批准冻结 Projector 仅为 AST 编号、类型、坐标做 label 结构身份核验（call_c43ebd18ece144ba813d112d5caad2d3）。建边规则不使用漏洞标签、预测或 label 语义文本；标识符拼写只用于 AST 声明引用绑定，不按名称推断漏洞。未改 Projector。
3. r9 的预计18个直接修复之外，既有 receiver_type 递归自然恢复4个链式调用。用户批准保留实际22个新增、334/347与13个剩余（call_839a863f2dcb4911bdbeac95e9dcac0a）；没有新增类型推断规则。decisions.json、decisions_chain.json 保存决定。
4. add_edges 返回它自己创建的独立深拷贝；即使误传原图，也先完整校验后只修改副本。调用方必须使用返回值。所有旧节点、顺序、属性及原边key/属性不变；不写新gpickle。
5. MOD_APPLY 延用冻结 GuardAnalyzer 的作用域、继承、参数绑定和单一占位符规则，只表达应用关系，不证明权限保护。CALL_SITE 保留kind；每个语句的嵌套调用按精确AST身份枚举，同语句到同定义只建一条边，但保留每次调用证据。
6. 正式边基于 original 源码/F3；CPU模型等价探针沿用EP1绑定的历史8H特征夹具，不意味着重新启用匿名主实验。config中保存的cuda:0是历史配置，实际执行CUDA_VISIBLE_DEVICES为空、cuda_initialized=false。

### §0先验收再建边

两个节点任务都在各自冻结的347个EP0e候选上从312增到334，即96.2536%；各新增22个、剩余13个、候选集外绑定0。重入558/558、访问控制552/552个旧成功调用逐字段保持；修正逐条列表及旧绑定比较存于call_fix/<task>.json。

EP0d两项硬条件仍通过：重入投影257/259=99.2278%、未确定16/259=6.1776%；访问控制266/268=99.2537%、未确定14/268=5.2239%。这是已确认集合的投影覆盖，不是所有真实调用的语义召回。

这是看到EP0e结果后的修正。历史EP0e的312/347=89.9135%及90%门槛“未通过”原样保留，新334/347只作描述，不能据此改写预登记结论。两个call_fix运行成功并写出第0节报告后，才启动真实建边；时间顺序纳入最终核验。

| §0原始调用池unknown原因 | 重入修正前→后 | 访问控制修正前→后 |
|---|---:|---:|
| receiver_or_member_not_confirmed | 104→82 | 74→52 |
| unbound_or_unsupported_identifier | 61→61 | 36→36 |
| unsupported_callee_shape | 353→0 | 4→1 |


### 真实覆盖、失败分布与EP0对照

| 任务 | 文件实例 | MOD_APPLY | CALL_SITE | 合计正向边 | EP0预计MOD/CALL | EP0e CALL候选 |
|---|---:|---:|---:|---:|---|---:|
| reentrancy_node | 71 | 178 | 570 | 748 | 178/180 | 548 |
| access_control_node | 57 | 195 | 564 | 759 | 195/186 | 542 |

| 口径 | 重入节点 | 访问控制节点 |
|---|---:|---:|
| 修饰器唯一解析/应用次数 | 178/187 = 95.1872% | 195/204 = 95.5882% |
| 已解析调用可投影/已解析调用次数 | 578/580 = 99.6552% | 572/574 = 99.6516% |

修饰器继承绑定88/86，各9个modifier_binding失败；not_unique/not_in_graph/自环/重复均0。调用580/574次唯一绑定，其中各2次缺精确图投影、8次重复；重复证据保留，边去重。解析率分母按实际调用或应用次数，不把98%以上的投影率写成真实语义召回。

| 已绑定调用kind（去重前） | 重入节点 | 访问控制节点 |
|---|---:|---:|
| internal | 198 | 208 |
| inherited | 7 | 6 |
| library | 372 | 357 |
| overload_arity | 3 | 3 |

| 调用事件结果 | 重入节点 | 访问控制节点 |
|---|---:|---:|
| address_builtin | 1191 | 560 |
| builtin | 1443 | 1682 |
| call_option | 355 | 340 |
| cast_member | 22 | 20 |
| duplicate | 8 | 8 |
| emitted | 570 | 564 |
| event_or_struct | 11 | 22 |
| external_member | 69 | 31 |
| new_contract | 7 | 3 |
| not_in_graph | 2 | 2 |
| overload_unresolved | 10 | 10 |
| super | 3 | 3 |
| unknown | 139 | 87 |

语句子树分母3830/3332，§0原始调用审计覆盖其他AST位置，unknown原因不可直接混算。重入外层调用修正351次unknown→address_builtin、2次→call_option；访问控制3次→call_option。前者不是新CALL_SITE。

### 模型、测试与失败记录

| 任务/fold0 | G3R-T→G4R canonical数 | 新canonical行/层 | G4R参数量 | 构造秒数 | 前后向秒数 |
|---|---|---:|---:|---:|---:|
| reentrancy_node | 220→232 | 12 | 5,275,172 | 23.336 | 4.495 |
| access_control_node | 234→246 | 12 | 5,390,084 | 9.955 | 2.803 |

两任务空E1的G4R与G3R-T在canonical键、端点、全部参数和eval输出逐位相同。加入本轮E1后，通过独立validate_registration；每层12个新canonical行（含显式REV_）按已有relation_seed及锚模型Xavier范围逐位核验，第二次新鲜构造相同。共享的全部非关系参数和旧关系行均与G3R-T逐位一致。

每个任务参数增加98,496。一次CPU前后向采用mean(logits²)，只检查有限值和可微性，不使用监督目标、不调用optimizer，step=0。装配保留冻结的标签完整性核验。构造与计算时间为本机单次记录，不是性能基准或训练耗时。原F3文件SHA与内存图指纹保持。

完整CPU回归：EdgeSem 177 passed、NodeSem 1353 passed、DFG v2 2653 passed，共4183项，无跳过。EdgeSem较EP1增加28项，覆盖库重载/调用选项、改名/遮蔽反例、修饰器继承/参数/占位符、语句去重、边篡改拒绝、标签扰动不变性和真实G4R模型闸门。既有依赖弃用警告保留。

三个真实文件的期望先人工核对源码并固定source SHA，再运行构建器：reentrancy_bonus.sol为0条MOD_APPLY与1条withdrawReward调用；rubixi.sol为6条MOD_APPLY与3条CALL_SITE；unprotected0.sol两类均0，不能因为定义了未应用的modifier就补边。

保留三次开发失败及对应源码快照：
- call_fix_tests：新测试相对导入在非package目录收集失败，改为绝对导入。
- call_fix_tests_import：88通过、2失败；旧等价断言把内置now的legacy_type为空误当作不应改变。仅允许r9指定的同名重载在参数个数与规范接收者类型唯一匹配时差异，其他绑定继续严格比较；修正后90通过。
- builder_tests：14通过、3失败；NetworkX MultiDiGraph.get_edge_data第三个位置参数是key，改用default={}关键字。修正后17通过。

日志在execution/，旧实现快照在development/；没有覆盖失败记录，也没有重跑任何正式训练。全部修改完成后才执行三套完整回归，不把这些开发失败写成新增实验。

### 复现与交付

实际执行（mando、CPU；原TREE_SITTER_LIB_DIR、PYTHONDONTWRITEBYTECODE=1、OMP/MKL各2）：

    python -B -m scripts.edge_sem.recon.ep2_common
    python -B -m scripts.edge_sem.recon.ep2_run --name call_fix_tests_legacy_type -- -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_call_fix.py scripts/edge_sem/tests/test_call_resolve.py
    python -B -m scripts.edge_sem.recon.ep2_run --name call_fix_reentrancy_node -- -m scripts.edge_sem.recon.ep2_call_fix --task reentrancy_node
    python -B -m scripts.edge_sem.recon.ep2_run --name call_fix_access_control_node -- -m scripts.edge_sem.recon.ep2_call_fix --task access_control_node
    python -B -m scripts.edge_sem.recon.ep2_run --name builder_tests_multigraph -- -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_build_f4_calls.py
    python -B -m scripts.edge_sem.recon.ep2_run --name build_reentrancy_node -- -m scripts.edge_sem.build_f4 --task reentrancy_node --out scripts/edge_sem/artifacts/ep2_v1/reentrancy_node
    python -B -m scripts.edge_sem.recon.ep2_run --name build_access_control_node -- -m scripts.edge_sem.build_f4 --task access_control_node --out scripts/edge_sem/artifacts/ep2_v1/access_control_node
    python -B -m scripts.edge_sem.recon.ep2_run --name edge_tests -- -m pytest -q -p no:cacheprovider scripts/edge_sem/tests
    python -B -m scripts.edge_sem.recon.ep2_run --name nodesem_tests -- -m pytest -q -p no:cacheprovider scripts/node_sem/tests
    python -B -m scripts.edge_sem.recon.ep2_run --name dfg_tests -- -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
    python -B -m scripts.edge_sem.recon.ep2_run --name collect_report -- -m scripts.edge_sem.recon.ep2_report
    python -B -m scripts.edge_sem.recon.ep2_run --name doc_check -- -m scripts.node_sem.doc_check --expect-cjk HANDOVER.md:291526 docs/training_changes_2026-10-07.md:1076536 scripts/edge_sem/PROGRESS.md:25964 scripts/edge_sem/EP2_REPORT.md scripts/edge_sem/artifacts/ep2_v1/call_fix/REPORT.md
    python -B -m scripts.edge_sem.recon.ep2_run --name verify -- -m scripts.edge_sem.recon.ep2_verify

首次正式edge_tests还设置EDGESEM_EP2_RECEIPTS为新批次probes绝对路径，成功才排他写入两份收据。日常回归不设置该变量；已有目录和收据拒绝覆盖。命令精确argv、开始时间、退出码、耗时与日志SHA均在execution/，不应照此再次运行覆盖已完成批次。

仍未实现GUARDS、边属性、EdgeAwareHGT层和正式checkpoint/训练调度；本轮G4R仅有MOD_APPLY/CALL_SITE部分E1。每任务9个modifier绑定失败、10个同参数数重载、3个super以及其他unknown按原规则保留；每任务2个已解析调用缺精确图投影，不做邻近节点补边。MOD_APPLY不能单独证明访问控制，CALL_SITE也不等于完整跨文件或动态调用分析。

最终实验将在显存充足的服务器另建批次；当前RTX3050 4GiB只限制本机开发，本轮没有部署或验收服务器。全部产物留在WSL，未向C盘另写大型缓存。本轮无GPU、无训练、无新权重，停止于EP2；按共享流程本地提交，不自动推送或进入EP3。


## 106. EdgeSem EP3：守卫证据建边与归档回归（Codex，2026-11-10）

起点edge-sem f138c6b2b42cc2131866005deaf6d98bb070f651；PROMPTS r10 SHA 5946f94a53dd04f4e73a62967e0ef15f3e85f958f680bc00351deda5890ab00f。先读取§4.1及方案/EP3要求，ff-only同步确认已为最新；旧历史文档只追加。

### 实施与批准记录

修改build_f4.py和tests/test_build_f4_model.py；新增guard_edges.py、recon/ep3_common.py、ep3_archive.py、ep3_run.py、ep3_report.py、ep3_verify.py；新增tests/test_build_f4_guards.py、test_build_f4_guards_model.py和fixtures/ep3_guards.sol。报告EP3_REPORT.md，独立产物artifacts/ep3_v1。旧guard_source、call_resolve、DFG、NodeSem、作者代码及全部既有产物不改。

1. 每文件复用同一个GuardAnalyzer，目标仅为精确投影且AST类型属于STATEMENTS的节点，含条件/循环和修饰器体语句；定义节点不作GUARDS目标。非修饰器直接使用_anchor，映射缺失则保存完整审计并阻止任务manifest封存，不猜测邻近语句。
2. 修饰器来源由既有modifier_guard_sources取inner_anchor；每个目标的modifier记录必须位于for_node列表末尾，并与来源列表逐项public_record相等。GUARDS直接从修饰器体守卫到被修饰语句，保留invocation_anchor用于溯源，不经过MOD_APPLY。继承使用同文件原冻结绑定。
3. 同一源/目标只建一条GUARDS，evidence按for_node原顺序保留全部记录，顶层kind为去重排序列表。operand_classes保留msg.sender、timestamp等原始值，未映射成caller_identity。loop_cond的空operand_classes保留冻结设计；public_record实际还有offset=0，也原样保留，不将它当成新属性。
4. unknown目标仍保留已确认的守卫边；自环计数而不建边。add_edges对GUARDS两端增加STATEMENTS校验，其他两类角色校验不变，仍返回独立深拷贝。
5. 用户批准显式只读EP2归档加载（call_77a0cd9dcd464ce3b3ab20d7ad8bb54f）：旧manifest绑定build_f4 SHA，正常加载在实现变化后仍拒绝。ep3_archive核对旧verification/summary/报告、旧源码SHA、预修改快照及所有输入/产物；只允许两个固定EP2 manifest、两个明确修改文件的快照例外，旧plan/seal/产物不改。EP2模型回归改用该显式入口；默认生产load_edges仍检查当前SHA。
6. 延续已批准的Projector结构身份边界，只允许冻结代码读取label中的AST编号/类型/坐标。建边不使用漏洞标签、预测、标识符名字的漏洞含义；函数名只为最大入边位置的诊断显示，声明名字只参与原绑定过程。

### 真实结果与统计口径

| 任务 | 文件实例 | MOD_APPLY | CALL_SITE | GUARDS正向边 | 守卫记录 | 多证据边 | unknown目标 |
|---|---:|---:|---:|---:|---:|---:|---:|
| reentrancy_node | 71 | 178 | 570 | 6921 | 6956 | 31 | 12 |
| access_control_node | 57 | 195 | 564 | 4502 | 4537 | 31 | 12 |

两个任务分别完成71、57个文件实例。GUARDS记录6956/4537，逐文件与EP0/RECON完全一致，无目标集合差异。非修饰器6340/6340、3822/3822，修饰器616/616、715/715全部精确映射；没有映射缺失或自环。去重后6921/4502条，和EP0b预计数量完全一致。

每任务31条边含多条证据，kind组合均为internal_check；共35条重复记录被合并到这些边，记录本身未删除。所有MOD_APPLY与CALL_SITE JSON行按规范化文本排序后逐行复现EP2（178/570、195/564），不仅核对汇总数。

每任务12个guard_status=unknown目标，其中2个仍有已确认GUARDS入边，保持未知状态。EP2的9个未解析modifier_invocation全部属于构造函数头，冻结一般标识符解析均为contract_declaration；原modifier成员查找为空，失败原因modifier_binding保持，因此不增加MOD_APPLY，也不把基类构造应用当成修饰器守卫。

| kind | 重入记录/映射 | 访问控制记录/映射 |
|---|---:|---:|
| require | 4082/4082 | 2586/2586 |
| if_branch | 994/994 | 748/748 |
| early_exit | 1008/1008 | 226/226 |
| loop_cond | 175/175 | 181/181 |
| modifier | 616/616 | 715/715 |
| internal_check | 81/81 | 81/81 |

| 任务 | 分母 | 节点数 | 平均GUARDS入边 | 中位数 | 最大值 |
|---|---|---:|---:|---:|---:|
| reentrancy_node | 全部原F3节点（含env） | 12223 | 0.566228 | 0 | 13 |
| reentrancy_node | 作者节点（不含env） | 12036 | 0.575025 | 0.0 | 13 |
| reentrancy_node | 本轮语句目标 | 6635 | 1.043105 | 1 | 13 |
| access_control_node | 全部原F3节点（含env） | 7892 | 0.570451 | 0.0 | 13 |
| access_control_node | 作者节点（不含env） | 7710 | 0.583917 | 0.0 | 13 |
| access_control_node | 本轮语句目标 | 4664 | 0.965266 | 1.0 | 13 |

| 任务 | 文件/函数 | source SHA256 | 最大值节点ID |
|---|---|---|---|
| reentrancy_node | buggy_24.sol/invest | 56a65952a6be4eaf4f21d09d2e2c10d99dfebfb0cf85bf16b7e085af76197bdb | 1868, 1869, 1870 |
| access_control_node | buggy_24.sol/invest | 1c5ac378add0c2d531237ca87366e49101a7002528c81a90f8355d9bc66c2a4b | 689, 690, 691 |

### CPU模型与验收

| 任务/fold0 | G3R-T→G4R canonical数 | 相对EP2新增GUARDS行 | 全部E1新行/层 | 参数量 | 构造秒数 | 前后向秒数 |
|---|---|---:|---:|---:|---:|---:|
| reentrancy_node | 220→274 | 42 | 54 | 5,619,908 | 24.695 | 5.436 |
| access_control_node | 234→292 | 46 | 58 | 5,767,652 | 10.453 | 3.289 |

两任务空E1的G4R与G3R-T在canonical键、端点、全部参数及eval输出逐位相同。完整三关系加入后通过独立validate_registration。相对EP2新增GUARDS/REV_GUARDS规范关系42/46行；加上原12行MOD_APPLY/CALL_SITE，共54/58行E1参数/层，全部用原relation_seed与锚模型Xavier范围逐位核对，重复新鲜构造相同；所有共享参数及旧关系行保持与G3R-T一致。

CPU目标为mean(logits²)，前向/反向有限、optimizer step=0；不是监督训练或检测成绩。构造/前后向时间只是本机单次记录，不能据此推断GPU显存或训练性能。历史8H特征仍只作EP1/EP2延续的CPU等价夹具，不决定后续主视图。记录中的config.device=cuda:0来自历史配置；实际CUDA_VISIBLE_DEVICES为空、cuda_initialized=false。

全部新增规范键及小于20条边的单列清单见同批EP3_REPORT.md与PROGRESS.md，probes JSON包含全部canonical计数；没有按支持量删边或共享参数。

完整CPU回归：EdgeSem 198、NodeSem 1353、DFG v2 2653，合计4204项通过，无跳过。新增19项守卫/归档用例及2项真实模型闸门；原EP2模型测试仍运行。覆盖require、时间/假分支极性、内部检查多证据、双修饰器/继承、基类构造unknown、未知情况下保留已知边、early_exit、算术、循环/条件目标、缺失精确来源、非法GUARDS角色、输入不变与归档摘要篡改拒绝。

首次guard_unit_tests为35 passed、1 failed：诊断代码错误地只查询ClosedScopeJ.declarations，它仅包含合约成员，不包含合约声明，因此基类构造函数名的声明类型为空。修正为使用冻结AstSemantics.resolve_identifier输出声明类型，同时保留modifier_scope_declaration_types/anchors原查询结果。这个修正只影响描述，不修改任何绑定、守卫或边选择规则。失败日志与原guard_edges源码快照保存在execution/和development/，修正后的guard_unit_identifier为36 passed。未覆盖失败现场，真实建边与模型闸门均一次通过，无训练重试。

最终只读ep3_verify核对750份冻结源码、354项DFG计算引用、60份其他EdgeSem源码、389份历史产物、697项输入引用和8H load。按原源码重新取得每个语句的冻结守卫序列，逐条核对JSONL的节点身份、锚点、来源、极性、原始操作数类别、顺序及全部证据；同时核对EP2行、逐节点入度及模型canonical边数。移除内存副本新增边后，指纹必须与原F3完全相同。验证收据见verification.json；三文档原字节前缀保持且UTF-8/中文检查通过。

### 实际命令与交付

实际命令（mando、CPU；TREE_SITTER_LIB_DIR沿用原值，PYTHONDONTWRITEBYTECODE=1，OMP/MKL各2）：

    python -B -m scripts.edge_sem.recon.ep3_common
    python -B -m scripts.edge_sem.recon.ep3_run --name guard_unit_identifier -- -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_build_f4_guards.py scripts/edge_sem/tests/test_build_f4_calls.py
    python -B -m scripts.edge_sem.recon.ep3_run --name build_reentrancy_node -- -m scripts.edge_sem.build_f4 --task reentrancy_node --out scripts/edge_sem/artifacts/ep3_v1/reentrancy_node
    python -B -m scripts.edge_sem.recon.ep3_run --name build_access_control_node -- -m scripts.edge_sem.build_f4 --task access_control_node --out scripts/edge_sem/artifacts/ep3_v1/access_control_node
    python -B -m scripts.edge_sem.recon.ep3_run --name edge_tests -- -m pytest -q -p no:cacheprovider scripts/edge_sem/tests
    python -B -m scripts.edge_sem.recon.ep3_run --name nodesem_tests -- -m pytest -q -p no:cacheprovider scripts/node_sem/tests
    python -B -m scripts.edge_sem.recon.ep3_run --name dfg_tests -- -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
    python -B -m scripts.edge_sem.recon.ep3_run --name collect_report -- -m scripts.edge_sem.recon.ep3_report
    python -B -m scripts.edge_sem.recon.ep3_run --name doc_check -- -m scripts.node_sem.doc_check --expect-cjk HANDOVER.md:293293 docs/training_changes_2026-10-07.md:1087897 scripts/edge_sem/PROGRESS.md:37100 scripts/edge_sem/EP3_REPORT.md
    python -B -m scripts.edge_sem.recon.ep3_run --name verify -- -m scripts.edge_sem.recon.ep3_verify

首次完整EdgeSem回归设置EDGESEM_EP3_RECEIPTS为本批probes绝对路径，成功后排他写两份CPU收据。日常测试不设置它；所有输出目录/收据拒绝覆盖。精确argv、耗时、退出码与日志SHA存于execution/。不要再次运行这些命令覆盖已完成批次。

GUARDS表达冻结分析器支持范围内的词法/受限调用守卫证据，不证明完整控制依赖、授权正确性或漏洞防护有效。MOD_APPLY、CALL_SITE、GUARDS三种E1关系现已接入；E2边属性、EdgeAware层、正式执行器与效果评估仍属于后续Prompt，EP3不实现EP4。现有loop_cond操作数为空、unknown及调用覆盖局限保留。EP0e原312/347门槛未通过的历史结论不改写。

最终实验将在显存充足的服务器另建批次，本机RTX3050 4GiB仅限制当前开发；本轮未部署服务器、未测GPU显存、未训练。产物保存在WSL，未向C盘另存大型缓存。D1主视图、D2训练协议与D3七类冻结仍须在训练前按文档确认；本轮没有据CPU夹具默认批准它们。按共享流程本地提交，停在EP3，不自动push。


## 107. EdgeSem EP4：通用F4与确定性边属性（2026-11-10，修改AI：Codex）

按PROMPTS.md r11完成EP4：通用F4构建、74维边属性、两任务端点检验与共同核心位。属性从原名源码、冻结事实和封存L1–L3证据计算；反向边留模型接入时复制正向向量。本轮未训练、未用GPU，没有检测性能或显存结论。旧图、标签、折、特征、初值、checkpoint和计划不改。

## 通用构建与历史一致性

生产build_f4/guard_edges去除recon和EP2/EP0运行依赖；历史比对移至recon/ep4_rebuild.py。新manifest版本edgesem-f4-v1，默认加载拒绝旧版本；历史产物显式只读核验。两个节点任务的新边与EP3逐字节一致，守卫分类和映射计数不变。

| 任务 | MOD_APPLY | CALL_SITE | GUARDS | 守卫记录 | 普通映射 | modifier映射 | unknown目标 |
|---|---|---|---|---|---|---|---|
| access_control_contract | 526 | 1247 | 8098 | 8165 | 6767/6767 | 1398/1398 | 59 |
| access_control_node | 195 | 564 | 4502 | 4537 | 3822/3822 | 715/715 | 12 |
| reentrancy_contract | 547 | 1317 | 10172 | 10274 | 8928/8928 | 1346/1346 | 18 |
| reentrancy_node | 178 | 570 | 6921 | 6956 | 6340/6340 | 616/616 | 12 |


合约任务只验证通用构建入口，不进入本机E-A/E-B。重入合约549个modifier应用去重为547条边；访问控制527个去重为526条。旧EP0访问控制计数528额外遍历了一个fallback_receive_definition，正式MOD_APPLY固定仅针对function_definition/constructor_definition。文件0x0d689d1d3ef39e379329d9fc88eabceccc1215a0.sol，源码SHA ac6e70721c9d4ff51c6c6653195b62892672321253cf38883bd5d4d771bb82de，fallback偏移3383，modifier跨度3409–3418。未扩展规则迎合旧计数；守卫记录10274/8165均与EP0一致，映射缺失为0。证据见development/contract_scope.py及execution/contract_scope.log。

## 属性产物和端点筛选

| 任务 | 属性行 | 全零行 | 全零比例 | 含缺项/未知诊断行 |
|---|---|---|---|---|
| access_control_node | 21830 | 2728 | 12.497% | 9530 |
| reentrancy_node | 31372 | 2786 | 8.881% | 14562 |


有效目录：scripts/edge_sem/artifacts/ep4_v1/attributes_attempt3。每任务有attrs.npz、manifest/seal、stats.json、diagnostics.json、fact_provenance.json和endpoint_test.json；共同layout/selection封存74维布局和共同筛选。uint8二值矩阵通过文件、端点、关系及多重边序号精确对齐；来源SHA、行序及numeric_digest均核验。

核心46维：[0, 1, 2, 5, 7, 8, 9, 10, 11, 12, 13, 17, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 31, 32, 34, 35, 36, 37, 39, 40, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 68, 69, 71, 72]。

上下文26维：[3, 4, 16, 18, 30, 41, 42, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 69, 70, 71, 72, 73]；unknown位可同时属于两组。

两任务都全零而未纳入核心的候选：[6, 14, 33, 38]；第15位始终停用。

| 核心位 | 名称 | 共同决定 |
|---|---|---|
| 0 | ctrl_src_dominates_dst | undetermined |
| 1 | ctrl_dst_postdominates_src | undetermined |
| 2 | ctrl_branch_contains_ext_call | undetermined |
| 5 | var_kind_return_var | undetermined |
| 7 | value_shape_mapping | core |
| 8 | value_shape_array | core |
| 9 | value_shape_address | core |
| 10 | value_shape_integer | core |
| 11 | value_shape_bool | undetermined |
| 12 | value_shape_bytes_string | core |
| 13 | value_shape_struct_contract | core |
| 17 | def_kind_compound | undetermined |
| 19 | def_kind_incdec_or_delete | core |
| 20 | def_loop_carried | core |
| 21 | use_path_crosses_ext_call | core |
| 22 | use_context_condition | core |
| 23 | use_context_call | core |
| 24 | use_context_arithmetic | undetermined |
| 25 | use_context_state_write_value | core |
| 26 | use_context_return | core |
| 27 | arith_op_additive | undetermined |
| 28 | arith_op_multiplicative | undetermined |
| 29 | arith_op_exponent | undetermined |
| 31 | write_access_indexed | core |
| 32 | write_access_member | undetermined |
| 34 | write_op_assign | core |
| 35 | write_op_increase | undetermined |
| 36 | write_op_decrease | undetermined |
| 37 | call_low_level | undetermined |
| 39 | call_sends_value | undetermined |
| 40 | call_return_checked | undetermined |
| 43 | guard_kind_require | core |
| 44 | guard_kind_if_branch | core |
| 45 | guard_kind_early_exit | core |
| 46 | guard_kind_loop_cond | core |
| 47 | guard_kind_modifier | core |
| 48 | guard_kind_internal_check | undetermined |
| 49 | guard_operands_caller_identity | core |
| 50 | guard_operands_block_time | core |
| 51 | guard_operands_amount_balance | core |
| 52 | guard_operands_external_result | core |
| 53 | guard_operands_hash | core |
| 68 | unk_cfg | unknown位随限定字段归组 |
| 69 | unk_dfg | unknown位随限定字段归组 |
| 71 | unk_state | unknown位随限定字段归组 |
| 72 | unk_guard | unknown位随限定字段归组 |


门槛固定：同关系同侧至少2条边且至少一条为1才算合格；汇总合格数≥30且恒定比例≥99%时移入上下文。任一任务判为端点便移出共同核心；两侧不足30则保留并标未判定。未判定不等于已证明是独立边信息。unknown位随限定字段归组，不参与端点检验。筛选不使用标签或模型分数。

需要保留的实质局限：共同核心里有17个已知属性位仍是样本量不足的未判定项；它们按预登记规则保留，不作为新增独立信息已获证实。READS_STATE/ENV_FLOW等关系的use_context没有精确dfg.to来源，全0不表示没有上下文；end_if和部分控制边缺少可映射的语义CFG端点，unk_cfg比例高。后续解释与规则基线须读取相应unknown/缺口记录，本轮不扩展冻结事实来填补。

## 每关系每组非零比例

### access_control_node

| 关系 | 边数 | 全零 | control | var_kind | value_shape | def_kind | data_path | use_context | arith_op | write_access | write_op | call | guard_kind | guard_operands | context | env_kind | unknown | library |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CALL_SITE | 564 | 2.660% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 26.950% | 0.000% | 0.000% | 69.504% | 0.000% | 11.879% | 62.057% |
| DATA_DEF_USE | 3923 | 0.000% | 0.000% | 100.000% | 98.929% | 98.751% | 33.520% | 12.388% | 0.357% | 0.000% | 0.000% | 0.688% | 0.000% | 0.000% | 96.227% | 0.000% | 3.135% | 0.000% |
| ENV_FLOW | 1948 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 99.846% | 85.010% | 4.825% | 0.000% |
| GUARDS | 4502 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 100.000% | 57.774% | 88.627% | 0.000% | 20.347% | 0.000% |
| MOD_APPLY | 195 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 99.487% | 85.641% | 100.000% | 0.000% | 0.000% | 0.000% |
| READS_STATE | 1091 | 0.000% | 0.000% | 0.000% | 92.851% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 98.350% | 0.000% | 24.198% | 0.000% |
| WRITES_STATE | 767 | 0.000% | 0.000% | 0.000% | 89.570% | 0.000% | 0.000% | 0.000% | 0.000% | 100.000% | 98.044% | 0.000% | 0.000% | 0.000% | 84.355% | 0.000% | 22.034% | 0.000% |
| end_if | 221 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 31.674% | 0.000% | 100.000% | 0.000% |
| external_call | 688 | 68.023% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 5.523% | 0.000% | 0.000% | 29.797% | 0.000% | 0.000% | 0.000% |
| first_next_line | 73 | 0.000% | 1.370% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 93.151% | 0.000% | 98.630% | 0.000% |
| internal_call | 591 | 10.660% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 48.223% | 0.000% | 0.000% | 69.036% | 0.000% | 0.000% | 0.000% |
| neg_next | 239 | 0.000% | 26.360% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 34.728% | 0.000% | 74.895% | 0.000% |
| next_line | 4614 | 0.000% | 83.875% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 87.169% | 0.000% | 16.558% | 0.000% |
| pos_next | 232 | 0.000% | 81.897% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 85.776% | 0.000% | 28.017% | 0.000% |
| recursive_method_call | 2182 | 100.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% |


| 关系 | unk_cfg | unk_dfg | unk_order | unk_state | unk_guard |
|---|---|---|---|---|---|
| CALL_SITE | 0 / 0.000% | 0 / 0.000% | 67 / 11.879% | 0 / 0.000% | 0 / 0.000% |
| DATA_DEF_USE | 0 / 0.000% | 93 / 2.371% | 54 / 1.376% | 0 / 0.000% | 0 / 0.000% |
| ENV_FLOW | 0 / 0.000% | 92 / 4.723% | 54 / 2.772% | 0 / 0.000% | 8 / 0.411% |
| GUARDS | 0 / 0.000% | 0 / 0.000% | 916 / 20.347% | 0 / 0.000% | 2 / 0.044% |
| MOD_APPLY | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| READS_STATE | 0 / 0.000% | 250 / 22.915% | 166 / 15.215% | 9 / 0.825% | 12 / 1.100% |
| WRITES_STATE | 0 / 0.000% | 169 / 22.034% | 132 / 17.210% | 0 / 0.000% | 0 / 0.000% |
| end_if | 221 / 100.000% | 0 / 0.000% | 56 / 25.339% | 0 / 0.000% | 0 / 0.000% |
| external_call | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| first_next_line | 72 / 98.630% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| internal_call | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| neg_next | 177 / 74.059% | 0 / 0.000% | 64 / 26.778% | 0 / 0.000% | 0 / 0.000% |
| next_line | 744 / 16.125% | 0 / 0.000% | 370 / 8.019% | 0 / 0.000% | 12 / 0.260% |
| pos_next | 53 / 22.845% | 0 / 0.000% | 65 / 28.017% | 0 / 0.000% | 1 / 0.431% |
| recursive_method_call | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |


来源缺口：{"no_exact_dfg_to_for_this_edge": 6550, "target_dfg_inapplicable_var_kind_from_sealed_symbol": 22}。

### reentrancy_node

| 关系 | 边数 | 全零 | control | var_kind | value_shape | def_kind | data_path | use_context | arith_op | write_access | write_op | call | guard_kind | guard_operands | context | env_kind | unknown | library |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CALL_SITE | 570 | 2.456% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 27.895% | 0.000% | 0.000% | 72.632% | 0.000% | 9.825% | 63.860% |
| DATA_DEF_USE | 3469 | 0.000% | 0.000% | 100.000% | 98.789% | 98.645% | 50.649% | 31.450% | 0.922% | 0.000% | 0.000% | 6.486% | 0.000% | 0.000% | 95.734% | 0.000% | 3.488% | 0.000% |
| ENV_FLOW | 3200 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 99.906% | 93.562% | 2.594% | 0.000% |
| GUARDS | 6921 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 100.000% | 64.153% | 93.484% | 0.000% | 10.779% | 0.000% |
| MOD_APPLY | 178 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 99.438% | 84.831% | 100.000% | 0.000% | 0.000% | 0.000% |
| READS_STATE | 3070 | 0.000% | 0.000% | 0.000% | 96.059% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 99.414% | 0.000% | 8.404% | 0.000% |
| WRITES_STATE | 2254 | 0.000% | 0.000% | 0.000% | 95.031% | 0.000% | 0.000% | 0.000% | 0.000% | 100.000% | 98.846% | 0.000% | 0.000% | 0.000% | 94.676% | 0.000% | 7.542% | 0.000% |
| end_if | 379 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 63.325% | 0.000% | 100.000% | 0.000% |
| external_call | 707 | 66.195% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 12.588% | 0.000% | 0.000% | 31.683% | 0.000% | 0.000% | 0.000% |
| first_next_line | 67 | 0.000% | 1.493% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 2.985% | 0.000% | 98.507% | 0.000% |
| internal_call | 464 | 12.284% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 45.690% | 0.000% | 0.000% | 63.793% | 0.000% | 0.000% | 0.000% |
| neg_next | 1083 | 0.000% | 6.094% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 83.657% | 0.000% | 94.090% | 0.000% |
| next_line | 6355 | 0.000% | 78.993% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 80.661% | 0.000% | 21.353% | 0.000% |
| pos_next | 408 | 0.000% | 92.647% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 94.118% | 0.000% | 12.990% | 0.000% |
| recursive_method_call | 2247 | 100.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% |


| 关系 | unk_cfg | unk_dfg | unk_order | unk_state | unk_guard |
|---|---|---|---|---|---|
| CALL_SITE | 0 / 0.000% | 0 / 0.000% | 56 / 9.825% | 0 / 0.000% | 0 / 0.000% |
| DATA_DEF_USE | 0 / 0.000% | 91 / 2.623% | 54 / 1.557% | 0 / 0.000% | 0 / 0.000% |
| ENV_FLOW | 0 / 0.000% | 80 / 2.500% | 46 / 1.438% | 0 / 0.000% | 8 / 0.250% |
| GUARDS | 0 / 0.000% | 0 / 0.000% | 746 / 10.779% | 0 / 0.000% | 2 / 0.029% |
| MOD_APPLY | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| READS_STATE | 0 / 0.000% | 244 / 7.948% | 114 / 3.713% | 9 / 0.293% | 12 / 0.391% |
| WRITES_STATE | 0 / 0.000% | 169 / 7.498% | 96 / 4.259% | 0 / 0.000% | 0 / 0.000% |
| end_if | 379 / 100.000% | 0 / 0.000% | 39 / 10.290% | 0 / 0.000% | 0 / 0.000% |
| external_call | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| first_next_line | 66 / 98.507% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| internal_call | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| neg_next | 1017 / 93.906% | 0 / 0.000% | 44 / 4.063% | 0 / 0.000% | 0 / 0.000% |
| next_line | 1335 / 21.007% | 0 / 0.000% | 308 / 4.847% | 0 / 0.000% | 12 / 0.189% |
| pos_next | 41 / 10.049% | 0 / 0.000% | 53 / 12.990% | 0 / 0.000% | 1 / 0.245% |
| recursive_method_call | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |


来源缺口：{"no_exact_dfg_to_for_this_edge": 10195, "target_dfg_inapplicable_var_kind_from_sealed_symbol": 22}。

stats.json另保存每位在原作者正/负目标节点入边中的比例。正负按node_info_vulnerabilities原规则（None为0，非None为1，env排除），不是L-audit；只在属性、筛选与seal完成后读取，不参与特征、样本、阈值或核心位决定。

## 已批准调整与边界

1. call_3ed2f55f68424011a5631df0cab83e86：同一数据边可能承载多个变量。var_kind/value_shape按全部证据取并为多热，仍74维，不拆边、不任选一个变量；其他单热组不变。
2. 同一批准：use_context仅从当前src/dst精确匹配的dfg.to取sink。READS_STATE/ENV_FLOW的源缺少该字段，WRITES_STATE及参数入口等可能无匹配，置0并记录source_gaps；不发明上下文。相应call/arith位仍受已知use_context限制。
3. call_ce3526a147bb49c0bb210e8a9c1349a6：五个unk位未覆盖全部未知来源；函数汇总、返回值处理、版本区间等未知置0，并逐边记录unknown_fields原因，不加维或借用其他unk含义；这些0不证明已确认不存在。
4. call_52397237416e41b3baa8612deb0ad2b4：首次因int原节点ID与str环境ID排序失败，改用保留类型和顺序的事实行数组计算摘要。旧attributes目录、失败日志和旧源码保留，批准后新建attributes_attempt2；没有生成NPZ，也没有训练。
5. call_fa5c42293d4747daa5a6ad5932843d4d：第二次发现两任务各22条依赖指向for头i++，冻结NodeSem将raw update_expression归other，dfg整组为空；仅此时从已精确核验的封存L1 symbol取var_kind并记录来源，非空facts不一致仍失败。未改NodeSem、DFG、图或事实，批准后新建attributes_attempt3。44条证据保存在development/dfg_target_diagnosis.json。
6. MOD_APPLY通过调用F取得守卫并按inner_anchor落入M过滤；空函数体仍有效，只加锁modifier无守卫时为0且不是unknown。GUARDS所有evidence取并，每任务12个unknown目标保留。
7. 冻结loop_cond操作数为空，49–54仍0；x=x+1记assign，其他未列写操作保持0；env14个保留键只映射表中四类。recursive_method_call全零。语义CFG或类型缺口按unk及sidecar记录，不宣称完整程序语义。

## 验证与失败保留

- edge_tests_final：238 passed, 4 warnings in 464.95s (0:07:44)；exit 0。

- nodesem_tests：1353 passed, 4 warnings in 28.66s；exit 0。

- dfg_tests：2653 passed, 9 warnings in 192.39s (0:03:12)；exit 0。

- attrs_target_complete：34 passed, 4 warnings in 4.19s；exit 0。

定向测试覆盖74维、多证据类型、循环/调用路径、call返回检查、modifier独立来源、守卫操作数、unknown、端点门槛、快速改名、标签扰动不变、错误source/layout/图/数组拒绝、混合ID摘要及空dfg来源。
开发失败日志也保留：选择器误命中函数全文；参数入口没有dfg.to；tuple调用选择器需完整前缀；全零unknown测试必须提供正例才能测试继承；新循环测试的旧夹具没建raw update节点，补真实节点角色后通过。诊断脚本直接按路径启动缺包导入，改为-m入口。上述未改变冻结分析器，也不是训练或seed重复。
最终ep4_verify重新核对冻结源码、旧产物、8H只读load、DFG_code_refs、原图指纹/节点/原边、EP3边字节、属性行序与摘要、守卫并集、library和unknown位、端点筛选与统计重算。三文档原字节前缀保持，UTF-8/中文检查通过后提交；机器收据为artifacts/ep4_v1/verification.json。

## 文件与实际命令

生产代码：io.py、attrs.py、attr_sources.py、attr_batch.py、attr_stats.py及build_f4/guard_edges最小解耦；tests/test_f4_generic.py、test_attrs.py、test_attr_store.py与ep4_attributes.sol；recon/ep4_*为基线、只读历史比较、记录器、报告与核验。
生产入口为python -B -m scripts.edge_sem.attr_batch --out <新的目录>。write_attributes(task_id,out_dir)同样完成两个任务共同筛选，再返回指定任务manifest。所有目录拒绝覆盖。以下为实际运行命令，包含失败和诊断；不可原路径重复执行覆盖现场。

- attr_loader_boundary（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attr_store.py

- attributes_build（exit=1）： /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.attr_batch --out scripts/edge_sem/artifacts/ep4_v1/attributes

- attributes_build_attempt2（exit=1）： /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.attr_batch --out scripts/edge_sem/artifacts/ep4_v1/attributes_attempt2

- attributes_build_attempt3（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.attr_batch --out scripts/edge_sem/artifacts/ep4_v1/attributes_attempt3

- attrs_storage_identity_fix（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py scripts/edge_sem/tests/test_attr_store.py

- attrs_target_complete（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py scripts/edge_sem/tests/test_attr_store.py

- attrs_target_facts_fix（exit=1）： /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py scripts/edge_sem/tests/test_attr_store.py

- attrs_unit_complete（exit=1）： /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py

- attrs_unit_exact_selectors（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py

- attrs_unit_final（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py

- attrs_unit_initial（exit=1）： /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py

- attrs_unit_source_corrected（exit=1）： /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py

- build_access_control_contract（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.build_f4 --task access_control_contract --out scripts/edge_sem/artifacts/f4_v1/access_control_contract

- build_access_control_node（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.build_f4 --task access_control_node --out scripts/edge_sem/artifacts/f4_v1/access_control_node

- build_reentrancy_contract（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.build_f4 --task reentrancy_contract --out scripts/edge_sem/artifacts/f4_v1/reentrancy_contract

- build_reentrancy_node（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.build_f4 --task reentrancy_node --out scripts/edge_sem/artifacts/f4_v1/reentrancy_node

- contract_scope（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.artifacts.ep4_v1.development.contract_scope

- dfg_tests（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests

- diagnose_dfg_target（exit=1）： /home/zhao/miniconda3/envs/mando/bin/python -B scripts/edge_sem/artifacts/ep4_v1/development/diagnose_dfg_target.py

- diagnose_dfg_target_module（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.artifacts.ep4_v1.development.diagnose_dfg_target

- diagnose_initial（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.artifacts.ep4_v1.development.diagnose_initial

- edge_tests（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests

- edge_tests_final（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests

- generic_tests（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_f4_generic.py scripts/edge_sem/tests/test_build_f4_guards.py scripts/edge_sem/tests/test_build_f4_calls.py

- nodesem_tests（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests

- verify_access_control_contract（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep4_rebuild --task access_control_contract

- verify_access_control_node（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep4_rebuild --task access_control_node

- verify_reentrancy_contract（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep4_rebuild --task reentrancy_contract

- verify_reentrancy_node（exit=0）： /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep4_rebuild --task reentrancy_node

## 后续与停止位置

EP4完成属性准备，不证明检测提升。EP5真实全量改名/可达性闸门、EP6边感知层与EP7以后计划/训练尚未执行；快速fixture改名测试不能替代EP5。
D1匿名主视图、D2 P2协议、D3七类冻结仍须训练前确认，原名属性计算或历史夹具不构成授权。最终实验将在显存充足服务器另建批次，RTX3050 4GiB仅为当前本机开发限制；本轮未部署服务器、未更改训练配置。产物留WSL，未向C盘另写大型缓存。按共享流程本地提交，停在EP4，不自动push。


# 108. 2026-11-11 EdgeSem EP5（修改AI：Codex）

# EdgeSem EP5 结果报告（2026-11-11）

基于PROMPTS r12、HEAD cf879c2c833230153f13e4ca134b95d799c07fa0。只完成两个节点任务的CPU诊断与属性修正，未训练、未用GPU、未推进EP6。

## EP4修正与硬条件

| 任务 | 正向属性行 | 原第20位=1 | 新第20位=1 | 循环头例外 |
| --- | --- | --- | --- | --- |
| 重入节点 | 31372 | 311 | 61 | 24 |
| 访问控制节点 | 21830 | 322 | 68 | 25 |

自然循环沿用回边目标支配源的定义；删除全部回边后，只要任一def/use块对前向可达即否决循环携带标记，已批准的同图节点自依赖例外除外。两个任务edge_keys逐行相同，除第20位外的73列逐位相同，新第20位为旧值的子集。其他关系第20位仍全0。EP4 attributes_attempt3及其seal保持原字节；后续EP6–EP9必须读取ep5_v1/attributes的两个manifest。

全零候选6/14/33/38进入core并标no_local_support，第15位仍禁用。core由46增至50，context为26不变，原向量仍74维；69/71/72在两组共享，因此组长度不能简单相加。selection.json同时保存每任务verdict。第20位端点检验：重入源29组中26组固定（0.896552）、目标49组中0组固定；访问控制源30组中27组固定（0.9）、目标56组中0组固定；均为core，第68位仍随组归入core。

use_context及依赖它的细项继续只适用于DATA_DEF_USE；其他数据关系没有对应sink时记不适用，不借另一条边推断上下文。这项诊断澄清没有改变其他73列。

## 用户批准的选择与恢复

1. 同语句循环自依赖：按§3.3明确例外，同一图节点的自依赖在自然循环内记1；其余边严格按§4.7多块可达规则。不同图节点即使在同块，仍为前向可达。
2. 循环头上下文：第20位=1且第59位=0的重入24条、访问控制25条，均通过精确AST核对为最外层for/while循环头。冻结loop.bound只看外层循环，不把循环头自身算入；用户批准保留第20位和其他73位。初次attribute_delta.json的unexplained字段保留历史值，最终解释见loop_context_audit.json与批准记录；这些不是unknown，也没有删除边。
3. 状态初始化callable：首个名字闸门在LogFile状态初始化处失败；冻结L2将state_variable_declaration也视为callable。用户批准按完整AST坐标补齐此接口类型，回归后用新attempt继续。
4. 重复文本end_if：第二次闸门在重入buggy_15.sol的三个end_if停止，原文相同但匿名后对应不同声明。用户批准仅在唯一neg_next父节点具有精确if AST锚点、原文本完全匹配时继承该身份。普通节点仍用冻结node_code_view；其他歧义仍失败。缺失、多重及错误角色父节点均有反例测试。
5. 历史案例摘要：首次topology误用feature_view.graph_fingerprint比较历史store的fingerprint。原图文件SHA本来一致；诊断确认graph_audit.fingerprint及integration.computation_fingerprint均等于历史值。入口改用这两种原算法，feature_view仅用于前后不变性。4项测试通过后用户批准topology_attempt2继续。

前两次匿名失败、首次统计失败、源码快照和日志均保留，批准记录见decisions.json、loop_context_decision.json、anonymous_resume1/2.json及topology_resume1.json。未修改冻结模块、原图、标签或属性选择规则来迎合检查。

## 名字不变性与覆盖

| 任务 | 文件实例 | 实际改名通过 | 原文回退通过 |
| --- | --- | --- | --- |
| 重入节点 | 71 | 30 | 41 |
| 访问控制节点 | 57 | 24 | 33 |

54/128个文件实例实际改名，74个按原匿名器回退为原文。回退只是恒等对照，不是非平凡不变性证据；不能宣称对所有Solidity语法或全量匿名覆盖均已证明名字无关。逐文件回退原因与绑定记录见anonymous_gate_attempt3。

适配器仅按“出现位置→声明→新名”精确翻译L1 symbol/函数/事件、L2状态名及callable、L3锚点和F3 state_vars；没有全局名字替换或近邻行猜测。源码SHA只在内存检查副本更新，extract_source传original_names以保留旧式构造函数判定。未被消费的诊断名字明确保留为历史诊断，不作为匿名连接依据。

沿用冻结anon_parity：匿名内存源码不能复用绑定原磁盘SHA的编译器记录，实际改名只使用未改变的pragma，回退继续使用原记录。先核对原名重算与封存F4/EP5矩阵相同，再比较匿名边集合与属性。比较使用原图节点身份和edge_key，不比较必然改变的AST字节偏移。原名生产输入不变，未写入匿名正式图或训练输入。

## 两跳可达性

使用历史persistent_cases.json的全部21个持续漏报节点，按task/file/source SHA/原图节点ID/类型及图双摘要对齐。计数为生产materialize反射后的有向最短距离1至2跳，排除起点、按节点去重，四种证据总数取并集。

证据固定于原名事实：external.kinds非空的语句/条件、state.writes非空的语句/条件、封存GUARDS来源节点、node_kind为modifier的定义。只计已确认事实，unknown空列表不解释为没有漏洞。历史预测只选择文档指定的诊断案例，不参与边和属性构建。

| 任务 | 文件 / source SHA前12位 | 图节点ID | G3R | G3R-T | G4R | 增加 |
| --- | --- | --- | --- | --- | --- | --- |
| 重入节点 | etherbank.sol / 63d14a7dd1a1 | 15759 | 2 | 2 | 2 | 0 |
| 重入节点 | modifier_reentrancy.sol / 5675bc25a679 | 8498 | 5 | 5 | 7 | 2 |
| 重入节点 | reentrancy_bonus.sol / 628f60b16c87 | 12 | 3 | 3 | 5 | 2 |
| 重入节点 | reentrancy_dao.sol / e507ae792671 | 8315 | 5 | 5 | 5 | 0 |
| 重入节点 | spank_chain_payment.sol / 15724a9aecd2 | 12958 | 95 | 95 | 95 | 0 |
| 重入节点 | spank_chain_payment.sol / 15724a9aecd2 | 12961 | 95 | 95 | 95 | 0 |
| 访问控制节点 | FibonacciBalance.sol / d54dc819f08b | 10581 | 4 | 4 | 4 | 0 |
| 访问控制节点 | FibonacciBalance.sol / d54dc819f08b | 10583 | 2 | 2 | 2 | 0 |
| 访问控制节点 | arbitrary_location_write_simple.sol / bbbdb5367463 | 11472 | 5 | 5 | 5 | 0 |
| 访问控制节点 | mapping_write.sol / a4c6ab0924fe | 12959 | 2 | 2 | 2 | 0 |
| 访问控制节点 | multiowned_vulnerable.sol / ee0df823e630 | 3174 | 3 | 3 | 3 | 0 |
| 访问控制节点 | proxy.sol / 3016dcfca805 | 8854 | 0 | 0 | 0 | 0 |
| 访问控制节点 | rubixi.sol / a4c33aa1b035 | 11356 | 2 | 2 | 2 | 0 |
| 访问控制节点 | rubixi.sol / a4c33aa1b035 | 11357 | 6 | 6 | 6 | 0 |
| 访问控制节点 | simple_suicide.sol / 07ab4f0b502c | 12756 | 1 | 1 | 1 | 0 |
| 访问控制节点 | simple_suicide.sol / 07ab4f0b502c | 12757 | 0 | 0 | 0 | 0 |
| 访问控制节点 | unprotected0.sol / 8cfc8702a1a0 | 10847 | 2 | 2 | 2 | 0 |
| 访问控制节点 | wallet_02_refund_nosub.sol / 3bf849eea5a2 | 11913 | 7 | 7 | 7 | 0 |
| 访问控制节点 | wallet_03_wrong_constructor.sol / 6f5e18f2dbfb | 7893 | 1 | 1 | 1 | 0 |
| 访问控制节点 | wallet_03_wrong_constructor.sol / 6f5e18f2dbfb | 7894 | 6 | 6 | 6 | 0 |
| 访问控制节点 | wallet_04_confused_sign.sol / 5ec3d85c76b1 | 9865 | 6 | 6 | 6 | 0 |

重入2/6个案例增加：modifier_reentrancy.sol节点8498从5到7，新增8501/8504（8501同时是外部调用和守卫）；reentrancy_bonus.sol节点12从3到5，新增外部调用7和状态写6。访问控制0/15增加，其余19个案例不变。存在正增量，因此不触发“所有案例均无增量”的全局标红条件；访问控制无增量仍是限制。

这不是检测收益。G3R与G3R-T的数量相同也不代表关系参数或模型输出相同。逐类别数量、节点集合、距离和完整SHA见topology_attempt2/reachability.json与CSV；不改标签、不删困难案例。

## 反射后边统计

| 任务 | 剖面 | 节点数 | 反射后边数 | canonical关系数 | 关系名数 |
| --- | --- | --- | --- | --- | --- |
| 重入节点 | G3R | 12223 | 47406 | 212 | 16 |
| 重入节点 | G3R-T | 12223 | 47406 | 220 | 24 |
| 重入节点 | G4R | 12223 | 62744 | 274 | 30 |
| 重入节点 | G4R-P | 12223 | 62744 | 274 | 30 |
| 访问控制节点 | G3R | 7892 | 33138 | 225 | 16 |
| 访问控制节点 | G3R-T | 7892 | 33138 | 234 | 24 |
| 访问控制节点 | G4R | 7892 | 43660 | 292 | 30 |
| 访问控制节点 | G4R-P | 7892 | 43660 | 292 | 30 |

完整逐canonical边数、逐关系边数及逐类型入度记录见topology_attempt2/<task>/graph_statistics.json。入度包括平行边和该类型的零入度节点：

| 任务 | 节点类型 | 节点数 | G3R均入度 | G3R-T均入度 | G4R均入度 |
| --- | --- | --- | --- | --- | --- |
| 重入节点 | constructor_definition | 67 | 4.179104 | 4.179104 | 4.223881 |
| 重入节点 | continue_statement | 1 | 2.000000 | 2.000000 | 6.000000 |
| 重入节点 | contract_declaration | 165 | 13.212121 | 13.212121 | 13.212121 |
| 重入节点 | end_if | 1025 | 1.590244 | 1.590244 | 1.590244 |
| 重入节点 | end_loop | 34 | 2.058824 | 2.058824 | 2.058824 |
| 重入节点 | env_source | 187 | 17.112299 | 17.112299 | 17.112299 |
| 重入节点 | expression_statement | 4312 | 3.558442 | 3.558442 | 5.934833 |
| 重入节点 | for | 27 | 7.222222 | 7.222222 | 12.444444 |
| 重入节点 | function_definition | 2124 | 3.950094 | 3.950094 | 4.300847 |
| 重入节点 | if | 1055 | 3.762085 | 3.762085 | 6.396209 |
| 重入节点 | interface_declaration | 20 | 6.300000 | 6.300000 | 6.300000 |
| 重入节点 | library_declaration | 29 | 5.482759 | 5.482759 | 5.482759 |
| 重入节点 | modifier_definition | 56 | 2.535714 | 2.535714 | 5.714286 |
| 重入节点 | new_variable | 2631 | 4.134170 | 4.134170 | 4.431775 |
| 重入节点 | return | 433 | 1.801386 | 1.801386 | 2.665127 |
| 重入节点 | struct_declaration | 50 | 0.500000 | 0.500000 | 0.500000 |
| 重入节点 | while | 7 | 5.285714 | 5.285714 | 17.285714 |
| 访问控制节点 | constructor_definition | 73 | 4.041096 | 4.041096 | 4.082192 |
| 访问控制节点 | continue_statement | 1 | 2.000000 | 2.000000 | 6.000000 |
| 访问控制节点 | contract_declaration | 129 | 16.131783 | 16.131783 | 16.131783 |
| 访问控制节点 | end_if | 180 | 2.827778 | 2.827778 | 2.827778 |
| 访问控制节点 | end_loop | 35 | 2.057143 | 2.057143 | 2.057143 |
| 访问控制节点 | env_source | 182 | 10.703297 | 10.703297 | 10.703297 |
| 访问控制节点 | expression_statement | 3731 | 3.388904 | 3.388904 | 5.267489 |
| 访问控制节点 | for | 26 | 7.538462 | 7.538462 | 12.730769 |
| 访问控制节点 | function_definition | 2048 | 4.747070 | 4.747070 | 5.116211 |
| 访问控制节点 | if | 209 | 4.267943 | 4.267943 | 11.377990 |
| 访问控制节点 | interface_declaration | 20 | 6.300000 | 6.300000 | 6.300000 |
| 访问控制节点 | library_declaration | 28 | 5.357143 | 5.357143 | 5.357143 |
| 访问控制节点 | modifier_definition | 61 | 2.524590 | 2.524590 | 5.721311 |
| 访问控制节点 | new_variable | 702 | 4.984330 | 4.984330 | 5.625356 |
| 访问控制节点 | return | 433 | 1.810624 | 1.810624 | 2.709007 |
| 访问控制节点 | struct_declaration | 25 | 0.240000 | 0.240000 | 0.240000 |
| 访问控制节点 | while | 9 | 6.444444 | 6.444444 | 17.000000 |

逐关系名的反射后边数：

重入节点：

| 关系 | G3R | G3R-T | G4R | G4R-P |
| --- | --- | --- | --- | --- |
| CALL_SITE | 0 | 0 | 570 | 570 |
| DATA_DEF_USE | 3469 | 3469 | 3469 | 3469 |
| ENV_FLOW | 3200 | 3200 | 3200 | 3200 |
| GUARDS | 0 | 0 | 6921 | 6921 |
| MOD_APPLY | 0 | 0 | 178 | 178 |
| READS_STATE | 3070 | 3070 | 3070 | 3070 |
| REV_CALL_SITE | 0 | 0 | 570 | 570 |
| REV_DATA_DEF_USE | 3469 | 3469 | 3469 | 3469 |
| REV_ENV_FLOW | 3200 | 3200 | 3200 | 3200 |
| REV_GUARDS | 0 | 0 | 6921 | 6921 |
| REV_MOD_APPLY | 0 | 0 | 178 | 178 |
| REV_READS_STATE | 3070 | 3070 | 3070 | 3070 |
| REV_WRITES_STATE | 2254 | 2254 | 2254 | 2254 |
| REV_end_if | 0 | 379 | 379 | 379 |
| REV_external_call | 0 | 707 | 707 | 707 |
| REV_first_next_line | 0 | 67 | 67 | 67 |
| REV_internal_call | 0 | 464 | 464 | 464 |
| REV_neg_next | 0 | 1083 | 1083 | 1083 |
| REV_next_line | 0 | 6355 | 6355 | 6355 |
| REV_pos_next | 0 | 408 | 408 | 408 |
| REV_recursive_method_call | 0 | 2247 | 2247 | 2247 |
| WRITES_STATE | 2254 | 2254 | 2254 | 2254 |
| end_if | 758 | 379 | 379 | 379 |
| external_call | 1414 | 707 | 707 | 707 |
| first_next_line | 134 | 67 | 67 | 67 |
| internal_call | 928 | 464 | 464 | 464 |
| neg_next | 2166 | 1083 | 1083 | 1083 |
| next_line | 12710 | 6355 | 6355 | 6355 |
| pos_next | 816 | 408 | 408 | 408 |
| recursive_method_call | 4494 | 2247 | 2247 | 2247 |

访问控制节点：

| 关系 | G3R | G3R-T | G4R | G4R-P |
| --- | --- | --- | --- | --- |
| CALL_SITE | 0 | 0 | 564 | 564 |
| DATA_DEF_USE | 3923 | 3923 | 3923 | 3923 |
| ENV_FLOW | 1948 | 1948 | 1948 | 1948 |
| GUARDS | 0 | 0 | 4502 | 4502 |
| MOD_APPLY | 0 | 0 | 195 | 195 |
| READS_STATE | 1091 | 1091 | 1091 | 1091 |
| REV_CALL_SITE | 0 | 0 | 564 | 564 |
| REV_DATA_DEF_USE | 3923 | 3923 | 3923 | 3923 |
| REV_ENV_FLOW | 1948 | 1948 | 1948 | 1948 |
| REV_GUARDS | 0 | 0 | 4502 | 4502 |
| REV_MOD_APPLY | 0 | 0 | 195 | 195 |
| REV_READS_STATE | 1091 | 1091 | 1091 | 1091 |
| REV_WRITES_STATE | 767 | 767 | 767 | 767 |
| REV_end_if | 0 | 221 | 221 | 221 |
| REV_external_call | 0 | 688 | 688 | 688 |
| REV_first_next_line | 0 | 73 | 73 | 73 |
| REV_internal_call | 0 | 591 | 591 | 591 |
| REV_neg_next | 0 | 239 | 239 | 239 |
| REV_next_line | 0 | 4614 | 4614 | 4614 |
| REV_pos_next | 0 | 232 | 232 | 232 |
| REV_recursive_method_call | 0 | 2182 | 2182 | 2182 |
| WRITES_STATE | 767 | 767 | 767 | 767 |
| end_if | 442 | 221 | 221 | 221 |
| external_call | 1376 | 688 | 688 | 688 |
| first_next_line | 146 | 73 | 73 | 73 |
| internal_call | 1182 | 591 | 591 | 591 |
| neg_next | 478 | 239 | 239 | 239 |
| next_line | 9228 | 4614 | 4614 | 4614 |
| pos_next | 464 | 232 | 232 | 232 |
| recursive_method_call | 4364 | 2182 | 2182 | 2182 |

## 两种安慰剂

固定seed=1729。G4R-P只重连三种E1边，在文件及canonical关系内做双边交换，逐节点入度/出度、文件和源目标类型严格保持，避免自环及重复。固定尝试预算为每组边数×10；有界交换不声称均匀抽样。随机边标为topology-only，不沿用错误的原AST证据。

G4R-Aπ同关系内置换完整74维行（允许跨文件），保留多重集。未来反向边须复制对应已置换正向向量，本轮尚不接入EP6。分别记录位置移动与向量数值变化，不能把二者混为一谈。

| 任务 | E1边 | 最终改变的边 | 零次改接分组/全部 | 属性实际变化行/全部 |
| --- | --- | --- | --- | --- |
| 重入节点 | 7669 | 5805 | 195/487 | 25679/31372 |
| 访问控制节点 | 5261 | 3444 | 184/393 | 16309/21830 |

随机边反射后的canonical边数和逐节点度数均与G4R相同。零次交换的单边/星形等分组全部披露，不声称每条边都改变。全零recursive_method_call属性交换位置后仍为零。完整随机边、映射、分组变化率及NPZ见topology_attempt2。

## 回归和完整性

| 套件 | 通过 | 耗时秒 | 收据 |
| --- | --- | --- | --- |
| EdgeSem | 268 | 499.83 | edge_tests.json |
| NodeSem | 1353 | 26.07 | nodesem_tests.json |
| DFG v2 | 2653 | 163.51 | dfg_tests.json |

三套合计4274项通过。最终独立验收入口为recon/ep5_verify.py，结果为artifacts/ep5_v1/verification.json：检查冻结源码/历史产物、8H只读load、DFG引用、属性差值、全部匿名行、安慰剂及文档原前缀。

另保留两项开发记录：循环多块测试夹具曾漏前向出口边，修正夹具后通过；只读投影诊断首次直接序列化图特征数组失败，部分JSON保留，后续仅导出相关结构字段到projection_diagnostic_details.json。均未变更冻结输入。

实际命令（CUDA_VISIBLE_DEVICES为空，其余环境沿用§4.1；日志SHA均在execution收据）：

| 运行 | exit | 秒 | 命令 |
| --- | --- | --- | --- |
| anon_tests | 0 | 2.88 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest scripts/edge_sem/tests/test_ep5_anon.py -q |
| anon_tests_end_if | 0 | 5.26 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_ep5_anon.py |
| anon_tests_initializer | 0 | 5.04 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest scripts/edge_sem/tests/test_ep5_anon.py -q |
| anonymous_gate | 1 | 12.68 | /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep5_anon_run |
| anonymous_gate_attempt2 | 1 | 38.44 | /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep5_anon_run --out scripts/edge_sem/artifacts/ep5_v1/anonymous_gate_attempt2 |
| anonymous_gate_attempt3 | 0 | 392.56 | /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep5_anon_run --out scripts/edge_sem/artifacts/ep5_v1/anonymous_gate_attempt3 |
| attribute_delta | 0 | 94.95 | /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep5_delta |
| attributes | 0 | 129.26 | /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.attr_batch --out scripts/edge_sem/artifacts/ep5_v1/attributes |
| attrs_tests | 1 | 6.29 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest scripts/edge_sem/tests/test_attrs.py scripts/edge_sem/tests/test_attr_store.py -q |
| attrs_tests_corrected | 0 | 6.05 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest scripts/edge_sem/tests/test_attrs.py scripts/edge_sem/tests/test_attr_store.py -q |
| dfg_tests | 0 | 163.51 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests |
| edge_tests | 0 | 499.83 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests |
| loop_context | 0 | 12.64 | /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep5_loop_context |
| nodesem_tests | 0 | 26.07 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests |
| placebo_tests | 0 | 0.5 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest scripts/edge_sem/tests/test_placebo.py -q |
| topology | 1 | 72.6 | /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep5_topology |
| topology_attempt2 | 0 | 191.11 | /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep5_topology --out scripts/edge_sem/artifacts/ep5_v1/topology_attempt2 |
| topology_identity_tests | 0 | 2.67 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_ep5_topology.py |
| topology_tests | 0 | 3.18 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_ep5_topology.py scripts/edge_sem/tests/test_placebo.py |

## 收尾工具故障记录

报告生成脚本首次两次写入均遇到自动审批服务未在期限内返回结果，文件尚未创建；这不是策略明确拒绝。沙箱内直接访问WSL另有E_ACCESSDENIED，正常审批的短WSL命令与临时文件写入/回读/删除已成功。采用分段写入并核对完整源码后继续，未更改审批、沙箱或代理设置；未取得服务端根因证据，不宣称修复了审批服务本身。

## 停止位置

本轮未训练、未用GPU，没有F1或显存收益结论。守卫为既有有界结构事实，改名回退与不可交换分组均是限制。停在EP5，不自动执行EP6或更改训练协议；后续批次授权按对应Prompt处理。

最终实验将在显存充足的服务器另建批次；当前RTX3050 4GiB仅限制本机开发。本轮产物留WSL项目目录，未向C盘另写大型缓存。本地提交，不自动推送GitHub。


### EP5 收尾验收修正与恢复批准（2026-11-11，Codex）

报告写入曾两次遇到自动审批服务超时；经正常审批的短WSL命令及临时文件写入/回读/删除成功，改为分段写入后已恢复。未修改审批、沙箱或代理设置，服务端根因没有证据，不能称审批服务本身已修复。

最终验收首次因逐文件数字摘要的行顺序不同而停止：原闸门使用文件子图遍历顺序，验收器错误使用整图过滤顺序。只读核对发现80/128个文件顺序不同；恢复原生成顺序后128/128份封存摘要全部匹配，边身份和向量不变。新增3项定向回归通过，覆盖顺序差异、向量篡改/缺失及空文件。原三套回归4274项通过记录保留。

用户批准保留首次验收收据、旧验收器及诊断，在verify_attempt2收据下继续最终验收和本地提交。批准见ep5_v1/verification_resume1.json；最终结果见execution/verify_attempt2.json和verification.json。未重算属性、未重跑匿名闸门、未训练。EP5_REPORT.md及initial summary保持写入时字节；本段补充其后发生的验收修正。


## EP6完成：r14前置修正与边感知HGT（2026-11-11）

已完成四任务f4_v2、两节点任务新属性和名字不变性核验，接通G4R-A / G4R-Api / G4R-AC / G3R-TA。用户批准call_1c4fc0064fb94266be56b656e6399928，按封存符号调用冻结sink补齐参数入口，已有记录严格比对。原图、旧产物与冻结实现保留。报告：scripts/edge_sem/EP6_REPORT.md。

四任务F4边集合均不变；访问控制合约的1个fallback修饰器绑定成功，但冻结投影为not_in_graph，因此未加边。补齐重入1,727条、访问控制2,941条边；仅指定列0→1，其余逐位相同。实际改名54文件通过，74回退只作原文对照；core/context仍50/26位。

真实重入fold0 CPU：新增92,784参数、零初值最大差0、前向1.43秒、反向2.28秒，共享参数逐位一致，optimizer_steps=0，未用GPU。最终4,300项测试通过（EdgeSem294、NodeSem1353、DFG2653）；归档SHA失败保留，修复只读快照核验后定向复核。没有正式训练或检测收益结论。

最终实验将在显存充足的服务器运行；当前限制仅来自本机。EP7须独立计划与授权，本轮本地提交，不自动推送。

EP6详细选择：冻结sem.sink(target,sealed_symbol)补齐缺失记录，不用名字启发式；源已有to精确比较集合。未知与非DATA_DEF_USE规则保留。f4_v2/ep6_v1为新目录，旧seal不改。第61位各8个未知文件有历史pragma_derived编译选择记录，但未绑定分析版本，本轮不改该位。

单模型32→16边MLP使用输出dropout0.1，每关系每次前向一次，各层共享。u按规范关系，U按control/call/data/guard/structure五族，全部零初始化；共有参数来自EP1结构装配。Api按同折constructor种子置换完整74位，AC索引去重。零初值等价是eval检查，不宣称任意训练dropout轨迹一致。

接入记录：EP3模型回归按r14改读f4_v2；EP2归档核对修改前的测试/模型源码快照，生产load_edges仍严格拒绝旧实现。首次开发错误、合并收集错误与4项归档失败保留；复用成功产物。新增反例拒绝错误SHA和未登记快照。不改冻结训练，不重训。最终ep6_verify核对源码、旧产物、8H入口、文档前缀及新结果。


## 2026-11-11 — EP7：执行器适配、P2及训练前验收（详细）

依据scripts/edge_sem/PROMPTS.md r15，起始HEAD 2cd3dbf339d8de337f7dd05166968b8a8a20569d，edge-sem分支已快进核验。本节仅追加，原记录不改。完整报告EP7_REPORT.md；产物scripts/edge_sem/artifacts/ep7_v1。

1. 已批准选择：call_fa9553b4bee0410b8b1dfa2fcc7c490b/0批准最小trainer适配副本，因为冻结trainer直接导入旧checkpoint及gradient_audit，不能接受EdgeSem且禁止monkeypatch。EdgeSem副本标明来源SHA，只换校验/审计导入；_fit/fit AST相同。/1批准独立仅训练范数试点，因为原fit必读inner_val并最终评分。train_only仅建立inner_train监督，同初值、Adam、OneCycle、50次更新，无best、无验证/测试指标。冻结装配仍核验完整图及标签身份，此项不混称为完全不读取标签。这两项批准不包含GPU启动及D1–D3确认。

2. G4R-P只接受rule=EP5-degree-placebo、semantic_evidence=false的安慰剂行；端点同文件、无自环/重复/已有同关系边，规范逐节点度数精确相等。真实add_edges证据校验未放宽。真实任务fold0：重入改5834/7669边（76.0725%），195/487分组无法交换；访问控制改3487/5261（66.2802%），184/393无法交换。规范关系顺序、边数、参数量、初值与G4R一致；重复确定性、换折变化、原图不变及篡改拒绝通过。实际种子来自constructor，不沿用EP5诊断1729。

3. 新执行接入：execution、checkpoint、support、input_guard、supervision、trainer、pilot、runtime、protocol_p2、analysis_ep7及recon/ep7_*。dfg_profile=G3R仍表示锚来源，edge_profile决定真实关系schema；support/梯度校验走EdgeSem。binding追加key_map摘要、f4/attrs引用、core/实际列、Api与P审计，保留原task/folds/labels/feature/initial/config等。输入guard核验ea和边索引内容。运行版本明确27个EdgeSem模块+354冻结引用=381；只读归档检查当时快照，不要求当前文件等于历史源码。

4. P2登记与8H逐项配置比较只差patience 7→51；maximum_training_epochs与schedule_epochs均50。best取严格最低inner_val loss，同值不替换；outer_test只在训练结束评分。特征为8H的S0 N-anon-s，标签L-audit、分组嵌套折、seed=1。H1/H2及Holm两项族照原文登记，不以EP7结果改假设。

5. 初始化：26份CPU零步状态=20份G3R+两任务各G3R-T/G4R/G4R-A fold0。每份SHA、tensor digest、task/fold/profile、constructor/fit seed、optimizer_steps=0并严格reload；总550093510字节，保存在WSL。按EP1新鲜G3R锚生成，与8H跨剖面配对初值并不相同，initialization.json明确标注。未来8H对照只作描述，不能将变化全部归因于取消早停。探针/范数试点加载对应零步文件，不共享已训练状态。

6. plan/seal：formal20、gpu_probes8、norm_pilot1分别独立封存，原authorization=false。CPU实际重载封存的重入fold0 G3R/G4R-A，输入、support、binding与张量摘要通过（sealed_plan_cpu.json）。授权入口要求用户原始回复、D1–D3决定、已提交registration的真实SHA；无记录不能训练。已成功fit只读验收后复用，失败保留且无自动重试。

7. 验收：EdgeSem312、NodeSem1353、DFG2653，合4318项全部通过，无失败/跳过。小图3轮新旧参数/损失/预测/Adam/OneCycle逐位一致；G3R support/gradient字段一致，typed/绑定/输入篡改拒绝；初始u/U=0导致encoder梯度0是预期，第一次更新后需非零；train_only不调用heldout评分。归档/环境校验收紧后15项核心/策略定向测试再次通过。750份冻结源码、1134份既有产物及8H load未变化，三份文档原字节前缀保留。

8. 开发现场：首次测试辅助函数setup被pytest识别成hook，9项setup error，改为setup_case；随后篡改测试把None又赋None，6通过3失败，改为真正不同值后9通过；扩展后15通过。均为合成测试接入问题，未发生生产训练失败或自动重训。记录development_checks.json。所有正式输出目录排他新建，历史seal不改。

9. 资源规则：GPU探针8个任务，每个1次更新，记录allocated/reserved及整卡状态；peak Torch reserved>3584MiB停止。范数试点50轮，只报告每层u及各U族Frobenius范数；首次更新后encoder梯度有限且非零；最终全部u/U<1e-3停止。OOM/非有限值/输入/checkpoint错误停止，不自动换CPU、降维、改层数、关闭其他程序或重试。每次GPU任务独立进程，使用原DFG训练锁。最终服务器将有足够显存，当前限制仅来自本机。

10. 当前停止位置：CPU实现/准备完成，GPU0/8、范数0/1、正式0/20。D1（匿名主/服务器原名描述性次要）、D2（P2及新G3R基线）、D3（EP9冻结七类复用）待用户确认。本地先提交P2登记，再获得明确执行授权；不将此次报告表述为EP7训练已完成，不自动开展EP8/9或推送GitHub。


## 2026-11-11 — EP7改为原名主视图并获顺序训练授权

用户在call_f3878be032dc4782ae2d23b4a5711b9b选择“先调整主视图，再封存执行方案”，同时授权8个GPU探针→1个50轮范数试点→20个G3R正式fit。结合此前明确的原名主视图要求，D1改为original S0；D2的P2与D3的EP9冻结规则保留。匿名接口保留，本轮不执行匿名计划。原始答复与解释见ep7_original_v1/user_decision.json。

新建scripts/edge_sem/artifacts/ep7_original_v1，保留ep7_v1及旧registration/plan/seal/初值不变。原名特征从8H封存source_preparation索引取得，复用冻结assemble；两任务分别12036/7710行，其中11224/7436行向量相对匿名视图改变。图、节点、标签、划分、边属性、配置和种子不变。26项原名准备全部证明新构造参数与旧零步初值逐位一致，直接复用26份旧初值，没有新增权重文件。

原4318项回归保留，本轮26项定向测试通过；封存后G3R和G4R-A真实CPU装配/绑定通过。旧3个匿名计划只读核验通过，299份旧EP7文件、750份冻结源码和1134份更早产物均不变。新runtime共382项（28 EdgeSem+354冻结）。新P2登记提交后另写decisions/执行授权，再实际启动；不需要重复索取本轮顺序训练授权。

报告：scripts/edge_sem/EP7_ORIGINAL_REPORT.md。与8H比较同时涉及视图、初值、停止规则差异，只能描述，不作单因素归因。最终实验在显存充足的服务器运行，当前限制仅来自本机；未自动授权EP8/9或GitHub推送。

详细接入记录：新增feature_views按plan/job显式token_view分派，旧计划默认anonymous；original从已封存索引准确取得manifest及data，拒绝错任务、NPZ、混合视图和登记主视图不符。execution、protocol_p2、runtime和analysis_ep7按新视图绑定，trainer与数值算法未改。新的recon/ep7_original逐项装配并比较state/support/edge binding，重新记录initialization来源，三个新计划仍先保持authorization=false，通过独立执行授权记录启动，旧seal不覆盖。D1替代决定和D2/D3保留的解释与原始选项答复一并保存，不将原回复伪写为“确认匿名”。

CPU检查：新增11项视图测试，连同15项现有核心/执行策略共26项通过；历史完整4318项未重复声称为本轮重跑。重入和访问控制所有26项逐一严格重载，原名装配整图指纹等于输入原图；共享零步文件总550093510字节未复制。原name/token变化行数由两份NPZ按uint32逐位比较，manifest行身份相同。初次只读语法检查使用Python3.7不支持的feature_version参数，未进入计划读取；改用原生ast.parse后通过，保留development_syntax_check.json，不涉及正式fit失败或训练重试。

后续执行界限保持：单模型串行独立进程、原GPU锁；显存探针peak reserved>3584MiB或OOM/非有限值/输入错误即停；范数试点不评分验证/测试集，第一次更新后encoder梯度须有限非零，全部最终u/U范数<1e-3即停。授权范围仅8探针、1范数试点、20原名G3R，完成后独立重算/验收及描述性8H对照，不自动扩展模型、关系、seed或漏洞类别。


## EP7 原名主视图执行完成（2026-11-11）

8/8显存探针、1/1 G4R-A 50轮范数试点、20/20正式G3R全部完成验收。正式各50轮，共1000轮，无训练失败/重试。原名S0主视图，匿名接口备用。best BF1十折均值±样本SD：重入99.729±0.206%、访问控制99.203±1.080%；last分别99.788±0.171%、99.568±0.269%，主结果仍取best。

报告：scripts/edge_sem/EP7_ORIGINAL_REPORT.md；逐折/OOF：scripts/edge_sem/artifacts/ep7_original_v1/results/；资源、独立复算和完整性收据：同批次completion_attempt2/。当前是后续边增强需要的新G3R基线，尚未证明边增强分类收益。与8H差值同时受原名/匿名、初值和停止规则影响，仅描述。最终实验上显存充足的服务器，本机限制仅属本地试验。未启动EP8/EP9，未推送GitHub。

详细实施记录：

- 训练提交6f634746ca655d6ba7e2a6d31a503e4d466faea9。原名选择和用户原始答复在user_decision.json/view_revision.json；旧匿名计划和seal未改。
- 先8探针，再范数试点，再重入fold0–9和访问控制fold0–9；每任务独立进程，GPU串行。26份准备初值按SHA复用；未复制权重。
- P2的patience=51，50轮不早停，其余优化器/OneCycle/监督不变；按严格最低inner_val loss选best，未因last更高改选。
- 范数试点不读验证/测试评分；首次更新后编码器梯度L1=0.000921278304304，最终两层u范数0.032152813/0.846325636，所有U族超过1e-3。
- 单轮探针最大reserved1696MiB；范数试点1820MiB，最低整卡空闲52MiB按local_dev_v1记memory_tight。无OOM、降配、CPU替代或关闭其他程序。
- 相对历史8H，best均值差重入+0.604845、访问控制+0.849090个百分点；提升/持平/下降折数分别10/0/0、3/3/4。不是单因素因果证据。
- 原执行器验收20/20；补充独立核验503文件（40份checkpoint），逐折/OOF重算一致；历史299份EP7文件、750份源码、1134份旧产物未变。
- 报告附加脚本曾将正式状态写成success，实际为complete；completion/保留失败和旧源码，completion_attempt2/按真实接口通过。没有改正式验收器或重训。
- 既有4318项回归和原名修订26项定向测试保留，本次未重复运行。新增工作是结果独立复算、归档核验和文档UTF-8/CJK检查。
- 训练命令：python -u -B -m scripts.edge_sem.recon.ep7_run --root scripts/edge_sem/artifacts/ep7_original_v1。CPU历史核验：python -B -m scripts.edge_sem.recon.ep7_original frozen。


## 2026-11-11 — EP8 / E-A：双视图登记、准备优化与核验细节（执行中）

起点HEAD为6053886d4b8eb2d7e6d42e1882367dcc40f8f114，分支edge-sem，已快进核对远程并读r16。新增生产文件仅analysis_ea.py与recon/ep8_run.py；现有execution.py、feature_views.py、protocol_p2.py、runtime.py作最小接入。未复制训练器、评分器或另建执行器。assemble_model、construct、binding_parts、fit_one、_verify_result的函数AST与EP8前快照相同；trainer.py未改。

1. 原名主终点仍为reentrancy_node best BF1。60个新主批fit；匿名敏感性80个新fit。各自plan/seal/authorization，主批完整验收后才能启动敏感性批。G3R原名基线20份只读核验通过；匿名G3R直接引用EP7未训练初值。不改变50轮、patience51、最低inner_val loss选best、最后一轮last、fold/seed/标签/优化器/OneCycle。
2. 按r16记录用户选择“Original + anonymized check”，明确来源于用户提供的文档§4.10及EP7原名决定。用户call_068df1e5a5b44c43930a9e7fb1018a34选择“同意显式区分主批与敏感性批（推荐）”：E-A增加experiment_stage/analysis_role，匿名不再被强制登记为主视图；旧EP7登记、D1、校验分支仍保留。敏感性前置条件绑定主计划、完成seal及60个收据，不把旧EP7授权冒充本批授权。
3. 首次CPU准备每次完整装配约80–140秒，双视图重复开销大。用户call_545e729cd68640a39272d166dc807d0e选择“同意先证明一致，再省去重复装配（推荐）”。只停止自有准备PID1419978，保留preparation/、16份已完成job与全部初值；在preparation_revision_v2保留批准记录和修改前后源码，在preparation_attempt2继续。保留的完整记录先核对SHA、零步身份、模板字段和视图来源；完整双视图对可直接引用，不重训。
4. 优化仅用于准备：深拷贝未训练CPU原名模型，使用冻结assemble核验匿名token来源与行身份，重建inp；G4R-P的源图token和source_fingerprint同步变更，随机边及其审计不变。每任务×派生剖面的首个实例仍执行完整匿名装配，对所有参数、节点/边张量、NX图指纹、checkpoint绑定和support逐项相等后才允许后续使用。已训练、有梯度、非CPU模型被拒绝；原模型与磁盘图不变。正式worker不调用这个快捷方法。
5. 新旧初值必须对应同折同剖面参数逐位一致；两视图直接引用同一文件。G4R/G4R-P同折初值摘要也必须相同。140项准备共引用80份唯一初值，其中24份来自EP7，其余56份在EP8各attempt产生；重试保留的孤立文件不计入已验收索引。preparation_index.json/seal仅在全部验收后指向成功attempt，旧目录不覆盖。
6. 分析直接import冻结diagnostics8c.scoring与experiment.stats：按身份对齐，best主、last辅；报告逐折均值/SD、差值、零差折、错误数/减少率、pooled计数、SolidiFI/非SolidiFI分层、Wilson P/R、冻结名称规则、两条F4/attrs无学习规则、困难案例与资源。H1取G4R−G3R-T及G4R−G4R-P两项原始p的较大者，Holm待EP9，匿名在族外。零错误分母记null，未知规则来源不当不存在；名称规则是原名审计参照，两视图同值，不称匿名输入的预测器。
7. 开发时发现属性diagnostics只列异常/缺口，并非每条边一行。首次只读分析检查保存在analysis_input_check_attempt1；修正为拒绝重复/外来key、允许诊断为属性行子集，attempt2通过。未修改属性、事实、模型或训练结果。两任务只读规则检查的state-write节点数2254/766，无caller guard正例1185/441，跨调用路径至写入正例368/183；这些是规则预测数，不能解释为真实漏洞个数。
8. CPU全回归：EdgeSem340、NodeSem1353、DFG2653均通过（cpu_tests_v1/results.json）；后续稀疏诊断修正35项定向通过，准备优化后37项定向通过。快/完整装配真实六组证明另写preparation_attempt2/equivalence，目前仍在推进。旧750份源码、2302份历史文件、8H load及_code_refs进行只读核验；三份文档只追加。
9. 本节记录的是准备与接入，不是140次fit已完成。独立准备进程启动记录preparation_attempt2_process.json；seal/authorize/run由同一ep8_run入口提供，授权记录须在登记提交后生成。失败停止、不自动重试、不降配、不自动进入EP9，最终服务器实验另建批次，显存充足；当前限制仅因本机。

实际CPU命令：CUDA_VISIBLE_DEVICES='' PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64 /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep8_run prepare --root scripts/edge_sem/artifacts/ep8_v1 --preparation-name preparation_attempt2。


EP8恢复补记：同一recon入口增加finish-preparation后台衔接，等待已批准的CPU准备结束；只有六组逐位证明、80份唯一零步初值、三套回归、39项最终定向检查和冻结文件核验通过，才封存并按本轮“实现EP8、继续中断任务”的指令生成独立执行授权。登记提交在授权之前。衔接直接调用既有seal/authorize/run与执行器，不另造训练路径；失败与重复启动反例通过。全部初值及准备记录完成前不启动GPU拟合。此处记录的是执行顺序，不是结果已完成。


## EP8 GitHub 同步快照（2026-11-12 06:01 UTC）

140项初值准备及CPU验收已完成，6组真实任务/剖面的快捷装配与完整装配逐位一致。两个计划分别封存为原名主批60次和匿名敏感性批80次。后台当前正在执行原名主批；本次固定快照收录11个已完成正式拟合，匿名批为0个。该数量仅表示快照时刻，不是EP8完成结论；最终报告尚未生成。

同步范围包括已提交的EP8实现、测试及文档，以及准备索引、初值身份摘要、独立计划/seal、执行授权和上述11次的完整文本收据、预测、指标与资源记录。逐份核对收据/seal、任务归属和所有收据产物SHA（含仅留本地的权重）；没有重训或修改运行代码。未完成attempt、活动日志和锁不纳入快照；pt权重/初值张量仍保留本地，不上传。明细见 scripts/edge_sem/artifacts/ep8_v1/github_sync_20261112T060127Z.json。

后台仍按原名60次验收后再执行匿名80次的既定顺序运行，失败停止，不自动重试。最终实验将在显存充足的服务器运行；当前资源限制仅来自本机，本次未更改模型、训练设置或批次身份。


## EP8 E-A 完成验收（2026-11-13 UTC）

训练与汇总均已完成：原名主批60/60、N-anon-s敏感性批80/80，另只读复用EP7原名G3R的20份结果，总计160份正式结果。两批complete、pipeline_complete与followup_complete均为passed=true，后台进程已退出；最终报告于2026-11-12 20:27 UTC生成。本节取代前文“仍在训练”的时点状态，不改历史记录。

结果采用节点级L-audit、10折seed1、P2完整50轮，best主终点、last辅助，不是合约级或论文同协议复现。原名G4R−G3R-T的best BF1：重入+0.0188pp、访问控制+0.3986pp；匿名分别+0.3083pp、+0.1328pp。重入H1两项均值均正，但原名H1原始p=0.1996767915，匿名描述性p=0.16015625；均不能宣称H1显著，Holm等待EP9的H2，匿名不进入检验族。访问控制last不保持全部优势。匿名nonSolidiFI重入G4R pooled best BF1=63.1579，低于G3R的72.7273和G4R-P的75.0000；不能以整体高分宣称困难样本或泛化已解决。

交付：scripts/edge_sem/EP8_REPORT.md；ep8_v1/results/内的逐折、均值、配对、零差折、错误变化、pooled混淆矩阵、SolidiFI分层及Wilson P/R区间、词法与两条无学习边规则、非SolidiFI逐节点、持续案例与资源表（JSON/CSV），以及封存summary。新增最终复核记录保存本轮完成链和报告SHA；已核验160份收据/seal、汇总表及分析/评分源码SHA。CPU执行 ep8_run frozen 成功，冻结源码、历史产物、旧_code_refs及文档前缀仍保持。此前340项EdgeSem、1353项NodeSem、2653项DFG回归及39项最终定向测试的证据保留；本次收尾只追加文档和验收记录，没有改变训练代码或重复拟合。

保留所有历史attempt和已批准调整。此处停止在EP8，不自动启动EP9；EP9视图安排等待用户确认。最终七类实验将另建显存充足的服务器批次，当前资源限制仅属于本机。权重保留本地，完成报告与收尾记录本地提交，尚未进行新的GitHub推送。


## EP8 最终同步与 r17 记录更正（2026-11-13 UTC）

已合并远端PROMPTS r17审查更新。按其要求新增 github_sync_20261112T060127Z.correction.json，逐一核验并更正早期11条同步索引的剖面身份：原profile字段是DFG基础剖面job.profile，实际EdgeSem剖面为job.edge_profile。原快照字节保持不变，正式收据和分析本来即使用正确的edge_profile，因此训练与结果均不受影响。最终同步清单统一明确记录edge_profile与base_profile。

本次补齐此前未同步的129次完整文本结果，覆盖原名60次和匿名80次全部完成训练；2800份收据绑定的文本产物SHA核验通过。最终清单见 ep8_v1/github_sync_final_20261113T010949Z.json，包含剩余预测、best/last指标、审计、history、资源记录及上述更正。权重、零步张量、锁和空进程日志仍留本地；没有启动训练或修改已有计划/seal。此次仅记录层更新，不重复运行训练回归。


## EP9 启动：E-B 原名主批与匿名敏感性批

2026-11-13 UTC，按用户“完成EP9”及 PROMPTS r18 开始。起点 HEAD 为 65034b16f6c2013d56b9431ba74bb21dfc0817b2，edge-sem 快进同步已确认最新。用户登记选择原文为“Original + anonymized (Recommended)”：原名为唯一主终点，匿名是预登记描述性敏感性检验。两个节点任务、G4R-A/G4R-Api/G3R-TA，各视图60次新拟合；旧G3R/G3R-T/G4R按各自原计划复用，不补训。

已新增 analysis_eb.py 与 recon/ep9_run.py，复用 analysis_ea/ep8_run 的辅助函数，原文件不改；现有 execution/feature_views/protocol_p2/runtime 只扩展 E-B 身份、60+60矩阵及源码封存。训练数值函数的AST与原版一致。H2按原名重入节点best BF1的两项对比取较大p，与EP8封存H1组成两项Holm族；H1原始p=0.19967679150643913，已不显著，后续不会改写。机制描述读取各fit的best权重，按outer_test目标节点入边的关系族/头/标签汇总偏置；无节点独立性显著性判断。

截至本记录：120个旧基线结果已只读验收；重入fold0的A/G4R和TA/G3R-T在两视图下初始logits均逐位一致，最大差0；首轮59项定向测试通过。其余CPU准备与完整EdgeSem/NodeSem/DFG回归正在运行，尚未启动正式拟合，尚未宣称EP9完成或创建最终冻结schema。每次失败保留现场并停止，不自动重试或降配。

三份记录只追加；旧代码/产物及文档前缀指纹保存在 scripts/edge_sem/artifacts/ep9_v1/before.json。Windows命令长度限制由分段/base64标准输入写文件解决，不改变实验；正在运行的准备函数在补齐CLI前保存原始源码，验收比较准备调用路径的AST。新权重和checkpoint留在本地，不纳入Git。

运行：python -B -m scripts.edge_sem.recon.ep9_run register / prepare / tests；后续 accept → seal → 本地提交登记 → authorize → run。独立用户授权记录绑定“完成EP9”的本轮120次任务及串行顺序，旧授权不复用作本批授权。最终七类实验将在显存充足的服务器另建批次；当前显存限制仅由本机造成，本轮不自动进入服务器阶段。


## EP9 补充：已批准的无损压缩交付（2026-11-12）

用户已明确选择“同意压缩交付，保留完整内容（推荐）”（call_f85c9465a8e84af5809fb817c3ae9a67）。实际原因是边属性绑定使单项任务 JSON 达约4–7MB，聚合计划和准备索引可达数百MB。仅 Git 交付规则调整：大于等于1MiB的 JSON 生成确定性 gzip（level 6、mtime=0、无内嵌文件名），逐文件校验解压后的原始 SHA256 和字节数，记录压缩件 SHA、原路径与恢复命令；本地原文件、plan/seal、初值和训练计算不变。

恢复入口为 python -B -m scripts.edge_sem.recon.ep9_run restore-delivery --manifest <github_delivery/manifest_*.json>；只恢复缺失的 JSON，已有且内容相同则只验收，已有且内容不同则拒绝覆盖，并拒绝越界路径和符号链接。权重、NPZ、NPY不进入交付。仓库忽略了JSON等扩展名，因此仅对列明的交付路径使用 git add -f，不使用全仓库强制添加。实时监督日志留在本地；逐次任务、回归日志及审计记录仍按原规则保存。

为接入这项已批准变化，仅终止了尚在等待CPU准备的旧调度进程，保留旧进程记录和源码；初值准备没有中断，没有执行或重跑任何正式fit。新调度与来源见 ep9_v1/delivery_revision1/，继续等待完整CPU验收后提交登记并按已授权顺序执行。

交付修订前的完整CPU回归：EdgeSem 368、NodeSem 1353、DFG 2653，共4374项通过。修订后 EP9 初值/统计/交付的36项定向测试通过；修订版本的完整三套回归正在 cpu_tests_delivery1/ 独立执行，不覆盖首轮记录。准备函数及其调用的初始化/基线核验算法经AST对比不变，所有冻结源码仍按原SHA核验。

本条是进行中的接入记录，不代表120次正式训练已完成。最终七类实验将在显存充足的服务器另建批次，当前显存限制仅来自本机；本轮不自动启动服务器实验，也不推送GitHub。


## EP9 交付停止定位与修正（2026-11-13）

CPU准备已完成120个任务；8项真实fold0零步logits与6项跨视图完整/快捷装配均逐位通过。当前运行版本三套回归为 EdgeSem 381、NodeSem 1353、DFG 2653，共4387项通过。两个60任务的plan/seal已生成。

训练前的本地登记提交被新交付入口的 git diff --cached --check 拦下：10份归档文本存在末尾空行，包括9份封存源码快照和1份本轮实现草稿。原因是交付检查误将必须逐字保留的归档当成新编写源码检查。这属于交付配置错误；当时尚未提交登记、生成执行授权或启动任何正式fit（0/120），不是训练结果。

修正仅增加本批 artifacts/ep9_v1/.gitattributes，对明确列出的10份文件设置 whitespace=-blank-at-eof。9份封存快照均与引用SHA、原源码及暂存内容完全一致；实现草稿也与当前实现中的完整片段一致，所有归档字节保持不变。其余文件仍接受完整Git空白检查。独立临时仓库的3项验证通过：普通源码末尾空行仍被拒绝、归档行尾空格仍被拒绝、精确归档的末尾空行可提交。当前暂存内容检查已通过。

未修改模型、训练器、运行版本、初值、plan/seal或数值规则；此前完整回归结果仍对应当前运行版本，不重建初值、不重复训练。原失败收据与日志保留于 delivery_revision1，修正证据及恢复就绪检查见 delivery_revision2。按 PROMPTS.md §4.1“失败就停，保留现场，不自动重试”，本条记录时正式训练仍停止，待用户确认后从已有计划继续。最终服务器实验显存充足的安排不变；不自动进入服务器阶段，不推送GitHub。


## EP9 明确授权恢复（2026-11-13）

用户在 call_fe100bc6a54f421ca3bcc890d744e8b9 明确选择“同意保留现场，恢复原计划（推荐）”。旧交付失败、计划、初值及既有CPU验收全部保留；恢复记录见 ep9_v1/delivery_revision2/resume1/authorization.json。登记与修正已本地提交 0aa2327564a444ebd7c185642a175315b68b1145。

已使用原 recon/ep9_run.py 的 authorize 入口生成原名与匿名两批各60项的独立执行授权，绑定本次确认及原登记提交。随后启动独立后台 run 进程（记录见同目录 pipeline_process.json）：原名60次全部验收后再运行匿名60次，之后执行配对统计、机制描述、报告与版本冻结。本条只表示已恢复调度，不表示训练完成。运行版本SHA保持 a90a8ea587964eff8a6682217cfc31d638405693692059491449107e3d84ef19，未重复初值准备或改变模型/训练参数。任何新的失败仍停止，不自动重试。

实际命令：
python -B -m scripts.edge_sem.recon.ep9_run authorize --commit 0aa2327564a444ebd7c185642a175315b68b1145 --request scripts/edge_sem/artifacts/ep9_v1/delivery_revision2/resume1/authorization.json
python -B -m scripts.edge_sem.recon.ep9_run run

执行前GPU检查：RTX3050 Laptop，整卡4096MiB，空闲3480MiB；正式worker仍执行自己的资源采样与闸门。最终七类实验仍在显存充足的服务器另建批次；当前限制仅来自本机，不自动启动服务器阶段。



## EP9：显存采样故障修复与恢复登记（2026-11-13）

用户明确要求：“当前的训练是在EP9的任务中吗，如果不是就停止，如果是就修复失败完成EP9”。核对确认当前为 EP9 / E-B，原名60次后匿名60次；本轮按该授权修复并恢复，未切换实验。恢复前已有4份正式成功收据，第5项为原名 reentrancy_node / fold1 / G4R-Api，完成14轮后在下一轮开始前的显存监控检查停止。

已知原因仅为监控没有取得当次有效读数；此前170条成功采样最低185 MiB、最后191 MiB。旧采样器将底层错误只保存在进程内存，失败文件没有保存该列表，因此不能确证为超时，也没有 OOM 证据。查询变慢支持“可能超时”的推测，不作为已证实根因。

修复限于 EdgeSem 的 execution.py、runtime.py、recon/ep9_run.py，冻结 DFG / NodeSem / 原作者代码不改。仅对 nvidia-smi 查询的 TimeoutExpired / CalledProcessError 最多尝试3次，保留原5秒查询超时，间隔0.5/1秒；错误类型、原始异常、stderr及恢复事件即时落盘。格式或GPU身份错误、日志写入错误不重试，连续查询失败停止。监控线程退出后才封存日志，防止后台线程继续写入已封存文件。训练、OOM、非有限值及输入错误仍停止，不自动重跑 fit。

旧 plan/seal、初值和失败产物不变；独立恢复记录在 scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v1。显式运行修订绑定两个原计划、仅允许上述3个源码变更、三套回归和旧成功收据。4份成功结果核验后复用；仅已失败的第5项使用新的 attempt_002，从同一封存零步初值重跑50轮，不从中途 best.pt 续训；其余任务按原顺序。原名批60次通过后才启动匿名60次，最后执行分析、两份报告与版本冻结。本轮未授权自动启动其他阶段或推送GitHub。

针对性CPU测试80项已通过，三套完整回归及恢复封存仍在执行，最终状态以 recovery_sampling_v1/cpu_tests、runtime_revision.json 和 pipeline记录为准。本节不宣称120次训练已完成。最终七类实验仍将在显存充足的服务器另建批次，当前显存约束仅来自本机。


## EP9：监控修复验收通过并恢复原批次（2026-11-13）

recovery_sampling_v1 的完整回归保留为失败现场：409项通过，唯一失败是旧EP8测试要求监控包装函数也完全不变。按本轮已授权的监控修复更新该测试边界，训练块、模型构造与所有旧结果校验继续严格比对；修正后相关31项定向检查通过。自动审批曾将第二个CPU验收目录误判为另需授权，补充用户本轮原文和只读证据后已放行，未绕过审批。

最终采用 recovery_sampling_v2。完整CPU回归：{"scripts/edge_sem/tests": 411, "scripts/node_sem/tests": 1353, "scripts/DFG/dfg_v2/tests": 2653}；4份成功fit的收据、权重、预测及指标已复核并复用；冻结源码、旧产物和文档前缀核验通过。独立 runtime_revision.json / seal 绑定新的监控实现与原120个任务，只有失败的第5项登记 attempt_002，从同一零步初值重跑。本地提交后按原名60次→匿名60次执行；不重跑已成功项，不修改模型、初值、图、标签、折或P2训练规则。此处是恢复记录，完整完成以 ep9_v1/pipeline_complete.json、EP9_REPORT.md 和 EDGESEM_REPORT.md 为准。

实际命令：python -B -m scripts.edge_sem.recon.ep9_run tests --recovery scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2；seal-recovery 同 --recovery；run 同 --recovery。最终实验仍在显存充足的服务器另建批次，本轮仅本机EP9。


EP9 恢复封存后，本地交付检查因3份冻结源码副本的既有末尾空行、首次失败pytest日志的既有行尾空格而停止（尚未重启GPU）。核对SHA确认归档与原文件完全相同，仅在 ep9_v1/.gitattributes 为这4个精确归档路径登记对应空白例外，保留全部原始字节和失败记录。运行源码、plan/seal、零步初值、4417项回归及4份成功结果的验收均未变化；继续执行同一已批准的 recovery_sampling_v2，不新增训练任务。


EP9 后台恢复已实际进入训练（本地修复提交9ccdc5f2）：recovery_sampling_v2/training_process.json 记录当前主管进程；早先 followup_failure.json 只是Git归档空白检查的已处理历史错误。原名 reentrancy_node/fold1/G4R-Api 的 attempt_002 已完成至少1轮，实测一次 nvidia-smi 5秒 TimeoutExpired 后第2次查询成功，匹配到了新的实时读数，训练继续；证据见 live_recovery_check.json。旧失败的具体底层原因仍不能从历史记录确定，不因本次超时而追认。当前仍为4/120份正式完成结果，其余在原顺序后台执行，未宣称EP9全部完成。


EP9 监控修复已完成真实任务闭环验证：原名重入节点 fold1/G4R-Api 的 attempt_002 跑满50轮并通过完整收据验收，best/last 在 inner_val/outer_test 的重载均逐位一致。该fit记录1次查询超时且成功恢复，无终止采样错误；控制器已自动启动第6次 reentrancy_node/fold1/G3R-TA。此时正式完成5/120，EP9仍在后台继续；证据见 recovery_sampling_v2/recovered_fit_acceptance.json，不把阶段性恢复验收当作EP9全批完成。


## 2026-11-14 EP9 显存采样与加载效率恢复（v3）
用户授权：“修复同时优化训练的时间，不要再出现中途停止的问题”。已完成39/120个正式结果；第40项 access_control_node/fold_3/G4R-A 在6轮后因 nvidia-smi 连续3次5秒超时停止，最后有效空闲694 MiB，无已记录OOM。失败与旧收据完整保留。
新执行修订采用10秒后台查询：TimeoutExpired/CalledProcessError只记录显式监控缺口，轮内检查不调用或等待外部查询；不将上下文读数伪装成训练期间的新观测。监控结果披露缺口、覆盖数及采样周期。设备身份、记录写入、输入、非有限数值与真实CUDA错误仍报错。保持原名60→匿名60的120项矩阵、原初值与P2训练核心。
一次plan加载内共享文件首次SHA核验，复用时及结束时核对inode/大小/mtime/ctime；冻结历史loader在两端核验。checkpoint反序列化仍即时SHA核验。真实两组60项均通过原/新校验：原名24.53→6.62秒，匿名13.88→3.12秒；这是加载环节顺序实测，不宣称整次拟合同比提速。
新运行121项定向测试通过（含3轮CPU数值等价）；NodeSem 1353项与DFG 2653项沿用上一轮通过记录并核验冻结源码未变，明确没有重跑。生产修改仅execution.py、runtime.py、recon/ep9_run.py；构造、binding与完整guarded训练块AST一致，trainer SHA不变。
本轮证据目录：scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v3/。39个成功结果继续复用，失败项从封存初值进入attempt_002；余81次按原计划后台串行。此记录为恢复准备，实际启动与完成状态以新training_process、pipeline_started/complete和正式收据为准。
最终七类实验将另建显存充足的服务器批次；当前显存限制仅来自本地电脑。

恢复实测补记：首个恢复项 access_control_node/fold_3/G4R-A 的50轮及best/last重载验收均通过，控制器已启动第41项 G4R-Api；目前40/120个正式结果完成。fit函数耗时236.39秒，之前同任务同剖面三个折平均436.34秒，下降45.8%；启动至收据写入295.59秒，原平均524.44秒，下降43.6%（不包含随后控制器验收与下项切换）。不同折/选best次数可能影响耗时，此处是描述性实测，非同折受控重跑。新任务记录24次后台查询、0个监控缺口、0个终止错误。证据：recovery_sampling_v3/live_recovery_acceptance.json。余80项继续后台运行；EP9尚未全部完成。代码提交b1d324fd，恢复证据提交b11e7b11，均未推送。


### EP9：重启中断恢复（2026-11-14）

用户明确要求“启动之前因为重启造成的训练中断”。恢复检查发现原名主批60/60、匿名敏感性批17/60已生成封存收据，共77/120；原后台进程均不存在。匿名 reentrancy_node/fold_5/G3R-TA 的 attempt_001 开始时间早于当前 WSL 启动时间，没有 history.jsonl 或完成收据，也没有 Python 异常文件。该现场完整保留，另增 attempt_001.interruption.json：记录用户报告的重启、启动时间、旧PID、全部现场文件SHA；遥测缺口不当作重启原因的证明。

恢复目录为 scripts/edge_sem/artifacts/ep9_v1/recovery_reboot_20261114T133748Z。新建独立恢复授权与 retry 审批，从原封存零步初值启动 attempt_002；成功的77次不重训，原120次计划仍剩43次。运行代码及配置无变化，复用 recovery_sampling_v3 已验收的异步显存监测和计划加载优化；新目录中的 runtime_revision.json 与 v3 原文件字节完全相同，单独生成路径对应的 seal，并用 resume_authorization.json 绑定本次恢复。旧版本中的39次历史验收仅表示当时的验收范围，本次77份收据先核对收据seal/SHA，完整产物、指标与权重仍由原 controller.verify_one 在复用前逐项验收。

原 plan/seal、初值、图、特征、折、50轮训练、P2选 best 与评分规则均保持不变。不新增算法、执行器、对照或GPU并行；本次为明确授权的外部中断恢复，不设置自动训练重试。最终七类实验仍计划在有充足显存的服务器执行，本机4GiB限制仅影响当前先导批次。


## EP9：E-B 完成与 EdgeSem v1 冻结

本轮按 PROMPTS r18 完成原名60次、匿名60次 P2 正式拟合；只读复用120个基线结果。原名为唯一主终点，匿名只作预登记描述性敏感性分析。H2采用两项配对p的较大者，与封存H1组成两项Holm族；H1原始p约0.1997，仍不显著。

所有初值共享参数逐位核验，A/Api全部初值相同，u/U为零；8项真实fold0零步输出与6项跨视图装配核验通过。训练计算不变；新增 analysis_eb.py 和 recon/ep9_run.py，现有入口增加E-B身份、矩阵核验及显式监控恢复修订。三套CPU回归和全部收据核验见 ep9_v1/cpu_tests 与 cpu_tests_delivery1、cpu_acceptance.json 与 results/summary.json。

结果报告：scripts/edge_sem/EP9_REPORT.md；综合报告：scripts/edge_sem/EDGESEM_REPORT.md；冻结：scripts/edge_sem/artifacts/frozen_schema/schema.json。机制描述只读取best权重，按outer_test目标入边汇总，不把节点/边当作独立实验。原图、标签、折、旧产物及冻结DFG/NodeSem均保持原SHA。

最终七类实验将在显存充足的服务器另建批次；当前限制仅因本机，不自动启动服务器阶段。已批准的交付调整：大于等于1MiB的JSON以确定性gzip副本交付，原文件、SHA、恢复入口完整保留；本地训练继续读取原JSON，plan/seal与计算不变。Windows长命令写入改用base64标准输入，仅为文件传输方式。

采样恢复修订见 ep9_v1/recovery_sampling_v2：原计划不变，已完成4次结果复用，第5次从封存初值重跑；查询失败保存原异常，最多3次查询，持续失败停止；修订后三套回归在 recovery_sampling_v2/cpu_tests。实际恢复命令：python -B -m scripts.edge_sem.recon.ep9_run run --recovery scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2；初值 prepare，登记 register，验收 accept，封存 seal，授权 authorize，各在独立记录中。


## 2026-11-14：RTX 5080 全创新整合分支（Codex）

用户要求新建包含所有既有创新的分支。已在独立工作树 /home/zhao/SmartContract/ge-sc-llm-rtx5080 创建 rtx5080-rebuild，以 edge-sem@88cc13a7 为基，合入 DFG v2 最新方案、compile-repair@0e6830ed（CP2.2）和 main 历史；NodeSem 最新远程提交及 DDG v1.1 已在祖先链内。来源完整 SHA、逐文件对象核验和冲突处理见 docs/rtx5080_branch_manifest.json，入口 MIGRATION_5080.md。

原分支保留。main 的两个历史交接正文已完整包含在当前文档中；README 保留当前集成入口，原 auto_version_solc.py 字节保留。没有修改算法或训练计算。compile_repair 子树与其原分支一致；本轮仅完成整合，不表示 5080 环境或从源码到训练已验收，也不自动推进 CP3。外部基础模型按固定版本另行准备，项目权重在新批次重训；原名主视图与匿名对比接口按后续新计划登记。最终服务器实验独立建批次，原本机显存限制不继承为新机器固定规则。


## 2026-12-13 | English translation and terminology review

Modified by Codex. This revision translates the following files or updates their references. The original text and historical file hashes remain available in the parent commit. No training was performed. The model architecture, split definitions, labels and reported metrics are unchanged.

- `compile_repair/REPORT_TEMPLATE.md`
- `compile_repair/artifacts/cp2_6c_v1/README.md`
- `compile_repair/artifacts/cp2_6c_v2/README.md`
- `compile_repair/artifacts/cp2_6c_v3/README.md`
- `compile_repair/artifacts/cp2_desc_v1/README.md`
- `compile_repair/artifacts/cr_store_mando_v1/README.md`
- `compile_repair/artifacts/cr_store_mando_v2/README.md`
- `compile_repair/artifacts/cr_store_mando_v3/README.md`
- `compile_repair/artifacts/cr_store_mando_v4/README.md`
- `compile_repair/docs/README.md`
- `compile_repair/pipeline.py`
- `compile_repair/tests/test_core.py`
- `compile_repair/tests/test_pipeline.py`
- `docs/github_archive_prompt8a_2026-10-27.md`
- `docs/github_archive_prompt8b_2026-10-28.md`
- `docs/github_archive_prompt8d_2026-10-29.md`
- `docs/github_archive_prompt8e_2026-10-29.md`
- `docs/github_archive_prompt8f_2026-10-29.md`
- `docs/github_archive_prompt8g_2026-10-30.md`
- `scripts/DFG/DDG_INTEGRATION_ANALYSIS_2026-10-11.md`
- `scripts/DFG/MANDO_LLM_DDG_Code_Design_Guide.md`
- `scripts/DFG/MANDO_LLM_Phase_I_Statement_Level_Data_Dependencies.md`
- `scripts/DFG/dfg_v2/PROMPTS.md`
- `scripts/DFG/experiments/stage_i_diagnostics/modifier_scope.md`
- `scripts/encode_tokenizer_features.py`

The Phase I proposal now has an English filename. The proposal describes intended behavior. Its hypotheses are distinct from subsequent implementation and evaluation results.


## 2026-12-13 | Methodology and label provenance in English

Modified by Codex. This pass preserves the distinction between label reconstruction and alignment with the reference graphs. The source annotations, training data, graph files and numerical results are unchanged. No training was run. The following paths were translated.

- `Test_code/label_pipeline/DESIGN.txt`
- `Test_code/labeling_v3/README.md`
- `scripts/DFG/experiments/README.md`
- `scripts/DFG/experiments/audit/ddg_diagnostics_v1/README.md`
- `scripts/labeling_v2/README.md`
- `scripts/mando-llm.md`


## 2026-12-13 | English dataset edition en-v1

Modified by Codex. See `DATASET_VERSION.md` and `dataset_translation_en_v1.json` for the changed files, digests and compatibility notes. Labels and fold membership are unchanged. Use fresh caches for this edition. Existing results retain their original provenance. No training was run.


## 2026-12-13 | English methods and research records

Modified by Codex. The following files were translated or updated for English output. Results and audit decisions describe their original runs. Historical excerpts, including fields named `verbatim` or `quote`, are translations. They convey no new authorization. For exact wording, original file hashes and byte-for-byte replay, use the source revision [`727011ecfd5f`](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/727011ecfd5f1f56491545e0efff45eb5d706ff9). No model was trained during this revision.

- `MIGRATION_5080.md`
- `compile_repair/CP0_1_REPORT.md`
- `compile_repair/CP0_REPORT.md`
- `compile_repair/CP1_REPORT.md`
- `compile_repair/CP2_REPORT.md`
- `compile_repair/PROGRESS.md`
- `compile_repair/RECON.md`
- `compile_repair/artifacts/cp0_1_compilers_v1/README.md`
- `compile_repair/artifacts/cp0_1_compilers_v1/authorization.json`
- `compile_repair/artifacts/cp0_1_compilers_v2/README.md`
- `compile_repair/artifacts/cp0_1_development_v1/README.md`
- `compile_repair/artifacts/cp0_1_env_v1/README.md`
- `compile_repair/artifacts/cp0_1_env_v1/authorization.json`
- `compile_repair/artifacts/cp0_1_env_v1/baseline.json`
- `compile_repair/artifacts/cp0_1_env_v1/environment_installation_request.json`
- `compile_repair/artifacts/cp0_1_env_v2/README.md`
- `compile_repair/artifacts/cp0_1_env_v2/baseline.json`
- `compile_repair/artifacts/cp0_1_review_v1/README.md`
- `compile_repair/artifacts/cp0_1bc_review_v1/README.md`
- `compile_repair/artifacts/cp0_1c2_review_v1/README.md`
- `compile_repair/artifacts/cp0_compatibility_install_v1/authorization.json`
- `compile_repair/artifacts/cp0_compiler_install_v1/authorization.json`
- `compile_repair/artifacts/cp0_continue_v1/README.md`
- `compile_repair/artifacts/cp0_development_v1/authorization.json`
- `compile_repair/artifacts/cp0_development_v1/metadata_read_authorization.json`
- `compile_repair/artifacts/cp0_review_v1/README.md`
- `compile_repair/artifacts/cp1_1_review_v1/README.md`
- `compile_repair/artifacts/cp1_1_v1/README.md`
- `compile_repair/artifacts/cp1_1_v1/baseline.json`
- `compile_repair/artifacts/cp1_development_v1/README.md`
- `compile_repair/artifacts/cp1_development_v1/baseline.json`
- `compile_repair/artifacts/cp1_historical_v1/README.md`
- `compile_repair/artifacts/cp1_review_v1/README.md`
- `compile_repair/artifacts/cp1_review_v1/verify_cp1_cases.json`
- `compile_repair/artifacts/cp1_sample_v1/README.md`
- `compile_repair/artifacts/cp1_sample_v1/acceptance.jsonl`
- `compile_repair/artifacts/cp1_sample_v1/acceptance_summary.json`
- `compile_repair/artifacts/cp2_1_review_v1/README.md`
- `compile_repair/artifacts/cp2_1_v1/README.md`
- `compile_repair/artifacts/cp2_1_v1/ascending1_acceptance.jsonl`
- `compile_repair/artifacts/cp2_1_v1/ascending2_acceptance.jsonl`
- `compile_repair/artifacts/cp2_1_v1/authorization.json`
- `compile_repair/artifacts/cp2_1_v1/baseline.json`
- `compile_repair/artifacts/cp2_2_v1/README.md`
- `compile_repair/artifacts/cp2_2_v1/authorization.json`
- `compile_repair/artifacts/cp2_2_v1/baseline.json`
- `compile_repair/artifacts/cp2_2_v1/descending_acceptance.jsonl`
- `compile_repair/artifacts/cp2_2_v1/descending_comparison.json`
- `compile_repair/artifacts/cp2_development_v1/README.md`
- `compile_repair/artifacts/cp2_development_v1/ascending1_acceptance.jsonl`
- `compile_repair/artifacts/cp2_development_v1/ascending2_acceptance.jsonl`
- `compile_repair/artifacts/cp2_development_v1/attribution_authorization.json`
- `compile_repair/artifacts/cp2_development_v1/baseline.json`
- `compile_repair/artifacts/cp2_development_v1/cp2_summary.json`
- `compile_repair/artifacts/cp2_review_v1/README.md`
- `compile_repair/artifacts/cr_pre_v1/README.md`
- `compile_repair/artifacts/cr_pre_v2/README.md`
- `compile_repair/artifacts/cr_pre_v2/dappscan_stats.json`
- `compile_repair/docs/DECISIONS.md`
- `compile_repair/docs/HANDOVER.md`
- `scripts/DFG/B1_FIX_2026-10-12.md`
- `scripts/DFG/DDG_INTEGRATION_ANALYSIS_2026-10-11.md`
- `scripts/DFG/IMPLEMENTATION_NOTES.md`
- `scripts/DFG/audit/b1_fix_2026-10-12/before.json`
- `scripts/DFG/audit/handover_entry_2026-10-12.md`
- `scripts/DFG/audit/implementation_after_2026-10-12.json`
- `scripts/DFG/audit/implementation_before_2026-10-12.json`
- `scripts/DFG/audit/review_manifest_2026-10-11.json`
- `scripts/DFG/audit/training_entry_2026-10-12.md`
- `scripts/DFG/dfg_v2/RECON.md`
- `scripts/DFG/dfg_v2/experiment/reporting.py`
- `scripts/DFG/dfg_v2/recon.json`
- `scripts/DFG/dfg_v2/recon_report.py`
- `scripts/DFG/dfg_v2/tests/test_batch.py`
- `scripts/DFG/dfg_v2/tests/test_l1_occurrences.py`
- `scripts/DFG/dfg_v2/tests/test_prompt8e_real_names.py`
- `scripts/DFG/dfg_v2/tests/test_prompt8f_anon_parity.py`
- `scripts/DFG/dfg_v2/tests/test_prompt8g_spelling.py`
- `scripts/DFG/dfg_v2/tests/test_reporting.py`
- `scripts/DFG/dfg_v2/tests/test_review_sheet.py`
- `scripts/DFG/dfg_v2/tests/test_validate_slither.py`
- `scripts/DFG/experiments/FORMAL_EXPERIMENT_REPORT_2026-10-12.md`
- `scripts/DFG/experiments/PAPER_KFOLD_REPORT_2026-10-12.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/manual_dependency_review.csv`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/report.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/interim_A/manual_dependency_review.csv`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/interim_A/report.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch_authorization.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/before_tracked.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/legacy_final.xml`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/legacy_tests.xml`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8a_v1/before_tracked.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8a_v1/documentation_start_receipt.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8a_v1/legacy_tests.xml`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8b0_v1/before.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8b0_v1/legacy.xml`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8b0_v1/legacy_frozen.xml`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8b0_v1/user_decisions.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8b_v1/before.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8b_v1/legacy_final.xml`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8b_v1/legacy_preflight.xml`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/BC_final_summary_review/audit.py`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/tests/legacy.xml`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8h_v1/cache_fix_v1/approval.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8h_v1/resume_v2/approval.json`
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
- `scripts/edge_sem/EDGESEM_REPORT.md`
- `scripts/edge_sem/EP8_REPORT.md`
- `scripts/edge_sem/EP9_REPORT.md`
- `scripts/edge_sem/analysis_ea.py`
- `scripts/edge_sem/analysis_eb.py`
- `scripts/edge_sem/artifacts/ep0d_v1/adjustment_approval.json`
- `scripts/edge_sem/artifacts/ep0e_v1/wildcard_approval.json`
- `scripts/edge_sem/artifacts/ep5_v1/verification_resume1.json`
- `scripts/edge_sem/artifacts/ep6_v1/decisions.json`
- `scripts/edge_sem/artifacts/ep7_original_v1/formal/execution_authorization.json`
- `scripts/edge_sem/artifacts/ep7_original_v1/gpu_probes/execution_authorization.json`
- `scripts/edge_sem/artifacts/ep7_original_v1/norm_pilot/execution_authorization.json`
- `scripts/edge_sem/artifacts/ep7_original_v1/protocol_p2/decisions.json`
- `scripts/edge_sem/artifacts/ep7_original_v1/protocol_p2/registration.json`
- `scripts/edge_sem/artifacts/ep7_original_v1/user_decision.json`
- `scripts/edge_sem/artifacts/ep7_v1/approved_adaptations.json`
- `scripts/edge_sem/artifacts/ep7_v1/baseline/scripts__edge_sem__recon__ep6_common.py.txt`
- `scripts/edge_sem/artifacts/ep7_v1/development_checks.json`
- `scripts/edge_sem/artifacts/ep8_v1/baseline/scripts__edge_sem__recon__ep6_common.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/baseline/scripts__edge_sem__recon__ep7_original.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/decisions.json`
- `scripts/edge_sem/artifacts/ep8_v1/execution_request.json`
- `scripts/edge_sem/artifacts/ep8_v1/preparation_revision_v2/analysis_ea.final.txt`
- `scripts/edge_sem/artifacts/ep8_v1/preparation_revision_v2/analysis_ea.py.final.txt`
- `scripts/edge_sem/artifacts/ep8_v1/preparation_revision_v2/approval.json`
- `scripts/edge_sem/artifacts/ep8_v1/preparation_revision_v2/recon__ep8_run.py.final.txt`
- `scripts/edge_sem/artifacts/ep8_v1/primary/runtime/scripts__edge_sem__analysis_ea.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/primary/runtime/scripts__edge_sem__recon__ep8_run.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/protocol_p2/registration.json`
- `scripts/edge_sem/artifacts/ep8_v1/sensitivity/runtime/scripts__edge_sem__analysis_ea.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/sensitivity/runtime/scripts__edge_sem__recon__ep8_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/authorization.json`
- `scripts/edge_sem/artifacts/ep9_v1/baseline/scripts__edge_sem__analysis_ea.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/baseline/scripts__edge_sem__recon__ep6_common.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/baseline/scripts__edge_sem__recon__ep7_original.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/baseline/scripts__edge_sem__recon__ep8_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/decisions.json`
- `scripts/edge_sem/artifacts/ep9_v1/delivery_revision1/approval.json`
- `scripts/edge_sem/artifacts/ep9_v1/delivery_revision1/tests_proposed.txt`
- `scripts/edge_sem/artifacts/ep9_v1/delivery_revision2/resume1/authorization.json`
- `scripts/edge_sem/artifacts/ep9_v1/primary/execution_authorization.json`
- `scripts/edge_sem/artifacts/ep9_v1/primary/runtime/scripts__edge_sem__analysis_ea.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/primary/runtime/scripts__edge_sem__analysis_eb.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/primary/runtime/scripts__edge_sem__recon__ep8_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/protocol_p2/registration.json`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_reboot_20261114T133748Z/resume_authorization.json`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v1/request.json`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2/request.json`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2/runtime/scripts__edge_sem__analysis_ea.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2/runtime/scripts__edge_sem__analysis_eb.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2/runtime/scripts__edge_sem__recon__ep8_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v3/request.json`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v3/runtime/scripts__edge_sem__analysis_ea.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v3/runtime/scripts__edge_sem__analysis_eb.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v3/runtime/scripts__edge_sem__recon__ep8_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v3/runtime/scripts__edge_sem__recon__ep9_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/sensitivity/execution_authorization.json`
- `scripts/edge_sem/artifacts/ep9_v1/sensitivity/runs/reentrancy_node/fold_5/G3R-TA/attempt_001.interruption.json`
- `scripts/edge_sem/artifacts/ep9_v1/sensitivity/runtime/scripts__edge_sem__analysis_ea.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/sensitivity/runtime/scripts__edge_sem__analysis_eb.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/sensitivity/runtime/scripts__edge_sem__recon__ep8_run.py.txt`
- `scripts/edge_sem/recon/ep6_common.py`
- `scripts/edge_sem/recon/ep7_original.py`
- `scripts/edge_sem/recon/ep8_run.py`
- `scripts/edge_sem/recon/ep9_run.py`
- `scripts/edge_sem/tests/test_ep9_delivery.py`
- `scripts/labeling_v2/history/handover_append.txt`
- `scripts/labeling_v2/history/readme_content.txt`
- `scripts/labeling_v2/history/training_append.txt`
- `scripts/node_sem/NS_P6C2_REPORT.md`
- `scripts/node_sem/NS_P6C_REPORT.md`
- `scripts/node_sem/NS_P7B_REPORT.md`
- `scripts/node_sem/NS_P7C_REPORT.md`
- `scripts/node_sem/NS_P7_REPORT.md`
- `scripts/node_sem/artifacts/batch_NA_v1/authorization.json`
- `scripts/node_sem/artifacts/batch_NA_v1/decisions_P5A.json`
- `scripts/node_sem/artifacts/batch_NA_v1/power_check.json`
- `scripts/node_sem/artifacts/batch_NA_v1/runtime_archive/scripts/DFG/dfg_v2/experiment/reporting.py`
- `scripts/node_sem/artifacts/batch_NA_v1/runtime_archive/scripts/DFG/dfg_v2/recon_report.py`
- `scripts/node_sem/artifacts/batch_NA_v1/runtime_archive/scripts/DFG/experiments/audit/ddg_diagnostics_v1/write_report.py`
- `scripts/node_sem/artifacts/batch_NB_v1/analysis_checks/attention_summary.py`
- `scripts/node_sem/artifacts/batch_NB_v1/authorization.json`
- `scripts/node_sem/artifacts/batch_NB_v1/execution_decisions.json`
- `scripts/node_sem/artifacts/batch_NB_v1/manual_resume_20261105_v1/authorization.json`
- `scripts/node_sem/artifacts/batch_NB_v1/manual_resume_20261105_v1/recovery_common.py`
- `scripts/node_sem/artifacts/batch_NB_v1/runtime_archive/scripts/DFG/dfg_v2/experiment/reporting.py`
- `scripts/node_sem/artifacts/batch_NB_v1/runtime_archive/scripts/DFG/dfg_v2/recon_report.py`
- `scripts/node_sem/artifacts/batch_NB_v1/runtime_archive/scripts/DFG/experiments/audit/ddg_diagnostics_v1/write_report.py`
- `scripts/node_sem/artifacts/batch_NB_v1/runtime_archive/scripts/node_sem/reporting.py`
- `scripts/node_sem/artifacts/batch_NC1_v1/authorization.json`
- `scripts/node_sem/artifacts/batch_NC1_v1/execution_decisions.json`
- `scripts/node_sem/artifacts/batch_NC1_v1/execution_power_check.json`
- `scripts/node_sem/artifacts/batch_NC2_v1/authorization.json`
- `scripts/node_sem/artifacts/batch_NC2_v1/execution_decisions.json`
- `scripts/node_sem/artifacts/batch_NC2_v1/execution_power_check.json`
- `scripts/node_sem/artifacts/facts_v1/accepted_attempt4/precision_summary.json`
- `scripts/node_sem/artifacts/facts_v1/started.json`
- `scripts/node_sem/artifacts/llm_v1/REPORT.md`
- `scripts/node_sem/artifacts/llm_v2/REPORT.md`
- `scripts/node_sem/artifacts/llm_v3/REPORT.md`
- `scripts/node_sem/artifacts/ns_p1_acceptance/decisions.json`
- `scripts/node_sem/artifacts/ns_p1_equivalence/acceptance_revision1/approval.json`
- `scripts/node_sem/artifacts/ns_p1_equivalence/acceptance_revision1/batch/authorization.json`
- `scripts/node_sem/artifacts/ns_p1b/diagnostic_scope_approval.json`
- `scripts/node_sem/artifacts/ns_p2b/started.json`
- `scripts/node_sem/artifacts/ns_p3/attempt_b2/started.json`
- `scripts/node_sem/artifacts/ns_p3/started.json`
- `scripts/node_sem/artifacts/ns_p3a3/original_tests.xml`
- `scripts/node_sem/artifacts/ns_p6_checks/decisions_verbatim.json`
- `scripts/node_sem/artifacts/ns_p6c/REPORT.md`
- `scripts/node_sem/artifacts/ns_p6c/cpu_parallel_revision/interruption.json`
- `scripts/node_sem/artifacts/ns_p6c/decisions.json`
- `scripts/node_sem/artifacts/ns_p6c/na_checkpoint_note.json`
- `scripts/node_sem/artifacts/ns_p6c2/REPORT.md`
- `scripts/node_sem/artifacts/ns_p6c2/checks/finalizer_before_inventory_fix.py`
- `scripts/node_sem/artifacts/ns_p8a_checks/decisions.json`
- `scripts/node_sem/artifacts/ns_p8a_checks/power_check.json`
- `scripts/node_sem/artifacts/summary_NS_v1/collection_attempt2/decisions.json`
- `scripts/node_sem/artifacts/summary_NS_v1/collection_attempt3/decisions.json`
- `scripts/node_sem/artifacts/summary_NS_v1/decisions.json`
- `scripts/node_sem/offline/test_ctx_budget.py`
- `scripts/node_sem/p6c2_finalize.py`
- `scripts/node_sem/p6c_finalize.py`
- `scripts/node_sem/p6c_finalize_v2.py`
- `scripts/node_sem/p6c_run.py`
- `scripts/node_sem/p7_finalize.py`
- `scripts/node_sem/p7b_finalize.py`
- `scripts/node_sem/p7c_report.py`
- `scripts/node_sem/reporting.py`
- `scripts/node_sem/summary.py`
- `scripts/node_sem/tests/test_llm_inputs.py`
- `scripts/node_sem/tests/test_llm_inputs_v2.py`


## 2026-12-13 | English research histories and specifications

Modified by Codex. This revision translates the following files or shared sections, preserving the sequence of proposals, corrections, acceptance checks and reported results. The histories describe the original experiments. Earlier hashes and byte offsets refer to the source versions. The pip metadata examples use fullwidth Latin letters to retain two-cell display widths where applicable. Translated audit commands and local paths describe past runs and require the corresponding source environment for exact replay. No training was rerun for this documentation update.

English document emitters still run the UTF-8 checks without requiring Chinese characters in the translated output.

- `HANDOVER.md` (shared sections only)
- `compile_repair/PROMPTS.md`
- `compile_repair/artifacts/cp0_1_env_v1/pip_install_report.json`
- `compile_repair/artifacts/cp0_1_env_v1/pip_resolution.json`
- `compile_repair/artifacts/cp0_1_env_v1/pip_resolution_isolated.json`
- `compile_repair/artifacts/cp0_1_env_v2/final_audit_command.txt`
- `compile_repair/docs/CHANGE_LOG.md`
- `docs/training_changes_2026-10-07.md` (shared sections only)
- `scripts/DFG/audit/HANDOVER.md.before_2026-10-12`
- `scripts/DFG/audit/training_changes_2026-10-07.md.before_2026-10-12`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8b0_v1/stage_B_amendment.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/documentation_drafts/implementation.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/emit_final_docs.py`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8f_v1/naming/access_control/0x0be4a987fd8dcbd2fff64ba4131d3a208307f667.sol.json`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8f_v1/naming/reentrancy/0x6064997937870a11b97490350dfc68e18685f8b1.sol.json`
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
- `scripts/edge_sem/EP4_REPORT.md`
- `scripts/edge_sem/EP5_REPORT.md`
- `scripts/edge_sem/EP6_REPORT.md`
- `scripts/edge_sem/EP7_ORIGINAL_REPORT.md`
- `scripts/edge_sem/artifacts/ep6_v1/documentation_revision1/before/HANDOVER.md` (shared sections only)
- `scripts/edge_sem/artifacts/ep6_v1/documentation_revision1/before/docs/training_changes_2026-10-07.md` (shared sections only)
- `scripts/edge_sem/artifacts/ep6_v1/documentation_revision1/before/scripts/edge_sem/EP6_REPORT.md`
- `scripts/edge_sem/artifacts/ep6_v1/documentation_revision1/before/scripts/edge_sem/recon/ep6_report.py`
- `scripts/edge_sem/artifacts/ep7_original_v1/completion_attempt2/report_writer.py.txt`
- `scripts/edge_sem/artifacts/ep7_v1/baseline/scripts__edge_sem__recon__ep0b_report.py.txt`
- `scripts/edge_sem/artifacts/ep7_v1/baseline/scripts__edge_sem__recon__ep4_document.py.txt`
- `scripts/edge_sem/artifacts/ep7_v1/baseline/scripts__edge_sem__recon__ep5_report.py.txt`
- `scripts/edge_sem/artifacts/ep7_v1/baseline/scripts__edge_sem__recon__ep6_report.py.txt`
- `scripts/edge_sem/artifacts/ep7_v1/baseline/scripts__edge_sem__recon__report.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/analysis_input_check_attempt1/analysis_ea.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/baseline/scripts__edge_sem__recon__ep0b_report.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/baseline/scripts__edge_sem__recon__ep4_document.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/baseline/scripts__edge_sem__recon__ep5_report.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/baseline/scripts__edge_sem__recon__ep6_report.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/baseline/scripts__edge_sem__recon__report.py.txt`
- `scripts/edge_sem/artifacts/ep8_v1/preparation_revision_v2/analysis_ea.py.after.txt`
- `scripts/edge_sem/artifacts/ep8_v1/preparation_revision_v2/analysis_ea.py.before.txt`
- `scripts/edge_sem/artifacts/ep8_v1/preparation_revision_v2/ep8_run.py.before.txt`
- `scripts/edge_sem/artifacts/ep8_v1/preparation_revision_v2/recon__ep8_run.py.after.txt`
- `scripts/edge_sem/artifacts/ep9_v1/baseline/scripts__edge_sem__recon__ep0b_report.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/baseline/scripts__edge_sem__recon__ep4_document.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/baseline/scripts__edge_sem__recon__ep5_report.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/baseline/scripts__edge_sem__recon__ep6_report.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/baseline/scripts__edge_sem__recon__report.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/delivery_revision1/driver_before_delivery.txt`
- `scripts/edge_sem/artifacts/ep9_v1/delivery_revision1/driver_proposed.txt`
- `scripts/edge_sem/artifacts/ep9_v1/preparation_source_initial.txt`
- `scripts/edge_sem/artifacts/ep9_v1/primary/runtime/scripts__edge_sem__recon__ep9_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v1/before_sources/scripts__edge_sem__recon__ep9_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2/followup_commands.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v2/runtime/scripts__edge_sem__recon__ep9_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/recovery_sampling_v3/before/recon__ep9_run.py.txt`
- `scripts/edge_sem/artifacts/ep9_v1/sensitivity/runtime/scripts__edge_sem__recon__ep9_run.py.txt`
- `scripts/edge_sem/recon/ep0b_report.py`
- `scripts/edge_sem/recon/ep4_document.py`
- `scripts/edge_sem/recon/ep5_report.py`
- `scripts/edge_sem/recon/ep6_report.py`
- `scripts/edge_sem/recon/report.py`
- `scripts/labeling_v2/history/HANDOVER.md.before`
- `scripts/labeling_v2/history/training_changes_2026-10-07.md.before`
- `scripts/node_sem/NODESEM_REPORT.md`
- `scripts/node_sem/NS_P3B2_REPORT.md`
- `scripts/node_sem/NS_P3B_REPORT.md`
- `scripts/node_sem/NS_P5A_REPORT.md`
- `scripts/node_sem/NS_P6_REPORT.md`
- `scripts/node_sem/NS_P8B_REPORT.md`
- `scripts/node_sem/artifacts/batch_NA_v1/finish_delivery.py`
- `scripts/node_sem/artifacts/batch_NB_v1/analysis_checks/write_final_docs.py`
- `scripts/node_sem/artifacts/batch_NC2_v1/checks/finalize_preparation.py`
- `scripts/node_sem/artifacts/batch_NC2_v1/preparation_report.md`
- `scripts/node_sem/artifacts/ns_p3/attempt_b2/finalize_docs.py`
- `scripts/node_sem/artifacts/ns_p3/finalize_docs.py`
- `scripts/node_sem/artifacts/ns_p4/attempt3/resume2/build_report.py`
- `scripts/node_sem/summary_report.py`


## English research documentation | 2026-12-13

Modified by Codex. This revision translates the documents below. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/fc91071570fdee2fc479eff6ffae17641e509ee1).

- `scripts/DFG/AUTHOR_GRAPH_NEXT_STAGE_DESIGN_2026-10-20.md`
- `scripts/DFG/README.md`
- `scripts/DFG/dfg_v2/benchmark_v2/PROMPT8G_README.md`
- `scripts/DFG/experiments/artifacts/buggy18_hgt_llm_comparison_v1/README.md`
- `scripts/DFG/experiments/artifacts/design_code_review_20261021_v1/REVIEW_REPORT.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/REPORT.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/interim_A/REPORT_INTERIM_A.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/BC_final_summary_review/REVIEW.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/F_naming_risk/CAVEAT.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/documentation_drafts/result_interpretation.md`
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
- `scripts/edge_sem/EP7_README.md`
- `scripts/edge_sem/artifacts/ep2_v1/call_fix/REPORT.md`
- `scripts/edge_sem/artifacts/ep6_v1/README.md`
- `scripts/edge_sem/artifacts/ep6_v1/documentation_revision1/before/scripts/edge_sem/artifacts/ep6_v1/README.md`
- `scripts/edge_sem/artifacts/ep8_v1/README.md`
- `scripts/edge_sem/artifacts/ep9_v1/README.md`
- `scripts/node_sem/EXPERIMENT_POLICY.md`
- `scripts/node_sem/behavior_coverage.md`


## Additional English methods and results | 2026-12-13

Modified by Codex. This revision translates the documents below. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/0a4296231e648469d0fe11d36c27efd6b6fd0dfc).

- `scripts/DFG/dfg_v2/PROMPT6BC_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT6D1_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT6D2_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT6_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT7B1_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT7B2_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT7B3_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT7B4_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT7B_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT7C_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT7_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8A_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8B0_REPORT.md`
- `scripts/edge_sem/EP1_REPORT.md`
- `scripts/edge_sem/EP2_REPORT.md`
- `scripts/edge_sem/EP3_REPORT.md`
- `scripts/edge_sem/EP7_REPORT.md`
- `scripts/node_sem/NS_P1B_REPORT.md`
- `scripts/node_sem/NS_P1_REPORT.md`
- `scripts/node_sem/NS_P2B_REPORT.md`
- `scripts/node_sem/NS_P2_REPORT.md`
- `scripts/node_sem/NS_P3A2_REPORT.md`
- `scripts/node_sem/NS_P3A3_REPORT.md`
- `scripts/node_sem/NS_P3A_REPORT.md`
- `scripts/node_sem/NS_P4B_REPORT.md`
- `scripts/node_sem/NS_P4_REPORT.md`
- `scripts/node_sem/NS_P5_REPORT.md`
- `scripts/node_sem/NS_P6_README.md`
- `scripts/node_sem/NS_P8A_README.md`
- `scripts/node_sem/NS_P8A_REPORT.md`
- `scripts/node_sem/NS_P8B_README.md`
- `scripts/node_sem/artifacts/batch_NA_v1/inputs/EXPERIMENT_POLICY.md`
- `scripts/node_sem/artifacts/batch_NA_v1/reports/REPORT.md`
- `scripts/node_sem/artifacts/batch_NB_v1/inputs/EXPERIMENT_POLICY.md`
- `scripts/node_sem/artifacts/batch_NC1_v1/inputs/EXPERIMENT_POLICY.md`
- `scripts/node_sem/artifacts/batch_NC2_v1/inputs/EXPERIMENT_POLICY.md`
- `scripts/node_sem/artifacts/ns_p5/handover.template.md`
- `scripts/node_sem/artifacts/ns_p5/progress.template.md`
- `scripts/node_sem/artifacts/summary_NS_v1/README.md`


## English translations of technical specifications and verification reports | 2026-12-13

Modified by Codex. This revision translates the documents below. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/400d711b9e45f29faf67c9c629a9bda03dd4682a).

- `scripts/DFG/dfg_v2/PROMPT6D_CATEGORY_EXAMPLES.md`
- `scripts/DFG/dfg_v2/PROMPT6D_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8B_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8C_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8D_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8E_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8F_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8G_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8H_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8_REPORT.md`
- `scripts/DFG/dfg_v2/REVIEW_8B_LABELS_AND_LEAKAGE.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/documentation_drafts/ADE.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/documentation_drafts/report_fixed.md`
- `scripts/node_sem/RECON.md`
- `scripts/node_sem/artifacts/batch_NC1_v1/final_checks/report_before_finalization.md`
- `scripts/node_sem/artifacts/ns_p5/detail.template.md`
- `scripts/node_sem/artifacts/ns_p5/report.template.md`


## English translations of research histories and compilation studies | 2026-12-13

Modified by Codex. This revision translates the documents below. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/e8194f9b917c3998befbb1459c78ee3fd28bf90f).

- `scripts/DFG/dfg_v2/PROGRESS.md`
- `scripts/node_sem/PROGRESS.md`


## English translations of NodeSem and DFG experimental records (en-v1) | 2026-12-13

Modified by Codex. This revision translates the documents below. Historical digests identify the original bytes. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/0fc850490177c82f074012f9bc15ecec260ebf93).

- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/documentation_draft.json`
- `scripts/node_sem/artifacts/ns_p2b/document_prose.json`
- `scripts/node_sem/artifacts/ns_p2b/document_rewrite.json`
- `scripts/node_sem/artifacts/ns_p2b/document_templates.json`
- `scripts/node_sem/artifacts/ns_p2b/preexisting_document_edits.patch`
- `scripts/node_sem/artifacts/ns_p4/report_sections.json`
- `scripts/node_sem/artifacts/ns_p6_checks/delivery_text.json`
- `scripts/node_sem/artifacts/summary_NS_v1/case_review_notes.json`
- `scripts/node_sem/artifacts/summary_NS_v1/reports/reviewed_cases.csv`
- `scripts/node_sem/artifacts/summary_NS_v1/reports/reviewed_cases.json`


## English translations of EdgeSem protocols and historical records (en-v1) | 2026-12-13

Modified by Codex. This revision translates the documents below. The historical EP0 verification log preserves both the 73-dimensional specification and the separate assertion of length 68 as recorded. Do not interpret those two figures as a single consistent schema. Historical digests identify the original bytes. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/13ef3de1911daf5e008cbc90ffb8a1d39d940382).

- `scripts/edge_sem/PROGRESS.md`
- `scripts/edge_sem/PROMPTS.md`
- `scripts/edge_sem/RECON.md`
- `scripts/edge_sem/artifacts/ep0_v1/execution/final_verification.log`
- `scripts/edge_sem/artifacts/ep6_v1/documentation_revision1/before/scripts/edge_sem/PROGRESS.md`


## DFG v2 research protocol | 2026-12-13

Modified by Codex. Translated `scripts/DFG/dfg_v2/PROMPTS.md` into English. Historical parameters, authorization records and results remain specific to their original runs. No experiments were repeated. See [the preceding revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/4f5124ed35c32bbea8065349283fb2e38fa4ae31) for the original text.


## NodeSem research protocol and four input snapshots | 2026-12-13

Modified by Codex. Translated `scripts/node_sem/PROMPTS.md`, `scripts/node_sem/artifacts/batch_NA_v1/inputs/PROMPTS.md`, `scripts/node_sem/artifacts/batch_NB_v1/inputs/PROMPTS.md`, `scripts/node_sem/artifacts/batch_NC1_v1/inputs/PROMPTS.md`, `scripts/node_sem/artifacts/batch_NC2_v1/inputs/PROMPTS.md` into English. Historical parameters, authorization records and results remain specific to their original runs. No experiments were repeated. See [the preceding revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/34463b42f27329cc46b333629dd4fdfa6eda1ab6) for the original text.
