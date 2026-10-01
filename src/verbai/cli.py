# verbai — a Haskell-flavored DSL for AI model orchestration.
#
# Copyright 2026 Gerald Enrique Nelson Mc Kenzie
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""verbai command-line interface.

Subcommands:
    run    Execute a .verbai script.
    check  Parse + check a .verbai script without executing.
    fmt    Format a .verbai script (stdout, or --write to file).
    --version  Print the package version and exit.
"""

from __future__ import annotations

import argparse
import sys
from typing import Sequence

from verbai import __version__


def build_parser() -> argparse.ArgumentParser:
    """Construct the top-level argparse parser."""
    parser = argparse.ArgumentParser(
        prog="verbai",
        description="verbai — a Haskell-flavored DSL for AI model orchestration.",
    )
    parser.add_argument(
        "--version",
        action="store_true",
        help="Print the verbai version and exit.",
    )
    subparsers = parser.add_subparsers(dest="command", required=False)

    run = subparsers.add_parser("run", help="Execute a .verbai script.")
    run.add_argument("script", help="Path to the .verbai file to execute.")
    run.add_argument(
        "--provider",
        default="mock",
        help="Default provider to use (default: mock).",
    )

    check = subparsers.add_parser(
        "check",
        help="Parse + check a .verbai script without executing.",
    )
    check.add_argument("script", help="Path to the .verbai file to check.")

    fmt = subparsers.add_parser(
        "fmt", help="Format a .verbai script (canonical whitespace)."
    )
    fmt.add_argument("script", help="Path to the .verbai file to format.")
    fmt.add_argument(
        "--write",
        action="store_true",
        help="Rewrite the file in place instead of printing to stdout.",
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the verbai CLI. Returns the process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.version or args.command is None:
        print(f"verbai {__version__}")
        return 0

    if args.command == "run":
        from verbai.runtime import run_file

        try:
            run_file(args.script, default_provider=args.provider)
        except FileNotFoundError as exc:
            print(f"verbai: {exc}", file=sys.stderr)
            return 1
        except SyntaxError as exc:
            print(f"verbai: parse error: {exc}", file=sys.stderr)
            return 2
        except Exception as exc:  # noqa: BLE001 - surface all runtime errors uniformly
            print(f"verbai: runtime error: {exc}", file=sys.stderr)
            return 1
        return 0

    if args.command == "check":
        from verbai.runtime import check_file

        try:
            check_file(args.script)
        except FileNotFoundError as exc:
            print(f"verbai: {exc}", file=sys.stderr)
            return 1
        except SyntaxError as exc:
            print(f"verbai: parse error: {exc}", file=sys.stderr)
            return 2
        return 0

    if args.command == "fmt":
        from verbai.format import format_file

        try:
            formatted = format_file(args.script)
        except FileNotFoundError as exc:
            print(f"verbai: {exc}", file=sys.stderr)
            return 1
        except SyntaxError as exc:
            print(f"verbai: parse error: {exc}", file=sys.stderr)
            return 2
        if args.write:
            from pathlib import Path

            Path(args.script).write_text(formatted, encoding="utf-8")
        else:
            sys.stdout.write(formatted)
            if not formatted.endswith("\n"):
                sys.stdout.write("\n")
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())