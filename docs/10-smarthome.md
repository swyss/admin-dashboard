# Smart Home: Philips Hue, Samsung SmartThings, Google Nest

## Zweck

Das Modul **Smart Home** bindet bestehende Smart-Home-Systeme an und zeigt deren Geräte einheitlich an. Unterstützt werden:

| Hersteller | Schnittstelle | Weg | Geräte |
|---|---|---|---|
| Philips Hue | CLIP API v2 der Bridge | lokal, ohne Cloud | Lampen, Steckdosen, Bewegungs-, Temperatur-, Licht- und Kontaktsensoren, Räume, Zonen, Szenen |
| Samsung SmartThings | REST API `api.smartthings.com/v1` | Cloud | alle Geräte mit Standard-Capabilities: Schalter, Dimmer, Farblicht, Thermostat, Schloss, Rollladen, Sensoren, Szenen |
| Google Nest | Smart Device Management (SDM) API | Cloud | Nest-Thermostate (vollständig), Kameras, Türklingeln, Hub Max (Status) |

Die Ansicht hat vier Reiter:

- **Räume:** Gleichnamige Räume verschiedener Hersteller werden zusammengefasst. Eine Raumkarte schaltet oder dimmt alle Lichter des Raums.
- **Geräte:** Filter nach Hersteller und Art. Ein Klick öffnet die Steuerung: Licht, Farbe, Thermostat, Schloss oder Rollladen.
- **Szenen:** Hue- und SmartThings-Szenen, nach Raum gruppiert.
- **Verbindungen:** Hue koppeln, SmartThings und Google per OAuth verbinden, Status und Token-Ablauf anzeigen.

### Was Google Home nicht erlaubt

Für die Geräte in der Google-Home-App gibt es keine serverseitige Schnittstelle. Die Google Home APIs sind nur für Android- und iOS-Apps gedacht. Ansprechbar sind ausschliesslich Nest-Geräte über die SDM API. Hue- und SmartThings-Geräte, die du in Google Home eingebunden hast, verbindest du direkt über deren eigene Schnittstelle.

## Architektur

```text
Modul m13-smarthome ── @app/components (DeviceTile, LightControl, ThermostatDial, …)
        │
        ▼  /api/v1/smarthome
SmartHomeHub ── HueConnector          ── Bridge (HTTPS, gepinntes Zertifikat, Event-Stream)
             ── SmartThingsConnector  ── api.smartthings.com (PAT oder OAuth mit Token-Rotation)
             ── GoogleNestConnector   ── smartdevicemanagement.googleapis.com (OAuth)
             ── DemoConnector         (SMARTHOME_DEMO_ENABLED)
        │
        └── CredentialStore (PostgreSQL, verschlüsselt mit SETTINGS_SECRET_KEY)
```

| Baustein | Ort | Aufgabe |
|---|---|---|
| Modell | `backend/app/models/smarthome.py` | herstellerneutrale Geräte, Räume, Szenen, Befehle (mit Wertebereichen) |
| Connector | `backend/app/services/smarthome/*.py` | je Hersteller: lesen, normalisieren, Befehle übersetzen |
| Hub | `services/smarthome/hub.py` | Connectoren starten und stoppen, Befehle zuordnen, Protokoll, OAuth-State |
| Aufbau | `services/smarthome/setup.py` | Connectoren aus Einstellungen und gespeicherten Zugangsdaten bauen, Redirect-URIs prüfen |
| API | `backend/app/api/smarthome.py` | Endpunkte und Rollen |

Jeder Connector hält einen Cache. Die Oberfläche liest nur diesen Cache, ruft also keine Hersteller-API direkt auf. Hue meldet Änderungen sofort über den Event-Stream; SmartThings und Google werden alle `SMARTHOME_POLL_SECONDS` abgefragt (Google mindestens alle 60 Sekunden). Nach jedem Befehl wird das Gerät sofort aktualisiert.

## Voraussetzungen

- `SETTINGS_SECRET_KEY` in `.env` (das Setup erzeugt ihn). Ohne diesen Schlüssel lassen sich keine Zugangsdaten speichern.
- Hue: Bridge der zweiten Generation (eckig) mit aktueller Firmware, im selben Netz wie das Backend.
- SmartThings und Google: Das Backend braucht Internetzugang zu den Hersteller-APIs.

## Einrichtung

### Philips Hue

1. **Smart Home › Verbindungen › Philips Hue.**
2. IP-Adresse der Bridge eintragen (Hue-App › Einstellungen › Bridges) oder **Suchen**.
   - Die Suche nutzt den Hue-Discovery-Dienst; Signify begrenzt die Zahl der Anfragen.
3. Die runde Link-Taste auf der Bridge drücken und innerhalb von 30 Sekunden **Verbinden**.

Beim Koppeln passiert Folgendes:

- Das Backend prüft, dass die Adresse im lokalen Netz liegt.
- Es übernimmt das Zertifikat der Bridge und speichert es zusammen mit dem Application Key verschlüsselt.
- Ab dann vertraut es nur genau diesem Zertifikat.

Wird die Bridge ersetzt oder zurückgesetzt, einfach neu koppeln.

### Samsung SmartThings

**Variante 1: Personal Access Token**

Zum Testen oder mit einem alten, langlebigen Token.

1. Auf `https://account.smartthings.com/tokens` ein Token erzeugen.
   - Berechtigungen: Geräte lesen und steuern, Orte lesen, Szenen lesen und ausführen.
2. Auf der **Einstellungsseite › Smart Home** als `SMARTTHINGS_TOKEN` eintragen (oder in `.env`).

Neue Tokens gelten seit Ende 2024 nur 24 Stunden. Danach zeigt die Verbindung „Anmeldung nötig“ und es braucht ein neues Token. Tokens, die vor dem 30.12.2024 erzeugt wurden, funktionieren vorerst weiter; SmartThings will sie später ablösen.

**Variante 2: OAuth (für Dauerbetrieb)**

Die Anwendung erneuert die Tokens selbst.

1. Den kostenpflichtigen Entwickler-Plan von SmartThings abschliessen. Seit November 2026 ist er für eigene API-Apps nötig.
2. Mit der aktuellen SmartThings-CLI eine API-only-App anlegen: `smartthings smartapps:create`.
   - Redirect-URI: die Adresse, die die Verbindungskarte anzeigt, zum Beispiel `https://admin.example.ch/api/v1/smarthome/oauth/callback`.
   - Scopes: `r:devices:* x:devices:* r:locations:* r:scenes:* x:scenes:*`.
3. Client-ID und Secret auf der Einstellungsseite eintragen (`SMARTTHINGS_CLIENT_ID`, `SMARTTHINGS_CLIENT_SECRET`).
4. **Smart Home › Verbindungen › SmartThings › Verbinden** und mit dem Samsung-Konto anmelden.

Access-Tokens gelten etwa 24 Stunden. Bei jeder Erneuerung liefert SmartThings auch einen neuen Refresh-Token; das Backend speichert ihn sofort.

### Google Nest

1. In der **Device Access Console** registrieren (einmalig 5 USD) und ein Projekt anlegen. Die Projekt-ID ist eine UUID.
2. In der **Google Cloud Console** ein Projekt anlegen, die **Smart Device Management API** aktivieren und einen OAuth-Client vom Typ **Webanwendung** erstellen.
   - Autorisierte Redirect-URI: die Adresse aus der Verbindungskarte.
   - Für eine Installation ohne öffentliche Adresse geht auch `https://www.google.com` mit dem manuellen Ablauf (siehe unten).
3. Die OAuth-Client-ID im Device-Access-Projekt eintragen.
4. Auf der Einstellungsseite `GOOGLE_SDM_PROJECT_ID`, `GOOGLE_CLIENT_ID` und `GOOGLE_CLIENT_SECRET` eintragen.
5. **Smart Home › Verbindungen › Google Nest › Verbinden.**
   - Im Google-Dialog das Zuhause und die Geräte freigeben.

Hinweis: Steht der OAuth-Zustimmungsbildschirm in der Google Cloud auf „Testing“, läuft der Refresh-Token nach sieben Tagen ab. Für den Dauerbetrieb den Status auf „In production“ setzen. Für die private Nutzung ist dafür laut Google keine Prüfung nötig.

### Manueller OAuth-Ablauf

Das Backend muss beim automatischen Ablauf unter der angezeigten Redirect-URI aus dem Browser erreichbar sein. Für `localhost` ist das gegeben. Läuft die Anwendung nur unter einer internen Adresse ohne https, die der Hersteller nicht akzeptiert:

1. Beim Hersteller eine erlaubte Redirect-URI eintragen, zum Beispiel `https://www.google.com`.
2. In der Verbindungskarte **Code manuell eingeben** öffnen, dieselbe URI eintragen und **Anmeldung öffnen**.
3. Nach der Anmeldung leitet der Browser auf die URI weiter. Die komplette Adresse aus der Browserzeile in das Feld einfügen und **Verbinden**.

## Berechtigungen

| Aktion | Administrator | Controller | Viewer |
|---|:-:|:-:|:-:|
| Geräte, Räume, Szenen ansehen | ✓ | ✓ | ✓ |
| Licht, Thermostat, Rollladen, Szenen bedienen; Schloss verriegeln | ✓ | ✓ | – |
| Schloss entriegeln (mit Bestätigung) | ✓ | – | – |
| Verbindungen einrichten und trennen | ✓ | – | – |

Jede Aktion erscheint mit Benutzer, Ziel und Ergebnis in **Letzte Aktionen** (die letzten 100, im Speicher).

## Sicherheit

- **Zugangsdaten:** Application Key, gepinntes Zertifikat und OAuth-Tokens liegen verschlüsselt in `smarthome_credentials` (Fernet, Schlüssel aus `SETTINGS_SECRET_KEY`). Client-Secrets und Personal Access Tokens liegen verschlüsselt in den Einstellungen. Die API gibt nichts davon zurück.
- **Hue:**
  - Nur Adressen im lokalen Netz sind erlaubt.
  - Das Zertifikat ist gepinnt: Mit einem anderen Zertifikat bricht die Verbindung schon beim TLS-Handshake ab, also bevor der Key gesendet wird.
  - Befehle werden gedrosselt (etwa 10 pro Sekunde für Lampen, 1 pro Sekunde für Gruppen), wie Hue es empfiehlt.
- **OAuth:**
  - Der `state` ist zufällig, nur einmal gültig, 10 Minuten lang und an den angemeldeten Administrator gebunden.
  - Die Redirect-URI muss im automatischen Ablauf genau der Callback der aufrufenden Seite sein; im manuellen Ablauf ist nur https (oder `http://localhost`) erlaubt.
  - Der Callback verlangt eine Administrator-Sitzung und leitet nur relativ weiter.
- **SmartThings:** Seiten-Links der API werden nur innerhalb von `api.smartthings.com` verfolgt.
- **Befehle:**
  - Art und Wertebereich werden im Backend geprüft (Helligkeit 0–100 %, Farbtemperatur 1500–9000 K, Sollwert 5–35 °C, Farbe `#rrggbb`).
  - Geräte-IDs sind per Muster eingeschränkt.
  - Offline-Geräte lehnen Befehle ab.

## Grenzen

- Nest-Kameras und -Türklingeln: Livebilder (WebRTC) und Ereignisse (Pub/Sub) zeigt die Seite nicht an, nur Status und Online-Zustand.
- SmartThings: Es gibt keine Push-Meldungen für API-only-Apps. Änderungen aus der SmartThings-App erscheinen mit der nächsten Abfrage. SmartThings begrenzt die Zahl der Anfragen; bei sehr vielen Geräten das Intervall erhöhen.
- Hue Entertainment (Streaming) und Hue-Automationen werden nicht verwaltet.
- Schaltbefehle für Räume ohne native Gruppe (SmartThings, Google) gehen einzeln an jedes Gerät.

## Troubleshooting

Siehe [Fehlerbehebung › Smart Home](06-fehlerbehebung.md#smart-home).

## Weiteren Hersteller anbinden

1. Connector in `backend/app/services/smarthome/<name>.py`:
   - von `Connector` ableiten;
   - `refresh()` füllt `devices`, `rooms` und `scenes` mit den neutralen Modellen;
   - `execute()` übersetzt die Befehle.
   - Für OAuth `OAuthClient` und `TokenKeeper` aus `base.py` verwenden.
2. In `Vendor` (`models/smarthome.py`), im Pfadmuster der API und im Check-Constraint von `smarthome_credentials` ergänzen.
3. `build_connectors()` in `setup.py` erweitern, Einstellungen in `config.py` und `REGISTRY` eintragen.
4. Tests nach dem Muster von `backend/tests/test_smarthome_connectors.py` mit aufgezeichneten Antworten (`httpx.MockTransport`).
5. Im Frontend genügen ein Eintrag in `VENDOR_NAMES` und eine Verbindungskarte; die Geräte erscheinen automatisch.
