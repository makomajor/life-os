# Working on Life OS

Life OS is currently a local Python-standard-library application with SQLite and a plain JavaScript frontend. Preserve its existing workflows and data compatibility while introducing integrations incrementally.

- Read `docs/APP_INTEGRATION.md` for the current architecture and `docs/PROJECT_ORGANIZATION.md` for project locations and the implementation sequence. The earlier iCloud transport proposal is historical.
- The agreed target is one Life OS API server, initially on the Mac and later on a home server. Rhythm and Fuel retain local offline storage and synchronize through this API. This target is not implemented yet.
- Personal databases, backups, exports, credentials and private Obsidian content stay outside Git. Never use the working database for tests or add demonstration records to it.
- Tests: `python3 -m unittest discover -s tests -q` and `node --test tests/test_frontend.cjs tests/test_i18n.cjs`. The HTTP test requires permission to open a temporary localhost port.
- German is the default product language; preserve English and Russian translations. User content is never translated automatically.
- Do not expose the existing unauthenticated localhost server to the network. Authentication and the client API must precede phone or remote access.
- Shared training and nutrition objects must support edits from both Life OS and their specialized apps. Preserve snapshots, plan/fact separation, stable IDs, idempotency, revisions and explicit conflict handling.
- `/Users/mako/Code/python/MVP` is a separate existing repository with uncommitted work. Preserve its history and working changes; review before transplanting code or running migrations.
