# Installation

## Voraussetzungen

| Software | Version | Zweck |
|---|---|---|
| Python | 3.12 bis 3.14 | Backend und Control Center |
| Poetry | 2.x | Python-Abhängigkeiten |
| Node.js | 22 oder neuer | Frontend (Vite) |
| pnpm | 12.x (Version in `package.json` festgelegt) | Frontend-Abhängigkeiten |
| Docker | Docker Desktop bzw. Docker Engine mit Compose v2 | PostgreSQL, Redis, InfluxDB |
| Git | 2.30+ | Projekt holen und aktualisieren; zur Laufzeit für Notizen, Aufgaben und Ausgaben |

Ohne Docker läuft die Anwendung nicht, denn alle Datenbanken laufen ausschliesslich in Containern.

### Windows

1. **Python:** Installer von [python.org](https://www.python.org/downloads/windows/), dabei „Add python.exe to PATH“ aktivieren. Danach stehen `python` und `py` zur Verfügung. Das Python aus MSYS2 bzw. UCRT64 eignet sich nicht, weil es für viele Pakete keine fertigen Wheels gibt.
2. **Poetry:** in PowerShell

   ```powershell
   py -m pip install --user pipx
   py -m pipx ensurepath
   ```

   Danach ein neues Terminal öffnen und `pipx install poetry` ausführen.
3. **Node.js und pnpm:** LTS-Installer von [nodejs.org](https://nodejs.org/). Danach in einem Terminal mit Administratorrechten `corepack enable` ausführen. Damit steht `pnpm` in der Version aus `package.json` bereit. Ein separat installiertes pnpm (ab Version 11) wechselt ebenfalls automatisch auf diese Version.
4. **Docker Desktop:** von [docker.com](https://www.docker.com/products/docker-desktop/) mit dem WSL-2-Backend installieren und starten.

Das Control Center läuft in jedem Terminal: Windows Terminal, PowerShell, cmd, Git Bash, MSYS2 und im Terminal- oder Run-Fenster der IDE. In Git Bash und MSYS2 solltest du sicherstellen, dass `python` auf das Python von python.org zeigt: `python -c "import sys; print(sys.executable)"` muss einen Pfad unter `...\Programs\Python\` ausgeben, nicht unter `msys64`.

### Linux

```bash
# Debian/Ubuntu (Python 3.12+ vorausgesetzt)
sudo apt install python3 python3-venv pipx
pipx install poetry
# Node.js 22+ (z.B. über nodejs.org oder die Paketquelle von NodeSource), danach:
corepack enable
# Docker Engine + Compose-Plugin nach docs.docker.com/engine/install
```

### macOS

```bash
brew install python@3.13 pipx node
pipx install poetry
corepack enable
brew install --cask docker   # Docker Desktop, danach einmal starten
```

### Prüfen

```text
python --version     # 3.12 oder neuer
poetry --version
node --version       # v22 oder neuer
pnpm --version
docker info          # muss ohne Fehler antworten
```

## Projekt installieren

Alle Befehle laufen im Projektordner und funktionieren auf allen Systemen gleich:

```text
git clone <repository-url> modular-admin
cd modular-admin
poetry install
pnpm install
```

- `poetry install` legt die Python-Umgebung **im Projekt** an (`.venv`, festgelegt in `poetry.toml`). Eine andere aktivierte Umgebung, etwa aus der IDE, spielt keine Rolle.
- `pnpm install` installiert die Frontend-Abhängigkeiten aller Workspace-Pakete. Install-Skripte von Paketen sind blockiert, ausser den in `pnpm-workspace.yaml` unter `allowBuilds` freigegebenen (`esbuild`).
- `pnpm self-update` bitte nicht im Projektordner ausführen: Es ändert die festgelegte pnpm-Version in `package.json`.

Sind mehrere Python-Versionen installiert, wählst du die Version für das Projekt vor `poetry install` mit `poetry env use 3.13` aus.

## Konfiguration erzeugen

```text
python admin.py setup
```

Der Befehl erzeugt `.env` aus `.env.example`. Er erzeugt zufällige Passwörter für die Datenbank-Container und die Anmeldung und berechnet die Verbindungs-URLs. Die Login-Daten erscheinen in der Ausgabe; du findest sie später auch unter **Werkzeuge › Konfiguration**. Details: [Konfiguration](02-konfiguration.md).

## Installation prüfen

```text
python admin.py doctor
```

Der Befehl prüft Python, Poetry, die Projekt-Umgebung, Node.js, pnpm und Docker. Ausserdem prüft er, ob die Datenbank-Definitionen zu `docker/compose.yaml` passen, ob `.env` vollständig ist und ob die Frontend-Abhängigkeiten installiert sind. Steht in jeder Zeile `ok`, ist die Installation vollständig. Ein fehlender Frontend-Build ist kein Fehler; er wird nur für den Produktionsmodus gebraucht.

## Erster Start

```text
python admin.py
```

Im Menü `1` eingeben (**Alles starten · Entwicklung**). Docker lädt beim ersten Mal die Images für PostgreSQL, Redis und InfluxDB herunter, das dauert einige Minuten. Danach öffnet `o` die Anwendung im Browser. Wie es weitergeht: [Betrieb](03-betrieb.md).

## Aktualisieren

```text
python admin.py stop app
git pull
poetry install
pnpm install
python admin.py
```

Kommen in einer neuen Version Datenbanken oder Variablen hinzu, meldet `python admin.py doctor` eine unvollständige `.env`. Dann erzeugt `python admin.py setup --force` sie neu und sichert die alte Datei vorher. Beachte dabei den Hinweis zu den Passwörtern in [Konfiguration](02-konfiguration.md#passwörter-ändern).

## Entfernen

```text
python admin.py stop all
```

Danach im Menü unter `d` **Daten & Backups** die Volumes zurücksetzen, wenn die Daten gelöscht werden sollen. Zum Schluss den Projektordner löschen; er enthält `.venv`, `node_modules`, `.run` und `.env`. Ausserhalb des Projektordners legt die Anwendung keine Dateien an, ausgenommen die Docker-Images und -Volumes.
