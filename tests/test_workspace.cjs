const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const ctx = vm.createContext({});
vm.runInContext(fs.readFileSync("web_workspace/server-client.js", "utf8"), ctx);
const diff = (a, b) => JSON.parse(JSON.stringify(ctx.LifeOSClient.diff(a, b)));
const blank = () => ({
  projects: [],
  habits: [],
  inbox: [],
  days: {},
  reviews: {},
  focus: null,
});
test("new project and task use ordered semantic commands", () => {
  const before = blank(),
    after = structuredClone(before);
  after.projects.push({
    id: "p",
    title: "Мой проект",
    outcome: "",
    status: "active",
    tasks: [{ id: "t", title: "Действие", done: false }],
  });
  assert.deepEqual(diff(before, after), [
    {
      kind: "project.upsert",
      data: { id: "p", title: "Мой проект", outcome: "", status: "active" },
    },
    {
      kind: "task.upsert",
      data: {
        id: "t",
        project: "p",
        title: "Действие",
        scheduled: null,
        done: false,
      },
    },
  ]);
});
test("day selection is navigation, a mark writes only that occurrence", () => {
  const before = blank();
  before.days["2026-11-10"] = {
    entries: [{ id: "h", title: "Water", status: "pending", note: "" }],
    selected: null,
  };
  const after = structuredClone(before);
  after.days["2026-11-10"].selected = "h";
  assert.deepEqual(diff(before, after), []);
  after.days["2026-11-10"].entries[0].status = "done";
  assert.deepEqual(diff(before, after), [
    {
      kind: "occurrence.mark",
      data: { id: "h", date: "2026-11-10", status: "done", note: "" },
    },
  ]);
});
test("inbox conversion is one ordered group; undo removes only the derived task", () => {
  const before = blank();
  before.projects = [
    { id: "p", title: "Project", outcome: "", status: "active", tasks: [] },
  ];
  before.inbox = [{ id: "n", title: "Idea", state: "new" }];
  const after = structuredClone(before);
  after.projects[0].tasks = [{ id: "from-n", title: "Idea", done: false }];
  Object.assign(after.inbox[0], { state: "task", project: "p" });
  assert.deepEqual(
    diff(before, after).map((c) => c.kind),
    ["task.upsert", "inbox.upsert"],
  );
  assert.deepEqual(
    diff(after, before).map((c) => c.kind),
    ["task.remove", "inbox.upsert"],
  );
});
test("definition changes never send old day snapshots back to the server", () => {
  const before = blank();
  before.habits = [
    { id: "h", title: "Old", phase: "Morgen", days: [0], archived: false },
  ];
  before.days.d = {
    entries: [{ id: "h", title: "Old", status: "done", note: "" }],
  };
  const after = structuredClone(before);
  after.habits[0].title = "New";
  assert.deepEqual(
    diff(before, after).map((c) => c.kind),
    ["habit.upsert"],
  );
  assert.equal(diff(before, after)[0].data.title, "New");
});
