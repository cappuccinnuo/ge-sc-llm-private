# B2R Stage 2 N3F real-contract retest

[Experiment code](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/dea9f9e8bda377f36739b4cbe458068d54ca6632) · [Previous export](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/0517427d742527270d4ca9f34169838a2b3084cc)

* [MANDO-HGT report](report.md) · Both screens passed = False
* [Real contracts](real.md) · Real line screen passed = True
* [All folds](all_folds.csv) · 1,365 combinations of task, category, fold and arm
* [F1 summary](summary.csv) · [Real results by category](real_by_category.csv)

The archive contains the two reports in Markdown and JSON, all seven category JSON files and the seven original NPZ files including file names, identifiers, positions and scores. The archive also contains the derived tables and checksums. This is the vector test. Model weights and hidden-state caches remain on the experiment host.

## Restore in a clean directory

Download all numbered parts alongside the manifest. Check the ZIP digest against [manifest.json](manifest.json) and verify the extracted files.

~~~bash
cat results.zip.[0-9][0-9][0-9] > results.zip
echo 'e4c9a6b9b3e47c77e8e9c057c03b4e47e79798185d46d9a51d272eb58ac5b6a0  results.zip' | sha256sum -c - && unzip results.zip -d restored && (cd restored && sha256sum -c SHA256SUMS)
~~~
