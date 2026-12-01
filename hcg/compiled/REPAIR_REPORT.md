# Dataset B: repair report for the files left out before

100 files were left out of the compiled view before this pass: 61 did not compile and 39 compiled but Slither 0.8.0 (upstream's generators) could not build them.

Of the 61 that did not compile: **42 fixed**, 5 now compile but Slither 0.8.0 cannot build them, 14 left as they are (reasons below). Of the Slither-limited ones, 1 is now built; the other 38 compile and need a newer Slither, not a change to the file.

Whole view: as-is 631, pragma 107, imports 382, pragma-outside 10, imports-relaxed 3, unbuildable 43, unfixed 14.

Every fixed file keeps every line at its original number; only the version-pragma line and import directives change, imported code sits on one unlabelled import line, and renames (where two flattened packages declare the same name, or a file imports `{A as B}`) are made in the imported files only. Rules: `hcg/compiled/README.md`.

## Summary

| File | Outcome | Compiler | How |
|---|---|---|---|
| 0x5a8b20e070e82b4e3fb97ecbd71b587a74f2ecc1.sol | compiles; Slither 0.8.0 cannot build | 0.4.25 | unbuildable |
| 0x8a69a63fca907939e5c7d92a260d8875c8700383.sol | compiles; Slither 0.8.0 cannot build | 0.4.25 | unbuildable |
| dappscan_000454ce74_Staking.sol | left as is | 0.8.11 | unfixed |
| dappscan_013d2d0301_CryptoBatz.sol | fixed | 0.8.8 | imports |
| dappscan_10808c5f1d_DeltaNeutralVault.sol | compiles; Slither 0.8.0 cannot build | 0.8.10 | unbuildable |
| dappscan_17a565e061_woonklyPOS.sol | fixed | 0.6.6 | imports, GitHub |
| dappscan_1aaa098e13_StrategyUSDT.sol | fixed | 0.6.12 | imports, GitHub |
| dappscan_1c1f1bdbcf_Swap.sol | fixed | 0.5.12 | imports, GitHub |
| dappscan_1c3dc725b3_WorthTokenSale.sol | compiles; Slither 0.8.0 cannot build | 0.8.10 | unbuildable |
| dappscan_1d688779f4_Voting.sol | fixed | 0.4.19 | imports, GitHub |
| dappscan_1ec58c177b_claimToken.sol | compiles; Slither 0.8.0 cannot build | 0.8.10 | unbuildable |
| dappscan_1ef19ab11b_ERC20.sol | fixed | 0.8.0 | imports, hand-chosen source |
| dappscan_1f1c014355_CToken.sol | compiles; Slither 0.8.0 cannot build | 0.8.10 | unbuildable |
| dappscan_1fd5af6f9a_ElementBridge.sol | compiles; Slither 0.8.0 cannot build | 0.8.7 | unbuildable |
| dappscan_247f69aa75_EscrowStorage.sol | left as is | 0.6.0 | unfixed |
| dappscan_26c4903dfc_UniswapFeature.sol | compiles; Slither 0.8.0 cannot build | 0.6.9 | unbuildable |
| dappscan_2b73b67bf1_BankingNode.sol | compiles; Slither 0.8.0 cannot build | 0.8.8 | unbuildable |
| dappscan_2f524e9bd0_FidoMeta.sol | compiles; Slither 0.8.0 cannot build | 0.8.11 | unbuildable |
| dappscan_30e8422952_RequesterAuthorizerWhitelisterWithToken.sol | compiles; Slither 0.8.0 cannot build | 0.8.9 | unbuildable |
| dappscan_32951d907f_FidoMeta.sol | compiles; Slither 0.8.0 cannot build | 0.8.11 | unbuildable |
| dappscan_38821ec003_ZkAssetBase.sol | compiles; Slither 0.8.0 cannot build | 0.5.5 | unbuildable |
| dappscan_3a8f2757da_PaidTournaments.sol | compiles; Slither 0.8.0 cannot build | 0.8.10 | unbuildable |
| dappscan_3c6f0fa7a9_ExchangeService.sol | compiles; Slither 0.8.0 cannot build | 0.5.15 | unbuildable |
| dappscan_3e53e94b6b_Synthetix.sol | fixed | 0.4.25 | imports, hand-chosen source, GitHub |
| dappscan_40d3dcb8d2_HyksosCyberkongz.sol | compiles; Slither 0.8.0 cannot build | 0.8.10 | unbuildable |
| dappscan_420b64816f_Registry.sol | fixed | 0.4.16 | imports, GitHub |
| dappscan_42618e1e6d_xTRIBE.sol | compiles; Slither 0.8.0 cannot build | 0.8.0 | unbuildable |
| dappscan_44d2e81fb7_GenericLenderBase.sol | fixed | 0.6.12 | imports, GitHub |
| dappscan_45647c067e_bbi.sol | left as is | 0.4.19 | unfixed |
| dappscan_4609cafa53_main.sol | left as is | 0.8.0 | unfixed |
| dappscan_47261540ed_Crowdfund.sol | fixed | 0.4.24 | imports, GitHub |
| dappscan_4990dd0fb0_VEReward.sol | compiles; Slither 0.8.0 cannot build | 0.8.11 | unbuildable |
| dappscan_4a3f50bfb8_RobotLiabilityLib.sol | fixed | 0.4.24 | imports, GitHub |
| dappscan_4e346bb6a1_DYTokenERC20.sol | compiles; Slither 0.8.0 cannot build | 0.8.9 | unbuildable |
| dappscan_4faf5e643b_Vesting.sol | compiles; Slither 0.8.0 cannot build | 0.8.10 | unbuildable |
| dappscan_574574660d_ve.sol | compiles; Slither 0.8.0 cannot build | 0.8.11 | unbuildable |
| dappscan_58e20ce29c_Consideration.sol | compiles; Slither 0.8.0 cannot build | 0.8.13 | unbuildable |
| dappscan_597f616196_MarginCalculator.sol | fixed | 0.6.10 | imports, rename |
| dappscan_5ab05cd0d2_RCTreasury.sol | fixed | 0.5.14 | imports-relaxed |
| dappscan_62d4b8d977_PMintBurn.sol | left as is | 0.4.21 | unfixed |
| dappscan_636d7d9e56_Comptroller.sol | compiles; Slither 0.8.0 cannot build | 0.8.10 | unbuildable |
| dappscan_6781d60eb5_Endpoint.sol | fixed | 0.7.6 | imports, hand-chosen source, GitHub |
| dappscan_69afc046b3_FeePool.sol | fixed | 0.4.25 | imports, hand-chosen source, GitHub |
| dappscan_69bb3430da_Wrapper.sol | fixed | 0.5.12 | imports, GitHub |
| dappscan_6a8262d794_PaymentStartStandardExit.sol | fixed | 0.5.11 | imports |
| dappscan_6cb39bf4b6_TransactionManager.sol | compiles; Slither 0.8.0 cannot build | 0.8.8 | unbuildable |
| dappscan_6ccb12a822_Livepeer.sol | fixed | 0.8.4 | imports, rename |
| dappscan_70d77802f3_CryptoHeroesUniverse.sol | left as is | 0.6.12 | unfixed |
| dappscan_76be185760_MixinStakingPool.sol | left as is | 0.5.9 | unfixed |
| dappscan_7b25e819d1_MainWorkflow.sol | compiles; Slither 0.8.0 cannot build | 0.8.10 | unbuildable |
| dappscan_7c0ba2ea54_USR.sol | fixed | 0.5.12 | imports |
| dappscan_81ba6b48fa_Ladle.sol | fixed | 0.8.6 | imports |
| dappscan_81f17df1e6_LendingPoolCollateralManager.sol | fixed | 0.6.8 | imports, rename |
| dappscan_841a0fd87e_EntryPoint.sol | compiles; Slither 0.8.0 cannot build | 0.8.7 | unbuildable |
| dappscan_85f02569d2_ConsiderationPure.sol | compiles; Slither 0.8.0 cannot build | 0.8.13 | unbuildable |
| dappscan_8a5f00c428_WMasterChef.sol | fixed | 0.6.12 | imports, GitHub |
| dappscan_9882913aaf_strategy-curve-scrv-v4_1.sol | fixed | 0.6.7 | imports, hand-chosen source, GitHub |
| dappscan_994226a162_Quotation.sol | compiles; Slither 0.8.0 cannot build | 0.5.5 | unbuildable |
| dappscan_9c2d165fef_PriceHelper.sol | compiles; Slither 0.8.0 cannot build | 0.8.10 | unbuildable |
| dappscan_9e34a0e9ba_PieFactoryContract.sol | fixed | 0.7.1 | imports |
| dappscan_9e56caf246_AccessToken.sol | left as is | 0.4.23 | unfixed |
| dappscan_9fcf54b0f3_DydxFlashLoanAbstraction.sol | compiles; Slither 0.8.0 cannot build | 0.7.0 | unbuildable |
| dappscan_ab53634f1c_GNTAllocation.sol | left as is | 0.4.25 | unfixed |
| dappscan_bb89d4268c_masterchef.sol | fixed | 0.8.7 | imports-relaxed |
| dappscan_bcf4530562_IexecAccessorsABILegacyDelegate.sol | fixed | 0.6.2 | imports |
| dappscan_bd4f073ff4_BondService.sol | compiles; Slither 0.8.0 cannot build | 0.5.15 | unbuildable |
| dappscan_c5e1d53596_StakingProxyUniV3.sol | compiles; Slither 0.8.0 cannot build | 0.8.10 | unbuildable |
| dappscan_c733c7be99_HackerGold.sol | left as is | 0.4.25 | unfixed |
| dappscan_c87f8542c9_StakingRewardsV3-1.sol | compiles; Slither 0.8.0 cannot build | 0.8.6 | unbuildable |
| dappscan_c91becacd4_Fundum.sol | left as is | 0.8.4 | unfixed |
| dappscan_c9e66549ba_Escrow.sol | left as is | 0.6.0 | unfixed |
| dappscan_cfc5bcaf65_LighthouseLib.sol | fixed | 0.4.24 | imports, GitHub |
| dappscan_d1b1c288c1_StrategyDAI.sol | fixed | 0.6.12 | imports, GitHub |
| dappscan_d34a497b69_LeverageService.sol | compiles; Slither 0.8.0 cannot build | 0.5.15 | unbuildable |
| dappscan_d3a7a6dc6d_Liquidator.sol | fixed | 0.8.7 | imports, GitHub |
| dappscan_d46dca87cb_Relayer.sol | fixed | 0.7.6 | imports, hand-chosen source, GitHub |
| dappscan_d6737dbe88_Sliced.sol | compiles; Slither 0.8.0 cannot build | 0.8.12 | unbuildable |
| dappscan_da36c30c7e_Matic.sol | fixed | 0.8.4 | imports, rename |
| dappscan_db039449a9_Strategy.sol | fixed | 0.6.12 | imports, GitHub |
| dappscan_db5eac17be_Staking.sol | compiles; Slither 0.8.0 cannot build | 0.8.11 | unbuildable |
| dappscan_dc2d7341a8_LenderPool.sol | fixed | 0.8.9 | imports-relaxed |
| dappscan_dd266df1a5_RGEToken.sol | fixed | 0.4.18 | imports, GitHub |
| dappscan_dd286b9ca5_IdleLiquidityModule.sol | left as is | 0.7.6 | unfixed |
| dappscan_df6b0f91e0_Graph.sol | fixed | 0.8.4 | imports, rename |
| dappscan_dfc6fc9bf1_HyksosBase.sol | compiles; Slither 0.8.0 cannot build | 0.8.10 | unbuildable |
| dappscan_e1f5ef4584_Parameterizer.sol | fixed | 0.4.16 | imports, GitHub |
| dappscan_e269d9a0cf_Issuer.sol | fixed | 0.5.16 | imports, hand-chosen source, GitHub |
| dappscan_e2b33de7db_Revealable.sol | compiles; Slither 0.8.0 cannot build | 0.8.13 | unbuildable |
| dappscan_e4382c5c57_VaultManager.sol | compiles; Slither 0.8.0 cannot build | 0.8.12 | unbuildable |
| dappscan_e586ebc960_BasePool.sol | fixed | 0.5.12 | imports, GitHub |
| dappscan_e610504588_ExchangeIssuance.sol | fixed | 0.6.10 | imports, GitHub |
| dappscan_e69bd9b563_PrimitiveEngine.sol | compiles; Slither 0.8.0 cannot build | 0.8.10 | unbuildable |
| dappscan_ed6def1260_StrategyUSDC.sol | fixed | 0.6.12 | imports, GitHub |
| dappscan_f053323903_Crowdsale.sol | left as is | 0.4.25 | unfixed |
| dappscan_f4b782a693_WStakingRewards.sol | fixed | 0.6.12 | imports, GitHub |
| dappscan_f6046aa56b_GenesisGroup.sol | compiles; Slither 0.8.0 cannot build | 0.6.6 | unbuildable |
| dappscan_fab7eeb3d8_StrategyCommonChefLP.sol | compiles; Slither 0.8.0 cannot build | 0.8.12 | unbuildable |
| dappscan_fc6ed2679b_PLCRVoting.sol | fixed | 0.4.25 | imports, GitHub |
| dappscan_fe020cea88_LendingPool.sol | fixed | 0.6.8 | imports, rename |
| dappscan_ff4012a53d_GenesisGroup.sol | compiles; Slither 0.8.0 cannot build | 0.6.6 | unbuildable |

## Fixed (43)

### dappscan_013d2d0301_CryptoBatz.sol

- Source: DAppSCAN, buggy in time_manipulation; `QuillAudits-CryptoBatz Smart Contract/crypto-batz-contracts-07ee07dd442c34622798f1ee5b73ef8ff59cef48/contracts/cleaned_CryptoBatz.sol`
- Before: unfixed — 2 | ... dSignatureV } function _throwError(RecoverError error) private pure { if (error == Recov ...
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.8.8; graph built: 1364 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (35347 characters, one line)
  - lines 3, 4, 5, 6, 7, 8: import directives emptied
- Imported files (19): npm `@openzeppelin/contracts@4.7.3`: 16 files; DAppSCAN `QuillAudits-CryptoBatz Smart Contract/crypto-batz-contracts-07ee07dd442c34622798f1ee5b73ef8ff59cef48`: 3 files
- Labels: 18 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_17a565e061_woonklyPOS.sol

- Source: DAppSCAN, buggy in denial_of_service, reentrancy; `Coinfabrik-Woonkly Security Audit (DEX STAKE)/STAKESmartContractPreRelease-main/cleaned_woonklyPOS.sol`
- Before: unfixed — unresolved: URL import https://github.com/Woonkly/OpenZeppelinBaseContracts/contracts/math/SafeMath.sol unavailable
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.6.6; graph built: 1622 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (20083 characters, one line)
  - lines 3, 4, 5, 6, 7, 8, 9, 10: import directives emptied
- Imported files (13): GitHub `Woonkly/OpenZeppelinBaseContracts@fbd2dc832e94`: 6 files; GitHub `Woonkly/MartinHSolUtils@506d01d4078c`: 2 files; GitHub `Woonkly/STAKESmartContractPreRelease@99f5cc493946`: 5 files
- Labels: 33 labelled lines, all at their original numbers; no edit on a labelled line
- Note: some imports name a GitHub repository but no version; they were taken from its default branch when fetched (commit recorded in the overlay), which may be newer than the audited code

### dappscan_1aaa098e13_StrategyUSDT.sol

- Source: DAppSCAN, buggy in unchecked_low_level_calls; `QuillAudits-Yearn Finance-Stablecoins 3pool/stablecoins-3pool-adeb776933c6cb3b8306239cc3357d4c6239a88d/contracts/cleaned_StrategyUSDT.sol`
- Before: unfixed — unresolved: package import @yearnvaults/contracts/BaseStrategy.sol: no project file, no npm release admitting 0.6.12
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.6.12; graph built: 602 CFG nodes
- Changes to the file:
  - line 3: import directive replaced by the imported code (12802 characters, one line)
  - lines 4, 5, 6, 7, 8, 9, 10, 11, 12: import directives emptied
- Imported files (7): GitHub `OpenZeppelin/openzeppelin-contracts@v3.1.0`: 4 files; GitHub `iearn-finance/yearn-vaults@v0.2.2`: 1 file; DAppSCAN `QuillAudits-Yearn Finance-Stablecoins 3pool/stablecoins-3pool-adeb776933c6cb3b8306239cc3357d4c6239a88d`: 2 files
- Labels: 1 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_1c1f1bdbcf_Swap.sol

- Source: DAppSCAN, buggy in denial_of_service; `PeckShield-AirSwap/airswap-protocols-b87d292aaf6e28ede564b7ea28ece39219994607/source/swap/contracts/cleaned_Swap.sol`
- Before: unfixed — dappscan_1c1f1bdbcf_Swap.sol:96:10: Error: Undeclared identifier. Did you mean "invalidate"?
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.5.12; graph built: 166 CFG nodes
- Changes to the file:
  - line 3: import directive replaced by the imported code (5753 characters, one line)
  - lines 4, 5, 6: import directives emptied
- Imported files (6): GitHub `airswap/airswap-protocols@b87d292aaf6e`: 3 files; npm `openzeppelin-solidity@2.3.0`: 3 files
- Labels: 10 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_1d688779f4_Voting.sol

- Source: DAppSCAN, buggy in denial_of_service; `New_Alchemy_Security_Audit-ICOVO Smart Contract Audit/DAICOVO-417b33a6159a21df73221dbdc942cbd73a9c2b06/cleaned_Voting.sol`
- Before: unfixed — unresolved: Voting declared by the target and github:icovo/DAICOVO@417b33a6159a21df73221dbdc942cbd73a9c2b06/contracts/DAICOVO/Voting.sol
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.4.19; graph built: 290 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (5035 characters, one line)
  - lines 3, 4: import directives emptied
- Imported files (4): GitHub `icovo/DAICOVO@417b33a6159a`: 4 files
- Labels: 24 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_1ef19ab11b_ERC20.sol

- Source: DAppSCAN, buggy in unchecked_low_level_calls; `QuillAudits-Dare Smart Contract/code/cleaned_ERC20.sol`
- Before: unfixed — unresolved: relative import ./IERC20.sol not in project QuillAudits-Dare Smart Contract
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.8.0; graph built: 119 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (1043 characters, one line)
  - lines 3, 4: import directives emptied
- Imported files (3): npm `@openzeppelin/contracts@4.1.0`: 3 files
- Hand-chosen source: the file is OpenZeppelin's token/ERC20/ERC20.sol of release 4.1.0, identical to it; its imports (IERC20, IERC20Metadata, Context) are taken from that release
- Labels: 1 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_3e53e94b6b_Synthetix.sol

- Source: DAppSCAN, buggy in front_running; `Iosiro-Synthetix Phase 2 Smart Contract Audit/synthetix-fdd4782ebebd7b4892c8a68000f76708d5d1aa7b/cleaned_Synthetix.sol`
- Before: unfixed — unresolved: relative import ./ExternStateToken.sol not in project Iosiro-Synthetix Phase 2 Smart Contract Audit
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.4.25; graph built: 1859 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (36207 characters, one line)
  - lines 3, 4, 5, 6, 7, 8, 9, 10: import directives emptied
- Imported files (19): npm `openzeppelin-solidity@2.1.0`: 1 file; GitHub `ethereum-optimism/synthetix-optimism@fdd4782ebebd`: 18 files
- Hand-chosen source: the audited commit, fetched from ethereum-optimism/synthetix-optimism (a fork network member: Synthetixio/synthetix is no longer public, so GitHub's commit search cannot find it); the snapshot holds only the audited files
- Labels: 7 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_420b64816f_Registry.sol

- Source: DAppSCAN, buggy in arithmetic; `consensys-TCR/tcr-b206561249ed1779f10aa4ba390ffee676148134/contracts/cleaned_Registry.sol`
- Before: unfixed — unresolved: package import tokens/eip20/EIP20.sol: no project file, no npm release admitting 0.4.26
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.4.16; graph built: 501 CFG nodes
- Changes to the file:
  - line 1: `pragma solidity ^0.4.11;` → `pragma solidity 0.4.16;`
  - line 2: import directive replaced by the imported code (16641 characters, one line)
  - lines 3, 4: import directives emptied
- Imported files (6): GitHub `ConsenSys/Tokens@v1.0.0`: 2 files; GitHub `skmgoldin/sol-dll@d007a74c0e11`: 1 file; GitHub `skmgoldin/sol-attrstore@4ed2f7120fad`: 1 file; DAppSCAN `consensys-TCR/tcr-b206561249ed1779f10aa4ba390ffee676148134`: 2 files
- Labels: 1 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_44d2e81fb7_GenericLenderBase.sol

- Source: DAppSCAN, buggy in unchecked_low_level_calls; `QuillAudits-Yearn Finance-Generic Lender/yearnV2-generic-lender-strat-979ef2f0e5da39ca59a5907c37ba2064fcd6be82/contracts/GenericLender/cleaned_GenericLenderBase.sol`
- Before: unfixed — unresolved: package import @yearnvaults/contracts/BaseStrategy.sol: no project file, no npm release admitting 0.6.12
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.6.12; graph built: 303 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (9958 characters, one line)
  - lines 3, 4, 5: import directives emptied
- Imported files (4): GitHub `OpenZeppelin/openzeppelin-contracts@v3.1.0`: 2 files; GitHub `iearn-finance/yearn-vaults@v0.3.0`: 1 file; DAppSCAN `QuillAudits-Yearn Finance-Generic Lender/yearnV2-generic-lender-strat-979ef2f0e5da39ca59a5907c37ba2064fcd6be82`: 1 file
- Labels: 1 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_47261540ed_Crowdfund.sol

- Source: DAppSCAN, buggy in time_manipulation; `Iosiro-Etherparty Smart Contract Audit/eth-smart-contracts-39ab46c841f2e8e5beff4508a3f05362bd583049/cleaned_Crowdfund.sol`
- Before: unfixed — unresolved: relative import ./library/SafeMath.sol not in project Iosiro-Etherparty Smart Contract Audit
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.4.24; graph built: 482 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (7623 characters, one line)
  - lines 3, 4, 5: import directives emptied
- Imported files (10): GitHub `etherparty/eth-smart-contracts@39ab46c841f2`: 10 files
- Labels: 6 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_4a3f50bfb8_RobotLiabilityLib.sol

- Source: DAppSCAN, buggy in reentrancy; `PepperSec-Aira-Robonomic/robonomics_contracts-cc35a91de187072214d215262d8371f0159c2498/contracts/robonomics/cleaned_RobotLiabilityLib.sol`
- Before: unfixed — unresolved: package import ens/contracts/ENS.sol: no project file, no npm release admitting 0.4.26
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.4.24; graph built: 909 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (21343 characters, one line)
  - lines 3, 4: import directives emptied
- Imported files (23): npm `openzeppelin-solidity@1.9.0`: 10 files; DAppSCAN `PepperSec-Aira-Robonomic/robonomics_contracts-cc35a91de187072214d215262d8371f0159c2498`: 10 files; GitHub `ensdomains/ens@273797bc0aab`: 3 files
- Labels: 1 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_597f616196_MarginCalculator.sol

- Source: DAppSCAN, buggy in arithmetic; `Trail_of_Bits-Opyn-Gamma-Protocol/GammaProtocol-9a75da2ad8beefdaa4caa97d17799b50552ca450/contracts/core/cleaned_MarginCalculator.sol`
- Before: unfixed — unresolved: aliased import ../libs/FixedPointInt256.sol in the target
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.6.10; graph built: 663 CFG nodes
- Changes to the file:
  - renamed in every imported file (not in this file): `FixedPointInt256` → `FPI`
  - line 3: import directive replaced by the imported code (13380 characters, one line)
  - lines 4, 5, 6, 7, 8, 9: import directives emptied
- Imported files (10): DAppSCAN `Trail_of_Bits-Opyn-Gamma-Protocol/GammaProtocol-9a75da2ad8beefdaa4caa97d17799b50552ca450`: 10 files
- Labels: 13 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_5ab05cd0d2_RCTreasury.sol

- Source: DAppSCAN, buggy in arithmetic; `QuillAudits-Reality Cards-Reality Cards/RealityCards-Contracts-8c0b05b25a7deef25f98532ae2f8afd4f9a84360/contracts/cleaned_RCTreasury.sol`
- Before: unfixed — dappscan_5ab05cd0d2_RCTreasury.sol:2:65891: Error: The "chainid" instruction is only available for Istanbul-compatible VMs (you are currently compiling for "...
- **Fixed** (imports flattened; an imported file's own pragma not enforced), compiler 0.5.14; graph built: 1600 CFG nodes
- Changes to the file:
  - line 1: `pragma solidity 0.5.13;` → `pragma solidity 0.5.14;`
  - line 2: import directive replaced by the imported code (68187 characters, one line)
  - lines 3, 4: import directives emptied
- Imported files (7): npm `@openzeppelin/contracts@2.5.1`: 3 files; npm `hardhat@2.30.0`: 1 file; npm `@openzeppelin/upgrades@2.8.0`: 1 file; DAppSCAN `QuillAudits-Reality Cards-Reality Cards/RealityCards-Contracts-8c0b05b25a7deef25f98532ae2f8afd4f9a84360`: 2 files
- Labels: 1 labelled lines, all at their original numbers; no edit on a labelled line
- Note: the compiler is outside what a pragma states (an imported file's), so an evaluation can leave this file out

### dappscan_6781d60eb5_Endpoint.sol

- Source: DAppSCAN, buggy in arithmetic; `Ackee_Blockchain-Layer_Zero/LayerZero-a5b266aa54714035314cbe5e451b2ec0db81b552/contracts/cleaned_Endpoint.sol`
- Before: unfixed — unresolved: relative import ./interfaces/ILayerZeroReceiver.sol not in project Ackee_Blockchain-Layer_Zero
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.7.6; graph built: 307 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (3876 characters, one line)
  - lines 3, 4, 5: import directives emptied
- Imported files (6): GitHub `LayerZero-Labs/LayerZero@43ab0aed0fbc`: 4 files; npm `@openzeppelin/contracts@3.4.2-solc-0.7`: 2 files
- Hand-chosen source: the snapshot lacks contracts/interfaces (gitignored at the audited commit a5b266aa); LayerZero-Labs/LayerZero commit 43ab0aed, 18 hours later ('missing dependencies for running tests'), adds them; nothing else in the target's imports changes between the two commits
- Labels: 1 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_69afc046b3_FeePool.sol

- Source: DAppSCAN, buggy in arithmetic; `Iosiro-Synthetix Phase 2 Smart Contract Audit/synthetix-fdd4782ebebd7b4892c8a68000f76708d5d1aa7b/cleaned_FeePool.sol`
- Before: unfixed — unresolved: relative import ./Owned.sol not in project Iosiro-Synthetix Phase 2 Smart Contract Audit
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.4.25; graph built: 2793 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (58352 characters, one line)
  - lines 3, 4, 5, 6, 7, 8, 9, 10, 11: import directives emptied
- Imported files (25): GitHub `ethereum-optimism/synthetix-optimism@fdd4782ebebd`: 24 files; npm `openzeppelin-solidity@2.1.0`: 1 file
- Hand-chosen source: the audited commit, fetched from ethereum-optimism/synthetix-optimism (a fork network member: Synthetixio/synthetix is no longer public, so GitHub's commit search cannot find it); the snapshot holds only the audited files
- Labels: 2 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_69bb3430da_Wrapper.sol

- Source: DAppSCAN, buggy in unchecked_low_level_calls; `PeckShield-AirSwap/airswap-protocols-b87d292aaf6e28ede564b7ea28ece39219994607/source/wrapper/contracts/cleaned_Wrapper.sol`
- Before: unfixed — dappscan_69bb3430da_Wrapper.sol:44:15: Error: Member "param" not found or not visible after argument-dependent lookup in struct Types.Party calldata.
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.5.12; graph built: 158 CFG nodes
- Changes to the file:
  - line 3: import directive replaced by the imported code (5140 characters, one line)
  - lines 4, 5: import directives emptied
- Imported files (5): GitHub `airswap/airswap-protocols@b87d292aaf6e`: 3 files; npm `openzeppelin-solidity@2.5.1`: 2 files
- Labels: 1 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_6a8262d794_PaymentStartStandardExit.sol

- Source: DAppSCAN, buggy in time_manipulation; `consensys-OmiseGo_MoreVP/plasma-contracts-e13aaf759c979cf6516c1d8de865c9e324bc2db6/plasma_framework/contracts/src/exits/payment/controllers/cleaned_PaymentStartStandardExit.sol`
- Before: unfixed — unresolved: aliased import ../models/TxFinalizationModel.sol in dappscan:DAppSCAN-source/contracts/consensys-OmiseGo_MoreVP/plasma-contracts-e13aaf759c979cf6...
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.5.11; graph built: 1059 CFG nodes
- Changes to the file:
  - line 3: import directive replaced by the imported code (30614 characters, one line)
  - lines 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18: import directives emptied
- Imported files (33): DAppSCAN `consensys-OmiseGo_MoreVP/plasma-contracts-e13aaf759c979cf6516c1d8de865c9e324bc2db6`: 30 files; npm `openzeppelin-solidity@2.3.0`: 3 files
- Labels: 1 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_6ccb12a822_Livepeer.sol

- Source: DAppSCAN, buggy in unchecked_low_level_calls; `Hacken-Tenderize/tender-core-1fd606141625171fe792045ae9233890262d2d62/contracts/tenderizer/integrations/livepeer/cleaned_Livepeer.sol`
- Before: unfixed — unresolved: package import @openzeppelin/contracts/token/ERC20/extensions/draft-IERC20Permit.sol: no project file, no npm release admitting 0.8.4
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.8.4; graph built: 2319 CFG nodes
- Changes to the file:
  - renamed in the files of `@openzeppelin/contracts-upgradeable` (not in this file): `Initializable` → `Initializable_contracts_upgradeable`
  - line 2: import directive replaced by the imported code (51186 characters, one line)
  - lines 3, 4, 5, 6, 7, 8, 9: import directives emptied
- Imported files (37): npm `@openzeppelin/contracts@4.8.3`: 5 files; DAppSCAN `Hacken-Tenderize/tender-core-1fd606141625171fe792045ae9233890262d2d62`: 15 files; npm `@openzeppelin/contracts-upgradeable@4.8.3`: 15 files; npm `@uniswap/v3-core@1.0.1`: 1 file; npm `@uniswap/v3-periphery@1.4.4`: 1 file
- Labels: 3 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_7c0ba2ea54_USR.sol

- Source: DAppSCAN, buggy in front_running; `PeckShield-USR/USR-05cfe29ac4d66b0169d7545562eb40536352fd63/contracts/cleaned_USR.sol`
- Before: unfixed — unresolved: relative import ./library/ERC20SafeTransfer not in project PeckShield-USR
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.5.12; graph built: 415 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (4218 characters, one line)
  - lines 3, 4, 5, 6: import directives emptied
- Imported files (6): DAppSCAN `PeckShield-USR/USR-05cfe29ac4d66b0169d7545562eb40536352fd63`: 6 files
- Labels: 4 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_81ba6b48fa_Ladle.sol

- Source: DAppSCAN, buggy in access_control; `Trail_of_Bits-YieldV2/vault-v2-819a713416249da92c44eb629ed26a49425a4656/contracts/cleaned_Ladle.sol`
- Before: unfixed — unresolved: package import @yield-protocol/vault-interfaces/src/IFYToken.sol: no project file, no npm release admitting 0.8.6
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.8.6; graph built: 696 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (13684 characters, one line)
  - lines 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17: import directives emptied
- Imported files (20): npm `@yield-protocol/utils-v2@2.6.8`: 11 files; npm `@yield-protocol/vault-interfaces@2.3.5`: 5 files; npm `@yield-protocol/yieldspace-interfaces@2.3.1`: 1 file; npm `dss-interfaces@0.1.1`: 1 file; DAppSCAN `Trail_of_Bits-YieldV2/vault-v2-819a713416249da92c44eb629ed26a49425a4656`: 2 files
- Labels: 16 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_81f17df1e6_LendingPoolCollateralManager.sol

- Source: DAppSCAN, buggy in access_control; `consensys-Aave_Protocol_V2/aave-protocol-v2-f756f44a8d6a328cd545335e46e7128939db88c4/contracts/lendingpool/cleaned_LendingPoolCollateralManager.sol`
- Before: unfixed — unresolved: IERC20 declared by npm:@openzeppelin/contracts@3.1.0/token/ERC20/IERC20.sol and dappscan:DAppSCAN-source/contracts/consensys-Aave_Protocol_V2/aav...
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.6.8; graph built: 1828 CFG nodes
- Changes to the file:
  - renamed in the files of `@openzeppelin/contracts` (not in this file): `Context` → `Context_contracts`, `SafeMath` → `SafeMath_contracts`
  - line 2: import directive replaced by the imported code (70270 characters, one line)
  - lines 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22: import directives emptied
- Imported files (40): npm `@openzeppelin/contracts@3.1.0`: 6 files; DAppSCAN `consensys-Aave_Protocol_V2/aave-protocol-v2-f756f44a8d6a328cd545335e46e7128939db88c4`: 34 files
- Labels: 24 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_8a5f00c428_WMasterChef.sol

- Source: DAppSCAN, buggy in unchecked_low_level_calls; `openzeppelin-Alpha_Finance_Homora_V2/alpha-homora-v2-contract-5efa332f2ecf8e9705c326cffda5305bc6f752f7/cleaned_WMasterChef.sol`
- Before: unfixed — unresolved: relative import ./IERC1155.sol not at the audited commit
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.6.12; graph built: 635 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (16360 characters, one line)
  - lines 3, 4, 5, 6, 7, 8: import directives emptied
- Imported files (15): GitHub `OpenZeppelin/openzeppelin-contracts@v3.2.0`: 12 files; GitHub `AlphaFinanceLab/alpha-homora-v2-contract@5efa332f2ecf`: 3 files
- Labels: 1 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_9882913aaf_strategy-curve-scrv-v4_1.sol

- Source: DAppSCAN, buggy in front_running; `QuillAudits-Pickle Finance-Strategy-Curve-scrv-v4_1/protocol-master/cleaned_strategy-curve-scrv-v4_1.sol`
- Before: unfixed — unresolved: relative import ../../lib/erc20.sol not in project QuillAudits-Pickle Finance-Strategy-Curve-scrv-v4_1
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.6.7; graph built: 874 CFG nodes
- Changes to the file:
  - line 1: `pragma solidity ^0.6.2;` → `pragma solidity 0.6.7;`
  - line 2: import directive replaced by the imported code (32231 characters, one line)
  - lines 3, 4, 5, 6, 7, 8, 9, 10: import directives emptied
- Imported files (11): GitHub `pickle-finance/protocol@6ac44849a456`: 11 files
- Hand-chosen source: the snapshot ('protocol-master') holds only this file and names no commit; in pickle-finance/protocol the file is identical to the target (comments and blank lines aside) at commit 6ac44849 (2020-10-23), its last change, so the imports are taken from that commit
- Labels: 25 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_9e34a0e9ba_PieFactoryContract.sol

- Source: DAppSCAN, buggy in denial_of_service; `QuillAudits-PieDAO-ExperiPie/PieVaults-facf3c246d9c43f5b1e0bad7dc2b0a9a2a2393c5/contracts/factories/cleaned_PieFactoryContract.sol`
- Before: unfixed — Error: Invalid type for argument in function call. Invalid implicit conversion from address to struct Diamond.DiamondArgs memory requested.
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.7.1; graph built: 561 CFG nodes
- Changes to the file:
  - line 3: import directive replaced by the imported code (20812 characters, one line)
  - lines 4, 5, 6: import directives emptied
- Imported files (16): npm `diamond-2@1.3.4`: 6 files; npm `@openzeppelin/contracts@3.4.1`: 6 files; DAppSCAN `QuillAudits-PieDAO-ExperiPie/PieVaults-facf3c246d9c43f5b1e0bad7dc2b0a9a2a2393c5`: 4 files
- Labels: 5 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_bb89d4268c_masterchef.sol

- Source: DAppSCAN, buggy in reentrancy; `PeckShield-KaoyaSwap/contracts-8273073f1d6914f372790399378f177573c52e37/cleaned_masterchef.sol`
- Before: unfixed — Error: Expected '{' but got '('
- **Fixed** (imports flattened; an imported file's own pragma not enforced), compiler 0.8.7; graph built: 598 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (17389 characters, one line)
  - lines 3, 4, 5: import directives emptied
- Imported files (6): DAppSCAN `PeckShield-KaoyaSwap/contracts-8273073f1d6914f372790399378f177573c52e37`: 1 file; npm `@openzeppelin/contracts@4.9.6`: 5 files
- Labels: 13 labelled lines, all at their original numbers; no edit on a labelled line
- Note: the compiler is outside what a pragma states (an imported file's), so an evaluation can leave this file out

### dappscan_bcf4530562_IexecAccessorsABILegacyDelegate.sol

- Source: DAppSCAN, buggy in denial_of_service; `consensys-iExec_PoCo/PoCo-a4dfe7891ac60489809cdd4d9c491c8f2e107a82/contracts/modules/delegates/cleaned_IexecAccessorsABILegacyDelegate.sol`
- Before: unfixed — Error: Undeclared identifier. Did you mean "IENS"?
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.6.2; graph built: 2216 CFG nodes
- Changes to the file:
  - line 1: `pragma solidity ^0.6.0;` → `pragma solidity 0.6.2;`
  - line 3: import directive replaced by the imported code (58366 characters, one line)
  - line 4: import directive emptied
- Imported files (42): npm `@iexec/interface@3.0.35-8`: 5 files; npm `@iexec/solidity@0.1.0-beta.9`: 6 files; npm `@openzeppelin/contracts@3.0.0-rc.0`: 17 files; npm `solstruct@0.2.0`: 2 files; DAppSCAN `consensys-iExec_PoCo/PoCo-a4dfe7891ac60489809cdd4d9c491c8f2e107a82`: 11 files; npm `@ensdomains/ens@0.4.4`: 1 file
- Labels: 1 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_cfc5bcaf65_LighthouseLib.sol

- Source: DAppSCAN, buggy in access_control, arithmetic, reentrancy; `PepperSec-Aira-Robonomic/robonomics_contracts-cc35a91de187072214d215262d8371f0159c2498/contracts/robonomics/cleaned_LighthouseLib.sol`
- Before: unfixed — unresolved: package import ens/contracts/ENS.sol: no project file, no npm release admitting 0.4.26
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.4.24; graph built: 916 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (20491 characters, one line)
  - lines 3, 4: import directives emptied
- Imported files (22): npm `openzeppelin-solidity@1.9.0`: 9 files; DAppSCAN `PepperSec-Aira-Robonomic/robonomics_contracts-cc35a91de187072214d215262d8371f0159c2498`: 10 files; GitHub `ensdomains/ens@273797bc0aab`: 3 files
- Labels: 3 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_d1b1c288c1_StrategyDAI.sol

- Source: DAppSCAN, buggy in unchecked_low_level_calls; `QuillAudits-Yearn Finance-Stablecoins 3pool/stablecoins-3pool-adeb776933c6cb3b8306239cc3357d4c6239a88d/contracts/cleaned_StrategyDAI.sol`
- Before: unfixed — unresolved: package import @yearnvaults/contracts/BaseStrategy.sol: no project file, no npm release admitting 0.6.12
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.6.12; graph built: 598 CFG nodes
- Changes to the file:
  - line 3: import directive replaced by the imported code (12802 characters, one line)
  - lines 4, 5, 6, 7, 8, 9, 10, 11, 12: import directives emptied
- Imported files (7): GitHub `OpenZeppelin/openzeppelin-contracts@v3.1.0`: 4 files; GitHub `iearn-finance/yearn-vaults@v0.2.2`: 1 file; DAppSCAN `QuillAudits-Yearn Finance-Stablecoins 3pool/stablecoins-3pool-adeb776933c6cb3b8306239cc3357d4c6239a88d`: 2 files
- Labels: 1 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_d3a7a6dc6d_Liquidator.sol

- Source: DAppSCAN, buggy in reentrancy; `Trail_of_Bits-MapleFinance/liquidations-35c628e5ab45fbffaab7aef43a030a98b712a94a/contracts/cleaned_Liquidator.sol`
- Before: unfixed — unresolved: relative import ../lib/erc20/src/interfaces/IERC20.sol not at the audited commit
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.8.7; graph built: 78 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (3622 characters, one line)
  - lines 3, 4: import directives emptied
- Imported files (4): GitHub `maple-labs/erc20@de7fc2cda0f8`: 1 file; GitHub `maple-labs/erc20-helper@60345255086d`: 1 file; DAppSCAN `Trail_of_Bits-MapleFinance/liquidations-35c628e5ab45fbffaab7aef43a030a98b712a94a`: 2 files
- Labels: 7 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_d46dca87cb_Relayer.sol

- Source: DAppSCAN, buggy in arithmetic; `Ackee_Blockchain-Layer_Zero/LayerZero-a5b266aa54714035314cbe5e451b2ec0db81b552/contracts/cleaned_Relayer.sol`
- Before: unfixed — unresolved: relative import ./interfaces/ILayerZeroRelayer.sol not in project Ackee_Blockchain-Layer_Zero
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.7.6; graph built: 559 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (14068 characters, one line)
  - lines 3, 4, 5, 6, 7, 8, 9, 10, 11: import directives emptied
- Imported files (14): npm `@openzeppelin/contracts@3.4.2-solc-0.7`: 7 files; npm `@openzeppelin/contracts-upgradeable@3.4.2-solc-0.7`: 4 files; npm `hardhat-deploy@0.9.29`: 1 file; GitHub `LayerZero-Labs/LayerZero@43ab0aed0fbc`: 2 files
- Hand-chosen source: the snapshot lacks contracts/interfaces (gitignored at the audited commit a5b266aa); LayerZero-Labs/LayerZero commit 43ab0aed, 18 hours later ('missing dependencies for running tests'), adds them; nothing else in the target's imports changes between the two commits
- Labels: 3 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_da36c30c7e_Matic.sol

- Source: DAppSCAN, buggy in unchecked_low_level_calls; `Hacken-Tenderize/tender-core-1fd606141625171fe792045ae9233890262d2d62/contracts/tenderizer/integrations/matic/cleaned_Matic.sol`
- Before: unfixed — unresolved: package import @openzeppelin/contracts/token/ERC20/extensions/draft-IERC20Permit.sol: no project file, no npm release admitting 0.8.4
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.8.4; graph built: 2320 CFG nodes
- Changes to the file:
  - renamed in the files of `@openzeppelin/contracts-upgradeable` (not in this file): `Initializable` → `Initializable_contracts_upgradeable`
  - line 2: import directive replaced by the imported code (49856 characters, one line)
  - lines 3, 4, 5, 6, 7: import directives emptied
- Imported files (33): npm `@openzeppelin/contracts@4.8.3`: 5 files; DAppSCAN `Hacken-Tenderize/tender-core-1fd606141625171fe792045ae9233890262d2d62`: 13 files; npm `@openzeppelin/contracts-upgradeable@4.8.3`: 15 files
- Labels: 2 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_db039449a9_Strategy.sol

- Source: DAppSCAN, buggy in arithmetic, denial_of_service, unchecked_low_level_calls; `QuillAudits-Yearn Finance-Generic Lender/yearnV2-generic-lender-strat-979ef2f0e5da39ca59a5907c37ba2064fcd6be82/contracts/cleaned_Strategy.sol`
- Before: unfixed — unresolved: package import @yearnvaults/contracts/BaseStrategy.sol: no project file, no npm release admitting 0.6.12
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.6.12; graph built: 897 CFG nodes
- Changes to the file:
  - line 3: import directive replaced by the imported code (13944 characters, one line)
  - lines 4, 5, 6, 7, 8, 9, 10: import directives emptied
- Imported files (8): DAppSCAN `QuillAudits-Yearn Finance-Generic Lender/yearnV2-generic-lender-strat-979ef2f0e5da39ca59a5907c37ba2064fcd6be82`: 2 files; GitHub `OpenZeppelin/openzeppelin-contracts@v3.1.0`: 5 files; GitHub `iearn-finance/yearn-vaults@v0.3.0`: 1 file
- Labels: 13 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_dc2d7341a8_LenderPool.sol

- Source: DAppSCAN, buggy in front_running; `ImmuneBytes-PolyTrade-Audit Report(Lender Portal)/lender-portal-contracts-dev/contracts/cleaned_LenderPool.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Fixed** (imports flattened; an imported file's own pragma not enforced), compiler 0.8.9; graph built: 383 CFG nodes
- Changes to the file:
  - line 1: `pragma solidity ^0.8.11;` → `pragma solidity 0.8.9;`
  - line 2: import directive replaced by the imported code (9884 characters, one line)
  - lines 3, 4, 5, 6: import directives emptied
- Imported files (8): DAppSCAN `ImmuneBytes-PolyTrade-Audit Report(Lender Portal)/lender-portal-contracts-dev`: 2 files; npm `@openzeppelin/contracts@4.9.6`: 6 files
- Labels: 17 labelled lines, all at their original numbers; no edit on a labelled line
- Note: the compiler is outside what a pragma states (an imported file's), so an evaluation can leave this file out

### dappscan_dd266df1a5_RGEToken.sol

- Source: DAppSCAN, buggy in arithmetic; `New_Alchemy_Security_Audit-The Rouge Project Smart Contract Audit/RougeTokens-b48becf0d0904e4bea3300115ecff33fcc0eec61/cleaned_RGEToken.sol`
- Before: unfixed — unresolved: relative import ./EIP20.sol not in project New_Alchemy_Security_Audit-The Rouge Project Smart Contract Audit
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.4.18; graph built: 152 CFG nodes
- Changes to the file:
  - line 1: import directive replaced by the imported code (2164 characters, one line)
- Imported files (2): GitHub `doublemacro/RougeTokens@b48becf0d090`: 2 files
- Labels: 61 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_df6b0f91e0_Graph.sol

- Source: DAppSCAN, buggy in unchecked_low_level_calls; `Hacken-Tenderize/tender-core-1fd606141625171fe792045ae9233890262d2d62/contracts/tenderizer/integrations/graph/cleaned_Graph.sol`
- Before: unfixed — unresolved: package import @openzeppelin/contracts/token/ERC20/extensions/draft-IERC20Permit.sol: no project file, no npm release admitting 0.8.4
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.8.4; graph built: 2405 CFG nodes
- Changes to the file:
  - renamed in the files of `@openzeppelin/contracts-upgradeable` (not in this file): `Initializable` → `Initializable_contracts_upgradeable`
  - line 2: import directive replaced by the imported code (52738 characters, one line)
  - lines 3, 4, 5, 6, 7: import directives emptied
- Imported files (33): npm `@openzeppelin/contracts@4.8.3`: 5 files; DAppSCAN `Hacken-Tenderize/tender-core-1fd606141625171fe792045ae9233890262d2d62`: 13 files; npm `@openzeppelin/contracts-upgradeable@4.8.3`: 15 files
- Labels: 3 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_e1f5ef4584_Parameterizer.sol

- Source: DAppSCAN, buggy in arithmetic; `consensys-TCR/tcr-b206561249ed1779f10aa4ba390ffee676148134/contracts/cleaned_Parameterizer.sol`
- Before: unfixed — unresolved: package import tokens/eip20/EIP20.sol: no project file, no npm release admitting 0.8.39
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.4.16; graph built: 352 CFG nodes
- Changes to the file:
  - line 1: `pragma solidity^0.4.11;` → `pragma solidity 0.4.16;`
  - line 2: import directive replaced by the imported code (10976 characters, one line)
  - line 3: import directive emptied
- Imported files (5): GitHub `ConsenSys/Tokens@v1.0.0`: 2 files; GitHub `skmgoldin/sol-dll@d007a74c0e11`: 1 file; GitHub `skmgoldin/sol-attrstore@4ed2f7120fad`: 1 file; DAppSCAN `consensys-TCR/tcr-b206561249ed1779f10aa4ba390ffee676148134`: 1 file
- Labels: 3 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_e269d9a0cf_Issuer.sol

- Source: DAppSCAN, buggy in arithmetic; `Iosiro-Synthetix Kaus Release Smart Contract Audit/synthetix-0bae287386fe135eb9a38a7c4e7b6a6047fcd25e/cleaned_Issuer.sol`
- Before: unfixed — unresolved: relative import ./Owned.sol not in project Iosiro-Synthetix Kaus Release Smart Contract Audit
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.5.16; graph built: 1514 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (39607 characters, one line)
  - lines 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20: import directives emptied
- Imported files (25): GitHub `ethereum-optimism/synthetix-optimism@0bae287386fe`: 24 files; npm `openzeppelin-solidity@2.3.0`: 1 file
- Hand-chosen source: the audited commit, fetched from ethereum-optimism/synthetix-optimism (a fork network member: Synthetixio/synthetix is no longer public, so GitHub's commit search cannot find it); the snapshot holds only the audited files
- Labels: 2 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_e586ebc960_BasePool.sol

- Source: DAppSCAN, buggy in arithmetic, front_running; `openzeppelin-PoolTogether/pooltogether-pool-contracts-78ac6863f4616269f7d04a0ddd1d60bdfc454937/contracts/cleaned_BasePool.sol`
- Before: unfixed — unresolved: package import @openzeppelin/contracts/contracts/token/ERC20/IERC20.sol: no project file, no npm release admitting 0.5.12
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.5.12; graph built: 851 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (19906 characters, one line)
  - lines 3, 4, 5, 6, 7, 8, 9: import directives emptied
- Imported files (10): GitHub `OpenZeppelin/openzeppelin-contracts@45befe6e9505`: 2 files; npm `@openzeppelin/upgrades@2.5.1`: 1 file; npm `@openzeppelin/contracts-ethereum-package@2.2.1`: 2 files; DAppSCAN `openzeppelin-PoolTogether/pooltogether-pool-contracts-78ac6863f4616269f7d04a0ddd1d60bdfc454937`: 3 files; GitHub `DeltaCamp/kleros@ca7fbdcc195c`: 1 file; GitHub `DeltaCamp/Fixidity@edf533f77df4`: 1 file
- Labels: 35 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_e610504588_ExchangeIssuance.sol

- Source: DAppSCAN, buggy in denial_of_service; `Iosiro-Set Protocol Exchange Issuance Smart Contract Audit/index-coop-contracts-legacy-a2904cf34be59a1ebde7ef186bd8535db80093b0/cleaned_ExchangeIssuance.sol`
- Before: unfixed — unresolved: relative import ../interfaces/IBasicIssuanceModule.sol not in project Iosiro-Set Protocol Exchange Issuance Smart Contract Audit
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.6.10; graph built: 923 CFG nodes
- Changes to the file:
  - line 3: import directive replaced by the imported code (27582 characters, one line)
  - lines 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16: import directives emptied
- Imported files (18): npm `@openzeppelin/contracts@3.4.2`: 7 files; npm `@uniswap/v2-core@1.0.1`: 2 files; npm `@uniswap/v2-periphery@1.1.0-beta.0`: 2 files; GitHub `SetProtocol/index-coop-contracts-legacy@a2904cf34be5`: 7 files
- Labels: 4 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_ed6def1260_StrategyUSDC.sol

- Source: DAppSCAN, buggy in unchecked_low_level_calls; `QuillAudits-Yearn Finance-Stablecoins 3pool/stablecoins-3pool-adeb776933c6cb3b8306239cc3357d4c6239a88d/contracts/cleaned_StrategyUSDC.sol`
- Before: unfixed — unresolved: package import @yearnvaults/contracts/BaseStrategy.sol: no project file, no npm release admitting 0.6.12
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.6.12; graph built: 598 CFG nodes
- Changes to the file:
  - line 3: import directive replaced by the imported code (12802 characters, one line)
  - lines 4, 5, 6, 7, 8, 9, 10, 11, 12: import directives emptied
- Imported files (7): GitHub `OpenZeppelin/openzeppelin-contracts@v3.1.0`: 4 files; GitHub `iearn-finance/yearn-vaults@v0.2.2`: 1 file; DAppSCAN `QuillAudits-Yearn Finance-Stablecoins 3pool/stablecoins-3pool-adeb776933c6cb3b8306239cc3357d4c6239a88d`: 2 files
- Labels: 1 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_f4b782a693_WStakingRewards.sol

- Source: DAppSCAN, buggy in unchecked_low_level_calls; `openzeppelin-Alpha_Finance_Homora_V2/alpha-homora-v2-contract-5efa332f2ecf8e9705c326cffda5305bc6f752f7/cleaned_WStakingRewards.sol`
- Before: unfixed — unresolved: relative import ./IERC1155.sol not at the audited commit
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.6.12; graph built: 603 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (16246 characters, one line)
  - lines 3, 4, 5, 6, 7, 8: import directives emptied
- Imported files (15): GitHub `OpenZeppelin/openzeppelin-contracts@v3.2.0`: 12 files; GitHub `AlphaFinanceLab/alpha-homora-v2-contract@5efa332f2ecf`: 3 files
- Labels: 1 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_fc6ed2679b_PLCRVoting.sol

- Source: DAppSCAN, buggy in arithmetic; `consensys-TCR/tcr-b206561249ed1779f10aa4ba390ffee676148134/contracts/cleaned_PLCRVoting.sol`
- Before: unfixed — unresolved: package import tokens/eip20/EIP20.sol: no project file, no npm release admitting 0.4.26
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.4.25; graph built: 245 CFG nodes
- Changes to the file:
  - line 2: import directive replaced by the imported code (4167 characters, one line)
  - lines 3, 4: import directives emptied
- Imported files (4): GitHub `ConsenSys/Tokens@v1.0.0`: 2 files; GitHub `skmgoldin/sol-dll@d007a74c0e11`: 1 file; GitHub `skmgoldin/sol-attrstore@4ed2f7120fad`: 1 file
- Labels: 12 labelled lines, all at their original numbers; no edit on a labelled line

### dappscan_fe020cea88_LendingPool.sol

- Source: DAppSCAN, buggy in reentrancy, unchecked_low_level_calls; `consensys-Aave_Protocol_V2/aave-protocol-v2-f756f44a8d6a328cd545335e46e7128939db88c4/contracts/lendingpool/cleaned_LendingPool.sol`
- Before: unfixed — unresolved: IERC20 declared by npm:@openzeppelin/contracts@3.1.0/token/ERC20/IERC20.sol and dappscan:DAppSCAN-source/contracts/consensys-Aave_Protocol_V2/aav...
- **Fixed** (imported files flattened onto one unlabelled import line), compiler 0.6.8; graph built: 2215 CFG nodes
- Changes to the file:
  - renamed in the files of `@openzeppelin/contracts` (not in this file): `Context` → `Context_contracts`, `SafeMath` → `SafeMath_contracts`
  - line 3: import directive replaced by the imported code (82439 characters, one line)
  - lines 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29: import directives emptied
- Imported files (42): npm `@openzeppelin/contracts@3.1.0`: 6 files; DAppSCAN `consensys-Aave_Protocol_V2/aave-protocol-v2-f756f44a8d6a328cd545335e46e7128939db88c4`: 36 files
- Labels: 21 labelled lines, all at their original numbers; no edit on a labelled line

## Compile, but Slither 0.8.0 cannot build them (43)

### 0x5a8b20e070e82b4e3fb97ecbd71b587a74f2ecc1.sol

- Source: SmartBugs-Wild-clean, clean in every category it appears in; `ge-sc/data/smartbugs-wild-clean-contracts/0x5a8b20e070e82b4e3fb97ecbd71b587a74f2ecc1.sol`
- Before: unbuildable — generator: KeyError: 'lines'
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation /tmp/tmpqx8ic0f3/src/cc4a1334636b_0x5a8b20e070e82b4e3fb97ecbd71b587a74f2ecc1.sol:31:21: Warning: "throw" is deprecated in favour...

### 0x8a69a63fca907939e5c7d92a260d8875c8700383.sol

- Source: SmartBugs-Wild-clean, clean in every category it appears in; `ge-sc/data/smartbugs-wild-clean-contracts/0x8a69a63fca907939e5c7d92a260d8875c8700383.sol`
- Before: unbuildable — generator: KeyError: 'lines'
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation /tmp/tmpi679wms0/src/a2d0ab13b4c3_0x8a69a63fca907939e5c7d92a260d8875c8700383.sol:495:61: Error: Unexpected trailing comma. owner...

### dappscan_10808c5f1d_DeltaNeutralVault.sol

- Source: DAppSCAN, buggy in front_running; `BlockSec-blocksec_alpaca_v1.0_signed/bsc-alpaca-contract-cb13e32fe5a4ba6f63b0235bd4624715592e4abe/contracts/8.10/protocol/cleaned_DeltaNeutralVault.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_1c3dc725b3_WorthTokenSale.sol

- Source: DAppSCAN, buggy in access_control; `Callisto_Network-Worthpad Security Audit Report/worth-71760542a40e580ad6c0c57c5ec5798072c0a3b0/cleaned_WorthTokenSale.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_1ec58c177b_claimToken.sol

- Source: DAppSCAN, buggy in access_control; `Hacken-LunaFi/lunafi-smart-contracts-6ff9a601e9bc72326b8e89f69daaa3105ed6afb0/cleaned_claimToken.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_1f1c014355_CToken.sol

- Source: DAppSCAN, buggy in reentrancy; `Chainsecurity-Compound  cToken unredacted/compound-protocol-4a54ec5c55b66ea67d44b76f3056f0ed7229db8c/contracts/cleaned_CToken.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- Imports resolved: DAppSCAN `Chainsecurity-Compound  cToken unredacted/compound-protocol-4a54ec5c55b66ea67d44b76f3056f0ed7229db8c`: 7 files

### dappscan_1fd5af6f9a_ElementBridge.sol

- Source: DAppSCAN, buggy in unchecked_low_level_calls; `Solidified-Aztec Element Bridge/aztec-connect-bridges-ac2e7194b5887ea11a607b4cf8de0547b3d7fdd0/src/bridges/element/cleaned_ElementBridge.sol`
- Before: unfixed — Error: ABI coder has already been selected for this source unit.
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: ParsingError: Unknown contract item: ErrorDefinition
- Imports resolved: npm `@openzeppelin/contracts@4.9.6`: 4 files; DAppSCAN `Solidified-Aztec Element Bridge/aztec-connect-bridges-ac2e7194b5887ea11a607b4cf8de0547b3d7fdd0`: 10 files

### dappscan_26c4903dfc_UniswapFeature.sol

- Source: DAppSCAN, buggy in reentrancy; `consensys-0x_Exchange_v4/protocol-475b608338561a1dce3199bfb9fb59ee9372149b/contracts/zero-ex/contracts/src/features/cleaned_UniswapFeature.sol`
- Before: unbuildable — slither: SlitherException: unresolved reference to identifier normalizeToken
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherException: unresolved reference to identifier normalizeToken
- Imports resolved: GitHub `0xProject/protocol@475b60833856`: 5 files; DAppSCAN `consensys-0x_Exchange_v4/protocol-475b608338561a1dce3199bfb9fb59ee9372149b`: 9 files

### dappscan_2b73b67bf1_BankingNode.sol

- Source: DAppSCAN, buggy in front_running, reentrancy; `PeckShield-BNPL/BNPL-0ee587a081668dcab166a3a275b8a6c4794ead4d/contracts/cleaned_BankingNode.sol`
- Before: unbuildable — slither: SlitherException: Top level ErrorDefinition not supported
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherException: Top level ErrorDefinition not supported
- Imports resolved: GitHub `OpenZeppelin/openzeppelin-contracts@v4.2.0`: 4 files; DAppSCAN `PeckShield-BNPL/BNPL-0ee587a081668dcab166a3a275b8a6c4794ead4d`: 10 files

### dappscan_2f524e9bd0_FidoMeta.sol

- Source: DAppSCAN, buggy in arithmetic, denial_of_service; `Hacken-Fidometa-V1/Smart_Contract-66f43e8644a20ed2ebbc4db94d6b2dcc797ac1c7/cleaned_FidoMeta.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_30e8422952_RequesterAuthorizerWhitelisterWithToken.sol

- Source: DAppSCAN, buggy in front_running; `Trail_of_Bits-API3/airnode-991af4d69e82c1954a5c6c8e247cde8eb76101de/packages/airnode-protocol-v1/contracts/monetization/cleaned_RequesterAuthorizerWhitelisterWithToken.sol`
- Before: unbuildable — slither: AssertionError:
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Warning: SPDX license identifier not provided in source file. Before publishing, consider adding a comment containing "SPDX-Lice...

### dappscan_32951d907f_FidoMeta.sol

- Source: DAppSCAN, buggy in arithmetic, denial_of_service; `Hacken-Fidometa-V2/Smart_Contract-66f43e8644a20ed2ebbc4db94d6b2dcc797ac1c7/cleaned_FidoMeta.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_38821ec003_ZkAssetBase.sol

- Source: DAppSCAN, buggy in access_control; `Trail_of_Bits-aztec/AZTEC-c3f49df54849cd2e91a9ba4937d895179e7c283d/packages/protocol/contracts/ERC1724/base/cleaned_ZkAssetBase.sol`
- Before: unbuildable — slither: ValueError: invalid literal for int() with base 10: '0x100'
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: ValueError: invalid literal for int() with base 10: '0x100'
- Imports resolved: npm `openzeppelin-solidity@2.3.0`: 5 files; DAppSCAN `Trail_of_Bits-aztec/AZTEC-c3f49df54849cd2e91a9ba4937d895179e7c283d`: 18 files

### dappscan_3a8f2757da_PaidTournaments.sol

- Source: DAppSCAN, buggy in denial_of_service; `Hacken-Splash/splash-core-b38add0749f450a528197909005f6666cf609960/src/gameplay/cleaned_PaidTournaments.sol`
- Before: unfixed — unresolved: relative import ../utils/Context.sol not at the audited commit
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_3c6f0fa7a9_ExchangeService.sol

- Source: DAppSCAN, buggy in access_control; `Coinfabrik-Timvi Smart Contract Audit/Timvi-9324706d1160996f7847e1989c8567168261382e/contracts/services/leverage-exchange/cleaned_ExchangeService.sol`
- Before: unbuildable — slither: SlitherException: Function not found on TMP_54(None) = HIGH_LEVEL_CALL, dest:TMP_53(None), function:sub, arguments:['1'] . Please try compiling with...
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherException: Function not found on TMP_54(None) = HIGH_LEVEL_CALL, dest:TMP_53(None), function:sub, arguments:['1'] . Please try compiling with a recent Solidity version. 'NoneType' o...
- Imports resolved: DAppSCAN `Coinfabrik-Timvi Smart Contract Audit/Timvi-9324706d1160996f7847e1989c8567168261382e`: 4 files

### dappscan_40d3dcb8d2_HyksosCyberkongz.sol

- Source: DAppSCAN, buggy in unchecked_low_level_calls; `Hacken-Hyksos/hyksos-contracts-audit/cleaned_HyksosCyberkongz.sol`
- Before: unfixed — unresolved: relative import ./DepositQueue.sol not in project Hacken-Hyksos
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_42618e1e6d_xTRIBE.sol

- Source: DAppSCAN, buggy in access_control; `consensys-Fei_Labs_Flywheel_v2_xTRIBE_xERC4626/xTRIBE-44d5a278c4c9655f59fdc64b08d8cebb941a2204/src/cleaned_xTRIBE.sol`
- Before: unfixed — unresolved: relative import ./interfaces/IMulticall.sol not at the audited commit
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Warning: SPDX license identifier not provided in source file. Before publishing, consider adding a comment containing "SPDX-Lice...

### dappscan_4990dd0fb0_VEReward.sol

- Source: DAppSCAN, buggy in denial_of_service; `BlockSec-blocksec_multichain_vemult_v1.0_signed/veMULTI-bac804399d1ea280e5bd8cdc9488b6fa6a0a7fcc/contracts/cleaned_VEReward.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_4e346bb6a1_DYTokenERC20.sol

- Source: DAppSCAN, buggy in front_running; `PeckShield-Duet/duet-collateral-contracts-92452dad092d6b5f76713484e30159b5fa75ea80/contracts/cleaned_DYTokenERC20.sol`
- Before: unbuildable — slither: SlitherException: Top level UserDefinedValueTypeDefinition not supported
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Warning: SPDX license identifier not provided in source file. Before publishing, consider adding a comment containing "SPDX-Lice...

### dappscan_4faf5e643b_Vesting.sol

- Source: DAppSCAN, buggy in arithmetic, denial_of_service; `Coinfabrik-EMDX – Token Contracts Audit/token-contracts-main/contracts/cleaned_Vesting.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_574574660d_ve.sol

- Source: DAppSCAN, buggy in access_control, reentrancy, unchecked_low_level_calls; `BlockSec-blocksec_multichain_vemult_v1.0_signed/veMULTI-bac804399d1ea280e5bd8cdc9488b6fa6a0a7fcc/contracts/cleaned_ve.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_58e20ce29c_Consideration.sol

- Source: DAppSCAN, buggy in arithmetic; `Trail_of_Bits-SeaportProtocol/seaport-f17082fca3e99b409f53040d8858e84b0246aa22/contracts/cleaned_Consideration.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_636d7d9e56_Comptroller.sol

- Source: DAppSCAN, buggy in reentrancy; `Chainsecurity-Compound  cToken unredacted/compound-protocol-4a54ec5c55b66ea67d44b76f3056f0ed7229db8c/contracts/cleaned_Comptroller.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- Imports resolved: DAppSCAN `Chainsecurity-Compound  cToken unredacted/compound-protocol-4a54ec5c55b66ea67d44b76f3056f0ed7229db8c`: 12 files

### dappscan_6cb39bf4b6_TransactionManager.sol

- Source: DAppSCAN, buggy in reentrancy; `consensys-Connext NXTP — Noncustodial Xchain Transfer Protocol/nxtp-0656436d654cfe0313fa3c2bbc81aa86232ade16/packages/contracts/contracts/cleaned_TransactionManager.sol`
- Before: unbuildable — slither: Exception: Ternary operator are not convertible to SlithIR if isNative then amount else 0
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: Exception: Ternary operator are not convertible to SlithIR if isNative then amount else 0
- Imports resolved: DAppSCAN `consensys-Connext NXTP — Noncustodial Xchain Transfer Protocol/nxtp-0656436d654cfe0313fa3c2bbc81aa86232ade16`: 5 files; npm `@openzeppelin/contracts@4.2.0`: 7 files

### dappscan_7b25e819d1_MainWorkflow.sol

- Source: DAppSCAN, buggy in reentrancy; `Inspex-SuperLauncher V.2/v2-core-ba2ce0aedbefd79d6f2154f7ccc4954bba33592a/cleaned_MainWorkflow.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_841a0fd87e_EntryPoint.sol

- Source: DAppSCAN, buggy in arithmetic; `openzeppelin-EIP-4337-Ethereum_Account_Abstraction/account-abstraction-8832d6e04b9f4f706f612261c6e46b3f1745d61a/cleaned_EntryPoint.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Warning: SPDX license identifier not provided in source file. Before publishing, consider adding a comment containing "SPDX-Lice...

### dappscan_85f02569d2_ConsiderationPure.sol

- Source: DAppSCAN, buggy in denial_of_service; `Trail_of_Bits-SeaportProtocol/seaport-f17082fca3e99b409f53040d8858e84b0246aa22/contracts/lib/cleaned_ConsiderationPure.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_994226a162_Quotation.sol

- Source: DAppSCAN, buggy in denial_of_service; `Iosiro-Nexus Mutual Stacked Risk, On-chain MCR, and Swap Operator Smart Contract Audit/smart-contracts-60efdf64f2198050f7e6fcec57548d40e4f8598f/contracts/modules/cover/cleaned_Quotation.sol`
- Before: unbuildable — slither: SlitherException: Function not found on TMP_792(None) = HIGH_LEVEL_CALL, dest:TMP_791(None), function:sub, arguments:['1'] . Please try compiling wi...
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherException: Function not found on TMP_792(None) = HIGH_LEVEL_CALL, dest:TMP_791(None), function:sub, arguments:['1'] . Please try compiling with a recent Solidity version. 'NoneType'...
- Imports resolved: npm `@openzeppelin/contracts@2.5.1`: 5 files; DAppSCAN `Iosiro-Nexus Mutual Stacked Risk, On-chain MCR, and Swap Operator Smart Contract Audit/smart-contracts-60efdf64f2198050f7e6fcec57548d40e4f8598f`: 26 files; npm `@uniswap/v2-core@1.0.1`: 1 file

### dappscan_9c2d165fef_PriceHelper.sol

- Source: DAppSCAN, buggy in time_manipulation; `BlockSec-blocksec_alpaca_v1.0_signed/bsc-alpaca-contract-cb13e32fe5a4ba6f63b0235bd4624715592e4abe/contracts/8.10/protocol/cleaned_PriceHelper.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_9fcf54b0f3_DydxFlashLoanAbstraction.sol

- Source: DAppSCAN, buggy in denial_of_service; `consensys-Growth_Defi_V1/growthdefi-v1-core-761f0a7af73a082ac64498061749db4466673542/contracts/modules/cleaned_DydxFlashLoanAbstraction.sol`
- Before: unbuildable — slither: Exception: Ternary operator are not convertible to SlithIR if NETWORK == Network.Kovan then 0xFcB74f30d8949650AA524d8bF496218a20ce2db4 else 0x000000...
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: Exception: Ternary operator are not convertible to SlithIR if NETWORK == Network.Kovan then 0xFcB74f30d8949650AA524d8bF496218a20ce2db4 else 0x0000000000000000000000000000000000000000
- Imports resolved: npm `@openzeppelin/contracts@3.2.0`: 4 files; DAppSCAN `consensys-Growth_Defi_V1/growthdefi-v1-core-761f0a7af73a082ac64498061749db4466673542`: 3 files

### dappscan_bd4f073ff4_BondService.sol

- Source: DAppSCAN, buggy in access_control; `Coinfabrik-Timvi Smart Contract Audit/Timvi-9324706d1160996f7847e1989c8567168261382e/contracts/services/bond/cleaned_BondService.sol`
- Before: unbuildable — slither: SlitherException: Function not found on TMP_47(None) = HIGH_LEVEL_CALL, dest:TMP_46(None), function:sub, arguments:['1'] . Please try compiling with...
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherException: Function not found on TMP_47(None) = HIGH_LEVEL_CALL, dest:TMP_46(None), function:sub, arguments:['1'] . Please try compiling with a recent Solidity version. 'NoneType' o...
- Imports resolved: DAppSCAN `Coinfabrik-Timvi Smart Contract Audit/Timvi-9324706d1160996f7847e1989c8567168261382e`: 5 files

### dappscan_c5e1d53596_StakingProxyUniV3.sol

- Source: DAppSCAN, buggy in reentrancy; `PeckShield-Convex_Frax/frax-cvx-platform-2f8573ee796daa022c1050b4a749bf08049c439b/contracts/contracts/cleaned_StakingProxyUniV3.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_c87f8542c9_StakingRewardsV3-1.sol

- Source: DAppSCAN, buggy in reentrancy; `QuillAudits-Keep3r.Network-Keep3r.Network/StakingRewardsV3-13ecc6966ae1a413f62224382bfd4d64b1a22351/contracts/cleaned_StakingRewardsV3-1.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Compiler error: Stack too deep when compiling inline assembly: Variable headStart is 1 slot(s) too deep inside the stack.

### dappscan_d34a497b69_LeverageService.sol

- Source: DAppSCAN, buggy in access_control; `Coinfabrik-Timvi Smart Contract Audit/Timvi-9324706d1160996f7847e1989c8567168261382e/contracts/services/leverage-exchange/cleaned_LeverageService.sol`
- Before: unbuildable — slither: SlitherException: Function not found on TMP_59(None) = HIGH_LEVEL_CALL, dest:TMP_58(None), function:sub, arguments:['1'] . Please try compiling with...
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherException: Function not found on TMP_59(None) = HIGH_LEVEL_CALL, dest:TMP_58(None), function:sub, arguments:['1'] . Please try compiling with a recent Solidity version. 'NoneType' o...
- Imports resolved: DAppSCAN `Coinfabrik-Timvi Smart Contract Audit/Timvi-9324706d1160996f7847e1989c8567168261382e`: 4 files

### dappscan_d6737dbe88_Sliced.sol

- Source: DAppSCAN, buggy in time_manipulation; `QuillAudits-BitSliced Smart Contract/SLICED-Smart-Contract-d243190125c15dbe9628a844f764a5d0e484f3a0/cleaned_Sliced.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_db5eac17be_Staking.sol

- Source: DAppSCAN, buggy in reentrancy; `Inspex-Tokens, Farm & Shop/-SpeedStar-Audit-3e39d7acf9c1aa9f3a5511c161c2035ba7d6bc1f/contracts/farm/cleaned_Staking.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_dfc6fc9bf1_HyksosBase.sol

- Source: DAppSCAN, buggy in denial_of_service; `Hacken-Hyksos/hyksos-contracts-audit/cleaned_HyksosBase.sol`
- Before: unfixed — unresolved: relative import ./DepositQueue.sol not in project Hacken-Hyksos
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_e2b33de7db_Revealable.sol

- Source: DAppSCAN, buggy in denial_of_service; `Inspex-Otoro/Otoro-Audit-441f0995a86a421d7062f30abcdf654d86d0013c/contracts/lib/cleaned_Revealable.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_e4382c5c57_VaultManager.sol

- Source: DAppSCAN, buggy in unchecked_low_level_calls; `Chainsecurity-Angle Protocol  Borrowing Module/angle-borrow-0363b6a137a44e22ee06b3187ba74f7798c1af08/contracts/vaultManager/cleaned_VaultManager.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_e69bd9b563_PrimitiveEngine.sol

- Source: DAppSCAN, buggy in access_control, front_running; `Trail_of_Bits-Primitive/rmm-core-5dcf4306fc32fb9a4e3c154deb86f6b9d513c344/contracts/cleaned_PrimitiveEngine.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- Imports resolved: DAppSCAN `Trail_of_Bits-Primitive/rmm-core-5dcf4306fc32fb9a4e3c154deb86f6b9d513c344`: 19 files

### dappscan_f6046aa56b_GenesisGroup.sol

- Source: DAppSCAN, buggy in access_control, denial_of_service; `openzeppelin-Fei_Protocol/fei-protocol-core-29aeefddd97f31c7f2a598fb3dca3ef24dc0beb4/cleaned_GenesisGroup.sol`
- Before: unbuildable — slither: SlitherException: Function not found on TMP_350(None) = HIGH_LEVEL_CALL, dest:TMP_349(None), function:sub, arguments:['startTime'] . Please try comp...
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherException: Function not found on TMP_350(None) = HIGH_LEVEL_CALL, dest:TMP_349(None), function:sub, arguments:['startTime'] . Please try compiling with a recent Solidity version. 'N...
- Imports resolved: npm `@openzeppelin/contracts@3.4.2`: 6 files; GitHub `fei-protocol/fei-protocol-core@29aeefddd97f`: 15 files

### dappscan_fab7eeb3d8_StrategyCommonChefLP.sol

- Source: DAppSCAN, buggy in front_running; `Inspex-AutoCompoundVault/mondayclub-9ec29e0bb41a6bbef5484976502c924f4557ca02/cleaned_StrategyCommonChefLP.sol`
- Before: unbuildable — slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherError: Invalid compilation: Invalid solc compilation Invalid option to --combined-json: compact-format

### dappscan_ff4012a53d_GenesisGroup.sol

- Source: DAppSCAN, buggy in arithmetic; `consensys-Fei_Protocol/fei-protocol-core-ff892c5d0b9697f249d713bbb2b3bd1da7980ed2/contracts/genesis/cleaned_GenesisGroup.sol`
- Before: unbuildable — slither: SlitherException: Function not found on TMP_347(None) = HIGH_LEVEL_CALL, dest:TMP_346(None), function:sub, arguments:['startTime'] . Please try comp...
- **Compiles, but Slither 0.8.0 / upstream's generators cannot build it** (left out of MANDO-HGT builds): slither: SlitherException: Function not found on TMP_347(None) = HIGH_LEVEL_CALL, dest:TMP_346(None), function:sub, arguments:['startTime'] . Please try compiling with a recent Solidity version. 'N...
- Imports resolved: npm `@openzeppelin/contracts@3.4.2`: 6 files; DAppSCAN `consensys-Fei_Protocol/fei-protocol-core-ff892c5d0b9697f249d713bbb2b3bd1da7980ed2`: 15 files

## Left as they are (14)

### dappscan_000454ce74_Staking.sol

- Source: DAppSCAN, buggy in time_manipulation; `Hacken-RichQUACK/code/cleaned_Staking.sol`
- Before: unfixed — unresolved: relative import ./interfaces/IStaking.sol not in project Hacken-RichQUACK
- **Left as it is.** imports ./interfaces/IStaking.sol, a project file; the snapshot ('code') names no commit and no other copy exists in DAppSCAN or in a findable GitHub repository

### dappscan_247f69aa75_EscrowStorage.sol

- Source: DAppSCAN, buggy in denial_of_service; `openzeppelin-Notional/contracts-b6fc6be4622422d0e34c90e77f2ec9da18596b8c/cleaned_EscrowStorage.sol`
- Before: unfixed — Error: Undeclared identifier.
- **Left as it is.** the file itself uses Notional's build-time macros ($$(...), 4 uses), expanded by their preprocessor before solc runs; compiling it would mean rewriting labelled code lines

### dappscan_45647c067e_bbi.sol

- Source: DAppSCAN, buggy in access_control, arithmetic; `Coinfabrik-Beluga Pay (BBI) Security Audit/contractBBIT-master/cleaned_bbi.sol`
- Before: unfixed — unresolved: relative import ./safeMath.sol not in project Coinfabrik-Beluga Pay (BBI) Security Audit
- **Left as it is.** imports ./safeMath.sol and ./erc20.sol; the snapshot ('contractBBIT-master') holds only this file, names no commit, and no repository of that name exists on GitHub

### dappscan_4609cafa53_main.sol

- Source: DAppSCAN, buggy in unchecked_low_level_calls; `Hacken-VYNKSAFE/code/cleaned_main.sol`
- Before: unfixed — unresolved: relative import ./interfaces/IUniswapV2Router.sol not in project Hacken-VYNKSAFE
- **Left as it is.** imports three project interface files (interfaces/IUniswapV2Router, IUniswapV2Factory, IUniswapV2Pair); the snapshot ('code') holds only this file and names no repository. Uniswap's published interfaces exist, but which ones the project copied (Router01/02, added functions) cannot be told from the source

### dappscan_62d4b8d977_PMintBurn.sol

- Source: DAppSCAN, buggy in reentrancy; `PeckShield-PlutosV1/plutos-eth-contract-0777815/contracts/cleaned_PMintBurn.sol`
- Before: unfixed — unresolved: relative import ../utils/Ownable.sol not in project PeckShield-PlutosV1
- **Left as it is.** imports project files (assets/TokenBankInterface.sol, erc20/TokenInterface.sol and others) that the snapshot lacks; the repository (plutos-eth-contract) is not public, and Plutos' other audited repository in DAppSCAN does not contain these interfaces

### dappscan_70d77802f3_CryptoHeroesUniverse.sol

- Source: DAppSCAN, buggy in reentrancy; `PeckShield-CryptoHeroes/cryptoheroes-6cb0eaf8c88fdaab89d2b4c83535a189c7793001/cleaned_CryptoHeroesUniverse.sol`
- Before: unfixed — Error: Identifier not found or not unique.
- **Left as it is.** the audited code does not compile at its own commit (heroescrypto/cryptoheroes@6cb0eaf8): setMigrator/migrate use a state variable `migrator` and a type `IMigratorChef` that no file of the project declares; a fix would add declarations inside the contract

### dappscan_76be185760_MixinStakingPool.sol

- Source: DAppSCAN, buggy in access_control; `consensys-0x_v3_Staking/0x-monorepo-b8e01d7be535196a3145a431291183ecfbb333c6/contracts/staking/contracts/src/staking_pools/cleaned_MixinStakingPool.sol`
- Before: unfixed — unresolved: every import line before the first declaration carries a label
- **Left as it is.** every line of the file is labelled (232 of 232), import lines included, so any line that received the imported code would label every imported node; the imports cannot be supplied without changing the labels

### dappscan_9e56caf246_AccessToken.sol

- Source: DAppSCAN, buggy in arithmetic; `consensys-Brickblock/smart-contracts-f1f5b04722b9569e1d4c0b62ac4c490c0a785fd8/contracts/cleaned_AccessToken.sol`
- Before: unfixed — unresolved: every import line before the first declaration carries a label
- **Left as it is.** every line of the file is labelled (191 of 191), import lines included, so any line that received the imported code would label every imported node; the imports cannot be supplied without changing the labels

### dappscan_ab53634f1c_GNTAllocation.sol

- Source: DAppSCAN, buggy in arithmetic, time_manipulation; `openzeppelin-Golem_Network_Token/golem-crowdfunding-50100b27a7c6841ed430a028d100f5d45ba08fb1/cleaned_GNTAllocation.sol`
- Before: unfixed — unresolved: every import line before the first declaration carries a label
- **Left as it is.** every line of the file is labelled (46 of 46), import lines included, so any line that received the imported code would label every imported node; the imports cannot be supplied without changing the labels

### dappscan_c733c7be99_HackerGold.sol

- Source: DAppSCAN, buggy in arithmetic; `openzeppelin-EtherCamp_Hacker_Gold/virtual-accelerator-2529ffe5efd5294b44f1bc89dc9a4721a7b16409/cleaned_HackerGold.sol`
- Before: unfixed — unresolved: every import line before the first declaration carries a label
- **Left as it is.** every line of the file is labelled (76 of 76), import lines included, so any line that received the imported code would label every imported node; the imports cannot be supplied without changing the labels

### dappscan_c91becacd4_Fundum.sol

- Source: DAppSCAN, buggy in time_manipulation; `QuillAudits-Fundum Smart Contract/code/cleaned_Fundum.sol`
- Before: unfixed — unresolved: relative import ./Address.sol not in project QuillAudits-Fundum Smart Contract
- **Left as it is.** all six imports (Address, IBEP20, Context, Ownable, SafeMath, Uniswap) are project files missing from the snapshot ('code'), which names no repository

### dappscan_c9e66549ba_Escrow.sol

- Source: DAppSCAN, buggy in arithmetic; `openzeppelin-Notional/contracts-b6fc6be4622422d0e34c90e77f2ec9da18596b8c/cleaned_Escrow.sol`
- Before: unfixed — Error: Undeclared identifier.
- **Left as it is.** the file itself uses Notional's build-time macros ($$(ErrorCode(...)), 35 uses), which their preprocessor expands before solc runs; compiling it would mean rewriting labelled code lines

### dappscan_dd286b9ca5_IdleLiquidityModule.sol

- Source: DAppSCAN, buggy in arithmetic; `Byterocket-Orbit DeFi[05.29.2022]/orbit-defi-541460999b7d8fa80c4a4a86383f583392436b67/contracts/modules/cleaned_IdleLiquidityModule.sol`
- Before: unfixed — Compiler error: Stack too deep when compiling inline assembly: Variable headStart is 1 slot(s) too deep inside the stack.
- **Left as it is.** with every import resolved (Uniswap v3 periphery) the unit compiles only with the optimizer: without it solc 0.7.6 (the pragma's only release) stops with 'Stack too deep' in generated ABI-decoding code, and upstream's generators compile without the optimizer. No change to the file can fix this; it is a compile-setting limit

### dappscan_f053323903_Crowdsale.sol

- Source: DAppSCAN, buggy in arithmetic, time_manipulation; `openzeppelin-iExec_RLC_Token/rlc-token-3d9aa99ba33bb035c59740a621b1f21cd45cbac5/cleaned_Crowdsale.sol`
- Before: unfixed — unresolved: every import line before the first declaration carries a label
- **Left as it is.** every line of the file is labelled (167 of 167), import lines included, so any line that received the imported code would label every imported node; the imports cannot be supplied without changing the labels

## Files fixed before whose compiled text changed (14)

The rules added in this pass also apply to files that compiled before. Their own lines are unchanged; only the imported code on the import line differs:

- dappscan_016020c5a0_Exchange.sol: now from npm `@openzeppelin/contracts@3.3.0`: 6 files (was npm `@openzeppelin/contracts@3.4.2`: 6 files)
- dappscan_1472a5d91f_ApeVault.sol: now from GitHub `OpenZeppelin/openzeppelin-contracts@v4.0.0-rc.0`: 12 files (was npm `@openzeppelin/contracts@4.9.6`: 17 files)
- dappscan_17b83ce131_BaseStrategy.sol: now from GitHub `OpenZeppelin/openzeppelin-contracts@v3.1.0`: 2 files (was npm `@openzeppelin/contracts@3.4.2`: 2 files)
- dappscan_26e35d596f_TokensRelayer.sol: now from npm `@openzeppelin/contracts@3.2.2-solc-0.7`: 4 files (was npm `@openzeppelin/contracts@3.4.2`: 4 files)
- dappscan_2bcdd380af_BaseWrapper.sol: now from GitHub `OpenZeppelin/openzeppelin-contracts@v3.1.0`: 5 files (was npm `@openzeppelin/contracts@3.4.2`: 5 files)
- dappscan_5b3febc804_yToken.sol: now from GitHub `OpenZeppelin/openzeppelin-contracts@v3.1.0`: 5 files (was npm `@openzeppelin/contracts@3.4.2`: 5 files)
- dappscan_73ed9daf70_MixinMatchOrders.sol: now from GitHub `0xProject/0x-monorepo@abd479dc68fa`: 21 files (was npm `@0x/contracts-erc20@2.2.14`: 2 files; npm `@0x/contracts-exchange-libs@3.1.0-beta.4`: 7 files; npm `@0x/contracts-staking@2.0.45`: 3 files; npm `@0x/contracts-utils@3.3.0-beta.0`: 13 files)
- dappscan_794519f67e_Pod.sol: now from npm `@openzeppelin/contracts@3.1.0-solc-0.7`: 6 files (was npm `@openzeppelin/contracts@3.4.2`: 6 files)
- dappscan_7ee1da643c_MixinSignatureValidator.sol: now from GitHub `0xProject/0x-monorepo@abd479dc68fa`: 12 files (was npm `@0x/contracts-exchange-libs@3.1.0-beta.4`: 4 files; npm `@0x/contracts-utils@3.3.0-beta.4`: 8 files)
- dappscan_a64cb36098_LibMath.sol: now from GitHub `0xProject/0x-monorepo@abd479dc68fa`: 3 files (was npm `@0x/contracts-utils@3.3.0-beta.4`: 3 files)
- dappscan_d270f71830_LibFixedMath.sol: now from GitHub `0xProject/0x-monorepo@b8e01d7be535`: 1 file (was npm `@0x/contracts-utils@4.8.52`: 1 file)
- dappscan_dff235c646_MixinScheduler.sol: now from GitHub `0xProject/0x-monorepo@b8e01d7be535`: 11 files (was npm `@0x/contracts-erc20@3.3.57`: 2 files; npm `@0x/contracts-utils@4.8.38`: 9 files)
- dappscan_ed6f9fed37_MixinSignatureValidator.sol: now from GitHub `0xProject/0x-monorepo@abd479dc68fa`: 12 files (was npm `@0x/contracts-exchange-libs@3.1.0-beta.4`: 4 files; npm `@0x/contracts-utils@3.3.0-beta.4`: 8 files)
- dappscan_fe71b1b3cc_TokenDrop.sol: now from npm `@openzeppelin/contracts@3.1.0-solc-0.7`: 2 files (was npm `@openzeppelin/contracts@3.4.2`: 2 files)

