# Working on Life OS

Life OS has an authenticated local FastAPI workspace, SQLite storage, a plain JavaScript frontend and the earlier Python-standard-library interface behind the same server. Preserve its existing workflows and data compatibility while introducing integrations incrementally.

- Read `docs/APP_INTEGRATION.md` for the current architecture and `docs/PROJECT_ORGANIZATION.md` for project locations and the implementation sequence. The earlier iCloud transport proposal is historical.
- The agreed target is one Life OS API server, initially on the Mac and later on a home server. The local authenticated server exists. Rhythm/Fuel synchronization and home-server deployment are not implemented yet; mobile apps retain their local offline storage.
- Personal databases, backups, exports, credentials and private Obsidian content stay outside Git. Never use the working database for tests or add demonstration records to it.
- Tests: `.venv-server/bin/python -B -m unittest discover -s tests -q` and `node --test tests/*.cjs assets/alpha3d/test_viewer.cjs`. Install `requirements-server-lock.txt` in the selected Python 3.12+ environment first. The HTTP test requires permission to open a temporary localhost port.
- German is the default product language; preserve English and Russian translations. User content is never translated automatically.
- Keep both launchers on loopback. The standalone legacy launcher is unauthenticated; the Workspace has authentication and CSRF, but remote/device access still requires separately tested network and HTTPS configuration.
- Shared training and nutrition objects must support edits from both Life OS and their specialized apps. Preserve snapshots, plan/fact separation, stable IDs, idempotency, revisions and explicit conflict handling.
- `/Users/mako/Code/python/MVP` is a separate existing repository with uncommitted work. Preserve its history and working changes; review before transplanting code or running migrations.

## ALPHA workspace

- Read `docs/ALPHA_WORKSPACE.md` for the current assistant integration. The dashboard has a saved-history mirror of the explicitly linked Codex thread (copy-and-open continuation, no direct send) and a separate persisted Life OS conversation. Keep those modes, drafts and exports distinct.
- Keep the initial Codex bridge read-only with execution capabilities disabled. Do not turn a chat request into unrestricted server-side command execution.
- Keep Alpha message history in SQLite and project tasks in their existing workspace tables. Proposed model decisions are not approvals or verified actions.
- Project context endpoints use an explicit document allowlist. Activity shows recorded file operations, commands and results; never add credentials or hidden reasoning.
- Speech synthesis and browser dictation are distinct from native ChatGPT Voice. Test with temporary data; preserve the existing user login.

## Repository organization

- Start with `docs/PROJECT_INDEX.md` for the current source map and dated reports. `docs/collection/2026-11-25/sources.json` records imported files, duplicates and excluded personal state.
- Active application code is in `app/`, `web/` and `web_workspace/`. `archive/` contains independent historical applications and experiments; do not activate their installers or apply them to the working database without a new integration task.
- ARCANA integration was reverted on 21 November. Project-map code is a staged experiment, not an installed feature. Preserve both as historical source rather than replacing the current interface.
- `assets/alpha3d/` contains asset authoring sources and existing QA; browser runtime copies remain in `web_workspace/`. Assistant skill distribution is under `integrations/codex/life-os/`.
