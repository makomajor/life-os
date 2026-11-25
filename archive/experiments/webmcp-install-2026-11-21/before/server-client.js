/* Semantic command adapter shared by the workspace UI. No full-state writes. */
globalThis.LifeOSClient = (() => {
  const equal = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  function diff(before, after) {
    const commands = [];
    const add = (kind, data) => commands.push({ kind, data });
    const map = (rows) => new Map(rows.map((x) => [x.id, x]));
    const bp = map(before.projects),
      ap = map(after.projects);
    after.projects.forEach((p) => {
      const value = {
        id: p.id,
        title: p.title,
        outcome: p.outcome,
        status: p.status,
      };
      const old = bp.get(p.id);
      if (
        !old ||
        !equal(value, {
          id: old.id,
          title: old.title,
          outcome: old.outcome,
          status: old.status,
        })
      )
        add("project.upsert", value);
    });
    const tasks = (state) =>
      new Map(
        state.projects.flatMap((p) =>
          p.tasks.map((x) => [
            x.id,
            {
              id: x.id,
              project: p.id,
              title: x.title,
              scheduled: x.scheduled || null,
              done: !!x.done,
            },
          ]),
        ),
      );
    const bt = tasks(before),
      at = tasks(after);
    for (const [id, x] of at) if (!equal(bt.get(id), x)) add("task.upsert", x);
    for (const id of bt.keys()) if (!at.has(id)) add("task.remove", { id });
    const bh = map(before.habits);
    const habit = (h) => ({
      id: h.id,
      title: h.title,
      phase: h.phase,
      cue: h.cue || "",
      minimum: h.minimum || "",
      duration: h.duration || "",
      days: h.days,
      archived: !!h.archived,
    });
    after.habits.forEach((h) => {
      if (!bh.has(h.id) || !equal(habit(bh.get(h.id)), habit(h)))
        add("habit.upsert", habit(h));
    });
    if (
      !equal(
        before.habits.map((h) => h.id),
        after.habits.map((h) => h.id),
      )
    )
      add("habit.order", { ids: after.habits.map((h) => h.id) });
    const bi = map(before.inbox);
    const inbox = (n) => ({
      id: n.id,
      title: n.title,
      state: n.state,
      project: n.project || null,
    });
    after.inbox.forEach((n) => {
      if (!bi.has(n.id) || !equal(inbox(bi.get(n.id)), inbox(n)))
        add("inbox.upsert", inbox(n));
    });
    for (const [day, data] of Object.entries(after.days)) {
      const old = map(before.days[day]?.entries || []);
      data.entries.forEach((e) => {
        const previous = old.get(e.id);
        if (
          previous &&
          (previous.status !== e.status || previous.note !== e.note)
        )
          add("occurrence.mark", {
            id: e.id,
            date: day,
            status: e.status,
            note: e.note || "",
          });
      });
    }
    for (const [day, review] of Object.entries(after.reviews))
      if (!equal(before.reviews[day], review))
        add("review.save", {
          date: day,
          whatworked: review.whatworked || "",
          whatblocked: review.whatblocked || "",
          change: review.change || "",
        });
    if (
      before.focus !== after.focus ||
      before.focusOverride !== after.focusOverride
    )
      add("focus.set", { id: after.focus || null });
    return commands;
  }
  return { diff };
})();
