from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from admin_cli.datastores import Datastore, load_datastores
from admin_cli.paths import ProjectPaths

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture
def project(tmp_path: Path) -> ProjectPaths:
    """Minimal project tree in a temp dir (docker folder with all data stores + env template)."""
    shutil.copytree(REPO / "docker", tmp_path / "docker")
    shutil.copy(REPO / ".env.example", tmp_path / ".env.example")
    (tmp_path / "pyproject.toml").write_text("[project]\nname='x'\n")
    return ProjectPaths(tmp_path)


@pytest.fixture
def stores(project: ProjectPaths) -> tuple[Datastore, ...]:
    return load_datastores(project.datastores_dir)
