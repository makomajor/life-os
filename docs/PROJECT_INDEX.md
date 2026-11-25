# Карта проекта Life OS

25 ноября 2026 года. Основной репозиторий — [makomajor/life-os](https://github.com/makomajor/life-os), рабочая папка — `Workspace/Code/apps/life-os`. Здесь собраны исходники локального приложения, документация, дизайн и связанные инженерные наработки. Личные данные остаются вне Git.

Life OS помогает составлять и отслеживать распорядок, поддерживать привычки и связывать ежедневные действия с проектами и результатами. Последний зафиксированный продуктовый приоритет — удобная рутина и дисциплина. [Полная формулировка назначения](PROJECT_PURPOSE_2026-11-12_RU.md) — смысловой снимок от 12 ноября; последующие технические возможности перечислены ниже.

## Дерево и точки входа

```text
life-os/
├── README.md                         основной вход: запуск и выбор документа
├── Start Life OS.command             macOS → app.server_launch
├── Setup Life OS Workspace.command   Python 3.12+, окружение, pip lock
├── Start Life OS Legacy.command      отдельный старый launcher
├── requirements-server*.txt          серверные зависимости и lock
├── app/
│   ├── server_launch.py              CLI: пути, порт, один Uvicorn worker
│   ├── server.py                     create_app, boundary, routes, legacy_response
│   ├── server_auth.py                Auth: пароль, sessions, CSRF
│   ├── ownership.py                  DatabaseLease: Unix file lock
│   ├── server_commands.py            модели Envelope/Command, apply/dispatch
│   ├── server_storage.py             SCHEMA, Storage, snapshots/read model
│   ├── lifeos.py                     прежние доменные правила, logs, backup/restore
│   ├── schema.sql                    items/logs/settings/schema_meta
│   ├── alpha.py                      сообщения, runs, контекст, CLI, alpha routes
│   ├── alpha-response.schema.json    формат структурированного ответа модели
│   ├── codex_history.py              read-only stdio adapter и фильтрация истории
│   ├── launch.py                     standalone ThreadingHTTPServer
│   └── i18n.py                       язык серверных сообщений
├── web_workspace/                    Workspace, ALPHA, CSS, GLB и browser adapter
├── web/                              подробные Legacy-формы и каталог переводов
├── tests/                            текущие Python/Node проверки
├── assets/alpha3d/                   генератор и сохранённая QA 3D-asset
├── assets/alpha-references/          варианты и задания создания персонажа
├── integrations/codex/life-os/       поставка локального навыка и команды
├── docs/                             действующие инструкции и датированные отчёты
├── design/                           прототипы и проверенные ориентиры
├── archive/                          отдельные старые приложения и эксперименты
└── .github/workflows/checks.yml       чистое CI-окружение, Python/Node тесты
```

`data/`, `exports/`, `.venv-server/` и файлы пароля создаются локально и исключены из Git. `__init__.py` обозначает пакет `app`. Папки `app/api`, `app/domain`, `app/sync` из исторического плана не являются текущей структурой.

## Где менять конкретную функцию

| Задача | Начать с | Проверка |
| --- | --- | --- |
| Запуск, порт, внешние пути | [server_launch.main](../app/server_launch.py), [Start](../Start%20Life%20OS.command) | `--help`, временная база; [ownership](../app/ownership.py) |
| Вход, cookie и CSRF | [server.boundary](../app/server.py), [Auth](../app/server_auth.py) | [test_server.py](../tests/test_server.py), [test_alpha.py](../tests/test_alpha.py) |
| Проект, шаг, входящее или фокус | [MODELS/apply/dispatch](../app/server_commands.py) | [test_server.py](../tests/test_server.py), [test_workspace.cjs](../tests/test_workspace.cjs) |
| Ритуал, его история и ID | [Storage.habit/entries/snapshot_day](../app/server_storage.py), `habit.upsert`/`occurrence.mark` | тесты снимков и интервального расписания в `test_server.py` |
| Питание, подход, чтение, состояние | [lifeos.py](../app/lifeos.py), [web/app.js](../web/app.js) | [test_lifeos.py](../tests/test_lifeos.py), [test_frontend.cjs](../tests/test_frontend.cjs) |
| Небольшая корректировка привычки | `create_adjustment`/`resolve_adjustment` в [lifeos.py](../app/lifeos.py), [WORKFLOW_IMPLEMENTATION](WORKFLOW_IMPLEMENTATION.md) | [test_growth.py](../tests/test_growth.py), [test_audit.py](../tests/test_audit.py) |
| Преобразование UI в API-команды | [LifeOSClient.diff](../web_workspace/server-client.js), [commit/sendPending](../web_workspace/workspace.js) | [test_workspace.cjs](../tests/test_workspace.cjs) |
| Инструменты страницы WebMCP | [server-client.js](../web_workspace/server-client.js), [ALPHA_COMMANDS](ALPHA_COMMANDS.md) | [test_webmcp.cjs](../tests/test_webmcp.cjs) |
| Собственный чат ALPHA | [Alpha.submit/respond/codex](../app/alpha.py), [alpha.js](../web_workspace/alpha.js) | [test_alpha.py](../tests/test_alpha.py) |
| Зеркало Codex и его черновик | [CodexHistory](../app/codex_history.py), `linked_history`, `chooseSource` | [test_codex_history.py](../tests/test_codex_history.py), [test_alpha_link.cjs](../tests/test_alpha_link.cjs) |
| Озвучка, диктовка, 3D | [alpha.js](../web_workspace/alpha.js), [alpha-avatar3d.js](../web_workspace/alpha-avatar3d.js) | `test_alpha_link.cjs`, [test_viewer.cjs](../assets/alpha3d/test_viewer.cjs) |
| Backup, импорт, restore | `create_backup`/`restore_backup` в [lifeos.py](../app/lifeos.py), guard в [server.py](../app/server.py) | `test_server.py`, [test_audit.py](../tests/test_audit.py) |
| Языки | [web/locales.json](../web/locales.json), [web/i18n.js](../web/i18n.js), [app/i18n.py](../app/i18n.py); каталоги в Workspace/ALPHA | [test_i18n.py](../tests/test_i18n.py), [test_i18n.cjs](../tests/test_i18n.cjs) |

Источники карты — перечисленные файлы и тесты. Таблицы и фактические связи — в [архитектуре](SERVER_ARCHITECTURE.md#реляционная-модель); параметры процесса и пути — в [LOCAL_SETUP](LOCAL_SETUP.md#параметры-и-пути).

## Рабочее приложение

| Путь | Содержимое |
| --- | --- |
| `app/` | FastAPI, вход и CSRF, SQLite, команды, прежнее ядро, ALPHA и адаптер истории Codex |
| `web_workspace/` | Новый Workspace, ALPHA, озвучка, локальный WebMCP и 3D-компаньон |
| `web/` | Прежние разделы: журнал, книги, питание, тренировки, поиск, экспорт и восстановление |
| `tests/` | Проверки текущего Python и JavaScript на временных/синтетических данных |
| `assets/alpha3d/` | Генератор, исходный GLB, renderer, тесты и сохранённые результаты проверки аватара |
| `assets/alpha-references/` | Предыдущие варианты и задания создания персонажа; текущий runtime остаётся в `web_workspace/` |
| `integrations/codex/life-os/` | Сохранённая поставка локального навыка управления Life OS и справочник команд |

Запуск: **Start Life OS.command**, `http://127.0.0.1:8870/`. На новом Mac сначала **Setup Life OS Workspace.command**. [Инструкция Workspace](WORKSPACE_V1.md) описывает хранение, конфликты, экспорт и резервирование. Сетевой доступ с других устройств пока не подготовлен.

ALPHA имеет два раздельных режима: собственный сохраняемый чат через ограниченный Codex CLI bridge и зеркало сохранённой истории выбранного разговора Codex. В зеркале ответ копируется и отправляется пользователем в исходном чате. [Подробности](ALPHA_WORKSPACE.md), [локальные команды](ALPHA_COMMANDS.md). Для профиля, документов и ленты StarNet используется отдельный каталог `LIFEOS_ALPHA_WORKSPACE`; его личное содержимое не включено в репозиторий. Обычный Workspace работает самостоятельно.

## Документы и история решений

| Материалы | Назначение |
| --- | --- |
| [CONCEPT](CONCEPT.md), [PRODUCT](PRODUCT.md), [WORKFLOW_IMPLEMENTATION](WORKFLOW_IMPLEMENTATION.md) | Механика привычек, действий, занятий и проверки изменений |
| [WORKSPACE_V1](WORKSPACE_V1.md), [проверка от 10 ноября](WORKSPACE_V1_VALIDATION.md) | Первая версия нового локального интерфейса |
| [ALPHA_WORKSPACE](ALPHA_WORKSPACE.md), [отчёты 20–21 ноября](reports/alpha/) | Последующее развитие чата, истории, команд и аватара |
| [Системный аудит](audits/system_2026_11_10/README.md) | Архитектура, модель данных, ADR, требования, риски и исходные свидетельства |
| [APP_INTEGRATION](APP_INTEGRATION.md), [INTEGRATION_PLAN](INTEGRATION_PLAN.md) | Общий API, двусторонняя модель Rhythm/Fuel и этапы интеграции |
| [NEXT_DEVELOPMENT_STEPS](NEXT_DEVELOPMENT_STEPS.md) | Последний продуктовый приоритет; старый технический план нужно читать вместе с текущим состоянием ALPHA |
| [Исследования](research/), [привычки](HABIT_TOOLS_REVIEW_2026-11-12.md), [GitHub-кандидаты](HABIT_GITHUB_SHORTLIST_2026-11-12.md) | Датированные сравнения готовых инструментов |
| [Реестр сборки](collection/2026-11-25/README.md) | Что собрано, откуда, что исключено и как проверено |

В архитектурном комплекте 10 ноября есть будущие схемы и этапы, часть которых позднее реализована. Текущий код и датированные отчёты определяют фактическое состояние. iCloud Drive как общий транспорт заменён единым API; локальный сервер уже существует, а синхронизация Rhythm/Fuel ещё не подключена.

## Дизайн и исторические реализации

| Путь | Статус |
| --- | --- |
| `design/prototypes/2026-11-10/` | Отдельные HTML-варианты главного экрана, стека и других разделов |
| `design/prototypes/screen-review/` | Сохранённый Sites/HTML-прототип с собственным браузерным хранилищем |
| `design/references/` | Проверенные отдельные графические ориентиры |
| `archive/mac-local-2026-11-10/` | Самостоятельная прежняя React/FastAPI-копия из Downloads, включая исходники и собранный интерфейс |
| `archive/sites-mark/` | Исходники отдельного облачного Life OS · Mark, полученные из Sites; личные данные облачной базы не экспортировались |
| `archive/experiments/webmcp-install-2026-11-21/` | Подготовка установленного WebMCP-моста и предыдущие снимки; действующая версия уже в `web_workspace/server-client.js` |
| `archive/experiments/project-map/` | Незавершённая staged-карта заметок/проектов; в рабочий сервер не включена |
| `archive/experiments/arcana-lifeos/` | Снимки и код отменённой 21 ноября интеграции ARCANA; не запускать для восстановления функций |

Архивы сохраняют происхождение и прежнее поведение. Они не подключены к основному запуску или CI-набору приложения. Их `data/`, авторизация и зависимости не переносятся в рабочее пространство. Некоторые старые установщики содержат исходные абсолютные пути; их нельзя запускать как способ установки актуального Life OS.

## Связанные самостоятельные проекты

Rhythm и Fuel остаются отдельными приложениями и репозиториями: [Rhythm](https://github.com/makomajor/rhythm), [Fuel](https://github.com/makomajor/fuel). MVP/BioHack, StarNet, ARCANA и Obsidian сохраняют собственные исходники, историю и данные. В этот репозиторий включены необходимые интеграционные снимки и технические отчёты; личный Vault и база ассистента не импортированы.

## Проверка текущей версии

Python 3.12+, Node.js для тестов: CI 24, локальная проверка 26.12.1. В подготовленном окружении:

```sh
.venv-server/bin/python -B -m unittest discover -s tests -q
node --test tests/*.cjs assets/alpha3d/test_viewer.cjs
```

Первый набор включает временный HTTP-сервер. Тесты не должны использовать рабочую базу. Для воспроизводимой установки серверных зависимостей используется `requirements-server-lock.txt`. Подробные результаты текущей сборки — в [отчёте](collection/2026-11-25/README.md).
