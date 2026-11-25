/* Real workspace records, rendered as an editable project map. */
globalThis.LifeOSProjectMap = (() => {
  "use strict";
  const TYPES = new Set(["project", "task", "note"]);
  const key = (type, id) => type + ":" + id;
  const normalize = text => String(text || "").trim().toLocaleLowerCase();
  const words = {
    title: ["Projektkarte", "Project map", "Карта проектов"],
    all: ["Alle Projekte", "All projects", "Все проекты"],
    search: ["Karte durchsuchen", "Search map", "Поиск по карте"],
    project: ["Projekt", "Project", "Проект"], task: ["Aufgabe", "Task", "Задача"], note: ["Notiz", "Note", "Заметка"],
    newnote: ["Neue Notiz", "New note", "Новая заметка"], newtask: ["Neue Aufgabe", "New task", "Новая задача"],
    save: ["Speichern", "Save", "Сохранить"], cancel: ["Abbrechen", "Cancel", "Отмена"],
    name: ["Titel", "Title", "Название"], body: ["Notiztext", "Note text", "Текст заметки"], edit: ["Notiz bearbeiten", "Edit note", "Редактировать заметку"],
    attach: ["Mit Projekt verbinden", "Connect to project", "Связать с проектом"], none: ["Ohne Projekt", "No project", "Без проекта"],
    select: ["Knoten auswählen", "Select a node", "Выберите узел"],
    hint: ["Projekte, Aufgaben und Notizen aus deinem Workspace. Ziehen verschiebt Knoten; die freie Fläche bewegt die Karte.", "Projects, tasks and notes from your workspace. Drag nodes to move them; drag empty space to pan.", "Проекты, задачи и заметки вашего Workspace. Перетаскивайте узлы, а за свободное место — всю карту."],
    wikihint: ["Mit [[Notiztitel]] auf eine vorhandene, eindeutig benannte Notiz verweisen.", "Use [[Note title]] to link to an existing uniquely named note.", "Используйте [[название заметки]] для связи с существующей заметкой с уникальным названием."],
    noscope: ["Noch keine Projekte. Eine Notiz kann auch ohne Projekt bestehen.", "No projects yet. A note can also stand alone.", "Проектов пока нет. Заметку можно создать и без проекта."],
    empty: ["Keine passenden Knoten.", "No matching nodes.", "Подходящих узлов нет."],
    open: ["Projekt öffnen", "Open project", "Открыть проект"],
    done: ["Erledigt", "Done", "Выполнено"],
    links: ["Verbindungen", "Connections", "Связи"],
    related: ["Verwandt mit", "Related to", "Связано с"], depends_on: ["Hängt ab von", "Depends on", "Зависит от"], part_of: ["Ist Teil von", "Part of", "Часть"],
    source: ["Von", "From", "Откуда"], target: ["Zu", "To", "Куда"], relation: ["Beziehung", "Relationship", "Отношение"],
    connect: ["Verbindung speichern", "Save connection", "Сохранить связь"], remove: ["Verbindung entfernen", "Remove connection", "Убрать связь"],
    parent: ["Aufgabe gehört zum Projekt", "Task belongs to project", "Задача принадлежит проекту"],
    wiki: ["Notizverweis", "Note link", "Ссылка заметки"],
    backlink: ["Verweise", "Linked notes", "Ссылки на заметки"],
    reset: ["Ansicht zentrieren", "Center view", "По центру"],
    zoomin: ["Vergrößern", "Zoom in", "Приблизить"], zoomout: ["Verkleinern", "Zoom out", "Отдалить"],
    nodes: ["Knotenliste", "Node list", "Список узлов"], position: ["Position speichern", "Save position", "Сохранить положение"],
    chooseproject: ["Bitte ein Projekt auswählen.", "Choose a project.", "Выберите проект."],
    invalid: ["Bitte zwei verschiedene Knoten wählen.", "Choose two different nodes.", "Выберите два разных узла."],
    draft: ["Entwurf bleibt erhalten, bis die Speicherung bestätigt ist.", "Draft stays here until saving is confirmed.", "Черновик сохраняется здесь до подтверждения записи."],
    drafts: ["Notizentwürfe", "Note drafts", "Черновики заметок"], duplicate: ["Diese Verbindung ist bereits vorhanden.", "This connection already exists.", "Такая связь уже существует."],
    archive: ["Notiz archivieren", "Archive note", "В архив"], restore: ["Archivierte Notizen", "Archived notes", "Архив заметок"],
    unarchive: ["Notiz wiederherstellen", "Restore note", "Вернуть заметку"],
    archiveask: ["Diese Notiz archivieren? Verbindungen und Text bleiben erhalten.", "Archive this note? Its text and connections are preserved.", "Отправить заметку в архив? Текст и связи сохранятся."],
  };
  function buildGraph(state, options = {}) {
    const nodes = [], edges = [], byKey = new Map();
    const add = node => { if (!byKey.has(node.key)) { byKey.set(node.key, node); nodes.push(node); } };
    for (const p of state.projects || []) {
      if (p.status === "archived") continue;
      add({ key: key("project", p.id), type: "project", id: p.id, title: p.title, record: p });
      for (const task of p.tasks || []) {
        add({ key: key("task", task.id), type: "task", id: task.id, title: task.title, record: task, projectId: p.id });
        edges.push({ id: "parent:" + task.id, source: key("task", task.id), target: key("project", p.id), kind: "part_of", implicit: "parent" });
      }
    }
    for (const n of state.notes || []) if (!n.archived) add({ key: key("note", n.id), type: "note", id: n.id, title: n.title, record: n });
    for (const relation of state.relations || []) {
      if (!TYPES.has(relation.source_type) || !TYPES.has(relation.target_type)) continue;
      const source = key(relation.source_type, relation.source_id), target = key(relation.target_type, relation.target_id);
      if (source !== target && byKey.has(source) && byKey.has(target)) edges.push({ id: relation.id, source, target, kind: relation.kind, record: relation });
    }
    const titles = new Map();
    for (const n of nodes.filter(n => n.type === "note")) {
      const title = normalize(n.title);
      if (!titles.has(title)) titles.set(title, []);
      titles.get(title).push(n);
    }
    for (const n of nodes.filter(n => n.type === "note")) {
      const seen = new Set();
      for (const match of String(n.record.body || "").matchAll(/\[\[([^\]\n]+)\]\]/g)) {
        const title = normalize(match[1].split("|")[0]);
        const candidates = titles.get(title) || [];
        if (candidates.length !== 1 || candidates[0].key === n.key || seen.has(candidates[0].key)) continue;
        const target = candidates[0].key;
        seen.add(target);
        edges.push({ id: "wiki:" + n.id + ":" + candidates[0].id, source: n.key, target, kind: "related", implicit: "wiki" });
      }
    }
    let visible = new Set(nodes.map(n => n.key));
    if (options.projectId) {
      const root = key("project", options.projectId);
      visible = new Set([root, ...nodes.filter(n => n.projectId === options.projectId).map(n => n.key)]);
      for (let pass = 0; pass < 2; pass++) {
        const prior = new Set(visible);
        for (const edge of edges) if (prior.has(edge.source) || prior.has(edge.target)) { visible.add(edge.source); visible.add(edge.target); }
      }
    }
    if (normalize(options.query)) {
      const query = normalize(options.query), matches = new Set(nodes.filter(n => visible.has(n.key) && normalize(n.title + " " + (n.record.body || "")).includes(query)).map(n => n.key));
      for (const n of nodes) if (matches.has(n.key) && n.projectId) matches.add(key("project", n.projectId));
      visible = matches;
    }
    return { nodes: nodes.filter(n => visible.has(n.key)), edges: edges.filter(e => visible.has(e.source) && visible.has(e.target)), allNodes: nodes, byKey };
  }
  const sessions = new Map();
  function relationshipExists(state, source, target, kind) {
    return buildGraph(state).edges.some(edge => edge.kind === kind && (edge.source === source && edge.target === target || kind === "related" && edge.source === target && edge.target === source));
  }
  function render(host, options) {
    const state = options.state, language = { de: 0, en: 1, ru: 2 }[options.lang] ?? 0;
    const t = name => (words[name] || [name, name, name])[language];
    const sessionKey = (state.space || "workspace") + ":" + (options.projectId || "all");
    if (!sessions.has(sessionKey)) sessions.set(sessionKey, { scope: options.projectId || "", query: "", selected: options.projectId ? key("project", options.projectId) : null, zoom: 1, left: 0, top: 0 });
    const s = sessions.get(sessionKey);
    s.noteDrafts ||= new Map();
    const hideEditor = () => { if (s.noteDraft) s.noteDrafts.set(s.noteDraft.id, s.noteDraft); s.noteDraft = null; s.panel = "selection"; };
    const activateNote = draft => { hideEditor(); s.noteDraft = s.noteDrafts.get(draft.id) || draft; s.noteDrafts.set(draft.id, s.noteDraft); s.panel = "note"; };
    const element = (tag, cls, text) => { const node = document.createElement(tag); if (cls) node.className = cls; if (text !== undefined) node.textContent = text; return node; };
    const button = (text, action, cls = "") => { const b = element("button", cls, text); b.type = "button"; b.onclick = action; return b; };
    const rerender = () => render(host, options);
    const save = mutate => options.commit(mutate);
    const field = (label, value, oninput, multiline = false, maxLength = 180) => {
      const wrapper = element("label", "pm-field"), input = element(multiline ? "textarea" : "input");
      wrapper.append(element("span", "", label), input); input.value = value || ""; input.maxLength = maxLength; input.oninput = () => oninput(input.value); return { wrapper, input };
    };
    const choose = (label, entries, value, change) => {
      const wrapper = element("label", "pm-field"), select = element("select");
      for (const [id, text] of entries) { const o = element("option", "", text); o.value = id; select.append(o); }
      select.value = value || ""; select.onchange = () => change(select.value); wrapper.append(element("span", "", label), select); return wrapper;
    };
    const projects = (state.projects || []).filter(p => p.status !== "archived");
    for (const draft of s.noteDrafts.values()) {
      const saved = (state.notes || []).find(n => n.id === draft.id && n.title === draft.title.trim() && n.body === draft.body && !n.archived);
      if (saved && draft.submitted) { s.noteDrafts.delete(draft.id); if (s.noteDraft?.id === draft.id) { s.selected = key("note", saved.id); s.noteDraft = null; s.panel = "selection"; } }
    }
    if (s.taskDraft?.submitted && (state.projects || []).some(p => (p.tasks || []).some(task => task.id === s.taskDraft.id))) s.taskDraft = null;
    host.replaceChildren(); host.classList.add("pm-host");
    const toolbar = element("div", "pm-toolbar"), filters = element("div", "pm-filters");
    filters.append(choose(t("project"), [["", t("all")], ...projects.map(p => [p.id, p.title])], s.scope, value => { s.scope = value; s.left = s.top = 0; rerender(); }));
    const search = field(t("search"), s.query, value => { s.query = value; draw(); }); search.input.type = "search"; filters.append(search.wrapper);
    const currentProject = () => { const n = buildGraph(state).byKey.get(s.selected); return n?.type === "project" ? n.id : n?.projectId || s.scope || projects[0]?.id || ""; };
    const newNote = () => { activateNote({ id: options.uid(), title: "", body: "", attachProject: currentProject(), fresh: true }); rerender(); };
    const actions = element("div", "pm-actions");
    actions.append(button("+ " + t("newnote"), newNote, "primary"), button("+ " + t("newtask"), () => { if (!projects.length) { options.notify(t("chooseproject"), true); return; } hideEditor(); s.taskDraft ||= { id: options.uid(), title: "", project: currentProject() }; s.panel = "task"; rerender(); }));
    if (s.noteDrafts.size) actions.append(button(t("drafts") + " · " + s.noteDrafts.size, () => { activateNote(s.noteDrafts.values().next().value); rerender(); }));
    toolbar.append(filters, actions); host.append(toolbar, element("p", "pm-hint", t("hint")));
    const columns = element("div", "pm-columns"), mapColumn = element("section", "pm-map-column"), inspector = element("aside", "pm-inspector");
    inspector.setAttribute("aria-label", t("select"));
    const zoomControls = element("div", "pm-zoom");
    const zoomText = element("span", "", Math.round(s.zoom * 100) + "%");
    const zoom = delta => { s.zoom = Math.min(1.6, Math.max(0.35, +(s.zoom + delta).toFixed(2))); draw(); };
    zoomControls.append(button("−", () => zoom(-0.15)), zoomText, button("+", () => zoom(0.15)), button(t("reset"), () => { s.zoom = 1; s.left = s.top = 0; draw(); }));
    zoomControls.children[0].setAttribute("aria-label", t("zoomout")); zoomControls.children[2].setAttribute("aria-label", t("zoomin"));
    const viewport = element("div", "pm-viewport"); viewport.tabIndex = 0; viewport.setAttribute("role", "region"); viewport.setAttribute("aria-label", t("title"));
    const spacer = element("div", "pm-spacer"), world = element("div", "pm-world"); spacer.append(world); viewport.append(spacer);
    viewport.onscroll = () => { s.left = viewport.scrollLeft; s.top = viewport.scrollTop; };
    let pan = null;
    viewport.onpointerdown = e => { if (e.target !== viewport && e.target !== world && e.target !== spacer && e.target.tagName?.toLowerCase() !== "svg") return; pan = { x: e.clientX, y: e.clientY, left: viewport.scrollLeft, top: viewport.scrollTop }; viewport.setPointerCapture(e.pointerId); };
    viewport.onpointermove = e => { if (pan) { viewport.scrollLeft = pan.left - e.clientX + pan.x; viewport.scrollTop = pan.top - e.clientY + pan.y; } };
    viewport.onpointerup = viewport.onpointercancel = () => { pan = null; };
    const nodeList = element("details", "pm-node-list"), listSummary = element("summary", "", t("nodes")), listBody = element("div", "pm-node-list-body"); nodeList.append(listSummary, listBody);
    mapColumn.append(zoomControls, viewport, nodeList); columns.append(mapColumn, inspector); host.append(columns);
    function draw() {
      const graph = buildGraph(state, { projectId: s.scope, query: s.query });
      world.replaceChildren(); listBody.replaceChildren(); zoomText.textContent = Math.round(s.zoom * 100) + "%";
      const positions = new Map((state.mapPositions || []).map(p => [key(p.type, p.id), { x: p.x, y: p.y }]));
      const nodePositions = new Map();
      const width = Math.max(740, Math.min(6, Math.ceil(Math.sqrt(graph.nodes.length || 1))) * 245 + 50);
      graph.nodes.forEach((node, index) => nodePositions.set(node.key, positions.get(node.key) || { x: 35 + (index % Math.max(1, Math.floor((width - 50) / 245))) * 245, y: 35 + Math.floor(index / Math.max(1, Math.floor((width - 50) / 245))) * 155 }));
      const minX = Math.min(0, ...[...nodePositions.values()].map(p => p.x - 25));
      const minY = Math.min(0, ...[...nodePositions.values()].map(p => p.y - 25));
      const offset = { x: -minX, y: -minY };
      const actualWidth = Math.max(width, ...[...nodePositions.values()].map(p => p.x + offset.x + 260));
      const height = Math.max(450, ...[...nodePositions.values()].map(p => p.y + offset.y + 180));
      world.style.width = actualWidth + "px"; world.style.height = height + "px"; world.style.transform = `scale(${s.zoom})`;
      spacer.style.width = actualWidth * s.zoom + "px"; spacer.style.height = height * s.zoom + "px";
      const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"); svg.setAttribute("width", actualWidth); svg.setAttribute("height", height); svg.classList.add("pm-edges"); svg.setAttribute("aria-hidden", "true");
      const defs = document.createElementNS(svg.namespaceURI, "defs"), marker = document.createElementNS(svg.namespaceURI, "marker"); marker.id = "pm-arrow"; marker.setAttribute("viewBox", "0 0 10 10"); marker.setAttribute("refX", "9"); marker.setAttribute("refY", "5"); marker.setAttribute("markerWidth", "6"); marker.setAttribute("markerHeight", "6"); marker.setAttribute("orient", "auto-start-reverse"); const triangle = document.createElementNS(svg.namespaceURI, "path"); triangle.setAttribute("d", "M 0 0 L 10 5 L 0 10 z"); marker.append(triangle); defs.append(marker); svg.append(defs); world.append(svg);
      const lines = graph.edges.map(edge => { const path = document.createElementNS(svg.namespaceURI, "path"); path.classList.add("pm-edge", "pm-edge-" + edge.kind); if (edge.implicit) path.classList.add("pm-edge-implicit"); if (edge.kind !== "related") path.setAttribute("marker-end", "url(#pm-arrow)"); const title = document.createElementNS(svg.namespaceURI, "title"); title.textContent = t(edge.implicit || edge.kind); path.append(title); svg.append(path); return { edge, path }; });
      const redrawLines = () => lines.forEach(({ edge, path }) => { const a = nodePositions.get(edge.source), b = nodePositions.get(edge.target); if (!a || !b) return; const ax = a.x + offset.x + 105, ay = a.y + offset.y + 48, bx = b.x + offset.x + 105, by = b.y + offset.y + 48, dx = bx - ax, dy = by - ay; const boundary = 1 / Math.max(Math.abs(dx) / 110, Math.abs(dy) / 55, 1); const x1 = ax + dx * boundary, y1 = ay + dy * boundary, x2 = bx - dx * boundary, y2 = by - dy * boundary; path.setAttribute("d", `M ${x1} ${y1} C ${x1} ${(y1 + y2) / 2} ${x2} ${(y1 + y2) / 2} ${x2} ${y2}`); });
      redrawLines();
      for (const node of graph.nodes) {
        const pos = nodePositions.get(node.key), item = button("", () => { s.selected = node.key; hideEditor(); draw(); inspect(); }, "pm-node pm-node-" + node.type + (s.selected === node.key ? " pm-selected" : ""));
        item.setAttribute("data-node-key", node.key); item.setAttribute("aria-label", t(node.type) + ": " + node.title); item.append(element("span", "pm-node-type", t(node.type)), element("strong", "", node.title));
        if (node.type === "task" && node.record.done) item.append(element("span", "pm-node-status", "✓ " + t("done")));
        const place = () => { item.style.left = pos.x + offset.x + "px"; item.style.top = pos.y + offset.y + "px"; }; place();
        let drag = null, suppressClick = false;
        item.onpointerdown = e => { if (e.button !== 0) return; e.stopPropagation(); drag = { x: e.clientX, y: e.clientY, px: pos.x, py: pos.y }; suppressClick = false; item.setPointerCapture(e.pointerId); };
        item.onpointermove = e => { if (!drag) return; const dx = (e.clientX - drag.x) / s.zoom, dy = (e.clientY - drag.y) / s.zoom; if (Math.abs(dx) + Math.abs(dy) > 4) suppressClick = true; if (suppressClick) { pos.x = Math.max(-90000, Math.min(90000, Math.round(drag.px + dx))); pos.y = Math.max(-90000, Math.min(90000, Math.round(drag.py + dy))); place(); redrawLines(); } };
        const click = item.onclick; item.onclick = e => { if (!suppressClick) click(e); suppressClick = false; };
        item.onpointerup = () => { if (drag && suppressClick) save(st => { const existing = (st.mapPositions ||= []).find(p => p.type === node.type && p.id === node.id); const update = { type: node.type, id: node.id, x: pos.x, y: pos.y }; if (existing) Object.assign(existing, update); else st.mapPositions.push(update); }); drag = null; };
        item.onpointercancel = () => { if (drag) { pos.x = drag.px; pos.y = drag.py; place(); redrawLines(); } drag = null; suppressClick = false; };
        world.append(item); listBody.append(button(t(node.type) + " · " + node.title, () => { s.selected = node.key; hideEditor(); draw(); inspect(); }, s.selected === node.key ? "selected" : ""));
      }
      if (!graph.nodes.length) world.append(element("p", "pm-empty", projects.length ? t("empty") : t("noscope")));
      viewport.scrollLeft = s.left; viewport.scrollTop = s.top;
    }
    function inspect() {
      inspector.replaceChildren();
      const graph = buildGraph(state), node = graph.byKey.get(s.selected);
      if (s.noteDraft && s.panel === "note") {
        const draft = s.noteDraft, form = element("form", "pm-form"); form.append(element("h2", "", t(draft.fresh ? "newnote" : "note")));
        const title = field(t("name"), draft.title, value => { draft.title = value; draft.submitted = false; }); title.input.required = true;
        const body = field(t("body"), draft.body, value => { draft.body = value; draft.submitted = false; }, true, 20000); body.input.rows = 9;
        form.append(title.wrapper, body.wrapper, element("p", "pm-hint", t("wikihint")));
        if (draft.fresh) form.append(choose(t("attach"), [["", t("none")], ...projects.map(p => [p.id, p.title])], draft.attachProject, value => draft.attachProject = value));
        const submit = element("button", "primary", t("save")); submit.type = "submit"; form.append(submit, button(t("cancel"), () => { s.noteDrafts.delete(draft.id); s.noteDraft = null; s.panel = "selection"; rerender(); }, "ghost"), element("p", "pm-hint", t("draft")));
        form.onsubmit = e => { e.preventDefault(); if (!draft.title.trim()) return; draft.submitted = true; const note = { id: draft.id, title: draft.title.trim(), body: draft.body, archived: false }; const relationId = draft.relationId ||= options.uid(); save(st => { const old = (st.notes ||= []).find(n => n.id === note.id); if (old) Object.assign(old, note); else st.notes.push(note); if (draft.fresh && draft.attachProject) (st.relations ||= []).push({ id: relationId, source_type: "note", source_id: note.id, target_type: "project", target_id: draft.attachProject, kind: "part_of" }); }); };
        inspector.append(form); return;
      }
      if (s.taskDraft && s.panel === "task") {
        const draft = s.taskDraft, form = element("form", "pm-form"); form.append(element("h2", "", t("newtask")));
        const title = field(t("name"), draft.title, value => draft.title = value); title.input.required = true; form.append(title.wrapper, choose(t("project"), projects.map(p => [p.id, p.title]), draft.project, value => draft.project = value));
        const submit = element("button", "primary", t("save")); submit.type = "submit"; form.append(submit, button(t("cancel"), () => { s.taskDraft = null; rerender(); }, "ghost"));
        form.onsubmit = e => { e.preventDefault(); if (!draft.title.trim() || !draft.project) return; draft.submitted = true; save(st => { const project = st.projects.find(p => p.id === draft.project); if (project) project.tasks.push({ id: draft.id, title: draft.title.trim(), done: false, scheduled: null }); }); }; inspector.append(form); return;
      }
      if (!node) inspector.append(element("h2", "", t("select")), element("p", "pm-hint", t("hint")));
      if (node) {
        inspector.append(element("span", "pm-node-type", t(node.type)), element("h2", "", node.title));
        if (node.type === "project") { inspector.append(element("p", "pm-note-body", node.record.outcome || ""), button(t("open"), () => options.openProject(node.id))); }
        if (node.type === "task") {
          const checked = element("input"); checked.type = "checkbox"; checked.checked = !!node.record.done;
          const label = element("label", "pm-check"); label.append(checked, element("span", "", t("done"))); checked.onchange = () => save(st => { const project = st.projects.find(p => p.id === node.projectId); const task = project?.tasks.find(task => task.id === node.id); if (task) task.done = checked.checked; }); inspector.append(label, button(t("open"), () => options.openProject(node.projectId)));
        }
        if (node.type === "note") {
          inspector.append(element("p", "pm-note-body", node.record.body || ""), button(t("edit"), () => { activateNote({ id: node.id, title: node.title, body: node.record.body || "", fresh: false }); rerender(); }));
          inspector.append(button(t("archive"), () => { if (!confirm(t("archiveask"))) return; save(st => { const note = st.notes.find(n => n.id === node.id); if (note) note.archived = true; }); }, "ghost"));
        }
        const relationSection = element("section", "pm-section"); relationSection.append(element("h3", "", t("links")));
        const neighbors = graph.edges.filter(e => e.source === node.key || e.target === node.key);
        for (const edge of neighbors) {
          const other = graph.byKey.get(edge.source === node.key ? edge.target : edge.source);
          const relation = element("div", "pm-connection"); relation.append(element("span", "pm-hint", edge.implicit ? t(edge.implicit) : t(edge.kind) + (edge.target === node.key && edge.kind !== "related" ? " ←" : " →")), button(other.title, () => { s.selected = other.key; rerender(); }));
          if (!edge.implicit) relation.append(button("×", () => save(st => { st.relations = st.relations.filter(r => r.id !== edge.id); }), "ghost"));
          relation.lastChild?.setAttribute("aria-label", !edge.implicit ? t("remove") + ": " + other.title : other.title); relationSection.append(relation);
        }
        inspector.append(relationSection);
        const form = element("form", "pm-form pm-section"); form.append(element("h3", "", t("connect")));
        const draft = s.linkDraft ||= {}; const available = graph.allNodes.filter(n => n.key !== node.key);
        let target = available.some(n => n.key === draft.target) ? draft.target : available[0]?.key || "", relationKind = draft.kind || "related";
        form.append(choose(t("target"), available.map(n => [n.key, t(n.type) + " · " + n.title]), target, value => { target = draft.target = value; }), choose(t("relation"), ["related", "depends_on", "part_of"].map(kind => [kind, t(kind)]), relationKind, value => { relationKind = draft.kind = value; }));
        const submit = element("button", "", t("connect")); submit.type = "submit"; submit.disabled = !available.length; form.append(submit);
        form.onsubmit = e => { e.preventDefault(); const other = graph.byKey.get(target); if (!other || other.key === node.key) { options.notify(t("invalid"), true); return; } if (relationshipExists(state, node.key, other.key, relationKind)) { options.notify(t("duplicate"), true); return; } const relationId = options.uid(); save(st => (st.relations ||= []).push({ id: relationId, source_type: node.type, source_id: node.id, target_type: other.type, target_id: other.id, kind: relationKind })); }; inspector.append(form);
        const stored = (state.mapPositions || []).find(p => p.type === node.type && p.id === node.id);
        const position = element("form", "pm-form pm-section"); const x = field("X", String(stored?.x || 0), () => {}), y = field("Y", String(stored?.y || 0), () => {}); x.input.type = y.input.type = "number"; x.input.min = y.input.min = "-90000"; x.input.max = y.input.max = "90000"; x.input.step = y.input.step = "1"; const submitPosition = element("button", "", t("position")); submitPosition.type = "submit"; position.append(x.wrapper, y.wrapper, submitPosition); position.onsubmit = e => { e.preventDefault(); const px = Number(x.input.value), py = Number(y.input.value); if (!Number.isFinite(px) || !Number.isFinite(py)) return; save(st => { const update = { type: node.type, id: node.id, x: px, y: py }; const old = (st.mapPositions ||= []).find(p => p.type === node.type && p.id === node.id); if (old) Object.assign(old, update); else st.mapPositions.push(update); }); }; inspector.append(position);
      }
      const archived = (state.notes || []).filter(n => n.archived);
      if (archived.length) { const details = element("details", "pm-section"); details.append(element("summary", "", t("restore") + " · " + archived.length)); for (const note of archived) details.append(button(note.title + " · " + t("unarchive"), () => save(st => { st.notes.find(n => n.id === note.id).archived = false; }))); inspector.append(details); }
    }
    draw(); inspect();
  }
  return { render, buildGraph, key, relationshipExists };
})();
