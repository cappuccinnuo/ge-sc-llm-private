# Dataset B: audit and repair of the 57 excluded files

Date: 2026-12-26. Files: `dataset_b_repaired.json` (manifest) and `dataset_b_repaired/` (sources).

## Result

All 57 files that Dataset B could not build now compile and pass the graph checks on Slither 0.8.0. **28 are accepted and 29 are rejected.** Most rejections are caused by wrong annotations, not by the repair.

| Outcome | Files |
|---|---:|
| Accepted, annotated DAppSCAN | 26 |
| Accepted, clean SmartBugs Wild | 2 |
| Rejected: label contradicts the code or the audit report | 14 |
| Rejected: snapshot already contains the fix for a labelled finding | 7 |
| Rejected: contract could not be restored faithfully | 7 |
| Rejected: repair changes the call graph | 1 |

Of the 26 annotated files, 11 can be used for line-level training under the B2 rule (every labelled line has a statement node). The other 15 are contract-level only.

| Category | Accepted positives | Line-eligible |
|---|---:|---:|
| access_control | 5 | 3 |
| arithmetic | 4 | 3 |
| denial_of_service | 6 | 2 |
| front_running | 4 | 0 |
| reentrancy | 5 | 0 |
| time_manipulation | 1 | 1 |
| unchecked_low_level_calls | 2 | 2 |

These files are **not part of B2R**. B2R, its splits and its graphs are unchanged. Adding them needs a new dataset version with matching negatives and new splits.

## How to build them

Python 3.8, Slither 0.8.0 and the unmodified MANDO-HGT generators. `crytic-compile 0.2.0`, the current version, builds 17 files. The other 11 need `crytic-compile 0.2.4`, because 0.2.0 passes solc 0.8.10 and later an option that they reject. Three files also need `--optimize`: `DeltaNeutralVault.sol`, `IdleLiquidityModule.sol` and `StakingRewardsV3-1.sol`. The manifest gives the setting for each file.

## What was checked

1. **Source.** The code equals the original DAppSCAN file once comments are removed. Imported files come only from the DAppSCAN tree, the audited commit or npm.
2. **Annotation position.** Each label was traced to the original DAppSCAN record. Its text and function match.
3. **Annotation meaning.** The labelled code was read against its category and the audit report. Three image-only reports were read by OCR. A file is rejected if any one of its labels is wrong.
4. **Repair.** Line numbers and labels are unchanged. Undoing the recorded edits gives the original text exactly.
5. **Equivalence.** Bytecode was compared before and after each rewrite, where the contract has any (abstract contracts do not). Graphs were compared with Slither 0.11.6, because 0.8.0 cannot read the originals.
6. **Graphs.** Call graph, control-flow graph and the V1-V3 gate from commit `e2dc5d54` all pass. Every labelled line has a node.
7. **Duplicates.** No accepted file is an exact or near duplicate (Jaccard 0.90) of a B2R or Dataset A file, or of another accepted file.

## Accepted files

"Labelled edits" counts edited lines that carry a label. All six only change how an error is reported.

| File | Category | solc | Line-eligible | Repairs | Labelled edits | Bytecode |
|---|---|---|---|---|---:|---|
| 0x5a8b20e070e82b4e3fb97ecbd71b587a74f2ecc1.sol | clean | 0.4.12 | - | duplicate base-constructor call removed; compiled with 0.4.12 | 0 | 4 of 4 contracts changed |
| 0x8a69a63fca907939e5c7d92a260d8875c8700383.sol | clean | 0.4.13 | - | trailing commas removed from three argument lists; compiled with 0.4.13 | 0 | 3 of 3 contracts changed |
| 10808c5f1d_DeltaNeutralVault.sol | front_running | 0.8.10 --optimize | no | imports flattened onto one import line; custom errors replaced with revert strings (18 reverts); error arguments are lost | 3 | changed in DeltaNeutralVault |
| 1f1c014355_CToken.sol | reentrancy | 0.8.6 | no | imports flattened onto one import line; custom errors replaced with revert strings (45 reverts); error arguments are lost | 1 | none (abstract contract) |
| 1fd5af6f9a_ElementBridge.sol | unchecked_low_level_calls | 0.8.10 | unchecked_low_level_calls | imports flattened onto one import line; custom errors replaced with revert strings (30 reverts); error arguments are lost; version pragma pinned | 0 | changed in ElementBridge |
| 247f69aa75_EscrowStorage.sol | denial_of_service | 0.6.4 | no | imports flattened onto one import line; build-time macros expanded: $$(ErrorCode(X)) to "X" and $$(keccak256(..)) to keccak256(..); version pragma pinned | 0 | no rewrite |
| 2b73b67bf1_BankingNode.sol | front_running, reentrancy | 0.8.4 | no | imports flattened onto one import line; custom errors replaced with revert strings (25 reverts); error arguments are lost; version pragma pinned | 2 | changed in BankingNode |
| 30e8422952_RequesterAuthorizerWhitelisterWithToken.sol | front_running | 0.8.9 | no | imports flattened onto one import line; bytes.concat or string.concat written as abi.encodePacked | 0 | identical |
| 38821ec003_ZkAssetBase.sol | access_control | 0.5.1 | no | imports flattened onto one import line; hexadecimal array sizes written in decimal (9); version pragma pinned | 0 | identical |
| 3a8f2757da_PaidTournaments.sol | denial_of_service | 0.8.10 | denial_of_service | imports flattened onto one import line | 0 | no rewrite |
| 3c6f0fa7a9_ExchangeService.sol | access_control | 0.5.11 | access_control | imports flattened onto one import line; x.sub(y) written as SafeMath.sub(x, y) | 0 | changed in ExchangeService |
| 42618e1e6d_xTRIBE.sol | access_control | 0.8.10 | no | imports flattened onto one import line; custom errors replaced with revert strings (16 reverts); error arguments are lost; version pragma pinned | 0 | changed in xTRIBE |
| 58e20ce29c_Consideration.sol | arithmetic | 0.8.13 | no | imports flattened onto one import line; custom errors replaced with revert strings (46 reverts); error arguments are lost; file-level constants replaced with their values inside assembly | 0 | changed in Consideration |
| 636d7d9e56_Comptroller.sol | reentrancy | 0.8.6 | no | imports flattened onto one import line; custom errors replaced with revert strings (45 reverts); error arguments are lost | 0 | identical |
| 85f02569d2_ConsiderationPure.sol | denial_of_service | 0.8.13 | no | imports flattened onto one import line; custom errors replaced with revert strings (17 reverts); error arguments are lost | 0 | identical |
| 994226a162_Quotation.sol | denial_of_service | 0.5.1 | denial_of_service | imports flattened onto one import line; x.sub(y) written as SafeMath.sub(x, y); version pragma pinned | 0 | changed in TokenData |
| 9fcf54b0f3_DydxFlashLoanAbstraction.sol | denial_of_service | 0.6.9 | no | imports flattened onto one import line; constant ternary on NETWORK (= Mainnet) replaced with its value; version pragma pinned | 0 | identical |
| bd4f073ff4_BondService.sol | access_control | 0.5.11 | access_control | imports flattened onto one import line; x.sub(y) written as SafeMath.sub(x, y) | 0 | changed in BondService |
| c5e1d53596_StakingProxyUniV3.sol | reentrancy | 0.8.10 | no | imports flattened onto one import line | 0 | no rewrite |
| c87f8542c9_StakingRewardsV3-1.sol | reentrancy | 0.8.8 --optimize | no | version pragma pinned | 0 | no rewrite |
| c9e66549ba_Escrow.sol | arithmetic | 0.6.4 | arithmetic | imports flattened onto one import line; build-time macros expanded: $$(ErrorCode(X)) to "X" and $$(keccak256(..)) to keccak256(..); version pragma pinned | 0 | no rewrite |
| d34a497b69_LeverageService.sol | access_control | 0.5.11 | access_control | imports flattened onto one import line; x.sub(y) written as SafeMath.sub(x, y) | 0 | changed in LeverageService |
| d6737dbe88_Sliced.sol | time_manipulation | 0.8.12 | time_manipulation | imports flattened onto one import line | 0 | no rewrite |
| dd286b9ca5_IdleLiquidityModule.sol | arithmetic | 0.7.6 --optimize | arithmetic | imports flattened onto one import line | 0 | no rewrite |
| e2b33de7db_Revealable.sol | denial_of_service | 0.8.13 | no | imports flattened onto one import line | 0 | no rewrite |
| e4382c5c57_VaultManager.sol | unchecked_low_level_calls | 0.8.12 | unchecked_low_level_calls | imports flattened onto one import line; custom errors replaced with revert strings (46 reverts); error arguments are lost; bytes.concat or string.concat written as abi.encodePacked | 0 | changed in VaultManager |
| fab7eeb3d8_StrategyCommonChefLP.sol | front_running | 0.8.12 | no | imports flattened onto one import line | 0 | no rewrite |
| ff4012a53d_GenesisGroup.sol | arithmetic | 0.6.2 | arithmetic | imports flattened onto one import line; x.sub(y) written as SafeMath.sub(x, y); version pragma pinned | 0 | changed in GenesisGroup |

### Notes on the rewrites

- **Custom errors to revert strings.** The condition and the revert stay the same. The error arguments and selector are lost, so bytecode can change. Call graphs and control-flow graphs have the same size and the same edges.
- **`x.sub(y)` to `SafeMath.sub(x, y)`.** Same operation. Slither loses the call in the original form and records it in the new one, so one correct edge appears. In `LeverageService.sol` and `Quotation.sol`, other calls from the same function also appear.
- **`ZkAssetBase.sol` and `DydxFlashLoanAbstraction.sol`.** No Slither version tested reads the originals, so graphs could not be compared. Their bytecode is identical.
- **`Escrow.sol` and `EscrowStorage.sol`.** Notional expands the macros with its own preprocessor. Error codes appear here as names instead of numbers.
- **SmartBugs Wild files.** The originals use syntax that only solc 0.4.10 and older accept. The two files are pinned to 0.4.12 and 0.4.13, so bytecode differs.

## Evidence for each accepted annotation

| File | Evidence |
|---|---|
| 0x5a8b20e070e82b4e3fb97ecbd71b587a74f2ecc1.sol | No annotation: SmartBugs Wild contract that no SmartBugs tool flags. |
| 0x8a69a63fca907939e5c7d92a260d8875c8700383.sol | No annotation: SmartBugs Wild contract that no SmartBugs tool flags. |
| 10808c5f1d_DeltaNeutralVault.sol | Report 2.3.3 (acknowledged): deposit() and withdraw() depend on transaction order. |
| 1f1c014355_CToken.sol | Report 5.6 (acknowledged): _setComptroller has no reentrancy guard. |
| 1fd5af6f9a_ElementBridge.sol | Report minor issue 1: convert does not check the amount returned by the Balancer swap. No check in this snapshot. |
| 247f69aa75_EscrowStorage.sol | Report L09: maxCurrencyId has no upper bound and sizes iterated arrays. The label is on its declaration. |
| 2b73b67bf1_BankingNode.sol | Report PVE-007 (zero minimum output in collectFees) and the reentrancy finding for unstake (state updated after the transfer). |
| 30e8422952_RequesterAuthorizerWhitelisterWithToken.sol | Report: a blocking transaction sent through setRequesterBlockStatus can be front-run. |
| 38821ec003_ZkAssetBase.sol | Report TOB-AZT-013: confidentialApprove signatures can be replayed. |
| 3a8f2757da_PaidTournaments.sol | Report low finding 3 (acknowledged): external calls inside the playTournamentRound loop. |
| 3c6f0fa7a9_ExchangeService.sol | Report 3.2 (read by OCR): tx.origin is used as instrument owner. Labelled line passes tx.origin. |
| 42618e1e6d_xTRIBE.sol | Report 6.1: emitVotingBalances can be called by anyone. The SWC code (105, ether withdrawal) does not describe this, but the access_control category does. |
| 58e20ce29c_Consideration.sol | Report: overflow in the fraction and amount code makes fulfillAdvancedOrder revert. The labelled function is the entry point, not the arithmetic itself. |
| 636d7d9e56_Comptroller.sol | Report 5.1 (acknowledged): re-entry defeats the check made by liquidateBorrowAllowed. |
| 85f02569d2_ConsiderationPure.sol | Report TOB-OSC-5: unbounded return-data copy exhausts gas. Exact function. |
| 994226a162_Quotation.sol | Report 5.4.1: freeUpHeldCovers sends ether with transfer (fixed 2300 gas). |
| 9fcf54b0f3_DydxFlashLoanAbstraction.sol | Report 6.2: external calls in an unbounded loop in _requestFlashLoan. |
| bd4f073ff4_BondService.sol | Report 3.2 (read by OCR): tx.origin is used as instrument owner. Labelled lines pass tx.origin. |
| c5e1d53596_StakingProxyUniV3.sol | Report: transfer hooks can re-enter lockAdditional before userLiq is recomputed. |
| c87f8542c9_StakingRewardsV3-1.sol | Report comment (line 208): add nonReentrant to deposit. Still absent. Recommendation-level finding. |
| c9e66549ba_Escrow.sol | Report L07 names line 207 of Escrow.sol: unprotected ++. Same statement. |
| d34a497b69_LeverageService.sol | Report 3.2 (read by OCR): tx.origin is used as instrument owner. Labelled line passes tx.origin. |
| d6737dbe88_Sliced.sol | Report A.5: sendTokens decides on block.timestamp. |
| dd286b9ca5_IdleLiquidityModule.sol | Report M.8 quotes this exact line as an overflow and underflow risk. |
| e2b33de7db_Revealable.sol | Report 5.2: the getShuffledId loop grows with maxSupply. The loop is unchanged in this snapshot. |
| e4382c5c57_VaultManager.sol | Report 5.2 (acknowledged): liquidate() ignores the return value of _repayDebt. |
| fab7eeb3d8_StrategyCommonChefLP.sol | Report 5.3: swaps in addLiquidity accept a zero minimum output. Still zero in this snapshot. |
| ff4012a53d_GenesisGroup.sol | Report 3.6 quotes this exact line as unprotected arithmetic. |

## Rejected files

### Label contradicts the code or the audit report

| File | Labels (lines) | Reason |
|---|---|---|
| 1c3dc725b3_WorthTokenSale.sol | access_control (4) | withdrawTokens is labelled as unprotected but has onlyOwner. The audit finding is that the owner can take unclaimed tokens. |
| 2f524e9bd0_FidoMeta.sol | arithmetic (2), denial_of_service (8) | The arithmetic label is on the timePassed subtraction, which a preceding require protects. The reported underflow is in later statements. |
| 32951d907f_FidoMeta.sol | arithmetic (2), denial_of_service (8) | Same as the other FidoMeta file. |
| 4990dd0fb0_VEReward.sol | denial_of_service (21) | getBlockByTime is an out-of-bounds finding, not a failed call. The claimRewardMany finding is about unchecked array lengths, not gas. |
| 574574660d_ve.sol | access_control (3), reentrancy (5), unchecked_low_level_calls (21) | ownerOf is labelled "delegatecall to untrusted callee". The function has no call; the audit asks for a zero-address check. The other two labels are plausible. |
| 76be185760_MixinStakingPool.sol | access_control (232) | Every line of the file is labelled. |
| 9c2d165fef_PriceHelper.sol | time_manipulation (4) | The audit finding is an unverified oracle timestamp (stale price). No block value is used, so time_manipulation does not describe it. |
| 9e56caf246_AccessToken.sol | arithmetic (191) | Every line of the file is labelled. |
| ab53634f1c_GNTAllocation.sol | arithmetic (46), time_manipulation (1) | Every line of the file is labelled. |
| c733c7be99_HackerGold.sol | arithmetic (76) | Every line of the file is labelled. |
| dfc6fc9bf1_HyksosBase.sol | denial_of_service (3) | The labelled function has no loop; the loop is in its callee. The audit finding is a gas-cost recommendation marked fixed. |
| e69bd9b563_PrimitiveEngine.sol | access_control (11), front_running (118) | withdraw is labelled "delegatecall to untrusted callee". There is no delegatecall; the audit finding is missing recipient validation. The front-running labels are plausible. |
| f053323903_Crowdsale.sol | arithmetic (167), time_manipulation (4) | Every line of the file is labelled. |
| f6046aa56b_GenesisGroup.sol | access_control (11), denial_of_service (6) | redeem is labelled "unprotected SELFDESTRUCT" but has none. The purchase label could not be matched to one audit finding. |

### Snapshot already contains the fix

| File | Labels (lines) | Reason |
|---|---|---|
| 1ec58c177b_claimToken.sol | access_control (23) | burn is already limited to the caller and mint to maxCap. Neither moves ether. |
| 40d3dcb8d2_HyksosCyberkongz.sol | unchecked_low_level_calls (18) | All three labelled functions already check the return value with require. The labels describe the version before the fix. |
| 4e346bb6a1_DYTokenERC20.sol | front_running (24) | The snapshot already contains the first-deposit minimum that is absent from the audited listing. |
| 4faf5e643b_Vesting.sol | arithmetic (7), denial_of_service (48) | The snapshot already contains the overflow fix (MAX_LOCK_AMOUNT = (2**256 - 1) / 99), so the arithmetic label is obsolete. |
| 6cb39bf4b6_TransactionManager.sol | reentrancy (15) | removeLiquidity already has nonReentrant. The audit finding was its absence. |
| 7b25e819d1_MainWorkflow.sol | reentrancy (1) | The functions that pay out through _transferOut already have nonReentrant. |
| db5eac17be_Staking.sol | reentrancy (1) | depositStable already uses transferFrom and updates rewardDebt, the fixes the audit asked for. The audit does not list it as reentrant. |

### Contract could not be restored faithfully

| File | Labels (lines) | Reason |
|---|---|---|
| 000454ce74_Staking.sol | time_manipulation (3) | A project interface is missing and had to be written by hand. |
| 45647c067e_bbi.sol | access_control (3), arithmetic (1) | Parent files are missing and were replaced with a public library. The arithmetic label is also on a SafeMath call. |
| 4609cafa53_main.sol | unchecked_low_level_calls (2) | Project interfaces are missing and were replaced. One label is on a call the audit does not mention. |
| 62d4b8d977_PMintBurn.sol | reentrancy (13) | All project imports are missing. Every interface and library had to be written by hand. |
| 70d77802f3_CryptoHeroesUniverse.sol | reentrancy (21) | The audited code does not compile at its own commit. A state variable and an interface had to be added. |
| 841a0fd87e_EntryPoint.sol | arithmetic (105) | Slither 0.8.0 cannot read block.basefee, and the repair found is a placeholder with a different meaning. |
| c91becacd4_Fundum.sol | time_manipulation (3) | All six project imports are missing. Public libraries and a hand-written interface were substituted. |

### Repair changes the call graph

| File | Labels (lines) | Reason |
|---|---|---|
| 26c4903dfc_UniswapFeature.sol | reentrancy (4) | The repair removes 6 of 11 internal call edges. The reentrancy label is also on a staticcall. |

## Before adding these files to a dataset

- **Splits.** Files from one audited project must stay in one split group. Four accepted files share a project with existing B2R files: `IdleLiquidityModule.sol`, `RequesterAuthorizerWhitelisterWithToken.sol`, `ZkAssetBase.sol` and the accepted `GenesisGroup.sol`. The manifest gives their groups. These accepted files also share projects with each other:
  - Chainsecurity-Compound  cToken unredacted: `1f1c014355_CToken.sol`, `636d7d9e56_Comptroller.sol`
  - Coinfabrik-Timvi Smart Contract Audit: `bd4f073ff4_BondService.sol`, `3c6f0fa7a9_ExchangeService.sol`, `d34a497b69_LeverageService.sol`
  - Trail_of_Bits-SeaportProtocol: `58e20ce29c_Consideration.sol`, `85f02569d2_ConsiderationPure.sol`
  - openzeppelin-Notional: `c9e66549ba_Escrow.sol`, `247f69aa75_EscrowStorage.sol`
- **Balance.** The 26 positives need matching DAppSCAN negatives. A file labelled in one category is not proven clean in the others.
- **Existing DAppSCAN labels.** The annotation check covered only these 57 files. At least 21 of the 55 annotated files failed it on label grounds, so the DAppSCAN files already in B2R may have similar errors.

## Limits

- One reviewer read the labels. Rejections are conservative, and some rejected files have other labels that look correct.
- The "clean" status of the two SmartBugs Wild files rests on tool output, as for the other Wild files in Dataset B.
- Slither 0.8.0 can give slightly different call graphs between runs. Two consecutive builds of each accepted file had equal node counts.
