# Git-Apps: Notizen, Aufgaben, Ausgaben, Kalender

## Zweck

Notizen, Aufgaben, Ausgaben und Kalender-Termine speichern ihre Daten nicht in PostgreSQL, sondern als Markdown-Dateien in je einem eigenen, privaten Git-Repository. Dadurch gilt:

- Die Daten sind lesbar und lassen sich auch ohne die Anwendung bearbeiten, z.B. in VS Code, Obsidian oder direkt auf GitHub.
- Jede Änderung ist ein Commit mit dem angemeldeten Benutzer als Autor. Der Verlauf ist vollständig, und jede Fassung lässt sich wiederherstellen.
- Das Remote-Repository ist zugleich Backup und Synchronisation zwischen mehreren Installationen.

Ohne Remote-URL arbeitet jede App mit einem rein lokalen Repository (Status „Nur lokal“). Die Versionierung funktioniert dann trotzdem.

## Architektur

```text
Frontend                                   Backend                                 Git
───────────────────────────────────────    ──────────────────────────────────────  ─────────────────
m08-notes ─┐                               api/notes ── services/notes ─┐
m09-tasks ─┼─ @app/repos (RepoBar, Store)  api/tasks ── services/tasks ─┼─ gitrepo/ ─  data/repos/notes ⇄ Remote
m10-ledger ┘  @app/components              api/ledger ─ services/ledger ┘  (Registry)   data/repos/tasks ⇄ Remote
              (Editor, Diff, Tabellen …)   api/repos (Status, Sync)                     data/repos/ledger ⇄ Remote
```

| Ebene | Aufgabe |
|---|---|
| `services/gitrepo/` | einzige Stelle, die `git` aufruft: Klonen, Lesen, Schreiben mit Commit, Verlauf, Synchronisation, Pfad- und URL-Prüfung |
| `RepoRegistry` | kennt alle Repositories; synchronisiert nach jeder Änderung (im Hintergrund) und periodisch |
| Fach-Services | übersetzen zwischen Markdown-Datei und Datenmodell; kennen Git nur über `read`, `write`, `delete`, `move`, `log` |
| `@app/repos` | Status-Leiste mit Synchronisieren und „Remote übernehmen“, für jede App gleich |
| Module m08–m10, m14 | verbinden API und Komponenten; enthalten keine Git-Logik |

## Voraussetzungen

- Git 2.30 oder neuer auf dem Rechner des Backends (`python admin.py doctor` prüft es).
- Pro App ein **privates**, leeres Repository, z.B. `notizen`, `aufgaben`, `ausgaben`, `kalender`. Ein bereits befülltes Repository geht auch; die App liest dann die vorhandenen `.md`-Dateien.

## Einrichtung

### Variante A: HTTPS mit Token (empfohlen)

**GitHub:** Settings › Developer settings › Personal access tokens › *Fine-grained tokens*

1. „Only select repositories“ und nur das eine Repository wählen.
2. Permission „Contents: Read and write“ setzen, sonst nichts.
3. Ablaufdatum festlegen.

**GitLab:** Repository › Settings › Access tokens

1. Rolle „Developer“ wählen.
2. Scopes `read_repository` und `write_repository` setzen.
3. In `.env` zusätzlich `GIT_HTTPS_USERNAME=oauth2` eintragen.

**Gitea / Forgejo:** Einstellungen › Anwendungen › Token mit `repository: read and write`.

In `.env`:

```text
NOTES_REPO_URL=https://github.com/<name>/notizen.git
NOTES_REPO_TOKEN=github_pat_...
TASKS_REPO_URL=https://github.com/<name>/aufgaben.git
TASKS_REPO_TOKEN=github_pat_...
LEDGER_REPO_URL=https://github.com/<name>/ausgaben.git
LEDGER_REPO_TOKEN=github_pat_...
CALENDAR_REPO_URL=https://github.com/<name>/kalender.git
CALENDAR_REPO_TOKEN=github_pat_...
```

Ein eigenes Token pro Repository begrenzt den Schaden, falls eines davon in falsche Hände gerät. Das Token gehört nie in die URL; URLs mit Zugangsdaten lehnt das Backend beim Start ab.

### Variante B: SSH mit Deploy-Key

```text
ssh-keygen -t ed25519 -N "" -f ~/.ssh/modular-admin
```

Den öffentlichen Schlüssel (`modular-admin.pub`) im Repository als Deploy-Key **mit Schreibzugriff** hinterlegen. Ein Deploy-Key gilt bei GitHub nur für ein Repository; für vier Repositories braucht es deshalb vier Schlüssel oder einen Maschinenbenutzer. Der Pfad in `.env` gilt für alle Apps:

```text
NOTES_REPO_URL=git@github.com:<name>/notizen.git
GIT_SSH_KEY_PATH=C:/Users/<name>/.ssh/modular-admin
```

Beim ersten Kontakt wird der Host-Schlüssel des Servers gespeichert (`accept-new`); ein späterer Wechsel wird abgelehnt.

### Übernehmen

```text
python admin.py restart backend
```

Beim Start klont das Backend die Repositories nach `data/repos/<app>`. Ist das Remote leer, legt es einen ersten Commit an und pusht ihn. Ist es nicht erreichbar, startet die App mit einem lokalen Repository und überträgt die Änderungen später.

## Verwendung

| App | Bedienung |
|---|---|
| Notizen | Ordner und Tags links, Editor mit Modi Bearbeiten / Geteilt / Vorschau, Anheften, Verschieben, Verlauf mit Vergleich zur aktuellen Fassung und „Diese Version übernehmen“ |
| Aufgaben | Listen links, Schnelleingabe mit Syntax `Text !hoch @2026-12-24 #tag`, Reihenfolge, „Erledigte entfernen“, Übersicht der fälligen Aufgaben |
| Ausgaben | Monatsauswahl, Buchungen erfassen und bearbeiten, Auswertung nach Kategorie, Ausgaben pro Tag, Jahresübersicht |
| Kalender | Monat, Woche, Tag, Agenda; Termine mit Serien, fällige Aufgaben abhaken; Details in [Kalender](11-kalender.md) |

Berechtigungen: Alle angemeldeten Benutzer lesen. Controller und Administratoren schreiben und synchronisieren. „Remote übernehmen“ ist Administratoren vorbehalten.

## Dateiformate

### Notizen

Eine Datei pro Notiz, Ordner sind echte Verzeichnisse. Metadaten stehen im YAML-Front-Matter:

```markdown
---
title: Heizung Wartung
tags:
- haus
- termin
created: '2026-12-20T13:54:56+00:00'
updated: '2026-12-20T13:54:56+00:00'
---

# Heizung Wartung

- [x] Termin vereinbaren
- [ ] Filter bestellen
```

Dateien ohne Front-Matter werden ebenfalls angezeigt; der Titel kommt dann aus der ersten Überschrift oder dem Dateinamen.

### Aufgaben

Eine Datei pro Liste unter `lists/<name>.md`. Jede Aufgabe ist eine Zeile:

```markdown
- [ ] Kaffeebohnen !high @2026-12-24 #coop <!-- id:1dc07d74 -->
- [x] Milch <!-- id:f67fe58b -->
```

`!high`, `!medium`, `!low` ist die Priorität, `@` das Fälligkeitsdatum, `#` ein Tag. Die ID im Kommentar hält die Aufgabe über Änderungen hinweg stabil. Fehlt sie (z.B. bei einer von Hand ergänzten Zeile), leitet die App eine stabile ID aus dem Zeileninhalt ab und schreibt sie beim nächsten Speichern der Liste.

### Ausgaben

Eine Datei pro Monat unter `<jahr>/<jahr>-<monat>.md` mit einer Markdown-Tabelle:

```markdown
| Datum | Beschreibung | Kategorie | Art | Betrag | Konto | ID |
|---|---|---|---|---:|---|---|
| 2026-12-01 | Miete | Wohnen | Ausgabe | 1850.00 | Konto | 7f7abb44 |
| 2026-12-01 | Lohn | Einkommen | Einnahme | 6200.00 | Konto | fa84b77b |
```

Beträge sind immer positiv; die Spalte „Art“ unterscheidet Ausgabe und Einnahme.

### Kalender

Eine Datei pro Termin unter `events/<jahr>/<datum>-<titel>-<id>.md`. Format und Serienregeln: [Kalender › Dateiformat](11-kalender.md#dateiformat).

## Synchronisation und Konflikte

Ablauf nach jeder Änderung und alle `GIT_SYNC_INTERVAL_SECONDS`:

1. `fetch` vom Remote.
2. Lokale Commits mit `rebase` auf den Remote-Stand setzen.
3. `push`, falls lokale Commits ausstehen.

| Situation | Verhalten |
|---|---|
| Remote nicht erreichbar | Commits bleiben lokal, Status zeigt ↑ Anzahl; nächster Versuch beim nächsten Sync |
| Verschiedene Dateien geändert | wird automatisch zusammengeführt |
| Dieselbe Datei lokal und im Remote geändert | `rebase` wird abgebrochen, nichts geht verloren, Status „Konflikt“ |
| Zwei Benutzer bearbeiten dieselbe Notiz | der zweite erhält beim Speichern den Dialog „Zwischenzeitlich geändert“ mit Vergleich und wählt seine Fassung oder die vom Server |

Einen Konflikt löst du so:

- **Im Remote:** die Datei dort bereinigen, dann „Synchronisieren“.
- **Remote übernehmen (Administrator):** der lokale Stand wird als Branch `backup/<zeit>` gesichert, danach gilt der Remote-Stand. Den Backup-Branch kannst du später zusammenführen oder löschen.

## Sicherheit

- `git` läuft ohne Shell mit fester Argumentliste; Hooks, fsmonitor sowie System- und Benutzer-Konfiguration sind abgeschaltet. Ein Repository kann also keinen Code auf dem Server ausführen.
- Das Token wird nur per Umgebungsvariable als HTTP-Header für den Host des Repositorys übergeben. Es steht weder in `.git/config` noch in Logs; Fehlermeldungen werden geschwärzt.
- Dateipfade aus der API werden streng geprüft (nur `.md`, kein `..`, keine versteckten Dateien, keine symbolischen Links).
- Markdown wird ohne HTML gerendert.

Weitere Massnahmen: [Sicherheit](05-sicherheit.md).

## Weitere App hinzufügen

Beispiel: ein Leseprotokoll `books`.

1. **Konfiguration** (`backend/app/core/config.py`): `books_repo_url`, `books_repo_branch`, `books_repo_token` nach dem Muster der bestehenden Apps, und die URL in `_valid_remotes` aufnehmen. In `.env.example` dokumentieren.
2. **Registry** (`backend/app/main.py`, `build_repos`): einen weiteren `RepoConfig(key="books", …)` anlegen. Status und Synchronisation sind damit sofort unter `/api/v1/repos` verfügbar.
3. **Service** (`backend/app/services/books.py`): Dateiformat festlegen und nur über `GitRepository` lesen und schreiben. `services/tasks.py` ist eine kompakte Vorlage. Mehrschrittige Änderungen laufen unter `repo.lock`.
4. **API und Modelle:** `backend/app/models/repos.py`, `backend/app/api/books.py`; Lesen mit `CurrentUser`, Schreiben mit `ControllerUser`. Router in `main.py` eintragen, dann `python admin.py api`.
5. **Frontend:** `python admin.py module new books --icon mdi-book-open-variant`, im Modul `@app/repos` als Abhängigkeit eintragen, `<RepoBar repo-key="books" ns="books.repo" />` einbinden und `repoMessages` in die Übersetzungen übernehmen. Die Ansicht aus vorhandenen Komponenten zusammensetzen (z.B. `FileTree`, `MarkdownView`, `CommitHistory`).
6. **Tests:** Service-Test nach dem Muster von `backend/tests/test_git_apps.py`, Store-Test im Modul, E2E-Test in `e2e/git-apps.spec.ts`.

## Troubleshooting

Siehe [Fehlerbehebung › Git-Apps](06-fehlerbehebung.md#git-apps).
