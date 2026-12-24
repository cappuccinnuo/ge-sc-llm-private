"""Keep the Slither verification command available on the shared source tree."""
from baselines.traditional.shared.cfg_release import (
    COMMIT, PACKAGE_TREE, UPSTREAM, main, verify_import, verify_snapshot,
)

if __name__ == "__main__":
    main()
