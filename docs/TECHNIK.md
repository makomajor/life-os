# Life OS – Technische Dokumentation

Stand: 25. November 2026. Der aktuelle Einstieg ist der authentifizierte Workspace auf `127.0.0.1:8870`. Die russische [Architekturbeschreibung](SERVER_ARCHITECTURE.md) enthält C4-Sichten, Ablauf und ER-Modell; die [Projektkarte](PROJECT_INDEX.md) erklärt Dateien und Tests.

## Voraussetzungen und Start

Der Workspace benötigt Python 3.12+ und die Pakete aus [requirements-server-lock.txt](../requirements-server-lock.txt). macOS ist die primäre Plattform; Linux wird im CI getestet. Native Windows-Unterstützung ist wegen `fcntl` in [ownership.py](../app/ownership.py) nicht bestätigt. Node.js wird nur für Tests benötigt, Codex CLI nur für die optionalen ALPHA-Funktionen.

Im Repository-Verzeichnis:

```sh
python3 -m venv .venv-server
.venv-server/bin/python -m pip install -r requirements-server-lock.txt
.venv-server/bin/python -m app.server_launch --no-browser
```

Dann `http://127.0.0.1:8870/` öffnen. Beim ersten Start ein eigenes Passwort mit mindestens zehn Zeichen setzen; sonst mit dem bestehenden Passwort anmelden. Auf dem Mac sind **Setup Life OS Workspace.command** und **Start Life OS.command** die entsprechenden Einstiegspunkte. Beenden mit `Ctrl+C`.

```sh
curl --fail --silent http://127.0.0.1:8870/api/health
.venv-server/bin/python -m app.server_launch --help
```

Der Health-Endpoint meldet `app: life-os`, `server: workspace-v1`, `schema_version: 5`. Er bestätigt keinen Modell- oder Mobilzugriff. Quellen: [server_launch](../app/server_launch.py), [Setup](../Setup%20Life%20OS%20Workspace.command), [server](../app/server.py).

## Prozess und Module

- Ein Uvicorn/FastAPI-Prozess bedient Workspace, ALPHA und `/legacy`; `workers=1`, `proxy_headers=False`, Bindung ausschließlich an `127.0.0.1`.
- `server.py` stellt Authentifizierung, CSRF/Origin- und Host-Grenze sowie Routen bereit.
- `server_commands.py` validiert semantische Befehle. Paket, Revision, Quittung und Operationshistorie werden in einer Transaktion gespeichert.
- `server_storage.py` isoliert eine Instanz des alten Kerns je Datenbank und bindet dessen Zugriffe an die äußere Transaktion.
- `lifeos.py` enthält Fachregeln, Legacy-HTTP, Migrationen der alten Tabellen und Backup/Restore. `legacy_response` adaptiert den Handler ohne zweiten HTTP-Prozess.
- `alpha.py` speichert den eigenständigen Dialog; `codex_history.py` liest ausschließlich die explizit verknüpfte Codex-Historie.
- `web/` und `web_workspace/` sind Plain-JavaScript-Oberflächen ohne Build-Schritt. Archivierte React/Sites-Projekte haben eigene Abhängigkeiten.

Quellen: [create_app/legacy_response](../app/server.py), [Storage](../app/server_storage.py), [apply](../app/server_commands.py), [ALPHA](ALPHA_WORKSPACE.md).

## Konfiguration

| Einstellung | Standard / Wirkung |
| --- | --- |
| `--database` / `LIFEOS_DB_PATH` | `data/life.sqlite3` |
| `--backups` / `LIFEOS_BACKUP_DIR` | `backups/` neben der gewählten Datenbank |
| `--auth-file` / `LIFEOS_AUTH_PATH` | Datenbankpfad + `.auth.json` |
| `--port` | Workspace: 8870; `LIFEOS_PORT` gehört nur zum separaten Legacy-Launcher |
| `--no-browser` | Keine automatische Browseröffnung |
| `LIFEOS_ALPHA_WORKSPACE` | Optionales externes StarNet-Verzeichnis für Profil, erlaubte Dokumente und Ereignisse |

CLI-Argumente haben Vorrang vor den entsprechenden Umgebungsvariablen. Eine `.env` wird nicht automatisch eingelesen. Lease-Lock und SQLite verhindern den parallelen Besitz derselben Datenbank durch beide Launcher; ein anderer Port genügt dafür nicht. [Details und getrennte Testinstanz](LOCAL_SETUP.md).

## Datenmodell und Sicherung

`items`, `logs`, `settings` und `schema_meta` bleiben erhalten. Legacy-Schemaversion: 5. Workspace ergänzt `ws_meta`, Projekte, Aufgaben, ID-Zuordnung, Tagessnapshots, Inbox, Reviews, Quittungen, Historie und Sessions. ALPHA ergänzt Nachrichten, Runs und die gespeicherte Codex-Verknüpfung. Die SQL-Definitionen stehen in [schema.sql](../app/schema.sql), [server_storage.SCHEMA](../app/server_storage.py) und [alpha.SCHEMA](../app/alpha.py).

SQLite verwendet Fremdschlüssel und WAL. Die Workspace-Revision gilt für das gesamte Raumobjekt; Konflikte werden nicht automatisch zusammengeführt. Neue Projektobjekte und alte Ziele sind weiterhin verschiedene Entitäten. Gespeicherte Tagessnapshots und Ernährungswerte bewahren historische Angaben.

Vollständige SQLite-Backups enthalten auch ALPHA. Das separate Passwort-JSON und Browserentwürfe sind darin nicht enthalten. Workspace-JSON ist ein lesbarer Export ohne Rückimport und ohne ALPHA-Tabellen; Legacy-JSON/CSV enthalten auch keine neuen Projekte/Inbox. Nach Restore werden Generation und Sessions erneuert; ein laufender ALPHA-Run muss vorher beendet werden. [Backup und Umzug](LOCAL_SETUP.md#резервирование-и-перенос).

## HTTP und Zugriff

| Route | Zweck |
| --- | --- |
| `GET /api/health`, `GET /auth/status` | Öffentlicher Zustand des Servers bzw. Login-Bootstrap |
| `POST /auth/setup`, `/auth/login`, `/auth/logout` | Passwort einrichten, Session erstellen bzw. serverseitig widerrufen |
| `GET /api/v1/state?date=YYYY-MM-DD` | Workspace-Zustand mit Revision und ausgewählter Woche |
| `GET /api/v1/today?date=YYYY-MM-DD` | Detailliertes altes Tagesmodell |
| `POST /api/v1/commands` | Validierte Befehlsgruppe mit operation_id, space, generation und expected_revision |
| `GET /api/v1/export`, `POST /api/v1/backup` | Lesbarer Workspace/Legacy-Export bzw. volle SQLite-Kopie |
| `/api/v1/alpha/*` | Nachrichten, Runs, Dokumente, Aktivitäten und verknüpfte Historie; [ALPHA-API](ALPHA_WORKSPACE.md) |
| `/legacy`, bisherige `/api/*` | Geschützte ältere Ansichten und Fachschnittstellen |

Private Routen benötigen die HttpOnly/SameSite-Strict-Cookie-Session; Schreibzugriffe zusätzlich `X-LifeOS-CSRF`. Falscher Origin wird abgewiesen. Der aktuelle Cookie hat wegen lokalem HTTP kein Secure-Flag. OpenAPI/Swagger sind deaktiviert. Workspace-Befehle liefern bei Modellfehlern 422, fehlenden Objekten 404, Revision/Generation-Konflikten 409; Boundary-Fehler können 400/401/403/413/503 liefern. Quellen: [server.py](../app/server.py), [Auth](../app/server_auth.py).

WebMCP ist eine optionale Browserfunktion über `document.modelContext`, kein `/mcp`-Endpoint des Hauptservers. Die Registrierung erfolgt nur auf lokalem HTTP und bleibt aus, wenn die Browserfunktion fehlt. Der eigenständige ALPHA-Dialog führt keine Projektbefehle aus.

## Sprache und Grenzen

DE ist Standard, EN/RU sind unterstützt. Benutzereingaben werden nicht automatisch übersetzt. Das alte UI verwendet [web/i18n.js](../web/i18n.js), [locales.json](../web/locales.json) und [app/i18n.py](../app/i18n.py); Workspace und ALPHA haben eigene UI-Kataloge.

Die Oberfläche nutzt `Europe/Berlin`, der Backend-Tag die Betriebssystemzeit. Eine allgemeine Zeitzoneneinstellung fehlt. HTTPS/LAN, Rhythm/Fuel-Sync, Vault-Index, dauerhafter Dienst und vollständige Offline-Web-Synchronisation sind nicht implementiert. Native ChatGPT Voice, direktes Senden in den aktiven Codex-Chat und automatische Ausführung von Modellvorschlägen sind nicht Bestandteil des aktuellen Dialogs.

## Prüfungen

```sh
.venv-server/bin/python -B -m unittest discover -s tests -q
node --test tests/*.cjs assets/alpha3d/test_viewer.cjs
.venv-server/bin/python -m pip check
```

Am 25. November bestanden 97 Python- und 65 Node-Tests auf temporären Daten, auch aus einer getrennten Quellkopie. Python 3.12.6 und Node 26.12.1 wurden lokal genutzt; CI konfiguriert Python 3.12 und Node 24. Aktuelle Befehlsnachweise, verbleibende Geräte-/Browserprüfungen und Archivstatus: [Sammlungsbericht](collection/2026-11-25/README.md).
