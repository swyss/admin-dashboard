# Modular Admin

🌐 **Language** | [English](README_EN.md) | [Deutsch](README.md)

Modulare Admin-Plattform mit Python-Backend (FastAPI), Vue-3/Vuetify-Frontend und Datenbanken in Docker-Containern. Die ganze Anwendung wird über **einen einzigen Einstiegspunkt** gestartet und verwaltet:

```text
python admin.py
```

Das Control Center ist ein einfaches Menü im Terminal: Nummer eingeben, Enter. Es startet und stoppt die ganze Anwendung oder einzelne Teile: Backend, Frontend und jeden Datenbank-Container. Es kann jederzeit geschlossen und wieder geöffnet werden, ohne dass laufende Dienste beendet werden.

| Modul | Inhalt |
|---|---|
| **0 – Dashboard** | Live-Telemetrie (SSE), Verlauf aus InfluxDB, KPIs, Energiefluss, Prozessbild, Geräte, Alarme |
| **1 – Komponenten-Showcase** | 119 eigene Komponenten (Basis, Erweitert, Betrieb, Prozess, Smart Home, Kalender, Home, Wetter, Netzwerk & System, Beziehung, Hausautomation, Git & Dokumente) mit Props-Editor, Vue-Built-ins, alle Vuetify-Komponenten |
| **2 – Home** | Home-Assistant-Dashboard: Wetter, Kalender, Aufgaben, Pflanzenpflege (ohne Home Assistant: Wetter von Open-Meteo, Rest Demo-Daten) |
| **3 – Wetter** | Echte Wetterdaten für Europa von kostenlosen Diensten ohne API-Schlüssel: Open-Meteo, MET Norway, Bright Sky (DWD), MeteoAlarm |
| **4 – Netzwerk** | Schnittstellen, Durchsatz, TCP-Verbindungen, offene Ports, Erreichbarkeit konfigurierter Ziele |
| **5 – System** | CPU pro Kern, Speicher, Datenträger, Prozesse, Zustand der Datenbank-Container |
| **6 – Beziehung** | Gemeinsame Tage, Termine mit Countdown, Stimmung, geteilte Ausgaben, Pinnwand, Bucket List |
| **7 – Hausautomation** | Geräteverwaltung für Gateways, Controller, Viewer, Sensoren und Aktoren; Anlernen; Benutzer und Rollen; Protokoll |
| **8 – Notizen** | Markdown-Notizen in einem privaten Git-Repository: Ordner, Tags, Suche, Editor mit Vorschau, Verlauf mit Vergleich und Wiederherstellen |
| **9 – Aufgaben** | Aufgabenlisten als Markdown-Checklisten in einem eigenen Git-Repository: Priorität, Fälligkeit, Tags |
| **10 – Ausgaben** | Haushaltsbuch als Markdown-Tabelle pro Monat in einem eigenen Git-Repository: Kategorien, Monats- und Jahresübersicht |
| **11 – Prozess** | Simulierte Batch-Anlage: Prozessbild, Regler-Faceplates, Schrittkette, Verriegelungen, Charge, Verlauf |
| **12 – Einstellungen** | Nur Administratoren: Status aller Integrationen, Integrationen und Fachwerte live bearbeiten, Standardwerte aller Komponenten, Protokoll |
| **13 – Smart Home** | Philips Hue (lokal), Samsung SmartThings und Google Nest: Räume, Geräte mit Licht-, Farb-, Thermostat-, Schloss- und Rollladensteuerung, Szenen, Verbindungen |
| **14 – Kalender** | Termine (eigenes Git-Repository, Serien, iCalendar-Export), fällige Aufgaben abhaken und anlegen, Home-Assistant-Kalender; Monat, Woche, Tag, Agenda |

## Schnellstart

Voraussetzungen: Python 3.12+ (von python.org), Poetry, Node.js 22+ mit pnpm 12, Docker, Git. Wie du sie installierst, steht in der [Installationsanleitung](docs/01-installation.md).

```text
poetry install              # Python-Umgebung (.venv im Projekt)
pnpm install                # Frontend-Abhängigkeiten
python admin.py setup       # .env mit zufälligen Passwörtern erzeugen
python admin.py             # Menü öffnen, dann 1 (alles starten)
```

Unter Windows kann statt `python` auch `py` stehen.

## Dokumentation

| Dokument | Inhalt |
|---|---|
| [1 Installation](docs/01-installation.md) | Voraussetzungen, Installation des Projekts, erster Start, Aktualisieren, Entfernen |
| [2 Konfiguration](docs/02-konfiguration.md) | `.env`, alle Variablen, Passwörter, Ports, Home Assistant |
| [3 Betrieb](docs/03-betrieb.md) | Control Center, Befehle, Start-Modi, Logs, Datenbanken, Backups, Server-Betrieb |
| [4 Entwicklung](docs/04-entwicklung.md) | Architektur, neue Module und Datenbanken, API-Typen, Tests, Codequalität |
| [5 Sicherheit](docs/05-sicherheit.md) | Schutzmassnahmen in Backend, Docker und Konfiguration |
| [6 Fehlerbehebung](docs/06-fehlerbehebung.md) | Typische Probleme und Lösungen |
| [7 Dashboards](docs/07-dashboards.md) | Wetter-Anbieter, Netzwerk, System, Beziehung, Prozess, Hausautomation, Benutzer und Rollen |
| [8 Git-Apps](docs/08-git-apps.md) | Notizen, Aufgaben, Ausgaben, Kalender: Repositories einrichten, Dateiformate, Synchronisation, Konflikte, weitere Apps |
| [9 Einstellungen](docs/09-einstellungen.md) | Einstellungsseite: was bearbeitbar ist, Vorrang vor `.env`, Tokens, Live-Übernahme, Komponenten-Standardwerte |
| [10 Smart Home](docs/10-smarthome.md) | Hue koppeln, SmartThings (Token oder OAuth), Google Nest (Device Access), Rechte, Sicherheit, Grenzen |
| [11 Kalender](docs/11-kalender.md) | Termine, Serien, Aufgaben und Home Assistant im Kalender, Dateiformat, iCalendar, API |

## Projektstruktur

```text
modular-admin/
├── admin.py              einziger Einstiegspunkt (Control Center)
├── pyproject.toml        Python-Abhängigkeiten (Backend + CLI), Poetry
├── package.json          Frontend-Workspace, pnpm
├── .env.example          Vorlage für die Konfiguration
├── backend/              FastAPI-Backend
├── cli/                  Control Center (Menü und Befehle)
├── frontend/             Shell, Module, Komponenten, API-Typen
├── docker/               ein Container pro Datenbank (docker/datastores/)
├── e2e/                  Playwright-Tests
├── data/repos/           lokale Klone der Git-Apps (nicht eingecheckt)
└── docs/                 Dokumentation
```
