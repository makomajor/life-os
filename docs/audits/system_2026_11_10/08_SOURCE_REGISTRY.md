# Источники, приоритет и границы аудита

## Приоритет сведений

Текущее состояние подтверждается кодом и воспроизводимым запуском. Пользовательские решения определяют цель продукта. Предложение из чата или документа не означает его принятия/реализации. В споре исторического плана и позднего явного выбора пользователя применяется поздний выбор; код может при этом ещё отставать.

## Подготовленные документы Life OS

| Документ в `life-os/docs` | Роль в этом комплекте |
|---|---|
| `APP_INTEGRATION.md` | Актуальная шапка фиксирует API вместо iCloud; остальная часть — история требований общей модели |
| `SERVER_ARCHITECTURE.md` | Сервер Mac → home, replica constraints, доступ и перенос |
| `INTEGRATION_PLAN.md` | Основной инженерный baseline и этапы A–G; подтверждён draft PR #1 |
| `PROJECT_ORGANIZATION.md` | Расположение проектов и репозиториев, состояние MVP |
| `ORGANIZATION_2026-11-10.md` | Историческое свидетельство организации Git, не приёмка нового API |
| `MVP_REVIEW_2026-11-10.md` и `audits/mvp_2026_11_10/*` | Повторно выполненный анализ MVP, не запуск над PostgreSQL пользователя |
| `AUDIT_2026-11-02.md` | Сохранность данных и действующие регрессии Life OS |
| `CONCEPT.md` | Поведение привычек, сигнал, минимум, факт и проверяемое изменение |
| `WORKFLOW_IMPLEMENTATION.md` | Реализованные сценарии старого слоя и их границы |
| `PRODUCT.md`, `TECHNIK.md`, `USAGE.md`, `LOCAL_SETUP.md` | Описание текущих сущностей, интерфейсов и эксплуатации |
| `INTERFACE.md` | История правок интерфейса; новая выбранная композиция уточняет его будущее |
| `SCREEN_DESIGN_CONCEPTS.md` | Выбор главного экрана, сравнение остальных экранов и канбан |
| `NEXT_DEVELOPMENT_STEPS.md` | Предложенная последовательность подключения нового UI |
| `PROJECT_SYNTHESIS.md`, `GROWTH_SYSTEM.md`, `REVIEW.md` | Исторические решения; не восстанавливать отменённый «Мой путь» или обязательную идентичность |
| `repository-templates/ios.gitignore` | Подготовленная защита от загрузки личных данных/сборок |

Каталог всех обнаруженных Markdown-документов с путями и отпечатками: [document-index.md](evidence/document-index.md). Полная машинная инвентаризация: [inventory.json](evidence/inventory.json). Отпечаток и заголовки — средство навигации и контроля версии; семантический обзор сосредоточен на моделях, storage boundaries, API и требованиях интеграции.

## Ключевые исходники

| Область | Подтверждающие файлы |
|---|---|
| Текущий сервер | `/Users/mako/Workspace/Code/apps/life-os/app/lifeos.py`: `CURRENT_SCHEMA_VERSION`, `ITEM_TYPES`, `BACKUP_LOCK`, `dashboard_payload`, `LifeOSHandler`; `app/schema.sql`; `app/launch.py` |
| Текущий UI | `web/app.js`, `web/i18n.js`, `web/locales.json`, `tests/test_frontend.cjs`, `tests/test_i18n.cjs` |
| Новый интерфейс | `…/.codex/visualizations/2026/11/10/01a1c38b-017c-7940-84c1-98a7d59e8761/sites/life-os-screen-review/dist/{prototype.html,workspace.js,workspace.css}`; commit `bae9f13c9370b0f66c24bb0609cadd4f9ce68218` |
| ZIP | `/Users/mako/Downloads/Life_OS_Mac_Local.zip`; `backend/{main,models,store,auth,mcp}.py`, `tests/test_local.py`, `frontend/App.tsx`, `README_RU.md` |
| Sites Mark | `/private/tmp/lifeos-sites-mark-audit/.sites-checkout`, commit `681804f60cf7ab040abc344ddb7a99202eba4fb8`; `lib/life-store.ts`, `app/mcp/route.ts`, `db/schema.ts`, `app/chatgpt-auth.ts` |
| MVP | `/Users/mako/Code/python/MVP`; `MVP_Blueprint.md`, `MVP_MasterPlan_v0.1.md`, `MVP.md`, app/services/repositories/models/schemas, Alembic; неизменное dirty working tree |
| Rhythm | `TrainApp/TrainAppApp.swift`, активный `TrainApp/Rhythm/{RhythmModels,RhythmSession,RhythmProgress}.swift`, `Tests/run.sh`, `Docs/Reliability.md`, `REPOSITORY.md` |
| Fuel | `Fuel/App/Persistence.swift`, `Models/{Food,FoodEntry,DailyGoal,Recipe}.swift`, Repositories, Backup, `Documentation/{Recipes,BackupsAndEditing,WeeklyStatistics}.md` |
| Остальные | `apps/study/app.js`, `apps/supp/SuppNative/README.md`, train-bot/books-bot README и структура; без запуска ботов или API генерации |

Временный checkout Sites — исследовательская копия, не новая production-папка и не место для личных данных. Его credential не сохранялся в документы. Аудит не менял публикации, базы или настройки Sites.

## Чаты и решения

Доступные чаты прочитаны инструментами приложения; текущая длинная беседа также использована как прямой источник выбора дизайна. Заголовки ниже приведены как возвращены приложением.

| Чат | ID | Использованные сведения |
|---|---|---|
| «Спланировать объединение 1» | `01a1c38b-017c-7940-84c1-98a7d59e8761` | Текущий чат: сервер Mac/home; новый UX; необязательный фокус; стек/шкала дня; канбан; меню слева; запрос этого аудита |
| «Спланировать объединение проектов» | `01a1c393-2839-7143-9f58-2454f5dfedc6` | Выбор makomajor, организация репозиториев, аудит MVP, integration PR #1 |
| «Проанализировать проекты и GitHub» | `01a1c391-8c1a-7f23-bbed-2446150e4a71` | Дополнительная инвентаризация и прежняя невозможность получить новый источник |
| «Оценить интеграцию базы знаний» | `01a1c3d8-ef43-7020-9275-4bfbe3accdbd` | Материал → действие → практика → результат; оригиналы в Obsidian; note IDs и индекс |
| «Анализ интеграции проектов» | `6af29186-fe48-83ed-a0ce-e05b3f41ab28` | Роли StarNet/ALPHA и общий контекст; утверждения прежнего чата о состоянии проверены файлами |
| «Life OS Web App erstellen» | `6af28534-b21c-83ed-9e2d-6e0308151296` | Подготовка Sites и локального ZIP, localhost-ограничение, отдельное облачное хранилище |
| «Проектирование Life OS» | `6af2908a-1c0c-83eb-82dc-8576e4c89527` | Центральная платформа и роль ассистента; минимальные следующие действия |

Дублированные ветки с похожими заголовками не считаются отдельными утверждёнными требованиями. Полные chat dumps не копировались в отчёт: там есть личный контекст и старые одноразовые настройки доступа, не нужные для архитектуры.

## StarNet и KnowledgeForge

Корень: `/Users/mako/Workspace/Projekte/Alpha StarNet v1.0`.

Сопоставлены `Notes/2026-11-01-focus-to-result-workflow.md`, pilot report, `Instructions/ALPHA_Master_Blueprint_v1/02_ARCHITECTURE_RU.md`, `KnowledgeForge/README.md`, secure-runner source layout и технические/контентные отчёты. `TECHNICAL_REPORT.md` с ранним BLOCKED, `COMPLETION_REPORT.md` с техническим PASS и поздний `CONTENT_PILOT_REPORT.md` с непринятым reviewer — разные последовательные этапы. Ни один не доказывает готовность публикации в реальный Vault.

Личные dossier, дубли исторических instruction packs, скрытая агентная память и текущие модели/стоимость не являются предметом проверки. Их инвентаризация не меняет политику доступа и не запускает агентов, Docker или Ollama.

## Методики и первичные технические источники

Проверены 10 ноября 2026. Проектные решения и конкретные схемы выше — авторское применение методов к этому коду, не рекомендация авторов методов о Life OS.

- [C4 diagrams](https://c4model.com/diagrams): используем context/container/component и deployment/runtime по потребности, без обязательного моделирования каждого класса.
- [arc42 overview](https://arc42.org/overview/): цели/ограничения, структура, выполнение, размещение, сквозные подходы, решения, качества, риски и словарь.
- [Michael Nygard: ADR](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions): небольшие записи контекста, решения, статуса и последствий; старые решения сохраняют историю.
- [FastAPI dependency overrides](https://fastapi.tiangolo.com/advanced/testing-dependencies/): изолируемое хранилище в тестах HTTP.
- [SQLite WAL](https://www.sqlite.org/wal.html): локальное совместное использование, ограничения сетевой файловой системы и конкурентной записи; это не протокол синхронизации устройств.
- [OWASP session management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html): свойства и жизненный цикл сессий; конкретные реализации нужно тестировать.
- [Obsidian URI](https://help.obsidian.md/Extending+Obsidian/Obsidian+URI): открытие оригинала и необходимость корректного кодирования путей/заголовков.

## Ограничения заключения

Не выполнялись новый iOS device run, полная сборка Fuel, нагрузочные тесты, аудит сторонних npm-пакетов/уязвимостей, тест работающей частной сети, восстановление личной БД, миграции PostgreSQL, security certification runner или проверка всех старых архивов вне выбранных проектов. Личное наполнение БД не анализировалось. Этот аудит — достаточная проверяемая архитектурная база для поэтапного внедрения, а не обещание готовности всех интеграций.
