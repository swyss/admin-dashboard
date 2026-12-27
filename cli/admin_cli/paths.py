"""Project layout. All runtime files of the CLI live in `.run/` (git-ignored)."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

IS_WINDOWS = sys.platform == "win32"


@dataclass(frozen=True)
class ProjectPaths:
    root: Path

    @classmethod
    def discover(cls, start: Path | None = None) -> ProjectPaths:
        """Finds the project root (pyproject.toml + docker/compose.yaml), overridable via ADMIN_PROJECT_ROOT."""
        if override := os.environ.get("ADMIN_PROJECT_ROOT"):
            return cls(Path(override).resolve())
        candidates = [start or Path.cwd(), Path(__file__).resolve()]
        for candidate in candidates:
            for directory in (candidate, *candidate.parents):
                if (directory / "pyproject.toml").is_file() and (directory / "docker" / "compose.yaml").is_file():
                    return cls(directory)
        raise FileNotFoundError("Project root not found (pyproject.toml + docker/compose.yaml)")

    # --- runtime -----------------------------------------------------------------
    @property
    def run_dir(self) -> Path:
        return self.root / ".run"

    @property
    def logs_dir(self) -> Path:
        return self.run_dir / "logs"

    @property
    def state_file(self) -> Path:
        return self.run_dir / "state.json"

    @property
    def lock_file(self) -> Path:
        return self.run_dir / "state.lock"

    def log_file(self, service: str) -> Path:
        return self.logs_dir / f"{service}.log"

    # --- configuration & data ------------------------------------------------------
    @property
    def env_file(self) -> Path:
        return self.root / ".env"

    @property
    def env_example(self) -> Path:
        return self.root / ".env.example"

    @property
    def compose_file(self) -> Path:
        return self.root / "docker" / "compose.yaml"

    @property
    def datastores_dir(self) -> Path:
        return self.root / "docker" / "datastores"

    @property
    def backups_dir(self) -> Path:
        return self.root / "backups"

    # --- frontend --------------------------------------------------------------------
    @property
    def shell_dir(self) -> Path:
        return self.root / "frontend" / "app"

    @property
    def dist_dir(self) -> Path:
        return self.shell_dir / "dist"

    @property
    def node_modules(self) -> Path:
        return self.root / "node_modules"

    @property
    def vite_js(self) -> Path:
        return self.shell_dir / "node_modules" / "vite" / "bin" / "vite.js"

    # --- python ----------------------------------------------------------------------
    @property
    def python(self) -> Path:
        """Interpreter of the project venv (falls back to the running interpreter).

        Layouts: Scripts/python.exe (Windows, python.org), bin/python.exe (MSYS2/MinGW), bin/python (POSIX).
        """
        venv = self.root / ".venv"
        for candidate in ("Scripts/python.exe", "bin/python.exe", "bin/python"):
            if (venv / candidate).is_file():
                return venv / candidate
        return Path(sys.executable)
