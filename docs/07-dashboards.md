# Dashboards

Die Module 3 bis 7 im Überblick: woher die Daten kommen, wer was darf und was zu beachten ist.

## Wetter

Das Backend fragt mehrere kostenlose Dienste parallel ab, speichert die Antworten in Redis zwischen und liefert dem Frontend einen zusammengefassten Bericht (`GET /api/v1/weather`). Fällt ein Dienst aus, bleibt der Rest sichtbar; die Karte **Datenquellen** zeigt pro Anbieter Status, Grund und Lizenzhinweis.

| Anbieter | Inhalt | Gebiet | Zwischenspeicher |
|---|---|---|---|
| [Open-Meteo](https://open-meteo.com/) Forecast | Aktuelles Wetter, 48 Stunden, 7 Tage, Sonnenauf- und -untergang, Sonnenscheindauer | weltweit | 15 min |
| [Open-Meteo](https://open-meteo.com/en/docs/air-quality-api) Air Quality | Europäischer Luftqualitätsindex, Feinstaub, NO₂, O₃, SO₂, UV, Pollen (Erle, Birke, Gräser, Beifuss, Olive, Ambrosia) | Europa (CAMS) | 30 min |
| [Open-Meteo](https://open-meteo.com/en/docs/geocoding-api) Geocoding | Ortssuche | weltweit | 7 Tage |
| [MET Norway](https://api.met.no/) Locationforecast | zweite Prognose für den Anbietervergleich | weltweit | nach `Expires`-Header, 10 min bis 2 h |
| [Bright Sky](https://brightsky.dev/) (DWD) | Messwerte der nächsten Wetterstation und amtliche DWD-Warnungen | Deutschland | 10 min / 5 min |
| [MeteoAlarm](https://meteoalarm.org/) (EUMETNET) | amtliche Unwetterwarnungen der nationalen Wetterdienste, auch MeteoSchweiz | Europa | 5 min |

Hinweise:

- **Lizenz:** Open-Meteo und MET Norway stehen unter CC BY 4.0. Die Namensnennung steht in der Datenquellen-Karte und darf nicht entfernt werden. Die freie Open-Meteo-API ist für nicht-kommerzielle Nutzung gedacht; für kommerzielle Nutzung bietet Open-Meteo einen Vertrag an.
- **MET Norway** verlangt in jeder Anfrage einen Kontakt. Trage in `WEATHER_CONTACT` eine E-Mail-Adresse oder Website ein. Ohne Wert wird MET Norway übersprungen.
- **Bright Sky** wird nur für Orte in Deutschland abgefragt (`country=DE`).
- **MeteoAlarm-Warnungen** gelten für Gebiete. Für den Standardort filtert das Backend nach dem Ortsnamen oder nach `WEATHER_WARNING_REGIONS`; bei einem gesuchten Ort nach Ort und Region.
- Bei einem Ausfall zeigt das Backend bis zu 24 Stunden alte Daten an und kennzeichnet sie als „Zwischengespeichert“.
- Ohne Home Assistant bezieht auch das Home-Dashboard sein Wetter von Open-Meteo.

Komponenten auf der Seite: WeatherWarnings, WeatherNow, SunTimes (mit Mondphase), HourlyForecast, TemperatureChart, PrecipitationChart, DailyForecast, ForecastComparison, AirQualityIndex, UvIndexMeter, Barometer, WindCompass, PollenForecast, PropertyList (DWD-Station), SourceStatusList, LocationSearch.

## Netzwerk

Daten des Rechners, auf dem das Backend läuft (psutil), alle 5 Sekunden aktualisiert:

- Schnittstellen mit Adressen, Geschwindigkeit, Durchsatz und Fehlerzählern
- Durchsatz der letzten 10 Minuten (ohne Loopback)
- TCP-Verbindungszustände und offene Ports; Ports, die an alle Schnittstellen gebunden sind, sind markiert
- Erreichbarkeit der Ziele aus `NETWORK_TARGETS`: DNS-Auflösung, Verbindungszeit, Verlauf und Verfügbarkeit. Administratoren können die Tests sofort auslösen.

## System

- CPU gesamt und pro Kern, Last, Arbeitsspeicher und Auslagerung, Verlauf der letzten 10 Minuten
- Datenträger mit Warnschwellen, Temperatursensoren (sofern vorhanden)
- Datenbank-Container: Version, Latenz, Laufzeit, Grösse, Verbindungen, Schlüssel, Trefferquote
- Prozessliste (nur Administratoren)

## Beziehung

Ein gemeinsamer Bereich pro Installation, gespeichert in PostgreSQL:

| Funktion | Inhalt |
|---|---|
| Zusammen | Tage, Jahre und Monate seit dem Startdatum, nächster Jahrestag, nächster 1000-Tage-Meilenstein |
| Wichtige Termine | Jahrestage, Geburtstage (jährlich, mit Jahreszahl), Reisen und Anlässe mit Countdown; 29. Februar fällt in normalen Jahren auf den 28. |
| Stimmung | täglicher Check-in je Person (1 bis 5), Verlauf über 14 Tage, Durchschnitt |
| Gemeinsame Ausgaben | Betrag, wer bezahlt hat, Aufteilung in Prozent; Saldo auf den Rappen genau; „Ausgleichen“ markiert alle offenen Ausgaben als erledigt |
| Pinnwand | farbige Notizen, anheften |
| Ideen und Bucket List | Kategorien, Kostenstufe, erledigt mit Datum |

Viewer sehen den Bereich, Controller und Administratoren bearbeiten ihn.

## Prozess

Das Modul zeigt eine im Backend simulierte Batch-Anlage (Reaktor für Joghurt) mit den Prozess-Komponenten der Bibliothek.

| Bereich | Inhalt |
|---|---|
| Zulauf & Dosierung | Durchflussmessung FIT-101, Pumpe P-101, Zulaufventil XV-101, Silo S-101 (Additiv, füllt sich bei tiefem Stand selbst nach) |
| Reaktor | Rührbehälter R-101 mit Heiz-/Kühlmantel, Rührwerk M-101 |
| Heizung | Wärmetauscher WT-101 im Produktkreis, Heizventil TV-101 |
| Abfüllung | Ablassventil XV-102, Förderband FB-101, Zähler der Gebinde |
| Bedienung | Regler FIC-101 (Zulauf) und TIC-101 (Temperatur) mit Betriebsart Auto/Hand und Sollwert; Schrittkette; Verriegelungen; Charge; Verlauf; Bedienprotokoll |

Ablauf der Schrittkette: Grundstellung → Befüllen (bis Füllziel) → Dosieren (40 s) → Aufheizen (bis Zieltemperatur) → Halten (Haltezeit) → Abkühlen (bis 32 °C) → Abfüllen (bis 2 %) → Grundstellung. Alle Zeiten sind simulierte Sekunden; der Zeitraffer (`PROCESS_TIME_FACTOR`, Standard 10) beschleunigt die Anlage.

- **Start** nur, wenn alle Start-Verriegelungen erfüllt oder überbrückt sind. **Halt** friert die Schrittzeit ein und stoppt Pumpe und Heizung, **Abbruch** markiert den Schritt als Fehler, **Grundstellung** setzt eine abgebrochene Charge zurück.
- Im Handbetrieb stellt der Bediener den Stellwert direkt; beim Zurückschalten auf Auto übernimmt der Regler stossfrei.
- Jede Bedienhandlung steht mit Benutzer im Bedienprotokoll (die letzten 50, im Speicher).
- Die Parameter (Zeitraffer, Zieltemperatur, Haltezeit, Füllziel, Simulation ein/aus) lassen sich unter **Einstellungen › Integrationen › Prozess-Simulation** im laufenden Betrieb ändern.

## Hausautomation

### Geräte

| Typ | Zweck | Bedienung |
|---|---|---|
| Gateway | Brücke zu einem Funk- oder Feldbus (Zigbee, Z-Wave, KNX, Modbus, Matter, Thread) | Anlernen neuer Geräte |
| Controller | steuert andere Geräte, z.B. Raumregler, Heizungssteuerung | Sollwert, Ein/Aus |
| Viewer | Anzeigegerät, z.B. Wandpanel oder Infodisplay; zeigt ein gewähltes Dashboard | Bildschirm ein/aus, Helligkeit |
| Sensor | Messwert | – |
| Aktor | Schalter, Dimmer, Storen | Ein/Aus, Stufe |

Geräte mit Funk- oder Feldbus-Protokoll brauchen ein Gateway mit demselben Protokoll; Geräte mit WLAN, Ethernet oder MQTT sind direkt verbunden. Wird ein Gateway gelöscht, werden seine Geräte abgetrennt, nicht gelöscht.

Jeder Gerätetyp hat ein eigenes Konfigurationsschema (z.B. Funkkanal beim Gateway, angezeigtes Dashboard beim Viewer). Das Backend prüft jeden Wert gegen das Schema. Aktionen: Identifizieren, Verbindung testen, Neustart, Firmware-Update. Jede Änderung und jede Aktion steht mit Benutzer im **Protokoll**.

Die Kommunikation mit den Geräten ist simuliert (Heartbeat, Messwerte, Neustart, Firmware, Anlernen). Die Schnittstelle dafür ist `DeviceService` in `backend/app/services/devices.py`; dort lässt sich ein echter Protokoll-Adapter anschliessen, z.B. über MQTT oder Home Assistant.

### Benutzer und Rollen

| Berechtigung | Administrator | Controller | Viewer |
|---|:-:|:-:|:-:|
| Dashboards und Geräte ansehen | ✓ | ✓ | ✓ |
| Geräte bedienen, Aktionen ausführen | ✓ | ✓ | – |
| Beziehungsbereich bearbeiten | ✓ | ✓ | – |
| Geräte anlegen, konfigurieren, löschen, anlernen | ✓ | – | – |
| Home bearbeiten, Alarme quittieren | ✓ | – | – |
| Benutzer verwalten | ✓ | – | – |
| Prozess bedienen (Start, Halt, Regler) | ✓ | ✓ | – |
| Verriegelungen überbrücken | ✓ | – | – |
| Smart Home bedienen (Licht, Thermostat, Szenen, verriegeln) | ✓ | ✓ | – |
| Smart Home: Schloss entriegeln, Verbindungen einrichten | ✓ | – | – |
| Kalender ansehen und exportieren | ✓ | ✓ | ✓ |
| Termine anlegen, ändern, löschen; Aufgaben im Kalender abhaken | ✓ | ✓ | – |
| Einstellungen und Komponenten-Standardwerte | ✓ | – | – |

Administratoren legen unter **Hausautomation › Benutzer & Rollen** Benutzer an, ändern Rolle und Status, setzen Passwörter und löschen Benutzer. Jeder Benutzer ändert dort unter **Mein Konto** sein eigenes Passwort. Änderungen an Rolle, Status oder Passwort beenden alle Sitzungen des Benutzers sofort. Der letzte aktive Administrator ist geschützt.
