# Life OS: Projektkarte

Diese Karte unterscheidet den Stand auf `main`, offene Änderungen und geplante Integration. Sie ergänzt die [Projektorganisation](PROJECT_ORGANIZATION.md), ersetzt sie aber nicht.

## Anwendungen und Zuständigkeiten

| Bereich | Einstieg | Rolle |
| --- | --- | --- |
| Life OS | [README und Schnellstart](../README.md) | Lokal startbare Anwendung; gemeinsame Architektur und Integrationsverträge werden hier dokumentiert. |
| Planner / Organizer | [OrganizerLifeOS](https://github.com/makomajor/OrganizerLifeOS) | Aufgaben und einfache Projekte; Goals bleiben ein eigener Bereich. |
| Compass | [KompassLifeOS](https://github.com/makomajor/KompassLifeOS) | Gewohnheiten und Verlauf ihrer Erledigung. |
| Bestehende Integrationsplanung | [APP_INTEGRATION.md](APP_INTEGRATION.md) · [SERVER_ARCHITECTURE.md](SERVER_ARCHITECTURE.md) | Dokumentierte Architektur und frühere Planungsstände, insbesondere zu Rhythm und Fuel. Nicht mit dem Implementierungsstand gleichsetzen. |

## Branches und offene Änderungen

Stand: 3. Dezember 2026.

- `main`: veröffentlichter Stand dieses Repositorys. Der Schnellstart im README bezieht sich darauf.
- `docs/integration-plan`: [offener PR #1](https://github.com/makomajor/life-os/pull/1) für Workspace, ALPHA, Systemdokumentation und archivierte Quellen. Der PR ist nicht nur eine Dokumentationsänderung und ist noch nicht integriert.
- `OrganizerLifeOS` und `HabitsLifeOS`: Beim Abgleich zeigten beide Branches auf denselben Commit wie `main`. Sie sind daher keine separaten Versionen der Module. Diese Karte ändert nichts an den Branches.

## Nächster geplanter Schritt: Today v0.1

Today zeigt Aufgaben und Gewohnheiten für einen Tag. Planner und Compass bleiben jeweils Eigentümer ihrer Daten; Today zeigt die gemeinsame Sicht und leitet Aktionen an das zuständige Modul weiter. Eine Aufgabe kann für heute ohne Projekt angelegt und später zugeordnet werden. Die Integration gilt erst als umgesetzt, wenn Änderungen nach dem Neuladen erhalten bleiben und identische Wiederholungen einer Gewohnheitsaktion keine doppelte Erledigung erzeugen.

## Git und Dokumentation

- In der Entwicklung ein Repository pro Modul. Gemeinsame Schnittstellen und Architekturentscheidungen bleiben in Life OS, dem [künftigen Monorepo](MONOREPO_FOUNDATION.md).
- Kleine, thematisch abgegrenzte Branches und Pull Requests verwenden; vorhandene Historie nicht umschreiben. Änderungen an Produktcode von reiner Dokumentationspflege trennen.
- Persönliche Datenbanken, Sicherungen, Exporte, Zugangsdaten und private Notizen bleiben außerhalb von Git.
- Details und historische Bezugspunkte: [Organisation](PROJECT_ORGANIZATION.md#правила-git-и-данных) · [Bericht zur Organisation](ORGANIZATION_2026-11-10.md) · [MVP-Audit](MVP_REVIEW_2026-11-10.md) · [früherer Audit zur Datenhaltung](AUDIT_2026-11-02.md).
