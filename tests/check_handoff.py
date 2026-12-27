"""Exercise migration and collaboration without touching a live workspace."""
import json
import sqlite3
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import archive, board, handoff, migrate

def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('invalid operation accepted')


with TemporaryDirectory() as temp, patch.object(handoff,'SNAPSHOTS',Path(temp)/'snapshots'):
    db=sqlite3.connect(':memory:')
    db.row_factory=sqlite3.Row
    archive.init(db)
    db.executescript("""
        CREATE TABLE subtasks(id TEXT PRIMARY KEY,parent TEXT,title TEXT,done INTEGER);
        INSERT INTO subtasks VALUES('reviewed','p','',1);
        CREATE TABLE relations(kind TEXT,owner TEXT,member TEXT,PRIMARY KEY(kind,owner,member));
        INSERT INTO relations VALUES('parent','p','reviewed'),('parent','p','child'),
            ('peer','b','a'),('related','a','b'),('group','team','child');
    """)
    assert migrate.migrate(db,Path(temp)).is_file()
    assert not migrate.migrate(db,Path(temp))
    assert board.relations(db)==[['related','a','b'],['group','team','child']]
    links=lambda db:board.task_links(db,{'child':{'result':'PASS'}})
    assert links(db)['child']['done'] and links(db)['reviewed']['done']
    assert not board.task_links(db,{})['child']['done']
    db.execute("UPDATE subtasks SET done=0 WHERE id='child'")
    db.commit()
    assert not links(db)['child']['done']
    name=archive.PROJECT_NAME
    def run(op,**kwargs):
        return handoff.dispatch(db,dict(op=op,project=name,**kwargs),{},links)
    form=dict(title='Test',assignee='B',D='D1',E='E1',status='待验收',report='private')
    stub=run('create',**form)
    sid=stub['id']
    assert not stub['session'] and not stub['link']
    db.execute("INSERT INTO subtasks VALUES(?,?,?,1)",(sid,'root',''))
    db.execute("INSERT INTO relations VALUES('group','batch',?)",(sid,))
    db.commit()
    invalid=dict(op='edit',id=sid,project=name,updated=stub['updated'],link='javascript:alert(1)')
    reject(handoff.dispatch,db,invalid,{},links)
    payload=[dict(id='x',title='remote',project=name,D='D2',E='E2'),
             dict(id='y',title=name,project=name+'-other'),dict(id='z',title=name),
             dict(id='w',title='private',project=name,cwd='/work/unrelated')]
    source=dict(source='other',content=json.dumps(payload))
    reject(handoff.ingest,db,source)
    reject(handoff.ingest,db,dict(source,project='another'))
    source['project']=name
    result=handoff.ingest(db,source)
    assert result=={'added':1,'skipped':3,'existing':0} and len(handoff.local(db))==2
    key='ext:other:x'
    assert handoff.local(db)[key]['pending']
    bound=run('bind',id=sid,target=key,updated=stub['updated'])
    assert bound['D']=='D1' and bound['E']=='E1' and bound['status']=='待验收'
    assert links(db)[key]['done'] and ['group','batch',key] in board.relations(db)
    assert handoff.ingest(db,source)['existing']==1 and handoff.local(db)[key]==bound
    assert sid not in handoff.local(db) and not bound['pending']
    md=f"| 项目 | 会话 ID | 标题 |\n|---|---|---|\n|{name}|x|other|\n|ignored|y|{name}|"
    assert handoff.ingest(db,dict(project=name,source='two',content=md))['added']==1
    assert run('claim',id='ext:two:x',**form)['assignee']=='B'
    assert len(handoff.local(db))==2
    sessions={'native':dict(scope='codex',codexThread='n',title='hello',preview='PRIVATE TEXT')}
    new=run('create',**form)
    local=handoff.dispatch(db,dict(op='bind',project=name,target='native',id=new['id'],updated=new['updated']),sessions,links)
    assert local['session']=='n' and local['id']=='native' and local['D']=='D1'
    out=handoff.export(db,dict(project=name),sessions)
    data=Path(out['path']).read_text(encoding='utf8')
    assert 'PRIVATE TEXT' not in data and 'private' not in data
    assert handoff.merged(db)[0]==handoff.local(db)
    other=json.loads(data)
    other['source']='third'
    other['sessions'].append(dict(id='bad',title='skip',project='other'))
    file=handoff.SNAPSHOTS/'third.json'
    file.write_text(json.dumps(other),encoding='utf8')
    before=file.read_bytes()
    pending=handoff.merged(db)[0]
    assert set(pending)-set(handoff.local(db))=={'ext:third:n'}
    assert pending['ext:third:n']['snapshot']
    run('claim',id='ext:third:n',**form)
    assert file.read_bytes()==before and not handoff.merged(db)[0]['ext:third:n']['pending']
    other["sessions"][0].update(status="进行中",D="new")
    file.write_text(json.dumps(other),encoding="utf8")
    refreshed=handoff.merged(db)[0]["ext:third:n"]
    assert refreshed["remoteStatus"]=="进行中" and refreshed["status"]=="待验收" and refreshed["D"]=="D1"
    assert "remoteStatus" not in handoff.local(db)["ext:third:n"]
    # The same contributor and external ID can occur in independent projects.
    other_project="other-project"
    incoming=dict(source,project=other_project,content=json.dumps([
        dict(id="x",title="elsewhere",project=other_project),payload[0]]))
    assert handoff.ingest(db,incoming,other_project)==dict(added=1,existing=0,skipped=1)
    entry=next(a for a in handoff.local(db).values() if a["project"]==other_project)
    assert entry["id"]!=key and entry["pending"] and handoff.local(db)[key]==bound
    foreign=run("create",**form)
    wrong=dict(op="bind",id=foreign["id"],updated=foreign["updated"],target=entry["id"],project=name)
    reject(handoff.dispatch,db,wrong,{},links)
    wrong["target"]="unrelated"
    reject(handoff.dispatch,db,wrong,{"unrelated":dict(project=other_project)},links)
    separate=handoff.export(db,dict(project=other_project),{
        "a":dict(sessions["native"],project=name),
        "b":dict(sessions["native"],project=other_project,codexThread="other-id")},target=other_project)
    assert separate["count"]==1 and separate["path"]!=out["path"]
    assert json.loads(Path(separate["path"]).read_text(encoding="utf8"))["sessions"][0]["id"]=="other-id"
    assert Path(out["path"]).read_text(encoding="utf8")==data
    assert "ext:third:n" not in {k for k,v in handoff.merged(db,other_project)[0].items() if v.get("remoteStatus")}
    db.close()
print('OK migration, project scope, claim, binding, PMP, review, idempotence, collision and read-only snapshots')
