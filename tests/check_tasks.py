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


def check_ag_purge(archive, board, ag):
    api = board.api
    root = archive.DATA / "index-only"
    root.mkdir()
    seed_ag(root / "antigravity", [(n, ag.PROJECT_ID, int(n == 5)) for n in range(1, 6)])
    index = root / "antigravity" / "conversation_summaries.db"
    manager, desktop, tid, parent, child = (str(UUID(int=n)) for n in range(1, 6))
    sid, peer = "ag-" + tid, "ag-" + desktop
    with closing(sqlite3.connect(index)) as src, src:
        src.execute("""UPDATE conversation_summaries SET app_data_dir='antigravity-cli', title='', preview='',
                       status='CASCADE_RUN_STATUS_IDLE', not_fully_idle=0, step_count=0""")
        src.execute("UPDATE conversation_summaries SET app_data_dir='antigravity' WHERE conversation_id=?", (desktop,))
        src.execute("UPDATE conversation_summaries SET parent_conversation_id=? WHERE conversation_id=?", (parent,child))

    def change(field, value):
        with closing(sqlite3.connect(index)) as src, src:
            src.execute(f"UPDATE conversation_summaries SET {field}=? WHERE conversation_id=?", (value, tid))

    def preview(key=sid):
        return api('/purge-preview', {'id':key})

    def remove(ticket):
        return api('/purge', {'id':sid, 'token':ticket['token']})

    with (patch.object(archive, 'DB', root / 'board.sqlite3'), patch.object(ag, 'HOME', root),
          patch.object(Path, 'home', return_value=root), closing(archive.connect()) as db):
        archive.sync(automatic=True)
        board.migrate(db)
        cards = api('/live', {})['ag']
        assert {k for k, c in cards.items() if c['canRemoveIndex']} == {sid}
        for key in (manager, desktop, parent, child):
            assert 'error' in preview('ag-' + key)
        for field, value, safe in (('title','note',''), ('preview','hello',''), ('killed',1,0),
                ('not_fully_idle',1,0), ('step_count',1,0), ('step_count',None,0),
                ('status','CASCADE_RUN_STATUS_RUNNING','CASCADE_RUN_STATUS_IDLE')):
            change(field, value)
            assert 'error' in preview() and not ag.cards(db, sid)[sid]['canRemoveIndex']
            change(field, safe)
        with patch.object(Path, 'lstat', side_effect=PermissionError):
            assert 'error' in preview()
        ticket = preview()
        change('last_modified_time', '2026-12-25 09:00:00+00:00')
        assert 'error' in remove(ticket)
        ticket = preview()
        log = ag.logfile(dict(app_data_dir='antigravity-cli', conversation_id=tid))
        log.parent.mkdir(parents=True)
        log.touch()
        assert 'error' in remove(ticket) and log.exists()
        log.unlink()
        for table, values in (('subtasks',(peer,sid,'',0)), ('subtasks',(sid,peer,'',0)),
                              ('relations',('related',sid,peer)), ('dispatch',(sid,'Example','{}'))):
            with db:
                db.execute(f"INSERT INTO {table} VALUES({','.join('?'*len(values))})", values)
            assert 'error' in preview()
            with db:
                db.execute(f"DELETE FROM {table}")
        api('/edit', dict(id=sid, fields={'starred': True}))
        api('/visibility', dict(id=sid, hidden=True))
        ticket = preview()
        api('/relate', dict(kind='group', owner='Test', ids=[sid,peer]))
        assert 'error' in remove(ticket)
        batch = api('/history', {})[0]['id']
        original = index.read_bytes()
        ticket = preview()
        assert ticket['file']=='' and ticket['count']==0 and ticket['title']==cards[sid]['title']
        with (patch.object(archive, 'rebuild', side_effect=AssertionError('Claude rebuild')),
              patch.object(Path, 'unlink', side_effect=AssertionError('source deletion'))):
            assert remove(ticket) == {'ok': True}
        assert 'error' in remove(ticket) and 'error' in preview()
        assert index.read_bytes() == original
        assert sid not in json.dumps(api('/live', {})) and sid not in json.dumps(api('/history', {}))
        assert api('/undo', {'id': batch}) == {'ok':True}
        log.write_text('{"type":"USER_INPUT","source":"USER_EXPLICIT","content":"later"}\n', encoding='utf8')
        assert ag.transcript(sid) and not api('/thread', {'id':sid})
        board.sync_groups()
        assert not board.group_warning and sid not in json.dumps(api('/live', {}))
        assert not ag.cards(db, sid) and sid not in board.autogroup.entries(db)
        reject(api, '/relate', dict(kind='group', owner='Test', ids=[sid]))
    print('OK: empty AG CLI exclusion, source checks, unchanged catalog, undo and transcript guard')


def check_purge(archive, board):
    api = board.api
    root = archive.DATA / "synthetic"
    folder = root / "projects" / "example"
    folder.mkdir(parents=True)
    sid, other, shared, empty, tool = (str(UUID(int=n)) for n in range(201, 206))
    log = folder / (sid + ".jsonl")
    other_log = folder / (other + ".jsonl")
    empty_log = folder / (empty + ".jsonl")
    empty_log.touch()
    payload = json.dumps(dict(type="user", timestamp=120, message={"content": "[Request interrupted by user]"})) + "\n"
    log.write_text(payload, encoding="utf8")
    other_log.write_text(payload, encoding="utf8")
    (folder / (tool + ".jsonl")).write_text(payload + json.dumps(dict(type="assistant", timestamp=125,
                message={"content":[{"type":"tool_use"}]})), encoding="utf8")
    history = root / "history.jsonl"
    history.write_text(json.dumps(dict(sessionId=shared, display="test", timestamp=121)), encoding="utf8")
    original = history.read_bytes()

    def preview(key):
        return api('/purge-preview', {'id':key})

    def purge(key, ticket):
        return api('/purge', {'id':key, 'token':ticket['token']})

    with (patch.multiple(archive, DB=root/'purge.sqlite3', PROJECTS=root/'projects', CLAUDE=root, desktop=lambda: ({}, {})),
          patch.object(Path, 'home', return_value=root)):
        archive.sync()
        with closing(archive.connect()) as db:
            board.migrate(db)
            with db:
                db.execute("CREATE TABLE manual_group_hints(id TEXT PRIMARY KEY, stamp TEXT NOT NULL)")
                db.execute("INSERT INTO manual_group_hints VALUES(?, '')", (other,))
        api('/relate', dict(kind='group', owner='A', ids=[sid,other]))
        batch = api('/history', {})[0]['id']
        ticket = preview(sid)
        assert ticket['file']==log.name and ticket['count']==1 and log.exists()
        assert 'error' in preview(tool) and 'error' in preview('../outside')
        assert 'error' in purge(other, ticket) and other_log.exists()
        reject(api, '/purge', {'id':sid,'token':ticket['token'],'file':str(other_log)})
        with patch.object(board.purge.time, 'monotonic', return_value=float('inf')):
            assert 'error' in purge(sid, ticket)
        ticket = preview(sid)
        log.write_text(payload + json.dumps(dict(type='assistant', timestamp=125, message={'content':'reply'})), encoding="utf8")
        assert 'error' in purge(sid, ticket) and log.exists()
        archive.sync()
        assert 'error' in preview(sid)
        ticket = preview(other)
        with patch.object(Path, 'unlink', side_effect=PermissionError):
            assert 'error' in purge(other, ticket)
        assert other_log.exists() and api('/thread', {'id':other})
        assert 'error' in purge(other, ticket)
        assert purge(other, preview(other)) == {'ok':True}
        assert not other_log.exists() and log.exists()
        with closing(archive.connect()) as db:
            assert not board.autogroup.manual_hints(db)
        assert api('/history', {})[0]['count']==1
        assert api('/undo', {'id':batch}) == {'ok': True}
        assert not api('/thread', {'id':other})
        assert not preview(shared)['file']
        assert purge(shared, preview(shared)) == {'ok':True}
        assert purge(empty, preview(empty)) == {'ok':True} and not empty_log.exists()
        other_log.write_text(payload, encoding='utf8')
        archive.sync(automatic=True)
        archive.sync()
        assert history.read_bytes()==original and other_log.exists()
        assert {c['id'] for c in api('/cards', {})['cards']} == {sid, tool}
        assert not api('/find', {'q':'test'})
    print('OK: isolated permanent removal, fresh confirmation, file errors, batch undo and reimport guard')



def check_manual_recommendations(board):
    au = board.autogroup
    with closing(sqlite3.connect(':memory:')) as db:
        db.executescript("""
            CREATE TABLE relations(kind,owner,member);
            CREATE TABLE members(id,mid);
            CREATE TABLE lines(mid,role,body);
            INSERT INTO members VALUES('archived',1);
            INSERT INTO lines VALUES(1,'user','shader compiler');
        """)
        cards = {}
        def add(sid, group, title='', cwd='graphics', project='Game'):
            cards[sid] = dict(scope='main', title=title, cwd=cwd, project=project)
            db.execute("INSERT INTO relations VALUES('group',?,?)", (group, sid))
        with db:
            for n in range(2):
                add('render'+str(n), 'Rendering', 'shader compiler')
            for n in range(3):
                add('music'+str(n), 'Audio', 'sound effects', 'audio')
            add('single', 'Tools', 'toolchain', 'tools', 'Lab')
            add('archived', au.WAIT, '未命名会话 · deadbeef')
            cards['archived']['archived'] = True
            add('folder', au.WAIT)
            add('project', au.WAIT, '新对话 · 12345678', 'unknown')
            add('orphan', au.WAIT, '', 'tools', 'Lab')
            add('rejected', au.WAIT)
            au.ensure(db)
            db.execute("INSERT INTO auto_groups VALUES('rejected','','Rendering')")
        before = board.group_state(db)
        au.refresh(db, cards, set())  # No new automatic sessions in this pass.
        result = board.group_state(db)
        assert result['relations'] == before['relations'] and not result['autoGroups']
        assert au.entries(db) == {'rejected': ('', 'Rendering')}
        assert result['groupSuggestions'] == {'archived': ['Rendering']}
        assert result['groupFallbacks'] == {'folder': ['Rendering', 'Audio'], 'project': ['Audio','Rendering'],
                                            'rejected': ['Audio']}
        with patch.object(au, 'classifier', side_effect=AssertionError('unchanged hints')):
            au.refresh(db, cards, set())
        cards['new'] = dict(cards['folder'])
        au.refresh(db, cards, set())
        assert board.group_state(db)['groupFallbacks']['new'] == ['Rendering', 'Audio']
        assert au.entries(db)['new'][0] == au.WAIT
        with db:
            au.manual(db, ['archived'], 'Rendering')
            db.execute("INSERT INTO relations VALUES('group','Rendering','archived')")
        assert 'archived' not in board.group_state(db)['groupSuggestions']
        au.refresh(db, cards, set())
        assert 'archived' not in au.manual_hints(db)
        assert au.recommendations('old:["Audio"]') == (['Audio'], [])
    print('OK: manual review hints, archived prompts, scoped fallbacks and unchanged manual feedback')


def check_learning(au):
    # A manual example must teach a waiting card with no words in common with the group name.
    with closing(sqlite3.connect(':memory:')) as db:
        db.execute("CREATE TABLE relations(kind,owner,member)")
        def session(title):
            return dict(scope='codex', title=title, project='Example')
        cards = {'seed': session('立体烫金邀请函'), 'new': session('立体烫金邀请函')}
        au.refresh(db, cards, set())
        assert au.entries(db)['new'][0] == au.WAIT
        def assign(i, name):
            with db:
                au.manual(db, [i], name)
                db.execute("INSERT INTO relations VALUES('group',?,?)", (name,i))
        assign('seed', '纸艺')
        au.refresh(db, cards, set())
        assert au.entries(db)['new'][0] == '纸艺'
        assign('new', '活动物料')
        cards['repeat'] = session('立体烫金邀请函')
        au.refresh(db, cards, set())
        assert au.entries(db)['repeat'][0] == '活动物料'
        cards['mixed'] = session('活动物料与纸艺')
        au.refresh(db, cards, set())
        import board
        result = board.group_state(db)
        assert result['autoGroups']['mixed'] == au.WAIT
        assert set(result['groupSuggestions']['mixed']) == {'活动物料', '纸艺'}
        cards['other'] = session('立体烫金邀请函')
        au.refresh(db, cards, {'new','seed'})
        assert au.entries(db)['other'][0] == au.WAIT  # Auto guesses never become training data.
    check_manual_recommendations(board)
    print('OK: learn on confirmation, retry, reject a previous guess, suggest alternatives, no self-training')


def check_auto(board, db, ag, manager, peer):
    au = board.autogroup
    api = board.api
    child = 'main/agent-1'
    def group(sid, name, remove=False):
        return api('/relate', dict(kind='group', ids=[sid], owner=name, remove=remove))

    # Old manual groups have no auto_groups records.
    with db:
        db.executemany("INSERT INTO relations VALUES('group',?,?)",
                       [('贺卡', 'main'), ('磁盘空间清理', peer)])
        db.execute("UPDATE lines SET body='D盘又满了' WHERE mid IN (SELECT mid FROM members WHERE id=?)", (child,))
    with closing(sqlite3.connect(ag.live.HISTORY)) as history, history:
        history.execute("CREATE TABLE thread_items(thread_id,rollout_ordinal,item_json,item_type)")
        def prompt(n, body, kind='userMessage'):
            history.execute("INSERT INTO thread_items VALUES(?,?,?,?)", (NATIVE, n, json.dumps(
                dict(content=[dict(type='text', text=body)])), kind))
            history.commit()
        prompt(1, '先看看')
        prompt(2, '贺卡', 'agentMessage')
        api('/visibility', dict(id=manager, hidden=True))
        before = api('/history', {})
        board.sync_groups()
        assert not board.group_warning
        auto = api('/live', {})['autoGroups']
        assert auto == {NATIVE: au.WAIT, child: '磁盘空间清理'}, auto
        with patch.object(au, 'classifier', side_effect=AssertionError('unchanged input')):
            board.sync_groups()
        assert api('/history', {}) == before
        api('/visibility', dict(id=manager, hidden=False))
        log = ag.logfile(next(row for row, _, _ in ag.catalog() if row['conversation_id']==ag.MANAGER))
        with log.open("a", encoding="utf8") as f:
            f.write(json.dumps(dict(type='USER_INPUT', source='USER_EXPLICIT', content='帮我做生日贺卡'))+'\n')
        prompt(3, '# My request:\n做一张贺卡')
        with patch.object(board, 'sync', return_value=(0, None)):
            assert api('/sync', {})['changed'] == 0
        auto = api('/live', {})['autoGroups']
        assert auto == {NATIVE: '贺卡', manager: '贺卡', child: '磁盘空间清理'}, auto
        assert db.execute("SELECT count(*) FROM relations").fetchone()[0] == 2
        assert group(manager, '贺卡')['autoGroups'].get(manager) is None
        assert group(NATIVE, '另一个组')['autoGroups'].get(NATIVE) is None
        entry = api('/history', {})[0]
        assert entry['count'] == 1
        group(NATIVE, '更多')
        latest = api('/history', {})[0]['id']
        assert 'error' in api('/undo', {'id':entry['id']})
        assert api('/undo', {'id':latest}) == {'ok': True}
        assert api('/undo', {'id':entry['id']}) == {'ok': True}
        assert api('/live', {})['autoGroups'][NATIVE] == '贺卡'
        group(NATIVE, '另一个组')
        group(NATIVE, '第二组')
        group(child, '磁盘空间清理', remove=True)
        prompt(4, '继续做贺卡')
        board.sync_groups()
        result = api('/live', {})
        assert not result['autoGroups']
        assert {g for k,g,i in result['relations'] if i == NATIVE} == {'另一个组', '第二组'}
        assert not any(i == child for k,g,i in result['relations'])
        group(NATIVE, '另一个组', remove=True)
        group(NATIVE, '第二组', remove=True)
        board.sync_groups()
        assert not any(i == NATIVE for k,g,i in board.relations(db))
        assert ['group','贺卡', manager] in board.relations(db)
    choose = au.classifier({'贺卡':['a'], '磁盘空间清理':['b']},
                           {'a':('立体烫金邀请函',''), 'b':('缓存','')}, {})
    assert choose('新会话', '这个界面空间不够', '') == au.WAIT
    assert choose('帮我制作贺卡', '清理磁盘空间', '') == au.WAIT
    for text in ('帮我清理一下c盘', '清理空间', '我想清理存储空间'):
        assert choose('新会话', au.clean(text), '') == '磁盘空间清理'
    assert choose('新会话', au.clean('给朋友做一张生日卡片'), '') == '贺卡'
    assert choose('新会话', '立体烫金邀请函', '') == '贺卡'
    print('OK: local grouping across sources, ambiguous input, retry, manual overrides, undo and ungroup')


def check_confirm_groups(board, db, manager, peer):
    api, au = board.api, board.autogroup
    child = 'main/agent-1'
    with db:
        db.executemany("INSERT INTO relations VALUES('group',?,?)",
                       [('Art', manager), ('Docs', peer), (au.WAIT, 'main'), ('Keep', 'main')])
        au.ensure(db)
        db.executemany("INSERT INTO auto_groups VALUES(?,?,?)",
                       [(child, au.WAIT, 'old:["Docs","Art"]'), (NATIVE, au.WAIT, 'old:[]')])
        db.execute("CREATE TABLE manual_group_hints(id TEXT PRIMARY KEY, stamp TEXT NOT NULL)")
        db.execute("INSERT INTO manual_group_hints VALUES('main',?)", ('v:{"matches":[],"common":["Art"]}',))

    def confirm(choices, first=True):
        return api('/confirm-groups', dict(choices=choices, first=first))

    for bad in (None, [], {}, {'': 'Art'}, {'main': 1}, {'main': 'x'*61}):
        reject(confirm, bad)
    before = board.group_state(db)
    for bad in (manager, NATIVE, 'unknown', child):
        assert 'error' in confirm({'main':'Art', bad:'Art'})  # Child's first choice is Docs.
    assert 'error' in confirm({'main':'Other'}, False)
    assert board.group_state(db) == before and not api('/history', {})
    assert ['group','Art',child] in confirm({child:'Art'}, False)['relations']
    assert api('/undo', {'id':api('/history', {})[0]['id']}) == {'ok': True}
    selected = {'main':'Art',child:'Docs'}
    api('/visibility', dict(id=child, hidden=True))
    hidden = board.group_state(db)
    assert 'error' in confirm(selected) and board.group_state(db) == hidden
    api('/visibility', dict(id=child, hidden=False))
    after = confirm(selected)
    assert after['autoGroups'] == {NATIVE:au.WAIT}
    assert ['group','Keep','main'] in after['relations']
    for sid, group in selected.items():
        assert ['group',group,sid] in after['relations'] and ['group',au.WAIT,sid] not in after['relations']
    assert 'error' in confirm(selected) and board.group_state(db) == {k:after[k] for k in before}
    entry = api('/history', {})[0]
    assert entry['kind'] == 'link-group' and entry['count'] == 2
    assert api('/undo', {'id':entry['id']}) == {'ok': True}
    restored = board.group_state(db)
    assert sorted(restored.pop('relations')) == sorted(before.pop('relations')) and restored == before
    # The shared target also accepts cards with no suggestion and non-pending members.
    selected = ['main',child,NATIVE,peer]
    after = api('/relate', dict(kind='group', owner='Art', ids=selected))
    assert all(['group','Art',sid] in after['relations'] for sid in selected)
    assert not after['autoGroups'] and not any(name == au.WAIT for _,name,_ in after['relations'])
    assert ['group','Keep','main'] in after['relations'] and ['group','Docs',peer] in after['relations']
    entry = api('/history', {})[0]
    assert entry['count'] == 4 and api('/undo', {'id': entry['id']}) == {'ok': True}
    assert board.group_state(db)['autoGroups'] == before['autoGroups']
    assert ['group',au.WAIT,'main'] in board.relations(db) and ['group','Art',peer] not in board.relations(db)
    print('OK: one click, mixed pending batch, shared target, stale and hidden selections, one undo')


def check_move_groups(board, db):
    api = board.api
    ids = ['main', 'main/agent-1', NATIVE]
    with db:
        db.executemany("INSERT INTO relations VALUES('group',?,?)",
                       [('A',ids[0]), ('Keep',ids[0]), ('A',ids[1]), ('B',ids[1])])
        board.autogroup.ensure(db)
        db.execute("INSERT INTO auto_groups VALUES(?,'Auto','')", (NATIVE,))

    def state():
        return {tuple(row) for row in board.relations(db)}, board.autogroup.entries(db)

    def move(sources, target='B'):
        return api('/relate', dict(kind='group', owner=target, ids=ids, moveFrom=sources))

    def restore(expected, kind):
        entry = api('/history', {})[0]
        assert entry['kind'] == kind and entry['count'] == 3
        assert api('/undo', {'id':entry['id']}) == {'ok': True}
        assert state() == expected

    before = state()
    for bad in (False, None, 'A', [''], ['A', 0], ['B'], [board.autogroup.WAIT]):
        reject(move, bad)
    assert 'error' in move(['A', 'Missing']) and state() == before
    kept = move([])
    assert all(['group', 'B', i] in kept['relations'] for i in ids)
    assert ['group','A',ids[0]] in kept['relations'] and ['group','Auto',NATIVE] in kept['relations']
    assert NATIVE not in kept['autoGroups']
    restore(before, 'link-group')
    result = move(['A', 'Auto'])
    assert all(['group', 'B', i] in result['relations'] for i in ids)
    assert ['group','Keep',ids[0]] in result['relations']
    assert not any(name in ('A','Auto') for _, name, _ in result['relations'])
    restore(before, 'move-group')
    result = move(['A'], 'New')
    assert ['group','Auto',NATIVE] in result['relations']
    assert ['group','B',ids[1]] in result['relations']
    restore(before, 'move-group')
    print('OK: preserve or move selected groups, existing target, auto groups, stale source and atomic undo')


def check_history(board, db, manager, peer):
    api, project = board.api, board.PROJECT_NAME
    parent, child = 'main', 'main/agent-1'

    def history():
        rows = api('/history', {})
        assert isinstance(rows, list) and len(rows) <= 50
        assert len({r['id'] for r in rows}) == len(rows)
        assert [r['at'] for r in rows] == sorted((r['at'] for r in rows), reverse=True)
        for r in rows:
            assert all(type(r[k]) is int for k in ('id', 'at', 'count'))
            assert isinstance(r['kind'], str) and r['kind'] and type(r['undone']) is bool
        return rows

    def write(route, **payload):
        previous = history()
        result = api(route, payload)
        assert not (isinstance(result, dict) and 'error' in result), result
        current = history()
        assert not current[0]['undone'] and current[0]['count'] > 0
        assert [r['id'] for r in current[1:]] == [r['id'] for r in previous[:49]]
        return current[0]['id'], result

    def stored():
        # Compare the stored overrides, including absent rows and special review flags.
        return {table: set(map(tuple, db.execute('SELECT * FROM '+table)))
                for table in ('edits', 'dispatch', 'subtasks', 'relations')} | {
                    'hidden': board.hidden_sessions(db)}

    def undo(key):
        assert api('/undo', {'id': key}) == {'ok': True}
        assert next(r for r in history() if r['id'] == key)['undone']

    def blocked(key):
        before, records = stored(), history()
        try:
            result = api('/undo', {'id': key})
        except ValueError:
            pass
        else:
            assert result.get('error'), result
        assert stored() == before and history() == records

    assert history() == []
    blocked(123456)
    original = board.cards(db)
    first, _ = write('/edit', id=parent, fields=dict(title='Renamed', note='QA', state='doing'))
    second, _ = write('/edit', id=child, fields=dict(note='v1'))
    third, _ = write('/edit', id=child, fields=dict(note='v2'))
    undo(first)
    assert board.cards(db, child)[0]['note'] == 'v2'
    blocked(first)
    blocked(second)
    undo(third)
    assert board.cards(db, child)[0]['note'] == 'v1'
    undo(second)
    assert board.cards(db) == original

    # An agent inherits its parent without a row. A migrated review follows the scene.
    with db:
        db.execute("INSERT INTO subtasks VALUES(?,?,'',-1)", (peer, parent))
    baseline = stored()
    add, tasks = write('/task', op='add', id='', parent=parent, title='Check')
    todo_id = next(k for k in tasks if k.startswith('todo-'))
    rename, _ = write('/task', op='rename', id=todo_id, parent=parent, title='Review')
    targets = {key: parent for key in (todo_id, child, peer)}
    review, tasks = write('/task', op='check', targets=targets, done=True)
    assert all(tasks[k]['done'] for k in targets)
    remove, _ = write('/task', op='remove', id=todo_id, parent=parent)
    blocked(review)
    undo(remove)
    assert board.task_links(db)[todo_id]['title'] == 'Review'
    undo(review)
    assert board.task_links(db)[peer]['followReview']
    undo(rename)
    assert board.task_links(db)[todo_id]['title'] == 'Check'
    undo(add)
    detach, _ = write('/relate', kind='task', owner=parent, ids=[child], remove=True)
    assert child not in board.task_links(db)
    undo(detach)
    assert board.task_links(db)[child]['parent'] == parent
    assert stored() == baseline

    incoming = dict(project=project, source='lab', sessions=[dict(id=k, title=k) for k in ('a','b')])
    imported, result = write('/import', project=project, content=json.dumps(incoming))
    assert result['added'] == 2
    pending = stored()
    claim, item = write('/dispatch', project=project, op='claim', id='ext:lab:a',
                        status='已派发', assignee='QA')
    assert not item['pending']
    blocked(imported)
    undo(claim)
    assert stored() == pending
    undo(imported)
    assert stored() == baseline

    create, card = write('/dispatch', project=project, op='create', title='Test', assignee='QA')
    key = card['id']
    edit, card = write('/dispatch', project=project, op='edit', id=key,
                       updated=card['updated'], report='Verified', status='待验收')
    star, _ = write('/edit', id=key, fields={'starred': True})
    group, _ = write('/relate', kind='group', owner='Review', ids=[key, NATIVE])
    pair, _ = write('/relate', kind='related', owner=key, ids=[child])
    link, _ = write('/relate', kind='task', owner=parent, ids=[key])
    sub, _ = write('/relate', kind='task', owner=key, ids=[manager])
    before_bind = stored()
    bind, result = write('/dispatch', project=project, op='bind', id=key,
                         updated=card['updated'], target=NATIVE)
    assert result['id'] == NATIVE and board.task_links(db)[manager]['parent'] == NATIVE
    assert all(stored()[table] != before_bind[table] for table in ('edits', 'dispatch', 'subtasks', 'relations'))
    newer, _ = write('/task', op='check', id=manager, parent=NATIVE, done=True)
    blocked(bind)
    undo(newer)
    undo(bind)
    assert stored() == before_bind
    for entry in (sub, link, pair, group, star, edit, create):
        undo(entry)
    assert stored() == baseline

    single, _ = write('/visibility', id=parent, hidden=True)
    batch, _ = write('/visibility', ids=[parent, child, manager], hidden=True)
    restore, result = write('/visibility', ids=[parent, child], hidden=False)
    assert result == [manager]
    blocked(batch)
    undo(restore)
    assert board.hidden_sessions(db) == sorted([parent, child, manager])
    undo(batch)
    assert board.hidden_sessions(db) == [parent]
    undo(single)
    assert stored() == baseline

    # Use a fresh folder in the synthetic sandbox, independent of the export above.
    snapshots = board.handoff.SNAPSHOTS.with_name('undo-snapshots')
    with patch.object(board.handoff, 'SNAPSHOTS', snapshots):
        path = snapshots / 'fixture.json'
        assert not path.exists()
        created, result = write('/export', project=project)
        assert Path(result['path']) == path and path.is_file()
        encoded = path.read_bytes()
        # The same bytes may belong to a newer export. A -> B -> A must unwind in order.
        with patch.dict(board.native_cards.return_value[NATIVE], title='Revised'):
            revised, _ = write('/export', project=project)
            other = path.read_bytes()
        repeated, _ = write('/export', project=project)
        blocked(created)
        assert path.read_bytes() == encoded != other
        undo(repeated)
        assert path.read_bytes() == other
        undo(revised)
        assert path.read_bytes() == encoded
        undo(created)
        assert not path.exists()

        previous = dict(source='fixture', project=project, sessions=[dict(id='a', title='旧快照')])
        original = (json.dumps(previous, ensure_ascii=False, indent=4) + '\n').replace('\n', '\r\n').encode()
        path.write_bytes(original)
        overwritten, _ = write('/export', project=project)
        assert path.read_bytes() == encoded != original
        undo(overwritten)
        assert path.read_bytes() == original

        newer, _ = write('/export', project=project)
        external = encoded + b'\r\n'
        path.write_bytes(external)
        blocked(newer)
        assert path.read_bytes() == external
    print('OK: snapshot creation, byte-exact overwrite reversal, subsequent changes protected')

    keys = [write('/edit', id=parent, fields=dict(note=str(i)))[0] for i in range(51)]
    assert [r['id'] for r in history()] == keys[:0:-1]
    blocked(keys[0])
    print('OK: newest 50 changes, independent undo, conflicts, atomic review, tasks, handoff, bind and visibility')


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
    # Keep history checks independent of the legacy-schema and visibility assertions above.
    with patch.object(archive, 'DB', archive.DATA / 'undo.sqlite3'):
        archive.sync(automatic=True)
        with closing(archive.connect()) as undo_db:
            board.migrate(undo_db)
            check_history(board, undo_db, mgr, peer)
    with patch.object(archive, 'DB', archive.DATA / 'auto.sqlite3'):
        archive.sync(automatic=True)
        with closing(archive.connect()) as auto_db:
            board.migrate(auto_db)
            check_auto(board, auto_db, ag, mgr, peer)
    with patch.object(archive, 'DB', archive.DATA / 'confirm.sqlite3'):
        archive.sync(automatic=True)
        with closing(archive.connect()) as confirm_db:
            board.migrate(confirm_db)
            check_confirm_groups(board, confirm_db, mgr, peer)
    with patch.object(archive, 'DB', archive.DATA / 'move.sqlite3'):
        archive.sync(automatic=True)
        with closing(archive.connect()) as move_db:
            board.migrate(move_db)
            check_move_groups(board, move_db)
    check_learning(board.autogroup)
    check_purge(archive, board)
    check_ag_purge(archive, board, ag)
    assert ag.live.cli_relay("【批量审查】请只读检查本次提交")
    assert ag.live.cli_relay("Message from another agent")
    assert not ag.live.cli_relay("帮我检查一下命令行工具")
    assert not ag.live.cli_relay("【算法】实现排序")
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
