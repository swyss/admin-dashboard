"""admin.py: single entry point, selects the project interpreter and installs nothing."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from admin_cli import __version__

from tests_cli.conftest import REPO

FOREIGN = {"VIRTUAL_ENV": "/somewhere/else", "PYTHONPATH": "/somewhere/else"}


def run(python: str, script: Path, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [python, str(script), *args],
        capture_output=True,
        text=True,
        timeout=60,
        env={**os.environ, **(env or {})},
        cwd=Path.home(),  # independent of the current directory
        check=False,
    )


def foreign_python() -> str:
    """An interpreter outside the project environment."""
    base = getattr(sys, "_base_executable", "") or ""
    if not base or Path(base).absolute().is_relative_to((REPO / ".venv").absolute()):
        pytest.skip("no interpreter outside .venv found")
    return base


def test_relaunches_into_project_environment() -> None:
    result = run(foreign_python(), REPO / "admin.py", "--version", env=FOREIGN)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == f"Modular Admin {__version__}"


def test_inside_project_environment_runs_directly() -> None:
    result = run(sys.executable, REPO / "admin.py", "--version")
    assert result.returncode == 0 and __version__ in result.stdout


def test_missing_environment_explains_installation(tmp_path: Path) -> None:
    shutil.copy(REPO / "admin.py", tmp_path / "admin.py")
    result = run(foreign_python(), tmp_path / "admin.py", "status")
    assert result.returncode == 1
    assert "poetry install" in result.stderr and "pnpm install" in result.stderr
    assert not (tmp_path / ".venv").exists()  # nothing was installed


def test_finds_every_venv_layout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """python.org on Windows (Scripts), MSYS2/MinGW Python (bin/python.exe), POSIX (bin/python)."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("admin_launcher", REPO / "admin.py")
    assert spec and spec.loader
    launcher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(launcher)
    monkeypatch.setattr(launcher, "VENV", tmp_path)
    assert launcher._venv_python() is None
    for layout in ("bin/python", "bin/python.exe", "Scripts/python.exe"):  # reverse priority
        (tmp_path / layout).parent.mkdir(exist_ok=True)
        (tmp_path / layout).write_text("")
        assert launcher._venv_python() == tmp_path / layout


@pytest.mark.parametrize("term", ["xterm", ""], ids=["terminal pipe", "plain pipe"])
def test_menu_works_without_a_terminal(term: str) -> None:
    """Pipes (mintty, IDE consoles, CI): the menu renders and closes cleanly at end of input."""
    # Terminal pipes get UTF-8, plain pipes keep the encoding of the platform
    result = subprocess.run(
        [sys.executable, str(REPO / "admin.py")],
        input="",
        capture_output=True,
        encoding="utf-8" if term else None,
        text=True,
        env={**os.environ, "TERM": term, "MSYSTEM": ""},
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "Alles starten" in result.stdout and "Menü geschlossen" in result.stdout
