#!/usr/bin/env python3
"""
Единая точка входа: GUI или CLI.

Usage examples:
  python3 main.py gui --file geosite.dat
  python3 main.py cli geosite.dat list
  python3 main.py cli geosite.dat show google
"""
from __future__ import annotations

import argparse
import sys

from app import cli
from app.ui import MainWindow


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Geosite / GeoIP editor (GUI + CLI)")
    sub = parser.add_subparsers(dest="mode", required=True)

    gui_p = sub.add_parser("gui", help="Графический интерфейс")
    gui_p.add_argument("--file", help="Файл для автозагрузки")
    gui_p.set_defaults(func=run_gui)

    cli.register_cli(sub)
    return parser


def run_gui(args) -> None:
    MainWindow(initial_path=getattr(args, "file", None)).mainloop()


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
