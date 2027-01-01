# Is Qwen's function vector worth it inside the attention network?

## Why this run

Qwen beat whole-function GraphCodeBERT by 2.54 points on contracts, but with the older contract readout (graph score plus worst function score). The `attention` network was only ever fitted with Qwen. Before adding a gate on Qwen's message, we need to know whether Qwen helps in this network at all.

Only the function vector changes. Network, folds, schedule, seeds and scoring are those of the finished `attention` fits, which serve as the reference and are not fitted again.

| Version | Function vector | Question |
|---|---|---|
| `attention` (finished) | Qwen, correct function | reference |
| `gcb` | GraphCodeBERT, whole function | Is it Qwen, or any model that reads the whole function? |
| `swapped` | Qwen, functions of other contracts | Is it information, or only a larger input? |
| `none` | none | What does the graph alone reach with this readout? |

These are 3 x 7 categories x 5 folds = **105 fits** for one seed.

Two versions run only when named in `VERSIONS` (35 fits each per seed):

* `shuffled` moves Qwen's vectors between the functions of one contract. It is not part of the contract rule. The contract still sees its own vectors and pools over its functions, so a tie would not show that Qwen is useless.
* `present` keeps Qwen's vectors and changes the first graph layer. Today it averages over every relation type of a node type, and absent ones count as zeros. `present` averages over the relations that reach the node. In a sample of 47 graphs a statement had 3.8 such relations, and `holds` got about 4% of the average.

In `swapped`, training functions exchange vectors across split groups, each used once. Held-out functions receive vectors of training functions. No function gets a vector from its own split group, also when B2R's folds hold copies of one contract on both sides.

## Rule, fixed before the fits

Contracts, Buggy-F1 as in MANDO-HGT (best two of five folds):

* **STOP** if Qwen is less than 1 point above `gcb` or above `swapped`. Then a new gate for Qwen is not worth building.
* **PASS** if it is at least 1 point above both and both 95% intervals lie above zero.
* **UNCLEAR** otherwise. Run seeds 2 and 3, which use the finished seed 2 and 3 references.

One seed is enough for STOP or PASS. In the finished runs the differences moved by 0.3 to 0.6 points between seeds, while the interval of about +-2.3 points comes from which contracts are in the data. Three seeds narrow it only to about +-1.9.

`present` has its own rule: above today's average on contracts and at most 0.5 points lower on lines. Lines, DAppSCAN and LLMAV are reported for every version but do not decide.

## Run

On the AutoDL machine that holds `/root/autodl-tmp/n3f-trained`, install with `docker/n3f_source_api.py` (it reuses that folder and downloads two files), then:

```bash
cd /root/autodl-tmp/n3f-source
bash run.sh check
bash run.sh run
```

`check` verifies the 35 reference fits, both readers' vectors and the swap before any training. `run` checks, trains what is missing and writes the report. After an interruption, repeat it. Later options:

```bash
SEEDS=1,2,3 bash run.sh run                # only after UNCLEAR
VERSIONS=present bash run.sh run           # the averaging fix alone, 35 fits
```

In a full checkout use `bash docker/stage2_n3f_source.sh check|train|report|run` with the same variables. Workers are chosen from the timing profile of the earlier attention runs when it is still valid, otherwise it is measured again.

## Output

`$B2R_HOME/semgraph-stage2-n3f/source/7b-aliased-original-main/`: `source-seeds-1.md` (read this first), the same report as JSON, and every held-out score in `scores-source-seeds-1/`. A report covers the versions named in `VERSIONS`. A selection other than the default is added to the file name.
