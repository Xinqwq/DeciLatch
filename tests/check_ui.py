"""Check deployed styles, dependencies and API boundaries on the loopback board."""
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import board
import tray

with urlopen(board.URL + "/system.js", timeout=5) as response:
    assert response.headers.get_content_type() == "text/javascript"
    assert response.read().decode() == f'window.KANBAN_SYSTEM="{board.system_language()}";'
with TemporaryDirectory() as temp, patch.object(board, "LANGUAGE", Path(temp) / "pref"), \
        patch.object(tray, "set_language") as switch:
    for pref in ("ja", "en", "zh", "auto"):
        assert board.api("/language", {"preference": pref}) == {"ok": True}
        assert board.LANGUAGE.read_text() == pref
        switch.assert_called_with(board.system_language() if pref == "auto" else pref)
    try:
        board.api("/language", {"preference": "invalid"})
        raise AssertionError("Invalid language accepted")
    except ValueError:
        assert board.LANGUAGE.read_text() == "auto"

assert board.STATIC["/icons/kanban.svg"] == ("icons/kanban.svg", "image/svg+xml")
for url, (filename, mime) in board.STATIC.items():
    with urlopen(board.URL + url, timeout=5) as response:
        assert response.headers.get_content_type() == mime
        assert response.read() == (board.ROOT / filename).read_bytes()
        assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]
for blocked in ('/config.json', '/archive.sqlite3', '/.git/config', '/board.py'):
    try:
        urlopen(board.URL + blocked, timeout=5)
    except HTTPError as error:
        assert error.code == 404
    else:
        raise AssertionError(blocked)

html, js, css, themes, colors = [
    (board.ROOT / name).read_text(encoding='utf8')
    for name in ('index.html', 'board.js', 'board.css', 'themes.js', 'themes.css')
]
ids = re.findall(r' id="([^"]+)"', html)
assert len(ids) == len(set(ids)) and set(re.findall(r"\$\('([^']+)'\)", js)) <= set(ids)
assert set(re.findall(r'<select id="(\w+)"', html)) == {
    "language", "searchProject", "searchProvider", "searchGroup", "searchStatus"}
assert html.index('/themes.js') < html.index('/themes.css')
assert re.search(r'<link rel="icon"[^>]*href="/icons/kanban\.svg"', html)
assert '<img class="logo" src="/icons/kanban.svg"' in html and 'i-logo' not in html
palettes = set(re.findall(r'"(\w+)":', themes))
assert len(palettes) == 6 and palettes == set(re.findall(r'data-palette="(\w+)"', colors))
assert palettes == set(re.findall(r'data-theme="(\w+)"', colors))
# A shared segment height used to stretch a swatch into an oval.
assert "node.id==='themes'?'swatch':'segment'" in js
swatches = re.findall(r'\.swatch\{([^}]+)\}', css)
assert swatches and 'width:var(--diameter);height:var(--diameter)' in swatches[0]
assert all('height:' not in rule and 'width:' not in rule for rule in swatches[1:])
assert {"organizer", "allView", "relationKind", "pickMatches", "saveRelations"} <= set(ids)
purge_panel = html.split('<dialog id="purgePanel"', 1)[1].split('</dialog>', 1)[0]
assert 'class="close" type="button" autofocus' in purge_panel and 'id="purgeConfirm"' in purge_panel
assert set(re.findall(r"([a-z]+):tr\(", re.search(r"const relationLabels=\{([^}]+)", js)[1])) == {
    "task", "group", "related"
}
for brand in ('codex', 'claude', 'antigravity', 'kanban'):
    svg = (board.ROOT / 'icons' / (brand+'.svg')).read_text(encoding='utf8')
    assert 'currentColor' not in svg and '#' in svg
    if brand=='claude':
        assert '#D97757' in svg
assert {'dispatchPanel','chooseProject','dispatchBar','bindList','runExchange'} <= set(ids)
assert {"switchProject","projectPanel","projectFilter","crossProject"} <= set(ids)
assert "kanban.project" in js and "unified?overviewCard(item)" in js
assert "['flat',tr('看板')]" in js and "查看全组" in js
assert "taskOutline(a,children)" in js and "function orderedSessions(rows," in js
assert ".relation-tag" in css and ".task-outline" in css
assert {"columnPicker","columnLabel","columnList","showColumns"} <= set(ids)
assert re.search(r'<input id="query"[^>]*></label>\s*<details id="columnPicker"', html)
assert "kanban.columns." in js and "visibleRows(rows)" in js and "jump-target" in css
assert "pointerover" in js and "pointerout" in js and "#board.tracing" in css
if node := shutil.which("node"):
    subprocess.run([node, '--check', board.ROOT / 'decilatch/main.mjs'], check=True)
    order = js[js.index("const contactIndex="):js.index("const boardRoot=")]
    sessions = js[js.index("function sessionLabel("):js.index("let taskId,")]
    sessions += js[js.index("function sourceName("):js.index("function externalId(")]
    subprocess.run([node, "-"], check=True, text=True, encoding="utf8", input=order+sessions+r'''
const tr=s=>s;
const assert=require("node:assert/strict");
let demo=false;
const calls=[];
const api=async(path,body)=>calls.push([path,body]),toast=()=>{};
const $=()=>({close(){}}),openThread=a=>calls.push(["read",a.id]);
const icon=name=>name;
const el=(tag,cls,text)=>({text,prepend(mark){this.mark=mark},setAttribute(k,v){this[k]=v}});
const action=text=>({text,append(mark){this.mark=mark},setAttribute(k,v){this[k]=v}});
for(const [card,mark,label] of [
  [{scope:"codex",codexThread:"cx"},"codex","Codex"],
  [{scope:"ag",agDesktop:true},"ag","Antigravity"],
  [{scope:"main"},"main","Claude Code"]
]){
  const src=agentMark(card),button=sessionAction(card);
  assert.equal(src.text,"");
  assert.equal(src.mark,mark);
  assert.equal(src["aria-label"],label);
  assert.equal(button.text,mark==="main"?"原文":"打开");
  assert.equal(button.mark,mark==="main"?undefined:"up-right");
}
viewSession({id:"ag-desktop",scope:"ag",agDesktop:true});
viewSession({id:"ag-cli",scope:"ag",agDesktop:false});
viewSession({scope:"codex",codexThread:"original"});
assert.deepEqual(calls,[["open",{antigravity:"ag-desktop"}],["read","ag-cli"],["open",{thread:"original"}]]);
demo=true;
viewSession({id:"ag-example",scope:"ag",agDesktop:true});
viewSession({id:"cx-example",scope:"codex",codexThread:"example"});
assert.deepEqual(calls.slice(-2),[["read","ag-example"],["read","cx-example"]]);
assert.equal(sessionLabel({codexThread:"example"}),"查看示例");
assert.equal(sessionAction({codexThread:"example"}).text,"查看示例");
const live={tasks:{c:{parent:"p"},d:{parent:"c"}}}, links={};
const relationsOf=id=>links[id] || [];
const childrenOf=id=>Object.keys(live.tasks).filter(k=>live.tasks[k].parent===id).map(id=>({id}));
function connect(kind,owner,...members){
  const group={kind,owner,items:members.map(id=>({id})),priority:1};
  if(kind==="task")group.lead={id:owner};
  for(const member of members){
    const link={group,kind,owner,member};
    (links[member]??=[]).push(link);
    if(kind==="task")(links[owner]??=[]).push(link);
  }
}
connect("task","p","c");connect("task","c","d");
connect("group","","x","y");connect("related","","a","b");
const sorted=ids=>orderedSessions([...ids].map(id=>({id}))).map(a=>a.id).join("");
assert.equal(sorted("1dxac2ybp"),"pcdxyab12");
assert.equal(sorted("1y2x"),"yx12");
connect("group","","b","x","p");
const mixed=sorted("1dxac2ybp");
assert.equal([...mixed].sort().join(""),"12abcdpxy");
assert.ok(mixed.includes("pcd"));
const lit=id=>[...relatedIds(id)].sort().join("");
assert.equal(lit("c"),"cdp");
assert.equal(lit("p"),"bcdpx");
assert.equal(lit("b"),"abpx");
assert.equal(lit("a"),"ab");
assert.equal(lit("z"),"z");
const sessions=[{id:"a"},{id:"j"},{id:"k"},{id:"l"}];
indexContacts(sessions,[
  {from:"j",to:"a",count:1,updated:2},
  {from:"j",to:"k",count:3,updated:3},
  {from:"a",to:"j",count:2,updated:4},
  {from:"k",to:"l",count:1,updated:5},
  {from:"j",to:"j",count:2,updated:5},
  {from:"j",to:"unknown",count:1,updated:6}
]);
assert.deepEqual([...contactsOf("j")].map(x=>[x.peer.id,x.sent,x.received,x.updated]),[["a",1,2,4],["k",3,0,3]]);
assert.equal(lit("j"),"ajk");
assert.equal(lit("a"),"abj");
assert.equal(lit("k"),"jkl");
assert.equal(lit("b"),"abpx");
indexContacts(sessions,[]);
assert.equal(lit("j"),"j");
let project="A", mode="manual";
const projectKey=()=>project, sortMode=()=>mode;
const saved=new Map(),localStorage={getItem:k=>saved.get(k)};
assert.deepEqual(moveInList(["a","hidden","b"],["a","b"],0,1),["b","hidden","a"]);
saved.set(orderKey("groups"),JSON.stringify(["z","y","x"]));
const families=[{key:"x"},{key:"y"},{key:"z"},{key:"wait",waiting:true}];
const familyOrder=()=>placedRows(families,"groups").map(g=>g.key);
pinned.add("y");
assert.deepEqual(familyOrder(),["y","wait","z","x"]);
pinned.clear();
const old=readPlacement("groups"), before=familyOrder();
saved.set(orderKey("groups"),JSON.stringify(moveInList(old,before,0,1)));
assert.deepEqual(familyOrder(),["z","wait","y","x"]);
pinned.add("wait");assert.deepEqual(familyOrder(),["wait","z","y","x"]);
pinned.clear();assert.deepEqual(familyOrder(),["z","wait","y","x"]);
mode="recent";assert.deepEqual(familyOrder(),["x","y","z","wait"]);
togglePin(pinned,"z",false);
togglePin(pinned,"x",true);
togglePin(pinned,"z",true);
assert.equal(pinZone("z"),-1);
assert.deepEqual(familyOrder(),["y","wait","x","z"]);
mode="manual";assert.deepEqual(familyOrder(),["wait","y","x","z"]);
pinned=new Set(moveInList([...pinned],["x","z"].map(bottomKey),0,1));
assert.deepEqual(familyOrder(),["wait","y","z","x"]);
togglePin(pinned,"x",false);
assert.equal(pinned.has(bottomKey("x")),false);
assert.deepEqual(familyOrder(),["x","wait","y","z"]);
togglePin(pinned,"z",true);assert.equal(pinZone("z"),0);
assert.deepEqual(familyOrder(),["x","z","wait","y"]);
mode="manual";project="B";pinned.clear();
assert.deepEqual(readPlacement("groups"),[]);
const lane=orderedSessions([..."pcd12"].map(id=>({id})),true);
pinned.add("2");
const laneOrder=()=>placedRows(lane,"lane:doing").map(a=>a.id).join("");
assert.equal(laneOrder(),"2pcd1");
pinned.clear();
saved.set(orderKey("lane:doing"),JSON.stringify(["1",bundles.get("p"),"2"]));
assert.equal(laneOrder(),"1pcd2");
assert.equal(placedRows(lane,"lane:reply").map(a=>a.id).join(""),"pcd12");
const scope="all",picks=new Set(["p","c","other-group"]);
const origin={dataset:{dropGroup:"A"}},target={dataset:{dropGroup:"B"}};
const grid={closest:()=>origin,querySelectorAll:()=>[..."pcd"].map(id=>({dataset:{id}}))};
const card=id=>({dataset:{id},closest:()=>grid,querySelector:()=>true});
assert.equal(groupDrag(card("p")),undefined); // read-only demo
demo=false;
const transfer=groupDrag(card("p"));
assert.deepEqual(transfer,{ids:["p","c"],source:"A"});
assert.deepEqual(groupDrag(card("d")).ids,["d"]);
assert.equal(groupTarget(transfer,{closest:()=>origin}),null);
assert.equal(groupTarget(transfer,null),null);
assert.equal(groupTarget(transfer,{closest:()=>target}),target);
const saveRelations=(payload,dropped)=>{assert.equal(dropped,true);calls.push(payload)};
dropCards(transfer,target,false);
assert.deepEqual(calls.at(-1),{kind:"group",owner:"B",ids:["p","c"],moveFrom:["A"]});
dropCards(transfer,target,true);
assert.deepEqual(calls.at(-1).moveFrom,[]);
dropCards({ids:["x"]},target,false);
assert.deepEqual(calls.at(-1).moveFrom,[]);
''')
    relay_ui = js[js.index("const relayToggle="):js.index("let allMode=")]
    bulk_ui = (js[js.index("function pendingBatches("):js.index("function pendingRows(")] +
               js[js.index("function updateConfirmation("):js.index("async function confirmGroups(")])
    choices_ui = js[js.index("  const suggestions=named"):js.index("  filterGroups();")]
    group_ui = (js[js.index("const relationLabels="):js.index("const allStates=")] +
                js[js.index("function sourcesToMove("):js.index("function setupGroupAction(")] +
                js[js.index("function relationIndex("):js.index("const boardRoot=")] +
                js[js.index("function filterGroups("):js.index("function relResults(")])
    subprocess.run([node, "-"], check=True, text=True, encoding="utf8", input=r'''
const assert=require("node:assert/strict"), tr=s=>s;
''' + group_ui + r'''
const data=["a","x","b","y","z"].map(id=>({id})), lookup=id=>data.find(a=>a.id===id);
const hiddenIds=new Set(), eligible=()=>true, childrenOf=()=>[];
const live={tasks:{},relations:[["group","Books","a"],["group","Books","b"],
  ["group",pendingGroup,"x"],["group",pendingGroup,"z"]],autoGroups:{a:"Books",x:pendingGroup,z:pendingGroup}};
relationIndex();
assert.equal(collections[0].title,pendingGroup);
assert.deepEqual([...relatedIds("x")],["x"]);
assert.deepEqual([...relatedIds("a")],["a","b"]);
assert.equal(orderedSessions(data).map(card=>card.id).join(""),"abxyz");
const buttons=collections.map(g=>({value:g.title})), kind={value:"group"}, savingTask=false;
const fields={groupName:{value:"ook"},existingGroups:{children:buttons},saveRelations:{}}, $=id=>fields[id];
filterGroups();
assert.deepEqual(buttons.map(b=>b.hidden),[true,false]);
let selection,groupOnly=false;
const moveSources={hidden:true,querySelectorAll:()=>[]};
for(const [id,name,disabled] of [
  ["x","New",false],["a","New",false],["b","New",true],["b","Books",false],["x","  ",true]
]){
  selection=[id];fields.groupName.value=name;readyToSave();
  assert.equal(fields.saveRelations.disabled,disabled);
}
const el=()=>({}),action=(text,onclick)=>({onclick,prepend(){this.suggested=true}});
fields.existingGroups.replaceChildren=(...items)=>fields.existingGroups.children=items;
live.groupSuggestions={x:["Books","Books","Missing"]};
function choices(){
  const named=true,head=selection[0];
''' + choices_ui + r'''
  return fields.existingGroups.children;
}
fields.groupName.value="";
const options=choices();
assert.deepEqual(options.map(b=>b.value),["Books",pendingGroup]);
assert.ok(options[0].suggested && !fields.groupName.value);
options[0].onclick();assert.equal(fields.groupName.value,"Books");
selection.push("a");assert.ok(!choices().some(b=>b.suggested));
delete live.autoGroups.z;
live.groupFallbacks={z:["Books","Missing"]};
selection=["z"];assert.ok(choices()[0].suggested);
assert.deepEqual(groupOptions("z"),["Books"]);
''' + bulk_ui + r'''
collections.push({kind:"group",title:"Drafts"});
live.groupSuggestions.y=["Drafts"];
const batches=pendingBatches(["x","y","z","b"].map(lookup));
assert.deepEqual(batches.get("Books").map(a=>a.id),["x","z"]);
assert.deepEqual(batches.get(null).map(a=>a.id),["y","b"]);
const candidate=(id,first,closed=false)=>({closest:q=>q==="[data-id]"?
  {dataset:{id},querySelector:()=>first?{dataset:{first}}:null}:closed});
const boardRoot={querySelectorAll:()=>[candidate("x","Books"),candidate("z","Drafts"),
  candidate("a","Other",true),candidate("b"),candidate("x")]};
fields.confirmPicked={};fields.feedPicked={classList:{toggle(){}}};
fields.groupPicked={classList:{toggle(){}},prepend(){}};
let payload;
const icon=()=>({}),saveRelations=body=>payload=body;
const organize=(id,name,ids)=>{selection=ids;groupOnly=true};
const confirmGroups=(choices,first)=>payload={choices,first};
for(const id of ["x","z","b","a","filtered"])picks.add(id);
updateConfirmation();
fields.confirmPicked.onclick();
assert.deepEqual(payload,{choices:{x:"Books",z:"Drafts"},first:true});
fields.groupPicked.onclick();
assert.deepEqual(selection,["x","z","b"]);
const groups=choices();
assert.deepEqual(groups.map(b=>b.value),["Books","Drafts"]);
groups[1].onclick();
assert.deepEqual(payload,{kind:"group",owner:"Drafts",ids:["x","z","b"]});
for(const name of ["",pendingGroup,"Books","New"]){
  fields.groupName.value=name;readyToSave();
  assert.equal(fields.saveRelations.hidden,name!=="New");
}
moveSources.hidden=false;
fields.groupName.value="New";
readyToSave();
assert.ok(fields.saveRelations.disabled && groups.every(b=>b.disabled));
moveSources.querySelectorAll=()=>[{value:"Books"}];
readyToSave();
assert.ok(!fields.saveRelations.disabled && groups[0].disabled && !groups[1].disabled);
picks.clear();updateConfirmation();assert.ok(fields.confirmPicked.hidden && fields.groupPicked.hidden);
fields.relayToggle={setAttribute(){}};
let scope="all";
''' + relay_ui + r'''
for(const a of data)a.cliRelay=a.id!=="b";
live.tasks={x:{parent:"a"}};lookup("y").starred=true;
assert.deepEqual(relayRows(data).map(a=>a.id),["a","x","b","y"]);
assert.ok(!relayToggle.hidden);
pinned.add("z");assert.deepEqual(relayRows(data),data);pinned.clear();
revealedRelay="z";assert.deepEqual(relayRows(data),data);
revealedRelay="";scope="codex";assert.deepEqual(relayRows(data),data);assert.ok(relayToggle.hidden);
scope="all";showRelays=true;assert.deepEqual(relayRows(data),data);
''')
    sorting = js[js.index("const sorts="):js.index("function readSort(")]
    subprocess.run([node, "-"], check=True, text=True, encoding="utf8", input=r'''
const assert=require("node:assert/strict"), tr=s=>s, UI_LANG="en", sortChoices={value:"manual"};
const updated=a=>a.updated, projectText=s=>s, scope="all";
''' + sorting + r'''
const cards=[{id:"a",project:"P10",updated:20},{id:"b",project:"P2",updated:10},{id:"c",project:"P2",updated:30}];
const order=mode=>{sortChoices.value=mode;return [...cards].sort(compareSessions).map(x=>x.id).join("")};
assert.equal(order("recent"),"cab");
assert.equal(order("oldest"),"bac");
assert.equal(order("project"),"cba");
const group=[{items:[cards[0]]},{items:[cards[1],cards[2]]},{waiting:true,items:[]}];
const rank=new Map([["c",0],["b",1],["a",2]]);
assert.deepEqual(sortedFamilies(group,rank),[group[1],group[0],group[2]]);
sortChoices.value="manual";assert.equal(sortedFamilies(group,rank),group);
assert.equal(dateLimit(0),0);
assert.equal(dateLimit(1,new Date(2026,0,2,15)),+new Date(2026,0,2));
assert.equal(dateLimit(7,new Date(2026,0,2,15)),+new Date(2025,11,27));
''')
    purge_ui = js[js.index("function canPurge("):js.index("$('switchProject').onclick=")]
    subprocess.run([node, "-"], check=True, text=True, encoding="utf8", input=r'''
const assert=require("node:assert/strict"), tr=s=>s, UI_LANG="en", dirty=()=>false;
const fields={}, $=id=>fields[id]??={}, action=()=>({setAttribute(){}}), calls=[];
const cancel={focus(){this.focused=true}}, panel=$("purgePanel"), submit=$("purgeConfirm");
Object.assign(panel,{showModal(){this.open=true},close(){this.open=false;this.onclose()},querySelector:()=>cancel});
Object.assign($("drawer"),{open:true,close(){this.open=false},querySelector:()=>({append(){}})});
let demo=false, selected={id:"one",scope:"main",label:"仅输入"}, reloads=0;
const clearDrawer=()=>{},location={reload(){reloads++}};
async function api(name,body){
  calls.push([name,body]);
  return name==="purge-preview"?{file:"",title:"Sample",count:1,token:"token"}:{ok:true};
}
''' + purge_ui + r'''
(async()=>{
  assert.ok(canPurge(selected) && canPurge({scope:"empty"}));
  const emptyAg={scope:"ag",agDesktop:false,canRemoveIndex:true};
  assert.ok(canPurge(emptyAg) && !canPurge({...emptyAg,agDesktop:true}) && !canPurge({...emptyAg,canRemoveIndex:false}));
  for(const card of [{scope:"agent"}, {scope:"main",label:"有原回复"}, {...selected,codexThread:"bound"}])
    assert.ok(!canPurge(card));
  demo=true;await previewPurge();assert.equal(calls.length,0);demo=false;
  await previewPurge();
  assert.ok(cancel.focused && $("purgeFile").hidden);
  panel.close();assert.deepEqual(calls,[["purge-preview",{id:"one"}]]);
  await previewPurge();
  await Promise.all([submit.onclick({}),submit.onclick({})]);
  assert.deepEqual(calls.slice(2),[["purge",{id:"one",token:"token"}]]);
  assert.equal(reloads,1);
})().catch(e=>{console.error(e);process.exitCode=1});
''')
print("OK: live files, static allowlist, six themes, project switching, unified lanes and DOM bindings")
