"""Read only the source bytes identified by a registered dataset's manifest."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Tuple

from .datasets import ROOT


@dataclass(frozen=True)
class Material:
    path: Path
    sha256: str
    imports: Tuple[int, ...] = ()
    normalize: bool = False

    def read(self):
        data = self.path.read_bytes()
        if self.normalize:
            from hcg.sources.composition import normalize
            data = normalize(data)
        if sha256(data).hexdigest() != self.sha256:
            raise ValueError(f"source SHA-256 mismatch for {self.path}")
        return data


class SourceView:
    """Prefer a complete local category tree. Never mix it with another checkout."""

    def __init__(self, dataset, data_root=None, fetch=False):
        self.dataset = dataset
        parent = Path(data_root) if data_root else ROOT / "baselines" / "datasets"
        self.local = parent / dataset
        self.use_local = data_root is not None or self.local.exists()
        if dataset in ("B", "B2R"):
            from mandohgt import dataset_b
            self.entries = dataset_b.overlay(dataset)["files"]
            self.patched = dataset_b.files_dir(dataset)
            self.upstream = dataset_b.LABEL_ROOT
            if fetch and not self.use_local:
                from hcg.sources import repos
                # Do not switch an existing checkout to another revision.
                names = dataset_b.REPOSITORIES + (("LLMAV",) if dataset == "B2R" else ())
                for name in names:
                    folder = self.upstream / name
                    if folder.exists() and any(folder.iterdir()):
                        head = repos.head(folder)
                        if not (folder / ".git").is_dir() or head not in (None, repos.REPOSITORIES[name][1]):
                            raise ValueError(f"unexpected checkout {folder}, use a new MANDO_DATA_DIR")
                dataset_b.fetch(self.upstream, dataset=dataset)
        elif dataset != "A":
            raise ValueError(f"no source view for {dataset}")

    def resolve(self, category, source):
        path = self.local / category / source.name
        if self.dataset == "A":
            return Material(path if self.use_local else ROOT / source.path, source.sha256)

        entry = self.entries[source.origin]
        if (entry["sha256"], entry["compiler"]) != (source.sha256, source.compiler):
            raise ValueError(f"compiled view changed for {source.origin}")
        imports = tuple(sorted({e["line"] for e in entry["edits"] if e["kind"] == "imports"}))
        if self.use_local:
            return Material(path, source.sha256, imports)
        # Same projection as hcg.compiled.build.assemble, without writing a source tree.
        if "file" in entry:
            return Material(self.patched / entry["file"], source.sha256, imports)
        from hcg.sources.english_paths import upstream_path
        return Material(self.upstream / upstream_path(source.origin), source.sha256,
                        imports, normalize=True)
