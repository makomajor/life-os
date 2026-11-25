"use strict";
(() => {
  const root = document.getElementById("app");
  const preferences = {
    getItem(key) {
      try {
        return localStorage.getItem(key);
      } catch {
        return null;
      }
    },
    setItem(key, value) {
      try {
        localStorage.setItem(key, value);
      } catch {}
    },
  };
  const D = {
    habittracker: ["Habit Tracker", "Habit tracker", "Трекер привычек"],
    habit: ["Ritual", "Habit", "Привычка"],
    arcanainfo: ["Deine Gewohnheiten, dein Rhythmus. Gespeichert in Life OS.", "Your habits, your rhythm. Saved in Life OS.", "Твои привычки и твой ритм. Сохранено в Life OS."],
    habitschedule: ["Rituale & Wiederholungen", "Habits & schedules", "Привычки и расписание"],
    habitmeaning: ["✓ Erledigt · ↷ Übersprungen · · Ohne Markierung", "✓ Done · ↷ Skipped · · Unmarked", "✓ Выполнено · ↷ Пропущено · · Без отметки"],
    today: ["Heute", "Today", "Сегодня"],
    projects: ["Projekte", "Projects", "Проекты"],
    rhythm: ["Arcana", "Arcana", "Аркана"],
    inbox: ["Eingang", "Inbox", "Входящие"],
    review: ["Rückblick", "Review", "Обзор"],
    assistant: ["ALPHA", "ALPHA", "ALPHA"],
    demo: [
      "Beispielraum · keine persönlichen Daten",
      "Example space · no personal data",
      "Пример · демонстрационные данные",
    ],
    personal: [
      "Auf diesem Mac gespeichert",
      "Saved on this Mac",
      "Сохранено на этом Mac",
    ],
    myspace: ["Mein Raum", "My space", "Моё пространство"],
    example: ["Beispiel ansehen", "View example", "Посмотреть пример"],
    title: [
      "Der Tag beginnt im Kleinen",
      "The day starts small",
      "День начинается с малого",
    ],
    focus: ["Hauptfokus", "Main focus", "Главный фокус"],
    choose: ["Fokus wählen", "Choose focus", "Выбрать фокус"],
    none: ["Zurzeit ohne Fokus", "No focus for now", "Пока без фокуса"],
    next: ["Nächster Schritt", "Next step", "Следующий шаг"],
    done: ["Erledigt", "Done", "Выполнено"],
    skip: ["Überspringen", "Skip", "Пропустить"],
    later: ["Später", "Later", "Позже"],
    undo: ["Rückgängig", "Undo", "Отменить"],
    whole: ["Der ganze Tag", "The whole day", "Весь день"],
    order: ["Der Reihe nach", "In order", "По порядку"],
    open: ["Ohne Eintrag", "Unmarked", "Без отметки"],
    skipped: ["Übersprungen", "Skipped", "Пропущено"],
    finished: [
      "Alle Schritte sind markiert",
      "All steps are marked",
      "Все шаги отмечены",
    ],
    emptyday: [
      "Für diesen Tag gibt es noch keinen Plan.",
      "No plan recorded for this day.",
      "На этот день ещё нет плана.",
    ],
    addhabit: ["Ritual hinzufügen", "Add ritual", "Добавить ритуал"],
    active: ["In Arbeit", "In progress", "В работе"],
    waiting: ["Wartet", "Waiting", "Ждёт"],
    archived: ["Archiv", "Archive", "Архив"],
    newproject: ["Neues Projekt", "New project", "Новый проект"],
    name: ["Name", "Name", "Название"],
    outcome: ["Gewünschtes Ergebnis", "Desired outcome", "Желаемый результат"],
    save: ["Speichern", "Save", "Сохранить"],
    cancel: ["Abbrechen", "Cancel", "Отмена"],
    add: ["Hinzufügen", "Add", "Добавить"],
    task: [
      "Konkreter nächster Schritt",
      "Concrete next step",
      "Конкретный следующий шаг",
    ],
    fortoday: ["Für heute", "For today", "На сегодня"],
    scheduled: ["Heute eingeplant", "Planned for today", "В плане на сегодня"],
    result: ["Ergebnis", "Outcome", "Результат"],
    newhabit: ["Neues Ritual", "New ritual", "Новый ритуал"],
    phase: ["Abschnitt des Tages", "Part of the day", "Часть дня"],
    cue: ["Wann anfangen?", "When to start?", "После чего начать?"],
    minimum: [
      "Minimum / Vorbereitung",
      "Minimum / preparation",
      "Минимум / подготовка",
    ],
    duration: [
      "Dauer (optional)",
      "Duration (optional)",
      "Длительность (необязательно)",
    ],
    days: ["Wiederholungstage", "Repeat on", "Дни повторения"],
    future: [
      "Änderungen gelten für neue Tagespläne; bestehende Einträge bleiben erhalten.",
      "Changes apply to new day plans; existing entries are preserved.",
      "Изменения действуют для новых планов дня; существующие записи сохраняются.",
    ],
    edit: ["Bearbeiten", "Edit", "Изменить"],
    archive: ["Archivieren", "Archive", "В архив"],
    restore: ["Wiederherstellen", "Restore", "Восстановить"],
    capture: [
      "Gedanke, Idee oder Material …",
      "A thought, idea or reference …",
      "Мысль, идея или материал…",
    ],
    convert: ["Als Aufgabe", "Make a task", "В действие"],
    idea: ["Als Idee behalten", "Keep as idea", "Оставить идеей"],
    ideas: ["Ideen für später", "Ideas for later", "Идеи на будущее"],
    return: ["Zurück in den Eingang", "Return to inbox", "Вернуть во входящие"],
    reason: [
      "Notiz zum Überspringen (optional)",
      "Note about skipping (optional)",
      "Причина пропуска (необязательно)",
    ],
    note: ["Notiz", "Note", "Заметка"],
    planneddate: [
      "Geplant für (optional)",
      "Planned date (optional)",
      "Дата в плане (необязательно)",
    ],
    week: ["Die letzten sieben Tage", "Last seven days", "Последние семь дней"],
    whatworked: ["Was hat funktioniert?", "What worked?", "Что получилось?"],
    whatblocked: ["Was war schwierig?", "What was difficult?", "Что мешало?"],
    change: [
      "Eine Änderung für die nächste Woche",
      "One change for next week",
      "Одно изменение на следующую неделю",
    ],
    saved: ["Gespeichert", "Saved", "Сохранено"],
    empty: [
      "Hier ist noch nichts. Lege den ersten Eintrag an.",
      "Nothing here yet. Create your first entry.",
      "Здесь пока пусто. Добавь первую запись.",
    ],
    settings: ["Einstellungen", "Settings", "Настройки"],
    local: [
      "Life OS · SQLite auf diesem Mac · Rhythm/Fuel noch nicht verbunden",
      "Life OS · SQLite on this Mac · Rhythm/Fuel not connected yet",
      "Life OS · SQLite на этом Mac · Rhythm/Fuel ещё не подключены",
    ],
    aboutai: [
      "Der Live-Assistent ist noch nicht verbunden. Hier kannst du den aktuellen Kontext lesen und für ein Gespräch kopieren.",
      "The live assistant is not connected yet. Read and copy the current context for a conversation.",
      "Живой ассистент пока не подключён. Здесь можно посмотреть текущий контекст и скопировать его для разговора.",
    ],
    copy: ["Kontext kopieren", "Copy context", "Скопировать контекст"],
    copied: ["Kopiert", "Copied", "Скопировано"],
    export: ["JSON exportieren", "Export JSON", "Экспорт JSON"],
    download: ["Kontext herunterladen", "Download context", "Скачать контекст"],
    storageerror: [
      "Speichern nicht möglich. Bitte exportiere deine Daten.",
      "Unable to save. Please export your data.",
      "Не удалось сохранить. Экспортируй данные.",
    ],
    newtoday: [
      "Erstellen und heute einplanen",
      "Create and include today",
      "Создать и добавить сегодня",
    ],
    history: [
      "Keine Einträge sind kein Nachweis für einen ausgelassenen Schritt.",
      "Missing records do not mean a step was skipped.",
      "Отсутствие отметки не означает пропуск.",
    ],
    density: ["Ansicht", "Layout", "Вид"],
    comfortable: ["Ruhig", "Comfortable", "Спокойный"],
    compact: ["Kompakt", "Compact", "Компактный"],
    board: ["Board", "Board", "Доска"],
    list: ["Liste", "List", "Список"],
    normal: ["System", "System", "Системная"],
    dark: ["Dunkel", "Dark", "Тёмная"],
    light: ["Hell", "Light", "Светлая"],
    archivesteps: ["Archivierte Rituale", "Archived rituals", "Архив ритуалов"],
    todaytasks: ["Einzelne Aufgaben", "Other tasks", "Отдельные задачи"],
    count: ["erledigt", "done", "выполнено"],
    pending: ["offen", "unmarked", "без отметки"],
    addprojectfirst: [
      "Lege zuerst ein Projekt an.",
      "Create a project first.",
      "Сначала создай проект.",
    ],
    noplan: ["Nicht eingeplant", "Not planned", "Не планировалось"],
  };
  D["later"] = ["Später", "Later", "Позже"];
  D["complete"] = ["Abgeschlossen", "Completed", "Завершён"];
  D["legacy"] = [
    "Bücher, Ernährung, Training & Sicherungen",
    "Books, nutrition, training & backups",
    "Книги, питание, тренировки и резервные копии",
  ];
  D["backup"] = ["SQLite-Sicherung", "SQLite backup", "Резервная копия SQLite"];
  D["logout"] = ["Abmelden", "Sign out", "Выйти"];
  D["pendingwrite"] = [
    "Eine Änderung wartet auf Bestätigung",
    "A change is awaiting confirmation",
    "Изменение ожидает подтверждения",
  ];
  D["retry"] = ["Erneut senden", "Retry", "Повторить отправку"];
  D["exportdraft"] = [
    "Entwurf exportieren",
    "Export draft",
    "Экспорт черновика",
  ];
  D["discard"] = [
    "Verwerfen und neu laden",
    "Discard and reload",
    "Отменить черновик и обновить",
  ];
  D["discardconfirm"] = [
    "Ungespeicherte Änderung verwerfen? Bei bereits erfolgter Speicherung bleibt der Serverstand erhalten.",
    "Discard the unconfirmed change? Already saved server changes remain.",
    "Отменить неподтверждённый черновик? Уже сохранённые изменения на сервере останутся.",
  ];
  D["login"] = ["Anmelden", "Sign in", "Войти"];
  D["setup"] = ["Life OS einrichten", "Set up Life OS", "Настроить Life OS"];
  D["password"] = [
    "Passwort (mindestens 10 Zeichen)",
    "Password (at least 10 characters)",
    "Пароль (не менее 10 символов)",
  ];
  D["repeat"] = ["Passwort wiederholen", "Repeat password", "Повтори пароль"];
  D["mismatch"] = [
    "Passwörter stimmen nicht überein",
    "Passwords do not match",
    "Пароли не совпадают",
  ];
  D["authinfo"] = [
    "Deine Daten bleiben auf diesem Mac. Beim ersten Start wählst du dein eigenes Passwort.",
    "Your data stays on this Mac. Choose your own password on first use.",
    "Данные остаются на этом Mac. При первом запуске задай свой пароль.",
  ];
  D["resetmark"] = ["Markierung entfernen", "Clear mark", "Снять отметку"];
  let lang = preferences.getItem("los-lang") || "de",
    mode = "personal",
    page = ({alpha: "assistant", projects: "projects", arcana: "rhythm", rhythm: "rhythm"})[new URLSearchParams(location.search).get("view")] || "today",
    layout = "comfortable",
    board = true,
    selectedProject = null,
    selectedHabit = null,
    undo = null;
  const t = (k) => (D[k] || [k, k, k])[{ de: 0, en: 1, ru: 2 }[lang] ?? 0];
  const today = () =>
    new Intl.DateTimeFormat("sv-SE", {
      timeZone: "Europe/Berlin",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }).format(new Date());
  let date = today();
  const uid = () => crypto.randomUUID();
  function blank() {
    return {
      version: 1,
      focus: null,
      projects: [],
      habits: [],
      inbox: [],
      days: {},
      reviews: {},
    };
  }
  let state = blank(),
    csrf = "",
    busy = false,
    loggedIn = false;
  const selections = {};
  let pending = null;
  let requestNumber = 0;
  function queueKey() {
    return "lifeos-pending-command";
  }
  function readQueue() {
    try {
      return JSON.parse(localStorage.getItem(queueKey()) || "null");
    } catch {
      return null;
    }
  }
  function storeQueue(value) {
    try {
      if (value) localStorage.setItem(queueKey(), JSON.stringify(value));
      else localStorage.removeItem(queueKey());
    } catch {
      notify(
        "Entwurf konnte nicht im Browser gesichert werden / Не удалось сохранить черновик",
        true,
      );
    }
  }
  async function api(url, options = {}) {
    const headers = new Headers(options.headers || {});
    headers.set("X-LifeOS-Language", lang);
    if (options.method && options.method !== "GET") {
      headers.set("Content-Type", "application/json");
      headers.set("X-LifeOS-CSRF", csrf);
    }
    const r = await fetch(url, { ...options, headers });
    if (r.status === 401) {
      loggedIn = false;
      throw new Error("Bitte erneut anmelden / Войдите снова");
    }
    const data = await r.json();
    if (!r.ok) {
      const error = new Error(data.error || "HTTP " + r.status);
      error.status = r.status;
      throw error;
    }
    return data;
  }
  async function loadState() {
    const request = ++requestNumber;
    const selected = date;
    const next = await api(
      "/api/v1/state?date=" + encodeURIComponent(selected),
    );
    if (request !== requestNumber || date !== selected) return;
    state = next;
    for (const [d, id] of Object.entries(selections))
      if (state.days[d]) state.days[d].selected = id;
    render();
  }
  async function sendPending() {
    if (!pending || busy) return;
    busy = true;
    render();
    try {
      const result = await api("/api/v1/commands", {
        method: "POST",
        body: JSON.stringify(pending),
      });
      pending = null;
      storeQueue(null);
      state = result.state;
      if (!state.days[date]) {
        busy = false;
        await loadState();
        notify(t("saved"));
        return;
      }
      for (const [d, id] of Object.entries(selections))
        if (state.days[d]) state.days[d].selected = id;
      busy = false;
      render();
      notify(t("saved"));
    } catch (error) {
      busy = false;
      render();
      notify(error.message, true);
    }
  }
  function weekday(d) {
    return (new Date(d + "T12:00:00Z").getUTCDay() + 6) % 7;
  }
  function ensureDay() {
    return state.days[date];
  }
  function el(tag, cls, text) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined) n.textContent = text;
    return n;
  }
  function btn(text, fn, cls = "") {
    const b = el("button", cls, text);
    b.type = "button";
    b.onclick = fn;
    return b;
  }
  function row(...nodes) {
    const n = el("div", "row");
    n.append(...nodes);
    return n;
  }
  function field(label, value = "", type = "text") {
    const l = el("label", "field");
    const i = el(type === "textarea" ? "textarea" : "input");
    if (type !== "textarea") i.type = type;
    i.value = value;
    i.maxLength = type === "textarea" ? 1200 : 180;
    l.append(el("span", "", label), i);
    return { label: l, input: i };
  }
  function select(options, value, onchange) {
    const s = el("select");
    options.forEach(([v, label]) => {
      const o = el("option", "", label);
      o.value = v;
      s.append(o);
    });
    s.value = value;
    s.onchange = () => onchange(s.value);
    return s;
  }
  function notify(text, error = false) {
    const n = document.getElementById("notice-status");
    if (n) {
      n.textContent = text;
      n.className = "status" + (error ? " error" : "");
    }
  }
  function commit(fn) {
    if (busy || pending) {
      notify(
        "Bitte zuerst die ausstehende Änderung klären / Сначала обработайте ожидающее изменение",
        true,
      );
      return;
    }
    const before = structuredClone(state);
    fn();
    for (const [d, value] of Object.entries(state.days))
      selections[d] = value.selected;
    const commands = LifeOSClient.diff(before, state);
    if (!commands.length) {
      render();
      return;
    }
    state = before;
    pending = {
      operation_id: uid(),
      space: before.space,
      generation: before.generation,
      expected_revision: before.revision,
      date,
      commands,
    };
    storeQueue(pending);
    sendPending();
  }
  function dialog(title, build) {
    const d = el("dialog", "modal");
    d.append(el("h2", "", title));
    const close = btn(t("cancel"), () => d.close(), "ghost");
    build(d);
    d.append(close);
    d.addEventListener("close", () => d.remove());
    document.body.append(d);
    d.showModal();
  }
  function download(name, data, type) {
    const url = URL.createObjectURL(new Blob([data], { type }));
    const a = el("a");
    a.href = url;
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  function focus() {
    return (
      state.projects.find(
        (p) =>
          p.id === state.focus && !["archived", "complete"].includes(p.status),
      ) || (!state.focusOverride ? state.legacyFocus : null)
    );
  }
  function tasksFor(d) {
    return state.projects
      .filter((p) => !["complete", "archived"].includes(p.status))
      .flatMap((p) =>
        p.tasks
          .filter(
            (x) =>
              x.scheduled === d ||
              (d === today() && x.scheduled && x.scheduled < d && !x.done),
          )
          .map((x) => ({ p, x })),
      );
  }
  function taskRow(p, x) {
    const l = el("div", "task" + (x.done ? " done" : ""));
    const lab = el("label", "grow row");
    const check = el("input");
    check.type = "checkbox";
    check.checked = x.done;
    check.onchange = () =>
      commit(() => {
        x.done = check.checked;
        x.doneAt = x.done ? date : null;
      });
    lab.append(check, el("span", "title", x.title));
    if (x.scheduled && x.scheduled !== date)
      lab.append(el("small", "muted", x.scheduled));
    l.append(lab);
    const b = btn(
      x.scheduled === date ? "✓ " + t("scheduled") : t("fortoday"),
      () =>
        commit(() => {
          x.scheduled = x.scheduled === date ? null : date;
        }),
      "ghost",
    );
    l.append(
      b,
      btn(t("edit"), () => taskForm(x), "ghost"),
    );
    return l;
  }
  function taskForm(x) {
    dialog(t("edit"), (d) => {
      const form = el("form"),
        title = field(t("name"), x.title),
        scheduled = field(t("planneddate"), x.scheduled || "", "date");
      title.input.required = true;
      form.append(
        title.label,
        scheduled.label,
        el("button", "primary", t("save")),
      );
      form.onsubmit = (e) => {
        e.preventDefault();
        if (!title.input.value.trim()) return;
        commit(() => {
          x.title = title.input.value.trim();
          x.scheduled = scheduled.input.value || null;
        });
        d.close();
      };
      d.append(form);
    });
  }
  function projectForm(p) {
    dialog(t(p ? "edit" : "newproject"), (d) => {
      const form = el("form");
      const title = field(t("name"), p?.title),
        outcome = field(t("outcome"), p?.outcome);
      title.input.required = true;
      form.append(title.label, outcome.label);
      const save = el("button", "primary", t("save"));
      form.append(save);
      form.onsubmit = (e) => {
        e.preventDefault();
        if (!title.input.value.trim()) return;
        commit(() => {
          if (p) {
            p.title = title.input.value.trim();
            p.outcome = outcome.input.value.trim();
          } else {
            const n = {
              id: uid(),
              title: title.input.value.trim(),
              outcome: outcome.input.value.trim(),
              status: "active",
              tasks: [],
            };
            state.projects.push(n);
            selectedProject = n.id;
          }
        });
        d.close();
      };
      d.append(form);
    });
  }
  function chooseFocus() {
    dialog(t("choose"), (d) => {
      d.append(
        btn(t("none"), () => {
          commit(() => {
            state.focus = null;
            state.focusOverride = true;
          });
          d.close();
        }),
      );
      state.projects
        .filter((p) => !["archived", "complete"].includes(p.status))
        .forEach((p) =>
          d.append(
            el("div", "divider"),
            btn(p.title, () => {
              commit(() => (state.focus = p.id));
              d.close();
            }),
          ),
        );
      d.append(
        btn(
          "+ " + t("newproject"),
          () => {
            d.close();
            projectForm();
          },
          "ghost",
        ),
      );
    });
  }
  function selectedEntry(day) {
    return (
      day?.entries.find((x) => x.id === day.selected) ||
      day?.entries.find((x) => x.status === "pending")
    );
  }
  function mark(status, note = "") {
    const day = ensureDay(),
      e = selectedEntry(day);
    if (!e) return;
    undo = { date, id: e.id, status: e.status, note: e.note };
    commit(() => {
      e.status = status;
      e.note = note;
      day.selected =
        day.entries.find((x) => x.status === "pending")?.id || null;
    });
  }
  function home(main) {
    const day = ensureDay(),
      f = focus();
    const box = el("section", "focus");
    box.append(el("div", "between"));
    box.firstChild.append(
      el("p", "eyebrow", t("focus")),
      btn(t("edit"), chooseFocus, "ghost"),
    );
    box.append(el("h2", "", f?.title || t("none")));
    if (f) {
      box.append(el("p", "muted", f.outcome));
      const list = tasksFor(date).filter((v) => v.p.id === f.id);
      list.forEach(({ p, x }) => box.append(taskRow(p, x)));
      if (!list.length && !f.id.startsWith("legacy-goal-"))
        box.append(
          btn(
            "+ " + t("next"),
            () => {
              page = "projects";
              selectedProject = f.id;
              render();
            },
            "ghost",
          ),
        );
    } else box.append(btn(t("choose"), chooseFocus, "ghost"));
    main.append(box);
    const grid = el("div", "homegrid"),
      left = el("section"),
      right = el("aside");
    const done = day?.entries.filter((x) => x.status === "done").length || 0;
    const heading = el("div", "between");
    heading.append(
      el("h2", "", t("rhythm")),
      el(
        "span",
        "small muted",
        done + " " + t("count") + " · " + (day?.entries.length || 0),
      ),
    );
    left.append(heading);
    const e = selectedEntry(day);
    if (!day || !day.entries.length) {
      left.append(
        el("p", "empty", t("emptyday")),
        btn("+ " + t("addhabit"), () => habitForm()),
      );
    } else {
      const deck = el("div", "deck");
      const pending = day.entries.filter(
        (x) => x.status === "pending" && x.id !== e?.id,
      );
      if (pending.length > 1)
        deck.append(el("div", "under far", pending[1].title));
      if (pending.length) deck.append(el("div", "under", pending[0].title));
      const card = el("article", "ritual");
      card.append(
        el("p", "small muted", e?.phase || t("rhythm")),
        el("h2", "", e?.title || t("finished")),
        el("p", "muted", e ? e.cue + " · " + e.minimum : t("history")),
      );
      if (e)
        card.append(
          el(
            "span",
            "pill",
            e.status === "pending"
              ? e.duration || t("next")
              : t(e.status === "done" ? "done" : "skipped"),
          ),
        );
      card.append(el("div", "swipehint"));
      card.lastChild.append(
        el("span", "", "← " + t("skip")),
        el("span", "", t("done") + " →"),
      );
      deck.append(card);
      left.append(deck);
      let drag = null;
      card.onpointerdown = (v) => {
        if (!e || v.button !== 0) return;
        drag = { x: v.clientX, y: v.clientY };
        card.setPointerCapture(v.pointerId);
      };
      card.onpointermove = (v) => {
        if (!drag) return;
        const dx = v.clientX - drag.x,
          dy = v.clientY - drag.y;
        if (Math.abs(dy) > 30 && Math.abs(dy) > Math.abs(dx)) {
          drag = null;
          card.style.transform = "";
          return;
        }
        card.style.transform =
          "translateX(" +
          Math.max(-40, Math.min(40, dx * 0.4)) +
          "px) rotate(" +
          dx / 90 +
          "deg)";
      };
      card.onpointerup = (v) => {
        if (!drag) return;
        const dx = v.clientX - drag.x,
          dy = v.clientY - drag.y;
        drag = null;
        card.style.transform = "";
        if (Math.abs(dx) > 75 && Math.abs(dx) > Math.abs(dy) * 1.5)
          mark(dx > 0 ? "done" : "skipped");
      };
      card.onpointercancel = () => {
        drag = null;
        card.style.transform = "";
      };
      const actions = el("div", "actions");
      const skip = btn("← " + t("skip"), () =>
          dialog(t("skip"), (d) => {
            const note = field(t("reason"));
            d.append(
              note.label,
              btn(
                t("skip"),
                () => {
                  mark("skipped", note.input.value.trim());
                  d.close();
                },
                "primary",
              ),
            );
          }),
        ),
        complete = btn(t("done") + " ✓", () => mark("done"), "primary");
      skip.disabled = complete.disabled = !e;
      actions.append(skip, complete);
      left.append(actions);
      const later = btn(
        t("later"),
        () => {
          const i = day.entries.findIndex((v) => v.id === e?.id);
          const rotated = [
            ...day.entries.slice(i + 1),
            ...day.entries.slice(0, i),
          ];
          commit(
            () =>
              (day.selected =
                rotated.find((v) => v.status === "pending")?.id || e?.id),
          );
        },
        "ghost",
      );
      later.disabled = pending.length === 0;
      const undoBtn = btn(
        t("undo"),
        () => {
          if (!undo) return;
          commit(() => {
            const old = state.days[undo.date]?.entries.find(
              (x) => x.id === undo.id,
            );
            if (old) {
              old.status = undo.status;
              old.note = undo.note;
              state.days[undo.date].selected = old.id;
            }
            undo = null;
          });
        },
        "ghost",
      );
      undoBtn.disabled = !undo;
      const secondary = el("div", "between");
      secondary.append(later, undoBtn);
      if (e && e.status !== "pending")
        secondary.append(btn(t("resetmark"), () => mark("pending"), "ghost"));
      left.append(secondary);
    }
    right.append(el("div", "between"));
    right.firstChild.append(
      el("h2", "", t("whole")),
      el("span", "muted small", t("order")),
    );
    const phases = [...new Set(day?.entries.map((x) => x.phase) || [])];
    phases.forEach((phase) => {
      const entries = day.entries.filter((x) => x.phase === phase),
        g = el("div", "daygroup" + (e?.phase === phase ? " active" : ""));
      const title = el("div", "phasetitle");
      title.append(
        el("span", "dot"),
        el("span", "", phase),
        el(
          "span",
          "count",
          entries.filter((x) => x.status === "done").length +
            "/" +
            entries.length,
        ),
      );
      g.append(title);
      entries.forEach((x) => {
        const b = btn("", () => commit(() => (day.selected = x.id)), "dayitem");
        if (x.id === e?.id) b.setAttribute("aria-current", "step");
        b.append(
          el("span", "", x.title),
          el(
            "span",
            "",
            x.status === "done" ? "✓" : x.status === "skipped" ? "−" : "○",
          ),
        );
        b.setAttribute(
          "aria-label",
          x.title +
            " · " +
            t(
              x.status === "done"
                ? "done"
                : x.status === "skipped"
                  ? "skipped"
                  : "open",
            ),
        );
        g.append(b);
      });
      right.append(g);
    });
    const tasks = el("section", "divider");
    tasks.append(el("h2", "", t("todaytasks")));
    tasksFor(date)
      .filter((v) => v.p.id !== f?.id)
      .forEach(({ p, x }) => tasks.append(taskRow(p, x)));
    right.append(tasks);
    grid.append(left, right);
    main.append(grid);
  }
  function projects(main) {
    const controls = el("div", "between");
    controls.append(
      btn("+ " + t("newproject"), () => projectForm(), "primary"),
      row(
        btn(
          t("board"),
          () => {
            board = true;
            render();
          },
          board ? "selected" : "",
        ),
        btn(
          t("list"),
          () => {
            board = false;
            render();
          },
          board ? "" : "selected",
        ),
      ),
    );
    main.append(controls);
    const columns = el("div", board ? "board divider" : "stack divider");
    ["active", "waiting", "later"].forEach((status) => {
      const lane = el("section", board ? "lane" : "stack");
      lane.append(el("h2", "", t(status)));
      state.projects
        .filter((p) => p.status === status)
        .forEach((p) => {
          const b = btn(
            "",
            () => {
              selectedProject = p.id;
              render();
            },
            "project",
          );
          b.append(
            el("strong", "", p.title),
            el("p", "muted small", p.outcome),
          );
          if (p.id === state.focus) b.append(el("span", "pill", t("focus")));
          lane.append(b);
        });
      columns.append(lane);
    });
    main.append(columns);
    for (const status of ["complete", "archived"]) {
      const archived = el("details", "divider");
      const members = state.projects.filter((p) => p.status === status);
      archived.append(el("summary", "", t(status) + " · " + members.length));
      members.forEach((p) =>
        archived.append(
          btn(
            p.title,
            () => {
              selectedProject = p.id;
              render();
            },
            "project",
          ),
        ),
      );
      main.append(archived);
    }
    const p = state.projects.find((x) => x.id === selectedProject);
    if (p) {
      const detail = el("section", "surface detail");
      detail.append(el("div", "between"));
      detail.firstChild.append(
        el("h2", "", p.title),
        btn(t("edit"), () => projectForm(p), "ghost"),
      );
      detail.append(el("p", "muted", p.outcome));
      const status = select(
        ["active", "waiting", "later", "complete", "archived"].map((x) => [
          x,
          t(x),
        ]),
        p.status,
        (value) =>
          commit(() => {
            p.status = value;
            if (
              ["archived", "complete"].includes(value) &&
              state.focus === p.id
            )
              state.focus = null;
          }),
      );
      status.setAttribute("aria-label", t("projects"));
      const focusButton = btn(t("focus"), () =>
        commit(() => (state.focus = p.id)),
      );
      focusButton.disabled = ["complete", "archived"].includes(p.status);
      detail.append(row(status, focusButton));
      p.tasks.forEach((x) => detail.append(taskRow(p, x)));
      const form = el("form", "capture divider"),
        input = el("input");
      input.type = "text";
      input.placeholder = t("task");
      input.required = true;
      input.maxLength = 180;
      input.setAttribute("aria-label", t("task"));
      form.append(input, el("button", "", t("add")));
      form.onsubmit = (e) => {
        e.preventDefault();
        if (input.value.trim())
          commit(() =>
            p.tasks.push({
              id: uid(),
              title: input.value.trim(),
              done: false,
              scheduled: null,
            }),
          );
      };
      detail.append(form);
      main.append(detail);
    }
  }
  function habitForm(h) {
    dialog(t(h ? "edit" : "newhabit"), (d) => {
      const form = el("form"),
        title = field(t("name"), h?.title),
        phase = field(t("phase"), h?.phase),
        cue = field(t("cue"), h?.cue),
        minimum = field(t("minimum"), h?.minimum),
        duration = field(t("duration"), h?.duration);
      title.input.required = phase.input.required = true;
      form.append(
        title.label,
        phase.label,
        cue.label,
        minimum.label,
        duration.label,
      );
      let days = h ? [...h.days] : [0, 1, 2, 3, 4, 5, 6];
      const choices = el("div", "weekdays");
      for (let i = 0; i < 7; i++) {
        const label = new Intl.DateTimeFormat(lang, {
          weekday: "short",
          timeZone: "UTC",
        }).format(new Date(Date.UTC(2026, 10, 9 + i)));
        const b = btn(
          label,
          () => {
            days = days.includes(i)
              ? days.filter((x) => x !== i)
              : [...days, i];
            b.setAttribute("aria-pressed", String(days.includes(i)));
            b.className = days.includes(i) ? "selected" : "";
          },
          days.includes(i) ? "selected" : "",
        );
        b.setAttribute("aria-pressed", String(days.includes(i)));
        choices.append(b);
      }
      form.append(
        el("p", "small muted", t("days")),
        choices,
        el("p", "small muted divider", t("future")),
      );
      form.append(el("button", "primary", t(h ? "save" : "newtoday")));
      form.onsubmit = (e) => {
        e.preventDefault();
        if (!title.input.value.trim() || !phase.input.value.trim()) return;
        commit(() => {
          const v = {
            id: h?.id || uid(),
            title: title.input.value.trim(),
            phase: phase.input.value.trim(),
            cue: cue.input.value.trim(),
            minimum: minimum.input.value.trim(),
            duration: duration.input.value.trim(),
            days,
            archived: false,
          };
          if (h) Object.assign(h, v);
          else {
            state.habits.push(v);
            if (date === today() && days.includes(weekday(date))) {
              const day = ensureDay();
              day.entries.push({
                ...structuredClone(v),
                status: "pending",
                note: "",
              });
            }
          }
        });
        d.close();
      };
      d.append(form);
    });
  }
  function habitTracker(main) {
    const entries = ensureDay()?.entries || [];
    const panel = el("section", "surface habit-tracker");
    const heading = el("div", "between");
    heading.append(el("h2", "", t("habittracker")),
      el("span", "muted", entries.filter((e) => e.status === "done").length + " / " + entries.length + " · " + t("count")));
    panel.append(heading);
    if (!entries.length) panel.append(el("p", "empty", t("emptyday")));
    entries.forEach((entry) => {
      const item = el("div", "task habit-entry");
      const description = el("div", "grow");
      description.append(el("h3", "", entry.title), el("p", "muted", entry.phase));
      const actions = el("div", "row");
      const complete = btn(t("done"), () => commit(() => { entry.status = entry.status === "done" ? "pending" : "done"; }), entry.status === "done" ? "selected" : "");
      complete.setAttribute("aria-pressed", String(entry.status === "done"));
      complete.setAttribute("aria-label", t("done") + ": " + entry.title);
      const skip = btn(t("skip"), () => commit(() => { entry.status = entry.status === "skipped" ? "pending" : "skipped"; }), entry.status === "skipped" ? "selected" : "ghost");
      skip.setAttribute("aria-pressed", String(entry.status === "skipped"));
      skip.setAttribute("aria-label", t("skip") + ": " + entry.title);
      actions.append(complete, skip);
      item.append(description, actions);
      panel.append(item);
    });
    main.append(panel);

    const history = el("section", "surface detail");
    history.append(el("h2", "", t("week")), el("p", "muted", t("history")));
    const days = Array.from({ length: 7 }, (_, i) => {
      const d = new Date(date + "T12:00:00Z");
      d.setUTCDate(d.getUTCDate() - 6 + i);
      return d.toISOString().slice(0, 10);
    });
    const names = new Map();
    days.forEach((d) => (state.days[d]?.entries || []).forEach((e) => names.set(e.id, e.title)));
    if (!names.size) history.append(el("p", "empty", t("emptyday")));
    else {
      const scroll = el("div", "habit-history");
      scroll.tabIndex = 0;
      scroll.setAttribute("role", "region");
      scroll.setAttribute("aria-label", t("week"));
      const table = el("table");
      const caption = el("caption", "muted", t("habitmeaning"));
      table.append(caption);
      const head = el("tr");
      const nameHead = el("th", "", t("habit"));
      nameHead.scope = "col";
      head.append(nameHead);
      days.forEach((d) => {
        const th = el("th", "", new Intl.DateTimeFormat(lang, { weekday: "short", day: "numeric", timeZone: "UTC" }).format(new Date(d + "T12:00:00Z")));
        th.scope = "col";
        head.append(th);
      });
      const thead = el("thead");
      thead.append(head);
      table.append(thead);
      const tbody = el("tbody");
      names.forEach((title, id) => {
        const tr = el("tr");
        const label = el("th", "", title);
        label.scope = "row";
        tr.append(label);
        days.forEach((d) => {
          const entry = state.days[d]?.entries.find((e) => e.id === id);
          const status = entry?.status;
          const td = el("td", "habit-status " + (status || "missing"), status === "done" ? "✓" : status === "skipped" ? "↷" : "·");
          td.setAttribute("aria-label", t(status === "done" ? "done" : status === "skipped" ? "skipped" : "open"));
          tr.append(td);
        });
        tbody.append(tr);
      });
      table.append(tbody);
      scroll.append(table);
      history.append(scroll);
    }
    main.append(history);
  }
  function rhythm(main) {
    main.append(el("p", "muted arcana-intro", t("arcanainfo")));
    habitTracker(main);
    main.append(el("h2", "detail", t("habitschedule")));
    main.append(
      btn("+ " + t("newhabit"), () => habitForm(), "primary"),
      el("p", "small muted divider", t("future")),
    );
    const phases = [
      ...new Set(state.habits.filter((h) => !h.archived).map((h) => h.phase)),
    ];
    phases.forEach((phase) => {
      const group = el("section", "surface detail");
      group.append(el("h2", "", phase));
      const members = state.habits.filter(
        (h) => !h.archived && h.phase === phase,
      );
      members.forEach((h, i) => {
        const r = el("div", "task");
        const description = el("div", "grow");
        description.append(
          el("h3", "", h.title),
          el("p", "small muted", h.cue),
        );
        const up = btn("↑", () =>
          commit(() => {
            const a = state.habits.indexOf(h),
              b = state.habits.indexOf(members[i - 1]);
            [state.habits[a], state.habits[b]] = [
              state.habits[b],
              state.habits[a],
            ];
          }),
        );
        up.disabled = i === 0;
        up.setAttribute("aria-label", t("edit") + " " + h.title);
        r.append(
          description,
          up,
          btn(t("edit"), () => habitForm(h)),
          btn(t("archive"), () => commit(() => (h.archived = true)), "ghost"),
        );
        group.append(r);
      });
      main.append(group);
    });
    const archive = el("details", "divider");
    archive.append(el("summary", "", t("archivesteps")));
    state.habits
      .filter((h) => h.archived)
      .forEach((h) =>
        archive.append(
          row(
            el("span", "", h.title),
            btn(t("restore"), () => commit(() => (h.archived = false))),
          ),
        ),
      );
    main.append(archive);
  }
  function inbox(main) {
    const form = el("form", "capture"),
      input = el("input");
    input.type = "text";
    input.required = true;
    input.maxLength = 240;
    input.placeholder = t("capture");
    input.setAttribute("aria-label", t("capture"));
    form.append(input, el("button", "primary", t("save")));
    form.onsubmit = (e) => {
      e.preventDefault();
      if (input.value.trim())
        commit(() =>
          state.inbox.unshift({
            id: uid(),
            title: input.value.trim(),
            state: "new",
          }),
        );
    };
    main.append(form);
    state.inbox
      .filter((n) => n.state === "new")
      .forEach((n) => {
        const c = el("section", "surface detail");
        c.append(
          el("h2", "", n.title),
          row(
            btn(t("convert"), () => {
              if (
                !state.projects.filter(
                  (p) => !["archived", "complete"].includes(p.status),
                ).length
              ) {
                notify(t("addprojectfirst"));
                return;
              }
              dialog(t("convert"), (d) => {
                const available = state.projects.filter(
                  (p) => !["archived", "complete"].includes(p.status),
                );
                let id =
                  available.find((p) => p.id === focus()?.id)?.id ||
                  available[0].id;
                d.append(
                  select(
                    state.projects
                      .filter(
                        (p) => !["archived", "complete"].includes(p.status),
                      )
                      .map((p) => [p.id, p.title]),
                    id,
                    (v) => (id = v),
                  ),
                  btn(
                    t("add"),
                    () => {
                      commit(() => {
                        state.projects
                          .find((p) => p.id === id)
                          .tasks.push({
                            id: "from-" + n.id,
                            title: n.title,
                            done: false,
                            scheduled: null,
                          });
                        n.state = "task";
                        n.project = id;
                      });
                      d.close();
                    },
                    "primary",
                  ),
                );
              });
            }),
            btn(t("idea"), () => commit(() => (n.state = "idea")), "ghost"),
          ),
        );
        main.append(c);
      });
    const ideas = el("details", "divider");
    ideas.append(el("summary", "", t("ideas")));
    state.inbox
      .filter((n) => n.state === "idea" || n.state === "task")
      .forEach((n) =>
        ideas.append(
          row(
            el("span", "", n.title),
            btn(
              t("return"),
              () =>
                commit(() => {
                  if (n.state === "task") {
                    const p = state.projects.find((p) => p.id === n.project);
                    if (p)
                      p.tasks = p.tasks.filter((x) => x.id !== "from-" + n.id);
                  }
                  n.state = "new";
                }),
              "ghost",
            ),
          ),
        ),
      );
    main.append(ideas);
  }
  function review(main) {
    const facts = el("section", "surface");
    facts.append(el("h2", "", t("week")), el("p", "small muted", t("history")));
    for (let offset = 6; offset >= 0; offset--) {
      const d = new Date(date + "T12:00:00Z");
      d.setUTCDate(d.getUTCDate() - offset);
      const key = d.toISOString().slice(0, 10),
        day = state.days[key];
      const r = el("div", "reviewfact");
      r.append(el("strong", "", key));
      if (!day) r.append(el("p", "small muted", t("emptyday")));
      else {
        const counts = ["done", "skipped", "pending"].map(
          (s) => day.entries.filter((x) => x.status === s).length,
        );
        r.append(
          el(
            "p",
            "small muted",
            counts[0] +
              " " +
              t("done") +
              " · " +
              counts[1] +
              " " +
              t("skipped") +
              " · " +
              counts[2] +
              " " +
              t("open"),
          ),
        );
        day.entries
          .filter((x) => x.note)
          .forEach((x) => r.append(el("p", "small", x.title + ": " + x.note)));
      }
      facts.append(r);
    }
    const form = el("form", "surface"),
      fields = {};
    form.append(el("h2", "", t("review")));
    ["whatworked", "whatblocked", "change"].forEach((k) => {
      const f = field(t(k), state.reviews[date]?.[k], "textarea");
      fields[k] = f.input;
      form.append(f.label);
    });
    form.append(el("button", "primary", t("save")));
    form.onsubmit = (e) => {
      e.preventDefault();
      commit(
        () =>
          (state.reviews[date] = Object.fromEntries(
            Object.entries(fields).map(([k, input]) => [k, input.value.trim()]),
          )),
      );
    };
    const grid = el("div", "twocol");
    grid.append(facts, form);
    main.append(grid);
  }
  function context() {
    const f = focus(),
      day = state.days[date];
    return [
      "Life OS · " + date,
      t("personal"),
      t("focus") + ": " + (f?.title || t("none")),
      t("result") + ": " + (f?.outcome || "—"),
      "",
      t("todaytasks") + ":",
      ...tasksFor(date).map(
        ({ p, x }) =>
          "- " +
          x.title +
          " [" +
          t(x.done ? "done" : "open") +
          "] · " +
          p.title,
      ),
      "",
      t("rhythm") + ":",
      ...(day?.entries || []).map(
        (x) =>
          "- " +
          x.phase +
          " / " +
          x.title +
          " [" +
          t(
            x.status === "done"
              ? "done"
              : x.status === "skipped"
                ? "skipped"
                : "open",
          ) +
          "]" +
          (x.note ? " · " + x.note : ""),
      ),
      "",
      t("history"),
    ].join("\n");
  }
  function assistant(main) {
    const frame = el("iframe", "alpha-frame");
    frame.src = "/alpha?lang=" + encodeURIComponent(lang);
    frame.title = "ALPHA · StarNet";
    frame.allow = "microphone";
    main.append(frame);
    const details = el("details", "detail");
    details.append(el("summary", "", t("copy") + " · " + t("today")));
    const pre = el("pre", "surface codecontext", context());
    details.append(pre, btn(t("copy"), async () => {
      try { await navigator.clipboard.writeText(context()); notify(t("copied")); }
      catch { notify(t("download")); }
    }));
    main.append(details);
  }
  function render() {
    if (!loggedIn) {
      authScreen(false);
      return;
    }
    document.documentElement.lang = lang;
    ensureDay();
    root.replaceChildren();
    const shell = el("div", "shell" + (layout === "compact" ? " compact" : "")),
      top = el("header", "top");
    top.append(el("div", "brand", "life os."));
    const nav = el("nav", "nav");
    ["today", "projects", "rhythm", "inbox", "review", "assistant"].forEach(
      (id) => {
        const b = btn("", () => {
          page = id;
          render();
        });
        const glyph = el(
          "span",
          "nav-icon",
          {
            today: "☀",
            projects: "▦",
            rhythm: "◷",
            inbox: "↓",
            review: "◫",
            assistant: "✧",
          }[id],
        );
        glyph.setAttribute("aria-hidden", "true");
        b.append(glyph, el("span", "nav-label", t(id)));
        b.setAttribute("aria-label", t(id));
        b.title = t(id);
        if (page === id) b.setAttribute("aria-current", "page");
        nav.append(b);
      },
    );
    top.append(nav);
    const tools = el("div", "tools");
    const language = select(
      [
        ["de", "DE"],
        ["en", "EN"],
        ["ru", "RU"],
      ],
      lang,
      (v) => {
        lang = v;
        preferences.setItem("los-lang", v);
        render();
      },
    );
    language.setAttribute("aria-label", "Language");
    const appearance = select(
      [
        ["comfortable", t("comfortable")],
        ["compact", t("compact")],
      ],
      layout,
      (v) => {
        layout = v;
        render();
      },
    );
    appearance.setAttribute("aria-label", t("density"));
    const theme = select(
      [
        ["normal", t("normal")],
        ["dark", t("dark")],
        ["light", t("light")],
      ],
      preferences.getItem("los-theme") || "normal",
      (v) => {
        preferences.setItem("los-theme", v);
        applyTheme();
      },
    );
    theme.setAttribute("aria-label", "Theme");
    tools.append(language, appearance, theme);
    const settings = el("details", "settings");
    const summary = el("summary");
    summary.setAttribute("aria-label", t("settings"));
    summary.append(
      el("span", "nav-icon", "⚙"),
      el("span", "nav-label", t("settings")),
    );
    settings.append(summary, tools);
    top.append(settings);
    shell.append(top);
    const notice = el("div", "notice");
    notice.append(
      el("span", "", t("personal")),
      btn(t("logout"), async () => {
        try {
          await api("/auth/logout", { method: "POST", body: "{}" });
          loggedIn = false;
          boot();
        } catch (error) {
          notify(error.message, true);
        }
      }),
    );
    if (pending) {
      notice.append(
        el("span", "", t("pendingwrite")),
        btn(t("retry"), sendPending),
        btn(t("exportdraft"), () =>
          download(
            "life-os-pending.json",
            JSON.stringify(pending, null, 2),
            "application/json",
          ),
        ),
        btn(t("discard"), () => {
          if (confirm(t("discardconfirm"))) {
            pending = null;
            storeQueue(null);
            loadState().catch((e) => notify(e.message, true));
          }
        }),
      );
    }
    shell.append(notice);
    const main = el("main");
    const head = el("div", "head"),
      title = el("div");
    title.append(
      el("p", "eyebrow", date),
      el("h1", "", t(page === "today" ? "title" : page)),
    );
    const picker = el("input");
    picker.type = "date";
    picker.value = date;
    picker.max = today();
    picker.setAttribute("aria-label", t("today"));
    picker.onchange = () => {
      if (/^\d{4}-\d{2}-\d{2}$/.test(picker.value) && picker.value <= today()) {
        date = picker.value;
        undo = null;
        loadState().catch((e) => notify(e.message, true));
      }
    };
    head.append(title, picker);
    main.append(head);
    ({ today: home, projects, rhythm, inbox, review, assistant })[page](main);
    const status = el("p", "status");
    status.id = "notice-status";
    status.setAttribute("aria-live", "polite");
    main.append(status);
    shell.append(main);
    const foot = el("footer", "footer");
    foot.append(
      el("p", "", t("local")),
      row(
        btn(
          t("export"),
          async () => {
            try {
              download(
                "life-os-" + date + ".json",
                JSON.stringify(
                  await api("/api/v1/export?date=" + date),
                  null,
                  2,
                ),
                "application/json",
              );
            } catch (e) {
              notify(e.message, true);
            }
          },
          "ghost",
        ),
        btn(
          t("backup"),
          async () => {
            try {
              const result = await api("/api/v1/backup", {
                method: "POST",
                body: "{}",
              });
              notify(t("saved") + ": " + (result.name || ""));
            } catch (e) {
              notify(e.message, true);
            }
          },
          "ghost",
        ),
        el("a", "small", t("legacy")),
      ),
    );
    foot.querySelector("a").href = "/legacy";
    shell.append(foot);
    root.append(shell);
    if (busy) root.querySelector("main").inert = true;
  }
  function applyTheme() {
    const theme = preferences.getItem("los-theme");
    document.documentElement.style.colorScheme =
      theme === "dark" ? "dark" : theme === "light" ? "light" : "light dark";
  }

  function authScreen(setup, error = "") {
    root.replaceChildren();
    const shell = el("main", "auth-shell");
    const card = el("section", "surface");
    card.append(
      el("div", "brand", "life os."),
      el("h1", "", t(setup ? "setup" : "login")),
      el("p", "muted", t("authinfo")),
    );
    const locale = select(
      [
        ["de", "DE"],
        ["en", "EN"],
        ["ru", "RU"],
      ],
      lang,
      (value) => {
        lang = value;
        preferences.setItem("los-lang", value);
        authScreen(setup);
      },
    );
    locale.setAttribute("aria-label", "Language");
    card.append(locale);
    const form = el("form");
    const password = field(t("password"), "", "password");
    password.input.required = true;
    password.input.minLength = 10;
    password.input.autocomplete = setup ? "new-password" : "current-password";
    form.append(password.label);
    let repeat;
    if (setup) {
      repeat = field(t("repeat"), "", "password");
      repeat.input.required = true;
      repeat.input.autocomplete = "new-password";
      form.append(repeat.label);
    }
    const submit = el("button", "primary", t(setup ? "setup" : "login"));
    form.append(submit);
    const msg = el("p", "status error", error);
    msg.setAttribute("role", "alert");
    form.append(msg);
    form.onsubmit = async (e) => {
      e.preventDefault();
      if (repeat && password.input.value !== repeat.input.value) {
        msg.textContent = t("mismatch");
        return;
      }
      submit.disabled = true;
      try {
        const r = await api("/auth/" + (setup ? "setup" : "login"), {
          method: "POST",
          body: JSON.stringify({ password: password.input.value }),
        });
        csrf = r.csrf;
        loggedIn = true;
        await loadState();
        pending = readQueue();
        render();
      } catch (error) {
        msg.textContent = error.message;
        submit.disabled = false;
      }
    };
    card.append(form);
    shell.append(card);
    root.append(shell);
  }
  async function boot() {
    try {
      const status = await api("/auth/status");
      csrf = status.csrf;
      loggedIn = status.authenticated;
      if (!loggedIn) {
        authScreen(status.setup_required);
        return;
      }
      await loadState();
      pending = readQueue();
      render();
    } catch (error) {
      authScreen(false, error.message);
    }
  }
  applyTheme();
  boot();
})();
