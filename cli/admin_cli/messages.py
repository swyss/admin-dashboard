"""Bilingual messages for CLI (English/German)."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

Locale = Literal["en", "de"]


class MessageKey(StrEnum):
    """Message identifiers for type-safe access."""

    # Main menu items
    START_ALL_DEV = "start_all_dev"
    START_ALL_PROD = "start_all_prod"
    STOP_ALL = "stop_all"
    STOP_ALL_NO_CONTAINERS = "stop_all_no_containers"
    OPEN_APP = "open_app"
    LOGS = "logs"
    BACKUP = "backup"
    RESTORE = "restore"
    UPDATE = "update"
    SETUP_ENV = "setup_env"
    TESTS = "tests"
    BUILD = "build"
    CLOSE_MENU = "close_menu"

    # Hints/descriptions
    HINT_START_DEV = "hint_start_dev"
    HINT_START_PROD = "hint_start_prod"
    HINT_STOP_ALL = "hint_stop_all"
    HINT_STOP_NO_CONTAINERS = "hint_stop_no_containers"
    HINT_OPEN_APP = "hint_open_app"
    HINT_LOGS = "hint_logs"
    HINT_BACKUP = "hint_backup"
    HINT_RESTORE = "hint_restore"
    HINT_UPDATE = "hint_update"
    HINT_SETUP_ENV = "hint_setup_env"
    HINT_TESTS = "hint_tests"
    HINT_BUILD = "hint_build"

    # Status messages
    RUNNING_SERVICES = "running_services"
    SERVICES_STARTED = "services_started"
    SERVICES_STOPPED = "services_stopped"
    SERVICE_NOT_AVAILABLE = "service_not_available"
    DB_CONTAINER_UNREACHABLE = "db_container_unreachable"
    CONFIG_ERROR = "config_error"
    CHECK_ENV = "check_env"
    DOCKER_REQUIRED = "docker_required"
    PORT_IN_USE = "port_in_use"
    DOCKER_AVAILABLE = "docker_available"
    ENV_MISSING = "env_missing"
    DOCKER_NOT_FOUND = "docker_not_found"

    # Operation messages
    STARTING_CONTAINERS = "starting_containers"
    CONTAINER_START_FAILED = "container_start_failed"
    CONTAINER_START_TIMEOUT = "container_start_timeout"
    CONTAINER_NOT_STARTING = "container_not_starting"
    STOPPING_CONTAINERS = "stopping_containers"
    CONTAINER_STOPPED = "container_stopped"
    BACKEND_RUNNING = "backend_running"
    BACKEND_PORT_IN_USE = "backend_port_in_use"
    NO_FRONTEND_BUILD = "no_frontend_build"
    STARTING_BACKEND = "starting_backend"
    STARTING_BACKEND_MODE = "starting_backend_mode"
    DEPENDENCIES_STARTING = "dependencies_starting"
    CONTAINER_UNREACHABLE = "container_unreachable"
    BACKEND_NOT_RESPONDING = "backend_not_responding"
    NODE_NOT_FOUND = "node_not_found"
    FRONTEND_DEPENDENCIES_MISSING = "frontend_dependencies_missing"
    FRONTEND_PORT_IN_USE = "frontend_port_in_use"
    BACKEND_NOT_RUNNING = "backend_not_running"
    STARTING_FRONTEND = "starting_frontend"
    FRONTEND_NOT_RESPONDING = "frontend_not_responding"
    SERVICE_NOT_RUNNING = "service_not_running"
    STOPPING_SERVICE = "stopping_service"
    RESTARTING_SERVICE = "restarting_service"
    STARTING_SYSTEM = "starting_system"
    SYSTEM_RUNNING = "system_running"
    STOPPING_SYSTEM = "stopping_system"
    SYSTEM_STOPPED = "system_stopped"
    TASK_FAILED = "task_failed"
    TASK_SUCCEEDED = "task_succeeded"
    PNPM_NOT_FOUND = "pnpm_not_found"
    TEST_DATABASES_PREPARED = "test_databases_prepared"
    PREPARING_TEST_DATABASE = "preparing_test_database"
    E2E_NEEDS_PORTS = "e2e_needs_ports"

    # Status labels
    BUILD_SERVED_BY_BACKEND = "build_served_by_backend"
    PORT_IN_USE_NOT_CLI = "port_in_use_not_cli"
    MODE_LABEL = "mode_label"
    WAITING_FOR_HEALTH = "waiting_for_health"
    HOT_RELOAD_BACKEND = "hot_reload_backend"
    PRODUCTION = "production"
    DEVELOPMENT = "development"
    NOT_CREATED = "not_created"
    FRONTEND_RUNNING_API_WILL_FAIL = "frontend_running_api_will_fail"

    # Docker errors
    TIMEOUT = "timeout"
    INVALID_BACKUP_FILE = "invalid_backup_file"
    FRONTEND_RUNNING = "frontend_running"
    BACKEND_READY = "backend_ready"
    FRONTEND_READY = "frontend_ready"
    SERVICE_STOPPED = "service_stopped"
    CHECK_LOG = "check_log"
    NO_BACKUP_CAPABLE_DB = "no_backup_capable_db"
    APP_NOT_RUNNING = "app_not_running"
    INVALID_SECRET_LENGTH = "invalid_secret_length"
    INVALID_PORT_ENV_NAME = "invalid_port_env_name"
    INVALID_ENV_VAR_NAME = "invalid_env_var_name"
    INVALID_ICON = "invalid_icon"

    # Submenu items
    SERVICE_START = "service_start"
    SERVICE_STOP = "service_stop"
    SERVICE_RESTART = "service_restart"
    SERVICE_LOGS = "service_logs"
    SERVICE_OPEN = "service_open"
    BACK = "back"

    # Other
    CLOSE_TO_SAVE = "close_to_save"
    PRESS_ENTER = "press_enter"
    ENTER_CHOICE = "enter_choice"
    CONFIRM_ACTION = "confirm_action"
    YES = "yes"
    NO = "no"
    CANCELLED = "cancelled"


MESSAGES: dict[Locale, dict[MessageKey | str, str]] = {
    "en": {
        # Main menu items
        MessageKey.START_ALL_DEV: "Start all · Development",
        MessageKey.START_ALL_PROD: "Start all · Production",
        MessageKey.STOP_ALL: "Stop all",
        MessageKey.STOP_ALL_NO_CONTAINERS: "Stop app only",
        MessageKey.OPEN_APP: "Open app in browser",
        MessageKey.LOGS: "View logs",
        MessageKey.BACKUP: "Create backup",
        MessageKey.RESTORE: "Restore from backup",
        MessageKey.UPDATE: "Update system",
        MessageKey.SETUP_ENV: "Setup configuration",
        MessageKey.TESTS: "Run tests",
        MessageKey.BUILD: "Build frontend",
        MessageKey.CLOSE_MENU: "Close menu (q)",
        # Hints/descriptions
        MessageKey.HINT_START_DEV: "Databases, Backend, Vite dev server",
        MessageKey.HINT_START_PROD: "Build, Backend serves frontend",
        MessageKey.HINT_STOP_ALL: "Data is preserved",
        MessageKey.HINT_STOP_NO_CONTAINERS: "Databases keep running",
        MessageKey.HINT_OPEN_APP: "Opens http://localhost:5173",
        MessageKey.HINT_LOGS: "Live logs of selected service",
        MessageKey.HINT_BACKUP: "Database and Git repository backup",
        MessageKey.HINT_RESTORE: "Restore from previous backup",
        MessageKey.HINT_UPDATE: "Update project dependencies",
        MessageKey.HINT_SETUP_ENV: "Create/regenerate .env file",
        MessageKey.HINT_TESTS: "Run all test suites (Python, Unit, E2E)",
        MessageKey.HINT_BUILD: "Frontend production build",
        # Status messages
        MessageKey.RUNNING_SERVICES: "Running services found",
        MessageKey.SERVICES_STARTED: "Services started",
        MessageKey.SERVICES_STOPPED: "Services stopped",
        MessageKey.SERVICE_NOT_AVAILABLE: "Service not available",
        MessageKey.DB_CONTAINER_UNREACHABLE: "Database container unreachable",
        MessageKey.CONFIG_ERROR: "Configuration error (check .env: run 'python admin.py setup' or Setup › Create .env)",
        MessageKey.CHECK_ENV: "check .env",
        MessageKey.DOCKER_REQUIRED: "Docker daemon not running",
        MessageKey.PORT_IN_USE: "Port already in use",
        MessageKey.DOCKER_AVAILABLE: "Docker available",
        MessageKey.ENV_MISSING: ".env missing: python admin.py setup (GUI: Setup › Create .env)",
        MessageKey.DOCKER_NOT_FOUND: "docker not found",

        # Operation messages
        MessageKey.STARTING_CONTAINERS: "Starting containers",
        MessageKey.CONTAINER_START_FAILED: "Container start failed",
        MessageKey.CONTAINER_START_TIMEOUT: "Timeout waiting for containers",
        MessageKey.CONTAINER_NOT_STARTING: "not starting",
        MessageKey.STOPPING_CONTAINERS: "Stopping containers",
        MessageKey.CONTAINER_STOPPED: "Containers stopped",
        MessageKey.BACKEND_RUNNING: "Backend already running",
        MessageKey.BACKEND_PORT_IN_USE: "Port already in use. Stop other process or change PORT in .env",
        MessageKey.NO_FRONTEND_BUILD: "No frontend build, building first…",
        MessageKey.STARTING_BACKEND: "Starting backend",
        MessageKey.STARTING_BACKEND_MODE: "Starting backend (Production)",
        MessageKey.DEPENDENCIES_STARTING: "Starting dependencies",
        MessageKey.CONTAINER_UNREACHABLE: "Database containers not available, Docker not running",
        MessageKey.BACKEND_NOT_RESPONDING: "Backend not responding (timeout). Check log.",
        MessageKey.NODE_NOT_FOUND: "Node.js not found (install Node ≥ 22)",
        MessageKey.FRONTEND_DEPENDENCIES_MISSING: "Frontend dependencies missing: pnpm install (docs/01-installation.md)",
        MessageKey.FRONTEND_PORT_IN_USE: "Port already in use (change FRONTEND_PORT in .env)",
        MessageKey.BACKEND_NOT_RUNNING: "Backend not running. Frontend starts, but API calls will fail",
        MessageKey.STARTING_FRONTEND: "Starting frontend (Vite) on port",
        MessageKey.FRONTEND_NOT_RESPONDING: "Frontend not responding (timeout). Check log.",
        MessageKey.SERVICE_NOT_RUNNING: "not running",
        MessageKey.STOPPING_SERVICE: "Stopping",
        MessageKey.RESTARTING_SERVICE: "Restarting",
        MessageKey.STARTING_SYSTEM: "Starting system",
        MessageKey.SYSTEM_RUNNING: "System running",
        MessageKey.STOPPING_SYSTEM: "Stopping system",
        MessageKey.SYSTEM_STOPPED: "Everything stopped",
        MessageKey.TASK_FAILED: "failed (exit code",
        MessageKey.TASK_SUCCEEDED: "successful",
        MessageKey.PNPM_NOT_FOUND: "pnpm not found (corepack enable)",
        MessageKey.TEST_DATABASES_PREPARED: "Test databases prepared",
        MessageKey.PREPARING_TEST_DATABASE: "Preparing test database",
        MessageKey.E2E_NEEDS_PORTS: "E2E tests need Backend/Frontend ports: stop app first",

        # Status labels
        MessageKey.BUILD_SERVED_BY_BACKEND: "Build served by backend",
        MessageKey.PORT_IN_USE_NOT_CLI: "Port in use (not started via CLI)",
        MessageKey.MODE_LABEL: "mode",
        MessageKey.WAITING_FOR_HEALTH: "waiting for /health",
        MessageKey.HOT_RELOAD_BACKEND: "Hot Reload, /api → Backend",
        MessageKey.PRODUCTION: "Production",
        MessageKey.DEVELOPMENT: "Development",
        MessageKey.NOT_CREATED: "not created",
        MessageKey.FRONTEND_RUNNING_API_WILL_FAIL: "Frontend running, API calls will fail",

        # Docker errors
        MessageKey.TIMEOUT: "Timeout",
        MessageKey.INVALID_BACKUP_FILE: "Invalid backup file",
        MessageKey.FRONTEND_RUNNING: "Frontend already running",
        MessageKey.BACKEND_READY: "Backend ready",
        MessageKey.FRONTEND_READY: "Frontend ready",
        MessageKey.SERVICE_STOPPED: "Service stopped",
        MessageKey.CHECK_LOG: "Check log.",
        MessageKey.NO_BACKUP_CAPABLE_DB: "No database with backup support",
        MessageKey.APP_NOT_RUNNING: "Application not running (option 1 starts it)",
        MessageKey.INVALID_SECRET_LENGTH: "Secret needs length",
        MessageKey.INVALID_PORT_ENV_NAME: "is not a valid variable name",
        MessageKey.INVALID_ENV_VAR_NAME: "is not a valid variable name",
        MessageKey.INVALID_ICON: "Invalid icon, expected e.g. mdi-file-chart",
        # Submenu items
        MessageKey.SERVICE_START: "Start",
        MessageKey.SERVICE_STOP: "Stop",
        MessageKey.SERVICE_RESTART: "Restart",
        MessageKey.SERVICE_LOGS: "View logs",
        MessageKey.SERVICE_OPEN: "Open in browser",
        MessageKey.BACK: "Back",
        # Other
        MessageKey.CLOSE_TO_SAVE: "Close to save",
        MessageKey.PRESS_ENTER: "Press Enter to continue...",
        MessageKey.ENTER_CHOICE: "Enter choice",
        MessageKey.CONFIRM_ACTION: "Confirm action",
        MessageKey.YES: "Yes",
        MessageKey.NO: "No",
        MessageKey.CANCELLED: "Cancelled",
    },
    "de": {
        # Main menu items
        MessageKey.START_ALL_DEV: "Alles starten · Entwicklung",
        MessageKey.START_ALL_PROD: "Alles starten · Produktion",
        MessageKey.STOP_ALL: "Alles stoppen",
        MessageKey.STOP_ALL_NO_CONTAINERS: "Nur App stoppen",
        MessageKey.OPEN_APP: "Anwendung im Browser öffnen",
        MessageKey.LOGS: "Protokoll ansehen",
        MessageKey.BACKUP: "Sicherung erstellen",
        MessageKey.RESTORE: "Aus Sicherung wiederherstellen",
        MessageKey.UPDATE: "System aktualisieren",
        MessageKey.SETUP_ENV: "Konfiguration einrichten",
        MessageKey.TESTS: "Tests ausführen",
        MessageKey.BUILD: "Frontend erstellen",
        MessageKey.CLOSE_MENU: "Menü schliessen (q)",
        # Hints/descriptions
        MessageKey.HINT_START_DEV: "Datenbanken, Backend, Vite",
        MessageKey.HINT_START_PROD: "Build, Backend liefert aus",
        MessageKey.HINT_STOP_ALL: "Daten bleiben erhalten",
        MessageKey.HINT_STOP_NO_CONTAINERS: "Datenbanken laufen weiter",
        MessageKey.HINT_OPEN_APP: "Öffnet http://localhost:5173",
        MessageKey.HINT_LOGS: "Live-Protokoll des Dienstes",
        MessageKey.HINT_BACKUP: "Datenbank- und Git-Sicherung",
        MessageKey.HINT_RESTORE: "Aus vorheriger Sicherung wiederherstellen",
        MessageKey.HINT_UPDATE: "Projekt-Abhängigkeiten aktualisieren",
        MessageKey.HINT_SETUP_ENV: ".env-Datei erstellen/erneuern",
        MessageKey.HINT_TESTS: "Alle Test-Suites ausführen (Python, Unit, E2E)",
        MessageKey.HINT_BUILD: "Frontend-Produktionsbuild",
        # Status messages
        MessageKey.RUNNING_SERVICES: "Laufende Dienste gefunden",
        MessageKey.SERVICES_STARTED: "Dienste gestartet",
        MessageKey.SERVICES_STOPPED: "Dienste gestoppt",
        MessageKey.SERVICE_NOT_AVAILABLE: "Dienst nicht verfügbar",
        MessageKey.DB_CONTAINER_UNREACHABLE: "Datenbank-Container nicht erreichbar",
        MessageKey.CONFIG_ERROR: "Konfigurationsfehler (.env prüfen: python admin.py setup oder Setup › .env erzeugen)",
        MessageKey.CHECK_ENV: ".env prüfen",
        MessageKey.DOCKER_REQUIRED: "Docker-Daemon läuft nicht",
        MessageKey.PORT_IN_USE: "Port wird bereits verwendet",
        MessageKey.DOCKER_AVAILABLE: "Docker verfügbar",
        MessageKey.ENV_MISSING: ".env fehlt: python admin.py setup (Oberfläche: Setup › .env erzeugen)",
        MessageKey.DOCKER_NOT_FOUND: "docker nicht gefunden",

        # Operation messages
        MessageKey.STARTING_CONTAINERS: "Starte Container",
        MessageKey.CONTAINER_START_FAILED: "Container-Start fehlgeschlagen",
        MessageKey.CONTAINER_START_TIMEOUT: "Zeitüberschreitung beim Warten auf Container",
        MessageKey.CONTAINER_NOT_STARTING: "startet nicht",
        MessageKey.STOPPING_CONTAINERS: "Stoppe Container",
        MessageKey.CONTAINER_STOPPED: "Container gestoppt",
        MessageKey.BACKEND_RUNNING: "Backend läuft bereits",
        MessageKey.BACKEND_PORT_IN_USE: "Port ist belegt. Anderen Prozess beenden oder PORT in .env ändern",
        MessageKey.NO_FRONTEND_BUILD: "Kein Frontend-Build vorhanden, baue zuerst …",
        MessageKey.STARTING_BACKEND: "Starte Backend",
        MessageKey.STARTING_BACKEND_MODE: "Starte Backend (Produktion)",
        MessageKey.DEPENDENCIES_STARTING: "Abhängigkeiten werden gestartet",
        MessageKey.CONTAINER_UNREACHABLE: "Datenbank-Container nicht verfügbar, Docker läuft nicht",
        MessageKey.BACKEND_NOT_RESPONDING: "Backend antwortet nicht (Zeitüberschreitung). Log prüfen.",
        MessageKey.NODE_NOT_FOUND: "Node.js nicht gefunden (Node ≥ 22 installieren)",
        MessageKey.FRONTEND_DEPENDENCIES_MISSING: "Frontend-Abhängigkeiten fehlen: pnpm install (docs/01-installation.md)",
        MessageKey.FRONTEND_PORT_IN_USE: "Port ist belegt (FRONTEND_PORT in .env ändern)",
        MessageKey.BACKEND_NOT_RUNNING: "Backend läuft nicht. Das Frontend startet, API-Aufrufe schlagen aber fehl",
        MessageKey.STARTING_FRONTEND: "Starte Frontend (Vite) auf Port",
        MessageKey.FRONTEND_NOT_RESPONDING: "Frontend antwortet nicht (Zeitüberschreitung). Log prüfen.",
        MessageKey.SERVICE_NOT_RUNNING: "läuft nicht",
        MessageKey.STOPPING_SERVICE: "Stoppe",
        MessageKey.RESTARTING_SERVICE: "Starte neu",
        MessageKey.STARTING_SYSTEM: "Starte Gesamtsystem",
        MessageKey.SYSTEM_RUNNING: "System läuft",
        MessageKey.STOPPING_SYSTEM: "Stoppe Gesamtsystem",
        MessageKey.SYSTEM_STOPPED: "Alles gestoppt",
        MessageKey.TASK_FAILED: "fehlgeschlagen (Exit-Code",
        MessageKey.TASK_SUCCEEDED: "erfolgreich",
        MessageKey.PNPM_NOT_FOUND: "pnpm nicht gefunden (corepack enable)",
        MessageKey.TEST_DATABASES_PREPARED: "Test-Datenbanken vorbereitet",
        MessageKey.PREPARING_TEST_DATABASE: "Test-Datenbank vorbereiten",
        MessageKey.E2E_NEEDS_PORTS: "E2E-Tests brauchen die Ports von Backend/Frontend: zuerst App stoppen",

        # Status labels
        MessageKey.BUILD_SERVED_BY_BACKEND: "Build über Backend ausgeliefert",
        MessageKey.PORT_IN_USE_NOT_CLI: "Port belegt (nicht über die CLI gestartet)",
        MessageKey.MODE_LABEL: "Modus",
        MessageKey.WAITING_FOR_HEALTH: "wartet auf /health",
        MessageKey.HOT_RELOAD_BACKEND: "Hot Reload, /api → Backend",
        MessageKey.PRODUCTION: "Produktion",
        MessageKey.DEVELOPMENT: "Entwicklung",
        MessageKey.NOT_CREATED: "nicht angelegt",
        MessageKey.FRONTEND_RUNNING_API_WILL_FAIL: "Frontend läuft, API-Aufrufe schlagen aber fehl",

        # Docker errors
        MessageKey.TIMEOUT: "Zeitüberschreitung",
        MessageKey.INVALID_BACKUP_FILE: "Ungültige Backup-Datei",
        MessageKey.FRONTEND_RUNNING: "Frontend läuft bereits",
        MessageKey.BACKEND_READY: "Backend bereit",
        MessageKey.FRONTEND_READY: "Frontend bereit",
        MessageKey.SERVICE_STOPPED: "gestoppt",
        MessageKey.CHECK_LOG: "Log prüfen.",
        MessageKey.NO_BACKUP_CAPABLE_DB: "Keine Datenbank mit Backup-Unterstützung",
        MessageKey.APP_NOT_RUNNING: "Die Anwendung läuft nicht (Eintrag 1 startet sie)",
        MessageKey.INVALID_SECRET_LENGTH: "Secret braucht eine Länge",
        MessageKey.INVALID_PORT_ENV_NAME: "ist kein gültiger Variablenname",
        MessageKey.INVALID_ENV_VAR_NAME: "ist kein gültiger Variablenname",
        MessageKey.INVALID_ICON: "Ungültiges Icon, erwartet z.B. mdi-file-chart",
        # Submenu items
        MessageKey.SERVICE_START: "Starten",
        MessageKey.SERVICE_STOP: "Stoppen",
        MessageKey.SERVICE_RESTART: "Neustarten",
        MessageKey.SERVICE_LOGS: "Protokoll ansehen",
        MessageKey.SERVICE_OPEN: "Im Browser öffnen",
        MessageKey.BACK: "Zurück",
        # Other
        MessageKey.CLOSE_TO_SAVE: "Zum Speichern schliessen",
        MessageKey.PRESS_ENTER: "Enter drücken zum Fortfahren...",
        MessageKey.ENTER_CHOICE: "Wahl eingeben",
        MessageKey.CONFIRM_ACTION: "Aktion bestätigen",
        MessageKey.YES: "Ja",
        MessageKey.NO: "Nein",
        MessageKey.CANCELLED: "Abgebrochen",
    },
}


class I18n:
    """Bilingual message manager."""

    def __init__(self, locale: Locale = "de") -> None:
        self.locale = locale
        self._messages = MESSAGES.get(locale, MESSAGES["de"])

    def get(self, key: MessageKey | str, default: str = "") -> str:
        """Get translated message by key."""
        return self._messages.get(key, default)

    def set_locale(self, locale: Locale) -> None:
        """Switch language."""
        self.locale = locale
        self._messages = MESSAGES.get(locale, MESSAGES["de"])


# Global i18n instance
_i18n: I18n | None = None


def init_i18n(locale: Locale = "de") -> I18n:
    """Initialize global i18n instance."""
    global _i18n
    _i18n = I18n(locale)
    return _i18n


def get_i18n() -> I18n:
    """Get global i18n instance."""
    global _i18n
    if _i18n is None:
        _i18n = I18n()
    return _i18n


def t(key: MessageKey | str, default: str = "") -> str:
    """Translate message key (shorthand)."""
    return get_i18n().get(key, default)
