"""Extract only the benchmark CFG population. Never run Slither detectors."""
import json
import sys
from pathlib import Path


def main():
    from slither.slither import Slither

    # The isolated interpreter needs this checkout's node enumeration function.
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    from baselines.traditional.slither.mando_worker import node_locations

    sample, solc = sys.argv[1:]
    analyzer = Slither(sample, solc=solc, disallow_partial=True)
    nodes = list(node_locations(analyzer.contracts))
    Path("nodes.json").write_text(json.dumps(nodes), encoding="utf-8")


if __name__ == "__main__":
    main()
