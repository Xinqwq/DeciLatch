"""Build the self-contained Pages board from the public UI and demo.py only."""
import base64
import hashlib
import json
from pathlib import Path

import demo

ROOT = Path(__file__).resolve().parent
TARGET = ROOT / "docs" / "demo" / "index.html"


def source(name):
    return (ROOT / name).read_text(encoding="utf-8")


def literal(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")


def relative(value):
    """Store offsets so builds are reproducible and the examples always look recent."""
    if isinstance(value, (tuple, list)):
        return [relative(item) for item in value]
    if isinstance(value, dict):
        return {k: v - demo.now if k in {"stamp", "updated", "synced"} else relative(v)
                for k, v in value.items()}
    return value


def pages_views():
    """Bind one review to an existing session in the static copy only."""
    views = relative(demo.views)
    for lang, (team, lead, tester) in {
        "zh": ("战斗组", "主策划", "测试"),
        "ja": ("バトル班", "リードプランナー", "テスター"),
        "en": ("Combat team", "Lead designer", "QA tester"),
    }.items():
        live = views[lang][1]
        card = live["native"]["verify"]
        sid = card["id"]
        live["external"][sid] = dict(
            id=sid, session=card["codexThread"], provider="Codex", pending=False,
            project=card["project"], title=card["title"], updated=card["updated"],
            status=live["scenes"][sid]["result"], report=card["preview"],
            assignee=team, D=lead, E=tester)
    return views


def section(text, start, end, replacement=""):
    # Stop on template drift instead of silently keeping local-only code.
    pos = text.index(start)
    return text[:pos] + replacement + text[text.index(end, pos + len(start)):]


LANGUAGE = """
window.addEventListener('kanban-language', ({detail:lang})=>{
  if (parent!==window && location.origin!=='null') {
    parent.postMessage({type:'decilatch-language',lang},location.origin);
    return;
  }
  const url=new URL(location.href);
  url.searchParams.set('lang',lang);
  location.replace(url);
});
"""

LANGUAGE_BUTTONS = """
const languages=$('language');
segments(languages,[['auto',''],['zh','中'],['ja','日'],['en','EN']],UI_PREF);
for(const button of languages.children){
  const key=button.value;
  button.title={auto:tr('跟随系统'),zh:'简体中文',ja:'日本語',en:'English'}[key];
  button.setAttribute('aria-label',button.title);
  if(key==='auto')button.append(icon('globe'));
  else button.lang=key==='zh'?'zh-CN':key;
}
"""

READ_ONLY = """
const epoch=Date.now();
const [sampleCards,sampleLive,sampleThreads]=JSON.parse(SAMPLE_JSON,
  (k,v)=>['stamp','updated','synced'].includes(k)?epoch+v:v)[UI_LANG];
async function api(path,body={}){
  if(path==='cards')return sampleCards;
  if(path==='thread')return sampleThreads[body.id] || [];
  if(path==='find')return Object.keys(sampleThreads).filter(id=>
    sampleThreads[id].some(message=>message.body.toLowerCase().includes(body.q)));
  throw new Error(tr('演示模式只读，不会修改数据或打开真实会话。'));
}
"""


def board_script(icons):
    js = source("board.js")
    js = section(js, "window.addEventListener('kanban-language'", "try{currentProject=", LANGUAGE)
    js = js.replace("function applyTheme(id){", LANGUAGE_BUTTONS + "function applyTheme(id){")
    js = section(js, "async function api(", "function date(", READ_ONLY)
    js = section(js, "async function refresh(", "async function load(")
    js = section(js, "  archiveReport(result.stats);", "  group();", """  live=sampleLive;
  data=result.cards.concat(Object.values(live.native),Object.values(live.ag));
  if(!Object.hasOwn(projectKeys,currentProject))currentProject='';
  $('last').textContent=tr('只读示例');
""")
    js = section(js, "function archiveReport(", "function buildMessages(")
    js = section(js, "  setInterval(", "\n});")
    js = section(js, "function viewSession(", "let taskId,",
                 "function viewSession(a){if(a){$('taskPanel').close();return openThread(a)}}\n")
    js = section(js, "  if(tid && !demo){", "title.onclick=()=>viewSession(item);", "  ")
    js = section(js, "  box.draggable=", "  const preview=previewText(item)",
                 "  foot.append(el('span','push'),action(tr('查看示例'),()=>viewSession(item),'original open-session'));\n")
    js = section(js, "    section.ondragover=", "    section.append(head,stack);")
    js = section(js, "function openMove(", "function automatic(", "function favorite(node){node.hidden=true}\n")
    js = section(js, "  const move=action(", "  if(automatic()){")
    js = section(js, "segments($('taskMode')", "segments($('quality')")
    js = section(js, "  $('taskName').value=$('taskSearch').value=", "  showTasks();")
    js = section(js, "async function changeTask(", "function subtaskCard(")
    js = section(js, "  if(t.title)foot.append(", "  if(child){")
    js = section(js, "  if(root===$('taskList'))foot.append(", "  return box;",
                 """  if(root!==$('taskList'))foot.append(action(tr('主任务进度'),()=>openTasks(t.parent),'original finish'));
  box.append(foot);
  box.onclick=e=>{if(child && !e.target.closest('button,input') && !getSelection().toString())viewSession(child)};
""")
    js = section(js, "  const grid=el('div','subgrid')", "  const scroll=root.querySelector('.subgrid')",
                 "  const grid=el('div','subgrid');\n  for(const t of tasks)grid.append(subtaskCard(t,root));\n")
    js = section(js, "  taskResults();", "function taskCard(", "}\n")
    js = section(js, "  if(parent)$('taskParent').append(", "  $('viewTask').textContent=",
                 "  if(parent)$('taskParent').append(action('↑ '+parent.title,()=>jumpToCard(parent)));\n")
    # Show already-bound assignments through their own session. There is no
    # import, claim, editing or separate synthetic thread in the public view.
    js = section(js, "const dispatchFields=", "const statuses=", """function assignmentFields(a){
  const r=live.external[a.id];
  return r?[r.assignee,r.D,r.E,r.report,statusText(r.status)]:[];
}
""")
    js = section(js, "segments($('dispatchState')", "function dispatchInfo(")
    js = section(js, "function readDispatch()", "const relationLabels=")
    js = section(js, "  if(!rows.length)body.append(el('div','empty',scope==='external'", "  root.replaceChildren(body);",
                 "  if(!rows.length)body.append(el('div','empty',tr('没有匹配的会话')));\n")
    js = section(js, "function pickLabel(", "function overviewCard(")
    js = section(js, "  if(externalId(a)){", "  foot.append(el('span','push'));")
    js = section(js, "let selection=[];", "const laneIcons=")
    js = section(js, "async function copyId(", "$('switchProject').onclick=")
    js = section(js, "$('sync').onclick=", "for(const dialog of")
    js = section(js, "$('state').onchange=", "const palette=$('palette')")
    js = section(js, "  $('newDispatch').hidden=", "  $('taskView').hidden=",
                 "  $('allView').hidden=scope!=='all';\n")
    # Demo review markers span different projects and have no scene-level score.
    js = section(js, "  const scenes=currentProject", "  const scrollAreas=", "  $('scenes').hidden=true;\n")
    # Scroll both axes inside the iframe. The list and the board scroll independently.
    js = section(js, "  target.scrollIntoView(", "  jumpTimer=setTimeout(", """  const list=target.closest('.list');
  const cardRect=target.getBoundingClientRect();
  list.scrollTop+=cardRect.top-list.getBoundingClientRect().top-Math.max(0,(list.clientHeight-cardRect.height)/2);
  const rail=narrow.matches?$('switches'):boardRoot;
  const destination=narrow.matches?rail.querySelector('[aria-current=true]'):target.closest('.lane');
  if(destination && rail.scrollWidth>rail.clientWidth){
    const rect=destination.getBoundingClientRect();
    rail.scrollLeft+=rect.left-rail.getBoundingClientRect().left-(rail.clientWidth-rect.width)/2;
  }
""")
    js = section(js, "    let keys=[];", "    columnPrefs.set(", """    let keys=['resume','confirm','inbox','archived'];
    try{
      const saved=localStorage.getItem('kanban.columns.'+projectKey());
      if(saved!==null)keys=saved.split(',');
    }catch{}
""")
    for old, new in [
        ("img.src='/icons/'+brand+'.svg'", "img.src=" + literal(icons) + "[brand]"),
        ("let demo=false", "let demo=true"),
        ("switchScope(scope);refresh();", "switchScope(scope);"),
        ("  if(!automatic() && !demo)top.append(move);", ""),
        ("  check.hidden=root!==$('taskList');", "  check.hidden=true;"),
        ("  check.onchange=()=>pick(t.id,check.checked);", ""),
        ("    if(root===$('taskList'))root.append(bar);", ""),
        ("    syncPicks();", ""),
        ("  bar.append(manage);", "  if(tasks.length)bar.append(manage);"),
        ("tr('管理验收')", "tr('子任务验收')"),
        ("tr('管理子任务')", "tr('子任务验收进度')"),
        ("tasks.length?tr('管理')", "tasks.length?tr('子任务验收')"),
        ("tr('管理「{0}」的子任务',a.title)", "tr('子任务验收进度')+' · '+a.title"),
        ("$('organizer').close();", ""),
        ("if(scope==='external')return openDispatch(r);", "if(scope==='external')return viewSession(a);"),
        ("if(onBoard){", "if(onBoard || scope==='external'){"),
        ("if(scope==='all' && a.scope!=='external'){", "if(scope==='all' || scope==='external'){"),
        ("if(scope==='external' && a.scope!=='external')foot.append(action(tr('原会话 ↗'),()=>viewSession(a)));", ""),
        ("if(r)foot.append(action(pending?tr('认领'):tr('派发详情'),()=>openDispatch(r)));", ""),
        ("(scope!=='external' || !!live.external[a.id].pending===($('dispatchView').value==='pending')) && ", ""),
        ("live.external[a.id]?.assignee,live.external[a.id]?.source,live.external[a.id]?.title", "...assignmentFields(a)"),
        ("a.project,a.note,statusText(a.label)].join", "a.project,a.note,statusText(a.label),...assignmentFields(a)].join"),
        ("if(!pending)top.append(pickBox(a));", ""),
        ("if(!pending)foot.append(relationButton(a));", ""),
        ("name.append(pickBox(a),relationButton(a));", ""),
        ("name.append(action(children.length?", "if(children.length)name.append(action(children.length?"),
        (",action(tr('管理'),()=>organize(lead.id))", ""),
        ("else if(g.kind==='group')summary.append(action(tr('添加成员'),()=>organize('',g.title)));", ""),
        (",starred:tr('收藏')", ""),
        ("row.insertCell().append(fav);", ""),
        ("  segments($('state'),Object.entries(states),item.state);",
         "  $('links').hidden=!$('sources').querySelector('button');"),
        ("scrollIntoView({block:", "scrollIntoView({container:'nearest',block:"),
    ]:
        if old not in js:
            raise ValueError(f"Board template changed near {old}")
        js = js.replace(old, new)
    return "\n".join(line.rstrip() for line in js.split("\n"))


def digest(text):
    return base64.b64encode(hashlib.sha256(text.encode()).digest()).decode()


def build():
    icons = {name: "data:image/svg+xml;base64," + base64.b64encode(source(f"icons/{name}.svg").encode()).decode()
             for name in ("kanban", "claude", "codex", "antigravity")}
    html = source("index.html").replace("/icons/kanban.svg", icons.pop("kanban"))
    html = html.replace('data-theme="apple"', 'data-theme="linear"', 1)
    html = section(html, '<label class="language-picker">', '<button id="sync"',
                   '<div class="segments" id="language" role="radiogroup" aria-label="界面语言"></div>\n  ')
    html = section(html, '<button id="newDispatch"', '<div class="segments" id="allView"')
    html = section(html, '<div id="dispatchBar"', '<div id="refine"')
    html = section(html, '<dialog id="movePanel"', '<dialog id="taskPanel"')
    html = section(html, '<div class="addtask">', '</dialog>',
                   '<p>演示模式只读，不会修改数据或打开真实会话。</p>\n')
    html = section(html, '<button id="about"', '</button>',
                   '<button id="about" disabled><span class="online"></span><span id="last" role="status"></span>')
    css = source("themes.css") + "\n" + section(source("board.css"), ".language-picker{", "#sync:disabled svg") + """
#stars {display:none!important}
#about:disabled {cursor:default;opacity:1;grid-template-columns:1fr}
#language {flex:none;gap:2px}
#language .segment {width:32px;padding:0}
@media (min-width:991px) and (max-width:1179px){h1 span{display:none}}
@media (max-width:720px){
  header {display:grid;grid-template-columns:max-content minmax(0,1fr) auto;
          grid-template-areas:"brand brand quick" "themes language language"}
  .brand {grid-area:brand;width:auto;margin:0}
  .product {flex:1}
  #quick {grid-area:quick}
  #themes {grid-area:themes;justify-self:start}
  #language {grid-area:language;justify-self:end}
}
@media (max-width:365px){#language .segment {width:30px}}
"""
    # Keep the app's change handler, preference persistence and OS language updates.
    i18n = section(source("i18n.js"), "    // Reloading", "    if(picker.value===")
    i18n = section(i18n, "  document.getElementById('languageCode')", "  const notify=")
    i18n = i18n.replace("  const temporary=", """  const lang=new URLSearchParams(location.search).get('lang');
  if(['zh','en','ja','auto'].includes(lang))return lang;
  const temporary=""")
    script = "\n".join([i18n, source("themes.js"), "document.addEventListener('DOMContentLoaded',()=>{",
                        board_script(icons), "});"]).replace("'kanban.", "'decilatch.demo.")
    translations = json.loads(source("locales.js").split("const TRANSLATIONS = ")[1].rstrip(";\n"))
    labels = html + script + "示例"
    locales = {key: text for key, text in translations.items() if key in labels}
    script = "'use strict';\nconst TRANSLATIONS=" + literal(locales) + ";\n" + script
    script = script.replace("SAMPLE_JSON", literal(literal(pages_views())))
    policy = (f"default-src 'none'; script-src 'sha256-{digest(script)}'; style-src 'sha256-{digest(css)}'; "
              "img-src data:; connect-src 'none'; base-uri 'none'; form-action 'none'; object-src 'none'")
    html = html.replace("<title>", f'<meta http-equiv="Content-Security-Policy" content="{policy}">\n<title>')
    html = html.replace("<head>", "<!-- Generated by build_demo.py from public demo fixtures. -->\n<head>")
    return section(html, '<script src=', '</head>', f'<style>{css}</style>\n<script>{script}</script>\n')


if __name__ == "__main__":
    page = build()
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_bytes(page.encode())
