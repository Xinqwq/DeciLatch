import json
import sqlite3
import subprocess
import sys
from pathlib import Path
from contextlib import closing
from urllib.request import Request, urlopen
from urllib.error import HTTPError
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import archive, board

db=sqlite3.connect(':memory:')
db.row_factory=sqlite3.Row
with closing(archive.connect()) as live:
    live.backup(db)
assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
initial=board.cards(db)
main=[c for c in initial if c['scope']=='main']
assert len({c['id'] for c in initial})==len(initial)
assert main and any(c['label']=='有原回复' for c in main)
assert any(c['scope']=='agent' for c in initial)
assert all(any(t['id']==c['parent'] for t in initial) for c in initial if c['scope']=='agent')
assert not db.execute("SELECT 1 FROM members LEFT JOIN lines USING(mid) WHERE lines.mid IS NULL").fetchone()
assert not db.execute("SELECT 1 FROM members LEFT JOIN cards USING(id) WHERE cards.id IS NULL").fetchone()
assert archive.extract({'type':'attachment','attachment':{'type':'queued_command','humanTurn':True,'prompt':'追加内容'}})==('user','追加内容')
assert not archive.extract({'type':'assistant','message':{'content':[{'type':'tool_use'},{'type':'thinking'}]}})
assert not archive.extract({'type':'user','message':{'content':[{'type':'tool_result'}]}})
assert archive.extract({'type':'user','message':{'content':[{'type':'text','text':'图'},{'type':'image'}]}})==('user','图\n[图片]')
a=next(c for c in main if c['interrupted'])
s=a['id']
msgs=board.transcript(db,s)
assert len(msgs)==sum(a['counts'].values())
assert msgs[-1]['body'].startswith("Claude Code can't use")
assert all(m['stamp']<=n['stamp'] for m,n in zip(msgs,msgs[1:]))
assert s in board.api('/find',{'q':"Claude Code can't use your Claude subscription"})
assert board.edit(db,s,dict(starred=True,state='doing',title='check',note='备注'))['state']=='doing'
try:
    board.edit(db,s,dict(state='no-such-state'))
    raise AssertionError()
except ValueError:
    pass
with db:
    archive.supplements(db)
    archive.rebuild(db)
item=board.cards(db,s)[0]
assert item['starred'] and item['state']=='doing' and item['title']=='check' and item['note']=='备注'
assert len(board.cards(db))==len(initial) and board.transcript(db,s)==msgs
for extra in ([],['--full']):
    out=subprocess.check_output([sys.executable,'-X','utf8','-B',str(archive.ROOT/'board.py'),'--read',s]+extra).decode()
    assert a['title'] in out and msgs[-1]['body'][:35] in out
    if extra:
        out=out.replace('\r\n','\n')
        assert all(m['body'] in out for m in msgs)
assert json.load(urlopen(board.URL+'/ready'))=='claude-local-board-v1'
try:
    urlopen(Request(board.URL+'/cards',data=b'{}',headers={'Content-Type':'application/json'}))
    raise AssertionError()
except HTTPError as e:
    assert e.code==403
print('OK',len(initial),'cards, search, isolated edits, resync, read context, full text')


def check_automatic_sync():
    from tempfile import TemporaryDirectory
    from unittest.mock import Mock, patch

    def append(path, stamp, role, text):
        row = dict(type=role, uuid=f"msg-{stamp}", timestamp=stamp, message={"content":text})
        with path.open("a", encoding="utf8") as stream:
            stream.write(json.dumps(row) + "\n")

    with TemporaryDirectory() as folder:
        root = Path(folder)
        projects = root / "projects"
        main = projects / "sample" / "draft.jsonl"
        child = main.with_suffix("") / "subagents" / "agent-1.jsonl"
        child.parent.mkdir(parents=True)
        edits = dict(starred=True, state="doing", title="Keep this title", note="Review later")
        with patch.multiple(archive, DB=root / "test.sqlite3", PROJECTS=projects,
                            desktop=lambda: ({}, {}),
                            supplements=Mock(side_effect=AssertionError("Unexpected history scan"))):
            assert archive.sync(automatic=True) == (0, None)
            append(main, 1000, "user", "Check the preview")
            changed, stats = archive.sync(automatic=True)
            assert changed == stats["main"] == 1
            with closing(archive.connect()) as db:
                assert board.cards(db, "draft")[0]["title"] == "Check the preview"
                board.edit(db, "draft", edits)

            append(main, 2000, "assistant", "Preview ready")
            append(child, 3000, "user", "Compare the frames")
            changed, stats = archive.sync(automatic=True)
            assert changed == 2 and stats["main"] == stats["agent"] == 1
            with closing(archive.connect()) as db:
                cards = {c["id"]:c for c in board.cards(db)}
                assert cards["draft/agent-1"]["parent"] == "draft"
                assert cards["draft"]["preview"] == "Preview ready"
                assert edits.items() <= cards["draft"].items()
                saved = board.transcript(db, "draft")
                assert [m["body"] for m in saved] == ["Check the preview", "Preview ready"]

            with patch.object(archive, "rebuild", side_effect=AssertionError("Unchanged archive rebuilt")):
                assert archive.sync(automatic=True) == (0, None)

            # A shorter source must not erase the cached transcript, even during a rebuild.
            main.write_text("", encoding="utf8")
            append(child, 4000, "assistant", "Frames match")
            assert archive.sync(automatic=True)[0] == 1
            with closing(archive.connect()) as db:
                assert board.transcript(db, "draft") == saved
                assert edits.items() <= board.cards(db, "draft")[0].items()
                assert board.cards(db, "draft/agent-1")[0]["preview"] == "Frames match"
            assert archive.sync(automatic=True) == (0, None)


check_automatic_sync()
print("OK isolated Claude Code automatic sync, subtasks, edits and truncated logs")
