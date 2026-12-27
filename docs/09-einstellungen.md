# Einstellungen

## Zweck

Die Seite **Einstellungen** (nur Administratoren) bündelt alles, was sich im laufenden Betrieb sinnvoll ändern lässt:

| Reiter | Inhalt |
|---|---|
| Übersicht | Status aller Integrationen (Home Assistant, Wetterdienste, Netzwerk-Ziele, vier Git-Repositories, Prozess-Simulation) und die Infrastruktur-Werte aus `.env` (nur Anzeige, ohne Passwörter) |
| Integrationen | Home Assistant, Wetter, Netzwerk, Git-Apps, Prozess-Simulation, Dashboard |
| Komponenten | Standardwerte für die Eigenschaften aller eigenen Komponenten, mit Vorschau |
| Protokoll | Wer wann welche Schlüssel geändert oder zurückgesetzt hat |

## Architektur

```text
Einstellungsseite ──PUT /settings──▶ runtime.update()
                                       │ 1. Schlüssel gegen die Liste prüfen
                                       │ 2. .env + gespeicherte + neue Werte zusammensetzen
                                       │    und mit Settings validieren (wie beim Start)
                                       │ 3. in PostgreSQL speichern (Tokens verschlüsselt) + Protokoll
                                       │ 4. betroffene Services ersetzen (live)
                                       ▼
                     Home-Provider · Wetter · Netzwerk-Ziele · Git-Repositories · Prozess
```

Beim Start liest das Backend zuerst `.env`, danach die gespeicherten Überschreibungen. Ersetzte Clients werden nach 30 Sekunden geschlossen, damit laufende Anfragen fertig werden.

## Vorrang und Quellen

Jedes Feld zeigt seine Quelle:

| Quelle | Bedeutung |
|---|---|
| Standard | weder in `.env` noch auf der Seite gesetzt |
| .env | Wert aus `.env` |
| Oberfläche | auf der Seite gespeichert; hat Vorrang vor `.env` |

„Auf .env zurücksetzen“ entfernt die Überschreibung; danach gilt wieder der Wert aus `.env`.

**Bewusst nicht bearbeitbar** sind Datenbank-Verbindungen, Ports, Cookies, CORS, Rate-Limits, Startkonten, `GIT_SSH_KEY_PATH` und `SETTINGS_SECRET_KEY`. Sie bestimmen die Sicherheit und Erreichbarkeit der Anwendung selbst und bleiben in `.env`.

## Live oder Neustart

Alle Werte gelten sofort, ausser `HOME_TIMEZONE` und `TELEMETRY_INTERVAL_MS`. Diese sind mit „Neustart nötig“ markiert; nach dem Speichern erscheint ein Hinweis, bis das Backend neu gestartet ist:

```text
python admin.py restart backend
```

Beim Ändern einer Repository-URL setzt das Backend das Remote im bestehenden Klon um. Hat das neue Repository eine andere Geschichte, zeigt die App „Konflikt“; siehe [Git-Apps](08-git-apps.md#synchronisation-und-konflikte).

## Tokens

- Felder für Tokens zeigen nie den Wert, nur „gesetzt“ oder „nicht gesetzt“. Ein neuer Wert ersetzt den alten.
- Gespeichert wird verschlüsselt mit einem Schlüssel, der aus `SETTINGS_SECRET_KEY` abgeleitet wird. Das Setup erzeugt diesen Schlüssel; bei einer `.env` aus einer älteren Version muss er ergänzt werden (`python admin.py doctor` warnt).
- Ohne Schlüssel sind die Token-Felder gesperrt; Tokens lassen sich dann nur in `.env` setzen.

## Standardwerte der Komponenten

1. Reiter **Komponenten**, Komponente wählen.
2. Gewünschte Eigenschaften setzen; die Vorschau zeigt die Wirkung sofort.
3. **Speichern**, dann **Jetzt neu laden**.

Die Werte gelten überall dort, wo ein Modul die Eigenschaft nicht selbst setzt. Angeboten werden Eigenschaften für Darstellung und Verhalten (Farben, Einheiten, Grössen, Grenzwerte, Animation, Nachkommastellen …), nicht Messwerte und Beschriftungen. Beispiel: Wer `SiloLevel.unit = kg` setzt, sieht im Prozess-Modul das Silo in Kilogramm, weil das Modul die Einheit nicht vorgibt.

## API

| Methode | Pfad | Rolle | Zweck |
|---|---|---|---|
| GET | `/api/v1/settings` | Admin | Abschnitte, Felder, Quellen, Integrationen, Infrastruktur |
| PUT | `/api/v1/settings` | Admin | `{"values": {"PROCESS_TIME_FACTOR": 20, "HA_TOKEN": null}}`; `null` = zurücksetzen |
| GET | `/api/v1/settings/events` | Admin | Protokoll |
| GET | `/api/v1/settings/components` | alle angemeldeten | Standardwerte (zum Rendern nötig) |
| PUT | `/api/v1/settings/components/{Name}` | Admin | ersetzt alle Werte einer Komponente; `{}` entfernt sie |
| DELETE | `/api/v1/settings/components` | Admin | alle Standardwerte entfernen |

## Neuen Schlüssel bearbeitbar machen

1. Feld in `Settings` (`backend/app/core/config.py`) mit Grenzen (`Field(ge=…, le=…)`) anlegen.
2. Eintrag in `REGISTRY` (`backend/app/services/settings.py`) mit Abschnitt, Art und `live`.
3. Falls `live=True`: in `backend/app/runtime.py` der passenden Gruppe zuordnen bzw. den Service beim Ändern ersetzen.
4. Beschriftung und Hinweis in `frontend/modules/m12-settings/src/locales.ts` (de und en).
5. Test in `backend/tests/test_settings.py`.
