"""Isolated checks for real source mapping, local-only task edits and visible dialogue."""
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ag_history as ag
import archive, board

def reject(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError("invalid operation allowed")

with closing(sqlite3.connect(':memory:')) as db:
    db.row_factory=sqlite3.Row
    with closing(archive.connect()) as src:
        src.backup(db)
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
    assert todo not in change('remove',todo,root)
    print('OK: Claude relationships, edit, cycle prevention, reparent, detach, reindex, checklist,',len(catalog),'AG cards')
with TemporaryDirectory(dir=Path(__file__).parent) as folder, patch.object(ag,'HOME',Path(folder)):
    home=Path(folder)/'antigravity'
    home.mkdir()
    with closing(sqlite3.connect(home/'conversation_summaries.db')) as temp:
        temp.execute('CREATE TABLE conversation_summaries(conversation_id,title,preview,workspace_uris,project_id,app_data_dir,status,not_fully_idle,killed,step_count,last_modified_time,nesting_depth,parent_conversation_id)')
        for n,project,depth in [(1,ag.PROJECT_ID,0),(2,'another',0),(3,ag.PROJECT_ID,1),(4,'',0)]:
            temp.execute("INSERT INTO conversation_summaries VALUES(?, 'test', 'test', '[]', ?, 'antigravity','CASCADE_RUN_STATUS_RUNNING',1,0,3,'2026-12-25 08:00:00+00:00',?,'')",(str(ag.UUID(int=n)),project,depth))
        temp.commit()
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
