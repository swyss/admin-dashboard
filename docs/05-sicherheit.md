# Sicherheit

## Konfiguration und Geheimnisse

- Alle Passwörter und Tokens werden vom Setup zufällig erzeugt (Python-Modul `secrets`), mit einer Mindestlänge von 16 Zeichen. Im Code stehen keine Geheimnisse.
- `.env` ist von Git ausgeschlossen und hat unter Linux und macOS die Rechte `600`.
- Das Control Center zeigt Geheimnisse und URLs mit Zugangsdaten maskiert an und blendet sie nur auf Wunsch ein.
- Eine bestehende `.env` wird vor dem Überschreiben gesichert.

## Datenbank-Container

- Jede Datenbank läuft in einem eigenen Container mit eigenen Volumes. Auf dem Client läuft keine Datenbank-Engine.
- Die Ports sind nur auf `127.0.0.1` gebunden.
- Die Container laufen mit `no-new-privileges`.
- Passwörter sind Pflicht: Compose startet ohne sie nicht (`${VAR:?…}`).
- Die Container-Logs werden rotiert (3 × 10 MB).
- Tests laufen nie gegen die Anwendungsdaten, sondern gegen eigene Testbereiche.

## Backend

| Thema | Massnahme |
|---|---|
| Passwörter | scrypt mit Salt, Vergleich in konstanter Zeit |
| Sitzungen | Redis, zufällige ID (256 Bit), gleitender Ablauf; Cookie `HttpOnly`, `SameSite=Strict`, in Produktion `Secure` und `__Host-`-Präfix |
| CSRF | schreibende Anfragen brauchen den Header `X-Requested-With`, zusätzlich SameSite-Cookies |
| Berechtigungen | Rollen `admin`, `controller` und `viewer` (RBAC), Prüfung je Endpunkt; die Matrix steht unter [Dashboards](07-dashboards.md#benutzer-und-rollen) |
| Benutzer | in PostgreSQL; Änderungen an Rolle, Status oder Passwort beenden alle Sitzungen des Benutzers; der letzte aktive Administrator kann weder gelöscht, gesperrt noch herabgestuft werden (geprüft in derselben Transaktion) |
| Passwortwechsel | verlangt das aktuelle Passwort, ist rate-limitiert und beendet die übrigen Sitzungen |
| Eingaben | Pydantic-Validierung mit Grenzen; die Datenbank prüft zusätzlich per `CHECK`-Constraints |
| SQL | ausschliesslich parametrisierte Abfragen (SQLAlchemy Core) |
| InfluxDB | Abfragen nur mit validierten Zahlen und festen Feldnamen; der Bucket-Name ist per Muster geprüft |
| Missbrauch | Rate-Limit für Anmeldungen |
| HTTP-Header | Content-Security-Policy, `X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options`, in Produktion HSTS |
| CORS | standardmässig keine fremden Ursprünge |
| Fehler | einheitliche Fehlerantworten ohne interne Details; ein Datenbankausfall ergibt `503`, nicht `500` |
| API-Doku | in Produktion abgeschaltet |
| Home Assistant | Token nur im Backend, nie im Browser |
| Wetter-Anbieter | feste Adressen im Code; aus Anfragen kommen nur geprüfte Koordinaten, Ländercodes und Suchtexte als Parameter (kein SSRF); keine Weiterleitungen, Grössenlimit pro Antwort, Zeitlimit; XML (MeteoAlarm) mit `defusedxml`; nur angemeldete Benutzer; Antworten im Redis-Zwischenspeicher schonen die Dienste |
| Netzwerk-Tests | Ziele ausschliesslich aus `.env`, beim Start geprüft; die API nimmt keine Ziele an |
| Systemdaten | Prozessliste nur für Administratoren |
| Geräte | Konfiguration gegen ein Schema je Gerätetyp geprüft (Schlüssel, Typen, Bereiche); jede Änderung landet mit Benutzer im Protokoll |
| Git-Aufrufe | `git` mit fester Argumentliste ohne Shell; Hooks, fsmonitor sowie System- und Benutzer-Konfiguration abgeschaltet; keine Passwortabfrage; Protokolle `file` und `ext` gesperrt; Zeitlimit |
| Git-Zugangsdaten | Token nur in `.env`, nie in der URL oder in `.git/config`; per Umgebungsvariable als HTTP-Header nur für den Host des Repositorys übergeben; in Fehlermeldungen geschwärzt. SSH nur mit `BatchMode` und dem konfigurierten Schlüssel |
| Dateipfade | relative Pfade mit erlaubten Zeichen, höchstens 6 Ebenen, nur `.md`, keine versteckten Dateien, kein `..`; der aufgelöste Pfad muss im Repository liegen (nicht in `.git`); symbolische Links werden abgelehnt (kein Path Traversal) |
| Markdown | Rendering ohne HTML (`markdown-it` mit `html: false`); Links nur mit `http`, `https`, `mailto` oder relativ; externe Links mit `rel=noopener` (kein XSS) |
| Einstellungsseite | nur Administratoren; nur Schlüssel einer festen Liste sind bearbeitbar (Datenbanken, Ports, Cookies, CORS, Startkonten bleiben in `.env`); jede Änderung wird mit denselben Validatoren geprüft wie `.env` beim Start; Werte nur als Skalare oder kurze Textlisten; Änderungen serialisiert und mit Benutzer protokolliert (nur Schlüssel, nie Werte) |
| Gespeicherte Tokens | verschlüsselt (Fernet, Schlüssel per HKDF-SHA256 aus `SETTINGS_SECRET_KEY`); die API gibt sie nie zurück, nur „gesetzt / nicht gesetzt“; ohne Schlüssel sind sie nicht speicherbar; ein falscher Schlüssel führt zum Ignorieren, nicht zum Absturz |
| Komponenten-Standardwerte | Komponenten- und Prop-Namen per Muster geprüft, nur skalare Werte ohne Steuerzeichen, höchstens 120 Zeichen; das Frontend übernimmt nur Werte, deren Typ zur Prop passt |
| Smart Home | Zugangsdaten (Hue-Key, gepinntes Zertifikat, OAuth-Tokens) verschlüsselt in PostgreSQL; Hue nur im lokalen Netz und nur mit dem beim Koppeln gepinnten Zertifikat; OAuth-`state` zufällig, einmalig, 10 Minuten gültig und an den Administrator gebunden; Redirect-URI geprüft; Befehle mit Wertebereichen; Entriegeln nur Administratoren; Verbindungen nur Administratoren |
| Kalender | Termine nur Controller und Administratoren; Eingaben streng geprüft (Zeit nur mit Offset, Ende nach Beginn, Dauer und Serienumfang begrenzt, Farben nur Theme-Name oder `#hex`); Abfragezeitraum höchstens 400 Tage; IDs per Muster, Dateipfade nur vom Backend erzeugt; iCalendar-Export nach RFC 5545 maskiert und gefaltet |
| Prozess | Bedienung nur Controller und Administratoren, Überbrückung von Verriegelungen nur Administratoren; Sollwerte im Bereich des Reglers; jede Handlung im Bedienprotokoll |
| Git-Apps | Lesen für alle angemeldeten Benutzer, Schreiben und Synchronisieren für Controller und Administratoren, „Remote übernehmen“ nur für Administratoren; jeder Commit trägt den angemeldeten Benutzer als Autor; gleichzeitige Bearbeitung einer Notiz wird erkannt (409) statt überschrieben |

## Control Center

- Prozesse werden mit festen Argumentlisten gestartet, nie über eine Shell.
- Ein Restore akzeptiert nur Dateien aus `backups/<datenbank>`.
- Die Manifeste der Datenbanken werden beim Laden geprüft: Schlüssel, Variablennamen, Mindestlänge der Passwörter.
- `admin.py` installiert nichts und führt keinen Code aus dem Netz aus. Das Skript wählt nur den Interpreter der Projekt-Umgebung.
- Stoppen und „Daten zurücksetzen“ verlangen eine Bestätigung.

## Für den Produktionsbetrieb

- `APP_ENV=production` setzen und einen TLS-Reverse-Proxy vorschalten (siehe [Betrieb](03-betrieb.md#betrieb-auf-einem-server)).
- Die Datenbank-Ports nicht nach aussen freigeben.
- Die Abhängigkeiten aktuell halten (`poetry show --outdated`, `pnpm outdated`) und auf Sicherheitsmeldungen prüfen (`pnpm audit`).
- Die Backups ausserhalb des Rechners aufbewahren.
- Für die Git-Apps private Repositories und Tokens bzw. Deploy-Keys verwenden, die nur auf das jeweilige Repository zugreifen dürfen.
