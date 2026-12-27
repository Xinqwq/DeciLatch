"""Run beside the local board. No changes to the user's records or actual app navigation."""
import json
import sqlite3
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import archive, board, live


def request(route, body, origin=board.URL):
    headers = {'Origin': origin, 'X-Board': 'local', 'Content-Type': 'application/json'}
    return json.load(urlopen(Request(board.URL+route, data=json.dumps(body).encode(), headers=headers)))


cards = request('/cards', {})['cards']
state = request('/live', {})
tids = [c['codexThread'] for c in cards + list(state['native'].values()) if c.get('codexThread')]
assert len(tids) == len(set(tids)) and tids
assert set(live.SCENE_TITLES) <= set(tids)
assert set(state['work']) == set(tids) and not state['warnings']
for key, title in live.SCENE_TITLES.items():
    assert state['scenes'][key]['number'] in title
assert not any(c.get('codexThread') in state['scenes'] for c in cards if archive.CONFIG.get('scene_prefix','场景')+'准备' in c['title'])
with patch.object(board.os, 'startfile') as open_app:
    for tid in [tids[0], *live.SCENE_TITLES, *(next(k for k,c in state['native'].items()
                if c['scope']==key and k not in live.SCENE_TITLES) for key in ('codex','exec'))]:
        assert board.api('/open', {'thread': tid})['opened']
        open_app.assert_called_with('codex://threads/'+tid)
for tid, origin, status in [(str(uuid4()), board.URL, 400),
                            ('file:///C:/test', board.URL, 400), (tids[0], 'https://invalid.example', 403)]:
    try:
        request('/open', {'thread': tid}, origin)
        raise AssertionError('unexpected open')
    except HTTPError as e:
        assert e.code == status

manager = 'ag-' + board.ag_history.MANAGER
assert state['ag'][manager]['agDesktop']
cli = [key for key, card in state['ag'].items() if not card['agDesktop']]
for invalid in [*cli[:1], 'ag-'+str(uuid4()), 'ag-../../test', 'file:///C:/test', None]:
    try:
        request('/open', {'antigravity': invalid})
        raise AssertionError('invalid Antigravity target')
    except HTTPError as e:
        assert e.code == 400
with patch.object(board.os, 'startfile') as launch, patch.object(Path, 'is_file', return_value=True):
    with ThreadPoolExecutor() as pool:
        opened = pool.submit(board.api, '/open', {'antigravity':manager})
        jump = board.api('/ag-next', {})
        assert jump['id']==manager[3:] and jump['expires']>time.time()*1000
        assert board.api('/ag-next', {'ack':'stale'})==jump and not opened.done()
        assert board.api('/ag-next', {'ack':jump['request']})=={'connected':True}
        assert opened.result(timeout=2)=={'opened':True}
        launch.assert_called_once()
        assert Path(launch.call_args.args[0]).name=='Antigravity.exe'
    with patch.object(board.ag_ready, 'wait_for', return_value=False):
        assert 'error' in board.api('/open', {'antigravity':manager})
        assert board.ag_target is None
    launch.side_effect=OSError
    assert 'error' in board.api('/open', {'antigravity':manager})

assert live.verdict('已完成（**9.3 / 10 PASS**，无需返工）')['score'] == '9.3'
assert live.verdict('已完成（**9.3 / 10 PASS**，无需返工）')['result'] == 'PASS'
for text in ['自评 9.8/10 PASS', '已完成', '待逐帧验收', 'GLB 落盘', '未 PASS', '待复验（上轮 PASS）']:
    assert live.verdict(text)['result'] != 'PASS'
assert live.verdict('待返工，上轮 PASS')['result'] == '返工'
with closing(sqlite3.connect(':memory:')) as db:
    db.row_factory = sqlite3.Row
    with closing(archive.connect()) as source:
        source.backup(db)
    tid = next(iter(live.SCENE_TITLES))
    assert board.edit(db, tid, {'starred': True})['starred']
    assert live.snapshot(db)['native'][tid]['starred']
    with TemporaryDirectory(dir=Path(__file__).parent) as folder:
        report = Path(folder)/'README.md'
        with patch.object(live, 'REVIEWS', report):
            for text, expected in [('已提交，待验收', '待验收'), ('9.2/10 PASS', 'PASS'), ('退回修改', '返工')]:
                report.write_text(f"| **{state['scenes'][tid]['number']}** | file | title | name | paths | id | {text} |", encoding='utf8')
                assert live.snapshot(db)['scenes'][tid]['result'] == expected
    with patch.object(live, 'REVIEWS', Path('missing-report')), patch.object(live, 'HISTORY', Path(__file__)):
        missing = live.snapshot(db)
        assert not missing['work'] and len(missing['warnings']) == 2
        assert not any(s.get('result') for s in missing['scenes'].values())
    with TemporaryDirectory(dir=Path(__file__).parent) as folder:
        root = Path(folder)/'repo'
        state_file = Path(folder)/'project.sqlite'
        with closing(sqlite3.connect(state_file)) as index, patch.object(live,'STATE',state_file), patch.object(live,'PROJECT',root):
            index.executescript("""
                CREATE TABLE projects(id,name);
                CREATE TABLE project_roots(project_id,path,position);
                INSERT INTO projects VALUES('q','second project');
                CREATE TABLE thread_spawn_edges(child_thread_id);
                CREATE TABLE threads(id,project_id,cwd,git_origin_url,source,archived,updated_at_ms,name,title,thread_source);
            """)
            index.execute("INSERT INTO project_roots VALUES('p',?,0)",(str(root),))
            index.commit()
            assert live.snapshot(db)['native'] == {}
            new_id, cli_id, by_project = (str(uuid4()) for _ in range(3))
            wt = Path(folder)/'external'
            for key, pid, path, kind, source in [
                (new_id, None, '\\\\?\\'+str(root).upper()+'\\sub', 'user','vscode'),
                (by_project, 'p', 'elsewhere', 'agent_created_thread','vscode'),
                (cli_id, None, str(wt), 'user','exec'),
                ('neighbor', None, str(root)+'-copy', 'user','vscode'),
                ('other', 'different', str(root), 'user','vscode'),
                ('system', None, str(root), 'guardian_review','vscode'),
                ('child', None, str(root), 'subagent','vscode'),
                (tids[0], None, str(root), 'agent_created_thread','vscode')]:
                index.execute("INSERT INTO threads VALUES(?,?,?,NULL,?,0,1000,'first','',?)",(key,pid,path,source,kind))
            index.commit()
            fresh=live.snapshot(db)
            assert set(fresh['native']) == {new_id,by_project} and fresh['work'][new_id]['status']=='new'
            # An adjacent repository is a separate project, including its own matching scene numbers.
            second = str(uuid4())
            index.execute("INSERT INTO project_roots VALUES('q',?,0)",(str(root)+'-copy',))
            index.execute("UPDATE threads SET id=?,name=? WHERE id='neighbor'",(second, archive.CONFIG.get('scene_prefix','场景')+'01 其他项目'))
            index.commit()
            multi=live.snapshot(db)
            assert multi['native'][second]['project']=='second project'
            assert multi['native'][new_id]['project']==archive.PROJECT_NAME
            assert second not in multi['scenes']
            assert board.edit(db,new_id,{'starred':True})['starred']
            assert live.thread_url(db,new_id) == 'codex://threads/'+new_id
            gitdir=root/'.git/worktrees/test/gitdir'
            gitdir.parent.mkdir(parents=True)
            gitdir.write_text((wt/'.git').as_posix()+'\n',encoding='utf8')
            index.execute("UPDATE threads SET name='second' WHERE id=?", (new_id,))
            index.commit()
            fresh=live.snapshot(db)['native']
            assert fresh[new_id]['starred'] and fresh[new_id]['title']=='second'
            assert fresh[cli_id]['scope']=='exec'
            index.execute("UPDATE threads SET cwd='outside' WHERE id=?",(new_id,))
            index.commit()
            assert new_id not in live.snapshot(db)['native']
            try:
                live.thread_url(db,new_id)
                raise AssertionError('moved thread can still open')
            except ValueError:
                pass

with closing(sqlite3.connect(':memory:')) as db:
    db.executescript("""
        CREATE TABLE thread_turns(thread_id,turn_id,status,started_at,completed_at,rollout_ordinal);
        CREATE TABLE thread_items(thread_id,turn_id,item_type,created_at_ms,item_json,rollout_ordinal);
        INSERT INTO thread_turns VALUES('a','1','completed',1,2,1);
    """)
    assert live.progress(db,'a',True)['status']=='imported'
    assert live.progress(db,'a')['status']=='completed'
    db.execute("INSERT INTO thread_turns VALUES('a','2','inProgress',3,NULL,2)")
    assert live.progress(db,'a')['status']=='stale'
    now = int(time.time()*1000)
    for n, kind in enumerate(('agentMessage','commandExecution','reasoning')):
        db.execute("INSERT INTO thread_items VALUES('a','2',?,?,?,?)", (kind, now, json.dumps({'text':kind+' password=123456789'}), n))
    entry = live.progress(db,'a')
    assert entry['status']=='inProgress' and entry['text']=='agentMessage [已隐藏凭据]'
    db.execute("UPDATE thread_turns SET status='interrupted' WHERE turn_id='2'")
    assert live.progress(db,'a')['status']=='interrupted'
    db.execute("UPDATE thread_turns SET status='completed' WHERE turn_id='2'")
    assert live.progress(db,'a')['status']=='completed'
print('OK:',len(tids),'unique links, automatic discovery, worktrees, rename, removal, stars, review, turn changes, redaction and access controls')
