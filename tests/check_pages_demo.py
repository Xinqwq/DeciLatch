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
assert "decilatch.demo." in script and "'kanban." not in script
assert "parent.postMessage({type:'decilatch-language',lang},location.origin)" in script
assert "let keys=['resume','confirm','inbox','archived']" in script
assert "$('scenes').hidden=true" in script
jump = script.split("function jumpToCard(", 1)[1].split("function markRelation(", 1)[0]
assert "list.scrollTop" in jump and "rail.scrollLeft" in jump

encoded = script.split("=JSON.parse(", 1)[1].split(",\n", 1)[0]
views = json.loads(json.loads(encoded))
assert views == build_demo.relative(build_demo.demo.views)
assert set(views) == {"zh", "ja", "en"}
ids = {item["id"] for item in build_demo.demo.sample["sessions"]}
for cards, live, messages in views.values():
    assert cards["demo"] and not cards["script"] and not live["external"]
    assert set(cards["projectKeys"].values()) == set(views["zh"][0]["projectKeys"])
    sessions = cards["cards"] + list(live["native"].values()) + list(live["ag"].values())
    assert set(messages) == {card["id"] for card in sessions} == ids
    assert all(not card["cwd"] and card["updated"] <= 0 for card in sessions)
    assert all(not card.get("agDesktop") for card in sessions)
    assert all(live["tasks"][key]["parent"] == parent for key, parent in build_demo.demo.sample["tasks"].items())
print(f"Pages demo OK: {len(views)} languages, {len(ids)} fictional sessions each, network disabled")

# Exercise the same language and media switching code as the landing page, without a browser.
site = build_demo.source("docs/index.html")
assert "connect-src 'none'" in site and "RACI" in site
for lang, name in (("zh", "README.md"), ("ja", "README.ja.md"), ("en", "README.en.md")):
    assert f"https://xinqwq.github.io/DeciLatch/?lang={lang}#demo" in build_demo.source(name)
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
const document = {title:'DeciLatch', documentElement:{}, querySelector:s=>elements[s],
  querySelectorAll:s=>s==='[data-i]'?nodes:[]};
const window = {addEventListener(name,fn){this[name]=fn}};
const history = {replaceState(_state,_title,url){location.href=url.href}};
const localStorage = {setItem(k,v){this[k]=v}};
"""
verify = r"""
function message(lang,origin=location.origin,source=child) {
  window.message({source,origin,data:{type:'decilatch-language',lang}});
}
message('ja','https://example.com');
message('en',location.origin,{});
message('../bad');
assert.equal(picker.value,'zh');
for (const lang of ['ja','en','zh']) {
  message(lang);
  assert.equal(location.hash,'#demo');
  assert.equal(localStorage[key],lang);
  assert.equal(child.location.href,location.origin+'/DeciLatch/demo/?lang='+lang);
  assert.equal(video.poster,'poster-'+lang+'.jpg');
  assert.equal(video.src,'game-'+lang+'.mp4');
  assert(nodes.every(n=>n.textContent && (lang==='zh')===(n.textContent===chinese[n.dataset.i])));
}
console.log('Pages site OK: language switch, trusted frame, video, poster and README links');
"""
subprocess.run(["node", "-"], input="const chinese=" + json.dumps(labels) + ";\n" + check
               + build_demo.source("docs/site.js") + verify, text=True, encoding="utf8", check=True)
