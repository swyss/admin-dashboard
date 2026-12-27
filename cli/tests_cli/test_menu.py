"""Menu-driven control center: rendering, navigation, confirmations, quitting."""

from __future__ import annotations

import io
from collections.abc import Iterator

import pytest
from admin_cli.menu import ControlMenu
from admin_cli.orchestrator import Orchestrator
from admin_cli.paths import ProjectPaths
from admin_cli.services import ServiceStatus, State
from rich.console import Console


class FakeOrchestrator(Orchestrator):
    def __init__(self, paths: ProjectPaths) -> None:
        super().__init__(paths)
        self.calls: list[str] = []

    def status(self) -> list[ServiceStatus]:
        return [
            ServiceStatus(
                spec, State.RUNNING if spec.key == "backend" else State.STOPPED, "detail", "123", spec.default_port
            )
            for spec in self.catalogue.services
        ]

    def start_all(self, profile: str = "dev") -> None:
        self.calls.append(f"start_all {profile}")
        self.log("success", "gestartet")

    def stop_all(self, *, include_containers: bool = True) -> None:
        self.calls.append(f"stop_all {include_containers}")

    def start(self, key: str, *, backend_mode: str = "dev") -> None:
        self.calls.append(f"start {key} {backend_mode}")

    def restart(self, key: str) -> None:
        self.calls.append(f"restart {key}")


def run_menu(project: ProjectPaths, *answers: str) -> tuple[FakeOrchestrator, str, list[str]]:
    """Runs the menu with scripted answers; returns orchestrator, output and unused answers."""
    orch = FakeOrchestrator(project)
    out = io.StringIO()
    console = Console(file=out, width=140, force_terminal=False, color_system=None)
    queue: Iterator[str] = iter(answers)
    prompts: list[str] = []

    def ask(prompt: str) -> str:
        prompts.append(prompt)
        try:
            return next(queue)
        except StopIteration:
            raise EOFError from None

    ControlMenu(orch, console, ask).run()
    return orch, out.getvalue(), prompts


def test_main_menu_lists_services_and_groups(project: ProjectPaths) -> None:
    _, output, _ = run_menu(project, "q")
    for text in ("System", "Werkzeuge", "Alles starten · Entwicklung", "Nur App stoppen", "5\u20139  Dienst wählen"):
        assert text in output
    lines = output.splitlines()
    for number, label in (("5", "Backend"), ("6", "Frontend"), ("7", "PostgreSQL"), ("8", "Redis"), ("9", "InfluxDB")):
        assert any(line.split()[:2] == [number, label] for line in lines if line.strip())
    assert "Menü schliessen · Dienste laufen weiter" in output


def test_start_all_runs_and_returns_to_menu(project: ProjectPaths) -> None:
    orch, output, prompts = run_menu(project, "1", "", "q")
    assert orch.calls == ["start_all dev"]
    assert "✔ gestartet" in output
    assert sum("Auswahl" in p for p in prompts) == 2  # menu shown again after the action


def test_stop_all_needs_confirmation(project: ProjectPaths) -> None:
    orch, _, _ = run_menu(project, "3", "n", "", "q")
    assert orch.calls == []
    orch, _, _ = run_menu(project, "3", "j", "", "q")
    assert orch.calls == ["stop_all True"]


def test_service_submenu(project: ProjectPaths) -> None:
    orch, output, _ = run_menu(project, "5", "3", "", "6", "", "0", "q")
    assert orch.calls == ["restart backend", "start backend static"]
    assert "FastAPI" in output and "Starten · Produktion" in output


def test_datastore_submenu_has_no_live_log(project: ProjectPaths) -> None:
    _, output, _ = run_menu(project, "8", "0", "q")
    assert "Redis" in output and "Log live verfolgen" not in output


def test_unknown_input_and_end_of_input_close_cleanly(project: ProjectPaths) -> None:
    orch, output, _ = run_menu(project, "xyz")  # then EOF
    assert orch.calls == [] and output.count("Alles starten · Entwicklung") == 2


@pytest.mark.parametrize("answer", ["", "falsch"])
def test_reset_requires_typing_the_name(project: ProjectPaths, answer: str, monkeypatch: pytest.MonkeyPatch) -> None:
    removed: list[str] = []

    def reset_volumes(_self: object, key: str) -> list[str]:
        removed.append(key)
        return []

    monkeypatch.setattr("admin_cli.docker.DockerManager.reset_volumes", reset_volumes)
    monkeypatch.setattr("admin_cli.docker.DockerManager.volumes", lambda self: [])
    monkeypatch.setattr("admin_cli.docker.DockerManager.backups", lambda self: [])
    run_menu(project, "d", "3", "2", answer, "", "0", "q")
    assert removed == []
    run_menu(project, "d", "3", "2", "redis", "", "0", "q")
    assert removed == ["redis"]


def test_config_masks_secrets_until_revealed(project: ProjectPaths) -> None:
    from admin_cli.envfile import read_env, write_env

    orch = FakeOrchestrator(project)
    write_env(project.env_example, project.env_file, orch.datastores)
    secret = read_env(project.env_file)["POSTGRES_PASSWORD"]
    _, hidden, _ = run_menu(project, "k", "0", "q")
    assert secret not in hidden and "••••••" in hidden
    _, shown, _ = run_menu(project, "k", "2", "0", "q")
    assert secret in shown


def test_create_env_from_menu(project: ProjectPaths) -> None:
    _, output, _ = run_menu(project, "k", "1", "", "0", "q")
    assert project.env_file.is_file() and ".env erzeugt" in output
