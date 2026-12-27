"""Check the language picker and translations offline with Python and Node.js."""
import json
import re
import subprocess
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Template(HTMLParser):
    def __init__(self):
        super().__init__()
        self.labels, self.options, self.scripts = set(), [], []
        self.in_picker = self.native_name = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script":
            self.scripts.append(attrs.get("src"))
        if tag == "select":
            self.in_picker = attrs.get("id") == "language"
        if self.in_picker and tag == "option":
            self.options.append(attrs["value"])
            self.native_name = "lang" in attrs
        for key in ("title", "alt", "placeholder", "aria-label"):
            if attrs.get(key):
                self.handle_data(attrs[key])

    def handle_endtag(self, tag):
        if tag == "option":
            self.native_name = False
        if tag == "select":
            self.in_picker = False

    def handle_data(self, text):
        if not self.native_name and re.search(r"[\u4e00-\u9fff]", text):
            self.labels.add(text.strip())


page = Template()
page.feed((ROOT / "index.html").read_text(encoding="utf8"))
assert page.options == ["auto", "zh", "ja", "en"]
scripts = ["/locales.js", "/system.js", "/i18n.js", "/themes.js", "/board.js"]
assert [src for src in page.scripts if src in scripts] == scripts

checks = r'''
const assert = require('node:assert/strict'), vm = require('node:vm'), fs = require('node:fs');
const translations = vm.runInNewContext(fs.readFileSync('locales.js', 'utf8') + '\nTRANSLATIONS');
const runtime = new vm.Script(fs.readFileSync('i18n.js', 'utf8'), {filename:'i18n.js'});
for (const key of labels) assert.ok(Object.hasOwn(translations, key), 'Missing label: ' + key);
const legend = labels.find(text => text.startsWith('DECI 分工'));
assert.ok(legend && labels.includes('D（决定）'));
for (const file of ['board.js','themes.js']) {
  for (const [,key] of fs.readFileSync(file,'utf8').matchAll(/\btr\('([^']+)'/g)) {
    assert.ok(Object.hasOwn(translations, key), file + ' missing label: ' + key);
  }
}
const slots = s => [...new Set(s.match(/\{\d+\}/g))].sort();
for (const [key, pair] of Object.entries(translations)) {
  assert.ok(Array.isArray(pair) && pair.length === 2, key);
  for (const text of pair) {
    assert.ok(typeof text === 'string' && text.trim(), key);
    assert.deepEqual(slots(text), slots(key), key);
  }
}

function check(saved, system, browser, pref, lang, blocked=false) {
  const events = [], window = {KANBAN_SYSTEM:system, dispatchEvent:e => events.push([e.type,e.detail])};
  const picker = {selectedOptions:[{textContent:'English'}]};
  window.addEventListener = picker.addEventListener = function(event, fn) { this[event] = fn; };
  class CustomEvent { constructor(type, options) { this.type = type; this.detail = options.detail; } }
  const storage = new Map([['kanban.language', saved]]);
  const localStorage = {getItem:k => storage.get(k), setItem:(k,v) => storage.set(k,v)};
  if(blocked){
    window.history={state:{language:saved},replaceState(value){this.state=value}};
    localStorage.getItem=localStorage.setItem=()=>{throw new Error('Storage disabled')};
  }
  const label = {data:' 跟随系统 ', parentElement:{matches:() => false}};
  const document = {
    documentElement:{}, title:'看板', body:{}, querySelectorAll:() => [],
    getElementById:id => id === 'language' ? picker : {},
    createTreeWalker:() => ({nextNode(){return this.currentNode = this.currentNode ? null : label}})
  };
  const key = '示例 {0} {1}';
  const ctx = vm.createContext({
    document, window, CustomEvent, localStorage, navigator:{language:browser}, NodeFilter:{SHOW_TEXT:4},
    TRANSLATIONS:{...translations, [key]:['例 {1} {0}', 'Sample {0} {1}']}
  });
  runtime.runInContext(ctx);
  const translated = text => lang === 'zh' ? text : translations[text][lang === 'ja' ? 0 : 1];
  assert.equal(vm.runInContext('UI_LANG', ctx), lang);
  assert.equal(vm.runInContext('UI_PREF', ctx), pref);
  assert.equal(picker.value, pref);
  assert.equal(document.documentElement.lang, lang === 'zh' ? 'zh-CN' : lang);
  assert.equal(document.title, translated('看板'));
  assert.equal(label.data, ' ' + translated('跟随系统') + ' ');
  assert.equal(ctx.tr(key, 0, '$&'), {zh:'示例 0 $&', ja:'例 $& 0', en:'Sample 0 $&'}[lang]);
  const decision = {zh:'D（决定）', ja:'D（決定）', en:'D (Decision)'}[lang];
  assert.equal(ctx.tr('D（决定）'), decision);
  assert.ok(ctx.tr(legend).includes(decision));
  assert.equal(ctx.tr('{0}（{1}） {2}', 'D', ctx.tr('决定'), 'A'), decision + (lang === 'ja' ? 'A' : ' A'));
  assert.equal(ctx.tr('Unknown {0}', 42), 'Unknown 42');
  window.languagechange();
  const target = pref === 'ja' ? 'auto' : 'ja';
  picker.value = target;
  picker.change();
  assert.equal(blocked?window.history.state.language:storage.get('kanban.language'), target);
  const expected = pref === 'auto' ? ['auto', target] : [target];
  assert.deepEqual(events, expected.map(value => ['kanban-language', value]));
}
check(undefined, 'ja', 'zh-CN', 'auto', 'ja');
check('auto', '', 'zh-Hant', 'auto', 'zh');
check('invalid', undefined, 'ja-JP', 'auto', 'ja');
check(undefined, '', 'fr-FR', 'auto', 'en');
check('ja', 'zh', 'zh', 'ja', 'ja', true);
check(undefined, 'zh', 'en', 'auto', 'zh', true);
for (const lang of ['zh','ja','en']) check(lang, 'en', 'ja-JP', lang, lang);
console.log('OK:', labels.length, 'static labels, translation slots and language preferences');
'''
subprocess.run(["node", "-"], cwd=ROOT, input=f"const labels = {json.dumps(sorted(page.labels))};\n" + checks,
               text=True, encoding="utf8", check=True)
