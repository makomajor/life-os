# Life OS: Übergang zum Monorepo

**Entscheidung vom 5. Dezember 2026.**

Während der Entwicklung bleibt jedes Modul in seinem eigenen Repository. `makomajor/life-os` ist das Hauptrepository für die gemeinsame Grundlage und wird schrittweise zum Monorepo. Ein Modul wird erst übernommen, wenn sein erster durchgängiger Anwendungsfall die Integrationsprüfungen besteht. Die bestehenden Modul-Repositories und ihre Historie bleiben dabei erhalten.

## Zielstruktur und heutiger Stand

| Pfad | Zweck | Stand in diesem Schritt |
| --- | --- | --- |
| `app/`, `web/`, `tests/` | Startbare bestehende Anwendung und Tests | Unverändert |
| `apps/web/` | Künftige React-/TypeScript-Oberfläche und Anwendungshülle | Platzhalter mit README |
| `apps/api/` | Künftige Python-/FastAPI-Anwendung | Platzhalter mit README |
| `packages/` | Gemeinsame UI-Komponenten und API-Client | Erst anlegen, wenn tatsächlich wiederverwendeter Code vorliegt |
| `docs/` | Architektur, Modulgrenzen und Integrationsverträge | Gemeinsame Grundlage |

Bevor Module zusammengeführt werden, werden Quell-Repository und Commit festgehalten. Import, Datenmigration und Abschaltung eines alten Entwicklungspfads sind getrennte Entscheidungen. Persönliche Daten, Zugangsdaten, Exporte und private Notizen gehören nicht ins Repository. Der archivierte PR #1 ist eine Referenz, kein Importpaket.

## Reihenfolge

1. Heute im Hauptrepository nur die Struktur und das Vorgehen dokumentieren; die bestehende Anwendung bleibt startbar.
2. Planner getrennt weiterentwickeln: Aufgabe mit lokalem Datum ohne Projekt anlegen, abschließen und nach Neuladen dieselbe Aufgabe mit Datum und Status sehen. Ein wiederholter Erstellungsaufruf darf keine zweite Aufgabe erzeugen.
3. Compass getrennt weiterentwickeln: eine einfache und eine messbare Gewohnheit; wiederholte Übermittlung darf Fortschritt nicht doppelt zählen.
4. Schnittstellen und Datenzuständigkeit prüfen und Module einzeln in kleinen Pull Requests integrieren. Planner und Compass behalten die Zuständigkeit für ihre Daten; Today zeigt beide an und leitet Aktionen weiter.
