"""Layering rules of the backend, checked on the import statements (no data stores needed)."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

APP_DIR = Path(__file__).resolve().parents[1] / "app"

# Package -> packages it must not import (lower layers never depend on higher ones)
FORBIDDEN = {
    "models": ("app.api", "app.context", "app.services"),
    "core": ("app.api", "app.context", "app.services"),
    "services": ("app.api", "app.context"),
}


def imports(path: Path) -> set[str]:
    """All imported modules, including local and type-checking imports."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.add(node.module)
            found.update(f"{node.module}.{alias.name}" for alias in node.names)
    return found


def within(module: str, package: str) -> bool:
    return module == package or module.startswith(f"{package}.")


@pytest.mark.parametrize("layer", FORBIDDEN)
def test_lower_layers_do_not_import_higher_layers(layer: str) -> None:
    violations = [
        f"{path.relative_to(APP_DIR).as_posix()} imports {module}"
        for path in (APP_DIR / layer).rglob("*.py")
        for module in imports(path)
        if any(within(module, package) for package in FORBIDDEN[layer])
    ]
    assert not violations, "\n".join(sorted(violations))


def test_api_modules_do_not_import_each_other() -> None:
    routers = {p.stem for p in (APP_DIR / "api").glob("*.py")} - {"__init__", "deps"}
    violations = [
        f"api/{path.name} imports {module}"
        for path in (APP_DIR / "api").glob("*.py")
        for module in imports(path)
        if any(within(module, f"app.api.{name}") for name in routers)
    ]
    assert not violations, "\n".join(sorted(violations))
