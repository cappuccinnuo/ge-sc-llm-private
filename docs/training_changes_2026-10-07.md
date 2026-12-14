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


## 2026-12-13 | English translation and terminology review

Modified by Codex. This revision translates the following files or updates their references. The original text and historical file hashes remain available in the parent commit. No training was performed. The model architecture, split definitions, labels and reported metrics are unchanged.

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

Modified by Codex. The following files were translated or updated for English output. Results and audit decisions describe their original runs. Historical excerpts, including fields named `verbatim` or `quote`, are translations. They convey no new authorization. For exact wording, original file hashes and byte-for-byte replay, use the source revision [`1447c271a930`](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/1447c271a930edb26350f004ba8c63be70f1d2b7). No model was trained during this revision.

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

- `HANDOVER.md` (shared sections only)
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
- `scripts/labeling_v2/history/HANDOVER.md.before`
- `scripts/labeling_v2/history/training_changes_2026-10-07.md.before`


## English research documentation | 2026-12-13

Modified by Codex. This revision translates the documents below. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/87f90ebc3c7d537f1e021209b58c170286c60b69).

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


## Additional English methods and results | 2026-12-13

Modified by Codex. This revision translates the documents below. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/5eaf766ba1e546da31b201f96e81222f9d0d56c4).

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


## English translations of technical specifications and verification reports | 2026-12-13

Modified by Codex. This revision translates the documents below. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/730a7733693de1e9381973d6a3cdbb1b49378846).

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


## English translations of research histories and compilation studies | 2026-12-13

Modified by Codex. This revision translates the documents below. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/f6a8119c37d1add61454119132f32a4aac5ac7e4).

- `scripts/DFG/dfg_v2/PROGRESS.md`


## English translations of NodeSem and DFG experimental records (en-v1) | 2026-12-13

Modified by Codex. This revision translates the documents below. Historical digests identify the original bytes. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/084ab216c222df9fa4bd5e0694c0049fdeccef47).

- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/documentation_draft.json`


## DFG v2 research protocol | 2026-12-13

Modified by Codex. Translated `scripts/DFG/dfg_v2/PROMPTS.md` into English. Historical parameters, authorization records and results remain specific to their original runs. No experiments were repeated. See [the preceding revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/ff9dc74eaff17fbdb56bd488fc249eb1dbb8e3f9) for the original text.
