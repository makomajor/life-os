# Предметная модель и правила истории

Ниже — логическая to-be ER-модель, не готовый SQL и не план заменить текущую БД одним импортом. Перед миграцией каждого блока нужны схемы, fixtures и mapping существующих данных.

## Границы и владельцы

| Область | Канонический смысл / владелец правил | Реплики и представления |
|---|---|---|
| Планирование | Общая модель Life OS | Web и ассистент, связанные элементы iOS |
| Тренировки | Общий контракт с поведением активного Rhythm | Сервер, Rhythm и краткий today-view |
| Питание | Общий контракт с поведением Fuel и сохранёнными Life OS snapshots | Сервер, Fuel, today/review |
| Полные знания | Markdown в выбранном Vault | Read-only индекс/preview и ссылки Life OS |
| Выполнение агентного задания | Run/artifact с provenance | StarNet; в Life OS ссылка на результат пользовательской задачи |

Владелец правил не означает эксклюзивное право интерфейса на запись. Общую тренировку могут исправить Life OS и Rhythm через один контракт.

## ER ядра

```mermaid
erDiagram
 WORKSPACE ||--o{ ENTITY : identifies
 WORKSPACE ||--o{ AREA : organizes
 AREA ||--o{ PROJECT : groups
 PROJECT ||--o{ TASK : contains
 PROJECT ||--o{ MILESTONE : defines
 TASK ||--o{ DAY_ASSIGNMENT : schedules
 TASK ||--o| TASK_COMPLETION : completes
 WORKSPACE ||--o{ FOCUS_PERIOD : chooses
 ENTITY o|--o{ FOCUS_PERIOD : optional_target
 ROUTINE ||--o{ ROUTINE_STEP : orders
 HABIT ||--|{ HABIT_REVISION : versions
 ROUTINE_STEP }o--|| HABIT : uses
 HABIT ||--o{ HABIT_OCCURRENCE : plans
 HABIT_REVISION ||--o{ HABIT_OCCURRENCE : snapshots
 HABIT_OCCURRENCE ||--o| COMPLETION_FACT : records
 COMPLETION_FACT ||--o{ FACT_REVISION : corrects
 KNOWLEDGE_SOURCE ||--o{ NOTE_REFERENCE : indexes
 ENTITY ||--o{ MATERIAL_LINK : links
 NOTE_REFERENCE ||--o{ MATERIAL_LINK : referenced_by
 WORKSPACE ||--o{ INBOX_ENTRY : captures
 WORKSPACE ||--o{ WEEKLY_REVIEW : reviews
 ENTITY ||--o{ CHANGE_RECORD : revises
 DEVICE ||--o{ OPERATION_RECEIPT : authors
```

`ENTITY` — только реестр идентичности/типа/space/revision/deletion, а не новая универсальная таблица всех полезных данных. В новых доменных таблицах ID может быть FK к реестру; точный физический вариант утвердить в миграции. Legacy `items` не переименовываются в этот реестр автоматически.

## Ключевые сущности

| Сущность | Основные поля / инварианты |
|---|---|
| Workspace | UUID, locale, timezone, generation; одно личное пространство сначала |
| Area | UUID, title, order, archived_at; пользовательский справочник, не enum текущих увлечений |
| Goal / Project | UUID, outcome, status, order, optional area/goal links; цель и проект могут быть связаны, но не тождественны |
| FocusPeriod | UUID, starts_on, ends_on, optional target_entity_id, title snapshot; максимум один действующий фокус пространства на дату; цель может быть свободно сформулирована |
| Task | UUID, title, optional project, lifecycle, next-action order; назначение даты отдельно от выполнения |
| DayAssignment | assignment_id, entity_id, planned_date, period/time optional, order; ссылка на тот же объект, не второй факт |
| TaskCompletion | task_id unique, happened_on/at, result, revision; перенос и исправление сохраняют историю |
| Routine / Step | Настраиваемая цепочка и её порядок; step ссылается на habit; циклы зависимостей запрещены |
| HabitRevision | habit_id, effective_from/to, cue, minimum, preparation, schedule, timezone policy; интервал без перекрытий |
| HabitOccurrence | UUID, habit_id, original_planned_date, actual_planned_date, snapshot/revision; перенос не создаёт новый occurrence |
| CompletionFact | occurrence_id unique, done/skipped, optional execution_mode/result/reason, happened_on; отсутствие строки не приравнивается к пропуску |
| FactRevision | кто/когда/основание/предыдущая ревизия; исправление и отмена проверяемы |
| InboxEntry | UUID, captured_at, content, disposition, optional created_entity_id; конвертация и её отмена — явные команды |
| WeeklyReview | период, timezone, observations, selected_change, source refs; предложение изменения не меняет расписание |
| NoteReference | source_id + note_id, path mapping, hash, observed_at, missing flag; полный текст остаётся в Vault |
| OperationReceipt | space, generation, operation_id unique, request_hash, result, revision/change_cursor; та же команда не применяется дважды |

Варианты UUIDv5 для детерминированных ещё не материализованных occurrences допускаются только после фиксации правил namespace/original date. Нельзя строить идентичность из текущего названия, времени устройства или новой даты переноса. Импортированные локальные IDs получают явный mapping.

## Жизненные циклы

```mermaid
stateDiagram-v2
 [*] --> active
 active --> waiting: ждать внешнего условия
 active --> later: сознательно отложить
 waiting --> active
 later --> active
 active --> complete: результат достигнут
 complete --> active: явно возобновить
 active --> archived: убрать из активного обзора
 waiting --> archived
 later --> archived
 complete --> archived
 archived --> active: восстановить с историей
```

Это проект. У задачи другие состояния, а у рутины отдельные интервалы паузы. Архив — не успешное завершение; «Позже» — не удаление. При восстановлении рутины дни паузы не превращаются в пропуски.

```mermaid
stateDiagram-v2
 [*] --> planned
 planned --> done: явный факт
 planned --> skipped: явный пропуск
 done --> planned: отменить отметку
 skipped --> planned: отменить отметку
 done --> skipped: исправить с новой ревизией
 skipped --> done: исправить с новой ревизией
```

«Вернуться позже» меняет навигацию/плановую позицию, но не создаёт skipped. Not planned вычисляется из применимого расписания/паузы, missing означает недостаток фактов. Частичное выполнение и минимальный режим не смешивать: это полнота результата и способ исполнения соответственно.

## История: определение, план и факт

GET «Сегодня» читает данные/вычисляемое представление и не создаёт доменные записи. Если требуется материализация плана, это отдельная идемпотентная команда, явная в коде и аудите. При первой записи факта occurrence фиксирует применимое определение. Для прошлого без снимка/достоверной версии нельзя задним числом домыслить план по нынешним условиям.

Правка привычки предлагает область: одно запланированное повторение или последующие. Старые snapshots сохраняются. Пауза имеет start/end и влияет только на план, не стирает факты. Возобновление не создаёт долг за паузу.

Training: Program → TemplateVersion → ScheduleRule/Cycle → Session(snapshot) → Sets/PhaseResults. Session сохраняет ID при цепочке переносов. Записанное подтверждение подхода имеет собственный ID. Nutrition: Food/RecipeRevision → MealPlan отдельно → FoodEntry(snapshot) → TargetPeriod. Запланированная порция не входит в фактические калории; правка продукта не меняет прежний дневник.

## Соответствия источникам

| Источник | Преобразование | Нельзя предполагать |
|---|---|---|
| Life OS `items.id`, `logs.id` | `(source_instance,table,local_id) → shared UUID`; metadata истории адаптируется по смыслу | `goal` уже является полноценным Project; generic food уже содержит ингредиенты |
| ZIP/Sites Item.id | Сохранить оригинальный ID как external_id с origin; перенести title/notes осмысленно | seed project — обязательство пользователя; progress=40 — доказательство результата |
| ZIP/Sites checks | Сначала описать ключи и даты, затем preview преобразования | bool содержит расписание, причины и точное время факта |
| HTML localStorage v1 | Выбранный пользователем экспорт → validation → preview → transaction import | demo/personal можно объединить; массив days корректен просто потому, что экспорт создал UI |
| Rhythm | UUID справочников сохранить; производные block IDs сопоставить occurrence registry | одинаковые новые даты означают одну тренировку |
| Fuel Food/FoodEntry/Recipe | Сохранить UUID и nutrition snapshots | `DailyGoal.key='daily'` — ID исторического периода; недостающие ориентиры прошлого известны |
| Obsidian | source_id + note_id с таблицей путей и hash; rename сохраняет ID | имя файла постоянно; похожие заголовки — дубли |

Для note_id сначала использовать существующий стабильный frontmatter ID, если он есть. Иначе read-only sidecar mapping с ambiguity при rename/copy; массово дописывать YAML в Vault этот аудит не предлагает. Изменение правил хранения ID в оригиналах — отдельное согласованное действие.

## Валидация

JSON Schema/OpenAPI плюс доменные проверки: настоящие даты, конечные числа, единицы, уникальность ID, все ссылки в рамках workspace, допустимые переходы, отсутствие циклов и перекрытий периодов, максимальные размеры. Вход проверяется до замены данных; несовместимая версия отклоняется без частичного применения. Domain validation дополняет типы Pydantic, а не заменяется ими.
