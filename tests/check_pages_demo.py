"""Offline checks for the public Pages artifact. Run with python -B tests/check_pages_demo.py."""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_demo


html = build_demo.TARGET.read_text(encoding="utf-8")
assert html == build_demo.build(), "Run python -B build_demo.py and include docs/demo/index.html"
assert html.count("<script") == html.count("</script>") == 1
assert html.count("<style>") == html.count("</style>") == 1
policy = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', html)[1]
for tag in ("script", "style"):
    text = html.split(f"<{tag}>")[1].split(f"</{tag}>")[0]
    assert f"{tag}-src 'sha256-{build_demo.digest(text)}'" in policy
for rule in ("default-src 'none'", "connect-src 'none'", "base-uri 'none'", "form-action 'none'"):
    assert rule in policy

script = html.split("<script>")[1].split("</script>")[0]
assert not re.search(r'\b(?:fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|setInterval|eval)\b', script)
assert not re.search(r'(?:localhost|127\.0\.0\.1|[a-z]:\\|file://|codex://|\.claude/projects|\.codex/)', html, re.I)
assert not re.search(r'\b(?:src|href)="(?!#|data:image/svg\+xml;base64,)', html)
assert set(re.findall(r"\bapi\('(\w+)'", script)) == {"cards", "find", "thread"}
assert "threads:sampleThreads" in script and "api('search'" not in script and "api('context'" not in script
assert not re.search(r'id="(?:newDispatch|importList|exportList|organize|organizer|groupPicked|exchange|dispatchPanel|dispatchBar)"', html)
assert not re.search(r'\b(?:openDispatch|commitDispatch|changeTask|saveRelations|canPurge)\(', script)
assert "purge-preview" not in html and 'id="purgePanel"' not in html
assert "if(scope==='external')return viewSession(a);" in script and "$('dispatchView')" not in script
assert "decilatch.demo." in script and "'kanban." not in script
assert "parent.postMessage({type:'decilatch-language',lang},location.origin)" in script
picker = html.split('<select id="language"', 1)[1].split("</select>", 1)[0]
assert re.findall(r'<option value="([^"]+)"', picker) == ["auto", "zh", "ja", "en"]
assert "picker.selectedOptions" in script and "localStorage.setItem(uiPreferenceKey,picker.value)" in script
assert "picker.value=UI_PREF" in script and "if(picker.value==='auto')notify('auto')" in script
assert re.search(r'<html [^>]*data-theme="linear"', html)
assert "const themeKey='decilatch.demo.theme'" in script and "localStorage.getItem(themeKey)" in script
assert 'grid-template-areas:"brand brand quick" "themes language language"' in html
assert "let keys=['resume','confirm','inbox','archived']" in script
assert "$('scenes').hidden=true" in script
jump = script.split("function jumpToCard(", 1)[1].split("function markRelation(", 1)[0]
assert "list.scrollTop" in jump and "rail.scrollLeft" in jump
drag = script.split("box.ondragstart=", 1)[1].split("box.ondragend=stopDrag", 1)[0]
assert "$('hideCount').textContent='+'+ids.length" in drag
assert "$('hideCount').textContent=hiddenIds.size" in script.split("function stopDrag()", 1)[1].split("function bindHide(", 1)[0]

encoded = script.split("=JSON.parse(", 1)[1].split(",\n", 1)[0]
views = json.loads(json.loads(encoded))
baseline = build_demo.relative(build_demo.demo.views)
assert set(views) == {"zh", "ja", "en"}
sample = build_demo.demo.sample
ids = {item["id"] for item in sample["sessions"]}
records = {row["id"]: row["scope"] for row in sample["records"]}
for lang, (cards, live, messages) in views.items():
    assert cards["demo"] and not cards["script"]
    assert [cards, dict(live, external={}), messages] == baseline[lang]
    assert not build_demo.demo.api("/live", {"lang": lang})["external"]
    assert set(live["external"]) == {"verify"}
    dispatch = live["external"]["verify"]
    linked = live["native"]["verify"]
    assert dispatch["session"] == dispatch["id"] == linked["codexThread"]
    assert dispatch["D"] and dispatch["E"] and dispatch["assignee"] and not dispatch["pending"]
    assert dispatch["status"] == live["scenes"]["verify"]["result"]
    assert dispatch["report"] == messages["verify"][-1]["body"]
    assert all(dispatch[key] == linked[key] for key in ("project", "title", "updated"))
    assert set(cards["projectKeys"].values()) == set(views["zh"][0]["projectKeys"])
    sessions = cards["cards"] + list(live["native"].values()) + list(live["ag"].values())
    assert set(messages) == {card["id"] for card in sessions} == ids | records.keys()
    assert {card["id"]: card["scope"] for card in sessions if card["id"] not in ids} == records
    for sid, scope in records.items():
        assert bool(messages[sid]) == (scope == "observer")
    for card in sessions:
        if card["scope"] == "agent":
            assert card["parent"] == live["tasks"][card["id"]]["parent"]
    assert all(not card["cwd"] and card["updated"] <= 0 for card in sessions)
    assert all(not card.get("agDesktop") for card in sessions)
    assert all(live["tasks"][key]["parent"] == parent for key, parent in build_demo.demo.sample["tasks"].items())
print(f"Pages demo OK: {len(views)} languages, {len(ids)} sessions + {len(records)} records each, network disabled")

# Exercise the shipped tab loop with the actual fixture and counting rules, without a DOM.
tab_check = r"""
const assert = require('node:assert/strict');
const tr = label => label, icon = id => id, inProject = () => true;
const el = (tag, cls, label) => label;
const tab = (label,count,active,click) => ({dataset:{},count,click,prepend(){}});
let scope='all';
const switchScope = key => { scope=key };
const [cards,live] = example;
const allCards=cards.cards.concat(Object.values(live.native),Object.values(live.ag));
let hiddenIds=new Set(), data=allCards;
const activeRows=data;
const captions=[], counts={}, tabs={append(item){
  if(typeof item==='string'){captions.push(item);return}
  const key=item.dataset.scope;
  item.click();
  assert.equal(scope,key);
  counts[key]=item.count;
}};
"""
tab_check += script[script.index("const scopes ="):script.index("const agStates =")]
tab_check += script[script.index("function automatic("):script.index("function column(")]
tab_check += script[script.index("const cardsById="):script.index("function taskLabel(")]
tab_check += script.split("tabs.replaceChildren();", 1)[1].split("const active=tabs.querySelector", 1)[0]
tab_check += """
assert.deepEqual(captions,['工作区','其他记录']);
assert.deepEqual(counts,{all:40,codex:16,ag:14,main:8,external:1,tasks:28,exec:1,agent:1,observer:1,empty:1});
assert.deepEqual(data.filter(a=>inScope(a,'external')).map(a=>a.id),['verify']);
console.log('Pages tabs OK: all sessions, bound assignment, subtasks, CLI, subagents, background logs and empty files');
"""
tab_check += script[script.index("function applyVisibility("):script.index("const restorePicks=")]
tab_check += """
const picks=new Set(['verify','strike']), counter={}, $=()=>counter;
const parent=live.tasks.verify.parent;
const accepted=childrenOf(parent,true);
applyVisibility(['verify']);
assert.equal(lookup('verify'),undefined);
assert.equal(counter.textContent,1);
assert.deepEqual([...picks],['strike']);
assert(!childrenOf(parent).some(t=>t.id==='verify'));
assert.deepEqual(childrenOf(parent,true),accepted);
applyVisibility(['strike','verify']);
assert.equal(counter.textContent,2);
assert.equal(picks.size,0);
assert.equal(data.length,allCards.length-2);
applyVisibility([]);
assert.deepEqual(data,allCards);
assert.deepEqual(childrenOf(parent),accepted);
"""
tab_check += script[script.index("function demoMatches("):script.index("async function showMatch(")]
tab_check += """
const demoThreads=example[2];
const query=(q,filters={})=>demoMatches({ids:data.filter(eligible).map(a=>a.id),q,...filters}).hits;
assert.deepEqual(new Set(query("还是").map(h=>h.provider)),new Set(["codex","ag","claude"]));
assert.equal(query("第一刀",{mine:true}).length,0);
assert.equal(query("第一刀",{provider:"claude"})[0].role,"assistant");
assert.equal(query("复测 12").length,1);
const repeated=query("18",{ids:["strike"]});
assert.equal(repeated.length,2);
assert.notEqual(repeated[0].mid,repeated[1].mid);
for(const h of repeated)assert.equal(demoThreads[h.id][h.mid].body,h.snippet);
applyVisibility(["strike"]);
assert.equal(query("一下普攻").length,0);
"""
subprocess.run(["node", "-"], input="const example=" + json.dumps(views["zh"]) + ";\n" + tab_check,
               text=True, encoding="utf8", check=True)

# Exercise the same language and media switching code as the landing page, without a browser.
site = build_demo.source("docs/index.html")
assert "connect-src 'none'" in site and "RACI" in site
assert re.findall(r'<b>([DECI])</b>', site) == list("DECIDECI")
assert 'data-i="retention"' in site and 'data-i="caveat"' not in site
assert build_demo.source("docs/themes.css") == build_demo.source("themes.css")
assert '<select' not in site and site.count('data-palette="') == 6
assert '<button id="lang"' in site and 'aria-controls="langChoices"' in site
choices = site.split('<div id="langChoices" role="listbox"', 1)[1].split("</div>", 1)[0]
assert re.findall(r'role="option"[^>]+value="(\w+)"', choices) == ["auto", "zh", "ja", "en"]
assert 'data-theme="linear"' in site and site.count('class="github"') == 2
assert (build_demo.ROOT / "docs/github.svg").is_file()
assert (build_demo.ROOT / "docs/openai.svg").is_file()
stage = site.split('<div class="stage"', 1)[1].split('</section>', 1)[0]
assert '<span class="mark knot"></span>' in stage
assert 'class="mark latch"><img src="kanban.svg"' in stage
assert stage.count('class="mark') == 5 and '<b>' not in stage
collaboration = site.split('<section id="collaboration"', 1)[1].split('</section>', 1)[0]
hitl = site.split('<section id="hitl"', 1)[1].split('</section>', 1)[0]
for logo in ('claude.svg', 'openai.svg', 'antigravity.svg'):
    assert logo in collaboration and logo in hitl
assert re.findall(r'<img [^>]*alt="([^"]+)"', hitl) == ['Codex', 'Antigravity', 'Claude']
assert hitl.split('<ul class="local-only">', 1)[1].split('</ul>', 1)[0].count('<li>') == 3
assert hitl.count('<output ') == 2 and 'data-i="claudeCase"' in hitl
assert 'id="film"' in site
assert re.findall(r'data-time="([\d.]+)"', site) == ["6", "10", "13.6", "16.4", "20", "26.4"] and "33 s" in site
readmes = {"zh": "README.md", "ja": "i18n/README.ja.md", "en": "i18n/README.en.md"}
players = set()
for lang, name in readmes.items():
    readme = build_demo.source(name)
    assert views[lang][0]["project"] in readme
    directory = (build_demo.ROOT / name).parent
    nav = re.findall(r'href="([^"]+)"', readme.splitlines()[1])
    assert {(directory / link).resolve() for link in nav} == {
        build_demo.ROOT / file for code, file in readmes.items() if code != lang}
    assert readme.count("<h1 ") == 1 and readme.count("<details") == readme.count("</details>")
    for link in re.findall(r'(?:src="|href="|\]\()([^"\s)]+)', readme):
        if link.startswith(("https://", "http://")):
            continue
        path, _, anchor = link.partition("#")
        target = directory / path.split("?")[0] if path else build_demo.ROOT / name
        assert target.exists(), (name, link)
        if anchor:
            assert target.read_text("utf-8").count(f'name="{anchor}"') == 1, (name, link)
    pages = "https://xinqwq.github.io/DeciLatch/"
    assert f"{pages}?lang={lang}#demo" in readme
    assert f"{pages}?lang={lang}#hitl" in readme and 'id="hitl"' in site and 'href="#hitl"' in site
    assert f'docs/board-{lang}.png"' in readme
    assert "#film" not in readme and ".mp4" not in readme.lower()
    [player] = re.findall(r'\n\nhttps://github\.com/user-attachments/assets/[0-9a-f-]{36}\n\n', readme)
    assert player not in players, f"{lang} must have its own localized video"
    players.add(player)
    assert 'name="setup"' in readme
    for media in (f"game-{lang}.mp4", f"poster-{lang}.jpg", f"wide-{lang}.webp", f"narrow-{lang}.webp"):
        assert (build_demo.ROOT / "docs" / media).is_file()

labels = dict(re.findall(r'data-i="(\w+)">([^<]+)<', site))
assert len(labels) == len(set(re.findall(r'data-i="(\w+)"', site)))
check = r"""
const assert = require('node:assert/strict');
const nodes = Object.entries(chinese).map(([i,textContent]) => ({dataset:{i},textContent}));
const location = new URL('https://example.org/DeciLatch/?lang=zh#demo');
const child = {location:{replace(url){this.href = url.href}}};
const elements = {'#wide':{},'#narrow':{},'#guide':{},'#preview':{contentWindow:child}, video:{setAttribute(){}}, '#lang':{}, '#pop':{}, '#play':{}};
const trigger = elements['#lang'], caption = {};
function mockButton(value, textContent) {
  return {value,textContent,dataset:{},setAttribute(k,v){this[k]=String(v)},focus(){document.activeElement=this}};
}
Object.assign(trigger,mockButton(),{querySelector:()=>caption,parentElement:{contains:t=>t===trigger || choices.includes(t)}});
const choices = ['auto','zh','ja','en'].map((value,i)=>mockButton(value,['Auto','简体中文','日本語','English'][i]));
elements['#langChoices']={hidden:true,children:choices};
const document = {title:'DeciLatch', documentElement:{}, querySelector:s=>elements[s],
  querySelectorAll:s=>s==='[data-i]'?nodes:s==='.legend>span, #roles dt'?roles:[]};
const roles = Array.from({length:8},()=>({classList:{toggle(name,value){this[name]=value}}}));
let observed = [], onView;
class IntersectionObserver {
  constructor(callback) { onView=callback; }
  observe(role) { observed.push(role); }
}
const window = {IntersectionObserver,addEventListener(name,fn){this[name]=fn}};
const history = {replaceState(_state,_title,url){location.href=url.href}};
const localStorage = {setItem(k,v){this[k]=v}};
"""
verify = r"""
assert.deepEqual(observed,roles);
for (const isIntersecting of [true,false]) {
  onView([{target:roles[2],isIntersecting},{target:roles[7],isIntersecting}]);
  assert.deepEqual(roles.filter(role=>role.classList['in-view']),isIntersecting?[roles[2],roles[7]]:[]);
}
function message(lang,origin=location.origin,source=child) {
  window.message({source,origin,data:{type:'decilatch-language',lang}});
}
message('ja','https://example.com');
message('en',location.origin,{});
message('../bad');
assert.equal(picker.value,'zh');
const press = key => trigger.parentElement.onkeydown({key, target:document.activeElement, preventDefault(){}});
trigger.onclick();
assert.equal(trigger['aria-expanded'],'true');
assert.equal(document.activeElement,choices[1]);
press('ArrowDown');
assert.equal(document.activeElement,choices[2]);
press('Escape');
assert.equal(document.activeElement,trigger);
assert.equal(trigger.value,'zh');
press('ArrowUp');
press('ArrowUp');
document.activeElement.onclick();
assert.equal(trigger.value,'auto');
assert.equal(trigger['aria-expanded'],'false');
assert.equal(location.searchParams.get('lang'),'auto');
assert.equal(localStorage[key],'auto');
assert.equal(child.location.href,location.origin+'/DeciLatch/demo/?lang=auto&v=12');
trigger.onclick();
window.pointerdown({target:child});
assert.equal(trigger['aria-expanded'],'false');
for (const lang of ['ja','en','zh']) {
  message(lang);
  assert.equal(location.hash,'#demo');
  assert.equal(trigger.value,lang);
  assert.equal(location.searchParams.get('lang'),lang);
  assert.deepEqual(choices.filter(b=>b['aria-selected']==='true').map(b=>b.value),[lang]);
  assert.equal(caption.textContent,choices.find(b=>b.value===lang).textContent);
  assert.equal(localStorage[key],lang);
  assert.equal(child.location.href,location.origin+'/DeciLatch/demo/?lang='+lang+'&v=12');
  assert(nodes.find(n=>n.dataset.i==='hint').textContent.includes(projectNames[lang]));
  assert(nodes.find(n=>n.dataset.i==='sixCards').textContent);
  assert.equal(video.poster,'poster-'+lang+'.jpg?v=13');
  assert.equal(video.src,'game-'+lang+'.mp4?v=13');
  assert.equal(elements['#guide'].href,'https://github.com/Xinqwq/DeciLatch'+(lang==='zh'?'':'/blob/main/i18n/README.'+lang+'.md')+'#setup');
  assert(nodes.every(n=>n.textContent && (lang==='zh')===(n.textContent===chinese[n.dataset.i])));
}
const result = nodes.find(n => n.dataset.i==='pending'), card = mockButton(), reset = mockButton();
const other = {dataset:{i:'pending'},textContent:chinese.pending};
nodes.push(other);
const buckets = ['hits','popups'].map((key,i) => Object.assign(mockButton(), {
  querySelector:()=>nodes.find(n=>n.dataset.i===key),
  getBoundingClientRect:()=>({left:i*100,right:i*100+90,top:100,bottom:160}),
  classList:{remove(){}}
}));
const matchMedia = ()=>({matches:true});
Object.assign(card,{style:{},classList:{add(){},remove(){}},setPointerCapture(){},hasPointerCapture:()=>false});
groupingExample({
  querySelector:key=>({'.sample-card':card,'.sample-reset':reset})[key],
  querySelectorAll:key=>key==='output'?[result,other]:buckets
});
const pointer = {pointerId:42,isPrimary:true,button:0,clientX:40,clientY:120};
card.onpointerdown(pointer);
window.keydown({key:'Escape'});
card.onpointerup({...pointer,type:'pointerup'});
assert.equal(result.textContent,chinese.pending);
card.onpointerdown(pointer);
card.onpointerup({...pointer,type:'pointerup'});
assert.equal(result.textContent,chinese.hits);
message('ja');
assert.equal(result.textContent,copy.hits[0]);
buckets[1].onclick();
assert.equal(result.textContent,copy.popups[0]);
assert.equal(other.textContent,copy.popups[0]);
assert.deepEqual(buckets.map(b=>b['aria-pressed']),['false','true']);
reset.onclick();
assert.equal(result.textContent,copy.pending[0]);
assert.equal(other.textContent,copy.pending[0]);
assert(buckets.every(b=>b['aria-pressed']==='false'));
console.log('Pages site OK: HITL examples, language switch, trusted frame, video, poster and README links');
"""
subprocess.run(["node", "-"], input="const chinese=" + json.dumps(labels) + ", projectNames="
               + json.dumps({lang: data[0]["project"] for lang, data in views.items()}) + ";\n" + check
               + build_demo.source("docs/site.js") + verify, text=True, encoding="utf8", check=True)
