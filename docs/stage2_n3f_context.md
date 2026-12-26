# N3F context comparison on B2R

This follow-up measures whether additional context improves the frozen Qwen reading on the same seven
categories. All three versions keep the original naming policy, contract card, target text, category
question, model, hidden layer and dimension. Only text before the target changes.

| Version | Additional context |
|---|---|
| `function` | None. Reuse the existing function vector, which already includes state variables and function headers in the card. |
| `summary` | Modifier bodies and rule-based excerpts of called functions |
| `code` | Modifier bodies and source of the same called functions, within the length budget |

The primary contrast is `summary` against `function`. It changes both modifier visibility and callee
context. It cannot establish a separate effect of modifiers. The comparison with `code` measures how
the representation of callees affects the result, subject to the documented limits.

## What Qwen reads

The graph supplies modifier bodies from `mod_enter` edges and direct internal, library and self calls
from `call` edges. The reader also includes direct calls made by the modifier. It follows no further
calls. It can read imported code already resolved by Slither. The scoring population does not change.
Artificial whole-contract units keep their previous reading.

Both versions consider the same first 12 distinct callees in source order. A summary includes a header,
checks, calls out, state changes and returns, in source order, with up to 12 selected statements and
160 source characters per statement. It names relevant inline assembly operations and further calls.
Short bodies use the original code when that is no longer than the summary. The full-code budget is
24,000 characters of called code, with a header fallback. The report counts cuts. The reader checks
the token count of the actual prompt and question against model capacity. The original target-body
limit remains unchanged. A shared prompt is read once for the union of all its category questions.

## AutoDL installation using GitHub REST

Use the pinned `docker/n3f_context_api.py` Git blob and verify its SHA-256 before running it. The
installer accepts a read token on stdin. It does not run Git. It checks the selected runtime files
against pinned Git blob IDs, copies matching local files and retrieves only missing or changed ones
from the GitHub API. Set `N3F_SOURCE` to search an additional previous installation. The default
destination is `/root/autodl-tmp/n3f-context`. The installer never modifies the old checkout. Repeating
the same command verifies an existing installation. Keep the installer inventory synchronized when
making a new release. The installer tests verify the pins.

The previous data, environment and training outputs are under `/root/autodl-tmp/b2r4090`. The system
disk cache is `/root/n3f-huggingface/hub`. The installer wrapper defaults to that path. Override both
`HF_HOME` and `HF_HUB_CACHE` together when moving the weights. Weights are needed for new prompts only.
The original downloader can restore missing weights at the pinned revision. A missing or mismatched
old vector inventory, fit or confirmation stops the study. No old graph fits are retrained.

Run the following stages separately in the installed directory.

```bash
cd /root/autodl-tmp/n3f-context
bash run.sh check
bash run.sh bench
bash run.sh contracts
# Review contract.md before deciding to run the optional line study.
bash run.sh lines
```

* `check` runs on CPU without opening the LLM. It validates the prior scores, file assignment, graph
  data, both required line arms and cached function inventory. It prints the three prompts for the
  same function and category. `different_units` compares summary and code before deduplication across
  categories. The per-version `share` is relative to the original text. The space estimate covers new
  vectors only. Allow additional room for graph fits, reports and any missing weights.
* `bench` times up to 300 pending unique prompts for each new cache. Their vectors are retained.
* `contracts` completes missing readings and uses old graph scores for seeds 1, 2 and 3. The original
  `llm-question-max`, archived, word and GraphCodeBERT scores are aligned from the completed confirmation.
  For the two new readings the same training-fold function probe, within-file maximum and held-out
  fusion are used. The diagnostic function AUC panel refits probes for all versions. No HGT fit runs.
* `lines` reuses the original `base` and `llm` fits from `graph/real-line-max`. It trains the same
  graph arm with each new function vector set. Two versions, three seeds, seven categories and five
  folds give 210 fits. Completed compatible folds are reused after interruption.

The wrapper fixes `MODEL=7b BASE=original NAMES=aliased FEATURE=question@0.75 DIM=512 BATCH=256` and
`SEEDS=1,2,3`. Device and worker selection default to `auto`. The three long stages run under
`nohup` and follow the log in the installed directory. Leaving the log with Ctrl+C leaves the job
running. Check the log before starting the next stage. A lock prevents concurrent writers.

A Git checkout can call `bash docker/stage2_n3f_context.sh MODE` directly. It runs in the foreground.
The optional `all` mode runs both tasks after successful execution of the first, regardless of the
statistical decision. Use the individual modes to review the contract report first.

## Scoring and decision

The implementation uses the existing B2R file assignment, native scored nodes for localization,
contract targets for classification, and the MANDO-HGT reporting code. It computes Buggy-F1 and
Macro-F1 independently using the top two of five folds, also reporting all-five means. The old
classifications and comparison populations must match for every category, seed and fold.

Only the contract `summary - function` comparison determines the proposed adoption decision. The
paired 95% interval for the main Buggy-F1 difference must lie above zero, at least five of seven
category differences must be positive and all three seed differences must be positive. Otherwise
retain `function`. This decision leaves every measured score intact. No DAppSCAN, LLMAV, function AUC
or supplementary false-alarm result changes the main score or the adoption rule. These same contracts
informed earlier design choices. Confirmation on independent data remains necessary.

## Results

Under `$B2R_HOME/semgraph-stage2-n3f/context/7b-aliased-original/`, each completed task has
`TASK.md`, `TASK.json`, seven `scores/TASK-CATEGORY.npz` files and a checksum inventory
`TASK-complete.json`. The task names are `contract` and `line`. Raw scores carry identifiers and file
names. Keep example prompts, model weights, caches and the `graph/` folder local. Nothing is uploaded
by the installer or runner. `N3F_CONTEXT_DONE` signals successful completion even when the result is HOLD.
