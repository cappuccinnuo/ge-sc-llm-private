# Dataset B2W handover

B2W is B2R with its `DAppSCAN-clean` negatives replaced by SmartBugs Wild contracts, plus the repaired DAppSCAN files that passed a new audit. Built on 2026-12-27 on branch `dataset-b2w-wild-clean`, from `dataset-b-v2-time-dedup` at `9c4fe965`. **B2R itself is unchanged.**

## Read this first

1. **"Clean" means "no evidence of this category", not "proven safe".** The new negatives passed SmartBugs' tools, two outside checks and the rules below. They have not been audited.
2. **DAppSCAN positives and their new negatives are easy to tell apart without finding any vulnerability.** A bag-of-words classifier separates them with a mean AUC of 0.97 (B2R: 0.64). Read contract-level gains over B2R with this in mind and report results per source. See [Known limits](#known-limits).
3. **B2W and B2R contract-level scores are not comparable**, because the negatives differ. Baselines need rerunning on B2W.
4. **No model has been trained on B2W.**

## What changed from B2R

| | B2R | B2W |
|---|---:|---:|
| Contract rows, all categories | 3,818 | 3,844 |
| Line-level rows | 1,891 | 1,896 |
| Distinct files | 2,563 | 3,133 |
| `DAppSCAN-clean` negatives | 545 | 0 |
| New Wild negatives paired with DAppSCAN | 0 | 558 |
| DAppSCAN positive labels | 545 | 558 |

SolidiFI, LLMAV, LLMAV-clean and the 350 Wild rows paired with SolidiFI are byte-for-byte the B2R rows.

| Category | Rows | Vulnerable | Clean | Line-level | DAppSCAN positives = new Wild negatives |
|---|---:|---:|---:|---:|---:|
| access_control | 312 | 156 | 156 | 152 | 64 |
| arithmetic | 1,466 | 733 | 733 | 731 | 123 |
| denial_of_service | 510 | 255 | 255 | 251 | 96 |
| front_running | 248 | 124 | 124 | 120 | 73 |
| reentrancy | 384 | 192 | 192 | 186 | 104 |
| time_manipulation | 506 | 253 | 253 | 251 | 31 |
| unchecked_low_level_calls | 418 | 209 | 209 | 205 | 67 |

**Why replace them.** All 545 `DAppSCAN-clean` rows are labelled vulnerable in another category, and two contradict a near-identical file labelled for the same category. They are valid one-category negatives but not clean contracts. No file in B2W is both a positive and a negative.

## Files

| File | Content |
|---|---|
| `../dataset_b2w.py` | Composes B2W from frozen B2R and the files below; checks hashes and structure |
| `dappscan_additions.json` | The 12 accepted DAppSCAN files: labels, line eligibility, compiler, edits, groups |
| `sources/` | Three accepted files whose compiler version was changed; the other nine are read from `dataset_candidates/dappscan_repaired_26/` |
| `audit_dappscan_26.csv` | Decision and evidence for all 27 labels |
| `wild_clean/<category>.csv` | The 558 new negatives, with hashes, compiler and graph size |
| `manual_exclusions.csv` | Contracts rejected by reading |
| `screen.py`, `select_wild.py`, `selection_summary.json` | Rules, selection steps and counts |
| `shortcut_check.py`, `shortcut_check.json` | The separability test and its result |

B2W is stored as a difference so that B2R is not duplicated and any change to B2R is refused.

## Using it

```bash
python -m mandohgt fetch  --dataset B2W
python -m mandohgt build  --dataset B2W --labels category
python -m mandohgt verify --dataset B2W --labels category
python -m semgraph build  --dataset B2W --labels category --variants V0 V1 V2 V3 P
python -m hcg.datasets.dataset_b2w check --label-root data     # hashes of all 570 new files
python -m hcg.datasets.dataset_b2w write --out data/b2w        # full manifests in B2R's layout
PYTHONPATH=. python tests/hcg/test_dataset_b2w.py
```

Training needs `--split grouped`, as for B2R. Splits are new and drawn under the name B2W.

**Family of a negative.** Wild rows now belong to two families. Use `pairs_with` (`SolidiFI` or `DAppSCAN`), not `source`, to decide a negative's family. `mandohgt/splits.py` and `b2r_splits.py` do this for B2W only.

**Stage 2 branches.** `stage2-n3-function` and related branches name `"B2R"` in their own code (`semgraph/b2r_*.py`, `mandohgt/b2r_folds.py`, `semgraph/stage2/`). They cannot read B2W until this branch is merged and those lists are extended.

## Audit of the repaired DAppSCAN files

The archive holds 26 files with 27 labels. 25 files passed the strict graph check; `ConsiderationPure.sol` did not. For each label I read the finding in the audit report and the labelled code. The Timvi report is an image, so it was read by OCR.

**A label is accepted when all four hold:**

1. The report describes a weakness of this category in this file, and the file is in scope.
2. The snapshot's code still contains it.
3. The labelled lines cover the reported function or statement.
4. The auditor does not dismiss it or leave it unconfirmed.

Low severity is not a reason to reject: B2R's own DAppSCAN labels include low and informational findings.

**Line level** also requires every labelled line to map to a graph statement, the rule B2 uses for added files. Labels that cover a whole function fail it and are contract level only.

| Decision | Labels | Files |
|---|---:|---|
| Accepted, contract and line level | 5 | BondService, ExchangeService, LeverageService, Escrow, Sliced |
| Accepted, contract level only | 8 | ZkAssetBase, BankingNode (two labels), CToken, DydxFlashLoanAbstraction, RequesterAuthorizerWhitelisterWithToken, StakingProxyUniV3, StrategyCommonChefLP |
| Held: label correct, cannot be built | 1 | IdleLiquidityModule |
| Discarded | 13 | Comptroller, Consideration, ConsiderationPure, DeltaNeutralVault, ElementBridge, EscrowStorage, GenesisGroup, PaidTournaments, Quotation, Revealable, StakingRewardsV3-1, VaultManager, xTRIBE |

Reasons are in `audit_dappscan_26.csv`. The decisions differ from the earlier A/B/C grades in six labels. Five graded B are accepted because the snapshot's code shows the reported fault (both BankingNode labels, DydxFlashLoanAbstraction, Sliced, StrategyCommonChefLP). EscrowStorage, graded A, is discarded because its label sits on a variable declaration and the fault is in `Escrow.sol`.

**Build notes**

- StrategyCommonChefLP, StakingProxyUniV3 and Sliced name solc 0.8.10 or 0.8.12, which crytic-compile 0.2.0 cannot drive. Their version line now names 0.8.9 (step `pragma-outside`, already used in B2R). CFG and call graph node counts equal those of the original version. No labelled line changed.
- IdleLiquidityModule compiles only with `--optimize`. Add it when the pipeline supports options per file.
- The three Timvi files come from one finding and share a split group. ZkAssetBase and RequesterAuthorizerWhitelisterWithToken joined their projects' existing B2R groups.

## Selection of the Wild negatives

Source: the 2,742 contracts of `ge-sc/data/smartbugs-wild-clean-contracts` that MANDO took as clean. The published SmartBugs results list no finding for any of them.

| Step | Contracts left |
|---|---:|
| Pool | 2,742 |
| Address not already in B2R, Dataset A or any LLMAV file (659 removed) | 2,083 |
| No ScrawlD tool reports one of our seven categories (34 removed) | 2,049 |
| Not an exact copy (45) or near copy (716) of used code or of an earlier pool file | 1,288 |
| Compiles unchanged, CFG and call graph are not empty, V1 to V3 build, at least 99% of statements matched | 1,044 |
| Selected | 558 |

**No overlap** is therefore checked by address, by code key (comments, whitespace and version line removed) and by token 5-gram Jaccard similarity of at least 0.90, the project's own definitions in `hcg/datasets/dedup.py`. Comparison covers B2R sources and compiled views, all LLMAV contracts, all Dataset A sources and the accepted DAppSCAN files. Each contract is used in one category only.

**Category rules.** A contract is refused as a negative for a category if a function is identical to one labelled vulnerable for that category, or if it matches a pattern below. A match means "do not use here", not "vulnerable".

| Category | Refused when the code has |
|---|---|
| access_control | `tx.origin`, delegatecall, `ecrecover`, unguarded selfdestruct or balance withdrawal, misspelled constructor, or a public function without a check that sets state from its arguments |
| arithmetic | arithmetic on variables outside a checked library (constant supply formulas are allowed) |
| denial_of_service | a loop bounded by a length, count or total, or an external call in a loop |
| front_running | `approve` that overwrites a non-zero allowance, a zero minimum output, or an exchange trade |
| reentrancy | a state write after a transfer or call, a call that forwards value, or a callback to a caller-chosen contract |
| time_manipulation | any use of `now` or `block.timestamp` |
| unchecked_low_level_calls | a dropped result of `send`, `call` or a token transfer |

**These rules were needed.** While reading selected contracts I found real faults that every tool had missed. One example is `0x3f1e694ca4ef7d409c975d4577fd023cecf78197`, whose public `transferTo(_from, _to, _value)` lets anyone move anyone's tokens. Each fault found became a rule or a manual exclusion, and the selection was redrawn.

**Draw.** One optimal assignment pairs each DAppSCAN positive with one contract. Cost is the distance in log CFG node count plus 1.0 if only one of the two is a token contract. The weight was chosen from balance alone; no model result was used. Two Python and SciPy versions gave the same selection.

## Checks done

- Composition: every retained B2R row and overlay entry is identical to B2R; classes balance 1:1 in each family and category.
- Hashes of the 570 new source files and compiled texts.
- The graph gate of `b2_graph_check.py` on each of the 570 new files, with Slither 0.8.0, crytic-compile 0.2.0 and pinned solc.
- Grouped splits for all seven categories and both levels: 20 repeats each, no shared project, group or text between training and test.
- Unit tests for B2W and the existing B2R tests.
- Full graph build and `verify` for front_running, the category with the most new material relative to its size: 248/248 files at contract level and 120/120 at line level, all checks passed. One inherited B2R file, `dappscan_b523fc4821_ProPoolLib.sol`, has no labelled graph node at either level, so it adds a positive without a line target.

**Not done:** a full build of the other categories, V0 to V3 set builds, GPU training, and a manual audit of every new negative.

## Known limits

**1. Source shortcut.** Results of `shortcut_check.py`, means over seven categories, for DAppSCAN positives against their paired negatives:

| Measure | B2R | B2W |
|---|---:|---:|
| AUC from words alone, version lines removed | 0.64 | 0.97 |
| AUC from graph size alone | 0.53 | 0.71 |
| Token contracts among positives / negatives | - | 16% / 59% |
| B2R's DAppSCAN-clean files called vulnerable after training on B2W pairs | - | 96% |

Wild contracts are Solidity 0.4 or 0.5 (397 and 161 of the 558) and mostly small tokens; most DAppSCAN positives are 0.6 to 0.8 protocol code. Matching reduced the token share from 78% to 59% but cannot remove the difference: median CFG size is 534 nodes for positives and 276 for negatives.

*Advice:* report contract-level scores per family. Also score B2W-trained models on B2R's `DAppSCAN-clean` files as a hard test; a high false-positive rate there means the model learned the source. Line-level training uses vulnerable files only and is not affected.

**2. Rules make negatives easier.** Excluding every use of block time, for example, means the time task has no harmless time use among its new negatives.

**3. Inherited rows were not cleaned.** The same rules match 81 of B2R's 350 older Wild negatives. One is a confirmed error: `0xf208b39639430081db0a776335886343a9c64d9a` is a negative for unchecked_low_level_calls but drops the result of `msg.sender.call.value(this.balance)`. They were kept so that only the requested subset changed.

**4. Existing DAppSCAN labels were not re-audited.** Seven B2R rows label at least 90% of their file. Of the 27 labels audited here, 13 were discarded, so errors among the older labels are likely.

**5. One reader.** The audit and the reading of Wild contracts were done by Claude alone, without a second independent label.

## Rebuilding the selection

```bash
git clone https://github.com/sujeetc/ScrawlD      # used at commit e0bd6229fafd
python -m hcg.datasets.b2w.select_wild screen --label-root data --scrawld ScrawlD --out work/b2w
python -m hcg.datasets.b2w.select_wild gate   --label-root data --store data/mandohgt/solc --out work/b2w --workers 2
python -m hcg.datasets.b2w.select_wild draw   --label-root data --out work/b2w
```

`screen` needs `experiments/ge-sc-data/source_code` checked out. `gate` needs the faithful environment (`mandohgt/env/setup.sh`) and takes about 20 minutes on two cores. `draw` needs SciPy. Any change to `screen.py` changes the selection, so give the result a new dataset name.
