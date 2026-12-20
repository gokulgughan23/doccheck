"""Command-line entry point: `doccheck docs/`."""

import argparse
import sys
from pathlib import Path

from .core import check_paths


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="doccheck",
        description="Find broken Python examples in Markdown docs, without running them.",
    )
    parser.add_argument("paths", nargs="+", type=Path, help="Markdown files or folders to check")
    parser.add_argument(
        "--ignore",
        action="append",
        default=[],
        metavar="NAME",
        help="a name to never report, e.g. a placeholder like output_dir (can be repeated)",
    )
    args = parser.parse_args()

    problems, checked, skipped = check_paths(args.paths, set(args.ignore))
    for p in problems:
        print(f"{p.path}:{p.line}: {p.message}")
    print(f"\n{len(problems)} problem(s) found in {checked} code block(s) ({skipped} skipped: excerpts or not valid Python)")
    return 1 if problems else 0  # exit code 1 lets CI fail the build


if __name__ == "__main__":
    sys.exit(main())