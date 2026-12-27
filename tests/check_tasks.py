"""Exercise the source adapters and local board API with synthetic fixtures only."""
import json
import os
import sqlite3
import sys
from contextlib import closing, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
NATIVE = str(UUID(int=101))


def seed_ag(home, rows):
    home.mkdir()
    with closing(sqlite3.connect(home/'conversation_summaries.db')) as temp, temp:
        temp.execute('CREATE TABLE conversation_summaries(conversation_id,title,preview,workspace_uris,project_id,app_data_dir,status,not_fully_idle,killed,step_count,last_modified_time,nesting_depth,parent_conversation_id)')
        for n,project,depth in rows:
            temp.execute("INSERT INTO conversation_summaries VALUES(?, 'test', 'test', '[]', ?, 'antigravity','CASCADE_RUN_STATUS_RUNNING',1,0,3,'2026-12-25 08:00:00+00:00',?,'')",(str(UUID(int=n)),project,depth))


@contextmanager
def sandbox():
    with TemporaryDirectory() as folder:
        root = Path(folder)
        config = json.loads((ROOT / "config.example.json").read_text(encoding="utf8"))
        config.update(project=str(root / "Example"), reviews=str(root / "reviews.md"),
                      ag_manager=str(UUID(int=1)), ag_project="fixture",
                      snapshot_dir=str(root / "snapshots"), snapshot_source="fixture")
        (root / "config.json").write_text(json.dumps(config), encoding="utf8")
        # archive resolves the data directory and configuration at import time.
        with patch.dict(os.environ, DECILATCH_DATA=folder, CLAUDE_CONFIG_DIR=str(root / "logs")):
            import archive, board, contacts, live
            import ag_history as ag
        assert archive.DB.parent == root and archive.PROJECTS.is_relative_to(root)
        assert board.handoff.SNAPSHOTS.is_relative_to(root)
        parent = archive.PROJECTS / "sample" / "main.jsonl"
        agent = parent.with_suffix("") / "subagents" / "agent-1.jsonl"
        agent.parent.mkdir(parents=True)
        for f in (parent, agent):
            f.write_text(json.dumps(dict(type="user", timestamp=100, cwd=config["project"],
                                         message={"content": f.stem})), encoding="utf8")
        seed_ag(root / "antigravity", [(1, ag.PROJECT_ID, 0), (2, ag.PROJECT_ID, 0)])
        log = root / "antigravity/brain" / ag.MANAGER / ".system_generated/logs/transcript.jsonl"
        log.parent.mkdir(parents=True)
        log.write_text('{"type":"USER_INPUT","source":"USER_EXPLICIT","content":"review"}\n'
                       '{"type":"PLANNER_RESPONSE","source":"MODEL","content":"ready"}\n', encoding="utf8")
        native = {NATIVE: dict(id=NATIVE, scope="codex", codexThread=NATIVE,
                               project=config["name"], title="Review", archived=False)}
        with (patch.object(ag, "HOME", root),
              patch.multiple(live, STATE=root / "state.sqlite", HISTORY=root / "history.sqlite"),
              patch.object(board, "native_cards", return_value=native),
              patch.object(board, "snapshot", side_effect=lambda db: dict(
                  native=native, work={}, scenes={NATIVE: {"result": "PASS"}}, warnings=[])),
              patch.object(contacts, "snapshot", return_value=[]),
              patch.object(archive, "desktop", return_value=({}, {}))):
            archive.sync(automatic=True)
            with closing(archive.connect()) as db:
                board.migrate(db)
                yield archive, board, ag, db

def reject(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError("invalid operation allowed")

with sandbox() as (archive, board, ag, db):
    db.execute('DROP TABLE IF EXISTS subtasks')
    tasks=board.task_links(db)
    assert tasks and len(tasks)==sum(c['scope']=='agent' for c in board.cards(db))
    catalog=ag.cards(db)
    mgr='ag-'+ag.MANAGER
    assert catalog[mgr]['label']=='场景总控'
    assert all(c['scope']=='ag' for c in catalog.values())
    messages=ag.transcript(mgr)
    assert {m['role'] for m in messages}=={'user','antigravity'}
    assert messages[-1]['body'].startswith(catalog[mgr]['preview'])
    reject(ag.transcript,'ag-../unrelated')
    assert board.edit(db,mgr,{'starred':True})['starred'] and ag.cards(db,mgr)[mgr]['starred']
    # Group membership, collaboration and ownership have independent semantics.
    db.execute('DROP TABLE IF EXISTS relations')
    def link(kind,owner,*ids,remove=False):
        return board.relate(db,dict(kind=kind,owner=owner,ids=list(ids),remove=remove))
    first=next(iter(tasks))
    peer=next(k for k in catalog if k!=mgr)
    targets=[mgr,peer]
    result=link('group','同组',*targets)
    assert len(result['relations'])==2 and result['tasks']==tasks
    assert len(link('related',mgr,peer)['relations'])==3
    assert len(link('related',peer,mgr,remove=True)['relations'])==2
    link('peer',mgr,peer)
    assert len(link('peer',peer,mgr)['relations'])==3
    assert len(link('peer',peer,mgr,remove=True)['relations'])==2
    assert len(link('group','同组',*targets,remove=True)['relations'])==0
    assert 'error' in link('parent',mgr,peer,first) and not board.relations(db)
    reject(link,'task',mgr,peer,'not-found')
    assert board.task_links(db)==tasks
    assert link('parent',mgr,peer)['tasks'][peer]['parent']==mgr
    assert 'error' in link('task',peer,mgr)
    assert 'error' in board.change_task(db,dict(op='link',id=mgr,parent=peer))
    assert link('task',mgr,peer)['tasks'][peer]['parent']==mgr
    link('parent',mgr,peer,remove=True)
    assert link('task',mgr,peer)['tasks'][peer]['parent']==mgr
    board.change_task(db,dict(op='check',id=peer,parent=mgr,done=True))
    assert link('task',mgr,peer)['tasks'][peer]['done']
    assert 'error' in link('parent',peer,mgr)
    assert link('task',mgr,peer,remove=True)['tasks']==tasks
    reject(link,'group','',peer)
    reject(link,'peer',peer,peer)
    reject(link,'group','x','missing')
    print('OK: cross-source grouping, duplicate prevention, ownership cycles and atomic batch changes')
    child,old=next(iter(tasks.items()))
    root=old['parent']
    change=lambda op,sid,parent,**fields: board.change_task(db,dict(op=op,id=sid,parent=parent,**fields))
    assert change('check',child,root,done=True)[child]['done']
    assert 'error' in change('link',root,child)
    assert 'error' in change('link',root,root)
    assert 'error' not in change('link',root,mgr)
    assert 'error' in change('link',mgr,child)
    reject(change,'link',child,mgr)
    reject(change,'check',child,root,done=1)
    reject(change,'rename',root,mgr,title='should not work')
    reject(change,'link','unknown',root)
    assert change('link',child,mgr,previous=root)[child]['parent']==mgr
    assert child not in change('remove',child,mgr)
    assert board.cards(db,child) and board.transcript(db,child)
    added=change('add','',root,title=' 验收模型 ')
    todo=next(k for k in added if k.startswith('todo-'))
    assert added[todo]['title']=='验收模型'
    targets={todo:root,root:mgr}
    def batch(done, entries=targets):
        return board.change_task(db,dict(op='check',targets=entries,done=done))
    reject(batch,True,{todo:root,root:'stale'})
    assert not board.task_links(db)[todo]['done']
    reject(batch,1)
    reject(batch,True,{})
    for complete in (True,False):
        changed=batch(complete)
        assert all(changed[k]['done'] is complete for k in targets)
        assert changed[todo]['title']=='验收模型' and changed[root]['parent']==mgr
        assert changed.keys()==added.keys()
    assert change('rename',todo,root,title='检查截图')[todo]['title']=='检查截图'
    assert change('check',todo,root,done=True)[todo]['done']
    with db:
        archive.rebuild(db)
    saved=board.task_links(db)
    assert child not in saved and saved[todo]['done'] and saved[root]['parent']==mgr

    # The legacy schema gains its first preference on demand, never during a poll.
    project = dict(project=board.PROJECT_NAME)
    dispatch = board.api('/dispatch', dict(project, op='create', title='Test', assignee='QA',
                                           D='Lead', E='Tester', status='待验收'))['id']
    incoming = dict(project, source='lab', sessions=[dict(id='case-1', title='Verify')])
    assert board.api('/import', dict(project, content=json.dumps(incoming)))['added'] == 1
    link('task', root, NATIVE)
    change('check', NATIVE, root, done=True)
    link('group', 'Review', NATIVE, mgr)
    before = board.api('/live', project)
    assert before['hidden'] == [] and before['tasks'][NATIVE]['done']
    assert not db.execute("SELECT 1 FROM sqlite_master WHERE name='hidden_sessions'").fetchone()
    original = board.cards(db)
    thread = board.transcript(db, child)
    snapshot = Path(board.api('/export', project)['path'])
    exported = snapshot.read_bytes()

    def visibility(sid, hidden):
        return board.api('/visibility', dict(id=sid, hidden=hidden))

    def many(keys, hidden):
        return board.api('/visibility', dict(ids=keys, hidden=hidden))

    ids = [child, root, mgr, NATIVE, dispatch, 'ext:lab:case-1']
    for keys in [[], None, mgr, {}, [None], [root, []], [child, ''], [child, todo],
                 [root, 'missing'], [mgr, 'ag-missing'], [dispatch, 'ext:lab:missing']]:
        reject(many, keys, True)
    reject(many, [root], 1)
    reject(board.api, '/visibility', dict(id=root, ids=[child], hidden=True))
    reject(board.api, '/visibility', dict(ids=[child], hidden=True, state='done'))
    assert board.hidden_sessions(db) == []

    # A mixed batch preserves the existing preference and reads each provider once.
    assert visibility(root, True) == [root]
    second = str(UUID(int=102))
    mixed = [child, mgr, peer, NATIVE, second, dispatch, 'ext:lab:case-1', child]
    expected = sorted(set(mixed) | {root})
    with (patch.object(board, 'native_cards', return_value={NATIVE: {}, second: {}}) as codex_index,
          patch.object(ag, 'cards', wraps=ag.cards) as ag_index):
        assert many(mixed, True) == expected
        codex_index.assert_called_once()
        ag_index.assert_called_once()
        assert many(mixed, True) == expected
    reject(many, [child, mgr, ' bad'], False)
    assert board.hidden_sessions(db) == expected
    with (patch.object(board, 'native_cards', side_effect=AssertionError('unexpected Codex scan')),
          patch.object(ag, 'cards', side_effect=AssertionError('unexpected AG scan'))):
        assert many(mixed + ['gone'], False) == [root]
        assert many(mixed, False) == [root]
        assert visibility(root, False) == []
    assert board.api('/live', project) == before
    print('OK: atomic batch hide and restore, duplicate IDs, single index reads, offline restore')

    for n, sid in enumerate(ids, 1):
        assert visibility(sid, True) == visibility(sid, True) == sorted(ids[:n])
    for sid in [todo, 'unknown', 'ag-missing', 'dispatch:missing', 'ext:other:missing',
                None, 1, [], '', '  ', ' bad', 'x\x00', 'a'*201]:
        reject(visibility, sid, True)
    for value in [None, 'false', 0, 1, [], {}]:
        reject(visibility, mgr, value)
    for invalid in [None, [], {}, {'id': mgr}, {'hidden': True}, {'id': mgr, 'hidden': False, 'state': 'done'}]:
        reject(board.api, '/visibility', invalid)
    # Rebuilding cards and opening fresh connections must preserve both sets of data.
    with db:
        archive.rebuild(db)
    after = board.api('/live', project)
    assert after['hidden'] == sorted(ids)
    for key in ('tasks', 'relations', 'scenes', 'native', 'ag', 'external'):
        assert after[key] == before[key]
    assert board.cards(db) == original and board.transcript(db, child) == thread
    assert Path(board.api('/export', project)['path']).read_bytes() == exported
    with patch.object(board, 'native_cards', return_value={}):
        assert visibility(NATIVE, False) == sorted(set(ids) - {NATIVE})
        assert visibility('gone', False) == sorted(set(ids) - {NATIVE})
    for sid in ids:
        assert sid not in visibility(sid, False)
    assert board.api('/live', project)['hidden'] == []
    print('OK: local visibility, old schema, idempotence, validation, reindex, review and export isolation')

    assert todo not in change('remove',todo,root)
    print('OK: Claude relationships, edit, cycle prevention, reparent, detach, reindex, checklist,',len(catalog),'AG cards')
with (TemporaryDirectory() as folder, patch.object(ag,'HOME',Path(folder)),
      patch.object(ag.live, 'STATE', Path(folder)/'state.sqlite')):
    home=Path(folder)/'antigravity'
    seed_ag(home, [(1,ag.PROJECT_ID,0),(2,'another',0),(3,ag.PROJECT_ID,1),(4,'',0)])
    entries=list(ag.catalog())
    assert len(entries)==1
    with patch.object(ag,'PROJECT_ID',''):
        assert not list(ag.catalog())
    f=ag.logfile(entries[0][0]);f.parent.mkdir(parents=True)
    def line(kind,source,body):
        return json.dumps(dict(type=kind,source=source,content=body))+'\n'
    f.write_text(line('USER_INPUT','USER_EXPLICIT','<USER_REQUEST>ok</USER_REQUEST>ignore')+
        line('PLANNER_RESPONSE','MODEL','password=123456789')+line('GENERIC','MODEL','x'*98012)+'{',encoding='utf8')
    rows=ag.transcript('ag-'+str(ag.UUID(int=1)))
    assert [r['body'] for r in rows]==['ok','[已隐藏凭据]']
    assert ag.last_text(f,f.stat().st_mtime_ns,f.stat().st_size)[1]=='[已隐藏凭据]'
    print('OK: project boundaries, message types, secrets, long tails and partial writes')
