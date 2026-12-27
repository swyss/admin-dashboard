# Betrieb

## Einstiegspunkt

Alles läuft über `admin.py` im Projektordner, auf jedem Betriebssystem gleich:

```text
python admin.py            Control Center (Menü)
python admin.py <befehl>   einzelner Befehl, z.B. für Skripte oder die IDE
```

`admin.py` installiert nichts. Das Skript startet das Control Center immer mit dem Python der Projekt-Umgebung (`.venv`), egal aus welchem Ordner es aufgerufen wird und welche Umgebung gerade aktiv ist. Fehlt die Umgebung, nennt es die Installationsschritte.

## Control Center

`python admin.py` öffnet ein einfaches Menü. Du gibst eine Nummer oder einen Buchstaben ein und bestätigst mit Enter. Danach erscheint das Ergebnis, und mit Enter geht es zurück zum Menü. Das Menü braucht kein spezielles Terminal und läuft auch in Git Bash, MSYS2 und im Run-Fenster der IDE.

```text
Modular Admin  Control Center v0.11.0 ─────────────────────────────────────
2/5 Dienste aktiv · http://127.0.0.1:5173

   Dienst      Status      Details                                  Port  Laufzeit
5  Backend     ● läuft     Entwicklung · DB postgresql ✓ · …        8000  12m
6  Frontend    ● läuft     Vite Dev-Server                          5173  12m
7  PostgreSQL  ● läuft     healthy                                  5432  3h 4m
8  Redis       ● läuft     healthy                                  6379  3h 4m
9  InfluxDB    ● läuft     healthy                                  8086  3h 4m

  5–9  Dienst wählen: starten, stoppen, Logs

System                                    Werkzeuge
 1  Alles starten · Entwicklung            o  Anwendung im Browser öffnen
 2  Alles starten · Produktion             l  Logs
 3  Alles stoppen                          d  Daten & Backups
 4  Nur App stoppen                        c  Diagnose
                                           k  Konfiguration
                                           t  Tests
                                           w  Werkzeuge

  q  Menü schliessen · Dienste laufen weiter

› Auswahl:
```

| Eingabe | Aktion |
|---|---|
| `1` / `2` | alles starten (Entwicklung / Produktion) |
| `3` | alles stoppen, mit Rückfrage; Daten bleiben erhalten |
| `4` | nur Backend und Frontend stoppen |
| `5` … | Dienst-Menü: starten, stoppen, neu starten, Log anzeigen, Log live verfolgen, im Browser öffnen |
| `o` | Anwendung im Browser öffnen |
| `l` | Logs eines Dienstes |
| `d` | Volumes, Backup erstellen, Backup wiederherstellen, Daten zurücksetzen (Bestätigung durch Eingabe des Namens) |
| `c` | Diagnose der Installation |
| `k` | Konfiguration (`.env`) anzeigen, Geheimnisse ein- und ausblenden, `.env` erzeugen |
| `t` | Tests starten |
| `w` | Frontend bauen, API-Typen erzeugen, alle Datenbank-Container starten oder stoppen |
| `0` / Enter | in Untermenüs: zurück |
| `q` oder Ctrl+C | Menü schliessen; die Dienste laufen weiter |

### Schliessen und wieder öffnen

Backend und Frontend laufen als **eigenständige Prozesse**, die Datenbanken als Docker-Container. Ob du das Menü mit `q` beendest, das Terminal schliesst oder die Verbindung abbricht: Die Dienste laufen weiter. Beim nächsten `python admin.py` findet das Menü sie wieder und zeigt sie an.

- `.run/state.json` speichert für jeden Dienst die Prozess-ID und den Startzeitpunkt. So erkennt das Control Center auch eine wiederverwendete Prozess-ID.
- Die Ausgaben der Dienste landen in `.run/logs/<dienst>.log` und werden ab 5 MB rotiert.
- Beim Stoppen wird der ganze Prozessbaum beendet, nach 10 s notfalls hart.

## Befehle

```text
python admin.py status                     Statustabelle aller Dienste
python admin.py start [ziel] [--prod]      all | app | db | backend | frontend | postgres | redis | influxdb
python admin.py stop [ziel]                all | app | db | einzelner Dienst
python admin.py restart <dienst>
python admin.py logs <dienst> [-n 100] [-f]
python admin.py setup [--force]            .env erzeugen
python admin.py doctor                     Installation prüfen (Exit-Code 1 bei Fehlern)
python admin.py build                      Frontend für den Produktionsmodus bauen
python admin.py test [python|unit|e2e]     Tests (siehe Entwicklung)
python admin.py api                        API-Typen neu erzeugen (siehe Entwicklung)
python admin.py module new <id>            Frontend-Modul anlegen (siehe Entwicklung)
python admin.py user list                  Benutzer auflisten
python admin.py user password <name>       Passwort setzen (fragt verdeckt nach), --admin: zusätzlich Administrator
python admin.py --help                     Hilfe; zu jedem Befehl: python admin.py <befehl> --help
```

Die Ziele bedeuten:

| Ziel | Umfang |
|---|---|
| `all` | Datenbank-Container, Backend, Frontend |
| `app` | Backend und Frontend; fehlende Datenbank-Container startet das Backend vorher automatisch |
| `db` | alle Datenbank-Container |
| einzelner Dienst | genau dieser Dienst |

## Start-Modi

| Modus | Aufruf | URL | Verwendung |
|---|---|---|---|
| Entwicklung | Menü `1` oder `python admin.py start` | `http://127.0.0.1:5173` | Vite mit Hot Reload, API über Proxy |
| Produktion | Menü `2` oder `python admin.py start --prod` | `http://127.0.0.1:8000` | Frontend wird gebaut, das Backend liefert alles aus |

Die API-Dokumentation (OpenAPI) erreichst du im Entwicklungsmodus unter `http://127.0.0.1:8000/api/docs`.

## Datenbanken

| Container | Daten | Volumes |
|---|---|---|
| PostgreSQL 18 | Pflanzen, Pflegeprotokoll | `modular-admin_postgres-data` |
| Redis 8 | Sitzungen; sie überstehen Neustarts des Backends | `modular-admin_redis-data` |
| InfluxDB 2.7 | Telemetrie-Historie, 30 Tage | `modular-admin_influxdb-data`, `modular-admin_influxdb-config` |

Die Container laufen mit `restart: unless-stopped`. Nach einem Neustart des Rechners startet Docker sie selbst wieder, sofern sie vorher nicht gestoppt wurden. Backend und Frontend startest du danach mit `python admin.py start app`.

Die Weboberfläche von InfluxDB öffnet sich im Dienst-Menü von InfluxDB mit `o` (`http://127.0.0.1:8086`). Die Login-Daten sind `INFLUX_ADMIN_USER` und `INFLUX_ADMIN_PASSWORD` aus `.env`.

### Verhalten bei Ausfällen

- **Beim Start:** Das Backend prüft alle Datenbanken. Ist eine nicht erreichbar, beendet es sich mit Exit-Code 3, und das Control Center zeigt die letzten Logzeilen.
- **Im Betrieb:** Fällt ein Container aus, antworten die betroffenen API-Endpunkte mit `503 DATASTORE_UNAVAILABLE`, und `/health` meldet `degraded`. Den Container startest du im Dienst-Menü neu.
- **InfluxDB-Ausfall:** Telemetrie wird gepuffert (bis 10 000 Zeilen) und nachgeliefert, sobald InfluxDB wieder erreichbar ist.

## Backups

Die Backups für PostgreSQL liegen im Menü unter `d` **Daten & Backups**:

- **Backup erstellen:** `pg_dump` im Custom-Format nach `backups/postgres/postgres-<zeit>.dump`.
- **Wiederherstellen:** das Backup per Nummer wählen. Das Control Center fragt vorher nach.

Der Ordner `backups/` ist von Git ausgeschlossen. Für eine Sicherung ausserhalb des Rechners kopierst du ihn regelmässig weg. Redis enthält nur Sitzungen und InfluxDB nur Verlaufsdaten mit Ablaufzeit; für beide sind keine Backups vorgesehen.

**Daten zurücksetzen** löscht die Volumes eines Containers. Das ist endgültig und erst möglich, wenn du den Namen der Datenbank zur Bestätigung eingibst.

## Logs

- **Im Menü:** `l` oder im Dienst-Menü; Prozess-Logs auch live (Ctrl+C beendet nur die Anzeige).
- **Auf der Kommandozeile:** `python admin.py logs backend -f`.
- **Als Datei:** `.run/logs/backend.log` und `.run/logs/frontend.log`. Die Logs der Container zeigt Docker an (`python admin.py logs postgres`).

## Betrieb auf einem Server

Das Control Center ist für den Betrieb auf einem Arbeitsplatz oder einem einzelnen Server gedacht. Für einen Server zusätzlich:

1. In `.env` `APP_ENV=production` setzen. Damit werden die Seed-Passwörter Pflicht, und die Cookies werden nur über HTTPS gesendet.
2. Mit `python admin.py start --prod` starten.
3. Einen Reverse-Proxy mit TLS vorschalten (z.B. nginx oder Caddy) und dort das Buffering für `/api/v1/telemetry/stream` (SSE) abschalten.
4. Die Ports der Datenbanken bleiben auf `127.0.0.1` und werden nicht freigegeben.
5. Die Backups regelmässig auf ein anderes System kopieren.

Da die Sitzungen in Redis liegen, sind mehrere Backend-Instanzen möglich. Das Login-Rate-Limit gilt allerdings pro Prozess.
