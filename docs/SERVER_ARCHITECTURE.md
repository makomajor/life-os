# Архитектура Life OS

Фактическая локальная реализация на 25 ноября 2026 года. Основные источники — [create_app](../app/server.py), [Storage](../app/server_storage.py), [команды](../app/server_commands.py), [Alpha](../app/alpha.py) и [CodexHistory](../app/codex_history.py). [Исторический аудит](audits/system_2026_11_10/README.md) и [план интеграции](INTEGRATION_PLAN.md) сохраняют будущую модель; их целевые каталоги и связи не следует считать установленными компонентами.

## Назначение и границы

Life OS — однопользовательская локальная система распорядка, проектов и фактов. Браузерный Workspace и прежние предметные формы используют один сервер и одну SQLite. ALPHA добавляет диалог и представление ассистента, сохраняя ограничения чтения и раздельность историй.

Система не включает в свою рабочую базу самостоятельные Rhythm, Fuel, Obsidian и облачный Life OS · Mark. Их исходники, примеры и архитектурные планы не доказывают работающий обмен. Перенос сервера на домашнюю машину, мобильная синхронизация и выбранный индекс знаний остаются следующими этапами.

## C4 Context

Диаграмма показывает работающую локальную систему и её внешние зависимости. Как и в принятом комплекте аудита, представления C4 записаны Mermaid `flowchart` с явными границами.

```mermaid
flowchart LR
    U["Пользователь"] -->|"План, отметки, факты, диалог"| L["Life OS на Mac"]
    L -->|"Необязательный отдельный диалог и чтение истории"| C["Установленный Codex CLI и его авторизация"]
    L -->|"Разрешённые документы, профиль; запись событий"| S["Файловая база StarNet вне репозитория"]
    U -->|"Отправляет скопированный текст"| D["Исходный разговор в приложении Codex"]
```

Life OS не отправляет текст в активный разговор Codex: `CodexHistory.ALLOWED` содержит только инициализацию и чтения. Собственный чат запускает отдельный ограниченный `codex exec`; его модельное соединение использует штатный CLI. Конкретная модель и тариф в исходниках Life OS не закреплены. StarNet не требуется для обычного планировщика; при отсутствии профиля ALPHA есть встроенный короткий текст.

Источники: [Alpha.codex/documents/event](../app/alpha.py), [CodexHistory.ALLOWED/read](../app/codex_history.py), [режимы UI](../web_workspace/alpha.js).

## C4 Container

В первой рабочей версии браузер и сервер выполняются на одном компьютере. Все стрелки ниже соответствуют чтению/записи в текущем коде.

```mermaid
flowchart TB
    subgraph Browser["Браузер"]
        UI["Workspace и ALPHA: HTML, CSS, JavaScript"]
        OLD["Прежние формы /legacy"]
        LOCAL["localStorage: черновики и предпочтения"]
        UI --> LOCAL
    end
    subgraph Mac["Локальный компьютер"]
        API["Один Uvicorn / FastAPI-процесс; auth, команды, адаптер Legacy, ALPHA"]
        DB[("SQLite: items, logs, settings, ws_*")]
        AUTH["Отдельный файл пароля .auth.json"]
        BACKUP["Полные SQLite-копии"]
        CLI["Необязательные дочерние процессы Codex CLI"]
        FILES["Внешний каталог StarNet: разрешённые документы и events.jsonl"]
    end
    UI -->|"HTTP JSON, cookie, CSRF"| API
    OLD -->|"Те же origin и вход"| API
    API -->|"Транзакции"| DB
    API -->|"scrypt: настройка и проверка"| AUTH
    API -->|"SQLite backup и restore"| BACKUP
    API -->|"stdio: отдельный диалог или чтение истории"| CLI
    API -->|"Чтение allowlist; добавление событий"| FILES
```

GLB, портрет и renderer обслуживаются тем же защищённым сервером. Озвучка и диктовка выполняются браузерными API; доступность и возможный сетевой сервис диктовки зависят от браузера. Отдельного микросервиса, Redis, SQLAlchemy/Alembic, PostgreSQL или npm-сборки у основного приложения нет. Их наличие в архиве относится к другим версиям.

Источники: [server_launch.main](../app/server_launch.py), [create_app/legacy_response](../app/server.py), [Auth](../app/server_auth.py), [Alpha](../app/alpha.py), [requirements](../requirements-server-lock.txt).

## Слои и точки входа

| Слой / файл | Что делает |
| --- | --- |
| `Start Life OS.command` → `app/server_launch.py:main` | Проверяет окружение, выбирает пути/порт, узнаёт уже работающий экземпляр и запускает один worker на loopback |
| `app/server.py:create_app` | Жизненный цикл, lease, auth/CSRF/Origin/host boundary, маршруты и статические файлы |
| `app/server_commands.py` | Pydantic-модели и `apply/dispatch`: разрешённые предметные команды и атомарная ревизия |
| `app/server_storage.py:Storage` | Отдельный экземпляр прежнего ядра для выбранной БД, связь соединения с транзакцией, модель чтения, ID и снимки |
| `app/lifeos.py` | Существующая предметная логика, расписания, расчёты, items/logs, JSON/CSV, резервирование и legacy HTTP handler |
| `app/server.py:legacy_response` | Вызывает старый handler через in-memory request/response внутри общего сервера; отдельный Legacy-процесс для `/legacy` не запускается |
| `app/alpha.py` | Сохраняемые сообщения/запуски, контекст, CLI bridge, разрешённые документы, события и API ALPHA |
| `app/codex_history.py` | Отдельный read-only клиент локального app-server, проекция публичных сообщений и кеш |
| `web_workspace/server-client.js` | Преобразует UI-изменение в команды; при наличии `document.modelContext` регистрирует локальные инструменты страницы |
| `web_workspace/workspace.js` / `alpha.js` | Представления, формы, ожидание подтверждения, черновики; раздельные режимы диалога |

Это существующий переходный сервер с адаптером старого ядра. Папки `app/domain`, `app/services`, `app/sync` и `contracts/v1` из старого плана в рабочем дереве не созданы.

## Как сохраняется отметка

```mermaid
sequenceDiagram
    actor User as Пользователь
    participant UI as workspace.js
    participant Diff as server-client.js
    participant HTTP as server.py
    participant Cmd as server_commands.apply
    participant Store as Storage и legacy core
    participant DB as SQLite
    User->>UI: Выполнить ритуал
    UI->>Diff: diff старого и желаемого состояния
    Diff-->>UI: occurrence.mark
    UI->>UI: Сохранить pending-команду и operation_id
    UI->>HTTP: POST /api/v1/commands с cookie и CSRF
    HTTP->>HTTP: Проверить вход, Origin, размер и JSON
    HTTP->>Cmd: apply(storage, payload)
    Cmd->>Cmd: Проверить Envelope и модели команд
    Cmd->>Store: ensure_backup и transaction
    Store->>DB: BEGIN IMMEDIATE
    Cmd->>DB: Проверить space, generation и receipt
    alt Повтор того же запроса
        DB-->>Cmd: Прежняя applied_revision
    else Новая операция с актуальной ревизией
        Cmd->>Store: dispatch, snapshot_day, set_task_state
        Store->>DB: logs и ws_occurrences
        Cmd->>DB: Новая revision, receipt и ws_history
    end
    Store->>DB: COMMIT или ROLLBACK при ошибке
    Cmd->>Store: Прочитать состояние выбранного дня
    Cmd-->>HTTP: applied_revision и state
    HTTP-->>UI: Подтверждение или явная ошибка
    UI->>UI: Удалить pending только после успеха
```

Правка устаревшей ревизии и повтор того же ID с другим телом дают 409. Повтор уже принятой команды проверяется до `expected_revision`, но после пространства/поколения. Возвращённый `state` читается после commit и может включать более позднее состояние; квитанция `applied_revision` относится к конкретной операции. Сетевую неопределённость UI разрешает повтором той же команды или вручную, без автоматического слияния.

`Storage.transaction` удерживает `BACKUP_LOCK`, использует `BEGIN IMMEDIATE`, `ContextVar` и `OwnedConnection`: внутренний `commit()` старого helper не завершает пакет. `Storage.shared_id` читает сохранённое соответствие либо вычисляет UUIDv5 из пространства и старого ID без записи в БД. Источники: [apply/dispatch](../app/server_commands.py), [transaction/state/shared_id](../app/server_storage.py), [commit/sendPending](../web_workspace/workspace.js). [Тест повторов, конфликтов и отката](../tests/test_server.py).

## Реляционная модель

В одной SQLite сосуществуют старые таблицы и расширения Workspace/ALPHA. `schema_meta.version = 5` относится к прежнему ядру; `version: 1` в JSON состояния — другой формат, не номер всей схемы. Workspace и ALPHA создают дополнительные таблицы через `CREATE TABLE IF NOT EXISTS` при старте.

ER ниже показывает ключевые предметные таблицы и реальные внешние ключи. Остальные служебные таблицы перечислены после схемы. Связь `ws_occurrences.entity` с ID элемента проверяется кодом и не объявлена FK.

```mermaid
erDiagram
    items |o--o{ logs : item_id
    items |o--o| ws_identity : legacy_id
    ws_projects ||--o{ ws_tasks : project_id
    ws_projects |o--o{ ws_inbox : project
    items {
        integer id PK
        text type
        text name
        text metadata_json
    }
    logs {
        integer id PK
        integer item_id FK
        text type
        text log_date
        text metadata_json
    }
    ws_identity {
        text id PK
        integer legacy_id FK, UK
    }
    ws_projects {
        text id PK
        text title
        text outcome
        text status
    }
    ws_tasks {
        text id PK
        text project_id FK
        text scheduled
        integer done
        text done_on
    }
    ws_inbox {
        text id PK
        text title
        text state
        text project FK
    }
    ws_occurrences {
        text date PK
        text entity PK
        text snapshot
    }
```

| Остальные таблицы | Смысл |
| --- | --- |
| `settings`, `schema_meta` | Настройки прежнего ядра и версия его схемы |
| `ws_meta` | Одна строка: пространство, поколение, общая ревизия, focus и явный отказ от старого фокуса |
| `ws_reviews` | Записи обзора Workspace по дате; отдельны от Legacy `logs.type=weekly_review` |
| `ws_receipts`, `ws_history` | ID/хеш/ревизия принятой команды и последовательность сохранённых пакетов; мобильный change-feed ещё не реализован |
| `ws_sessions` | Хеш токена, CSRF и срок сеанса; пароль здесь не хранится |
| `ws_alpha_messages`, `ws_alpha_runs` | Самостоятельный диалог и состояние генерации. Run ID совпадает с ID пользовательского сообщения, ответ имеет `reply-` prefix; FK между таблицами нет |
| `ws_alpha_codex_link` | Одна явная ссылка на разговор, метаданные и кеш последней очищенной страницы |

`ws_meta.focus`, `ws_occurrences.entity`, `ws_history.operation` и связь Alpha run/message — логические ссылки без SQL FK. Для `ws_tasks.project_id`, `ws_inbox.project` и `ws_identity.legacy_id` FK есть. Состав и ограничения: [schema.sql](../app/schema.sql), [server_storage.SCHEMA](../app/server_storage.py), [alpha.SCHEMA](../app/alpha.py).

Повторяемые рутины/добавки и факты их выполнения остаются `items/logs`; Workspace не создаёт вторые независимые отметки. Новый проект и старая цель — разные записи. Снимок дня фиксируется при отметке и при изменении определения; существовавшие до Workspace утраченные названия восстановить невозможно. План, факт, snapshot пищевой ценности и результаты не подменяют друг друга. [Модель Legacy](PRODUCT.md), [проверки снимков](../tests/test_server.py).

## Доступ, сохранение и внешние зависимости

Пароль: отдельный JSON с солью и scrypt-хешем, создаваемый с правами 0600. Cookie `lifeos_session` — HttpOnly, SameSite Strict, до семи дней; в SQLite хранится хеш токена. Текущий HTTP loopback cookie не имеет Secure. Проверяются CSRF и Origin. Запросы к частным API и ALPHA без входа отклоняются; root/static login shell, health и auth bootstrap доступны для входа. OpenAPI/Swagger отключены.

SQLite использует WAL, foreign keys и блокировки. Один пишущий процесс обеспечивают launcher и Unix `fcntl` lease. Полная SQLite-копия включает `ws_*`, в том числе ALPHA, но не отдельный auth JSON и не browser storage. Restore с незавершённым ответом ALPHA блокируется; после успешного восстановления меняется generation и удаляются сеансы. [Запуск и восстановление](LOCAL_SETUP.md).

Собственный чат ALPHA запускает ограниченный `codex exec` и сохраняет результат в SQLite; выбранный контекст передаётся только при флажке. Модельный ответ не вызывает `server_commands.apply`. WebMCP страницы — отдельный путь инструментальных поручений через тот же API и проверки. В основном FastAPI нет endpoint `/mcp`; он есть в некоторых архивных версиях. [ALPHA](ALPHA_WORKSPACE.md), [команды страницы](ALPHA_COMMANDS.md).

## Подтверждённые решения и ограничения

| Решение | Подтверждённое основание | Ограничение / источник |
| --- | --- | --- |
| Сохранить SQLite и прежнее ядро, добавить адаптер | Сохранение истории и рабочих сценариев прямо записано в плане интеграции | Модель MVP не переносится автоматически; [INTEGRATION_PLAN §1–2](INTEGRATION_PLAN.md), `Storage.__init__` |
| Один процесс и одна lease на БД | `BACKUP_LOCK` согласует составные операции внутри процесса; это объяснено в плане | Несколько Uvicorn workers/пишущих серверов над одной БД не допускаются; [ownership](../app/ownership.py) |
| Семантические команды, receipt и общая ревизия | Повтор после потери ответа и откат пакета зафиксированы в плане и реализованы в `apply` | Ревизия всего пространства, ручные конфликты; [тест](../tests/test_server.py) |
| Сохранённые снимки определения и факты отдельно | Требование не переписывать историю закреплено в концепте и проверено тестом | Полной восстановленной истории дней до появления снимков нет; [CONCEPT](CONCEPT.md), `snapshot_day` |
| Раздельные диалоги ALPHA и read-only bridge | Текущий код и отчёты интеграции явно сохраняют границы и запрет автоматического исполнения | Прямой writer в исходный Codex-разговор отсутствует; [ALPHA_WORKSPACE](ALPHA_WORKSPACE.md) |
| Plain JavaScript без сборки в основном приложении | Так устроены текущие `web*` и launchers | Отдельного подтверждённого сравнения UI-фреймворков для нынешнего объёма не найдено |
| Mac сейчас, домашний API позже; iCloud отменён | Решение пользователя записано в APP_INTEGRATION от 10 ноября | HTTPS, устройства и мобильный контракт пока не реализованы; [APP_INTEGRATION](APP_INTEGRATION.md) |

## Открытые вопросы и расхождения

- UI Workspace и ALPHA формируют текущую дату в `Europe/Berlin`; backend `today_iso()` использует дату ОС. Настраиваемой временной зоны всего пространства нет. Поведение на границе дня при другой зоне сервера отдельно не проверено.
- Новые `ws_*` пока не имеют самостоятельного упорядоченного migration ledger. Будущее изменение их схемы потребует явной миграции; legacy version 5 не описывает все эти расширения.
- JSON Workspace не включает историю ALPHA и не имеет обратного импорта. Экспорт диалога ограничен загруженной частью, собственный API отдаёт последние 100 сообщений.
- Полные интервалы пауз/архивирования и перенос существующей истории всех внешних приложений не подтверждены. Старые планы не следует использовать для пересчёта истории без проверки.
- Видимость документа/события StarNet определяется внешними файлами; таблица проектов Life OS не является автоматически каталогом всех файловых проектов.
- Версия и стабильность API внешнего Codex CLI не зафиксированы в зависимостях. Тесты текущей интеграции используют управляемые временные providers; новый реальный модельный вызов в этой документационной проверке не выполнялся.
- Датированные `STATUS_2026-11-20` и аудит 10 ноября сохраняют историю. Их утверждения «ALPHA/сервер ещё не подключён» не описывают нынешний локальный read-only bridge.

## Проверка представления системы

Схемы сверены с названными фабриками, маршрутами, SQL и вызовами. 25 ноября прошли 97 Python- и 65 Node-тестов; проверены отдельная копия исходников, синтаксис и сценарий launcher на временной базе. Подробные границы, команды и результаты — в [отчёте](collection/2026-11-25/README.md). Эти результаты не подтверждают мобильную синхронизацию, внешний HTTPS, постоянную службу или полноту всех архивных прототипов.
