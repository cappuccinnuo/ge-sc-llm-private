# B2R Stage 2 N3F worst-function retest

[Experiment code](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/2cafb28c4bb721fad6e6adca1cda90c1d0af4d63) · [Previous export](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/717d30648337bde1e0a7233b14fae4ccd2499ea0)

* [MANDO-HGT report](report.md) · Both screens passed = False
* [Real contracts](real.md) · Real line screen passed = True
* [All folds](all_folds.csv) · 1,575 combinations of task, category, fold and arm
* [F1 summary](summary.csv) · [Real line results by category](real_by_category.csv)
* [Contract source panels](contract_sources.csv) · [Paired AUC differences](contract_auc_pairs.csv)

The MANDO-HGT tables use seven categories for both tasks. The extra contract panels cover seven on DAppSCAN and six on LLMAV. Front running has one positive and one negative on LLMAV.

The archive contains the two reports in Markdown and JSON, all seven category JSON files and the seven original NPZ files including file names, identifiers, positions and scores. The archive also contains the derived tables and checksums. This is the vector test. Model weights and hidden-state caches remain on the experiment host.

## Restore in a clean directory

Download all numbered parts alongside the manifest. Check the ZIP digest against [manifest.json](manifest.json) and verify the extracted files.

~~~bash
cat results.zip.[0-9][0-9][0-9] > results.zip
echo 'c64b84ec64dc15b80a8fd2165e9d89a6f6dbde14bf60593f741833201a60d75b  results.zip' | sha256sum -c - && unzip results.zip -d restored && (cd restored && sha256sum -c SHA256SUMS)
~~~
