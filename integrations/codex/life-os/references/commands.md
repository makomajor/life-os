# Контракт локального Life OS

Источник — app/server_commands.py и server_storage.py действующего приложения; срез 2026-11-21. Доступные поля и типы дополнительно проверяются сервером, неизвестные поля отклоняются.

`lifeos_read_state` использует дату ISO `YYYY-MM-DD` (по умолчанию сегодня Europe/Berlin), необязательные `section` и `query`. В выдаче есть `space`, `generation`, `revision`; чтение не создаёт записи. Полный набор данных запрашивай лишь когда он нужен.

`lifeos_apply_commands` принимает envelope:

```json
{
  "operation_id": "UUID-намерения",
  "space": "из свежего чтения",
  "generation": "из свежего чтения",
  "expected_revision": 1,
  "date": "2026-11-21",
  "commands": [{"kind":"inbox.upsert","data":{"id":"UUID-записи","title":"Текст пользователя","state":"new","project":null}}]
}
```

| kind | data и смысл |
| --- | --- |
| project.upsert | id, title, outcome, status=active/waiting/later/complete/archived. При правке сохранять не затронутые поля. |
| task.upsert | id, project (ID), title, scheduled (ISO date или null), done (boolean). Не переносит задачу между проектами. |
| inbox.upsert | id, title, state=new/idea/task, project (ID или null). |
| habit.upsert | id, title, phase (напр. Morgen/Tag/Abend либо пользовательское), cue, minimum, duration, days (0=пн…6=вс без дублей), archived. |
| habit.order | ids в желаемом порядке; не менять без просьбы пользователя. |
| occurrence.mark | id рутины, date, status=pending/done/skipped, note. Только существующий запланированный шаг; будущие факты запрещены. |
| review.save | date, whatworked, whatblocked, change — текст обзора пользователя. |
| focus.set | id проекта или null. |
| task.remove | Только отмена превращения входящего в задачу; общего удаления задач API не поддерживает. |

«Входящее → задача»: в одном envelope сначала task.upsert с id=`from-`+id входящего и существующим project, затем inbox.upsert со state=task и тем же project. При отмене — task.remove с этим производным id, затем inbox.upsert state=new, project=null.

Создание проекта с первой задачей тоже атомарно: сначала project.upsert, затем task.upsert. Новая задача по умолчанию done=false; scheduled=null, если срок не указан. Редактирование upsert заменяет перечисленные поля: сначала прочитай все текущие значения. При отметке задачи сохрани её title/project/scheduled.

`lifeos_backup({})` создаёт штатную локальную SQLite-копию по прямому поручению; не выгружает базу в облако и не сбрасывает данные.

Это контракт Workspace: отдельные функции прежнего /legacy (книги, питание и т.п.), автоматическое напоминание, iOS-синхронизация и произвольные операции с файлами не добавляются этим мостом. Сервер сам проверяет права, CSRF, ревизию, идемпотентность и резервирование.
