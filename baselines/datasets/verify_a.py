"""Verify the shared Dataset A snapshot without running an analyzer."""
from pathlib import Path

from baselines.common.datasets import ROOT
from baselines.common.inputs import Benchmark
from baselines.common.sources import SourceView

FROZEN_SPLIT = "ca1a38d47efc1451978a10b9dd0b59086d2ae3097687d543749e94780428e8f2"


def verify():
    benchmark = Benchmark("A")
    summary = benchmark.verify()
    if benchmark.global_sha256 != FROZEN_SPLIT:
        raise ValueError("Dataset A metadata or file_kfold5 assignment changed")
    view = SourceView("A")
    paths = set()
    for category, sources in benchmark.data.sources.items():
        for source in sources.values():
            expected = Path("baselines/datasets/A") / category / source.name
            material = view.resolve(category, source)
            if Path(source.path) != expected or material.path != ROOT / expected:
                raise ValueError(f"unexpected registered path for {expected}")
            material.read()  # Verify the raw bytes against the reference manifest.
            paths.add(material.path)
    if len(paths) != 846 or paths != set(view.local.glob("*/*.sol")):
        raise ValueError("Dataset A source inventory differs from the reference")
    print(summary)
    print(f"A_SOURCE_OK verified={len(paths)}/846 split={benchmark.global_sha256}")


if __name__ == "__main__":
    verify()
