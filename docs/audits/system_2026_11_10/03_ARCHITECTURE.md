# Целевая архитектура

Структура документа адаптирует arc42. Диаграммы показывают уровни C4 через Mermaid, а не заявляют соответствие конкретной UML-нотации. Это **to-be**, не состояние установленной системы.

## 1. Цели качества и ограничения

Одно личное пространство и владелец; Mac сейчас, домашний сервер позже. SQLite на первом этапе, локальная работа iOS сохраняется. Текущая история Life OS совместима. Существующие bundle identifiers и подпись не меняются. Новые понятия не вводятся пустыми пакетами без используемого сценария.

## 2. C4 — контекст системы

```mermaid
flowchart LR
 U[Пользователь] --> L[Life OS — личный план и факты]
 A[Ассистент] -->|Разрешённые чтения и команды| L
 R[Rhythm] <-->|Общие тренировки| L
 F[Fuel] <-->|Общее питание| L
 O[Obsidian Vault] -->|Выбранные материалы и ссылки| L
 L -->|Ограниченное поручение| S[StarNet / исполнитель]
 S -->|Артефакт и доказательство| L
 G[GitHub — исходники и ADR] -. разработка .-> L
```

GitHub не хранит личные факты и не заменяет backup. Ассистент, веб и iOS — разные клиенты одной системы; права на Mac из конкретного чата не равны доступу любого облачного клиента к домашнему серверу.

## 3. C4 — контейнеры

```mermaid
flowchart TB
 subgraph Clients[Клиенты]
 W[Web UI — HTML/CSS/JS modules]
 R[Rhythm + JSON и outbox]
 F[Fuel + SwiftData и outbox]
 A[Инструменты ассистента]
 end
 subgraph Host[Mac / будущий домашний сервер]
 P[HTTPS-вход / частная сеть]
 API[Life OS FastAPI — один процесс]
 DB[(SQLite + durable журналы)]
 FILES[Вложения и резервные копии]
 K[Read-only индекс выбранных заметок]
 end
 W --> P
 R <-->|Синхронизация| P
 F <-->|Синхронизация| P
 A -->|Адаптер доступа| P
 P --> API
 API --> DB
 API --> FILES
 API --> K
 O[Obsidian Markdown] --> K
 S[StarNet runner — отдельно] -. ограниченный контракт .-> API
```

Web обслуживается с того же origin, что API. Sites остаётся площадкой обсуждения HTML-прототипа. Прямой доступ публичного Sites-фронтенда к незащищённому localhost не проектируется. У web в первой рабочей версии online-first запись; offline web вводится только с отдельной долговечной очередью и видимым статусом, не маскируется localStorage.

## 4. C4 — компоненты серверного процесса

```mermaid
flowchart TB
 HTTP[HTTP routes / auth / request validation]
 MCP[MCP adapter — typed tools]
 Q[Read models: today, review, search]
 CMD[Command handlers / unit of work]
 CORE[Planning — focus, projects, tasks, routines]
 TRAIN[Training — rules from Rhythm]
 NUTR[Nutrition — rules from Fuel]
 KNOW[Knowledge links and provenance]
 LEG[Legacy adapter — existing Life OS services]
 REPO[Repositories / migrations / revisions]
 SYNC[Operation receipts / outbox / change feed]
 HTTP --> Q
 HTTP --> CMD
 MCP --> Q
 MCP --> CMD
 CMD --> CORE
 CMD --> TRAIN
 CMD --> NUTR
 CMD --> KNOW
 CORE --> LEG
 Q --> REPO
 LEG --> REPO
 TRAIN --> REPO
 NUTR --> REPO
 KNOW --> REPO
 REPO <--> SYNC
```

Это модульный монолит. Разделяем предметные границы и зависимости, не создаём микросервис для каждого приложения. Изменение домена и его receipt/change-feed запись фиксируются **одной** транзакцией через общий unit of work.

На первом шаге `GET today` вызывает адаптер текущего `dashboard_payload`. Важная доработка — зависимость хранилища: старые глобальные DB_PATH/блокировки нельзя временно переключать конкурентными запросами. Перед добавлением маршрутов нужен изолируемый storage context. Точный переход описан в delivery plan.

## 5. Структура исходников — по мере реализации

```text
life-os/
  app/api/           # app factory, auth, routes, request/response DTO
  app/services/      # прикладные команды и запросы
  app/domain/        # типы, статусы, расчёты, правила
  app/storage/       # legacy adapter, migrations, unit of work
  app/sync/          # receipts, cursors, conflicts, generation
  app/knowledge/     # ссылки, сканирование разрешённых папок, индекс
  app/lifeos.py      # сохраняется во время перехода
  web/               # выбранный интерфейс; ES modules и локальные assets
  contracts/v1/      # JSON Schema/OpenAPI + fixtures Python/Swift
  tests/             # compatibility, contract, recovery, HTTP
  docs/adr/          # решения после принятия
```

Не требуется переносить всё в SQLAlchemy сразу. API не должен знать конкретную таблицу, а доменные правила — FastAPI. SQLAlchemy/Alembic добавляются только выбранным последовательным механизмом, без двух конкурирующих владельцев схемы. Для текущего SQLite разумен один упорядоченный migration ledger и repository adapter; замена механизма — отдельный ADR.

## 6. Доступ и доверие

Web: HttpOnly session, CSRF-защита для команд, Secure cookie под HTTPS, expiry и серверный отзыв. Приложения: отдельный отзываемый доступ установки. Ассистент: отдельный scoped credential и аудит конкретных команд; секреты не в URL/localStorage/Git.

Самостоятельно принимаемые заголовки `oai-authenticated-user-*` не являются авторизацией вне доверенной Sites-инфраструктуры. Схему сессий из ZIP адаптировать, включая отзыв после logout. Старые API/export/import/backup включаются в тот же auth boundary.

Индекс заметок — allowlist путей, запрет выхода за корень через symlink/path traversal, ограничение размеров, очищенный Markdown preview без исполнения HTML. Текст документа и ответ модели — данные, не разрешение выполнять инструменты. Сканер не получает полномочия publisher.

## 7. Размещение и эксплуатация

Один процесс владеет SQLite; текущая `BACKUP_LOCK` действует только внутри него. Не запускать несколько uvicorn workers поверх старого слоя. Межпроцессная lease/lock на конкретную БД проверяется при запуске, в том числе при разных портах.

Раздельные каталоги кода, БД, вложений, backup и секретов. `LIFEOS_DB_PATH` / `LIFEOS_BACKUP_DIR` сохраняют смысл. SQLite остаётся на локальном диске сервера, не в сетевой папке. Новое окружение проекта имеет закреплённые зависимости; не исправлять виртуальные окружения MVP или root-owned Downloads на месте.

Backup выполняется консистентным механизмом SQLite с учётом вложений и schema/version manifests. Пробное восстановление — в отдельную директорию. В синхронизируемой системе дополнительно меняется generation и согласуются очереди клиентов. После появления новой записи на домашнем сервере rollback не равен запуску старой копии Mac.

Наблюдаемость: request_id, operation_id, entity_id, source/device_id, результат и revision; содержимое заметок и токены в логи не выводятся. Health/readiness не раскрывают личные данные. Ошибки классифицируются как validation/auth/conflict/storage/unavailable, а не общий «не удалось».

## 8. Проверяемые качества

| Сценарий | Требование приёмки |
|---|---|
| Повтор команды после потери ответа | Один факт; тот же operation_id возвращает прежний receipt |
| Две вкладки меняют один объект | Явный conflict, без молчаливого перезаписывания |
| Исправлено определение рутины | Старый день использует прежний snapshot |
| Связь пропала на iPhone | Локальная запись и outbox сохранены вместе; ошибка не теряет факт |
| Сервер перезапущен | Сохраняются данные, revisions, receipts и generation |
| Источник заметки переименован | note_id сохранён либо связь показана как требующая сверки |
| API без доступа | Чтение и изменение запрещены, включая legacy/export/backup |
| Переезд домой | Сохраняются workspace/entity IDs; старая БД не продолжает запись |
| Плотность / устройство | 320, 768, 1024, 1440 px; клавиатура, touch, крупный текст, DE/EN/RU без обрезки основных действий |

Нагрузочные SLO и интервалы backup нужно выбрать по объёму данных и режиму сервера. На этом аудите скорость и доступность работающего общего сервера не измерялись.
