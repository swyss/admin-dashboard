# Datenbank-Container

## Zweck

Jede Datenbank läuft in einem **eigenen Docker-Container mit eigenen Volumes**. Auf dem Client läuft keine Datenbank-Engine: kein SQLite, keine In-Memory-Ersatzspeicher. Fehlt ein Container, startet das Backend nicht (Exit-Code 3). Fällt ein Container im Betrieb aus, antworten die betroffenen API-Endpunkte mit `503`.

| Ordner | Container | Verwendung | Volumes | Port (nur 127.0.0.1) |
|---|---|---|---|---|
| `postgres/` | `postgres:18-alpine` | Relationale Daten (Pflanzen, Pflegeprotokoll) | `postgres-data` | `POSTGRES_PORT` (5432) |
| `redis/` | `redis:8-alpine` | Sessions | `redis-data` | `REDIS_PORT` (6379) |
| `influxdb/` | `influxdb:2.7-alpine` | Zeitreihen (Telemetrie-Historie) | `influxdb-data`, `influxdb-config` | `INFLUX_PORT` (8086) |

## Aufbau

```text
docker/
├── compose.yaml                  bindet alle Datenbanken per include ein
└── datastores/
    └── <key>/
        ├── compose.yaml          genau ein Service <key> + seine Volumes
        └── datastore.toml        Manifest für das Control Center
```

Das Control Center liest die Manifeste und baut daraus Folgendes auf, ohne eigenen Code pro Datenbank:

- Menüeinträge und Statusanzeige
- Passwörter und Verbindungs-URLs in `.env` (Setup)
- Volumes, Daten zurücksetzen und Backups
- Test-Datenbanken für `python admin.py test`

## Manifest (`datastore.toml`)

```toml
key = "postgres"                 # = Ordnername = Compose-Service
title = "PostgreSQL"
icon = "🐘"
description = "Relationale Daten"
order = 10                       # Reihenfolge im Menü
port_env = "POSTGRES_PORT"
default_port = 5432
volumes = ["postgres-data"]      # Volume-Namen aus compose.yaml
backup = "pg_dump"               # pg_dump | none
web_ui = false                   # true: Button "Öffnen" (z.B. InfluxDB)

[secrets]                        # vom Setup zufällig erzeugt (Wert = Länge, ≥ 16)
POSTGRES_PASSWORD = 24

[derived]                        # danach berechnet; {VAR} aus .env, URL-kodiert
DATABASE_URL = "postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@127.0.0.1:{POSTGRES_PORT}/{POSTGRES_DB}"

[test]                           # python admin.py test: Befehl im Container, setzt die Test-Datenbank zurück
reset = ["sh", "-c", "dropdb --if-exists --force ... && createdb ..."]

[test.env]                       # Umgebung für den Testlauf (nie die Anwendungsdaten)
TEST_DATABASE_URL = "postgresql://...:{POSTGRES_PORT}/{POSTGRES_DB}_test"
```

## Weitere Datenbank hinzufügen (Beispiel MongoDB)

1. Den Ordner `docker/datastores/mongodb/` anlegen.
2. Darin `compose.yaml` anlegen: ein Service `mongodb` mit Image, `restart: unless-stopped` und `no-new-privileges`. Der Port wird nur auf `127.0.0.1:${MONGO_PORT:-27017}` gebunden. Dazu kommen ein Healthcheck und ein benanntes Volume. Pflicht-Passwörter werden mit `${VAR:?… run the CLI setup}` eingebunden.
3. Daneben `datastore.toml` anlegen: `[secrets]` für die Passwörter und `[derived]` für die Verbindungs-URL, z.B. `MONGO_URL`.
4. In `docker/compose.yaml` den `include`-Eintrag `- path: datastores/mongodb/compose.yaml` ergänzen.
5. In `.env.example` die Variablen eintragen: Namen und Port vorbelegen, Secrets und URL leer lassen.
6. `python admin.py setup --force` ausführen (oder im Menü `k` **Konfiguration**). Danach zeigt `python admin.py doctor` die neue Datenbank an und prüft, ob Manifest und Compose zusammenpassen.
7. Backend: einen Client für die Datenbank ergänzen, z.B. `backend/app/services/<name>.py`. Er wird über `Settings` konfiguriert, gehört in `prepare()` (Fail-fast beim Start) und in `/health`.

Ab Schritt 6 erscheint die Datenbank automatisch im Menü und lässt sich starten, stoppen, zurücksetzen und in den Logs verfolgen.

## Manuelle Nutzung

```bash
docker compose -p modular-admin -f docker/compose.yaml --env-file .env ps
docker compose -p modular-admin -f docker/compose.yaml --env-file .env logs -f postgres
```

Für den Alltag ist das Control Center vorgesehen (`python admin.py`).
