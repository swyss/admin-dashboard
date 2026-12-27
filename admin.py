#!/usr/bin/env python3
"""Modular Admin: single entry point for the whole application.

    python admin.py            interactive control center
    python admin.py status     status of all services
    python admin.py start      start everything (development)
    python admin.py --help     all commands

Works with any Python 3 on Windows, Linux and macOS. The script only
selects the interpreter: it always runs the control center inside the project
environment (.venv, created by `poetry install`), independent of the current
directory and of any other activated environment. It installs nothing.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
from pathlib import Path

MIN_PYTHON = (3, 12)
ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
# Windows (python.org): Scripts/python.exe; MSYS2/MinGW Python on Windows: bin/python.exe; POSIX: bin/python
VENV_CANDIDATES = ("Scripts/python.exe", "bin/python.exe", "bin/python")
GUARD = "MODULAR_ADMIN_LAUNCHED"
# Variables of other environments that would redirect imports or the interpreter
FOREIGN_ENV = ("VIRTUAL_ENV", "CONDA_PREFIX", "CONDA_DEFAULT_ENV", "PYTHONHOME", "PYTHONPATH")

INSTALL_HINT = """\
Die Python-Umgebung des Projekts fehlt oder ist unvollständig ({venv}).

Einmalige Installation im Projektordner (Details: docs/01-installation.md):
  poetry install
  pnpm install

Danach starten mit:
  python admin.py
"""


def _fail(message: str) -> int:
    sys.stderr.write(message.rstrip() + "\n")
    return 1


def _inside_project_venv() -> bool:
    return os.path.normcase(Path(sys.prefix).resolve()) == os.path.normcase(VENV.resolve())


def _run_control_center(argv: list[str]) -> int:
    if sys.version_info < MIN_PYTHON:
        version = ".".join(map(str, MIN_PYTHON))
        return _fail(f"Die Projekt-Umgebung braucht Python {version} oder neuer (gefunden: {sys.version.split()[0]})")
    os.environ["ADMIN_PROJECT_ROOT"] = str(ROOT)
    try:
        from admin_cli.cli import main
    except ImportError:
        return _fail(INSTALL_HINT.format(venv=VENV))
    return main(argv)


def _venv_python() -> Path | None:
    return next((VENV / c for c in VENV_CANDIDATES if (VENV / c).is_file()), None)


def _relaunch(python: Path, argv: list[str]) -> int:
    """Runs this script again with the interpreter of the project environment."""
    if os.environ.get(GUARD):
        return _fail(f"{python} ist keine gültige Projekt-Umgebung.\n\n" + INSTALL_HINT.format(venv=VENV))
    env = {k: v for k, v in os.environ.items() if k not in FOREIGN_ENV}
    env[GUARD] = "1"
    command = [str(python), str(ROOT / "admin.py"), *argv]
    if os.name != "nt":
        # Replaces this process (signals, exit code, terminal); fixed argument list, no shell
        os.execve(command[0], command, env)  # noqa: S606
    # Windows has no real exec: run as child in the same console; Ctrl+C goes to the child only
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    return subprocess.call(command, env=env)


def main() -> int:
    # The launcher itself runs on any Python 3; the version check applies to .venv
    argv = sys.argv[1:]
    if _inside_project_venv():
        return _run_control_center(argv)
    python = _venv_python()
    if python is None:
        return _fail(INSTALL_HINT.format(venv=VENV))
    return _relaunch(python, argv)


if __name__ == "__main__":
    sys.exit(main())
