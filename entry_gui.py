#!/usr/bin/env python3
"""
GUI entrypoint for PyInstaller packaging.
Double-click friendly: no arguments required.
"""
from __future__ import annotations

import pathlib
import traceback

from app.ui import MainWindow


LOG_PATH = pathlib.Path.home() / "Library" / "Logs" / "geodat-gui.log"


def main() -> None:
    try:
        MainWindow().mainloop()
    except Exception:  # noqa: BLE001
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with LOG_PATH.open("a", encoding="utf-8") as f:
            f.write("\n\n=== Crash ===\n")
            traceback.print_exc(file=f)
        raise


if __name__ == "__main__":
    main()
