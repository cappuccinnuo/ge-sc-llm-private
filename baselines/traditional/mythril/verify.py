"""Verify the exact release and exercise two fixed synthetic inputs."""
import argparse
from baselines.traditional.slither import tool as slither
from . import tool


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="fetch missing pinned probe compilers")
    args = parser.parse_args()
    runtime = tool.environment(tool.NATIVE)
    slither.environment()
    print(f"MYTHRIL_OK modules={len(runtime['modules'])} package_sha256={runtime['package_sha256']}")
    tool.smoke(tool.NATIVE, fetch=args.fetch, nodes=True)


if __name__ == "__main__":
    main()
