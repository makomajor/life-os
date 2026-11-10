# Life OS – Technische Dokumentation

## 1. Zweck und Voraussetzungen

Life OS ist eine lokale Einzelbenutzer-Anwendung für Ziele, Aufgaben, Routinen, Befinden, Ernährung, Training, Gewicht, Bücher und Notizen. Die Daten bleiben auf dem eigenen Rechner.

- **Laufzeit:** Python 3.10 oder neuer und ein aktueller Browser.
- **Abhängigkeiten:** ausschließlich die Python-Standardbibliothek; keine Paketinstallation erforderlich.
- **Tests der Oberfläche:** zusätzlich Node.js 18 oder neuer.
- **Netzwerk:** HTTP auf `127.0.0.1`, Standardport `8765`. Internetzugriff ist für den Betrieb nicht erforderlich.

## 2. Lokaler Start

Alle Befehle werden im Projektordner ausgeführt:

```bash
python3 -m app.launch
```

Der Browser öffnet `http://127.0.0.1:8765/`. Das Terminal muss während des Betriebs geöffnet bleiben. Mit `Ctrl+C` wird der Server beendet. Unter macOS startet auch ein Doppelklick auf **Start Life OS.command** die Anwendung.

```bash
python3 -m app.launch --port 8766 --no-browser
```

Diese Variante nutzt Port `8766` ohne automatisches Browserfenster. Ein erneuter Start erkennt eine laufende Instanz mit derselben Datenbank. Bei einem belegten Port oder einer anderen Datenbank erfolgt eine verständliche Fehlermeldung.

| Umgebungsvariable | Standard | Bedeutung |
| --- | --- | --- |
| `LIFEOS_DB_PATH` | `data/life.sqlite3` im Projekt | Pfad der Datenbank |
| `LIFEOS_BACKUP_DIR` | `backups/` neben der Datenbank | Verzeichnis für Sicherungen |
| `LIFEOS_PORT` | `8765` | Port; `--port` hat Vorrang |

Für eine getrennte Testinstanz unter macOS/Linux:

```bash
LIFEOS_DB_PATH=/tmp/lifeos-test.sqlite3 python3 -m app.launch --port 8766 --no-browser
```

Für dauerhafte Daten darf kein temporäres Verzeichnis verwendet werden.

## 3. Architektur

| Datei / Verzeichnis | Verantwortung |
| --- | --- |
| `app/launch.py` | Start, Instanzerkennung und Browseröffnung |
| `app/lifeos.py` | HTTP-API, Fachlogik, Migrationen, Import/Export und Sicherungen |
| `app/schema.sql` | SQLite-Grundschema |
| `app/i18n.py` | Übersetzung berechneter Servermeldungen; Sprachkontext je Anfrage |
| `web/index.html` | Semantische Ansichten und Formulare |
| `web/app.js` | Navigation, Eingabe, Berechnungen und Darstellung |
| `web/i18n.js` | Sprache, Zahlen, Einheiten und Designpräferenzen |
| `web/locales.json` | Gemeinsamer deutscher und englischer Übersetzungskatalog |
| `web/styles.css` | Responsives Layout und Farbvariablen für beide Designs |
| `tests/` | Fachliche und browserunabhängige Oberflächentests |

Der Server verwendet `ThreadingHTTPServer`; das Frontend nutzt JavaScript ohne Framework oder Build-Schritt. SQLite läuft mit Fremdschlüsselprüfung, WAL und Transaktionen. Die aktuelle Schemaversion ist **5**, das JSON-Exportformat hat Version **2**.

`items` enthält die dauerhafte Struktur, beispielsweise Ziele, Routinen, Lebensmittel und Bücher. `logs` enthält datierte Ereignisse und Messwerte. Zusätzliche fachliche Felder liegen in strukturierten JSON-Metadaten. Typkennungen und API-Pfade bleiben sprachunabhängig.

## 4. Sprache und Design

**Deutsch ist die Standardsprache**, unabhängig von der Browsersprache. Unter **Einstellungen → Darstellung** sind Deutsch, Englisch und Russisch verfügbar. Der Sprachwechsel lädt die Oberfläche neu und kehrt in den geöffneten Bereich zurück. Eigene Namen, Notizen und gespeicherte Inhalte werden nicht übersetzt.

Das Design bietet **System**, **Hell** und **Dunkel**. Die Schaltfläche oben wechselt direkt zwischen hell und dunkel. Im Systemmodus werden Änderungen der Betriebssystemeinstellung automatisch übernommen. Diagramme und native Eingabefelder berücksichtigen das Design ebenfalls.

Sprache und Design werden pro Browser und Serveradresse unter `lifeos.language` und `lifeos.theme` in `localStorage` gespeichert. Sie sind nicht Teil des Datenbankexports. Neue Übersetzungen werden im gemeinsamen Katalog ergänzt und im Code explizit mit `t(...)` beziehungsweise `tr(...)` verwendet. Platzhalter müssen in beiden Sprachen übereinstimmen.

## 5. HTTP-API

Die API verwendet JSON in UTF-8. Die Oberfläche sendet `X-LifeOS-Language: de`, `en` oder `ru`. Ohne gültige Sprachangabe verwendet HTTP Deutsch. Die Sprache betrifft Meldungen und berechnete Hinweise, nicht gespeicherte Nutzerdaten.

| Schnittstelle | Funktion |
| --- | --- |
| `GET /api/health` | Instanz- und Schemastatus |
| `GET /api/dashboard?date=YYYY-MM-DD` | Tagesplan und Zusammenfassung |
| `GET/POST /api/items`, `PATCH/DELETE /api/items/{id}` | Struktur lesen, erstellen, ändern und archivieren |
| `GET/POST /api/logs`, `PATCH/DELETE /api/logs/{id}` | Ereignisse und Messwerte verwalten |
| `POST /api/task-state` | Erledigung oder Auslassung setzen und zurücknehmen |
| `POST /api/tasks/order` | Reihenfolge aller Aufgaben eines Tages speichern |
| `DELETE /api/items/{id}/permanent` | Aufgabe mit ausdrücklicher Bestätigung endgültig entfernen |
| `POST /api/adjustments`, `POST /api/adjustments/{id}/resolve` | Änderung einer Gewohnheit testen und auswerten |
| `GET /api/books`, `GET /api/insights?days=7` | Lesefortschritt und Auswertungen |
| `GET /api/search?q=...` | Suche über aktive und archivierte Inhalte |
| `GET /api/export.json`, `GET /api/export.csv` | Vollständiger Export beziehungsweise tabellarische Auswertung |
| `POST /api/import/preview`, `POST /api/import` | JSON prüfen und Datenbestand ersetzen |
| `GET/POST /api/backups` | Sicherungen auflisten oder erstellen |
| `POST /api/backups/{name}/restore` | Sicherung wiederherstellen |

Validierungsfehler liefern Status `400`, fehlende Datensätze `404` und Konflikte `409`. Import und Wiederherstellung benötigen eine ausdrückliche Bestätigung im Request. Das Hinzufügen eines Gerichts oder Buches zusammen mit dem ersten Eintrag erfolgt atomar.

## 6. Daten sichern und übertragen

Unter **Einstellungen** stehen JSON-Export, CSV-Export, Import und Sicherungen bereit. Ein Import **ersetzt** die vorhandene Datenbank; zuvor wird eine zusätzliche Sicherung erstellt. CSV dient der Auswertung und kann nicht zurückimportiert werden.

Beim Start mit bestehenden Daten oder vor der ersten Änderung eines neuen Tages entsteht ein automatischer Snapshot. Die letzten 30 automatischen Sicherungen bleiben erhalten. Manuelle Sicherungen und Sicherungen vor Migrationen oder Datenersatz werden dadurch nicht gelöscht.

Seit dem Audit vom 2. November werden Sicherungen vor dem Datenersatz in einer privaten Speicherkopie migriert und strukturell geprüft. Import und Wiederherstellung sperren andere Datenbankzugriffe desselben Serverprozesses bis zum Abschluss; dadurch kann zwischen Sicherheitskopie und Ersatz kein paralleler Schreibvorgang verloren gehen. JSON- und CSV-Exporte lesen einen konsistenten Transaktionsstand. Eine neuere Datenbankschemaversion wird beim Start abgelehnt.

Für einen Rechnerwechsel entweder JSON exportieren und auf dem Ziel importieren oder den Server beenden und den Projektordner einschließlich `data/` kopieren. Eine laufende WAL-Datenbank darf nicht durch Kopieren allein der `.sqlite3`-Datei gesichert werden. Wichtige Sicherungen zusätzlich auf einem anderen Datenträger aufbewahren.

## 7. Qualitätssicherung und Grenzen

```bash
python3 -B -m unittest discover -s tests -v
node --test tests/test_frontend.cjs tests/test_i18n.cjs
```

Geprüft werden unter anderem Berechnungen, Archivverknüpfungen, Migrationen, Sicherungen, Übersetzungen, Platzhalter, Sprachisolation und Designpräferenzen.

Die Anwendung besitzt keine Benutzeranmeldung, Cloud-Synchronisation oder Push-Benachrichtigungen und ist nicht für eine öffentliche Bereitstellung ausgelegt. Ein Telefon erreicht den Rechner nicht über dessen `127.0.0.1`-Adresse. Änderungen der Routinenbedingungen und Zeitpläne werden mit Gültigkeitsdatum gespeichert; eine vollständige Historie von Pausen und Archivzeiträumen sowie dauerhaft gespeicherte Formularentwürfe fehlen noch. Der aktuelle Status und die geplante Zusammenarbeit mit Rhythm und Fuel stehen im [Audit vom 2. November](AUDIT_2026-11-02.md).
