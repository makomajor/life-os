/* Explicit UI translations; user content is never passed through this catalogue. */
(function (root) {
  "use strict";
  const LANGUAGES = ["de", "en", "ru"];
  const THEMES = ["system", "light", "dark"];
  const LOCALES = { de: "de-DE", en: "en-GB", ru: "ru-RU" };
  const RU_PREFERENCES = {
    Darstellung: "Оформление", Sprache: "Язык", Design: "Тема", System: "Системная", Hell: "Светлая", Dunkel: "Тёмная",
    "Dunkles Design aktivieren": "Включить тёмную тему", "Helles Design aktivieren": "Включить светлую тему",
    "Systemeinstellung verwenden": "Использовать системную тему",
  };
  function readPreference(key, fallback, allowed) {
    try {
      const value = root.localStorage?.getItem(key);
      return allowed.includes(value) ? value : fallback;
    } catch { return fallback; }
  }
  function writePreference(key, value) {
    try { root.localStorage?.setItem(key, value); } catch { /* Preferences are optional in restricted browsers. */ }
  }
  let language = readPreference("lifeos.language", "de", LANGUAGES);
  let theme = readPreference("lifeos.theme", "system", THEMES);
  const media = root.matchMedia?.("(prefers-color-scheme: dark)");

  function t(key, ...args) {
    const entry = root.LIFE_TRANSLATIONS?.[key];
    const template = language === "ru" ? RU_PREFERENCES[key] || key : entry?.[language] || key;
    return template.replace(/\{(\d+)\}/g, (match, index) => index < args.length ? String(args[index] ?? "") : match);
  }
  function applyTheme() {
    const effective = theme === "system" ? (media?.matches ? "dark" : "light") : theme;
    if (root.document) {
      root.document.documentElement.dataset.theme = effective;
      root.document.documentElement.dataset.themePreference = theme;
      root.document.documentElement.style.colorScheme = effective;
      root.document.querySelector('meta[name="theme-color"]')?.setAttribute("content", effective === "dark" ? "#151917" : "#f6f7f4");
    }
    root.dispatchEvent?.(new Event("lifeos:theme-change"));
    return effective;
  }
  function setTheme(value) {
    if (!THEMES.includes(value)) return;
    theme = value;
    writePreference("lifeos.theme", theme);
    applyTheme();
  }
  function setLanguage(value) {
    if (!LANGUAGES.includes(value)) return;
    language = value;
    writePreference("lifeos.language", language);
    if (root.document) root.document.documentElement.lang = language;
  }
  function localize(container) {
    for (const node of container.querySelectorAll("[data-i18n]")) node.textContent = t(node.dataset.i18n);
    for (const attribute of ["title", "placeholder", "aria-label"]) {
      for (const node of container.querySelectorAll(`[data-i18n-${attribute}]`)) {
        node.setAttribute(attribute, t(node.getAttribute(`data-i18n-${attribute}`)));
      }
    }
  }
  function number(value, options = {}) {
    if (value == null || value === "") return "—";
    const numeric = Number(value);
    return Number.isFinite(numeric) ? new Intl.NumberFormat(LOCALES[language], { maximumFractionDigits: 3, ...options }).format(numeric) : "—";
  }
  function unit(value) {
    const canonical = { "кг": "кг", kg: "кг", "г": "г", g: "г", "стр.": "стр.", pages: "стр.", "S.": "стр.", "ч": "ч", h: "ч" };
    return canonical[value] ? t(canonical[value]) : value || "";
  }
  function serving(label, amount = 1) {
    const generic = !label || ["порция", "порции", "Portion", "Portionen", "portion", "portions"].includes(label);
    if (generic) return t(Number(amount) === 1 ? "порция" : "порции");
    return Number(amount) === 1 ? label : `× ${label}`;
  }

  root.LifeI18n = { t, number, unit, serving, localize, setLanguage, setTheme, applyTheme,
    get language() { return language; }, get locale() { return LOCALES[language]; }, get theme() { return theme; },
  };
  if (root.document) root.document.documentElement.lang = language;
  applyTheme();
  media?.addEventListener?.("change", () => { if (theme === "system") applyTheme(); });
  root.addEventListener?.("storage", (event) => {
    if (event.key === "lifeos.theme") {
      theme = readPreference("lifeos.theme", "system", THEMES);
      applyTheme();
    }
  });
})(globalThis);
