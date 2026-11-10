const { t } = LifeI18n;

const state = {
  dashboard: null,
  insights: null,
  view: "today",
  taskFilter: "all",
  logFilter: "all",
  libraryItems: [],
  books: [],
  bookSummary: {},
  bookFilter: "all",
  systemStatus: "active",
  backups: [],
  recentNutrition: [],
  recentWorkouts: [],
  searchResults: [],
  pendingImport: null,
  confirmAction: null,
};

const BACKUP_LABELS = {
  automatic: t("Автоматическая"),
  manual: t("Ручная"),
  safety: t("Перед заменой данных"),
  migration: t("Перед обновлением"),
};

const byId = (id) => document.getElementById(id);

const ICONS = {
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.42 1.42M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.42-1.42M17.66 6.34l1.41-1.41"/>',
  activity: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
  list: '<path d="M8 6h13M8 12h13M8 18h13"/><path d="M3 6h.01M3 12h.01M3 18h.01"/>',
  chart: '<path d="M3 3v18h18"/><path d="m7 16 4-5 4 3 5-7"/>',
  library: '<path d="m16 6 4 14M12 6v14M8 8v12M4 4v16"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  chevronLeft: '<path d="m15 18-6-6 6-6"/>',
  chevronRight: '<path d="m9 18 6-6-6-6"/>',
  target: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/><path d="M12 2v2M22 12h-2M12 22v-2M2 12h2"/>',
  sunrise: '<path d="M12 2v2M4.93 10.93l1.42 1.42M2 18h2M20 18h2M17.66 12.34l1.41-1.41M22 22H2"/><path d="M8 18a4 4 0 0 1 8 0"/>',
  moon: '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  shield: '<path d="M20 13c0 5-3.5 7.5-8 9-4.5-1.5-8-4-8-9V5l8-3 8 3Z"/><path d="m9 12 2 2 4-4"/>',
  download: '<path d="M12 3v12M7 10l5 5 5-5"/><path d="M5 21h14"/>',
  upload: '<path d="M12 21V9M7 14l5-5 5 5"/><path d="M5 3h14"/>',
  table: '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M3 9h18M3 15h18M9 3v18"/>',
  x: '<path d="M18 6 6 18M6 6l12 12"/>',
  check: '<path d="m20 6-11 11-5-5"/>',
  trash: '<path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6M10 11v5M14 11v5"/>',
  edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L8 18l-4 1 1-4Z"/>',
  scale: '<path d="M12 3v3M5.6 6.6l2.1 2.1M18.4 6.6l-2.1 2.1"/><rect width="18" height="13" x="3" y="8" rx="2"/><path d="M9 13h6"/>',
  utensils: '<path d="M3 2v7c0 1.1.9 2 2 2h2c1.1 0 2-.9 2-2V2M6 2v20M21 15V2c-3 0-5 2-5 5v4h5M21 15v7"/>',
  dumbbell: '<path d="M6.5 6.5h11v11h-11zM3 10v4M21 10v4M6.5 9H5a2 2 0 0 0-2 2v2a2 2 0 0 0 2 2h1.5M17.5 9H19a2 2 0 0 1 2 2v2a2 2 0 0 1-2 2h-1.5"/>',
  book: '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2Z"/>',
  note: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/><path d="M14 2v6h6M8 13h8M8 17h6"/>',
  capsule: '<path d="m10.5 20.5-7-7a5 5 0 0 1 7-7l7 7a5 5 0 0 1-7 7Z"/><path d="m8.5 8.5 7 7"/>',
  repeat: '<path d="m17 2 4 4-4 4"/><path d="M3 11V9a3 3 0 0 1 3-3h15M7 22l-4-4 4-4"/><path d="M21 13v2a3 3 0 0 1-3 3H3"/>',
  archive: '<rect width="20" height="5" x="2" y="3" rx="1"/><path d="M4 8v13h16V8M10 12h4"/>',
  goal: '<circle cx="12" cy="12" r="9"/><path d="m16 8-5 5-3-3"/>',
  routine: '<path d="M3 12h4l3 8 4-16 3 8h4"/>',
  exercise: '<path d="M6 7v10M18 7v10M3 10v4M21 10v4M6 12h12"/>',
  food: '<path d="M7 2v20M3 2v5a4 4 0 0 0 8 0V2M17 2v20M17 2c3 2 4 5 4 8h-4"/>',
  more: '<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>',
  settings: '<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.38a2 2 0 0 0-.73-2.73l-.15-.09a2 2 0 0 1-1-1.74v-.51a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2Z"/><circle cx="12" cy="12" r="3"/>',
  restore: '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>',
  minusCircle: '<circle cx="12" cy="12" r="9"/><path d="M8 12h8"/>',
  grip: '<circle cx="9" cy="5" r="1"/><circle cx="15" cy="5" r="1"/><circle cx="9" cy="12" r="1"/><circle cx="15" cy="12" r="1"/><circle cx="9" cy="19" r="1"/><circle cx="15" cy="19" r="1"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  inbox: '<path d="M4 4h16l2 11v5H2v-5L4 4Z"/><path d="M2 15h6l2 3h4l2-3h6"/>',
};

function iconSvg(name) {
  const key = name.replace(/-([a-z])/g, (_, letter) => letter.toUpperCase());
  return `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">${ICONS[key] || ICONS.note}</svg>`;
}

function renderIcons(root = document) {
  root.querySelectorAll("[data-icon]").forEach((node) => {
    node.innerHTML = iconSvg(node.dataset.icon);
  });
}

function localToday() {
  const current = new Date();
  const year = current.getFullYear();
  const month = String(current.getMonth() + 1).padStart(2, "0");
  const day = String(current.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function contextualLogDate() {
  return ["today", "journal"].includes(state.view) ? (byId("active-date").value || localToday()) : localToday();
}

function shiftDate(value, amount) {
  const [year, month, day] = value.split("-").map(Number);
  const shifted = new Date(year, month - 1, day + amount);
  return `${shifted.getFullYear()}-${String(shifted.getMonth() + 1).padStart(2, "0")}-${String(shifted.getDate()).padStart(2, "0")}`;
}

function formatDate(value, options = { weekday: "long", day: "numeric", month: "long" }) {
  if (!value) return "";
  return new Intl.DateTimeFormat(LifeI18n.locale, options).format(new Date(`${value}T12:00:00`));
}

function formatDateTime(value) {
  if (!value) return "";
  return new Intl.DateTimeFormat(LifeI18n.locale, { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }).format(new Date(value));
}

function formatBytes(value) {
  const bytes = Number(value || 0);
  if (bytes < 1024) return `${formatNumber(bytes)} B`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} ${t("КБ")}`;
  return `${formatNumber(Math.round(bytes / 1024 / 1024 * 10) / 10)} ${t("МБ")}`;
}

function countLabel(value, one, few, many) {
  const number = Number(value || 0);
  const category = new Intl.PluralRules(LifeI18n.language).select(number);
  const word = category === "one" ? one : category === "few" ? few : many;
  return `${formatNumber(number)} ${word}`;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function numberValue(value) {
  if (value === "" || value === null || value === undefined) return null;
  const result = Number(value);
  return Number.isFinite(result) ? result : null;
}

function formatNumber(value) {
  return LifeI18n.number(value);
}

let pendingRequests = 0;
let progressTimer;
function updateRequestProgress(started) {
  pendingRequests = Math.max(0, pendingRequests + (started ? 1 : -1));
  if (started && pendingRequests === 1) {
    progressTimer = setTimeout(() => {
      byId("page-progress").classList.add("visible");
      byId("page-progress").setAttribute("aria-hidden", "false");
    }, 160);
  } else if (!pendingRequests) {
    clearTimeout(progressTimer);
    byId("page-progress").classList.remove("visible");
    byId("page-progress").setAttribute("aria-hidden", "true");
  }
}

async function api(path, options = {}) {
  updateRequestProgress(true);
  try { return await fetchApi(path, options); }
  finally { updateRequestProgress(false); }
}

async function fetchApi(path, options = {}) {
  let response;
  try {
    response = await fetch(path, {
      headers: { "Content-Type": "application/json", "X-LifeOS-Language": LifeI18n.language },
      ...options,
    });
  } catch {
    throw new Error(t("Нет связи с Life OS. Проверьте, что приложение запущено, и повторите действие."));
  }
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.error || t("Не удалось выполнить действие"));
  return payload;
}

let toastTimer;
function showToast(message, error = false) {
  const toast = byId("toast");
  toast.textContent = message;
  toast.classList.toggle("error", error);
  toast.classList.add("visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("visible"), error ? 6500 : 2600);
}

function showConnectionNotice(message) {
  byId("connection-message").textContent = message;
  byId("connection-notice").classList.remove("hidden");
}

async function refreshAfterSave({ books = false } = {}) {
  try {
    await reloadViews({ books });
  } catch (error) {
    showConnectionNotice(`${t("Изменения сохранены. Не удалось обновить экран:")} ${error.message}`);
  }
}

async function reloadViews({ books = false } = {}) {
  await loadDashboard();
  if (books || state.view === "books") await loadBooks();
  if (state.view === "review") await loadInsights();
  if (state.view === "system") await loadLibrary();
}

function knownItems() {
  return [...(state.dashboard?.items || []), ...(state.dashboard?.related_items || [])];
}

function startFormSave(form) {
  if (form.dataset.saving === "true") return false;
  form.dataset.saving = "true";
  form.inert = true;
  form.setAttribute("aria-busy", "true");
  form.querySelectorAll("[data-close-dialog]").forEach((button) => { button.disabled = true; });
  form.querySelector(".form-error")?.classList.add("hidden");
  return true;
}

function endFormSave(form) {
  delete form.dataset.saving;
  form.inert = false;
  form.removeAttribute("aria-busy");
  form.querySelectorAll("[data-close-dialog]").forEach((button) => { button.disabled = false; });
}

function rememberForm(form) {
  form.dataset.initialValues = JSON.stringify([...new FormData(form).entries()]);
  form.querySelector(".form-error")?.classList.add("hidden");
}

function isFormDirty(form) {
  return form?.dataset.initialValues && form.dataset.initialValues !== JSON.stringify([...new FormData(form).entries()]);
}

function requestDialogClose(dialog, afterClose = () => {}) {
  const form = dialog.querySelector("form");
  if (form?.dataset.saving === "true") return;
  const close = () => { dialog.close(); afterClose(); };
  if (isFormDirty(form)) {
    confirmAction(t("Закрыть без сохранения?"), t("Внесённые изменения не будут сохранены."), close, { confirmLabel: t("Не сохранять"), icon: "x" });
  } else close();
}

const LABELS = {
  goal: t("Цель"), action: t("Действие"), routine: t("Привычка"), supplement: t("Добавка"), exercise: t("Упражнение"), food: t("Продукт"), book: t("Книга"),
  checkin: t("Состояние"), weight: t("Вес"), nutrition: t("Питание"), workout_set: t("Подход"), action_done: t("Действие"), action_skipped: t("Пропущено"), routine_done: t("Привычка"), routine_skipped: t("Пропущено"), supplement_taken: t("Добавка"), supplement_skipped: t("Пропущено"), reading: t("Чтение"), weekly_review: t("Итог недели"), note: t("Заметка"),
  body: t("Тело"), mind: t("Состояние"), work: t("Работа"), finance: t("Финансы"), relationships: t("Отношения"), home: t("Дом"), growth: t("Развитие"),
};

const ITEM_ICONS = { goal: "target", action: "check", routine: "routine", supplement: "capsule", exercise: "exercise", food: "food", book: "book" };
const LOG_ICONS = { checkin: "activity", weight: "scale", nutrition: "utensils", workout_set: "dumbbell", action_done: "check", action_skipped: "minusCircle", routine_done: "check", routine_skipped: "minusCircle", supplement_taken: "capsule", supplement_skipped: "minusCircle", reading: "book", weekly_review: "chart", note: "note" };
const BOOK_STATUS_LABELS = { started: t("Начато"), progress: t("В процессе"), done: t("Завершено") };
const TASK_STATE_LOG_TYPES = new Set(["action_done", "action_skipped", "routine_done", "routine_skipped", "supplement_taken", "supplement_skipped"]);

function scheduleLabel(item) {
  const exactTime = item.scheduled_time ? `${item.scheduled_time} · ` : "";
  if (item.type === "action") {
    const planned = item.planned_date || item.start_date;
    const dateLabel = planned ? formatDate(planned, { day: "numeric", month: "short" }) : t("Без даты");
    if (item.overdue) return `${t("Просрочено ·")} ${exactTime}${dateLabel}`;
    if (item.resolved_date && item.resolved_date !== planned) return `${t("Выполнено")} ${formatDate(item.resolved_date, { day: "numeric", month: "short" })} ${t("· план")} ${exactTime}${dateLabel}`;
    return `${exactTime}${dateLabel}`;
  }
  if (!["routine", "supplement"].includes(item.type)) return LABELS[item.area] || item.area || "";
  if (item.frequency === "daily") return `${exactTime}${item.scheduled_time ? t("Каждый день") : item.time_of_day === "morning" ? t("Каждое утро") : item.time_of_day === "evening" ? t("Каждый вечер") : t("Каждый день")}`;
  if (item.frequency === "interval") return `${exactTime}${t("Каждые")} ${item.frequency_interval || 1} ${t("дн.")}`;
  if (item.frequency === "weekdays") {
    const days = [t("Пн"), t("Вт"), t("Ср"), t("Чт"), t("Пт"), t("Сб"), t("Вс")];
    return `${exactTime}${(item.weekdays || []).map((index) => days[index]).join(", ") || t("По дням недели")}`;
  }
  return t("Не показывается в плане");
}

function logDetail(log) {
  const parts = [];
  if (log.metadata?.kind === "adjustment") return `${log.metadata.before || "—"} → ${log.metadata.after} · ${log.metadata.criterion}`;
  if (log.metadata?.kind === "evidence") return [log.notes, log.metadata.next_step ? `${t("Следующий шаг:")} ${log.metadata.next_step}` : ""].filter(Boolean).join(" · ");
  if (log.type === "weekly_review") {
    const adjustment = log.metadata?.adjustment;
    const worked = log.metadata?.worked;
    return adjustment ? `${t("Следующая неделя:")} ${adjustment}` : worked || formatDate(log.log_date, { day: "numeric", month: "short" });
  }
  if (log.item_name && log.item_name.trim() !== (log.title || "").trim()) parts.push(log.item_name);
  if (log.type === "nutrition") {
    if (log.metadata.servings !== undefined) parts.push(`${formatNumber(log.metadata.servings)} ${escapeNutritionUnit(log.metadata.serving_label, log.metadata.servings)}`);
    else if (log.metadata.amount_g !== undefined) parts.push(`${formatNumber(log.metadata.amount_g)} ${t("г")}`);
    const calories = log.metadata.calories;
    if (calories !== undefined) parts.push(`${formatNumber(calories)} ${t("ккал")}`);
    const macros = [[t("Б"), "protein"], [t("Ж"), "fat"], [t("У"), "carbs"]]
      .filter(([, key]) => log.metadata[key] !== undefined)
      .map(([label, key]) => `${label} ${formatNumber(log.metadata[key])}`)
      .join(" · ");
    if (macros) parts.push(macros);
  } else if (log.type === "checkin") {
    if (log.metadata.sleep_hours !== undefined) parts.push(`${t("Сон")} ${formatNumber(log.metadata.sleep_hours)} ${t("ч")}`);
    if (log.metadata.sleep_quality !== undefined) parts.push(`${t("качество")} ${formatNumber(log.metadata.sleep_quality)}/5`);
    if (log.metadata.energy !== undefined) parts.push(`${t("энергия")} ${formatNumber(log.metadata.energy)}/5`);
    if (log.metadata.mood !== undefined) parts.push(`${t("настроение")} ${formatNumber(log.metadata.mood)}/5`);
  } else if (log.type === "workout_set") {
    if (log.metadata.weight !== undefined) parts.push(`${formatNumber(log.metadata.weight)} ${t("кг")}`);
    if (log.metadata.reps !== undefined) parts.push(`${formatNumber(log.metadata.reps)} ${t("повт.")}`);
    if (log.metadata.rpe !== undefined) parts.push(`RPE ${formatNumber(log.metadata.rpe)}`);
  } else if (log.value !== null && log.value !== undefined) {
    parts.push(`${formatNumber(log.value)} ${LifeI18n.unit(log.unit)}`.trim());
  }
  if (log.notes) {
    let notes = log.notes.trim();
    const title = (log.title || "").trim();
    if (notes === title) notes = "";
    else if (title && notes.startsWith(`${title}\n`)) notes = notes.slice(title.length).trim();
    if (notes) parts.push(notes);
  }
  return parts.join(" · ") || formatDate(log.log_date, { day: "numeric", month: "short" });
}

function escapeNutritionUnit(label, amount) {
  return LifeI18n.serving(label, amount);
}

function logTitle(log) {
  if (log.type === "checkin") return t("Состояние");
  if (log.type === "weight") return t("Вес");
  if (log.type === "weekly_review") return `${t("Итог недели ·")} ${formatDate(log.log_date, { day: "numeric", month: "long" })}`;
  return log.title;
}

function emptyState(text, action = "", icon = "inbox") {
  return `<div class="empty-state"><span class="empty-icon">${iconSvg(icon)}</span><p>${escapeHtml(text)}</p>${action}</div>`;
}

function renderLogRow(log, compact = false) {
  const isCheck = TASK_STATE_LOG_TYPES.has(log.type);
  const kindLabel = log.metadata?.kind === "evidence" ? t("Занятие") : log.metadata?.kind === "adjustment" ? t("Изменение привычки") : (LABELS[log.type] || log.type);
  const actions = isCheck ? "" : compact ? `
    <div class="compact-log-tail">
      <button class="mini-button" data-edit-log="${log.id}" title="${t("Редактировать")}" aria-label="${t("Редактировать")}">${iconSvg("edit")}</button>
      <span class="type-badge ${escapeHtml(log.type)}">${escapeHtml(kindLabel)}</span>
    </div>` : `
    <div class="row-actions">
      <button class="mini-button" data-edit-log="${log.id}" title="${t("Редактировать")}" aria-label="${t("Редактировать")}">${iconSvg("edit")}</button>
      <button class="mini-button danger" data-delete-log="${log.id}" title="${t("Удалить")}" aria-label="${t("Удалить")}">${iconSvg("trash")}</button>
    </div>`;
  return `<article class="log-row" data-log-id="${log.id}" data-log-type="${escapeHtml(log.type)}">
    <span class="log-icon ${escapeHtml(log.type)}" title="${escapeHtml(kindLabel)}">${iconSvg(LOG_ICONS[log.type] || "note")}</span>
    <div class="row-copy"><strong>${escapeHtml(logTitle(log))}</strong><span>${escapeHtml(logDetail(log))}</span></div>
    ${actions || `<span class="type-badge ${escapeHtml(log.type)}">${escapeHtml(kindLabel)}</span>`}
  </article>`;
}

function renderDashboard(payload) {
  state.dashboard = payload;
  const goal = payload.focus_goal || payload.goals[0];
  byId("focus-band").classList.toggle("hidden", !goal);
  byId("focus-title").textContent = goal?.name || "";
  byId("focus-detail").textContent = goal?.notes || "";
  byId("focus-action").dataset.focusGoal = goal?.id || "";
  const focusActionLabel = goal ? t("Редактировать главную цель") : t("Добавить главную цель");
  byId("focus-action").title = focusActionLabel;
  byId("focus-action").setAttribute("aria-label", focusActionLabel);

  byId("score-value").textContent = payload.score === null ? "—" : `${payload.score}%`;
  byId("score-progress").style.width = `${payload.score ?? 0}%`;
  byId("score-ring").classList.toggle("complete", payload.score === 100);
  byId("task-metric").textContent = `${payload.task_summary.done} ${t("из")} ${payload.task_summary.total}`;
  byId("calorie-metric").textContent = formatNumber(payload.nutrition.actual.calories);
  byId("calorie-target").textContent = payload.nutrition.target.calories ? `${t("из")} ${payload.nutrition.target.calories}` : t("цель не задана");
  byId("training-metric").textContent = countLabel(payload.training.sets, t("подход"), t("подхода"), t("подходов"));
  byId("volume-metric").textContent = payload.training.volume ? `${payload.training.volume} ${t("кг объёма")}` : "";
  byId("weight-metric").textContent = payload.weight ? `${formatNumber(payload.weight.value)} ${LifeI18n.unit(payload.weight.unit || "kg")}` : "—";
  byId("weight-date").textContent = payload.weight ? formatDate(payload.weight.log_date, { day: "numeric", month: "short" }) : t("нет записей");
  renderGuidance(payload.guidance);

  renderTasks();
  const allTodayLogs = payload.logs.filter((log) => !TASK_STATE_LOG_TYPES.has(log.type));
  const todayLogs = allTodayLogs.slice(0, 5);
  byId("plan-count").textContent = `${payload.task_summary.done} / ${payload.task_summary.total}`;
  byId("day-log-count").textContent = String(allTodayLogs.length);
  byId("today-log-list").innerHTML = todayLogs.length
    ? todayLogs.map((log) => renderLogRow(log, true)).join("") + (allTodayLogs.length > 5 ? `<button class="quiet-button all-day-logs" data-view="journal">${t("Все записи (")}${allTodayLogs.length})</button>` : "")
    : emptyState(t("Записей пока нет"), `<button class="quiet-button" data-open-log>${t("Добавить")}</button>`);
  renderJournal();
  renderGrowth();
}

function evidenceRow(entry) {
  return `<article class="evidence-entry"><div><small>${escapeHtml(formatDate(entry.log_date, { day: "numeric", month: "short" }))}${entry.item_name ? ` · ${escapeHtml(entry.item_name)}` : ""}</small><h3>${escapeHtml(entry.title)}</h3><p>${escapeHtml(entry.notes)}</p>${entry.metadata?.next_step ? `<p class="evidence-next">${t("Следующий шаг:")} ${escapeHtml(entry.metadata.next_step)}</p>` : ""}</div><button class="mini-button" data-evidence-edit="${entry.id}" aria-label="${t("Редактировать")}">${iconSvg("edit")}</button></article>`;
}

const SKIP_REASONS = {
  time: t("Не хватило времени"), forgotten: t("Забыл"), difficulty: t("Слишком сложно"),
  environment: t("Не было условий"), rest: t("Отдых / восстановление"), other: t("Другое"),
};

function renderGrowth() {
  const payload = state.dashboard;
  if (!payload) return;
  const growth = payload.growth || {};
  const practices = payload.items.filter((item) => item.type === "routine");
  byId("plan-goals").innerHTML = payload.goals.length ? payload.goals.map((goal) => `<article class="direction-card"><h3>${escapeHtml(goal.name)}</h3>${goal.notes ? `<p>${escapeHtml(goal.notes)}</p>` : ""}<button class="text-button" data-edit-item="${goal.id}">${t("Редактировать")}</button></article>`).join("") : emptyState(t("Целей пока нет"));
  const actions = payload.items.filter((item) => item.type === "action");
  byId("plan-actions").innerHTML = actions.length ? actions.map((item) => `<article class="log-row"><span class="log-icon">${iconSvg("check")}</span><div class="row-copy"><strong>${escapeHtml(item.name)}</strong><span>${escapeHtml(scheduleLabel(item))}</span></div><button class="mini-button" data-edit-item="${item.id}" aria-label="${t("Редактировать")}">${iconSvg("edit")}</button></article>`).join("") : emptyState(t("Разовых действий пока нет"));
  const summary = payload.task_summary;
  byId("growth-pulse").textContent = summary.total
    ? `${t("Выполнено")}: ${summary.done} / ${summary.total}${summary.skipped ? ` · ${t("Пропущено")}: ${summary.skipped}` : ""}`
    : t("На сегодня ничего не запланировано");
  const review = growth.latest_review;
  const activeAdjustments = (growth.adjustments || []).filter((entry) => entry.metadata.status === "testing");
  const adjustment = activeAdjustments.length ? activeAdjustments.map((entry) => `${entry.item_name}: ${entry.metadata.after}`).join(" · ") : review?.metadata?.adjustment;
  byId("week-adjustment").classList.toggle("hidden", !adjustment);
  byId("today-experiment").innerHTML = adjustment
    ? `<p>${escapeHtml(adjustment)}</p>${review?.metadata?.success_signal ? `<small>${t("Проверка:")} ${escapeHtml(review.metadata.success_signal)}</small>` : ""}<small>${t("Проверить:")} ${escapeHtml(formatDate(activeAdjustments[0]?.metadata.review_date || shiftDate(review?.metadata?.period_end || review?.log_date || payload.date, 7), { day: "numeric", month: "short" }))}</small>` : "";
  byId("plan-goal-count").textContent = String(payload.goals.length);
  byId("plan-practice-count").textContent = String(practices.length);
  byId("plan-action-count").textContent = String(actions.length);
  byId("path-practices").innerHTML = practices.length ? practices.map((practice) => renderPracticeCard(practice, payload.goals, [...practices, ...(payload.related_items || [])])).join("")
    : emptyState(t("Привычек пока нет"), `<button class="quiet-button" data-open-item data-default-type="routine">${t("Добавить привычку")}</button>`);
  const evidence = growth.evidence || [];
  byId("path-evidence").innerHTML = evidence.length ? evidence.map(evidenceRow).join("") : emptyState(t("Записей пока нет"));
}

function renderPracticeCard(practice, goals = [], practices = []) {
  const meta = practice.metadata || {};
  const goal = goals.find((item) => item.id === meta.goal_id);
  const previous = practices.find((item) => item.id === meta.after_item_id);
  const fields = [[t("Когда"), meta.cue], [t("После привычки"), previous ? `${previous.name}${previous.status === "archived" ? ` · ${t("Архив")}` : ""}` : null], [t("Следующий шаг"), meta.next_step], [t("Минимум"), meta.minimum], [t("Подготовка"), meta.environment], [t("После"), meta.reward]].filter(([, value]) => value);
  const resource = safeResourceUrl(meta.resource_url);
  return `<article class="practice-card" data-practice-id="${practice.id}">
    <div class="practice-heading"><span class="practice-symbol">${iconSvg("repeat")}</span><div><h3>${escapeHtml(practice.name)}</h3><small class="practice-schedule">${iconSvg("clock")}<span>${escapeHtml(scheduleLabel(practice))}${practice.target_value ? ` · ${escapeHtml(practice.target_value)} ${escapeHtml(practice.target_unit || "")}` : ""}</span></small></div></div>
    ${goal ? `<div class="practice-goal">${iconSvg("target")}<span>${escapeHtml(goal.name)}</span></div>` : ""}
    ${fields.length ? `<dl>${fields.map(([label, value]) => `<div><dt>${label}</dt><dd>${escapeHtml(value)}</dd></div>`).join("")}</dl>` : ""}
    ${resource ? `<div class="practice-resource"><a class="text-button" href="${escapeHtml(resource)}" target="_blank" rel="noopener noreferrer">${iconSvg("book")}${t("Открыть материал")}</a></div>` : ""}
    <div class="practice-actions"><button class="text-button" data-edit-item="${practice.id}">${t("Изменить условия")} ${iconSvg("chevronRight")}</button><button class="text-button practice-remove" data-remove-practice="${practice.id}" aria-label="${escapeHtml(t("Удалить привычку «{0}»", practice.name))}">${iconSvg("trash")}<span>${t("Удалить")}</span></button></div>
  </article>`;
}

function requestRemovePractice(id) {
  const practice = state.dashboard?.items.find((item) => item.id === id && item.type === "routine" && item.status === "active");
  if (!practice) return;
  confirmAction(t("Удалить привычку из плана?"), t("«{0}» исчезнет из плана. История сохранится. Восстановить привычку можно в разделе «Настройка → Архив».", practice.name), () => removePractice(id), { confirmLabel: t("Удалить из плана") });
}

async function removePractice(id) {
  const card = document.querySelector(`[data-practice-id="${Number(id)}"]`);
  if (card?.inert) return;
  if (card) { card.inert = true; card.setAttribute("aria-busy", "true"); }
  try {
    await api(`/api/items/${id}`, { method: "DELETE" });
    showToast(t("Привычка удалена из плана"));
    await refreshAfterSave();
  } finally {
    if (card) { card.inert = false; card.removeAttribute("aria-busy"); }
  }
}

function openEvidenceDialog(entry = null, linkedItemId = null) {
  const form = byId("evidence-form");
  form.reset();
  form.dataset.originalMetadata = JSON.stringify(entry?.metadata || {});
  for (const key of ["id", "title", "notes"]) form.elements[key].value = entry?.[key] || "";
  form.elements.log_date.value = entry?.log_date || contextualLogDate();
  form.elements.next_step.value = entry?.metadata?.next_step || "";
  const items = knownItems().filter((item) => ["routine", "goal"].includes(item.type) && (item.status === "active" || item.id === entry?.item_id));
  form.elements.item_id.innerHTML = `<option value="">${t("Без связи")}</option>` + items.map((item) => `<option value="${item.id}">${escapeHtml(item.name)}</option>`).join("");
  form.elements.item_id.value = entry ? (entry.item_id || "") : (linkedItemId || state.dashboard?.focus_goal?.id || "");
  const linked = items.find((item) => item.id === Number(form.elements.item_id.value));
  if (!entry && linked?.type === "routine") form.elements.title.value = linked.name;
  form.elements.update_next_step.checked = !entry;
  updateSessionNextOption();
  byId("evidence-dialog").showModal();
  rememberForm(form);
  requestAnimationFrame(() => form.elements.title.focus());
}

async function submitEvidence(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const data = formDataObject(form);
  const payload = {
    type: "note", title: (data.title || "").trim(), notes: (data.notes || "").trim(),
    log_date: data.log_date, item_id: numberValue(data.item_id),
    update_next_step: form.elements?.update_next_step?.checked === true && !form.elements?.update_next_step?.disabled,
    metadata: { ...JSON.parse(form.dataset.originalMetadata || "{}"), kind: "evidence", next_step: (data.next_step || "").trim() },
  };
  if (!payload.title || !payload.notes) throw new Error(t("Опиши результат и его подтверждение"));
  if (!startFormSave(form)) return;
  byId("evidence-submit").disabled = true;
  try {
    await api(data.id ? `/api/logs/${data.id}` : "/api/logs", { method: data.id ? "PATCH" : "POST", body: JSON.stringify(payload) });
    byId("evidence-dialog").close();
    showToast(t("Результат сохранён"));
    await refreshAfterSave();
  } finally {
    endFormSave(form);
    byId("evidence-submit").disabled = false;
  }
}

async function submitQuickAction(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const input = byId("quick-action-input");
  const errorNode = byId("quick-action-error");
  const name = input.value.trim();
  if (!name) {
    errorNode.textContent = t("Введите действие");
    errorNode.classList.remove("hidden");
    input.focus();
    return;
  }
  if (!startFormSave(form)) return;
  const logDate = byId("active-date").value || localToday();
  const button = byId("quick-action-submit");
  button.disabled = true;
  errorNode.classList.add("hidden");
  try {
    await api("/api/items", { method: "POST", body: JSON.stringify({ type: "action", name, area: "growth", frequency: "none", time_of_day: "anytime", start_date: logDate, metadata: {} }) });
    if (input.value.trim() === name) input.value = "";
    showToast(t("Действие добавлено на {0}", formatDate(logDate, { day: "numeric", month: "short" })));
    await refreshAfterSave();
  } catch (error) {
    errorNode.textContent = error.message;
    errorNode.classList.remove("hidden");
  } finally {
    endFormSave(form);
    button.disabled = false;
    input.focus();
  }
}

function updateSessionNextOption() {
  const form = byId("evidence-form");
  const item = stateDashboardItem(form.elements.item_id.value);
  form.elements.update_next_step.disabled = item?.type !== "routine" || item.status !== "active" || !form.elements.next_step.value.trim();
}

const ADJUSTMENT_LABELS = {
  cue: t("Когда начинать"), minimum: t("Минимальный объём"), environment: t("Что подготовить"),
  next_step: t("Следующий шаг"), scheduled_time: t("Точное время"),
};
const ADJUSTMENT_DECISIONS = { testing: t("Проверяется"), keep: t("Оставлено"), revert: t("Возвращён прежний вариант"), adapt: t("Пересмотрено") };

function adjustmentComparison(entry) {
  const before = entry.metadata.baseline || {};
  const after = entry.current || {};
  const period = entry.measurement_period;
  const dates = (start, end) => `${formatDate(start, { day: "numeric", month: "short", year: "numeric" })} — ${formatDate(end, { day: "numeric", month: "short", year: "numeric" })}`;
  const baselineDates = entry.metadata.start_date ? dates(shiftDate(entry.metadata.start_date, -7), shiftDate(entry.metadata.start_date, -1)) : "";
  const currentDates = period ? (period.end ? dates(period.start, period.end) : t("Наблюдение начнётся {0}", formatDate(period.start, { day: "numeric", month: "short", year: "numeric" }))) : "";
  return `<div class="adjustment-comparison"><div><small>${t("7 дней до изменения")}</small><small>${escapeHtml(baselineDates)}</small><strong>${before.done || 0} / ${before.due || 0}</strong><span>${t("Из них минимум")}: ${before.minimum_done || 0}</span></div><div><small>${t("За время проверки")}</small><small>${escapeHtml(currentDates)}</small><strong>${after.done || 0} / ${after.due || 0}</strong><span>${t("Из них минимум")}: ${after.minimum_done || 0}</span></div></div>`;
}

function renderAdjustments() {
  const entries = state.insights?.adjustments || [];
  byId("adjustments-list").innerHTML = entries.length ? entries.map((entry) => {
    const meta = entry.metadata;
    const due = meta.status === "testing" && meta.review_date <= localToday();
    return `<article class="adjustment-entry"><div class="adjustment-entry-head"><h3>${escapeHtml(entry.item_name || entry.title)}</h3><span class="type-badge">${escapeHtml(due ? t("Пора проверить") : ADJUSTMENT_DECISIONS[meta.status] || "")}</span></div><p>${escapeHtml(ADJUSTMENT_LABELS[meta.field] || meta.field)}: <span class="adjustment-before">${escapeHtml(meta.before || "—")}</span> → <strong>${escapeHtml(meta.after)}</strong></p>${meta.obstacle ? `<p class="muted">${escapeHtml(meta.obstacle)}</p>` : ""}<p>${t("Проверка:")} ${escapeHtml(meta.criterion)}</p><small>${escapeHtml(formatDate(meta.start_date, { day: "numeric", month: "short" }))} · ${t("Проверить:")} ${escapeHtml(formatDate(meta.review_date, { day: "numeric", month: "short" }))}</small>${adjustmentComparison(entry)}${meta.result ? `<p>${escapeHtml(meta.result)}</p>` : ""}${meta.status === "testing" ? `<button class="quiet-button" data-resolve-adjustment="${entry.id}">${t("Оценить изменение")}</button>` : ""}</article>`;
  }).join("") : emptyState(t("Изменений на проверке нет. Можно выбрать одну привычку и попробовать другой способ выполнения."));
}

function openAdjustmentDialog(itemId = null, field = "cue") {
  const routines = (state.dashboard?.items || []).filter((item) => item.type === "routine");
  if (!routines.length) {
    showToast(t("Сначала добавьте привычку"));
    openItemDialog(null, "routine");
    return;
  }
  const form = byId("adjustment-form");
  form.reset();
  form.elements.item_id.innerHTML = routines.map((item) => `<option value="${item.id}">${escapeHtml(item.name)}</option>`).join("");
  form.elements.item_id.value = String(itemId || routines[0].id);
  form.elements.field.value = field;
  form.elements.review_date.value = shiftDate(localToday(), 7);
  form.elements.review_date.min = localToday();
  updateAdjustmentCurrent();
  byId("adjustment-dialog").showModal();
  rememberForm(form);
  requestAnimationFrame(() => form.elements.after.focus());
}

function updateAdjustmentCurrent() {
  const form = byId("adjustment-form");
  const item = stateDashboardItem(form.elements.item_id.value);
  const field = form.elements.field.value;
  const current = field === "scheduled_time" ? item?.scheduled_time : item?.metadata?.[field];
  byId("adjustment-current").textContent = `${t("Сейчас:")} ${current || "—"}`;
  form.elements.after.type = field === "scheduled_time" ? "time" : "text";
  form.elements.after.value = current || "";
}

async function submitAdjustment(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const data = formDataObject(form);
  if (!startFormSave(form)) return;
  try {
    await api("/api/adjustments", { method: "POST", body: JSON.stringify({ ...data, item_id: Number(data.item_id) }) });
    byId("adjustment-dialog").close();
    showToast(t("Изменение применено"));
    await refreshAfterSave();
  } finally { endFormSave(form); }
}

function openAdjustmentResult(id) {
  const entry = state.insights?.adjustments?.find((item) => item.id === id);
  if (!entry) return;
  const form = byId("adjustment-result-form");
  form.reset();
  form.elements.id.value = id;
  byId("adjustment-result-context").textContent = `${entry.item_name}: ${entry.metadata.before || "—"} → ${entry.metadata.after}. ${entry.metadata.criterion}`;
  byId("adjustment-result-dialog").showModal();
  rememberForm(form);
  requestAnimationFrame(() => form.elements.result.focus());
}

async function submitAdjustmentResult(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const data = formDataObject(form);
  const entry = state.insights?.adjustments?.find((item) => item.id === Number(data.id));
  if (!startFormSave(form)) return;
  try {
    await api(`/api/adjustments/${Number(data.id)}/resolve`, { method: "POST", body: JSON.stringify({ decision: data.decision, result: data.result }) });
    byId("adjustment-result-dialog").close();
    showToast(t("Изменения сохранены"));
    await refreshAfterSave();
    if (data.decision === "adapt" && entry) openAdjustmentDialog(entry.item_id, entry.metadata.field);
  } finally { endFormSave(form); }
}

function renderGuidance(guidance) {
  byId("guidance-title").textContent = guidance?.title || "";
  byId("guidance-detail").textContent = guidance?.detail || "";
  const button = byId("guidance-action");
  const action = guidance?.action;
  button.setAttribute("aria-label", action?.label || t("Действие"));
  button.classList.toggle("hidden", !action);
  button.dataset.guidanceAction = action?.kind || "";
  button.innerHTML = action ? `${iconSvg(action.kind === "show_plan" ? "list" : action.kind === "add_note" ? "note" : action.kind === "add_checkin" ? "activity" : "plus")}<span>${escapeHtml(action.label)}</span>` : "";
}

function stateDashboardItem(id) { return knownItems().find((item) => item.id === Number(id)); }
function safeResourceUrl(value) {
  try { const url = new URL(value); return ["http:", "https:"].includes(url.protocol) ? url.href : ""; } catch { return ""; }
}

function renderTasks() {
  const tasks = state.dashboard?.tasks || [];
  const filtered = state.taskFilter === "all" ? tasks : tasks.filter((task) => task.time_of_day === state.taskFilter);
  byId("task-list").innerHTML = filtered.length ? filtered.map((task) => {
    const state = task.state || (task.done ? "done" : "pending");
    const nextState = state === "pending" ? "done" : "pending";
    const actionLabel = state === "done" ? t("Отменить выполнение") : state === "skipped" ? t("Вернуть в план") : t("Отметить выполнение");
    return `
    <article class="task-row ${state}" data-task-row="${task.id}">
      <div class="task-leading"><button class="check-button ${state}" data-task-item="${task.id}" data-task-state="${nextState}" data-task-current="${state}" aria-label="${actionLabel}">${iconSvg(state === "skipped" ? "minusCircle" : "check")}</button><button class="task-drag-handle" type="button" data-drag-task="${task.id}" aria-label="${escapeHtml(t("Переместить шаг «{0}»", task.name))}" title="${t("Перетащите или используйте стрелки ↑ и ↓")}">${iconSvg("grip")}</button></div>
      <div class="row-copy"><strong>${escapeHtml(task.name)}</strong><span>${escapeHtml([task.goal_name, scheduleLabel(task)].filter(Boolean).join(" · "))}${task.target_value ? ` · ${escapeHtml(task.target_value)} ${escapeHtml(task.target_unit || "")}` : ""}</span>${task.metadata?.cue ? `<small class="practice-cue">${escapeHtml(task.metadata.cue)}</small>` : ""}${task.metadata?.after_item_id ? `<small class="practice-cue">${t("После:")} ${escapeHtml((stateDashboardItem(task.metadata.after_item_id))?.name || "")}</small>` : ""}${task.metadata?.next_step ? `<small class="practice-next">${t("Следующий шаг:")} ${escapeHtml(task.metadata.next_step)}</small>` : ""}${task.type === "routine" && (task.metadata?.next_step || safeResourceUrl(task.metadata?.resource_url)) ? `<div class="task-context-actions">${safeResourceUrl(task.metadata?.resource_url) ? `<a class="text-button" href="${escapeHtml(safeResourceUrl(task.metadata.resource_url))}" target="_blank" rel="noopener noreferrer">${t("Открыть материал")}</a>` : ""}<button class="text-button" data-session-item="${task.id}">${t("Записать занятие")}</button></div>` : ""}${task.type === "routine" && task.metadata?.minimum ? `<small class="practice-minimum">${t("Минимум:")} ${escapeHtml(task.metadata.minimum)}</small>` : ""}${state === "done" && task.completion_mode === "minimum" ? `<small class="minimum-note">${t("Выполнен минимум")}</small>` : ""}${state === "done" && task.metadata?.reward ? `<small class="practice-cue">${escapeHtml(task.metadata.reward)}</small>` : ""}${state === "skipped" && task.type === "routine" ? `<label class="skip-reason"><span>${t("Причина пропуска")}</span><select data-skip-reason="${task.id}" data-task-item="${task.id}" aria-label="${t("Причина пропуска")}: ${escapeHtml(task.name)}"><option value="">${t("Не указывать")}</option>${Object.entries(SKIP_REASONS).map(([key, label]) => `<option value="${key}"${task.skip_reason === key ? " selected" : ""}>${label}</option>`).join("")}</select></label>` : ""}</div>
      <div class="task-tail">${state === "pending" && task.type === "routine" && task.metadata?.minimum ? `<button class="minimum-button" data-task-item="${task.id}" data-task-state="done" data-task-current="pending" data-completion-mode="minimum" title="${escapeHtml(task.metadata.minimum)}">${t("Минимум")}</button>` : ""}<button class="mini-button" data-edit-item="${task.id}" title="${t("Редактировать")}" aria-label="${t("Редактировать")}">${iconSvg("edit")}</button>${state === "pending" ? `<button class="mini-button task-skip" data-task-item="${task.id}" data-task-state="skipped" data-task-current="pending" title="${t("Пропустить")}" aria-label="${t("Пропустить")}">${iconSvg("minusCircle")}</button>` : ""}<button class="mini-button danger task-delete" data-delete-task="${task.id}" title="${t("Удалить навсегда")}" aria-label="${escapeHtml(t("Удалить шаг «{0}» навсегда", task.name))}">${iconSvg("trash")}</button><span class="type-badge ${state === "skipped" ? "skipped" : task.overdue ? "overdue" : task.type}">${state === "skipped" ? t("Пропущено") : task.overdue ? t("Просрочено") : LABELS[task.type]}</span></div>
    </article>`;
  }).join("") : emptyState(tasks.length ? t("На это время действий нет") : t("На сегодня ничего не запланировано"), `<button class="quiet-button" data-open-item data-default-type="action">${t("Добавить действие")}</button>`);
}

let taskDrag = null;
let taskOrderSaving = false;

function mergeVisibleTaskOrder(tasks, ids) {
  const byId = new Map(tasks.map(task => [task.id, task]));
  if (new Set(ids).size !== ids.length || ids.some(id => !byId.has(id))) throw new Error(t("Неверный порядок шагов"));
  const selected = new Set(ids);
  let index = 0;
  return tasks.map(task => selected.has(task.id) ? byId.get(ids[index++]) : task);
}

async function saveTaskOrder(ids, focusId = null) {
  if (taskOrderSaving || !state.dashboard) return;
  const dashboard = state.dashboard;
  const previous = dashboard.tasks;
  const next = mergeVisibleTaskOrder(previous, ids);
  if (next.every((task, index) => task.id === previous[index].id)) return;
  const date = byId("active-date").value;
  taskOrderSaving = true;
  dashboard.tasks = next;
  renderTasks();
  const list = byId("task-list");
  list.inert = true;
  list.setAttribute("aria-busy", "true");
  try {
    await api("/api/tasks/order", { method: "POST", body: JSON.stringify({ date, item_ids: next.map(task => task.id) }) });
    showToast(t("Порядок на день сохранён"));
    await refreshAfterSave();
  } catch (error) {
    if (state.dashboard === dashboard) { dashboard.tasks = previous; renderTasks(); }
    handleError(error);
  } finally {
    taskOrderSaving = false;
    list.inert = false;
    list.removeAttribute("aria-busy");
    if (focusId && state.view === "today" && byId("active-date").value === date && document.activeElement === document.body) {
      document.querySelector(`[data-drag-task="${focusId}"]`)?.focus({ preventScroll: true });
    }
  }
}

function visibleTaskIds() {
  return [...byId("task-list").querySelectorAll("[data-task-row]")].map(row => Number(row.dataset.taskRow));
}

function positionDraggedTask() {
  if (!taskDrag?.moved) return;
  const rows = [...byId("task-list").querySelectorAll("[data-task-row]")].filter(row => row !== taskDrag.row);
  const before = rows.find(row => { const rect = row.getBoundingClientRect(); return taskDrag.y < rect.top + rect.height / 2; });
  if (taskDrag.row.nextElementSibling !== (before || null)) {
    byId("task-list").insertBefore(taskDrag.row, before || null);
    // Moving a node can release pointer capture; reacquire it after the DOM move.
    taskDrag.handle.setPointerCapture(taskDrag.pointerId);
  }
}

function scrollTaskDrag() {
  if (!taskDrag?.moved) return;
  const y = taskDrag.y;
  const bottom = window.innerHeight - 80;
  const speed = y < 100 ? -Math.min(20, (100 - y) / 3) : y > bottom ? Math.min(20, (y - bottom) / 3) : 0;
  if (speed) { window.scrollBy(0, speed); positionDraggedTask(); }
  taskDrag.frame = requestAnimationFrame(scrollTaskDrag);
}

function finishTaskDrag(cancelled = false) {
  if (!taskDrag) return;
  const drag = taskDrag;
  taskDrag = null;
  cancelAnimationFrame(drag.frame);
  drag.row.classList.remove("task-dragging");
  document.body.classList.remove("task-drag-active");
  if (drag.handle.hasPointerCapture(drag.pointerId)) drag.handle.releasePointerCapture(drag.pointerId);
  if (cancelled || byId("active-date").value !== drag.date || state.taskFilter !== drag.filter) { renderTasks(); return; }
  if (drag.moved) saveTaskOrder(visibleTaskIds()).catch(handleError);
}

function wireTaskReordering() {
  const list = byId("task-list");
  list.addEventListener("pointerdown", event => {
    const handle = event.target.closest("[data-drag-task]");
    if (!handle || event.button !== 0 || taskOrderSaving || taskDrag || list.inert) return;
    const row = handle.closest("[data-task-row]");
    event.preventDefault();
    handle.focus({ preventScroll: true });
    handle.setPointerCapture(event.pointerId);
    taskDrag = { handle, row, pointerId: event.pointerId, startY: event.clientY, y: event.clientY, moved: false, date: byId("active-date").value, filter: state.taskFilter };
  });
  list.addEventListener("pointermove", event => {
    if (!taskDrag || event.pointerId !== taskDrag.pointerId) return;
    taskDrag.y = event.clientY;
    if (!taskDrag.moved && Math.abs(event.clientY - taskDrag.startY) < 5) return;
    if (!taskDrag.moved) {
      taskDrag.moved = true;
      taskDrag.row.classList.add("task-dragging");
      document.body.classList.add("task-drag-active");
      taskDrag.frame = requestAnimationFrame(scrollTaskDrag);
    }
    positionDraggedTask();
  });
  list.addEventListener("pointerup", event => { if (taskDrag?.pointerId === event.pointerId) finishTaskDrag(); });
  list.addEventListener("pointercancel", () => finishTaskDrag(true));
  list.addEventListener("lostpointercapture", () => {
    if (taskDrag && !taskDrag.handle.hasPointerCapture(taskDrag.pointerId)) finishTaskDrag(true);
  });
  list.addEventListener("keydown", event => {
    if (event.key === "Escape" && taskDrag) { event.preventDefault(); finishTaskDrag(true); return; }
    const handle = event.target.closest("[data-drag-task]");
    if (!handle || taskOrderSaving || !["ArrowUp", "ArrowDown", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const ids = visibleTaskIds();
    const id = Number(handle.dataset.dragTask);
    const index = ids.indexOf(id);
    if (index < 0) return;
    const target = event.key === "Home" ? 0 : event.key === "End" ? ids.length - 1 : Math.max(0, Math.min(ids.length - 1, index + (event.key === "ArrowUp" ? -1 : 1)));
    ids.splice(index, 1); ids.splice(target, 0, id);
    saveTaskOrder(ids, id).catch(handleError);
  });
  window.addEventListener("blur", () => finishTaskDrag(true));
}

function renderJournal() {
  if (!state.dashboard) return;
  const visibleLogs = state.dashboard.logs.filter((log) => !TASK_STATE_LOG_TYPES.has(log.type));
  const filtered = state.logFilter === "all" ? visibleLogs : visibleLogs.filter((log) => state.logFilter === "evidence" ? log.metadata?.kind === "evidence" : log.type === state.logFilter);
  byId("journal-list").innerHTML = filtered.length ? filtered.map((log) => renderLogRow(log)).join("") : emptyState(t("Записей за этот день нет"), `<button class="quiet-button" data-open-log>${t("Добавить запись")}</button>`);
}

let dashboardRequest = 0;
async function loadDashboard() {
  const request = ++dashboardRequest;
  const selected = byId("active-date").value || localToday();
  const panels = [byId("view-today"), byId("view-journal")];
  panels.forEach((panel) => panel.setAttribute("aria-busy", "true"));
  try {
    const payload = await api(`/api/dashboard?date=${encodeURIComponent(selected)}`);
    if (request !== dashboardRequest || selected !== byId("active-date").value) return;
    panels.forEach((panel) => { panel.inert = false; });
    renderDashboard(payload);
    updateDateHeader();
    byId("connection-notice").classList.add("hidden");
    await loadRecentInputs(selected);
  } catch (error) {
    if (request !== dashboardRequest) return;
    if (state.dashboard?.date !== selected) panels.forEach((panel) => { panel.inert = true; });
    showConnectionNotice(error.message);
    throw error;
  } finally {
    if (request === dashboardRequest) panels.forEach((panel) => panel.removeAttribute("aria-busy"));
  }
}

let recentRequest = 0;
async function loadRecentInputs(endDate = localToday()) {
  const request = ++recentRequest;
  const encodedDate = encodeURIComponent(endDate);
  const [nutrition, workouts] = await Promise.all([
    api(`/api/logs?type=nutrition&to=${encodedDate}&limit=12`),
    api(`/api/logs?type=workout_set&to=${encodedDate}&limit=30`),
  ]);
  if (request !== recentRequest) return;
  state.recentNutrition = nutrition;
  state.recentWorkouts = workouts;
}

let libraryRequest = 0;
async function loadLibrary() {
  const request = ++libraryRequest;
  const status = state.systemStatus;
  const items = await api(`/api/items?status=${status}`);
  if (request !== libraryRequest || status !== state.systemStatus) return;
  state.libraryItems = items;
  renderLibrary();
  await loadBackups();
}

async function loadBackups() {
  state.backups = await api("/api/backups");
  renderBackups();
}

function renderBackups() {
  const backups = state.backups;
  const latest = backups[0];
  byId("backup-status").textContent = latest ? `${t("Последняя:")} ${BACKUP_LABELS[latest.kind] || t("Копия")} · ${formatDateTime(latest.created_at)}` : t("Резервных копий пока нет");
  byId("backup-count").textContent = backups.length ? countLabel(backups.length, t("копия"), t("копии"), t("копий")) : "";
  byId("backup-list").innerHTML = backups.length ? backups.map((backup) => `
    <article class="backup-row">
      <div class="backup-copy"><strong>${escapeHtml(formatDateTime(backup.created_at))}</strong><span>${escapeHtml(BACKUP_LABELS[backup.kind] || t("Копия"))} · ${escapeHtml(formatBytes(backup.size))}</span></div>
      <div class="row-actions">
        <a class="mini-button" href="/api/backups/${encodeURIComponent(backup.name)}" download title="${t("Скачать")}" aria-label="${t("Скачать резервную копию")}">${iconSvg("download")}</a>
        <button class="mini-button danger" data-restore-backup="${escapeHtml(backup.name)}" title="${t("Восстановить")}" aria-label="${t("Восстановить резервную копию")}">${iconSvg("restore")}</button>
      </div>
    </article>`).join("") : emptyState(t("Копий пока нет"), `<button class="quiet-button" data-create-backup>${t("Создать копию")}</button>`);
}

function renderLibrary() {
  const query = byId("library-search").value.trim().toLocaleLowerCase("ru");
  const type = byId("library-type").value;
  const items = state.libraryItems.filter((item) => {
    if (state.systemStatus === "active" && item.type === "book") return false;
    return (type === "all" || item.type === type) && (!query || `${item.name} ${item.notes || ""}`.toLocaleLowerCase("ru").includes(query));
  });
  byId("library-list").innerHTML = items.length ? items.map((item) => `
    <article class="library-row" data-item-id="${item.id}">
      <span class="item-symbol ${item.type}">${iconSvg(ITEM_ICONS[item.type] || "note")}</span>
      <div class="row-copy"><strong>${escapeHtml(item.name)}</strong><span>${escapeHtml(libraryItemDescription(item))}</span></div>
      <span class="type-badge ${item.type}">${escapeHtml(item.type === "food" && item.metadata?.nutrition_basis === "serving" ? t("Блюдо") : LABELS[item.type])}</span>
      <div class="row-actions">
        ${state.systemStatus === "active" ? `<button class="mini-button" data-edit-item="${item.id}" title="${t("Редактировать")}" aria-label="${t("Редактировать")}">${iconSvg("edit")}</button><button class="mini-button danger" data-archive-item="${item.id}" title="${t("Архивировать")}" aria-label="${t("Архивировать")}">${iconSvg("archive")}</button>` : `<button class="mini-button" data-restore-item="${item.id}" title="${t("Восстановить")}" aria-label="${t("Восстановить")}">${iconSvg("restore")}</button>`}
      </div>
    </article>`).join("") : emptyState(state.systemStatus === "archived" ? t("Архив пуст") : t("Ничего не найдено"), state.systemStatus === "active" ? `<button class="quiet-button" data-open-item>${t("Создать")}</button>` : "");
}

function libraryItemDescription(item) {
  if (item.type === "book") return [item.metadata?.author, t("Книга"), LABELS[item.area]].filter(Boolean).join(" · ");
  if (item.type === "action") {
    const goal = state.dashboard?.goals?.find((entry) => entry.id === item.metadata?.goal_id);
    return [goal?.name, item.start_date ? formatDate(item.start_date, { day: "numeric", month: "short", year: "numeric" }) : t("Без даты"), LABELS[item.area]].filter(Boolean).join(" · ");
  }
  if (item.type === "food") {
    const serving = item.metadata?.nutrition_basis === "serving";
    const calories = serving ? item.metadata?.calories_per_serving : item.metadata?.calories_per_100g;
    return [serving ? t("Блюдо") : t("Продукт"), calories !== undefined ? `${formatNumber(calories)} ${t("ккал")} ${serving ? `· ${item.metadata?.serving_label || t("порция")}` : t("на 100 г")}` : "", LABELS[item.area]].filter(Boolean).join(" · ");
  }
  const base = scheduleLabel(item) || LABELS[item.area] || LABELS[item.type] || "";
  const target = item.target_value ? `${formatNumber(item.target_value)} ${item.target_unit || ""}`.trim() : "";
  const role = item.type === "goal" && item.metadata?.primary ? t("Главный фокус") : "";
  return [base, target, role].filter(Boolean).join(" · ");
}

let booksRequest = 0;
async function loadBooks() {
  const request = ++booksRequest;
  const payload = await api("/api/books");
  if (request !== booksRequest) return;
  state.books = payload.books;
  state.bookSummary = payload.summary;
  renderBooks();
}

function updateReadingProgress() {
  const form = byId("log-form");
  const note = byId("reading-progress");
  const saveOption = byId("save-book-option");
  if (form.dataset.type !== "reading") {
    note.classList.add("hidden");
    saveOption.classList.add("hidden");
    return;
  }
  const bookId = Number(form.elements.reading_item_id.value || 0);
  saveOption.classList.toggle("hidden", Boolean(form.elements.id.value) || Boolean(bookId));
  const book = state.books.find((entry) => entry.id === bookId);
  if (!book) {
    note.classList.add("hidden");
    return;
  }
  const originalPages = Number(form.dataset.readingOriginalPages || 0);
  const originalBookId = Number(form.dataset.readingOriginalBookId || 0);
  const base = Math.max(0, Number(book.pages_read || 0) - (originalBookId === bookId ? originalPages : 0));
  const entered = Number(form.elements.pages.value || 0);
  const after = base + (Number.isFinite(entered) ? entered : 0);
  const total = Number(book.total_pages || 0);
  const currentText = total ? `${formatNumber(base)} ${t("из")} ${formatNumber(total)} ${t("стр.")}` : `${formatNumber(base)} ${t("стр.")}`;
  const afterText = total
    ? `${formatNumber(after)} ${t("из")} ${formatNumber(total)} ${t("стр. ·")} ${Math.min(Math.round(after / total * 100), 100)}%`
    : `${formatNumber(after)} ${t("стр.")}`;
  note.textContent = entered > 0 ? `${t("Сейчас:")} ${currentText} ${t("После записи:")} ${afterText}` : `${t("Сейчас:")} ${currentText}`;
  note.classList.remove("hidden");
}

function renderBooks() {
  const query = byId("book-search").value.trim().toLocaleLowerCase("ru");
  const books = state.books.filter((book) => {
    const statusMatches = state.bookFilter === "all" || book.reading_status === state.bookFilter;
    const searchMatches = !query || `${book.name} ${book.author} ${book.notes || ""}`.toLocaleLowerCase("ru").includes(query);
    return statusMatches && searchMatches;
  });
  const summary = state.bookSummary;
  byId("book-summary").innerHTML = [
    [t("Всего"), summary.total || 0], [t("Начато"), summary.started || 0], [t("В процессе"), summary.progress || 0], [t("Завершено"), summary.done || 0],
  ].map(([label, value]) => `<div class="book-stat"><span>${label}</span><strong>${value}</strong></div>`).join("");
  byId("book-list").innerHTML = books.length ? books.map((book) => {
    const progress = book.progress ?? 0;
    const progressBar = book.total_pages ? `<div class="progress-track" aria-label="${t("Прогресс")} ${progress}%"><span style="width:${progress}%"></span></div>` : "";
    const pagesRead = formatNumber(book.pages_read);
    const totalPages = formatNumber(book.total_pages);
    const progressText = book.total_pages ? `${pagesRead} ${t("из")} ${totalPages} ${t("стр.")}` : book.pages_read ? `${pagesRead} ${t("стр. прочитано")}` : t("Чтение ещё не записывалось");
    const lastRead = book.last_read ? ` · ${formatDate(book.last_read, { day: "numeric", month: "short" })}` : "";
    return `<article class="book-row" data-item-id="${book.id}">
      <span class="item-symbol book-symbol">${iconSvg("book")}</span>
      <div class="book-copy"><strong>${escapeHtml(book.name)}</strong><span>${escapeHtml(book.author || t("Автор не указан"))}${lastRead}</span></div>
      <div class="book-progress ${book.total_pages ? "" : "without-total"}">${progressBar}<small>${escapeHtml(progressText)}</small></div>
      <select class="book-status-select" data-book-status="${book.id}" aria-label="${t("Статус книги")} ${escapeHtml(book.name)}">${Object.entries(BOOK_STATUS_LABELS).map(([value, label]) => `<option value="${value}" ${book.reading_status === value ? "selected" : ""}>${label}</option>`).join("")}</select>
      <div class="book-actions">
        <button class="mini-button" data-read-book="${book.id}" title="${t("Записать чтение")}" aria-label="${t("Записать чтение")}">${iconSvg("plus")}</button>
        <button class="mini-button" data-edit-item="${book.id}" title="${t("Редактировать")}" aria-label="${t("Редактировать")}">${iconSvg("edit")}</button>
        <button class="mini-button danger" data-archive-item="${book.id}" title="${t("Архивировать")}" aria-label="${t("Архивировать")}">${iconSvg("archive")}</button>
      </div>
    </article>`;
  }).join("") : emptyState(t("Книг с таким статусом нет"), `<button class="quiet-button" data-open-item data-default-type="book">${t("Добавить книгу")}</button>`);
}

async function loadInsights() {
  state.insights = await api("/api/insights?days=7");
  renderInsights();
}

function renderInsights() {
  const days = state.insights.days;
  const training = state.insights.training_summary || {};
  const nutrition = state.insights.nutrition_summary || {};
  const checkins = state.insights.checkin_summary || {};
  const growth = state.insights.growth_summary || {};
  byId("review-summary").innerHTML = [
    [t("Шаги за 7 дней"), days.reduce((sum, day) => sum + day.done, 0), t("Выполненные действия")],
    [t("Из них минимум"), growth.minimum_done || 0, t("Сокращённый объём")],
    [t("Результаты"), (growth.evidence || []).length, t("Подтверждения за 7 дней")],
    [t("Привычки"), growth.practice_count || 0, t("Активные")],
  ].map(([label, value, detail]) => `<div class="review-stat"><span>${label}</span><strong>${value}</strong><small>${detail}</small></div>`).join("");

  const today = localToday();
  byId("rhythm-chart").innerHTML = days.map((day) => {
    const height = day.score === null ? Math.min(day.logs * 12, 40) : Math.max(day.score, 3);
    const title = day.score === null ? countLabel(day.logs, t("запись"), t("записи"), t("записей")) : `${day.score}%`;
    return `<div class="bar-column ${day.date === today ? "today" : ""}" title="${escapeHtml(title)}"><div class="bar-track"><div class="bar-fill" style="height:${height}%"></div></div><span>${formatDate(day.date, { weekday: "short" }).replace(".", "")}</span></div>`;
  }).join("");
  drawWeightChart(state.insights.weights);
  renderReviewSignals(state.insights.signals || []);
  renderLatestWeeklyReview(state.insights.weekly_reviews || []);
  renderRoutineStats(state.insights.routine_stats || []);
  renderAdjustments();
  renderStateReview(checkins);
  renderNutritionReview(nutrition);
  renderTrainingReview(training);
}

function renderStateReview(summary) {
  const average = summary.average || {};
  if (!summary.logged_days) {
    byId("state-review").innerHTML = emptyState(t("Отмечайте сон, энергию или настроение, чтобы видеть средние значения"), `<button class="quiet-button" data-open-log="checkin">${t("Отметить состояние")}</button>`);
    return;
  }
  const values = [
    [t("Дней"), summary.logged_days, t("из 7")],
    [t("Сон"), average.sleep_hours == null ? "—" : `${formatNumber(average.sleep_hours)} ${t("ч")}`, t("в среднем")],
    [t("Энергия"), average.energy == null ? "—" : `${formatNumber(average.energy)}/5`, t("в среднем")],
    [t("Настроение"), average.mood == null ? "—" : `${formatNumber(average.mood)}/5`, t("в среднем")],
  ];
  byId("state-review").innerHTML = values.map(([label, value, detail]) => `<div class="state-review-stat"><span>${escapeHtml(label)}</span><strong>${escapeHtml(value)}</strong><small>${escapeHtml(detail)}</small></div>`).join("");
}

function signalActionButton(action) {
  if (!action) return "";
  if (action.kind === "edit_item") return `<button class="quiet-button" data-edit-item="${action.item_id}">${iconSvg("edit")}<span>${escapeHtml(action.label)}</span></button>`;
  if (action.kind === "open_log") return `<button class="quiet-button" data-open-log="${escapeHtml(action.log_type)}">${iconSvg("plus")}<span>${escapeHtml(action.label)}</span></button>`;
  return "";
}

function renderReviewSignals(signals) {
  byId("review-signals").innerHTML = signals.length ? signals.map((signal) => `<article class="review-signal ${escapeHtml(signal.tone || "neutral")}">
    <span class="signal-mark" aria-hidden="true"></span>
    <div class="review-signal-copy"><strong>${escapeHtml(signal.title)}</strong><span>${escapeHtml(signal.detail)}</span></div>
    ${signalActionButton(signal.action)}
  </article>`).join("") : emptyState(t("Данных пока недостаточно для устойчивых наблюдений"));
}

function renderLatestWeeklyReview(reviews) {
  const review = reviews[0];
  const button = byId("open-weekly-review").querySelector("span:last-child");
  const periodRange = currentReviewPeriod();
  const current = reviews.find((entry) => entry.metadata?.period_start === periodRange.start && entry.metadata?.period_end === periodRange.end);
  button.textContent = current ? t("Изменить итог") : t("Подвести итог");
  if (!review) {
    byId("weekly-review-latest").innerHTML = emptyState(t("Зафиксируйте одно решение на следующую неделю"));
    return;
  }
  const metadata = review.metadata || {};
  const points = [
    [t("Сработало"), metadata.worked],
    [t("Мешало"), metadata.obstacle],
    [t("Изменить"), metadata.adjustment],
    [t("Критерий проверки"), metadata.success_signal],
    [t("Результат прошлого изменения"), metadata.experiment_result],
  ].filter(([, value]) => value);
  const displayPeriod = metadata.period_start && metadata.period_end
    ? `${formatDate(metadata.period_start, { day: "numeric", month: "short" })} – ${formatDate(metadata.period_end, { day: "numeric", month: "short" })}`
    : formatDate(review.log_date, { day: "numeric", month: "short" });
  byId("weekly-review-latest").innerHTML = `<strong>${escapeHtml(displayPeriod)}</strong><span>${t("Последнее сохранённое решение")}</span><div class="weekly-review-points">${points.map(([label, value]) => `<div class="weekly-review-point"><span>${label}</span><strong>${escapeHtml(value)}</strong></div>`).join("")}</div>`;
}

function currentReviewPeriod() {
  const days = state.insights?.days || [];
  return { start: days[0]?.date || shiftDate(localToday(), -6), end: days.at(-1)?.date || localToday() };
}

function openWeeklyReviewDialog(review = null) {
  const form = byId("weekly-review-form");
  const period = review?.metadata?.period_start && review?.metadata?.period_end
    ? { start: review.metadata.period_start, end: review.metadata.period_end }
    : currentReviewPeriod();
  if (!review) review = (state.insights?.weekly_reviews || []).find((entry) => entry.metadata?.period_start === period.start && entry.metadata?.period_end === period.end) || null;
  form.reset();
  form.elements.id.value = review?.id || "";
  form.dataset.originalMetadata = JSON.stringify(review?.metadata || {});
  form.elements.period_start.value = period.start;
  form.elements.period_end.value = period.end;
  for (const key of ["worked", "obstacle", "adjustment", "success_signal", "experiment_result"]) form.elements[key].value = review?.metadata?.[key] || "";
  byId("weekly-review-title").textContent = review ? t("Изменить итог недели") : t("Итог недели");
  const days = state.insights?.days || [];
  const livePeriod = currentReviewPeriod();
  const isCurrentPeriod = period.start === livePeriod.start && period.end === livePeriod.end;
  const growth = state.insights?.growth_summary || {};
  byId("weekly-review-summary").innerHTML = [
    [t("Период"), `${formatDate(period.start, { day: "numeric", month: "short" })} – ${formatDate(period.end, { day: "numeric", month: "short" })}`],
    [t("Выполненные действия"), isCurrentPeriod ? days.reduce((sum, day) => sum + day.done, 0) : "—"],
    [t("Результаты"), isCurrentPeriod ? (growth.evidence || []).length : "—"],
    [t("Из них минимум"), isCurrentPeriod ? growth.minimum_done || 0 : "—"],
  ].map(([label, value]) => `<div class="weekly-review-metric"><span>${label}</span><strong>${escapeHtml(value)}</strong></div>`).join("");
  const previous = (state.insights?.weekly_reviews || []).find((entry) => entry.id !== review?.id && entry.log_date <= period.start && entry.metadata?.adjustment);
  byId("weekly-review-previous").textContent = previous ? `${t("Результат прошлого изменения")}: ${previous.metadata.adjustment}${previous.metadata.success_signal ? ` · ${previous.metadata.success_signal}` : ""}` : "";
  byId("weekly-review-submit").querySelector("span:last-child").textContent = review ? t("Сохранить изменения") : t("Сохранить итог");
  byId("weekly-review-dialog").showModal();
  rememberForm(form);
  requestAnimationFrame(() => form.elements.worked.focus());
}

async function submitWeeklyReview(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const data = formDataObject(form);
  const metadata = {
    ...JSON.parse(form.dataset.originalMetadata || "{}"),
    period_start: data.period_start,
    period_end: data.period_end,
    worked: (data.worked || "").trim(),
    obstacle: (data.obstacle || "").trim(),
    adjustment: (data.adjustment || "").trim(),
    success_signal: (data.success_signal || "").trim(),
    experiment_result: (data.experiment_result || "").trim(),
  };
  if (!["worked", "obstacle", "adjustment", "success_signal", "experiment_result"].some((key) => metadata[key])) {
    showToast(t("Добавьте хотя бы один вывод недели"), true);
    form.elements.worked.focus();
    return;
  }
  const notes = [[t("Сработало"), metadata.worked], [t("Мешало"), metadata.obstacle], [t("Изменить"), metadata.adjustment], [t("Критерий проверки"), metadata.success_signal], [t("Результат прошлого изменения"), metadata.experiment_result]]
    .filter(([, value]) => value)
    .map(([label, value]) => `${label}: ${value}`)
    .join("\n");
  const payload = {
    type: "weekly_review",
    title: `${t("Итог недели ·")} ${formatDate(metadata.period_end, { day: "numeric", month: "long" })}`,
    log_date: metadata.period_end,
    item_id: null,
    value: null,
    unit: null,
    notes,
    metadata,
  };
  const id = data.id;
  const button = byId("weekly-review-submit");
  if (!startFormSave(form)) return;
  button.disabled = true;
  button.querySelector("span:last-child").textContent = t("Сохраняю");
  try {
    await api(id ? `/api/logs/${id}` : "/api/logs", { method: id ? "PATCH" : "POST", body: JSON.stringify(payload) });
    byId("weekly-review-dialog").close();
    showToast(id ? t("Итог недели обновлён") : t("Итог недели сохранён"));
    await refreshAfterSave();
  } finally {
    endFormSave(form);
    button.disabled = false;
    button.querySelector("span:last-child").textContent = id ? t("Сохранить изменения") : t("Сохранить итог");
  }
}

function renderNutritionReview(summary) {
  const values = [
    [t("Калории"), "calories", t("ккал")],
    [t("Белок"), "protein", t("г")],
    [t("Жиры"), "fat", t("г")],
    [t("Углеводы"), "carbs", t("г")],
  ];
  byId("nutrition-review").innerHTML = summary.logged_days ? values.map(([label, key, unit]) => {
    const target = Number(summary.target?.[key] || 0);
    const measured = summary.average?.[key] != null;
    const value = measured ? `${formatNumber(summary.average[key])} ${unit}` : "—";
    const detail = measured ? [summary.reported_days?.[key] ? `${summary.reported_days[key]} ${t("дн. с расчётом")}` : "", target ? `${t("ориентир")} ${formatNumber(target)} ${unit}` : t("ориентир не задан")].filter(Boolean).join(" · ") : t("нет расчёта");
    return `<div class="nutrition-review-stat"><span>${label}</span><strong>${value}</strong><small>${detail}</small></div>`;
  }).join("") : emptyState(t("Записывайте питание, чтобы видеть средние значения"));
}

function renderTrainingReview(summary) {
  const exercises = summary.exercises || [];
  byId("training-review").innerHTML = exercises.length ? exercises.map((exercise) => {
    const last = exercise.last || {};
    const lastSet = last.weight !== null && last.weight !== undefined
      ? `${formatNumber(last.weight)} ${t("кг ×")} ${formatNumber(last.reps)}`
      : `${formatNumber(last.reps)} ${t("повт.")}`;
    return `<article class="training-review-row">
      <div class="training-review-copy"><strong>${escapeHtml(exercise.name)}</strong><span>${exercise.sessions} ${t("дн. ·")} ${exercise.sets} ${t("подх. ·")} ${formatNumber(exercise.volume)} ${t("кг")}</span></div>
      <span class="training-review-last">${t("Последний:")} ${escapeHtml(lastSet)} · ${formatDate(last.date, { day: "numeric", month: "short" })}</span>
      <div class="training-review-best"><strong>${exercise.best_estimated_max ? `${formatNumber(exercise.best_estimated_max)} ${t("кг")}` : "—"}</strong><small>${t("расч. максимум")}</small></div>
    </article>`;
  }).join("") : emptyState(t("Добавьте подход, чтобы увидеть историю упражнений"));
}

function renderRoutineStats(stats) {
  byId("routine-stats-list").innerHTML = stats.length ? stats.map((item) => {
    const rate = item.rate ?? 0;
    const details = item.due ? `${item.done} ${t("выполнено ·")}${item.minimum_done ? ` ${t("из них минимум:")} ${item.minimum_done} ·` : ""} ${item.skipped} ${t("пропущено ·")} ${item.missed} ${t("без отметки")}` : t("Пока нет истории");
    const reasons = Object.entries(item.skip_reasons || {}).map(([key, count]) => `${SKIP_REASONS[key] || key}: ${count}`).join(" · ");
    return `<article class="routine-stat-row">
      <span class="item-symbol ${item.type}">${iconSvg(ITEM_ICONS[item.type] || "routine")}</span>
      <div class="routine-stat-copy"><strong>${escapeHtml(item.name)}</strong><span>${escapeHtml(LABELS[item.type])}${reasons ? ` · ${escapeHtml(reasons)}` : ""}</span><button class="text-button" data-edit-item="${item.id}">${t("Изменить условия")}</button></div>
      <div class="routine-stat-progress"><div class="progress-track" aria-label="${t("Выполнение")} ${rate}%"><span style="width:${rate}%"></span></div><small>${escapeHtml(details)}</small></div>
      <strong class="routine-stat-rate">${item.rate === null ? "—" : `${item.rate}%`}</strong>
    </article>`;
  }).join("") : emptyState(t("Добавьте рутину, чтобы видеть стабильность"));
}

function drawWeightChart(weights) {
  const canvas = byId("weight-chart");
  const empty = byId("weight-empty");
  if (!weights.length) {
    canvas.classList.add("hidden");
    empty.classList.remove("hidden");
    empty.textContent = t("Добавьте вес, чтобы увидеть динамику");
    return;
  }
  canvas.classList.remove("hidden");
  empty.classList.add("hidden");
  const rect = canvas.getBoundingClientRect();
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.max(Math.round(rect.width * ratio), 300);
  canvas.height = Math.round(260 * ratio);
  const ctx = canvas.getContext("2d");
  ctx.scale(ratio, ratio);
  const width = canvas.width / ratio;
  const height = 260;
  const padding = { top: 22, right: 18, bottom: 28, left: 38 };
  const values = weights.map((entry) => Number(entry.value));
  let min = Math.min(...values);
  let max = Math.max(...values);
  if (min === max) { min -= 1; max += 1; }
  const x = (index) => padding.left + (weights.length === 1 ? (width - padding.left - padding.right) / 2 : index * (width - padding.left - padding.right) / (weights.length - 1));
  const y = (value) => padding.top + (max - value) * (height - padding.top - padding.bottom) / (max - min);
  const colors = getComputedStyle(document.documentElement);
  ctx.strokeStyle = colors.getPropertyValue("--line").trim();
  ctx.lineWidth = 1;
  ctx.fillStyle = colors.getPropertyValue("--muted").trim();
  ctx.font = "11px system-ui";
  for (let line = 0; line < 3; line += 1) {
    const value = max - line * (max - min) / 2;
    const lineY = y(value);
    ctx.beginPath(); ctx.moveTo(padding.left, lineY); ctx.lineTo(width - padding.right, lineY); ctx.stroke();
    ctx.fillText(formatNumber(Math.round(value * 10) / 10), 2, lineY + 4);
  }
  ctx.strokeStyle = colors.getPropertyValue("--forest").trim();
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  weights.forEach((entry, index) => index ? ctx.lineTo(x(index), y(Number(entry.value))) : ctx.moveTo(x(index), y(Number(entry.value))));
  ctx.stroke();
  ctx.fillStyle = colors.getPropertyValue("--forest").trim();
  weights.forEach((entry, index) => { ctx.beginPath(); ctx.arc(x(index), y(Number(entry.value)), 3.5, 0, Math.PI * 2); ctx.fill(); });
  ctx.fillStyle = colors.getPropertyValue("--muted").trim();
  ctx.fillText(formatDate(weights[0].log_date, { day: "numeric", month: "short" }), padding.left, height - 5);
  if (weights.length > 1) {
    const label = formatDate(weights.at(-1).log_date, { day: "numeric", month: "short" });
    ctx.fillText(label, width - padding.right - ctx.measureText(label).width, height - 5);
  }
}

function updateDateHeader() {
  const selected = ["today", "journal"].includes(state.view) ? byId("active-date").value : localToday();
  byId("date-eyebrow").textContent = selected === localToday() ? formatDate(selected) : formatDate(selected, { weekday: "long", day: "numeric", month: "long", year: "numeric" });
  byId("go-today").classList.toggle("hidden", selected === localToday());
}

function openSearchDialog() {
  const dialog = byId("search-dialog");
  const input = byId("global-search-input");
  clearTimeout(searchTimer);
  searchRequest += 1;
  input.value = "";
  state.searchResults = [];
  byId("search-results").innerHTML = "";
  byId("search-results").removeAttribute("aria-busy");
  dialog.showModal();
  requestAnimationFrame(() => input.focus());
}

function searchResultDetail(result) {
  if (result.kind === "log") {
    return [LABELS[result.type] || result.type, formatDate(result.log_date, { day: "numeric", month: "long", year: "numeric" }), result.item_name].filter(Boolean).join(" · ");
  }
  const archived = result.status === "archived" ? t("Архив") : "";
  const subtype = result.type === "food" && result.metadata?.nutrition_basis === "serving" ? t("Блюдо") : LABELS[result.type] || result.type;
  return [subtype, LABELS[result.area], archived].filter(Boolean).join(" · ");
}

function renderSearchResults(query) {
  const container = byId("search-results");
  if (query.trim().length < 2) {
    container.innerHTML = "";
    return;
  }
  if (!state.searchResults.length) {
    container.innerHTML = emptyState(t("Ничего не найдено"));
    return;
  }
  container.innerHTML = state.searchResults.map((result, index) => {
    const icon = result.kind === "log" ? (LOG_ICONS[result.type] || "note") : (ITEM_ICONS[result.type] || "note");
    const snippet = (result.notes || "").replace(/\s+/g, " ").trim();
    return `<button class="search-result-row" type="button" data-search-result="${index}">
      <span class="search-result-icon">${iconSvg(icon)}</span>
      <span class="search-result-copy"><strong>${escapeHtml(result.title)}</strong><small>${escapeHtml(searchResultDetail(result))}</small>${snippet ? `<span>${escapeHtml(snippet)}</span>` : ""}</span>
      <span class="search-result-arrow">${iconSvg("chevronRight")}</span>
    </button>`;
  }).join("");
}

let searchTimer = null;
let searchRequest = 0;

async function runSearch(query) {
  const request = ++searchRequest;
  const container = byId("search-results");
  if (query.trim().length < 2) {
    state.searchResults = [];
    container.removeAttribute("aria-busy");
    renderSearchResults(query);
    return;
  }
  container.setAttribute("aria-busy", "true");
  try {
    const payload = await api(`/api/search?q=${encodeURIComponent(query.trim())}&limit=40`);
    if (request !== searchRequest) return;
    state.searchResults = payload.results || [];
    renderSearchResults(query);
  } catch (error) {
    if (request !== searchRequest) return;
    state.searchResults = [];
    container.innerHTML = emptyState(error.message);
  } finally {
    if (request === searchRequest) container.removeAttribute("aria-busy");
  }
}

function setSystemStatus(status) {
  state.systemStatus = status;
  document.querySelectorAll("[data-system-status]").forEach((item) => {
    const active = item.dataset.systemStatus === status;
    item.classList.toggle("active", active);
    item.setAttribute("aria-selected", String(active));
    item.tabIndex = active ? 0 : -1;
  });
}

function flashLocated(selector) {
  requestAnimationFrame(() => {
    const target = document.querySelector(selector);
    if (!target) return;
    target.scrollIntoView({ behavior: "smooth", block: "center" });
    target.classList.add("located-result");
    setTimeout(() => target.classList.remove("located-result"), 1400);
  });
}

async function openSearchResult(result) {
  byId("search-dialog").close();
  if (result.kind === "log") {
    byId("active-date").value = result.log_date;
    state.logFilter = "all";
    document.querySelectorAll("[data-log-filter]").forEach((item) => item.classList.toggle("active", item.dataset.logFilter === "all"));
    switchView("journal");
    await loadDashboard();
    flashLocated(`[data-log-id="${result.id}"]`);
    return;
  }
  if (result.type === "book" && result.status === "active") {
    state.bookFilter = "all";
    byId("book-search").value = result.title;
    switchView("books");
    await loadBooks();
    flashLocated(`[data-item-id="${result.id}"]`);
    return;
  }
  setSystemStatus(result.status === "archived" ? "archived" : "active");
  byId("library-type").value = result.type === "book" ? "all" : result.type;
  byId("library-search").value = result.title;
  switchView("system");
  await loadLibrary();
  flashLocated(`[data-item-id="${result.id}"]`);
}

function switchView(view) {
  if (["today", "path"].includes(view) && byId("active-date").value !== localToday()) {
    byId("active-date").value = localToday();
    loadDashboard().catch(handleError);
  }
  state.view = view;
  document.querySelectorAll("[data-view-panel]").forEach((panel) => panel.classList.toggle("active-view", panel.dataset.viewPanel === view));
  document.querySelectorAll("[data-view]").forEach((button) => {
    const active = button.dataset.view === view;
    button.classList.toggle("active", active);
    if (active) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  });
  byId("view-title").textContent = { today: t("Сегодня"), path: t("План"), journal: t("Журнал"), review: t("Обзор"), books: t("Книги"), system: t("Настройка") }[view];
  updateDateHeader();
  byId("date-controls").classList.toggle("hidden", ["review", "books", "system", "path"].includes(view));
  const mobileAdd = byId("mobile-add");
  mobileAdd.classList.toggle("hidden", view === "review");
  delete mobileAdd.dataset.openCapture;
  delete mobileAdd.dataset.openLog;
  delete mobileAdd.dataset.openItem;
  delete mobileAdd.dataset.defaultType;
  if (view === "books" || view === "system") {
    mobileAdd.dataset.openItem = "";
    mobileAdd.dataset.defaultType = view === "books" ? "book" : "goal";
    mobileAdd.setAttribute("aria-label", view === "books" ? t("Добавить книгу") : t("Добавить в настройку"));
  } else {
    mobileAdd.dataset.openCapture = "";
    mobileAdd.setAttribute("aria-label", t("Добавить"));
  }
  if (view === "review") loadInsights().catch(handleError);
  if (view === "books") loadBooks().catch(handleError);
  if (view === "system") loadLibrary().catch(handleError);
  window.scrollTo({ top: 0, behavior: "auto" });
}

const LOG_TYPE_OPTIONS = [
  ["action", t("Действие"), "check"], ["checkin", t("Состояние"), "activity"], ["note", t("Заметка"), "note"], ["nutrition", t("Питание"), "utensils"], ["workout_set", t("Подход"), "dumbbell"], ["weight", t("Вес"), "scale"], ["reading", t("Чтение"), "book"],
];

const LOG_TYPE_TITLES = {
  checkin: t("Отметить состояние"),
  note: t("Новая заметка"),
  nutrition: t("Добавить питание"),
  workout_set: t("Записать подход"),
  weight: t("Записать вес"),
  reading: t("Добавить чтение"),
};

const ITEM_FORM_CONFIG = {
  goal: { noun: t("цель"), name: t("Название цели"), target: t("Результат"), notes: t("Описание"), area: "growth" },
  action: { noun: t("действие"), name: t("Что нужно сделать?"), notes: t("Комментарий"), area: "growth" },
  routine: { noun: t("привычку"), name: t("Название привычки"), target: t("Количество"), notes: t("Комментарий"), area: "growth" },
  supplement: { noun: t("добавку"), name: t("Название добавки"), target: t("Доза"), notes: t("Комментарий"), area: "body" },
  exercise: { noun: t("упражнение"), name: t("Название упражнения"), notes: t("Техника или комментарий"), area: "body" },
  food: { noun: t("продукт или блюдо"), name: t("Название продукта или блюда"), notes: t("Комментарий"), area: "body" },
  book: { noun: t("книгу"), name: t("Название книги"), notes: t("Заметка"), area: "growth" },
};

function buildLogTypePicker() {
  byId("log-type-picker").innerHTML = LOG_TYPE_OPTIONS.map(([value, label, icon]) => `<button type="button" role="radio" aria-checked="false" class="type-option" data-log-type="${value}" title="${label}" aria-label="${label}">${iconSvg(icon)}<span>${label}</span></button>`).join("");
}

function setBlockEnabled(block, enabled) {
  block.classList.toggle("hidden", !enabled);
  block.querySelectorAll("input, select, textarea, button").forEach((control) => { control.disabled = !enabled; });
}

function setLogType(type, { focus = true } = {}) {
  const form = byId("log-form");
  const wasClean = !isFormDirty(form);
  if (!LOG_TYPE_TITLES[type]) type = "note";
  form.dataset.type = type;
  document.querySelectorAll("#log-type-picker [data-log-type]").forEach((button) => {
    const active = button.dataset.logType === type;
    button.classList.toggle("active", active);
    button.setAttribute("aria-checked", String(active));
  });
  document.querySelectorAll("[data-log-section]").forEach((section) => setBlockEnabled(section, section.dataset.logSection === type));
  byId("log-dialog-title").textContent = form.elements.id.value ? t("Редактировать запись") : LOG_TYPE_TITLES[type];
  byId("log-save-again").classList.toggle("hidden", type !== "workout_set" || Boolean(form.elements.id.value));
  fillLogItemSelect(type, logItemSelect(type)?.value || "");
  if (type === "nutrition") updateNutritionCalculation();
  if (type === "reading") updateReadingProgress();
  renderRecentNutrition();
  updateWorkoutRepeat();
  if (wasClean && form.dataset.initialValues) rememberForm(form);
  if (focus) requestAnimationFrame(() => primaryLogInput(type)?.focus());
}

function primaryLogInput(type) {
  return byId("log-form").elements[{ checkin: "sleep_hours", note: "note_body", weight: "weight_value", nutrition: "nutrition_title", workout_set: "workout_title", reading: "reading_title" }[type]];
}

function logItemSelect(type) {
  return byId("log-form").elements[{ nutrition: "nutrition_item_id", workout_set: "workout_item_id", reading: "reading_item_id" }[type]] || null;
}

function fillLogItemSelect(type, current = "") {
  const wanted = { nutrition: "food", workout_set: "exercise", reading: "book" }[type];
  const select = logItemSelect(type);
  if (!select || !wanted) return;
  const items = (state.dashboard?.items || []).filter((item) => item.type === wanted);
  const linked = knownItems().find((item) => item.id === Number(current) && item.type === wanted);
  if (linked && !items.some((item) => item.id === linked.id)) items.push(linked);
  const optionLabel = (item) => `${item.name}${item.status === "archived" ? t(" · Архив") : ""}`;
  if (type === "nutrition") {
    const products = items.filter((item) => item.metadata?.nutrition_basis !== "serving");
    const meals = items.filter((item) => item.metadata?.nutrition_basis === "serving");
    const group = (label, entries) => entries.length ? `<optgroup label="${label}">${entries.map((item) => `<option value="${item.id}">${escapeHtml(optionLabel(item))}</option>`).join("")}</optgroup>` : "";
    select.innerHTML = `<option value="">${t("Не выбирать")}</option>` + group(t("Блюда"), meals) + group(t("Продукты"), products);
  } else {
    select.innerHTML = `<option value="">${t("Не выбирать")}</option>` + items.map((item) => `<option value="${item.id}">${escapeHtml(optionLabel(item))}</option>`).join("");
  }
  select.value = current || "";
}

function selectedLibraryItem(select) {
  const id = Number(select?.value || 0);
  return knownItems().find((item) => item.id === id) || null;
}

function syncLinkedTitle(type) {
  const form = byId("log-form");
  const select = logItemSelect(type);
  const item = selectedLibraryItem(select);
  const title = form.elements[{ nutrition: "nutrition_title", workout_set: "workout_title", reading: "reading_title" }[type]];
  if (item && title) title.value = item.name;
  if (type === "nutrition") updateNutritionCalculation();
  if (type === "workout_set") updateWorkoutRepeat();
}

function recentNutritionEntries() {
  const seen = new Set();
  return state.recentNutrition.filter((log) => {
    const quantity = log.metadata.servings ?? log.metadata.amount_g ?? "";
    const key = log.item_id ? `item:${log.item_id}:${quantity}` : `manual:${log.title}:${quantity}:${log.metadata.calories ?? ""}`;
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  }).slice(0, 4);
}

function renderRecentNutrition() {
  const wrapper = byId("nutrition-recent");
  const entries = recentNutritionEntries();
  const visible = byId("log-form").dataset.type === "nutrition" && !byId("log-form").elements.id.value && entries.length;
  wrapper.classList.toggle("hidden", !visible);
  byId("nutrition-recent-list").innerHTML = entries.map((log) => {
    const quantity = log.metadata.servings !== undefined
      ? `${formatNumber(log.metadata.servings)} ${escapeNutritionUnit(log.metadata.serving_label, log.metadata.servings)}`
      : log.metadata.amount_g !== undefined ? `${formatNumber(log.metadata.amount_g)} ${t("г")}` : "";
    const details = [quantity, log.metadata.calories !== undefined ? `${formatNumber(log.metadata.calories)} ${t("ккал")}` : ""].filter(Boolean).join(" · ");
    return `<button class="quick-entry-option" type="button" data-repeat-nutrition="${log.id}"><strong>${escapeHtml(log.item_name || log.title)}</strong><small>${escapeHtml(details || formatDate(log.log_date, { day: "numeric", month: "short" }))}</small></button>`;
  }).join("");
}

function repeatNutrition(log) {
  const form = byId("log-form");
  fillLogItemSelect("nutrition", log.item_id);
  form.elements.nutrition_title.value = log.title || log.item_name || "";
  form.dataset.nutritionBasis = log.metadata.servings !== undefined ? "serving" : "100g";
  form.dataset.servingLabel = log.metadata.serving_label || t("порция");
  form.elements.nutrition_quantity.value = log.metadata.servings ?? log.metadata.amount_g ?? "";
  for (const key of ["calories", "protein", "fat", "carbs"]) form.elements[key].value = log.metadata[key] ?? "";
  form.elements.nutrition_notes.value = "";
  captureNutritionSnapshot();
  updateNutritionInputMode();
  if (log.item_id && (log.metadata.servings !== undefined || log.metadata.amount_g !== undefined)) updateNutritionCalculation();
  else {
    const note = byId("nutrition-calculation");
    const quantity = log.metadata.servings !== undefined ? `${formatNumber(log.metadata.servings)} ${escapeNutritionUnit(log.metadata.serving_label, log.metadata.servings)}` : log.metadata.amount_g !== undefined ? `${formatNumber(log.metadata.amount_g)} ${t("г")}` : "";
    note.textContent = [quantity, log.metadata.calories !== undefined ? `${formatNumber(log.metadata.calories)} ${t("ккал")}` : ""].filter(Boolean).join(" · ");
    note.classList.toggle("hidden", !note.textContent);
  }
  form.elements.nutrition_quantity.focus();
}

function selectedNutritionBasis() {
  const form = byId("log-form");
  const snapshot = JSON.parse(form.dataset.nutritionSnapshot || "null");
  if (snapshot && snapshot.itemId === form.elements.nutrition_item_id.value) return snapshot.basis;
  const item = selectedLibraryItem(form.elements.nutrition_item_id);
  return item?.metadata?.nutrition_basis === "serving" || (!item && form.dataset.nutritionBasis === "serving") ? "serving" : "100g";
}

function captureNutritionSnapshot() {
  const form = byId("log-form");
  const quantity = numberValue(form.elements.nutrition_quantity.value);
  if (!quantity) { delete form.dataset.nutritionSnapshot; return; }
  const macros = {};
  for (const key of ["calories", "protein", "fat", "carbs"]) macros[key] = numberValue(form.elements[key].value);
  form.dataset.nutritionSnapshot = JSON.stringify({
    itemId: form.elements.nutrition_item_id.value,
    quantity,
    basis: form.dataset.nutritionBasis || "100g",
    servingLabel: form.dataset.servingLabel || t("порция"),
    macros,
  });
}

function updateNutritionInputMode() {
  const form = byId("log-form");
  const item = selectedLibraryItem(form.elements.nutrition_item_id);
  const basis = selectedNutritionBasis();
  const snapshot = JSON.parse(form.dataset.nutritionSnapshot || "null");
  const servingLabel = snapshot?.servingLabel || item?.metadata?.serving_label || form.dataset.servingLabel || t("порция");
  form.dataset.nutritionBasis = basis;
  form.dataset.servingLabel = servingLabel;
  byId("nutrition-quantity-label").textContent = basis === "serving" ? `${t("Количество,")} ${servingLabel}` : t("Количество, г");
  form.elements.nutrition_quantity.step = "any";
  form.elements.nutrition_quantity.min = "0.01";
  form.elements.nutrition_quantity.placeholder = basis === "serving" ? "1" : "0";
  const saveOption = byId("save-meal-option");
  const canSave = form.dataset.type === "nutrition" && !form.elements.id.value && !item;
  saveOption.classList.toggle("hidden", !canSave);
  if (!canSave) form.elements.save_as_meal.checked = false;
}

function updateNutritionCalculation() {
  const form = byId("log-form");
  const item = selectedLibraryItem(form.elements.nutrition_item_id);
  updateNutritionInputMode();
  const quantity = numberValue(form.elements.nutrition_quantity.value);
  const note = byId("nutrition-calculation");
  const serving = selectedNutritionBasis() === "serving";
  const suffix = serving ? "per_serving" : "per_100g";
  const keys = [["calories", `calories_${suffix}`], ["protein", `protein_${suffix}`], ["fat", `fat_${suffix}`], ["carbs", `carbs_${suffix}`]];
  const snapshot = JSON.parse(form.dataset.nutritionSnapshot || "null");
  const useSnapshot = snapshot && snapshot.itemId === form.elements.nutrition_item_id.value && snapshot.quantity > 0;
  if (!quantity || (!useSnapshot && (!item || !keys.some(([, source]) => numberValue(item.metadata[source]) !== null)))) {
    if (!quantity && (item || useSnapshot)) keys.forEach(([field]) => { form.elements[field].value = ""; });
    note.classList.add("hidden");
    note.textContent = "";
    return;
  }
  const factor = useSnapshot ? quantity / snapshot.quantity : serving ? quantity : quantity / 100;
  keys.forEach(([field, source]) => {
    const base = useSnapshot ? snapshot.macros[field] : numberValue(item.metadata[source]);
    form.elements[field].value = base === null ? "" : Math.round(base * factor * 10) / 10;
  });
  const calories = numberValue(form.elements.calories.value) || 0;
  const quantityText = serving ? `${formatNumber(quantity)} ${escapeNutritionUnit(form.dataset.servingLabel, quantity)}` : `${formatNumber(quantity)} ${t("г")}`;
  note.textContent = `${quantityText} · ${formatNumber(calories)} ${t("ккал")}`;
  note.classList.remove("hidden");
}

function lastWorkoutLog() {
  const selectedId = Number(byId("log-form").elements.workout_item_id.value || 0);
  const title = byId("log-form").elements.workout_title.value.trim().toLocaleLowerCase("ru");
  return state.recentWorkouts.find((log) => selectedId ? log.item_id === selectedId : title ? (log.item_name || log.title).toLocaleLowerCase("ru") === title : true) || null;
}

function updateWorkoutRepeat() {
  const button = byId("repeat-workout");
  const log = lastWorkoutLog();
  const available = byId("log-form").dataset.type === "workout_set" && !byId("log-form").elements.id.value && Boolean(log);
  button.classList.toggle("hidden", !available);
  if (log) {
    const weight = log.metadata.weight !== undefined ? `${formatNumber(log.metadata.weight)} ${t("кг ×")} ` : "";
    button.innerHTML = `${iconSvg("repeat")}<span>${t("Последний:")} ${escapeHtml(weight)}${formatNumber(log.metadata.reps)} · ${formatDate(log.log_date, { day: "numeric", month: "short" })}</span>`;
    button.title = t("Подставить значения последнего подхода");
  }
}

function repeatLastWorkout() {
  const form = byId("log-form");
  const log = lastWorkoutLog();
  if (!log) return;
  fillLogItemSelect("workout_set", log.item_id);
  form.elements.workout_title.value = log.title || log.item_name || "";
  for (const key of ["weight", "reps", "rpe"]) form.elements[key].value = log.metadata[key] ?? "";
  form.elements.set_number.value = log.log_date === form.elements.log_date.value ? Number(log.metadata.set_number || 0) + 1 : 1;
  form.elements.workout_notes.value = "";
  form.elements.reps.focus();
}

function openLogDialog(log = null, defaultType = "note", linkedItemId = null, dateOverride = null) {
  const form = byId("log-form");
  const requestedDate = log?.log_date || dateOverride || contextualLogDate();
  if (!log && defaultType === "checkin" && state.dashboard?.date === requestedDate) {
    log = state.dashboard.logs.find((entry) => entry.type === "checkin") || null;
  }
  form.reset();
  delete form.dataset.keepOpen;
  delete form.dataset.nutritionBasis;
  delete form.dataset.servingLabel;
  delete form.dataset.manualQuantity;
  delete form.dataset.readingOriginalPages;
  delete form.dataset.readingOriginalBookId;
  delete form.dataset.nutritionSnapshot;
  form.dataset.originalMetadata = JSON.stringify(log?.metadata || {});
  form.elements.id.value = log?.id || "";
  form.elements.log_date.value = requestedDate;
  byId("log-dialog-kicker").textContent = t("Дневник");
  const type = log?.type || defaultType;
  setLogType(type, { focus: false });
  byId("log-type-picker").classList.toggle("hidden", Boolean(log));
  if (log) {
    if (type === "checkin") {
      form.elements.sleep_hours.value = log.metadata.sleep_hours ?? "";
      for (const key of ["sleep_quality", "energy", "mood"]) form.elements[key].value = log.metadata[key] == null ? "" : String(log.metadata[key]);
      form.elements.checkin_notes.value = log.notes || "";
    }
    if (type === "note") form.elements.note_body.value = log.notes || log.title || "";
    if (type === "weight") {
      form.elements.weight_value.value = log.value ?? "";
      form.elements.weight_notes.value = log.notes || "";
    }
    if (type === "nutrition") {
      fillLogItemSelect(type, log.item_id);
      form.elements.nutrition_title.value = log.title || "";
      form.dataset.nutritionBasis = log.metadata.servings !== undefined ? "serving" : "100g";
      form.dataset.servingLabel = log.metadata.serving_label || t("порция");
      form.elements.nutrition_quantity.value = log.metadata.servings ?? log.metadata.amount_g ?? "";
      for (const key of ["calories", "protein", "fat", "carbs"]) form.elements[key].value = log.metadata[key] ?? "";
      form.elements.nutrition_notes.value = log.notes || "";
      captureNutritionSnapshot();
      updateNutritionInputMode();
      if ((log.metadata.servings !== undefined || log.metadata.amount_g !== undefined) && log.metadata.calories !== undefined) {
        const quantity = log.metadata.servings !== undefined ? `${formatNumber(log.metadata.servings)} ${escapeNutritionUnit(log.metadata.serving_label, log.metadata.servings)}` : `${formatNumber(log.metadata.amount_g)} ${t("г")}`;
        byId("nutrition-calculation").textContent = `${quantity} · ${formatNumber(log.metadata.calories)} ${t("ккал")}`;
        byId("nutrition-calculation").classList.remove("hidden");
      }
    }
    if (type === "workout_set") {
      fillLogItemSelect(type, log.item_id);
      form.elements.workout_title.value = log.title || "";
      for (const key of ["weight", "reps", "rpe", "set_number"]) form.elements[key].value = log.metadata[key] ?? "";
      form.elements.workout_notes.value = log.notes || "";
    }
    if (type === "reading") {
      fillLogItemSelect(type, log.item_id);
      form.elements.reading_title.value = log.title || "";
      form.elements.pages.value = log.value ?? "";
      form.elements.reading_notes.value = log.notes || "";
      form.dataset.readingOriginalPages = log.value ?? 0;
      form.dataset.readingOriginalBookId = log.item_id ?? 0;
    }
  } else {
    if (type === "weight" && state.dashboard?.weight) form.elements.weight_value.value = state.dashboard.weight.value ?? "";
    if (type === "workout_set") form.elements.set_number.value = 1;
    if (linkedItemId && logItemSelect(type)) {
      fillLogItemSelect(type, linkedItemId);
      syncLinkedTitle(type);
    }
  }
  byId("log-submit").querySelector("span:last-child").textContent = log ? t("Сохранить") : t("Добавить");
  renderRecentNutrition();
  updateWorkoutRepeat();
  updateReadingProgress();
  if (!byId("log-dialog").open) byId("log-dialog").showModal();
  rememberForm(form);
  requestAnimationFrame(() => primaryLogInput(type)?.focus());
}

async function openContextCheckin() {
  const requestedDate = contextualLogDate();
  const dashboard = state.dashboard?.date === requestedDate
    ? state.dashboard
    : await api(`/api/dashboard?date=${encodeURIComponent(requestedDate)}`);
  const existing = dashboard?.logs.find((entry) => entry.type === "checkin") || null;
  openLogDialog(existing, "checkin", null, requestedDate);
}

function openCaptureDialog() {
  openLogDialog();
  byId("log-dialog-kicker").textContent = t("Быстрый ввод");
  byId("log-dialog-title").textContent = t("Что добавить?");
}

function setItemFormType(type, { preserveArea = true } = {}) {
  const form = byId("item-form");
  const config = ITEM_FORM_CONFIG[type] || ITEM_FORM_CONFIG.goal;
  if (!preserveArea && !form.elements.id.value) form.elements.area.value = config.area;
  const scheduled = ["action", "routine", "supplement"].includes(type);
  const targeted = ["goal", "routine", "supplement"].includes(type);
  setBlockEnabled(byId("target-fields"), targeted);
  setBlockEnabled(byId("schedule-fields"), scheduled);
  setBlockEnabled(byId("goal-link-fields"), ["action", "routine"].includes(type));
  setBlockEnabled(byId("goal-options"), type === "goal");
  setBlockEnabled(byId("practice-fields"), type === "routine");
  setBlockEnabled(byId("food-fields"), type === "food");
  setBlockEnabled(byId("book-fields"), type === "book");
  const dedicatedBookForm = form.dataset.context === "books";
  const fixedType = Boolean(form.elements.id.value) || ["books", "action"].includes(form.dataset.context);
  byId("item-type-field").classList.toggle("hidden", fixedType);
  byId("item-area-field").classList.toggle("hidden", dedicatedBookForm);
  byId("item-dialog-kicker").textContent = type === "book" ? t("Книги") : type === "action" ? t("План дня") : t("Настройка");
  byId("item-name-label").textContent = config.name;
  byId("target-value-label").textContent = config.target || t("Значение");
  byId("item-notes-label").textContent = config.notes;
  if (!form.elements.id.value) byId("item-dialog-title").textContent = t("Добавить {0}", config.noun);
  updateGoalFields();
  updateScheduleFields();
  updateFoodFields();
}

function updateGoalFields() {
  const form = byId("item-form");
  const enabled = form.elements.type.value === "goal" && form.elements.nutrition_goal.checked;
  setBlockEnabled(byId("goal-fields"), enabled);
}

function inferredTimeOfDay(value) {
  const hour = Number(String(value || "").slice(0, 2));
  if (!Number.isFinite(hour)) return "anytime";
  if (hour < 12) return "morning";
  if (hour >= 18) return "evening";
  return "anytime";
}

function updateScheduleFields() {
  const form = byId("item-form");
  const isAction = form.elements.type.value === "action";
  const scheduled = ["action", "routine", "supplement"].includes(form.elements.type.value);
  if (isAction) form.elements.frequency.value = "none";
  const frequency = form.elements.frequency.value;
  const exactTime = form.elements.scheduled_time.value;
  if (exactTime) form.elements.time_of_day.value = inferredTimeOfDay(exactTime);
  form.elements.time_of_day.disabled = !scheduled || Boolean(exactTime);
  byId("schedule-legend").textContent = isAction ? t("План") : t("Расписание");
  byId("start-date-label").textContent = isAction ? t("Дата") : t("Начало");
  byId("frequency-field").classList.toggle("hidden", isAction);
  byId("interval-field").classList.toggle("hidden", isAction || frequency !== "interval");
  byId("weekday-field").classList.toggle("hidden", isAction || frequency !== "weekdays");
  if (frequency === "weekdays" && !form.querySelector('input[name="weekdays"]:checked')) {
    const selected = new Date(`${form.elements.start_date.value || localToday()}T12:00:00`);
    const weekday = (selected.getDay() + 6) % 7;
    const input = form.querySelector(`input[name="weekdays"][value="${weekday}"]`);
    if (input) input.checked = true;
  }
}

function fillGoalLinkSelect(current = "") {
  const select = byId("item-form").elements.goal_id;
  const goals = knownItems().filter((item) => item.type === "goal" && (item.status === "active" || item.id === Number(current)));
  select.innerHTML = `<option value="">${t("Без связи")}</option>` + goals.map((goal) => `<option value="${goal.id}">${escapeHtml(goal.name)}${goal.status === "archived" ? t(" · Архив") : ""}</option>`).join("");
  select.value = current ? String(current) : "";
}

function updateFoodFields() {
  const form = byId("item-form");
  const serving = form.elements.nutrition_basis.value === "serving";
  byId("serving-label-field").classList.toggle("hidden", !serving);
  byId("food-fields-legend").textContent = serving ? t("Пищевая ценность одной порции") : t("Пищевая ценность на 100 граммов");
}

function openItemDialog(item = null, defaultType = "goal") {
  const form = byId("item-form");
  form.reset();
  const type = item?.type || defaultType;
  form.dataset.originalMetadata = JSON.stringify(item?.metadata || {});
  form.dataset.context = type === "book" ? "books" : type === "action" ? "action" : "system";
  form.elements.id.value = item?.id || "";
  form.elements.type.value = type;
  const focusGoal = state.dashboard?.focus_goal;
  form.elements.area.value = item?.area || (type === "action" ? focusGoal?.area : "") || ITEM_FORM_CONFIG[type]?.area || "growth";
  if (!item && type === "action") form.elements.time_of_day.value = "anytime";
  form.elements.start_date.value = item?.start_date || contextualLogDate();
  form.elements.primary_goal.checked = item ? Boolean(item.metadata?.primary) : type === "goal" && !(state.dashboard?.goals?.length);
  form.elements.nutrition_goal.checked = item ? Boolean(item.metadata?.nutrition_target || ["calorie_target", "protein_target", "fat_target", "carb_target"].some((key) => item.metadata?.[key])) : false;
  form.elements.nutrition_basis.value = item?.metadata?.nutrition_basis === "serving" ? "serving" : "100g";
  form.elements.serving_label.value = item?.metadata?.serving_label || "";
  for (const key of ["cue", "minimum", "environment", "reward", "next_step", "resource_url"]) form.elements[key].value = item?.metadata?.[key] || "";
  form.elements.after_item_id.innerHTML = `<option value="">${t("Без связи")}</option>` + knownItems().filter((candidate) => candidate.type === "routine" && candidate.id !== item?.id && (candidate.status === "active" || candidate.id === item?.metadata?.after_item_id)).map((candidate) => `<option value="${candidate.id}">${escapeHtml(candidate.name)}</option>`).join("");
  form.elements.after_item_id.value = item?.metadata?.after_item_id || "";
  fillGoalLinkSelect(item?.metadata?.goal_id || (!item ? focusGoal?.id : "") || "");
  byId("item-dialog-title").textContent = item ? `${t("Редактировать:")} ${item.name}` : t("Добавить {0}", ITEM_FORM_CONFIG[defaultType].noun);
  if (item) {
    for (const key of ["name", "target_value", "target_unit", "notes", "frequency", "frequency_interval", "time_of_day", "scheduled_time", "start_date"]) {
      if (form.elements[key]) form.elements[key].value = item[key] ?? "";
    }
    form.querySelectorAll('input[name="weekdays"]').forEach((input) => { input.checked = (item.weekdays || []).includes(Number(input.value)); });
    for (const key of ["calorie_target", "protein_target", "fat_target", "carb_target", "author", "total_pages", "reading_status"]) {
      form.elements[key].value = item.metadata[key] ?? "";
    }
    if (type === "food") {
      const suffix = form.elements.nutrition_basis.value === "serving" ? "per_serving" : "per_100g";
      for (const macro of ["calories", "protein", "fat", "carbs"]) form.elements[`food_${macro}`].value = item.metadata[`${macro}_${suffix}`] ?? "";
    }
  }
  setItemFormType(type, { preserveArea: true });
  byId("item-submit").querySelector("span:last-child").textContent = item ? t("Сохранить") : t("Добавить");
  byId("item-dialog").showModal();
  rememberForm(form);
  requestAnimationFrame(() => form.elements.name.focus());
}

function formDataObject(form) {
  return Object.fromEntries(new FormData(form).entries());
}

async function submitLog(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const data = formDataObject(form);
  const type = form.dataset.type;
  const metadata = JSON.parse(form.dataset.originalMetadata || "{}");
  for (const key of ["calories", "protein", "fat", "carbs", "weight", "reps", "rpe", "set_number", "amount_g", "servings", "serving_label", "sleep_hours", "sleep_quality", "energy", "mood"]) delete metadata[key];
  for (const key of ["calories", "protein", "fat", "carbs", "weight", "reps", "rpe", "set_number"]) {
    const value = numberValue(data[key]);
    if (value !== null) metadata[key] = value;
  }
  const noteBody = (data.note_body || "").trim();
  const payload = { type, title: t("Запись"), log_date: data.log_date, item_id: null, value: null, unit: null, notes: null, metadata };
  if (type === "checkin") {
    payload.title = t("Состояние");
    payload.notes = data.checkin_notes || null;
    for (const key of ["sleep_hours", "sleep_quality", "energy", "mood"]) {
      const value = numberValue(data[key]);
      if (value !== null) metadata[key] = value;
    }
    if (!["sleep_hours", "sleep_quality", "energy", "mood"].some((key) => metadata[key] !== undefined)) {
      showToast(t("Отметьте хотя бы один показатель"), true);
      form.elements.sleep_hours.focus();
      return;
    }
  } else if (type === "note") {
    payload.title = noteBody.split(/\n/)[0].trim().slice(0, 255) || t("Заметка");
    payload.notes = noteBody;
  } else if (type === "weight") {
    payload.title = t("Вес");
    payload.value = numberValue(data.weight_value);
    payload.unit = t("кг");
    payload.notes = data.weight_notes || null;
  } else if (type === "nutrition") {
    payload.title = data.nutrition_title;
    payload.item_id = data.nutrition_item_id || null;
    payload.notes = data.nutrition_notes || null;
    const quantity = numberValue(data.nutrition_quantity);
    if (selectedNutritionBasis() === "serving") {
      if (quantity !== null) metadata.servings = quantity;
      metadata.serving_label = form.dataset.servingLabel || t("порция");
    } else if (quantity !== null) {
      metadata.amount_g = quantity;
    }
    if (payload.item_id && (quantity === null || quantity <= 0)) {
      showToast(t("Укажите количество продукта или блюда"), true);
      form.elements.nutrition_quantity.focus();
      return;
    }
    const hasNutritionDetail = quantity > 0 || ["calories", "protein", "fat", "carbs"].some((key) => metadata[key] !== undefined) || Boolean(payload.notes);
    if (!hasNutritionDetail) {
      showToast(t("Укажите количество, пищевую ценность или комментарий"), true);
      form.elements.nutrition_quantity.focus();
      return;
    }
  } else if (type === "workout_set") {
    payload.title = data.workout_title;
    payload.item_id = data.workout_item_id || null;
    payload.notes = data.workout_notes || null;
  } else if (type === "reading") {
    payload.title = data.reading_title;
    payload.item_id = data.reading_item_id || null;
    payload.value = numberValue(data.pages);
    payload.unit = t("стр.");
    payload.notes = data.reading_notes || null;
  }
  const id = data.id;
  const wantsSavedMeal = type === "nutrition" && !id && form.elements.save_as_meal.checked && !payload.item_id;
  const wantsSavedBook = type === "reading" && !id && form.elements.save_as_book.checked && !payload.item_id;
  if (wantsSavedMeal && !["calories", "protein", "fat", "carbs"].some((key) => metadata[key] !== undefined)) {
    showToast(t("Укажите пищевую ценность блюда"), true);
    form.elements.calories.focus();
    return;
  }
  const buttons = [byId("log-submit"), byId("log-save-again")];
  if (!startFormSave(form)) return;
  buttons.forEach((button) => { button.disabled = true; });
  byId("log-submit").querySelector("span:last-child").textContent = t("Сохраняю");
  try {
    const saveAsMeal = wantsSavedMeal;
    const saveAsBook = wantsSavedBook;
    if (saveAsMeal) {
      const mealMetadata = { nutrition_basis: "serving", serving_label: form.dataset.servingLabel || t("порция") };
      for (const macro of ["calories", "protein", "fat", "carbs"]) {
        if (metadata[macro] !== undefined) mealMetadata[`${macro}_per_serving`] = Math.round(metadata[macro] / (metadata.servings || 1) * 1000) / 1000;
      }
      await api("/api/nutrition-with-meal", {
        method: "POST",
        body: JSON.stringify({
          meal: { type: "food", name: payload.title, area: "body", frequency: "none", notes: null, metadata: mealMetadata },
          log: payload,
        }),
      });
    } else if (saveAsBook) {
      await api("/api/reading-with-book", {
        method: "POST",
        body: JSON.stringify({
          book: { type: "book", name: payload.title, area: "growth", frequency: "none", notes: null, metadata: { reading_status: "started" } },
          log: payload,
        }),
      });
    } else {
      await api(id ? `/api/logs/${id}` : "/api/logs", { method: id ? "PATCH" : "POST", body: JSON.stringify(payload) });
    }
    showToast(type === "checkin" ? (id ? t("Состояние обновлено") : t("Состояние сохранено")) : id ? t("Запись обновлена") : saveAsMeal ? t("Блюдо сохранено и добавлено") : saveAsBook ? t("Книга и чтение добавлены") : t("Запись добавлена"));
    if (type === "workout_set" && form.dataset.keepOpen === "true" && !id) {
      form.elements.id.value = "";
      form.elements.set_number.value = Number(form.elements.set_number.value || 0) + 1;
      form.elements.workout_notes.value = "";
      byId("log-dialog-title").textContent = t("Следующий подход");
      delete form.dataset.keepOpen;
      rememberForm(form);
      form.elements.reps.focus();
    } else {
      byId("log-dialog").close();
    }
    await refreshAfterSave({ books: type === "reading" });
    renderRecentNutrition();
    updateWorkoutRepeat();
  } finally {
    endFormSave(form);
    buttons.forEach((button) => { button.disabled = false; });
    byId("log-submit").querySelector("span:last-child").textContent = id ? t("Сохранить") : t("Добавить");
    if (byId("log-dialog").open && type === "workout_set" && !id) requestAnimationFrame(() => form.elements.reps.focus());
  }
}

async function submitItem(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const data = formDataObject(form);
  const type = data.type;
  const metadata = JSON.parse(form.dataset.originalMetadata || "{}");
  for (const key of ["calorie_target", "protein_target", "fat_target", "carb_target", "total_pages", "author", "reading_status", "primary", "nutrition_target", "goal_id", "nutrition_basis", "serving_label", "calories_per_100g", "protein_per_100g", "fat_per_100g", "carbs_per_100g", "calories_per_serving", "protein_per_serving", "fat_per_serving", "carbs_per_serving"]) delete metadata[key];
  for (const key of ["calorie_target", "protein_target", "fat_target", "carb_target", "total_pages"]) {
    const value = numberValue(data[key]);
    if (value !== null) metadata[key] = value;
  }
  for (const key of ["cue", "minimum", "environment", "reward", "next_step", "resource_url"]) delete metadata[key];
  for (const key of type === "routine" ? ["cue", "minimum", "environment", "reward", "next_step", "resource_url"] : []) {
    if (data[key]?.trim()) metadata[key] = data[key].trim();
  }
  if (type === "routine") metadata.after_item_id = numberValue(data.after_item_id);
  if (type === "book") {
    metadata.author = data.author || "";
    metadata.reading_status = data.reading_status || "started";
  }
  if (type === "goal") {
    metadata.primary = form.elements.primary_goal.checked;
    metadata.nutrition_target = form.elements.nutrition_goal.checked;
  }
  if (["action", "routine"].includes(type)) {
    const goalId = numberValue(data.goal_id);
    if (goalId !== null) metadata.goal_id = goalId;
  }
  if (type === "food") {
    const basis = data.nutrition_basis === "serving" ? "serving" : "100g";
    const suffix = basis === "serving" ? "per_serving" : "per_100g";
    metadata.nutrition_basis = basis;
    metadata.serving_label = basis === "serving" ? (data.serving_label || t("порция")) : t("порция");
    for (const macro of ["calories", "protein", "fat", "carbs"]) {
      const value = numberValue(data[`food_${macro}`]);
      if (value !== null) metadata[`${macro}_${suffix}`] = value;
    }
  }
  const scheduled = ["action", "routine", "supplement"].includes(type);
  const exactTime = scheduled ? (data.scheduled_time || null) : null;
  const timeOfDay = exactTime ? inferredTimeOfDay(exactTime) : (data.time_of_day || "anytime");
  const weekdays = [...form.querySelectorAll('input[name="weekdays"]:checked')].map((input) => Number(input.value));
  if (scheduled && data.frequency === "weekdays" && !weekdays.length) {
    showToast(t("Выберите хотя бы один день недели"), true);
    form.querySelector('input[name="weekdays"]')?.focus();
    return;
  }
  const payload = {
    type, name: data.name, area: data.area, target_value: numberValue(data.target_value), target_unit: data.target_unit || null,
    frequency: type === "action" ? "none" : scheduled ? data.frequency : "none", frequency_interval: numberValue(data.frequency_interval) || 1,
    weekdays, time_of_day: scheduled ? timeOfDay : "anytime", scheduled_time: exactTime, start_date: data.start_date || localToday(), notes: data.notes || null, metadata,
  };
  const id = data.id;
  const button = byId("item-submit");
  if (!startFormSave(form)) return;
  button.disabled = true;
  button.querySelector("span:last-child").textContent = t("Сохраняю");
  try {
    await api(id ? `/api/items/${id}` : "/api/items", { method: id ? "PATCH" : "POST", body: JSON.stringify(payload) });
    byId("item-dialog").close();
    showToast(id ? t("Изменения сохранены") : type === "action" ? t("Действие добавлено в план") : type === "book" ? t("Книга добавлена") : type === "food" ? (metadata.nutrition_basis === "serving" ? t("Блюдо добавлено") : t("Продукт добавлен")) : t("Элемент добавлен"));
    await refreshAfterSave({ books: type === "book" });
  } finally {
    endFormSave(form);
    button.disabled = false;
    button.querySelector("span:last-child").textContent = id ? t("Сохранить") : t("Добавить");
  }
}

async function changeTaskState(button, reason = undefined) {
  if (state.dashboard?.date !== byId("active-date").value) return;
  const controls = document.querySelectorAll(`[data-task-item="${Number(button.dataset.taskItem)}"]`);
  if ([...controls].some((control) => control.disabled)) return;
  controls.forEach((control) => { control.disabled = true; });
  button.classList.add("is-saving");
  button.setAttribute("aria-busy", "true");
  try {
    const result = await api("/api/task-state", { method: "POST", body: JSON.stringify({ item_id: Number(button.dataset.taskItem), state: button.dataset.taskState || "skipped", reason, completion_mode: button.dataset.completionMode || "full", log_date: byId("active-date").value }) });
    const message = result.state === "done" ? (button.dataset.completionMode === "minimum" ? t("Выполнен минимум") : t("Выполнено")) : result.state === "skipped" ? t("Пропущено") : button.dataset.taskCurrent === "skipped" ? t("Возвращено в план") : t("Отметка отменена");
    showToast(reason === undefined ? message : t("Изменения сохранены"));
    await loadDashboard();
  } finally {
    controls.forEach((control) => { control.disabled = false; });
    button.classList.remove("is-saving");
    button.removeAttribute("aria-busy");
  }
}

function requestDeleteTask(id) {
  const task = state.dashboard?.tasks.find((item) => item.id === id);
  if (!task || !["action", "routine", "supplement"].includes(task.type)) return;
  const title = task.type === "action" ? t("Удалить шаг навсегда?") : t("Удалить повторяющийся шаг навсегда?");
  confirmAction(title, t("«{0}» исчезнет из всех дней и из плана вместе с отметками выполнения и пропуска. Заметки в журнале сохранятся. Восстановить из архива нельзя.", task.name), () => deleteTaskPermanently(id), { confirmLabel: t("Удалить навсегда") });
}

async function deleteTaskPermanently(id) {
  const row = document.querySelector(`[data-task-row="${Number(id)}"]`);
  if (row?.inert) return;
  if (row) { row.inert = true; row.setAttribute("aria-busy", "true"); }
  try {
    await api(`/api/items/${id}/permanent`, { method: "DELETE", body: JSON.stringify({ confirm: true }) });
    showToast(t("Шаг удалён навсегда"));
    // Drop stale copies used by edit/search dialogs before refreshing visible screens.
    state.libraryItems = state.libraryItems.filter((item) => item.id !== id);
    state.searchResults = state.searchResults.filter((item) => !(item.kind === "item" && item.id === id));
    await refreshAfterSave();
  } finally {
    if (row) { row.inert = false; row.removeAttribute("aria-busy"); }
  }
}

function confirmAction(title, message, action, { icon = "trash", confirmLabel = t("Подтвердить") } = {}) {
  state.confirmAction = action;
  byId("confirm-icon").innerHTML = iconSvg(icon);
  byId("confirm-title").textContent = title;
  byId("confirm-message").textContent = message;
  byId("confirm-accept").textContent = confirmLabel;
  byId("confirm-dialog").showModal();
}

async function deleteLog(id) {
  await api(`/api/logs/${id}`, { method: "DELETE" });
  showToast(t("Запись удалена"));
  await refreshAfterSave({ books: true });
}

async function archiveItem(id) {
  await api(`/api/items/${id}`, { method: "DELETE" });
  showToast(t("Перемещено в архив"));
  await Promise.all([loadDashboard(), loadLibrary(), loadBooks()]);
}

async function restoreItem(id) {
  const item = state.libraryItems.find((entry) => entry.id === id);
  if (item?.type === "action") {
    await api("/api/task-state", { method: "POST", body: JSON.stringify({ item_id: id, state: "pending", log_date: byId("active-date").value || localToday() }) });
  } else {
    await api(`/api/items/${id}`, { method: "PATCH", body: JSON.stringify({ status: "active" }) });
  }
  showToast(t("Восстановлено"));
  await Promise.all([loadDashboard(), loadLibrary(), loadBooks()]);
}

async function updateBookStatus(id, status) {
  await api(`/api/books/${id}/status`, { method: "PATCH", body: JSON.stringify({ status }) });
  showToast(`${t("Статус:")} ${BOOK_STATUS_LABELS[status]}`);
  await loadBooks();
}

async function createBackup() {
  await api("/api/backups", { method: "POST", body: "{}" });
  showToast(t("Резервная копия создана"));
  await loadBackups();
}

async function prepareImport(file) {
  if (!file) return;
  if (file.size > 20 * 1024 * 1024) throw new Error(t("Файл больше 20 МБ"));
  let payload;
  try {
    payload = JSON.parse(await file.text());
  } catch {
    throw new Error(t("Не удалось прочитать JSON-файл"));
  }
  const preview = await api("/api/import/preview", { method: "POST", body: JSON.stringify(payload) });
  state.pendingImport = payload;
  byId("import-file-name").textContent = `${file.name} · ${formatBytes(file.size)}`;
  const period = preview.first_date ? `${formatDate(preview.first_date, { day: "numeric", month: "short", year: "numeric" })} — ${formatDate(preview.last_date, { day: "numeric", month: "short", year: "numeric" })}` : t("Нет записей");
  byId("import-summary").innerHTML = [
    [t("Элементы"), preview.items], [t("Записи"), preview.logs], [t("Период"), period], [t("Экспорт"), preview.exported_at ? formatDateTime(preview.exported_at) : t("Не указано")],
  ].map(([label, value]) => `<div><span>${escapeHtml(label)}</span><strong>${escapeHtml(value)}</strong></div>`).join("");
  byId("import-dialog").showModal();
}

async function importData() {
  if (!state.pendingImport) return;
  const button = byId("import-accept");
  button.disabled = true;
  button.textContent = t("Импортирую");
  try {
    const result = await api("/api/import", { method: "POST", body: JSON.stringify({ confirm: true, data: state.pendingImport }) });
    state.pendingImport = null;
    byId("import-dialog").close();
    switchView("today");
    await loadDashboard();
    showToast(`${t("Импортировано:")} ${countLabel(result.items, t("элемент"), t("элемента"), t("элементов"))}, ${countLabel(result.logs, t("запись"), t("записи"), t("записей"))}`);
  } finally {
    button.disabled = false;
    button.textContent = t("Импортировать");
  }
}

async function restoreBackupData(name) {
  const result = await api(`/api/backups/${encodeURIComponent(name)}/restore`, { method: "POST", body: JSON.stringify({ confirm: true }) });
  switchView("today");
  await loadDashboard();
  showToast(`${t("Восстановлено:")} ${countLabel(result.items, t("элемент"), t("элемента"), t("элементов"))}, ${countLabel(result.logs, t("запись"), t("записи"), t("записей"))}`);
}

function handleError(error) {
  console.error(error);
  const inlineError = document.querySelector("dialog[open] .form-error");
  if (inlineError) {
    inlineError.textContent = error.message || t("Не удалось выполнить действие");
    inlineError.classList.remove("hidden");
  }
  showToast(error.message || t("Не удалось выполнить действие"), true);
}

function wireEvents() {
  wireTaskReordering();
  byId("language-preference").addEventListener("change", (event) => {
    LifeI18n.setLanguage(event.target.value);
    try { sessionStorage.setItem("lifeos.return-view", state.view); } catch { /* The default view remains usable without storage. */ }
    location.reload();
  });
  byId("theme-preference").addEventListener("change", (event) => LifeI18n.setTheme(event.target.value));
  byId("toggle-theme").addEventListener("click", () => LifeI18n.setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark"));
  window.addEventListener("lifeos:theme-change", () => {
    updatePreferences();
    if (state.view === "review" && state.insights) drawWeightChart(state.insights.weights);
  });
  document.addEventListener("click", (event) => {
    const sessionButton = event.target.closest("[data-session-item]");
    if (sessionButton) openEvidenceDialog(null, Number(sessionButton.dataset.sessionItem));
    const adjustmentButton = event.target.closest("[data-open-adjustment]");
    if (adjustmentButton) openAdjustmentDialog();
    const resolveButton = event.target.closest("[data-resolve-adjustment]");
    if (resolveButton) openAdjustmentResult(Number(resolveButton.dataset.resolveAdjustment));
    const evidenceButton = event.target.closest("[data-open-evidence]");
    if (evidenceButton) openEvidenceDialog();
    const evidenceEdit = event.target.closest("[data-evidence-edit]");
    if (evidenceEdit) {
      const entry = state.dashboard?.growth?.evidence.find((log) => log.id === Number(evidenceEdit.dataset.evidenceEdit));
      if (entry) openEvidenceDialog(entry);
    }
    const viewButton = event.target.closest("[data-view]");
    if (viewButton) switchView(viewButton.dataset.view);
    const openCapture = event.target.closest("[data-open-capture]");
    if (openCapture) openCaptureDialog();
    const openLog = event.target.closest("[data-open-log]");
    if (openLog?.dataset.openLog === "checkin") openContextCheckin().catch(handleError);
    else if (openLog) openLogDialog(null, openLog.dataset.openLog || "note");
    const openItem = event.target.closest("[data-open-item]");
    if (openItem) openItemDialog(null, openItem.dataset.defaultType || "goal");
    const close = event.target.closest("[data-close-dialog]");
    if (close) requestDialogClose(close.closest("dialog"));
    const searchResult = event.target.closest("[data-search-result]");
    if (searchResult) {
      const result = state.searchResults[Number(searchResult.dataset.searchResult)];
      if (result) openSearchResult(result).catch(handleError);
    }
    const typeButton = event.target.closest("button[data-log-type]");
    if (typeButton?.dataset.logType === "action") {
      requestDialogClose(byId("log-dialog"), () => openItemDialog(null, "action"));
    } else if (typeButton?.dataset.logType === "checkin") {
      openContextCheckin().catch(handleError);
    } else if (typeButton) setLogType(typeButton.dataset.logType);
    const readBookButton = event.target.closest("[data-read-book]");
    if (readBookButton) openLogDialog(null, "reading", Number(readBookButton.dataset.readBook));
    const deleteTaskButton = event.target.closest("[data-delete-task]");
    if (deleteTaskButton) requestDeleteTask(Number(deleteTaskButton.dataset.deleteTask));
    const taskButton = event.target.closest("[data-task-state]");
    if (taskButton) changeTaskState(taskButton).catch(handleError);
    const editLogButton = event.target.closest("[data-edit-log]");
    if (editLogButton) {
      const log = state.dashboard.logs.find((entry) => entry.id === Number(editLogButton.dataset.editLog));
      if (log?.type === "weekly_review") {
        const open = () => openWeeklyReviewDialog(log);
        if (state.insights) open();
        else loadInsights().then(open).catch(handleError);
      } else if (log?.metadata?.kind === "adjustment" && log.item_id) switchView("review");
      else if (log?.metadata?.kind === "evidence") openEvidenceDialog(log);
      else if (log) openLogDialog(log);
    }
    const deleteLogButton = event.target.closest("[data-delete-log]");
    if (deleteLogButton) confirmAction(t("Удалить запись?"), t("Запись исчезнет из журнала и расчётов."), () => deleteLog(Number(deleteLogButton.dataset.deleteLog)));
    const editItemButton = event.target.closest("[data-edit-item]");
    if (editItemButton) {
      const item = state.libraryItems.find((entry) => entry.id === Number(editItemButton.dataset.editItem)) || state.books.find((entry) => entry.id === Number(editItemButton.dataset.editItem)) || state.dashboard.items.find((entry) => entry.id === Number(editItemButton.dataset.editItem)) || state.dashboard.tasks.find((entry) => entry.id === Number(editItemButton.dataset.editItem));
      if (item) openItemDialog(item);
    }
    const removePracticeButton = event.target.closest("[data-remove-practice]");
    if (removePracticeButton) requestRemovePractice(Number(removePracticeButton.dataset.removePractice));
    const archiveButton = event.target.closest("[data-archive-item]");
    if (archiveButton) confirmAction(t("Архивировать?"), t("Элемент исчезнет из активных списков, но его история сохранится."), () => archiveItem(Number(archiveButton.dataset.archiveItem)));
    const restoreButton = event.target.closest("[data-restore-item]");
    if (restoreButton) restoreItem(Number(restoreButton.dataset.restoreItem)).catch(handleError);
    const createBackupButton = event.target.closest("[data-create-backup]");
    if (createBackupButton) createBackup().catch(handleError);
    const restoreBackupButton = event.target.closest("[data-restore-backup]");
    if (restoreBackupButton) confirmAction(t("Восстановить копию?"), t("Текущее состояние будет сохранено в новой копии, затем данные будут заменены."), () => restoreBackupData(restoreBackupButton.dataset.restoreBackup), { icon: "restore", confirmLabel: t("Восстановить") });
    const focusButton = event.target.closest("#focus-action");
    if (focusButton) {
      const id = Number(focusButton.dataset.focusGoal || 0);
      const item = state.dashboard?.items.find((entry) => entry.id === id);
      openItemDialog(item || null, "goal");
    }
    const guidanceButton = event.target.closest("#guidance-action");
    if (guidanceButton) {
      const action = guidanceButton.dataset.guidanceAction;
      if (action === "add_goal") openItemDialog(null, "goal");
      if (action === "add_action") openItemDialog(null, "action");
      if (action === "add_routine") openItemDialog(null, "routine");
      if (action === "add_checkin") openContextCheckin().catch(handleError);
      if (action === "add_note") openLogDialog(null, "note");
      if (action === "show_plan") {
        byId("task-list").scrollIntoView({ behavior: "smooth", block: "center" });
        byId("task-list").classList.add("attention-pulse");
        setTimeout(() => byId("task-list").classList.remove("attention-pulse"), 900);
      }
    }
    const repeatNutritionButton = event.target.closest("[data-repeat-nutrition]");
    if (repeatNutritionButton) {
      const log = state.recentNutrition.find((entry) => entry.id === Number(repeatNutritionButton.dataset.repeatNutrition));
      if (log) repeatNutrition(log);
    }
  });

  document.querySelectorAll("[data-task-filter]").forEach((button) => button.addEventListener("click", () => {
    state.taskFilter = button.dataset.taskFilter;
    document.querySelectorAll("[data-task-filter]").forEach((item) => {
      const active = item === button;
      item.classList.toggle("active", active);
      item.setAttribute("aria-selected", String(active));
      item.tabIndex = active ? 0 : -1;
    });
    renderTasks();
  }));
  document.querySelectorAll("[data-log-filter]").forEach((button) => button.addEventListener("click", () => {
    state.logFilter = button.dataset.logFilter;
    document.querySelectorAll("[data-log-filter]").forEach((item) => item.classList.toggle("active", item === button));
    renderJournal();
  }));
  document.querySelectorAll("[data-book-filter]").forEach((button) => button.addEventListener("click", () => {
    state.bookFilter = button.dataset.bookFilter;
    document.querySelectorAll("[data-book-filter]").forEach((item) => {
      const active = item === button;
      item.classList.toggle("active", active);
      item.setAttribute("aria-selected", String(active));
      item.tabIndex = active ? 0 : -1;
    });
    renderBooks();
  }));
  document.querySelectorAll("[data-system-status]").forEach((button) => button.addEventListener("click", () => {
    state.systemStatus = button.dataset.systemStatus;
    document.querySelectorAll("[data-system-status]").forEach((item) => {
      const active = item === button;
      item.classList.toggle("active", active);
      item.setAttribute("aria-selected", String(active));
      item.tabIndex = active ? 0 : -1;
    });
    loadLibrary().catch(handleError);
  }));

  byId("go-today").addEventListener("click", () => {
    byId("active-date").value = localToday();
    loadDashboard().catch(handleError);
  });
  byId("active-date").addEventListener("change", () => loadDashboard().catch(handleError));
  byId("retry-load").addEventListener("click", () => reloadViews({ books: true }).catch((error) => { showConnectionNotice(error.message); handleError(error); }));
  byId("open-search").addEventListener("click", openSearchDialog);
  byId("global-search-input").addEventListener("input", (event) => {
    clearTimeout(searchTimer);
    searchRequest += 1;
    const query = event.target.value;
    searchTimer = setTimeout(() => runSearch(query).catch(handleError), 180);
  });
  byId("previous-day").addEventListener("click", () => { byId("active-date").value = shiftDate(byId("active-date").value, -1); loadDashboard().catch(handleError); });
  byId("next-day").addEventListener("click", () => { byId("active-date").value = shiftDate(byId("active-date").value, 1); loadDashboard().catch(handleError); });
  byId("quick-action-form").addEventListener("submit", (event) => submitQuickAction(event));
  byId("adjustment-form").addEventListener("submit", (event) => submitAdjustment(event).catch(handleError));
  byId("adjustment-result-form").addEventListener("submit", (event) => submitAdjustmentResult(event).catch(handleError));
  byId("adjustment-form").elements.item_id.addEventListener("change", updateAdjustmentCurrent);
  byId("adjustment-form").elements.field.addEventListener("change", updateAdjustmentCurrent);
  byId("evidence-form").elements.item_id.addEventListener("change", updateSessionNextOption);
  byId("evidence-form").elements.next_step.addEventListener("input", updateSessionNextOption);
  byId("evidence-form").addEventListener("submit", (event) => submitEvidence(event).catch(handleError));
  byId("log-form").addEventListener("submit", (event) => submitLog(event).catch(handleError));
  byId("weekly-review-form").addEventListener("submit", (event) => submitWeeklyReview(event).catch(handleError));
  byId("item-form").addEventListener("submit", (event) => submitItem(event).catch(handleError));
  byId("open-weekly-review").addEventListener("click", () => openWeeklyReviewDialog());
  byId("log-form").elements.nutrition_item_id.addEventListener("change", () => {
    const form = byId("log-form");
    delete form.dataset.nutritionSnapshot;
    delete form.dataset.nutritionBasis;
    delete form.dataset.servingLabel;
    for (const key of ["calories", "protein", "fat", "carbs"]) form.elements[key].value = "";
    form.elements.nutrition_quantity.value = "";
    syncLinkedTitle("nutrition");
    if (form.elements.nutrition_item_id.value) {
      form.elements.nutrition_quantity.value = selectedNutritionBasis() === "serving" ? "1" : "100";
      updateNutritionCalculation();
    }
  });
  byId("log-form").elements.nutrition_quantity.addEventListener("input", updateNutritionCalculation);
  for (const key of ["calories", "protein", "fat", "carbs"]) byId("log-form").elements[key].addEventListener("input", captureNutritionSnapshot);
  byId("log-form").elements.save_as_meal.addEventListener("change", (event) => {
    const form = byId("log-form");
    delete form.dataset.nutritionSnapshot;
    if (event.target.checked) {
      form.dataset.manualQuantity = form.elements.nutrition_quantity.value;
      form.dataset.nutritionBasis = "serving";
      form.dataset.servingLabel = t("порция");
      form.elements.nutrition_quantity.value = "1";
    } else {
      form.dataset.nutritionBasis = "100g";
      delete form.dataset.servingLabel;
      form.elements.nutrition_quantity.value = form.dataset.manualQuantity || "";
      delete form.dataset.manualQuantity;
    }
    updateNutritionCalculation();
  });
  byId("log-form").elements.workout_item_id.addEventListener("change", () => syncLinkedTitle("workout_set"));
  byId("log-form").elements.workout_title.addEventListener("input", updateWorkoutRepeat);
  byId("log-form").elements.reading_item_id.addEventListener("change", () => {
    if (!byId("log-form").elements.reading_item_id.value) byId("log-form").elements.save_as_book.checked = true;
    syncLinkedTitle("reading");
    updateReadingProgress();
  });
  byId("log-form").elements.pages.addEventListener("input", updateReadingProgress);
  byId("log-form").elements.log_date.addEventListener("change", (event) => {
    loadRecentInputs(event.target.value).then(() => {
      renderRecentNutrition();
      updateWorkoutRepeat();
    }).catch(handleError);
  });
  byId("repeat-workout").addEventListener("click", repeatLastWorkout);
  byId("log-save-again").addEventListener("click", () => {
    byId("log-form").dataset.keepOpen = "true";
    byId("log-form").requestSubmit();
  });
  byId("log-submit").addEventListener("click", () => { delete byId("log-form").dataset.keepOpen; });
  byId("item-form").elements.type.addEventListener("change", (event) => setItemFormType(event.target.value, { preserveArea: false }));
  byId("item-form").elements.area.addEventListener("change", () => setItemFormType(byId("item-form").elements.type.value, { preserveArea: true }));
  byId("item-form").elements.frequency.addEventListener("change", updateScheduleFields);
  byId("item-form").elements.scheduled_time.addEventListener("input", updateScheduleFields);
  byId("item-form").elements.nutrition_goal.addEventListener("change", updateGoalFields);
  byId("item-form").elements.nutrition_basis.addEventListener("change", updateFoodFields);
  byId("library-search").addEventListener("input", renderLibrary);
  byId("library-type").addEventListener("change", renderLibrary);
  byId("book-search").addEventListener("input", renderBooks);
  document.addEventListener("change", (event) => {
    const reasonSelect = event.target.closest("[data-skip-reason]");
    if (reasonSelect) changeTaskState(reasonSelect, reasonSelect.value).catch(async (error) => { handleError(error); await loadDashboard().catch(handleError); });
    const statusSelect = event.target.closest("[data-book-status]");
    if (statusSelect) updateBookStatus(Number(statusSelect.dataset.bookStatus), statusSelect.value).catch(async (error) => {
      handleError(error);
      await loadBooks().catch(handleError);
    });
  });
  byId("backup-button").addEventListener("click", () => createBackup().catch(handleError));
  byId("import-button").addEventListener("click", () => byId("import-file").click());
  byId("import-file").addEventListener("change", async (event) => {
    const file = event.target.files?.[0];
    try {
      await prepareImport(file);
    } catch (error) {
      handleError(error);
    } finally {
      event.target.value = "";
    }
  });
  byId("import-cancel").addEventListener("click", () => {
    state.pendingImport = null;
    byId("import-dialog").close();
  });
  byId("import-accept").addEventListener("click", () => importData().catch(handleError));
  byId("confirm-cancel").addEventListener("click", () => byId("confirm-dialog").close());
  byId("confirm-accept").addEventListener("click", async () => {
    const action = state.confirmAction;
    state.confirmAction = null;
    byId("confirm-dialog").close();
    try {
      if (action) await action();
    } catch (error) { handleError(error); }
  });
  window.addEventListener("resize", () => { if (state.view === "review" && state.insights) drawWeightChart(state.insights.weights); });
  document.addEventListener("keydown", (event) => {
    const tab = event.target.closest('[role="tab"]');
    if (tab && ["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) {
      const tabs = [...tab.closest('[role="tablist"]').querySelectorAll('[role="tab"]')];
      const index = tabs.indexOf(tab);
      const next = event.key === "Home" ? 0 : event.key === "End" ? tabs.length - 1 : (index + (event.key === "ArrowRight" ? 1 : -1) + tabs.length) % tabs.length;
      event.preventDefault(); tabs[next].focus(); tabs[next].click(); return;
    }
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k" && !document.querySelector("dialog[open]")) { event.preventDefault(); openCaptureDialog(); }
    if (event.key === "/" && !event.metaKey && !event.ctrlKey && !event.altKey && !event.target.closest("input, textarea, select") && !document.querySelector("dialog[open]")) { event.preventDefault(); openSearchDialog(); }
  });
  for (const id of ["log-dialog", "item-dialog", "weekly-review-dialog", "evidence-dialog", "adjustment-dialog", "adjustment-result-dialog"]) {
    byId(id).addEventListener("cancel", (event) => { event.preventDefault(); requestDialogClose(byId(id)); });
  }
  window.addEventListener("beforeunload", (event) => {
    if ([...document.querySelectorAll("dialog[open] form")].some((form) => isFormDirty(form) || form.dataset.saving === "true")) {
      event.preventDefault();
      event.returnValue = "";
    }
  });
}

async function boot() {
  LifeI18n.localize(document);
  renderIcons();
  buildLogTypePicker();
  wireEvents();
  byId("active-date").value = localToday();
  updateDateHeader();
  updatePreferences();
  await Promise.all([loadDashboard(), loadBooks()]);
  try {
    const view = sessionStorage.getItem("lifeos.return-view");
    sessionStorage.removeItem("lifeos.return-view");
    if (["today", "path", "journal", "review", "books", "system"].includes(view)) switchView(view);
  } catch { /* Browser storage is optional. */ }
}

function updatePreferences() {
  byId("language-preference").value = LifeI18n.language;
  byId("theme-preference").value = LifeI18n.theme;
  const dark = document.documentElement.dataset.theme === "dark";
  const label = t(dark ? "Helles Design aktivieren" : "Dunkles Design aktivieren");
  const button = byId("toggle-theme");
  button.title = label;
  button.setAttribute("aria-label", label);
  button.setAttribute("aria-pressed", String(dark));
  button.innerHTML = iconSvg(dark ? "sun" : "moon");
}

boot().catch(handleError);
