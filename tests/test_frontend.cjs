const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { test } = require('node:test');

function element(value = '') {
  const classes = new Set();
  return {
    value, dataset: {}, textContent: '', innerHTML: '', disabled: false,
    classList: {
      add: (...values) => values.forEach(value => classes.add(value)),
      remove: (...values) => values.forEach(value => classes.delete(value)),
      contains: value => classes.has(value),
      toggle: (value, active) => active ? classes.add(value) : classes.delete(value),
    },
    setAttribute() {}, removeAttribute() {}, querySelectorAll: () => [], querySelector: () => null,
    focus() {},
  };
}

function app() {
  const nodes = new Map();
  const document = { getElementById: id => {
    if (!nodes.has(id)) nodes.set(id, element());
    return nodes.get(id);
  }};
  class TestFormData {
    constructor(form) { this.form = form; }
    entries() { return (this.form._entries || []).values(); }
  }
  const context = vm.createContext({ console, setTimeout, clearTimeout, FormData: TestFormData });
  context.LIFE_TRANSLATIONS = JSON.parse(fs.readFileSync(path.join(__dirname, '../web/locales.json'), 'utf8'));
  vm.runInContext(fs.readFileSync(path.join(__dirname, '../web/i18n.js'), 'utf8'), context);
  vm.runInContext('LifeI18n.setLanguage("ru")', context);
  context.document = document;
  const source = fs.readFileSync(path.join(__dirname, '../web/app.js'), 'utf8').replace('boot().catch(handleError);', '');
  vm.runInContext(source, context);
  const run = code => vm.runInContext(code, context);
  const form = document.getElementById('log-form');
  form.elements = Object.fromEntries(['id', 'nutrition_item_id', 'nutrition_quantity', 'calories', 'protein', 'fat', 'carbs', 'save_as_meal'].map(key => [key, element()]));
  form.dataset.type = 'nutrition';
  return { document, form, run, context };
}

test('experiment comparison shows the actual dates and a future observation start', () => {
  const { run } = app();
  const html = run(`adjustmentComparison({metadata:{start_date:'2026-11-02',baseline:{done:3,due:7}},current:{due:0},measurement_period:{start:'2026-11-03',end:null}})`);
  assert.match(html, /Наблюдение начнётся/);
  assert.match(html, /2026/);
  assert.match(html, /3 \/ 7/);
  assert.match(html, /0 \/ 0/);
  assert.doesNotMatch(html, /Invalid Date/);
});

test('experiment comparison retains the supplied complete observation interval', () => {
  const { run } = app();
  const html = run(`adjustmentComparison({metadata:{start_date:'2026-01-01',baseline:{}},current:{done:5,due:100},measurement_period:{start:'2026-01-01',end:'2026-04-10'}})`);
  assert.match(html, /5 \/ 100/);
  assert.match(html, /2026/);
  assert.doesNotMatch(html, /Наблюдение начнётся|Invalid Date/);
});

test('historical nutrition scales from its saved snapshot after the product changes', () => {
  const { form, run } = app();
  run('state.dashboard = {items:[{id:1,type:"food",metadata:{nutrition_basis:"100g",calories_per_100g:100,protein_per_100g:8}}]}');
  form.elements.nutrition_item_id.value = '1';
  form.elements.nutrition_quantity.value = '200';
  form.elements.calories.value = '120';
  form.elements.protein.value = '10';
  form.dataset.nutritionBasis = '100g';
  run('captureNutritionSnapshot()');
  form.elements.nutrition_quantity.value = '100';
  run('updateNutritionCalculation()');
  assert.equal(form.elements.calories.value, 60);
  assert.equal(form.elements.protein.value, 5);
  assert.equal(form.elements.nutrition_quantity.step, 'any');
});

test('manual recent portions scale even without a product card', () => {
  const { form, run } = app();
  form.dataset.nutritionBasis = 'serving';
  form.elements.nutrition_quantity.value = '1';
  form.elements.calories.value = '350';
  run('captureNutritionSnapshot()');
  form.elements.nutrition_quantity.value = '1.5';
  run('updateNutritionCalculation()');
  assert.equal(form.elements.calories.value, 525);
});

test('archived linked products remain selectable while editing history', () => {
  const { form, run } = app();
  run('state.dashboard = {items:[], related_items:[{id:7,type:"food",status:"archived",name:"Йогурт",metadata:{nutrition_basis:"100g"}}]}');
  run('fillLogItemSelect("nutrition",7)');
  assert.match(form.elements.nutrition_item_id.innerHTML, /value="7"/);
  assert.match(form.elements.nutrition_item_id.innerHTML, /Архив/);
  assert.equal(run('selectedLibraryItem(byId("log-form").elements.nutrition_item_id).id'), 7);
});

test('late responses cannot replace the newly selected day', async () => {
  const { document, run, context } = app();
  const pending = new Map();
  const rendered = [];
  context.testApi = path => new Promise(resolve => pending.set(path, resolve));
  context.testRender = value => rendered.push(value.date);
  run('api = testApi; renderDashboard = testRender; updateDateHeader = () => {}; loadRecentInputs = async () => {}');
  document.getElementById('active-date').value = '2026-10-20';
  const oldRequest = run('loadDashboard()');
  document.getElementById('active-date').value = '2026-10-21';
  const newRequest = run('loadDashboard()');
  pending.get('/api/dashboard?date=2026-10-21')({date:'2026-10-21'});
  await newRequest;
  pending.get('/api/dashboard?date=2026-10-20')({date:'2026-10-20'});
  await oldRequest;
  assert.deepEqual(rendered, ['2026-10-21']);
});

test('a refresh failure after saving is reported as saved and does not throw a save error', async () => {
  const { document, run } = app();
  run('loadDashboard = async () => { throw new Error("Сервер недоступен"); }');
  await run('refreshAfterSave()');
  assert.match(document.getElementById('connection-message').textContent, /Изменения сохранены/);
  assert.match(document.getElementById('connection-message').textContent, /Сервер недоступен/);
});

test('save locking rejects a second submission until completion', () => {
  const { form, run } = app();
  assert.equal(run('startFormSave(byId("log-form"))'), true);
  assert.equal(run('startFormSave(byId("log-form"))'), false);
  run('endFormSave(byId("log-form"))');
  assert.equal(run('startFormSave(byId("log-form"))'), true);
});

test('editing a book preserves service metadata and lets cleared page counts disappear', async () => {
  const { document, run, context } = app();
  const form = document.getElementById('item-form');
  form.dataset.originalMetadata = JSON.stringify({started_at:'2026-10-01', custom_tag:'personal', total_pages:300});
  form._data = {id:'9',type:'book',name:'Книга',area:'growth',reading_status:'progress',author:'Автор',total_pages:''};
  form.elements = {};
  document.getElementById('item-submit').querySelector = () => element();
  document.getElementById('item-dialog').close = () => {};
  let saved;
  context.testApi = async (path, options) => { saved = JSON.parse(options.body); return {}; };
  run('formDataObject = form => form._data; api = testApi; showToast = () => {}; refreshAfterSave = async () => {}');
  await run('submitItem({preventDefault(){},currentTarget:byId("item-form")})');
  assert.equal(saved.metadata.started_at, '2026-10-01');
  assert.equal(saved.metadata.custom_tag, 'personal');
  assert.equal(saved.metadata.total_pages, undefined);
  assert.equal(saved.metadata.reading_status, 'progress');
});

test('discard protection detects changes to any of several selected weekdays', () => {
  const { form, run } = app();
  form._entries = [['weekdays','0'],['weekdays','2']];
  run('rememberForm(byId("log-form"))');
  assert.equal(run('isFormDirty(byId("log-form"))'), false);
  form._entries = [['weekdays','2']];
  assert.equal(run('isFormDirty(byId("log-form"))'), true);
});

test('evidence edits preserve metadata, clear the next step and save the chosen date and direction', async () => {
  const { document, run, context } = app();
  const form = document.getElementById('evidence-form');
  form.dataset.originalMetadata = JSON.stringify({kind:'evidence', custom:'keep', next_step:'old'});
  form._data = {id:'8',title:'  Built a circuit  ',notes:'  Switch works  ',next_step:'',log_date:'2026-10-20',item_id:'3'};
  document.getElementById('evidence-dialog').close = () => {};
  let saved;
  context.testApi = async (path, options) => { saved = {path,...JSON.parse(options.body)}; };
  run('formDataObject = form => form._data; api = testApi; showToast = () => {}; refreshAfterSave = async () => {}');
  await run('submitEvidence({preventDefault(){},currentTarget:byId("evidence-form")})');
  assert.equal(saved.path, '/api/logs/8');
  assert.equal(saved.title, 'Built a circuit');
  assert.equal(saved.notes, 'Switch works');
  assert.equal(saved.item_id, 3);
  assert.equal(saved.log_date, '2026-10-20');
  assert.equal(saved.metadata.custom, 'keep');
  assert.equal(saved.metadata.next_step, '');
});

test('failed evidence saves retain the draft and unlock the form for retry', async () => {
  const { document, run, context } = app();
  const form = document.getElementById('evidence-form');
  form._data = {title:'A result',notes:'A working proof',log_date:'2026-10-27'};
  let closed = false;
  document.getElementById('evidence-dialog').close = () => { closed = true; };
  context.testApi = async () => { throw new Error('offline'); };
  run('formDataObject = form => form._data; api = testApi');
  await assert.rejects(run('submitEvidence({preventDefault(){},currentTarget:byId("evidence-form")})'), /offline/);
  assert.equal(closed, false);
  assert.equal(form._data.notes, 'A working proof');
  assert.equal(form.inert, false);
  assert.equal(document.getElementById('evidence-submit').disabled, false);
});

test('evidence remains plain text and does not turn user content into executable markup', () => {
  const { run } = app();
  const html = run('evidenceRow({id:1,log_date:"2026-10-27",title:"<img src=x onerror=alert(1)>",notes:"<script>bad()</script>",metadata:{next_step:"<a href=javascript:bad()>next</a>"}})');
  assert.doesNotMatch(html, /<script>|<img|<a\s/);
  assert.match(html, /&lt;script&gt;/);
  assert.match(html, /&lt;img/);
});

test('quick entry uses the selected date, ignores duplicate submissions and clears only after saving', async () => {
  const { document, run, context } = app();
  document.getElementById('active-date').value = '2026-10-21';
  document.getElementById('quick-action-input').value = '  Prepare a problem  ';
  const form = document.getElementById('quick-action-form');
  let finish, calls = [];
  context.testApi = (path, options) => { calls.push({path,...JSON.parse(options.body)}); return new Promise(resolve => {finish=resolve;}); };
  run('api = testApi; showToast = () => {}; refreshAfterSave = async () => {}');
  const pending = run('submitQuickAction({preventDefault(){},currentTarget:byId("quick-action-form")})');
  await run('submitQuickAction({preventDefault(){},currentTarget:byId("quick-action-form")})');
  assert.equal(calls.length, 1);
  assert.equal(calls[0].start_date, '2026-10-21');
  assert.equal(calls[0].name, 'Prepare a problem');
  assert.equal(calls[0].type, 'action');
  assert.equal(document.getElementById('quick-action-input').value.trim(), 'Prepare a problem');
  finish({id:1}); await pending;
  assert.equal(document.getElementById('quick-action-input').value, '');
  assert.equal(form.inert, false);
});

test('quick entry retains the draft and exposes an inline error when saving fails', async () => {
  const { document, run, context } = app();
  document.getElementById('quick-action-input').value = 'Keep my draft';
  document.getElementById('active-date').value = '2026-10-21';
  context.testApi = async () => { throw new Error('Offline'); };
  run('api = testApi');
  await run('submitQuickAction({preventDefault(){},currentTarget:byId("quick-action-form")})');
  assert.equal(document.getElementById('quick-action-input').value, 'Keep my draft');
  assert.equal(document.getElementById('quick-action-error').textContent, 'Offline');
  assert.equal(document.getElementById('quick-action-submit').disabled, false);
});

test('quick entry rejects whitespace without sending a request', async () => {
  const { document, run, context } = app();
  document.getElementById('quick-action-input').value = '   ';
  context.testApi = async () => { throw new Error('Must not send'); };
  run('api = testApi');
  await run('submitQuickAction({preventDefault(){},currentTarget:byId("quick-action-form")})');
  assert.equal(document.getElementById('quick-action-error').textContent, 'Введите действие');
});

test('search results keep the latest query when responses arrive out of order', async () => {
  const { run, context } = app();
  const pending = new Map();
  const rendered = [];
  context.testApi = path => new Promise(resolve => pending.set(path, resolve));
  context.testRender = query => rendered.push(query);
  run('api = testApi; renderSearchResults = testRender');
  const oldRequest = run('runSearch("старое")');
  const newRequest = run('runSearch("новое")');
  pending.get('/api/search?q=%D0%BD%D0%BE%D0%B2%D0%BE%D0%B5&limit=40')({results:[{title:'Новый результат'}]});
  await newRequest;
  pending.get('/api/search?q=%D1%81%D1%82%D0%B0%D1%80%D0%BE%D0%B5&limit=40')({results:[{title:'Старый результат'}]});
  await oldRequest;
  assert.deepEqual(rendered, ['новое']);
  assert.equal(run('state.searchResults[0].title'), 'Новый результат');
});

test('clearing search invalidates an in-flight query', async () => {
  const { run, context } = app();
  let resolve;
  context.testApi = () => new Promise(done => { resolve = done; });
  run('api = testApi; renderSearchResults = () => {}');
  const request = run('runSearch("привычка")');
  await run('runSearch("")');
  resolve({results:[{title:'Запоздалый результат'}]});
  await request;
  assert.equal(run('state.searchResults.length'), 0);
});

test('search errors appear in results and a subsequent query can recover', async () => {
  const { document, run } = app();
  run('api = async () => { throw new Error("Связь потеряна"); }');
  await run('runSearch("проект")');
  assert.match(document.getElementById('search-results').innerHTML, /Связь потеряна/);
  run('api = async () => ({results:[{title:"Проект"}]}); renderSearchResults = () => {}');
  await run('runSearch("проект")');
  assert.equal(run('state.searchResults[0].title'), 'Проект');
});

test('request feedback stays visible until overlapping requests finish, including failure', async () => {
  const { document, run, context } = app();
  const pending = new Map();
  let timer;
  context.setTimeout = callback => { timer = callback; return 1; };
  context.clearTimeout = () => {};
  context.testFetch = path => new Promise((resolve, reject) => pending.set(path, {resolve,reject}));
  run('fetchApi = testFetch');
  const first = run('api("first")');
  const second = run('api("second")');
  assert.equal(document.getElementById('page-progress').classList.contains('visible'), false);
  timer();
  pending.get('first').resolve({});
  await first;
  assert.equal(document.getElementById('page-progress').classList.contains('visible'), true);
  pending.get('second').reject(new Error('Offline'));
  await assert.rejects(second, /Offline/);
  assert.equal(document.getElementById('page-progress').classList.contains('visible'), false);
});

test('plan habit cards escape names and show linked context with a recoverable removal action', () => {
  const { run } = app();
  const html = run('renderPracticeCard({id:7,name:"<Чтение>",type:"routine",frequency:"daily",metadata:{goal_id:2,after_item_id:3,minimum:"1 страница",resource_url:"javascript:alert(1)"}}, [{id:2,name:"<Книги>"}],[{id:3,name:"После <кофе>"}])');
  assert.match(html, /&lt;Чтение&gt;/);
  assert.match(html, /&lt;Книги&gt;/);
  assert.match(html, /После &lt;кофе&gt;/);
  assert.match(html, /data-remove-practice="7"/);
  assert.match(html, /data-edit-item="7"/);
  assert.doesNotMatch(html, /javascript:|<Чтение>|<кофе>/);
});

test('habit removal asks for confirmation before changing anything and ignores non-active habits', async () => {
  const { run, context } = app();
  let confirmation;
  const removed = [];
  context.testConfirm = (title, message, action, options) => { confirmation = {title,message,action,options}; };
  context.testRemove = id => removed.push(id);
  run('state.dashboard={items:[{id:7,type:"routine",status:"active",name:"Чтение"},{id:8,type:"goal",status:"active"},{id:9,type:"routine",status:"archived"}]}; confirmAction=testConfirm; removePractice=testRemove');
  run('requestRemovePractice(8); requestRemovePractice(9)');
  assert.equal(confirmation, undefined);
  run('requestRemovePractice(7)');
  assert.equal(removed.length, 0);
  assert.match(confirmation.message, /Чтение/);
  assert.match(confirmation.message, /История сохранится/);
  assert.match(confirmation.message, /Архив/);
  await confirmation.action();
  assert.deepEqual(removed, [7]);
});

test('habit removal refreshes the plan after the existing archive API succeeds', async () => {
  const { run, context, document } = app();
  const card = element();
  document.querySelector = () => card;
  const requests = [];
  let refreshed = 0;
  context.testApi = async (path, options) => requests.push({path,method:options.method});
  context.testRefresh = async () => { refreshed += 1; };
  run('api=testApi; refreshAfterSave=testRefresh; showToast=()=>{}');
  await run('removePractice(7)');
  assert.deepEqual(requests, [{path:'/api/items/7',method:'DELETE'}]);
  assert.equal(refreshed, 1);
  assert.equal(card.inert, false);
});

test('failed habit removal keeps the card usable and does not report success', async () => {
  const { run, context, document } = app();
  const card = element();
  document.querySelector = () => card;
  let reported = false;
  context.testToast = () => { reported = true; };
  run('api=async()=>{throw new Error("Offline")}; showToast=testToast');
  await assert.rejects(run('removePractice(7)'), /Offline/);
  assert.equal(card.inert, false);
  assert.equal(reported, false);
});

test('today task rows expose permanent deletion for pending, completed and skipped tasks', () => {
  const { document, run } = app();
  run('state.dashboard={tasks:[{id:1,type:"action",name:"<First>",state:"pending"},{id:2,type:"action",name:"Second",state:"done"},{id:3,type:"routine",name:"Third",state:"skipped"}]}; renderTasks()');
  const html = document.getElementById('task-list').innerHTML;
  for (const id of [1,2,3]) assert.match(html, new RegExp(`data-delete-task="${id}"`));
  assert.match(html, /Удалить шаг «&lt;First&gt;» навсегда/);
  assert.doesNotMatch(html, /data-archive-item/);
});

test('permanent task deletion asks for explicit confirmation and identifies recurring tasks', async () => {
  const { run, context } = app();
  const confirmations = [];
  const deleted = [];
  context.testConfirm = (title,message,action,options) => confirmations.push({title,message,action,options});
  context.testDelete = id => deleted.push(id);
  run('state.dashboard={tasks:[{id:1,type:"action",name:"First"},{id:2,type:"routine",name:"Read"}]}; confirmAction=testConfirm; deleteTaskPermanently=testDelete; requestDeleteTask(99); requestDeleteTask(1); requestDeleteTask(2)');
  assert.equal(confirmations.length, 2);
  assert.equal(deleted.length, 0);
  assert.match(confirmations[1].title, /повторяющийся/);
  assert.match(confirmations[0].message, /First/);
  assert.match(confirmations[0].message, /Восстановить из архива нельзя/);
  assert.equal(confirmations[0].options.confirmLabel, 'Удалить навсегда');
  await confirmations[0].action();
  assert.deepEqual(deleted, [1]);
});

test('confirmed permanent deletion calls the dedicated API and refreshes the day', async () => {
  const { run, context, document } = app();
  const row = element(); document.querySelector = () => row;
  let request; let refreshed = 0;
  context.testApi = async (path,options) => { request = {path,method:options.method,body:JSON.parse(options.body)}; };
  context.testRefresh = async () => { refreshed += 1; };
  run('api=testApi; refreshAfterSave=testRefresh; showToast=()=>{}; state.libraryItems=[{id:1},{id:2}]');
  await run('deleteTaskPermanently(1)');
  assert.deepEqual(request, {path:'/api/items/1/permanent',method:'DELETE',body:{confirm:true}});
  assert.equal(refreshed, 1); assert.equal(row.inert, false);
  assert.equal(run('state.libraryItems.some(item=>item.id===1)'), false);
});

test('failed permanent deletion leaves the task usable and does not report success', async () => {
  const { run, context, document } = app();
  const row = element(); document.querySelector = () => row;
  let reported = false; context.testToast = () => { reported = true; };
  run('api=async()=>{throw new Error("Offline")}; showToast=testToast');
  await assert.rejects(run('deleteTaskPermanently(1)'), /Offline/);
  assert.equal(row.inert, false); assert.equal(reported, false);
});

test('reordering filtered tasks leaves hidden tasks in their original slots', () => {
  const { run } = app();
  const result = run('mergeVisibleTaskOrder([{id:1},{id:2},{id:3},{id:4},{id:5}],[5,1,3]).map(task=>task.id)');
  assert.deepEqual(Array.from(result), [5,2,1,4,3]);
  assert.throws(() => run('mergeVisibleTaskOrder([{id:1}],[1,1])'), /Неверный порядок/);
  assert.throws(() => run('mergeVisibleTaskOrder([{id:1}],[2])'), /Неверный порядок/);
});

test('task reordering saves the full merged list and the selected date', async () => {
  const { run, context, document } = app();
  document.getElementById('active-date').value = '2026-10-29';
  let sent; let refreshed = 0;
  context.testApi = async (path, options) => { sent = {path,payload:JSON.parse(options.body)}; };
  context.testRefresh = async () => { refreshed += 1; };
  run('state.dashboard={tasks:[{id:1},{id:2},{id:3}]}; api=testApi; refreshAfterSave=testRefresh; renderTasks=()=>{}; showToast=()=>{}');
  await run('saveTaskOrder([3,1])');
  assert.deepEqual(sent, {path:'/api/tasks/order',payload:{date:'2026-10-29',item_ids:[3,2,1]}});
  assert.equal(refreshed, 1);
  assert.equal(document.getElementById('task-list').inert, false);
});

test('failed order saving restores the displayed order and unlocks the list', async () => {
  const { run, context, document } = app();
  let error;
  context.testError = value => { error = value.message; };
  run('state.dashboard={tasks:[{id:1},{id:2}]}; api=async()=>{throw new Error("Offline")}; renderTasks=()=>{}; handleError=testError');
  await run('saveTaskOrder([2,1])');
  assert.deepEqual(Array.from(run('state.dashboard.tasks.map(task=>task.id)')), [1,2]);
  assert.equal(error, 'Offline');
  assert.equal(document.getElementById('task-list').inert, false);
});

test('order saving cannot overwrite a newly loaded day after a late failure', async () => {
  const { run, context } = app();
  let reject;
  context.testApi = () => new Promise((resolve, fail) => { reject = fail; });
  run('state.dashboard={tasks:[{id:1},{id:2}]}; api=testApi; renderTasks=()=>{}; handleError=()=>{}');
  const pending = run('saveTaskOrder([2,1])');
  run('state.dashboard={tasks:[{id:3}]}');
  reject(new Error('Offline'));
  await pending;
  assert.deepEqual(Array.from(run('state.dashboard.tasks.map(task=>task.id)')), [3]);
});
