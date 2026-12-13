# cr_pre_v2 | Structural evidence for external corpora (Claude, 2026-11-11)

This read-only survey preceded corpus selection and design of the deterministic layer in revision r2. It examined file structure and source text without compiling the code. None of the surveyed repositories contained a LICENSE file. The proposed use was limited to research and subject to the user's confirmation.

## Sources and revisions

| Corpus | Repository | Commit |
|---|---|---|
| DAppSCAN | github.com/InPlusLab/DAppSCAN (`DAppSCAN-source/contracts`) | 66a56619c44770e05c2db600fa6468115ff0dcd5 |
| SOChecker evaluation snippets | github.com/BugmakerCC/SOChecker (`input` field of `evaluation/RQ1/*.json`) | 5e56d7542ac1f4d81004d05b9375c7042a506b0c |
| Trace dataset | github.com/BugmakerCC/Trace (`datasets/`) | 4260215b5330293db7739d9fadeecf014ef97816 |

## DAppSCAN (`dappscan_stats.py` → `dappscan_stats.json`)

- The 608 project directories contained 21,457 `.sol` files. The survey excluded `node_modules`, although no project contained such a directory.
- Of the 473 projects containing `import`, 405 had at least one import that static resolution within the repository could not resolve, either a package import or a relative path to a missing file.
- Among relative imports, 38,122 resolved and 1,094 had missing targets.
- The most frequent package imports included `@openzeppelin/contracts` (4,783), `@openzeppelin/contracts-ethereum-package` (1,181), other bare paths (1,111), `@openzeppelin/contracts-upgradeable` (668), `openzeppelin-solidity` (597), `@0x/contracts-utils` (523), `@0x/contracts-exchange-libs` (341), `@pancakeswap-libs/pancake-swap-core` (328), `@aragon/os` (198), `@0x/contracts-erc20` (165), `zeppelin-solidity` (154), `@uniswap/v2-core` (130) and `@uniswap/v3-core` (108). The JSON file contains the complete list.
- Of the projects, 606/608 lacked Hardhat, Truffle, Foundry or Brownie configuration files, `package.json` and `remappings.txt`. The survey found only 1 Hardhat configuration, 1 Truffle configuration and 2 `package.json` files.
- Grouping files by the first pragma version yielded 6,552 in 0.5, 5,464 in 0.6, 4,222 in 0.8, 3,503 in 0.4 and 1,542 in 0.7. A further 135 lacked a pragma and 35 could not be parsed. There were 2 files each in 0.9 and 6.0, possibly due to typographical errors pending review in CP3.

## SOChecker evaluation snippets

The files including `evaluation/RQ1/ours.json` contained 897 Stack Overflow snippets in the `input` field. Of these, 656 contained `contract ` or `function `. The remainder included material in other languages, such as the Hardhat JavaScript configuration in the first entry.

## Trace dataset

- `on-chain/` contained 5,000 individual files named by address.
- `repo-level/` contained 83 projects and 3,092 `.sol` files. No Truffle or Hardhat configuration or `package.json` was found within a depth of 3.
- `CVEs/` contained 15 individual files.

## Implications for the design

- Resolving dependencies accounts for most of the work on external corpora. Restricting coverage to OpenZeppelin, as in DAI, is insufficient. The design calls for an offline library index prioritized by import frequency.
- With build configurations largely absent, the module must assemble the import graph, remappings and library sources for project compilation itself. It cannot rely on framework mode in crytic-compile.
- Versions span 0.4–0.8. The original assumption of release series 0.4 and 0.5 applies only to MANDO, so r2 generalizes the version selection rule.
- The 1,094 missing relative imports require separate reporting. A search may locate some targets elsewhere in the project. The remainder require stubs or an agent.
