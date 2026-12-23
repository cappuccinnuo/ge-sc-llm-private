# SmartCheck source inventory

[SmartDec v2.0](https://github.com/smartdec/smartcheck/tree/4e2070ab2320ed4c45ff4a04b136f995be7f75ef)
at `4e2070ab2320ed4c45ff4a04b136f995be7f75ef`. The complete
`src/main` tree is `19423d80b9a553b388eb68e94afc80a6d704e481`.
The local [upstream](upstream/) directory contains those sources, both grammars,
the rules, the release POM, README and [license](upstream/LICENSE). The POM
declares GPLV3+. All 46 files retain their original bytes. The archive excludes
tests, separate rule descriptions and repository housekeeping files.

Run `python3 -m baselines.traditional.smartcheck.verify` at the repository root.
Build on a temporary copy as described in the [environment guide](../../envs/tool-smartcheck/README.md).
Keep generated files out of this tree.

| Relative path | Git blob |
| --- | --- |
| `LICENSE` | `9cecc1d4669ee8af2ca727a5d8cde10cd8b2d7cc` |
| `README.md` | `a91e5ba3151d8630a357a96eb62baddf4a1eb882` |
| `pom.xml` | `bd785c273b27b54641460200a9ced3e426e23cdf` |
| `src/main/antlr4/ru/smartdec/smartcheck/Solidity.g4` | `e0b4b7a754dd361e60250c7e74663c0084ee7762` |
| `src/main/antlr4/ru/smartdec/smartcheck/Vyper.g4` | `2eb37bd7a8ce97fb7050cfd772ff2594dff14111` |
| `src/main/java/ru/smartdec/smartcheck/DocumentTree.java` | `06df007decca6516eb7ab347cb06acd3fbd844b1` |
| `src/main/java/ru/smartdec/smartcheck/DocumentTreeBasic.java` | `dc576a7ac3b5c66b0762ba94acba76e158e25159` |
| `src/main/java/ru/smartdec/smartcheck/DocumentTreeCached.java` | `43c761ac95bf49db9353fb05db518e07e091637c` |
| `src/main/java/ru/smartdec/smartcheck/ParseTree.java` | `9030ce188622ea674df4ee947fa24295047ea814` |
| `src/main/java/ru/smartdec/smartcheck/ParseTreeBasicSolidity.java` | `fc8f16026bbdcd8763391cd60a7709402887b105` |
| `src/main/java/ru/smartdec/smartcheck/ParseTreeBasicVyper.java` | `66e6af79706768ce129f8c8d1f311e06254a69cf` |
| `src/main/java/ru/smartdec/smartcheck/ParseTreeCached.java` | `f2a06f6fa5cb859a0a0d64ecc3f3d82309393e8b` |
| `src/main/java/ru/smartdec/smartcheck/Pattern.java` | `fb908896b21aa5421843ce449ea0b73dac77bfd2` |
| `src/main/java/ru/smartdec/smartcheck/Query.java` | `36a58df0ea6382fec948442510575d1a95a64d2b` |
| `src/main/java/ru/smartdec/smartcheck/Rule.java` | `3a4825d2df9b2999f96f6619b5894ee67ef23c48` |
| `src/main/java/ru/smartdec/smartcheck/Rules.java` | `92de1dea2a65b068c05a926553826de5b4ee65b3` |
| `src/main/java/ru/smartdec/smartcheck/RulesCached.java` | `5222cb4f9111ffeb4228ce42429b50fdde87eb89` |
| `src/main/java/ru/smartdec/smartcheck/RulesXml.java` | `eec30399450707337e91031c446bd3692a130219` |
| `src/main/java/ru/smartdec/smartcheck/SearchableTree.java` | `54fe2ad10515aab4aa4da7386e468670a05501a8` |
| `src/main/java/ru/smartdec/smartcheck/SearchableTreeDefault.java` | `311ec4df7b01fbf0e8252bf9bf838cb207096a0b` |
| `src/main/java/ru/smartdec/smartcheck/Source.java` | `9bf09cb50ebe9e4f25329855c67bfe68d2b2a9a0` |
| `src/main/java/ru/smartdec/smartcheck/SourceFile.java` | `3241c58274040f011e4a5ee00b2424c6413ebeaa` |
| `src/main/java/ru/smartdec/smartcheck/TerminalTransformer.java` | `485a7d9cb66a3191286a822df01d088da29cb52b` |
| `src/main/java/ru/smartdec/smartcheck/TreeAnalysis.java` | `95b318bc3b1ede7554edcb421cf4a1759798b792` |
| `src/main/java/ru/smartdec/smartcheck/TreeAnalysisDefault.java` | `e7e4d5912fe3ae0bc6f291dabcdb055f906ccdb9` |
| `src/main/java/ru/smartdec/smartcheck/Version.java` | `602c1650a56bbfefb7cd05e54a4956c5c49954ab` |
| `src/main/java/ru/smartdec/smartcheck/app/DirectoryAnalysis.java` | `084dcb8218dce7a4c1cb5117dbf1ec6b324d6483` |
| `src/main/java/ru/smartdec/smartcheck/app/DirectoryAnalysisCombined.java` | `f6527bbe809d042377797ad57ad26b75c111b420` |
| `src/main/java/ru/smartdec/smartcheck/app/DirectoryAnalysisDefault.java` | `9b0670083d20bcd1d9398c11dc515a7097b77008` |
| `src/main/java/ru/smartdec/smartcheck/app/Media.java` | `9bd7dad3cd0f67c7b17b41c7d980c0b55e51265b` |
| `src/main/java/ru/smartdec/smartcheck/app/Report.java` | `348d4208c2395e2f43cf6cdb226f1e25ca0673b8` |
| `src/main/java/ru/smartdec/smartcheck/app/ReportDefault.java` | `06c68178ce10c0030d3a7eb2fc2bdba8d3d4d035` |
| `src/main/java/ru/smartdec/smartcheck/app/SourceLanguage.java` | `095e9a62047af69fe001faa7b396335890835e78` |
| `src/main/java/ru/smartdec/smartcheck/app/SourceLanguages.java` | `7b288dc26b9102b527db3f5492a3924c078ef9f9` |
| `src/main/java/ru/smartdec/smartcheck/app/TreeFactory.java` | `9202d64042edfa2e02df9c40cbc874e992fd7d31` |
| `src/main/java/ru/smartdec/smartcheck/app/TreeFactoryDefault.java` | `2c0169eff20996734d6c0e829eee46782eda7462` |
| `src/main/java/ru/smartdec/smartcheck/app/cli/Arguments.java` | `5a677d4d111a0aac45d9f0502fcfc64f65de9178` |
| `src/main/java/ru/smartdec/smartcheck/app/cli/ArgumentsDefault.java` | `94a9f8bc5dfe37c92e3def81802185476366c0ec` |
| `src/main/java/ru/smartdec/smartcheck/app/cli/Tool.java` | `45c1ee2cd7946eb51d5b8b0762a7ee1ee6351c11` |
| `src/main/java/ru/smartdec/smartcheck/app/cli/TreeView.java` | `a13cf037d1be27649afbb6e1c7b7636712babfcf` |
| `src/main/java/ru/smartdec/smartcheck/app/cli/XmlView.java` | `034c55b0dd8002e276dd32e6d28b8bb815c93982` |
| `src/main/java/ru/smartdec/smartcheck/app/cli/package-info.java` | `11cb234bf2d14d41ebeb93c2d27fdbafc20425e7` |
| `src/main/java/ru/smartdec/smartcheck/app/package-info.java` | `14694da6549d89854720daaec048ac63ebe9a47a` |
| `src/main/java/ru/smartdec/smartcheck/package-info.java` | `1aac7b433a265bd7540209b70922561bf3cfdcc3` |
| `src/main/resources/solidity-rules.xml` | `ece65bb86da5970e62a6b293e77e8cb210051396` |
| `src/main/resources/vyper-rules.xml` | `f3d668f134970418a790c6c945971604e1e12e44` |
