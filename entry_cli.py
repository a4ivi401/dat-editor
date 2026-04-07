#!/usr/bin/env python3
"""
CLI entrypoint for PyInstaller packaging.
"""
from __future__ import annotations

import sys

from app import cli
from main import build_parser


def main() -> None:
    # Reuse parser but force mode=cli automatically.
    parser = build_parser()
    # inject 'cli' if missing
    argv = sys.argv[1:]
    if not argv or argv[0] != "cli":
        argv = ["cli"] + argv
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
