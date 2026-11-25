const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { test } = require('node:test');
const root = path.join(__dirname, '..');
const catalogue = JSON.parse(fs.readFileSync(path.join(root, 'web/locales.json'), 'utf8'));

function setup(stored = {}, dark = false, restricted = false) {
  const storage = new Map(Object.entries(stored));
  const element = {dataset:{},style:{},lang:''};
  let mediaChange;
  const context = vm.createContext({
    LIFE_TRANSLATIONS: catalogue,
    Intl, Event,
    document: {documentElement:element,querySelector:()=>null},
    localStorage: {
      getItem(key) { if (restricted) throw Error('blocked'); return storage.get(key); },
      setItem(key,value) { if (restricted) throw Error('blocked'); storage.set(key,value); },
    },
    matchMedia: () => ({matches:dark,addEventListener(type,callback){mediaChange=callback;}}),
  });
  vm.runInContext(fs.readFileSync(path.join(root, 'web/i18n.js'), 'utf8'),context);
  return {i18n:context.LifeI18n,element,storage,context};
}

test('German is the default independently of browser language',()=>{
  const {i18n,element}=setup();
  assert.equal(i18n.language,'de');
  assert.equal(element.lang,'de');
  assert.equal(i18n.t('Сегодня'),'Heute');
  assert.equal(i18n.number(75.5),'75,5');
});
test('English and Russian can be selected and the choice persists',()=>{
  const {i18n,storage}=setup();
  i18n.setLanguage('en');
  assert.equal(i18n.t('Книги'),'Books');
  assert.equal(i18n.number(75.5),'75.5');
  assert.equal(storage.get('lifeos.language'),'en');
  assert.equal(setup(Object.fromEntries(storage)).i18n.language,'en');
  i18n.setLanguage('ru');
  assert.equal(i18n.t('Книги'),'Книги');
  assert.equal(i18n.t('Sprache'),'Язык');
});
test('translations preserve dynamic user content exactly',()=>{
  const {i18n}=setup();
  const content='Моя книга {0} <script> & Heute';
  assert.equal(i18n.t('Добавить {0}',content),`${content} hinzufügen`);
  assert.equal(i18n.t(content),content);
  assert.equal(i18n.unit('минут на прогулке'),'минут на прогулке');
});
test('every catalogue entry has both translations and identical placeholders',()=>{
  for(const [key,value] of Object.entries(catalogue)) {
    const placeholders=text=>[...text.matchAll(/\{\d+\}/g)].map(match=>match[0]).sort();
    for(const language of ['de','en']) {
      assert.ok(value[language]?.trim(),`${language}: ${key}`);
      assert.deepEqual(placeholders(value[language]),placeholders(key),key);
      assert.doesNotMatch(value[language],/[А-Яа-яЁё]/,`${language}: ${key}`);
    }
  }
});
test('dark, light and OS themes work and persist without a reload',()=>{
  const {i18n,element,storage}=setup({},true);
  assert.equal(i18n.theme,'system');
  assert.equal(element.dataset.theme,'dark');
  i18n.setTheme('light');
  assert.equal(element.dataset.theme,'light');
  assert.equal(storage.get('lifeos.theme'),'light');
  i18n.setTheme('dark');
  assert.equal(element.style.colorScheme,'dark');
  i18n.setTheme('system');
  assert.equal(element.dataset.theme,'dark');
});
test('restricted browser storage and invalid preferences do not prevent startup',()=>{
  assert.equal(setup({},false,true).i18n.language,'de');
  const {i18n}=setup({'lifeos.language':'xx','lifeos.theme':'unknown'});
  assert.equal(i18n.language,'de');
  assert.equal(i18n.theme,'system');
});
test('canonical units translate but custom serving labels remain intact',()=>{
  const {i18n}=setup();
  assert.equal(i18n.serving('порция',2),'Portionen');
  assert.equal(i18n.serving('миска',1),'миска');
  assert.equal(i18n.unit('кг'),'kg');
  i18n.setLanguage('en');
  assert.equal(i18n.serving('Portion',1),'portion');
});
