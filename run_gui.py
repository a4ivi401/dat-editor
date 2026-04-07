#!/usr/bin/env python3
"""
Launch the Tkinter GUI for geosite/geoip editing.
"""
from __future__ import annotations

import argparse

from app.ui import MainWindow


def main() -> None:
    parser = argparse.ArgumentParser(description="GUI editor for geosite.dat / geoip.dat")
    parser.add_argument("--file", help="Открыть файл сразу")
    args = parser.parse_args()

    MainWindow(initial_path=args.file).mainloop()


if __name__ == "__main__":
    main()
