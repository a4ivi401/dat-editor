#!/usr/bin/env python3
"""
Cross‑platform сборка executables для GUI и CLI (macOS / Linux / Windows).

Требования: Python 3.8+ и установленные пакеты из requirements-build.txt.

Примеры:
  python3 build.py gui
  python3 build.py cli
  python3 build.py all --onefile --dist dist
"""
from __future__ import annotations

import argparse
import pathlib
import subprocess
import sys
from typing import Iterable, List


ROOT = pathlib.Path(__file__).parent.resolve()
ENTRY_GUI = ROOT / "entry_gui.py"
ENTRY_CLI = ROOT / "entry_cli.py"


def run_pyinstaller(
    target: str,
    onefile: bool,
    dist: pathlib.Path,
    work: pathlib.Path,
    mac_app: bool,
    icon: pathlib.Path | None,
    bundle_id: str,
) -> None:
    """
    target: 'cli' | 'gui'
    """
    name = f"geodat-{target}"
    mode_flag = "--windowed" if target == "gui" else "--console"
    entry = ENTRY_GUI if target == "gui" else ENTRY_CLI

    args: List[str] = [
        sys.executable,
        "-m",
        "PyInstaller",
        str(entry),
        "--name",
        name,
        mode_flag,
        "--clean",
        "--noconfirm",
        "--workpath",
        str(work),
        "--distpath",
        str(dist),
        "--hidden-import=tkinter",
    ]
    if target == "gui" and mac_app:
        # For .app bundle we avoid onefile and provide bundle identifier
        args.extend(
            [
                "--onedir",
                "--osx-bundle-identifier",
                bundle_id,
            ]
        )
        onefile = False  # enforce
    if onefile:
        args.append("--onefile")
    if icon:
        args.extend(["--icon", str(icon)])

    subprocess.check_call(args)


def _require_tkinter() -> None:
    try:
        import tkinter  # noqa: F401
    except Exception as exc:  # noqa: BLE001
        raise SystemExit(
            "tkinter не установлен в текущем интерпретаторе Python. "
            "На macOS установите Python с поддержкой Tk (python.org installer) "
            "или `brew install tcl-tk` и пересоберите venv."
        ) from exc


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Build executables for GUI / CLI.")
    parser.add_argument("target", choices=["cli", "gui", "all"], help="Что собирать")
    parser.add_argument("--onefile", action="store_true", default=False, help="Собирать --onefile")
    parser.add_argument("--dist", type=pathlib.Path, default=ROOT / "dist", help="Папка для итоговых бинарников")
    parser.add_argument("--work", type=pathlib.Path, default=ROOT / "build", help="Папка для временных файлов")
    parser.add_argument(
        "--mac-app",
        action="store_true",
        help="(macOS) для GUI собрать .app bundle (игнорирует --onefile для gui)",
    )
    parser.add_argument(
        "--icon",
        type=pathlib.Path,
        help="Путь к .icns (macOS) или .ico (Windows) для иконки приложения",
    )
    parser.add_argument(
        "--bundle-id",
        default="com.geodat.editor",
        help="Bundle identifier для macOS (.app), по умолчанию com.geodat.editor",
    )
    args = parser.parse_args(argv)

    targets: Iterable[str] = ["cli", "gui"] if args.target == "all" else [args.target]

    if args.mac_app and sys.platform != "darwin":
        parser.error("--mac-app доступен только на macOS")
    if "gui" in targets:
        _require_tkinter()

    args.dist.mkdir(parents=True, exist_ok=True)
    args.work.mkdir(parents=True, exist_ok=True)

    for t in targets:
        run_pyinstaller(
            t,
            args.onefile,
            args.dist,
            args.work,
            args.mac_app,
            args.icon,
            args.bundle_id,
        )

    print("Готово. Бинарники в:", args.dist)


if __name__ == "__main__":
    main()
