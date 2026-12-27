# Entwicklung

## Architektur

```text
                 python admin.py
                        │
              Control Center (cli/)
      ┌─────────────────┼──────────────────────────┐
      ▼                 ▼                          ▼
  Frontend (Vite)   Backend (FastAPI)       Docker Compose (docker/)
  :5173 ──proxy──▶  :8000                   ┌────────────┬─────────┬──────────┐
                     │  │  │                │ PostgreSQL │  Redis  │ InfluxDB │
                     │  │  └──── Telemetrie ┤            │         │  :8086   │
                     │  └─────── Sitzungen ─┤            │  :6379  │          │
                     └────────── Daten ─────┤   :5432    │         │          │
                                            └────────────┴─────────┴──────────┘
```

| Teil | Technik | Ordner |
|---|---|---|
| Control Center | Python, rich, psutil | `cli/admin_cli/` |
| Backend | FastAPI, Pydantic 2, SQLAlchemy 2 (Core), redis-py, httpx | `backend/app/` |
| Frontend | Vue 3, Vuetify, Pinia, Vue Router, vue-i18n, Vite | `frontend/` |
| Datenbanken | PostgreSQL 18, Redis 8, InfluxDB 2.7 | `docker/datastores/` |

Die Python-Abhängigkeiten von Backend und Control Center stehen gemeinsam in `pyproject.toml` (Poetry, eine Umgebung). Das Frontend ist ein pnpm-Workspace.

### Backend

```text
backend/app/
├── __main__.py        python -m app (wird vom Control Center gestartet)
├── main.py            App-Fabrik, Lebenszyklus, prepare() prüft die Datenbanken
├── context.py         Service-Container (AppContext), Abhängigkeit `Ctx` der Endpunkte
├── core/              Konfiguration, Wertprüfungen, Sicherheit, Sitzungen (Redis), Fehler, Rate-Limit
├── manage.py          python -m app.manage: Benutzer auf der Kommandozeile (Notfall)
├── wiring.py          baut die Services aus den Einstellungen (Start und Live-Übernahme)
├── runtime.py         Einstellungsseite: Überschreibungen laden, prüfen, live anwenden
├── api/               auth, users, dashboard, telemetry, home, weather, monitoring, devices, relationship,
│                      repos, notes, tasks, ledger, process, settings, smarthome, calendar;
│                      deps.py: gemeinsame Helfer der Endpunkte
├── models/            Pydantic-Modelle (API in camelCase)
└── services/          db (PostgreSQL), users, history (InfluxDB), home, simulator,
                       weather/ (Anbieter, Cache, Aggregation), network, system, devices, relationship,
                       gitrepo/ (Git-Schicht, Registry, Markdown-Helfer), notes, tasks, ledger,
                       process (Batch-Simulation), settings (Überschreibungen, Komponenten-Standardwerte),
                       smarthome/ (Hub, Connectoren Hue, SmartThings, Google, Demo),
                       calendar (Termin-Dateien, Serien mit dateutil, iCalendar)
```

Abhängigkeiten zeigen nur nach unten: `api` → `services` → `core` / `models`. `core` und `models` importieren keine Services, Services kennen weder `api` noch `AppContext`, und API-Module importieren sich nicht gegenseitig. `backend/tests/test_architecture.py` prüft diese Regeln.

Die Clients verbinden sich erst beim Start. Dort prüft `prepare()` alle drei Datenbanken, legt das Schema an und schreibt die Demo-Daten.

### Frontend

```text
frontend/
├── app/               Shell: Layout, Login, Router, Modul-Registry (src/modules.ts)
├── modules/           m00-dashboard, m01-showcase, m02-home, m03-weather, m04-network,
│                      m05-system, m06-relationship, m07-automation, m08-notes, m09-tasks, m10-ledger,
│                      m11-process, m12-settings, m13-smarthome, m14-calendar
└── shared/
    ├── api/           OpenAPI-Schema + generierte TypeScript-Typen
    ├── core/          HTTP-Client, Auth, Modul-Definition
    ├── repos/         Repository-Status, Synchronisation, RepoBar (für alle Git-Apps)
    ├── components/    119 eigene Komponenten
    └── tooling/       gemeinsame Vite-/TS-Konfiguration
```

### Eigene Komponenten

Die Bibliothek `@app/components` (`frontend/shared/components`) ist bewusst schlicht gehalten: flache Formen, Farben aus dem Vuetify-Theme (hell und dunkel), keine Verläufe, Schatten oder Zieranimationen. Bewegung gibt es nur, wo sie eine Bedeutung hat, etwa beim Blinken eines Alarms; bei „reduzierte Bewegung“ wird sie abgeschwächt.

| Gruppe | Komponenten |
|---|---|
| Basis | RadialGauge, DigitalDigit, StateOfCharge |
| Smart Home | DeviceTile, LightControl, ColorWheel, ThermostatDial, RoomCard, SceneGrid, LockControl, ShadeControl, BridgePairing, ConnectionCard, VendorBadge, BatteryIndicator |
| Kalender | PlannerCalendar, PlannerMonth, PlannerTimeGrid, PlannerAgenda, MiniCalendar, EventEditor, RecurrencePicker, EventCard, DueTodoList, TodoQuickAdd |
| Prozess | ProcessSymbol, TankLevel, PipeSegment, ControlValve, MotorDrive, HeatExchanger, ConveyorBelt, MixerTank, SiloLevel, FlowMeter, PidFaceplate, SequenceSteps, InterlockList, BatchProgress |
| Erweitert | LinearGauge, ThermometerGauge, StatusLed, StackLight, RotaryKnob, RealtimeTrend, EnergyFlow, MatrixHeatmap, CircularRangeSlider, SankeyDiagram, NetworkGraph, CodeStudio, ActivityGrid |
| Betrieb | KpiTile, Sparkline, AlarmList, StatusHistoryBar, SetpointControl, FreshnessIndicator, PropertyList, LogViewer |
| Home | WeatherCard, CalendarView, TodoList, PlantCard, ThermostatControl, EntityTile, AirQualityCard, WindCompass, WasteSchedule, PriceForecast, PresenceList |
| Wetter | WeatherNow, HourlyForecast, TemperatureChart, PrecipitationChart, DailyForecast, AirQualityIndex, PollenForecast, UvIndexMeter, SunTimes, WeatherWarnings, ForecastComparison, Barometer, LocationSearch, SourceStatusList |
| Netzwerk & System | InterfaceList, ThroughputChart, ProbeList, ConnectionStateBar, PortTable, CoreLoadGrid, MemoryBar, DiskUsageList, ProcessTable, DatastoreStatus |
| Beziehung | TogetherCounter, DateCountdownList, MoodTracker, ExpenseSplit, NoteBoard, BucketList |
| Hausautomation | DeviceStatusChip, DeviceTree, DeviceConfigForm, PairingPanel, PermissionMatrix, AuditTimeline |
| Git & Dokumente | MarkdownView, MarkdownEditor, FileTree, TagCloud, CommitHistory, TextDiff, RepoStatusCard, TaskListEditor, LedgerTable, CategoryBreakdown, MonthSwitcher |
| Diagramm | TimeSeriesChart (Basis der Wetter-, Durchsatz- und Auslastungsdiagramme; Gruppe Betrieb) |

Alle Komponenten erscheinen im Showcase mit Props-Editor und Code-Beispiel. Texte übergibst du per `labels`-Prop (Standard Englisch), Zahlen- und Datumsformate per `locale`. Im Dashboard sind KpiTile, AlarmList und FreshnessIndicator im Einsatz, auf der Home-Seite WindCompass, die übrigen in den Modulen 3 bis 13.

Die Komponenten kennen die API nicht: Sie bekommen Daten per Props und melden Aktionen per Events. Die Module verbinden sie mit der API. Gemeinsame Hilfsfunktionen stehen in `utils/format.ts` (Bytes, Bit-Raten, Dauer, Zeit), `utils/environment.ts` (Luftqualitäts-Bänder, UV-Kategorien, Pollenstufen, Mondphase), `utils/markdown.ts` (sicheres Markdown-Rendering) und `utils/text.ts` (Zeilen-Diff, Aufgaben-Syntax, Monate).

### Standardwerte der Komponenten

Auf der Einstellungsseite legen Administratoren Standardwerte für Props fest (Farbe, Einheit, Grösse, Grenzwerte, Animation …). Die Shell lädt sie nach der Anmeldung einmal (`frontend/app/src/componentDefaults.ts`) und setzt mit `applyComponentDefaults()` den `default` der Prop-Optionen in den Komponenten-Definitionen, **bevor** ein Modul rendert (Vue speichert die normalisierten Props pro Anwendung). Deshalb gelten Änderungen nach dem Neuladen der Seite.

- Nur optionale Props mit skalarem Typ (`Number`, `String`, `Boolean`) werden geändert; Typfehler werden ignoriert.
- Explizit gesetzte Props haben immer Vorrang.
- Welche Props angeboten werden, ergibt sich aus den Steuerelementen des Showcase-Katalogs (`@app/module-showcase/catalog`) ohne Messwerte und Beschriftungen.

### Git-Apps

Notizen, Aufgaben und Ausgaben teilen sich eine Schicht in drei Ebenen; Details und eine Anleitung für weitere Apps stehen unter [Git-Apps](08-git-apps.md).

| Ebene | Backend | Frontend |
|---|---|---|
| Git | `services/gitrepo/` (Klon, Commit, Sync, Pfadprüfung), `api/repos.py` | `@app/repos` (Store, `RepoBar`) |
| Fachlogik | `services/notes.py`, `tasks.py`, `ledger.py` (Markdown lesen und schreiben) | Store im Modul |
| Darstellung | `api/notes.py`, `tasks.py`, `ledger.py`, `calendar.py` | Module m08–m10 und m14 mit den Komponenten der Gruppen Git & Dokumente und Kalender |

### Control Center

```text
cli/admin_cli/
├── cli.py             Befehle (argparse), ohne Befehl das Menü
├── menu.py            Menü (nummerierte Auswahl, rich)
├── output.py          gemeinsame Ausgabe: Tabellen, Meldungen
├── orchestrator.py    Start-Reihenfolge, Abhängigkeiten, Health-Checks, Tests
├── procs.py, state.py eigenständige Prozesse, Status-Datei mit Lock
├── docker.py          Compose, Volumes, Backups, Test-Reset
├── datastores.py      Manifeste der Datenbanken lesen und prüfen
├── envfile.py         .env erzeugen und lesen
├── checks.py          Diagnose
└── scaffold.py        neue Frontend-Module
```

## Neues Frontend-Modul

```text
python admin.py module new reports --icon mdi-file-chart --order 5
pnpm install
python admin.py restart frontend
```

Der Befehl legt `frontend/modules/m03-reports` an: mit Paket, Ansicht, Übersetzungen (de/en) und Test. Ausserdem trägt er das Modul in der Shell ein (`package.json` und `src/modules.ts`). Danach erscheint es in der Navigation. `pnpm install` ist nötig, weil eine neue Workspace-Abhängigkeit hinzukommt.

## Neue Datenbank

Jede Datenbank ist ein Ordner unter `docker/datastores/` mit einer `compose.yaml` und einem Manifest `datastore.toml`. Das Control Center baut daraus automatisch Folgendes auf:

- Menüeintrag und Status
- Passwörter und URLs in `.env`
- Volumes und Backups
- Test-Datenbanken

Die Anleitung Schritt für Schritt steht in [docker/datastores/README.md](../docker/datastores/README.md). Im Backend kommen ein Client in `backend/app/services/`, die Einstellungen in `core/config.py` und die Prüfung in `prepare()` und `/health` dazu.

## API-Typen

Das Frontend verwendet TypeScript-Typen, die aus dem OpenAPI-Schema des Backends erzeugt werden. Nach jeder Änderung an Backend-Modellen:

```text
python admin.py api
```

Der Befehl schreibt `frontend/shared/api/openapi.json` und `src/schema.d.ts`. Dafür braucht es keine Datenbank.

## Tests

Die Tests laufen gegen die Datenbank-Container. Dafür hat jede Datenbank einen eigenen Testbereich, der vor jedem Testlauf geleert wird. Die Anwendungsdaten werden nie berührt.

| Datenbank | Testbereich |
|---|---|
| PostgreSQL | Datenbank `<POSTGRES_DB>_test` |
| Redis | Datenbank 15 |
| InfluxDB | Bucket `telemetry_test` (1 h Aufbewahrung) |

```text
python admin.py test            alle Suiten
python admin.py test python     Backend + Control Center (pytest)
python admin.py test unit       Frontend (Vitest)
python admin.py test e2e        Playwright; Backend und Frontend vorher stoppen
```

Im Menü starten `t` **Tests** die Suiten einzeln oder alle.

- `python admin.py test` startet die Container, setzt die Testbereiche zurück (Befehle aus den Manifesten unter `[test]`) und übergibt die `TEST_*`-Variablen an die Tests.
- Ruft man pytest oder Playwright ohne diese Variablen auf, brechen die betroffenen Tests mit einem Hinweis ab.
- Für gezielte Fehlerfälle (Ausfall, falscher Token) ersetzt im Backend ein HTTP-Fake den InfluxDB-Server (`backend/tests/fakes.py`). `test_integration_influx.py` prüft zusätzlich gegen den echten Container.

Für E2E braucht Playwright einen Chromium-Browser, einmalig: `pnpm exec playwright install chromium`.

## Codequalität

```text
poetry run ruff check .
poetry run ruff format --check .
poetry run mypy backend/app cli/admin_cli backend/tests cli/tests_cli admin.py
pnpm typecheck
pnpm lint
```

- **Python:** ruff (inklusive Security-Regeln) und mypy im Strict-Modus.
- **TypeScript:** strikte Typprüfung (`vue-tsc`) und ESLint.
- **Kommentare im Code:** auf Englisch.
