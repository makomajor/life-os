# Organizer on the Life OS server

> Уточнение Commander, 2026-11-21: актуальный раздел **Arcana / Аркана** — нативный Habit Tracker Life OS (`/?view=arcana`), реализованный в `web_workspace/workspace.js` и `workspace.css`. Он использует существующие привычки, дневные отметки и SQLite через API. В меню заменяет «Мой ритм»; отдельный пункт Planer удалён. Описанный ниже `/organizer/` остаётся прежним самостоятельным прототипом для совместимости. Его localStorage не импортируется автоматически.


2026-11-21. The organizer is available at `/organizer/`, behind the existing Life OS login. The workspace navigation calls it Planer / Organizer / Органайзер; the organizer has a return link to Life OS.

Source of truth: `Projects/Organizer/code` in the Alpha workspace. Run `python3 Projects/Organizer/sync_life_os.py --life-os <life-os-checkout>` from that workspace after source changes. The generated `web_organizer` snapshot is included with this repository so a server does not need an absolute path to the Mac workspace. Restart the existing server after changing Python routes.

Only explicitly listed public assets are served. Auth, CSRF, CSP and loopback binding are preserved. Hosted mode disables the organizer service worker so offline caching does not bypass the server login; the standalone download remains available separately.

This integration hosts the organizer on the same server. Organizer entries still use their existing browser-local `arcana-v1` storage and are not automatically merged into Life OS projects/tasks or its SQLite backups. Published Sites and local Life OS are different origins; transfer existing organizer entries with its JSON export/import, after retaining a backup. No automatic import or deletion is performed.

Tests: `.venv-server/bin/python -m unittest discover -s tests -q`; `node --test tests/test_workspace.cjs tests/test_alpha_link.cjs`. Organizer route tests use temporary databases only.
