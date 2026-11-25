# API, обмен, знания и ассистент

Предложение контракта. Маршруты кроме старых `/api/*` ещё не реализованы; названия ниже нужно закрепить в OpenAPI и общих fixtures до использования клиентами.

## Команды и чтения

Чтения: `GET /api/v1/today?date=`, projects, occurrences/history, review, knowledge/search, changes. Команды: назначить фокус, создать задачу, назначить на день, изменить статус/расписание/факт, перенести занятие. Авторизация и workspace scoping общие для web, iOS и MCP.

Минимальная команда содержит `contract_version`, `workspace_id`, `generation`, `operation_id`, `device_id`, `entity_id`, `expected_revision` либо `based_on_operation_id`, тип и payload. Дата факта — явная calendar date плюс zone, точное время — отдельное поле. Сервер не принимает изменение чужого workspace по одному знанию UUID.

Receipt содержит operation_id, canonical result, entity revision, cursor/generation. `operation_id` повторно с другим request_hash — ошибка, не переиспользование ответа. Предложенные коды: 401/403 для доступа, 400/422 для формы/смысла, 409 для конфликта, 503 для недоступного хранилища. В UI сообщение «сохранено» появляется после подтверждения либо явно «сохранено только на устройстве».

## Обычная отметка

```mermaid
sequenceDiagram
 actor U as Пользователь
 participant W as Web / iOS
 participant API as Authenticated API
 participant S as Application service
 participant DB as SQLite
 U->>W: Выполнено
 W->>API: command(op_id, entity_id, expected_rev)
 API->>S: Проверить доступ и payload
 S->>DB: BEGIN + receipt lookup + revision check
 S->>DB: Fact + new revision + receipt + change record
 DB-->>S: COMMIT
 S-->>API: canonical result + revision + cursor
 API-->>W: confirmed
 W-->>U: Отметка сохранена
```

## Работа без связи и повтор

```mermaid
sequenceDiagram
 participant R as Rhythm
 participant L as Local JSON + outbox
 participant A as Life OS API
 participant D as Server transaction
 R->>L: Перенос + operation A одной атомарной записью
 Note over R,L: Нет связи; локальный статус pending
 R->>A: A при восстановлении связи
 A->>D: Validate + revision + update + receipt
 D-->>A: Commit
 A--xR: Ответ потерян
 R->>A: Та же A
 A->>D: Найти receipt по op_id/request_hash
 D-->>A: Прежний результат
 A-->>R: ACK, без нового занятия
 R->>L: Сохранить ACK и состояние
```

Rhythm: очередь в `RState` либо другой атомарно связанной структуре, не независимый JSON-файл, который может отстать от основной записи. Fuel: объект очереди и FoodEntry сохраняются одной транзакцией ModelContext с явным rollback. Удалять из outbox до durable ACK нельзя. Клиентский курсор сохраняется вместе с успешно применённой входящей группой.

Для двух локальных последовательных правок B основывается на A, а не на той же старой серверной revision. Ссылка должна относиться к операции того же объекта и author chain. При недоставленной зависимости B откладывается. Не вводить сложный CRDT до реального сценария: первоначально конфликт всего агрегата явный и достаточный.

## Конфликт

```mermaid
sequenceDiagram
 participant M as Mac
 participant I as iPhone
 participant A as API
 M->>A: Перенос X, expected_rev=4
 A-->>M: rev=5, X сохранён
 I->>A: Перенос Y, expected_rev=4
 A-->>I: 409, текущая rev=5 + варианты
 Note over I: Обе версии остаются доступны
 I->>A: Новая resolve-команда, expected_rev=5
 A-->>I: rev=6
```

Независимые добавления с разными UUID объединяются. Два переноса или две правки одной порции не объединяются по часам устройства. Delete сохраняет tombstone. Поздняя старая правка не воскрешает объект. Группа изменений рецепта/занятия применяется целиком или не применяется.

## Восстановление сервера

Сначала закрыть запись и сохранить current receipts/outbox evidence. Проверить восстановленную копию вне рабочей директории. Новая server generation сообщает клиентам необходимость сверки; старый cursor не принимается как актуальный. Неподтверждённые команды показываются пользователю для разрешённого replay или отмены с сохранением происхождения. Удаление старых tombstones/receipts требует политики давно отсутствующих устройств; до её принятия не делать агрессивную очистку.

## Знания

```mermaid
sequenceDiagram
 participant U as Пользователь
 participant L as Life OS
 participant K as Knowledge index
 participant V as Vault
 U->>L: Открыть материал задачи
 L->>K: note_id + разрешённый source
 K->>V: Read-only чтение выбранного файла
 V-->>K: Markdown + hash
 K-->>L: safe preview + original URI + freshness
 U->>L: Создать действие по материалу
 L->>L: Command: Task + MaterialLink
 Note over V: Текст оригинала не изменён
```

Индекс первоначально можно построить на SQLite FTS5 после проверки доступности сборки SQLite. Он восстанавливается из разрешённых источников, не является второй канонической БД заметок. Rename/missing/conflict отображаются. На iPad original URI работает только при наличии Obsidian и нужного Vault; серверный preview остаётся отдельным read-only способом доступа.

## Ассистент и StarNet

Из ZIP/Sites сохранить намерение шести операций: overview, search, create/update entry, add journal, update context. Реализовать их адаптером к общим queries/commands; имена могут быть совместимы, входные типы и ревизии должны соответствовать новой модели. Whole-state overwrite через инструменты не давать.

Context bundle: версия, дата/zone, действующий focus, проекты с next actions, расписание, факты/пробелы, источники и observed_at, ограничения доступа. Персональные предпочтения редактируемы и имеют provenance. Не импортировать всю историю разговоров как постоянную память. Инструменты возвращают источники и предупреждают о stale/offline данных.

StarNet run получает существующий task_id, один результат, список разрешённых источников, пределы инструментов и критерий завершения. Возвращает run_id, artifact refs, проверки и outcome. Предложенное действие не становится новой пользовательской задачей автоматически. Изменения задач идут через API; агентный run log хранит исполнение, а не конкурирующий план жизни.

KnowledgeForge пока используется только как источник принципов typed contracts и bounded execution. Реальный Vault, публикация черновиков и reviewer quality — отдельные gate. Состояния draft/reviewed/approved/published различаются, а неверный PASS не является публикацией.

## Контрактные примеры до первого обмена

Создать JSON fixtures для Python/Swift: один перенос, цепочка двух переносов, duplicate delivery, ответ потерян после commit, unknown version, orphan reference, запись после tombstone, устаревшая порция, atomic recipe, неполный пакет, reset generation. Для расписаний: пауза, 14-дневный цикл, DST, timezone, отдельное изменение и последующие повторения. Каждый пример содержит initial state, commands, ожидаемые receipts/final state и отсутствие нежелательных изменений.
