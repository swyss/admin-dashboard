"""Frontend module scaffolding (python admin.py module new)."""

from __future__ import annotations

import json
import shutil

import pytest
from admin_cli.paths import ProjectPaths
from admin_cli.scaffold import ScaffoldError, create_module

from tests_cli.conftest import REPO


@pytest.fixture
def frontend(project: ProjectPaths) -> ProjectPaths:
    """Copies only the files the scaffolder reads or changes."""
    for relative in (
        "frontend/modules/m00-dashboard/package.json",
        "frontend/modules/m00-dashboard/tsconfig.json",
        "frontend/app/package.json",
        "frontend/app/src/modules.ts",
    ):
        target = project.root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / relative, target)
    for folder in ("m01-showcase", "m02-home"):
        (project.root / "frontend/modules" / folder).mkdir()
    return project


def test_creates_and_registers_module(frontend: ProjectPaths) -> None:
    created = create_module(frontend, "energy-report", "mdi-file-chart", order=7)
    assert created.folder.name == "m03-energy-report" and created.package == "@app/module-energy-report"

    package = json.loads((created.folder / "package.json").read_text(encoding="utf-8"))
    assert package["name"] == "@app/module-energy-report"
    assert package["dependencies"]["@app/core"] == "workspace:*"
    index = (created.folder / "src/index.ts").read_text(encoding="utf-8")
    assert "id: 'energy-report'" in index and "order: 7" in index and "EnergyReportView.vue" in index
    view = (created.folder / "src/views/EnergyReportView.vue").read_text(encoding="utf-8")
    assert "{{ t('energy-report.title') }}" in view

    shell = json.loads((frontend.root / "frontend/app/package.json").read_text(encoding="utf-8"))
    assert shell["dependencies"]["@app/module-energy-report"] == "workspace:*"
    assert list(shell["dependencies"]) == sorted(shell["dependencies"])
    registry = (frontend.root / "frontend/app/src/modules.ts").read_text(encoding="utf-8")
    assert "import energyReport from '@app/module-energy-report'\n// @module-imports" in registry
    assert "  energyReport,\n  // @module-list" in registry


def test_rejects_invalid_or_duplicate_ids(frontend: ProjectPaths) -> None:
    for bad in ("Reports", "x", "9reports", "../evil", "a" * 50, "reports-", "a--b", "x-1", "new", "process"):
        with pytest.raises(ScaffoldError, match="Modul-ID"):
            create_module(frontend, bad)
    with pytest.raises(ScaffoldError, match="Icon"):
        create_module(frontend, "reports", icon="javascript:alert(1)")
    with pytest.raises(ScaffoldError, match="existiert bereits"):
        create_module(frontend, "home")


def test_missing_markers_are_reported(frontend: ProjectPaths) -> None:
    registry = frontend.root / "frontend/app/src/modules.ts"
    registry.write_text(registry.read_text(encoding="utf-8").replace("// @module-list", ""), encoding="utf-8")
    with pytest.raises(ScaffoldError, match="Markierungen"):
        create_module(frontend, "reports")
    assert not (frontend.root / "frontend/modules/m03-reports").exists()
