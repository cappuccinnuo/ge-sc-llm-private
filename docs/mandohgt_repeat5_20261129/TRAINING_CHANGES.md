# Training changes and issues

## Authorized scope and parameters

The user requested execution of Claude's branch workflow for comparison with earlier local results. The command-line setting --repeat 5 replaced the default of 20. The user subsequently specified the existing mando environment and requested installation of missing dependencies. All other branch defaults were retained. Training, model, labeling and dataset source code remained unchanged.

## Environment

- The missing libgraphviz-dev package was installed as root in WSL using the apt command specified by the user. The system already had build-essential.
- At the user's request, setup.sh cu111 for the new environment was stopped during the PyTorch download. No experiments ran in that environment.
- The original mando environment used Python 3.7.12, torch 1.8.1+cu111 and DGL 0.6.1.
- The additions were pygraphviz 1.7, py-solc 3.2.0 and semantic-version 2.10.0. See mando_package_changes.json. No existing package was upgraded or downgraded.
- A pip download encountered SSL EOF and succeeded after pip's built-in retry. The final exit code was 0. Complete logs were retained.
- Adding the dependencies resolved the earlier ModuleNotFoundError: No module named pygraphviz/solc. Entry-point imports passed verification.

## Limits of comparison

- Claude's authors labels differ from the earlier local A configuration. They use category-specific SolidiFI files but retain the last SmartBugs record for each repeated filename. Local B merges records and filters by the current category.
- The latest local run constrained OneCycle to the bounds reported in the paper. Claude retained the scheduler defaults. Contract training starts at 0.0004, peaks at 0.01 and has a scheduled minimum of 4e-8. Node training starts at 0.0002, peaks at 0.005 and has a minimum of 2e-8. These settings were retained.
- Both implementations currently use the authors' .tolist() operation, which interrupts gradient propagation through pooling.
- The five-run mean and the single local run with seed=1 provide a descriptive comparison. Differences in labels, learning rates, splits and run counts preclude attributing score differences to any single factor.
- The authors' splits and duplicate samples were retained. These results cannot establish generalization after deduplication.
- Python and some dependencies differ from Claude's newly created 3.8 environment. Acceptance depends on verify after actual graph construction. Package-level equivalence is not claimed.

## Reuse of cached original inputs

The partial clone from the original fetch was retrieving missing objects individually. The local ge-sc-transformer repository contained all 1256 required blobs from the same author commit f791a855, with 0 missing. Git pack-objects/index-pack transferred these committed objects into the new checkout's object database. No working-tree edits, previously generated graphs or prior weights were copied. Claude's fetch source remained unchanged. The original fetch continued through checkout and compiler hash verification. See git_object_cache_reuse.json.

Compiler cache: Each existing or copied binary was checked against the SHA256 digest specified in Claude's config.py. All 20/20 passed. Reuse was limited to original inputs and cached tools. Claude's original generator built fresh graphs and the models were initialized from scratch.

---

English translation by Codex, 2026-12-13. The entries above describe historical work. This translation does not change the experiments, training code or measured results.
