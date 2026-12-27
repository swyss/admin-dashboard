# Konfiguration

## Grundsatz

> Integrationen und Fachwerte (Home Assistant, Wetter, Netzwerk-Ziele, Git-Repositories, Prozess, Telemetrie-Takt) lassen sich zusätzlich auf der **Einstellungsseite** ändern. Dort gespeicherte Werte haben Vorrang vor `.env` und lassen sich einzeln wieder auf den `.env`-Wert zurücksetzen. Details: [Einstellungen](09-einstellungen.md).

Die gesamte Konfiguration steht in **einer Datei**: `.env` im Projektordner. Das Backend und Docker Compose lesen dieselbe Datei. Sie wird nie eingecheckt, denn sie steht in `.gitignore`.

```text
python admin.py setup            # .env erzeugen
python admin.py setup --force    # neu erzeugen, die alte Datei wird als .env.bak-<zeit> gesichert
```

Das Setup arbeitet so:

1. Es kopiert `.env.example` mitsamt den Kommentaren.
2. Es füllt die Passwörter mit Zufallswerten. Welche das sind, legt jede Datenbank in ihrem Manifest unter `[secrets]` fest (`docker/datastores/*/datastore.toml`).
3. Es berechnet die Verbindungs-URLs aus den Manifesten (`[derived]`).
4. Unter Linux und macOS setzt es die Rechte der Datei auf `600`.

Bei `setup --force` werden nur Passwörter, Schlüssel und Verbindungs-URLs neu erzeugt. Alle anderen Werte der bisherigen `.env` (Integrationen, Repositories, Tokens, Ports, eigene Zusatzvariablen) bleiben erhalten. Leere Werte erhalten den Standard aus `.env.example`.

Im Menü zeigt `k` **Konfiguration** alle Werte an. Geheimnisse sind dort maskiert und lassen sich bei Bedarf einblenden.

## Variablen

### Anwendung

| Variable | Standard | Bedeutung |
|---|---|---|
| `APP_ENV` | `development` | `production` erzwingt Passwörter und sichere Cookies |
| `HOST` | `127.0.0.1` | Adresse des Backends |
| `PORT` | `8000` | Port des Backends (API, im Produktionsmodus auch die Oberfläche) |
| `FRONTEND_PORT` | `5173` | Port des Vite-Servers im Entwicklungsmodus |
| `LOG_LEVEL` | `info` | `debug`, `info`, `warning`, `error` |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | `admin` / zufällig | Startkonto mit Rolle Administrator, Passwort mindestens 12 Zeichen |
| `VIEWER_USERNAME` / `VIEWER_PASSWORD` | `viewer` / zufällig | Startkonto nur mit Leserechten |
| `SESSION_TTL_MINUTES` | `480` | Gültigkeit einer Sitzung, verlängert sich bei jeder Anfrage |
| `COOKIE_SECURE` | `false` | `true` hinter HTTPS (in Produktion automatisch) |
| `CORS_ORIGINS` | leer | zusätzliche erlaubte Ursprünge, kommagetrennt; leer ist am sichersten |
| `LOGIN_RATE_LIMIT_PER_MINUTE` | `10` | Anmeldeversuche pro Minute und Client |
| `TELEMETRY_INTERVAL_MS` | `1000` | Takt der Live-Telemetrie |
| `SETTINGS_SECRET_KEY` | zufällig | Schlüssel (mind. 32 Zeichen) für Tokens, die auf der Einstellungsseite gespeichert werden. Leer: Tokens nur über `.env`. Wird er geändert, müssen gespeicherte Tokens neu eingegeben werden |

Die Benutzer stehen in PostgreSQL (Tabelle `users`). `ADMIN_*` und `VIEWER_*` legen nur beim ersten Start die beiden Startkonten an, solange die Tabelle leer ist. Danach verwaltest du Benutzer in der Oberfläche unter **Hausautomation › Benutzer & Rollen**. Eine spätere Änderung von `ADMIN_PASSWORD` in `.env` wirkt sich deshalb nicht mehr aus. Ein vergessenes Passwort setzt `python admin.py user password <name>` zurück (siehe [Fehlerbehebung](06-fehlerbehebung.md)).

### Datenbank-Container

| Variable | Bedeutung |
|---|---|
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_PORT` | PostgreSQL-Container |
| `DATABASE_URL` | Verbindung des Backends, vom Setup berechnet |
| `SEED_DEMO_DATA` | `true`: Beispieldaten anlegen (Pflanzen, Geräte, Beziehungsbereich, Git-Apps), wenn die jeweilige Tabelle bzw. das Repository leer ist |
| `REDIS_PASSWORD`, `REDIS_PORT` | Redis-Container |
| `REDIS_URL` | Verbindung des Backends (Datenbank 0): Sitzungen und Wetter-Zwischenspeicher, vom Setup berechnet |
| `INFLUX_ADMIN_USER`, `INFLUX_ADMIN_PASSWORD` | Login für die InfluxDB-Weboberfläche |
| `INFLUX_ORG`, `INFLUX_BUCKET`, `INFLUX_RETENTION` | Organisation, Bucket, Aufbewahrungsdauer (Standard `30d`) |
| `INFLUX_TOKEN`, `INFLUX_PORT`, `INFLUX_URL` | API-Token und Verbindung des Backends |

Alle Ports sind nur auf `127.0.0.1` gebunden. Von anderen Rechnern aus sind die Datenbanken nicht erreichbar.

`DATABASE_URL`, `REDIS_URL`, `INFLUX_URL` und `INFLUX_TOKEN` sind Pflicht. Fehlt einer dieser Werte, startet das Backend nicht. Das Control Center meldet dann „Konfigurationsfehler“.

### Home Assistant (optional)

| Variable | Bedeutung |
|---|---|
| `HA_URL` | z.B. `http://homeassistant.local:8123`. Leer bedeutet Demo-Daten |
| `HA_TOKEN` | langlebiges Zugriffstoken (Home Assistant › Profil › Sicherheit) |
| `HA_WEATHER_ENTITY` | z.B. `weather.forecast_home`. Leer bedeutet die erste gefundene Wetter-Entität |
| `HOME_TIMEZONE`, `HOME_LOCATION_NAME` | Zeitzone und Ortsname für das Home-Dashboard |

Nach einer Änderung das Backend neu starten: `python admin.py restart backend`.

### Wetter

Alle Anbieter sind kostenlos und brauchen keinen API-Schlüssel. Details zu den Anbietern stehen unter [Dashboards](07-dashboards.md#wetter).

| Variable | Standard | Bedeutung |
|---|---|---|
| `WEATHER_ENABLED` | `true` | `false` schaltet das Wetter ab (das Home-Dashboard nutzt dann Demo-Daten) |
| `WEATHER_LATITUDE`, `WEATHER_LONGITUDE` | Zürich | Standardort in Dezimalgrad |
| `WEATHER_LOCATION_NAME` | `Zürich` | Anzeigename des Standardorts |
| `WEATHER_COUNTRY` | `CH` | Ländercode (ISO 3166) für Warnungen: MeteoAlarm-Feed, bei `DE` zusätzlich DWD |
| `WEATHER_LANGUAGE` | `de` | Sprache von Ortssuche und DWD-Warnungen (`de` oder `en`) |
| `WEATHER_CONTACT` | leer | E-Mail-Adresse oder Website. Die Nutzungsbedingungen von MET Norway verlangen einen Kontakt; ohne Wert wird MET Norway übersprungen |
| `WEATHER_PROVIDERS` | alle | Kommagetrennt: `open-meteo`, `open-meteo-air`, `met-norway`, `bright-sky`, `meteoalarm` |
| `WEATHER_WARNING_REGIONS` | leer | Gebietsnamen für MeteoAlarm-Warnungen am Standardort, z.B. `Zürich,Winterthur`. Leer bedeutet der Ortsname |
| `WEATHER_TIMEOUT_SECONDS` | `10` | Zeitlimit pro Anbieter |

### Netzwerk

| Variable | Standard | Bedeutung |
|---|---|---|
| `NETWORK_TARGETS` | DNS-Server, Open-Meteo | Ziele für den Erreichbarkeitstest, `Name=host:port`, kommagetrennt, z.B. `NAS=192.168.1.20:445,Router=192.168.1.1:80` |
| `NETWORK_PROBE_INTERVAL_SECONDS` | `30` | Abstand der Tests |
| `NETWORK_PROBE_TIMEOUT_SECONDS` | `2` | Zeitlimit pro Verbindung |

Die Ziele kommen nur aus `.env`. Über die Oberfläche lassen sich keine Ziele eingeben, damit das Backend nicht für Port-Scans missbraucht werden kann.

### Smart Home

Hue wird im Modul **Smart Home › Verbindungen** gekoppelt und braucht keine Variable. Alle Werte lassen sich auch auf der Einstellungsseite setzen. Details: [Smart Home](10-smarthome.md).

| Variable | Standard | Bedeutung |
|---|---|---|
| `SMARTHOME_DEMO_ENABLED` | `false` | Beispielgeräte anzeigen |
| `SMARTHOME_POLL_SECONDS` | `60` | Abfrageintervall der Cloud-Anbieter (15–3600; Google mindestens 60) |
| `SMARTTHINGS_TOKEN` | leer | Personal Access Token (neue Tokens gelten 24 Stunden) |
| `SMARTTHINGS_CLIENT_ID`, `SMARTTHINGS_CLIENT_SECRET` | leer | OAuth-Client einer SmartThings-API-App |
| `GOOGLE_SDM_PROJECT_ID` | leer | Device-Access-Projekt-ID (UUID) |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | leer | OAuth-Client (Google Cloud, Webanwendung) |

### Prozess-Simulation

| Variable | Standard | Bedeutung |
|---|---|---|
| `PROCESS_SIMULATION_ENABLED` | `true` | Simulation der Batch-Anlage ein/aus |
| `PROCESS_TIME_FACTOR` | `10` | Simulierte Sekunden pro echter Sekunde (1–60) |
| `PROCESS_TARGET_TEMPERATURE` | `65` | Sollwert TIC-101 beim Aufheizen (30–90 °C) |
| `PROCESS_HOLD_SECONDS` | `120` | Haltezeit in simulierten Sekunden |
| `PROCESS_FILL_LEVEL` | `60` | Füllziel des Reaktors in Prozent |

### Git-Apps (Notizen, Aufgaben, Ausgaben)

Jede App hat ein eigenes Repository. Ohne URL arbeitet sie mit einem rein lokalen Repository (versioniert, aber ohne Synchronisation). Einrichtung Schritt für Schritt: [Git-Apps](08-git-apps.md).

| Variable | Standard | Bedeutung |
|---|---|---|
| `NOTES_REPO_URL`, `TASKS_REPO_URL`, `LEDGER_REPO_URL`, `CALENDAR_REPO_URL` | leer | `https://host/pfad.git`, `ssh://git@host/pfad.git` oder `git@host:pfad.git`; ohne Zugangsdaten in der URL |
| `NOTES_REPO_BRANCH`, `TASKS_REPO_BRANCH`, `LEDGER_REPO_BRANCH`, `CALENDAR_REPO_BRANCH` | `main` | Branch |
| `NOTES_REPO_TOKEN`, `TASKS_REPO_TOKEN`, `LEDGER_REPO_TOKEN`, `CALENDAR_REPO_TOKEN` | leer | Zugriffstoken für HTTPS (nur Lese- und Schreibrechte auf dieses eine Repository) |
| `GIT_HTTPS_USERNAME` | `x-access-token` | Benutzername zum Token; GitLab: `oauth2`, Gitea: dein Benutzername |
| `GIT_SSH_KEY_PATH` | leer | privater Schlüssel für SSH-URLs (Deploy-Key ohne Passphrase) |
| `GIT_SYNC_INTERVAL_SECONDS` | `300` | Abstand der automatischen Synchronisation; `0` schaltet sie ab (Änderungen werden trotzdem sofort gepusht) |
| `GIT_TIMEOUT_SECONDS` | `60` | Zeitlimit pro Git-Befehl |
| `GIT_REPOS_DIR` | `data/repos` | Ablage der lokalen Klone, relativ zum Projektordner |
| `LEDGER_CURRENCY` | `CHF` | Währung des Haushaltsbuchs |

## Passwörter ändern

Die Datenbank-Container übernehmen ihre Passwörter **beim ersten Start** und speichern sie in ihren Volumes. Wird `.env` später mit neuen Passwörtern erzeugt, passen die Volumes nicht mehr dazu. Dafür gibt es zwei Wege:

- **Daten werden nicht gebraucht:** im Menü unter `d` **Daten & Backups** die betroffene Datenbank zurücksetzen. Beim nächsten Start übernimmt der Container die neuen Passwörter.
- **Daten sollen erhalten bleiben:** die alten Werte aus der Sicherung `.env.bak-<zeit>` in die neue `.env` übernehmen.

Für PostgreSQL gibt es zusätzlich Backups (siehe [Betrieb](03-betrieb.md#backups)).

## Ports ändern

Den gewünschten Port in `.env` eintragen, z.B. `POSTGRES_PORT=5433`, und die zugehörige URL anpassen. Danach den betroffenen Dienst neu starten. `setup --force` passt die URL selbst an, erzeugt dabei aber auch neue Passwörter (siehe oben).
