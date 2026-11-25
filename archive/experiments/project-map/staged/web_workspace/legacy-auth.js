(() => {
  try {
    const language = localStorage.getItem("los-lang");
    if (["de", "en", "ru"].includes(language))
      localStorage.setItem("lifeos.language", language);
  } catch {
    /* Language preferences are optional. */
  }
  document.addEventListener("DOMContentLoaded", () => {
    const anchor = document.createElement("a");
    anchor.href = "/";
    anchor.className = "nav-button";
    anchor.textContent = "← Life OS Workspace";
    document.querySelector(".main-nav")?.prepend(anchor);
  });
  const original = window.fetch.bind(window);
  const csrf = original("/auth/status")
    .then((r) => r.json())
    .then((x) => x.csrf);
  window.fetch = async (input, options = {}) => {
    const method = (options.method || input?.method || "GET").toUpperCase();
    const url = new URL(
      typeof input === "string" ? input : input.url,
      location.href,
    );
    if (
      url.origin === location.origin &&
      !["GET", "HEAD", "OPTIONS"].includes(method)
    ) {
      const headers = new Headers(options.headers || input?.headers);
      headers.set("X-LifeOS-CSRF", await csrf);
      options = { ...options, headers };
    }
    const response = await original(input, options);
    if (url.origin === location.origin && response.status === 401)
      location.assign("/");
    return response;
  };
})();
