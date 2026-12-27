# Fehlerbehebung

Die erste Anlaufstelle ist immer:

```text
python admin.py doctor
```

Für einen Dienst, der nicht startet, zeigt die Seite des Dienstes im Control Center die Ursache im Live-Log, ebenso `python admin.py logs <dienst>`.

## Installation und Start

| Problem | Ursache | Lösung |
|---|---|---|
| „Die Python-Umgebung des Projekts fehlt“ | `poetry install` noch nicht ausgeführt | `poetry install` im Projektordner |
| `python` wird nicht gefunden (Windows) | Python nicht im PATH | `py admin.py` verwenden oder Python mit „Add to PATH“ neu installieren |
| `poetry` wird nicht gefunden | Poetry fehlt oder das Terminal ist noch alt | Poetry installieren ([Installation](01-installation.md)), neues Terminal öffnen |
| `poetry install` legt keine `.venv` im Projekt an | globale Poetry-Einstellung überschreibt das Projekt | `poetry config --list` prüfen; `poetry.toml` im Projekt muss vorhanden sein |
| `poetry install` meldet die falsche Python-Version | Standard-Python ist älter als 3.12 | `poetry env use 3.13`, dann `poetry install` |
| „Zugriff verweigert“ bei `poetry install` (Windows) | Control Center läuft noch und hält Dateien in `.venv` offen | Control Center mit `q` schliessen, erneut ausführen |
| Doctor: Projekt-Umgebung „ausserhalb von .venv“ | Aufruf über ein anderes Python, z.B. `python -m admin_cli` | mit `python admin.py` starten |
| Doctor: „Frontend-Abhängigkeiten fehlen“ | `pnpm install` nicht ausgeführt | `pnpm install` |
| `pnpm` wird nicht gefunden | Corepack nicht aktiviert | `corepack enable` (unter Windows mit Administratorrechten) |
| `ERR_PNPM_IGNORED_BUILDS` (z.B. `esbuild`) | pnpm ab Version 11 blockiert Install-Skripte, die nicht freigegeben sind | Freigabe steht in `pnpm-workspace.yaml` unter `allowBuilds`; bei einem weiteren Paket dort ergänzen (oder `pnpm approve-builds`) |
| `package.json` zeigt nach `pnpm self-update` eine andere pnpm-Version | `self-update` ändert die Projekt-Version | Änderung zurücknehmen (`git checkout package.json`), dann `pnpm install` |
| Warnung „store … is not used because packages cannot be hard linked“ | Projekt und pnpm-Store liegen auf verschiedenen Laufwerken | harmlos; pnpm nutzt automatisch einen Store auf dem Laufwerk des Projekts |
| `poetry install` oder Start scheitert in MSYS2/UCRT64 | dort ist das MSYS2-Python aktiv statt python.org | `python -c "import sys; print(sys.executable)"` prüfen; Python von python.org verwenden, `.venv` löschen, `poetry install` |

## Docker und Datenbanken

| Problem | Ursache | Lösung |
|---|---|---|
| Docker „läuft nicht“ / „nicht verfügbar“ | Docker Desktop ist nicht gestartet | Docker Desktop starten; es gibt keinen Betrieb ohne Container |
| „Docker-Setup fehlt“ bzw. `.env` „unvollständig“ | `.env` fehlt oder es ist eine Datenbank hinzugekommen | `python admin.py setup` bzw. `setup --force` |
| Container bleibt „unhealthy“ oder der Login an der Datenbank scheitert | Volumes wurden mit alten Passwörtern angelegt | [Passwörter ändern](02-konfiguration.md#passwörter-ändern): Daten zurücksetzen oder alte Werte übernehmen |
| Erster Start dauert lange | Docker lädt die Images | einmalig einige Minuten abwarten; das Aktivitätsprotokoll meldet den Abschluss |
| Diagnose „Compose: nicht eingebunden“ | neue Datenbank ohne `include`-Eintrag | in `docker/compose.yaml` ergänzen ([Anleitung](../docker/datastores/README.md)) |
| Port einer Datenbank belegt | eine andere Installation nutzt denselben Port | Port in `.env` ändern ([Ports ändern](02-konfiguration.md#ports-ändern)) |

## Backend und Frontend

| Problem | Ursache | Lösung |
|---|---|---|
| Backend: „Konfigurationsfehler“ (Exit-Code 2) | Wert in `.env` fehlt oder ist ungültig | Meldung im Log lesen; `python admin.py setup --force` |
| Backend: „Datenbank-Container nicht erreichbar“ (Exit-Code 3) | Container gestoppt oder nicht gesund | im Dienst-Menü (`7`–`9`) Status und Log prüfen, Container neu starten |
| API antwortet `503 DATASTORE_UNAVAILABLE` | ein Container ist im Betrieb ausgefallen | Container im Dienst-Menü neu starten |
| Status „extern“ | ein fremder Prozess belegt den Port | diesen Prozess beenden oder `PORT` bzw. `FRONTEND_PORT` in `.env` ändern |
| Dienst bleibt bei „startet“ | Start dauert zu lange oder hängt | Log auf der Seite des Dienstes bzw. in `.run/logs/` prüfen |
| Status zeigt einen Dienst als gestoppt, obwohl er läuft | `.run/state.json` wurde gelöscht | den Prozess beenden (Status „extern“ zeigt den Port), dann neu starten |
| Login-Daten vergessen | Benutzer stehen in PostgreSQL, `.env` wirkt nur beim ersten Start | `python admin.py user password admin --admin` setzt ein neues Passwort (der PostgreSQL-Container muss laufen) |
| Anmeldung mit `ADMIN_PASSWORD` aus `.env` schlägt fehl | Passwort wurde nach dem ersten Start geändert | wie oben, oder das Passwort in der Oberfläche ändern |
| Wetter: Anbieter „Nicht verfügbar“ | keine Internetverbindung, Firewall/Proxy oder Dienst gestört | Datenquellen-Karte zeigt den Grund (`timeout`, `HTTP 503`, …); zwischengespeicherte Daten werden bis 24 h weiter angezeigt |
| Wetter: MET Norway fehlt | `WEATHER_CONTACT` ist leer | E-Mail oder Website eintragen (Nutzungsbedingungen von MET Norway), Backend neu starten |
| Wetter: keine Warnungen, obwohl MeteoAlarm welche zeigt | Gebietsname passt nicht zum Ortsnamen | `WEATHER_WARNING_REGIONS` mit den Gebietsnamen von meteoalarm.org setzen |
| Netzwerk: alle Ziele „Nicht erreichbar (dns failed)“ | keine Namensauflösung | Ziele mit IP-Adresse in `NETWORK_TARGETS` eintragen |
| Netzwerk: keine Verbindungsliste | dem Backend fehlt die Berechtigung (z.B. macOS) | ohne Bedeutung für den Rest; Backend nicht als root starten |
| Home-Dashboard zeigt Demo-Daten | `HA_URL` ist leer | [Home Assistant](02-konfiguration.md#home-assistant-optional) konfigurieren, Backend neu starten |

## Git-Apps

| Problem | Ursache | Lösung |
|---|---|---|
| Doctor: Git „nicht gefunden“, Apps zeigen „Nicht verfügbar“ (`503 REPOSITORY_UNAVAILABLE`) | `git` ist nicht installiert oder nicht im PATH | Git installieren ([Installation](01-installation.md)), Backend neu starten |
| Status „Synchronisationsfehler“ mit `Authentication failed` / `403` | Token falsch, abgelaufen oder ohne Schreibrecht | neues Token mit Lese- und Schreibrecht auf den Inhalt erzeugen, in `.env` eintragen, Backend neu starten |
| `Permission denied (publickey)` | Deploy-Key fehlt im Repository oder ohne Schreibzugriff | öffentlichen Schlüssel als Deploy-Key mit Schreibrecht hinterlegen; `GIT_SSH_KEY_PATH` prüfen |
| `Host key verification failed` | Host-Schlüssel des Servers hat sich geändert | Eintrag in `~/.ssh/known_hosts` prüfen und entfernen, falls der Wechsel erwartet war |
| Status „Konflikt“ | dieselbe Datei wurde lokal und im Remote geändert | lokale Commits bleiben erhalten; Konflikt im Remote auflösen und erneut synchronisieren oder als Administrator „Remote übernehmen“ (lokaler Stand wird als Branch `backup/<zeit>` gesichert) |
| Status „Nicht übertragene Änderungen“ (↑ Anzahl) | Remote nicht erreichbar (offline) | nichts tun: Änderungen werden lokal committet und beim nächsten Sync gepusht |
| Dialog „Zwischenzeitlich geändert“ | jemand anderes hat dieselbe Notiz gespeichert | im Dialog eigene Fassung behalten oder die Fassung vom Server laden |
| Remote-URL wird beim Start abgelehnt | Zugangsdaten in der URL oder unbekanntes Schema | URL ohne `user:pass@` eintragen, Token in `*_REPO_TOKEN` |
| Nach einem Wechsel der Repository-URL „Konflikt“ | der lokale Klon hat eine andere Geschichte als das neue Repository | als Administrator „Remote übernehmen“ (lokaler Stand landet auf `backup/<zeit>`) oder Ordner `data/repos/<app>` löschen und Backend neu starten |

## Einstellungen

| Problem | Ursache | Lösung |
|---|---|---|
| Token-Felder gesperrt, Hinweis „SETTINGS_SECRET_KEY fehlt“ | `.env` stammt aus einer Version vor 0.9 | `SETTINGS_SECRET_KEY` mit mindestens 32 Zufallszeichen in `.env` eintragen (oder `python admin.py setup --force`), Backend neu starten |
| Gespeicherte Tokens wirken nicht mehr, Log „SETTINGS_SECRET_KEY changed“ | Schlüssel wurde geändert | Tokens auf der Einstellungsseite neu eingeben |
| Speichern meldet `INVALID_SETTINGS` | Wert verletzt eine Regel (Bereich, Format, HA-URL ohne Token …) | Meldung nennt den Schlüssel; Wert korrigieren |
| Hinweis „Neustart nötig“ | Zeitzone und Telemetrie-Takt wirken erst nach einem Neustart | `python admin.py restart backend` |
| Wert in `.env` geändert, aber ohne Wirkung | auf der Einstellungsseite ist eine Überschreibung gespeichert (Quelle „Oberfläche“) | dort „Auf .env zurücksetzen“ und speichern |
| Log „Ignoring stored setting“ beim Start | gespeicherter Wert ist nach einem Update ungültig | Wert auf der Einstellungsseite neu setzen; die übrigen Überschreibungen gelten weiter |
| Komponenten-Standardwert ohne Wirkung | Seite nicht neu geladen, oder das Modul setzt die Prop selbst | Seite neu laden; explizite Props haben Vorrang |

## Kalender

| Problem | Ursache | Lösung |
|---|---|---|
| Hinweis „Home Assistant ist nicht erreichbar“ | `HA_URL` oder `HA_TOKEN` falsch, Home Assistant aus | Werte prüfen; die Quelle links ausblenden, der Rest funktioniert weiter |
| Termine um eine Stunde verschoben | Browser-Zeitzone weicht von `HOME_TIMEZONE` ab | beide angleichen |
| Von Hand bearbeiteter Termin fehlt | Front-Matter ungültig (z.B. Zeit ohne Offset) | Log „Skipping invalid calendar file“ prüfen, Datei korrigieren; Format in [Kalender](11-kalender.md#dateiformat) |
| Zeitraum abgelehnt (400) | Abfrage über mehr als 400 Tage | kleineren Zeitraum wählen |

## Smart Home

| Problem | Ursache | Lösung |
|---|---|---|
| „Press the link button …“ (`LINK_BUTTON`) | Link-Taste nicht oder vor mehr als 30 s gedrückt | Taste drücken, sofort **Verbinden** |
| „must be in the local network“ | Adresse ist öffentlich oder löst öffentlich auf | interne IP der Bridge verwenden (Hue-App › Bridges) |
| Hue „Fehler“ nach Router- oder Bridge-Tausch | andere IP oder anderes Zertifikat | Bridge neu koppeln |
| Hue-Suche „rate limited“ | Discovery-Dienst begrenzt Anfragen | IP von Hand eintragen |
| SmartThings „Anmeldung nötig … 24 h“ | Personal Access Token abgelaufen | neues Token in den Einstellungen oder OAuth einrichten |
| SmartThings-App lässt sich nicht anlegen (403) | kein Entwickler-Plan, alte CLI (`apps` statt `smartapps`) | Plan abschliessen, CLI aktualisieren |
| Google „redirect_uri_mismatch“ | Redirect-URI nicht genau so im OAuth-Client eingetragen | Adresse aus der Verbindungskarte kopieren und eintragen |
| Google nach 7 Tagen „Anmeldung nötig“ | OAuth-Zustimmungsbildschirm im Status „Testing“ | auf „In production“ stellen, neu verbinden |
| Google zeigt keine Geräte | im Google-Dialog Zuhause oder Geräte nicht freigegeben | über `nestservices.google.com/partnerconnections` Rechte anpassen, neu verbinden |
| „SETTINGS_SECRET_KEY is not configured“ | Schlüssel fehlt in `.env` | Schlüssel eintragen ([Einstellungen](09-einstellungen.md#tokens)) |
| Änderung aus der Hersteller-App erscheint verzögert | Cloud-Anbieter werden abgefragt | **Aktualisieren** oder `SMARTHOME_POLL_SECONDS` verkleinern |

## Tests

| Problem | Lösung |
|---|---|
| „TEST_DATABASE_URL is not set“ | Tests mit `python admin.py test` starten, nicht direkt mit pytest |
| E2E: „brauchen die Ports von Backend/Frontend“ | `python admin.py stop app`, dann `python admin.py test e2e` |
| E2E: Browser fehlt | `pnpm exec playwright install chromium` |
