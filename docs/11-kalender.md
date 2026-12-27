# Kalender

## Zweck

Das Modul **14 – Kalender** zeigt Termine und fällige Aufgaben in einer gemeinsamen Ansicht:

| Quelle | Inhalt | Schreiben |
|---|---|---|
| Termine | eigene Termine, als Markdown-Dateien im Git-Repository `calendar` | Controller, Administrator |
| Aufgaben | Aufgaben mit Fälligkeitsdatum aus der App „Aufgaben“ (Repository `tasks`) | abhaken und neu anlegen: Controller, Administrator |
| Home Assistant | Kalender aus Home Assistant (ohne Home Assistant: Demo-Daten) | nur lesen |

Ansichten: Monat, Woche, Tag und Agenda (14 Tage). Links stehen eine Monatsübersicht mit Markierungen, die Quellenauswahl, die fälligen Aufgaben (überfällig, heute, demnächst) und eine Schnelleingabe für Aufgaben.

## Architektur

```text
Frontend                                   Backend
───────────────────────────────────────    ─────────────────────────────────────────────────
m14-calendar                               api/calendar
  PlannerPage ── store ── GET /calendar ──▶   ├─ services/calendar  ── Repository "calendar"
                         POST/PUT/DELETE      │    (Dateiformat, Serien, iCalendar)
                         /calendar/events     ├─ services/tasks     ── Repository "tasks"
                         PATCH /tasks/…       └─ home provider      ── Home Assistant / Demo
@app/components
  PlannerCalendar, PlannerMonth, PlannerTimeGrid, PlannerAgenda,
  MiniCalendar, EventEditor, RecurrencePicker, EventCard, DueTodoList, TodoQuickAdd
```

`GET /calendar?start=…&end=…` liefert alles für einen Zeitraum in einer Antwort: einzelne Vorkommen der Termine (Serien bereits aufgelöst), fällige Aufgaben und den Zustand jeder Quelle. Fällt Home Assistant aus, bleibt der Kalender nutzbar; die Quelle wird als „nicht erreichbar“ markiert.

## Verwendung

| Aktion | Bedienung |
|---|---|
| Termin anlegen | „Neuer Termin“, oder in Woche/Tag auf eine freie Stelle klicken (Raster 30 Minuten), im Monat auf einen leeren Tag |
| Termin ansehen | Termin anklicken; Termine aus Home Assistant sind schreibgeschützt (Schloss-Symbol) |
| Bearbeiten | in den Details „Bearbeiten“. Bei Serien gilt die Änderung für die ganze Serie |
| Löschen | bei Serien wählbar: „Nur diesen Termin“ (Ausnahme) oder „Ganze Serie“ |
| Tag öffnen | auf die Tageszahl oder „+N“ klicken |
| Aufgabe abhaken | Kästchen im Kalender oder in „Fällige Aufgaben“ |
| Aufgabe anlegen | Schnelleingabe links: Text, Fälligkeit (vorbelegt mit dem gewählten Tag), Liste |
| Quellen ausblenden | Häkchen unter „Kalender“; die Auswahl bleibt im Browser gespeichert |
| Export | „iCalendar (.ics)“ lädt alle eigenen Termine samt Serien und Ausnahmen herunter |

Berechtigungen: Alle angemeldeten Benutzer lesen und exportieren. Controller und Administratoren schreiben.

## Dateiformat

Eine Datei pro Termin unter `events/<jahr>/<datum>-<titel>-<id>.md`. Ändert sich Datum oder Titel, wird die Datei im selben Commit verschoben.

```markdown
---
id: 3f9c2a1b
title: Teammeeting
start: '2027-01-04T10:00:00+01:00'
end: '2027-01-04T11:00:00+01:00'
location: Sitzungszimmer 2
color: '#43a047'
repeat:
  freq: weekly
  interval: 1
  weekdays: [MO, WE]
  until: '2027-06-30'
exdates:
- '2027-01-06'
---

Agenda im Wiki, Protokoll rotierend.
```

| Feld | Bedeutung |
|---|---|
| `start`, `end` | mit Uhrzeit: ISO 8601 **mit** Zeitzonen-Offset. Ganztägig: Datum, `end` ist der **letzte Tag** (inklusive) |
| `all_day` | `true` für ganztägige Termine (wird bei reinen Datumswerten auch ohne das Feld erkannt) |
| `repeat.freq` | `daily`, `weekly`, `monthly`, `yearly` |
| `repeat.interval` | alle n Tage/Wochen/Monate/Jahre (1–99) |
| `repeat.weekdays` | nur bei `weekly`: `MO` … `SU` |
| `repeat.until` / `repeat.count` | Ende der Serie: Datum oder Anzahl (höchstens eines von beiden) |
| `exdates` | Tage, an denen ein Serientermin ausfällt |
| Text nach dem Front-Matter | Notizen |

Von Hand angelegte Dateien genügen mit `title` und `start`; fehlt die `id`, gilt das letzte Segment des Dateinamens.

### Serien und Zeitzone

Serien werden in der Ortszeit von `HOME_TIMEZONE` aufgelöst. Ein Termin jeden Montag um 10:00 bleibt deshalb auch nach der Umstellung auf Sommerzeit um 10:00 (der Offset wechselt von `+01:00` auf `+02:00`). Ein monatlicher Termin am 31. entfällt in Monaten ohne 31. Tag (Regel nach RFC 5545). Pro Abfrage werden höchstens 2000 Vorkommen je Serie und höchstens 400 Tage geliefert.

Im Browser werden die Zeiten in dessen Zeitzone angezeigt. Für Termine anlegen und anzeigen sollten Browser und `HOME_TIMEZONE` übereinstimmen.

## Konfiguration

```text
CALENDAR_REPO_URL=https://github.com/<name>/kalender.git
CALENDAR_REPO_BRANCH=main
CALENDAR_REPO_TOKEN=github_pat_...
```

Ohne URL arbeitet der Kalender mit einem lokalen Repository. Einrichtung, Tokens, Synchronisation und Konflikte wie bei den anderen [Git-Apps](08-git-apps.md). Alle drei Werte lassen sich auch in der [Einstellungsseite](09-einstellungen.md) im Bereich „Git“ setzen.

Beim ersten Start mit leerem Repository legt das Backend einige Beispieltermine an (darunter Serien). Sie lassen sich wie alle Termine löschen.

## API

| Methode | Pfad | Rolle | Inhalt |
|---|---|---|---|
| GET | `/api/v1/calendar?start=YYYY-MM-DD&end=YYYY-MM-DD&home=true` | alle | Agenda: `events`, `todos`, `sources` für `[start, end)` |
| GET | `/api/v1/calendar/events/{id}` | alle | gespeicherter Termin mit Serie und Ausnahmen |
| POST | `/api/v1/calendar/events` | Controller | Termin anlegen |
| PUT | `/api/v1/calendar/events/{id}` | Controller | Termin ersetzen |
| DELETE | `/api/v1/calendar/events/{id}?occurrence=YYYY-MM-DD` | Controller | löschen; mit `occurrence` nur dieses Vorkommen einer Serie |
| GET | `/api/v1/calendar/export.ics` | alle | iCalendar-Datei (RFC 5545) |

Aufgaben werden über die bestehende API der App „Aufgaben“ geändert (`PATCH /api/v1/tasks/{liste}/items/{id}`).

## Sicherheit

- Eingaben werden serverseitig geprüft: Titel 1–200 Zeichen, Ende nach Beginn, Dauer höchstens 366 Tage, Zeitangaben nur mit Offset, Farben nur als Theme-Name oder `#hex`, Serienende nicht vor dem Beginn.
- Termin-IDs sind auf `[a-z0-9]{4,16}` beschränkt; Dateipfade entstehen ausschliesslich im Backend.
- Abfragezeitraum höchstens 400 Tage, Serien höchstens 2000 Vorkommen: schützt vor teuren Anfragen.
- Im iCalendar-Export werden Sonderzeichen nach RFC 5545 maskiert und lange Zeilen gefaltet; Zeilenumbrüche im Text können keine eigenen Felder einschleusen.
- Notizen werden als Text angezeigt, nicht als HTML.

## Testing

| Ebene | Datei |
|---|---|
| Backend: Dateiformat, Serien über Sommerzeit, Ausnahmen, ICS, API und Rollen | `backend/tests/test_calendar.py` |
| Komponenten | `frontend/shared/components/test/planner.test.ts` |
| Store | `frontend/modules/m14-calendar/test/store.test.ts` |
| End-to-End | `e2e/calendar.spec.ts` |

## Troubleshooting

| Problem | Lösung |
|---|---|
| „Home Assistant ist nicht erreichbar“ | `HA_URL` und `HA_TOKEN` prüfen; die Quelle lässt sich links ausblenden |
| Termin um eine Stunde verschoben | Browser-Zeitzone und `HOME_TIMEZONE` vergleichen |
| Von Hand geänderte Datei fehlt | Front-Matter prüfen: `start` muss ein Datum oder eine Zeit mit Offset sein; im Backend-Log steht die übersprungene Datei |
| Aufgaben fehlen im Kalender | nur Aufgaben **mit** Fälligkeitsdatum erscheinen; Quelle „Aufgaben“ eingeblendet? |
