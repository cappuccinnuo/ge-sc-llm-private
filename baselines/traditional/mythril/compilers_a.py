"""Prepare the selected dataset and both mandatory Mythril probe compilers."""
from baselines.traditional.shared.solc_batch import main
from .worker import PROBES


if __name__ == "__main__":
    main(PROBES)
