"""Synthetic transcript adapters. Never read a developer's agent files."""
import json
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def read(provider):
    return {sid: (version, list(load())) for sid, version, load in sources(provider)}


with TemporaryDirectory() as temp, patch.dict(os.environ, DECILATCH_DATA=temp):
    root = Path(temp)
    (root / "config.json").write_bytes((ROOT / "config.example.json").read_bytes())
    import ag_history, archive, live
    from search_sources import sources

    with closing(archive.connect()) as db, db:
        archive.init(db)
        card = dict(ids=["old", "chat"], updated=300, counts={"user": 1})
        db.execute("INSERT INTO cards VALUES('chat',?)", (json.dumps(card),))
        db.execute("INSERT INTO edits VALUES('chat',?)", (json.dumps({"codexThread": "linked"}),))
        db.execute("INSERT INTO sources(sid,size,mtime) VALUES('old',100,1)")
        db.executemany("INSERT INTO lines(mid,stamp,role,body) VALUES(?,?,?,?)", [
            (1, 100, "user", "原问题"), (2, 120, "assistant", "答复"),
            (3, 110, "input", "追问"), (4, 200, "summary", "summary"), (5, 250, "event", "skip")])
        db.execute("INSERT INTO members SELECT 'chat',mid FROM lines")
        db.commit()
        before, messages = read("claude")["chat"]
        assert [(m["role"], m["body"]) for m in messages] == [
            ("user", "原问题"), ("user", "追问"), ("assistant", "答复")]
        assert read("claude")["chat"][0] == before
        db.execute("UPDATE sources SET mtime=2")
        db.commit()
        assert read("claude")["chat"][0] != before

    with (patch.object(live, "native_cards", return_value={"native": {}}),
          patch.object(live, "HISTORY", root / "codex.sqlite"),
          closing(sqlite3.connect(live.HISTORY)) as history):
        history.executescript("""
            CREATE TABLE thread_history_projection_state(thread_id,next_rollout_ordinal,items_revision);
            CREATE TABLE thread_items(thread_id,item_type,created_at_ms,item_json,rollout_ordinal);
            INSERT INTO thread_history_projection_state VALUES('linked',10,'v1'),('native',1,'v1'),('other',5,'v1');
        """)
        for n, (kind, item) in enumerate([
                ("userMessage", {"content": [{"type":"text", "text":"# AGENTS.md instructions"}]}),
                ("userMessage", {"content": [{"type":"image", "text":"ignored"},
                    {"type":"text", "text":"<environment_context>private</environment_context>"},
                    {"type":"text", "text":"# Files mentioned by the user:\nprivate\n## My request:\n问题"}]}),
                ("reasoning", {"text":"ignore"}),
                ("commandExecution", {"text":"ignore"}),
                ("agentMessage", {"text":"答复 password=123456789"}),
                ("agentMessage", {"phase":"analysis", "text":"ignore"})]):
            history.execute("INSERT INTO thread_items VALUES('linked',?,?,?,?)", (kind, n, json.dumps(item), n))
        history.execute("INSERT INTO thread_items VALUES('native','agentMessage',1,'{',1)")
        history.commit()
        codex = read("codex")
        assert set(codex) == {"chat", "native"} and not codex["native"][1]
        assert codex["chat"][1] == [dict(role="user", stamp=1, body="问题"),
                                     dict(role="assistant", stamp=4, body="答复 [已隐藏凭据]")]
        history.execute("UPDATE thread_history_projection_state SET items_revision='v2' WHERE thread_id='linked'")
        history.commit()
        assert read("codex")["chat"][0] != codex["chat"][0]

    rows = [dict(conversation_id=tid, app_data_dir="antigravity") for tid in ("test", "missing")]
    with (patch.object(ag_history, "HOME", root),
          patch.object(ag_history, "catalog", return_value=[(r, "", "") for r in rows])):
        log = ag_history.logfile(rows[0])
        log.parent.mkdir(parents=True)
        log.write_text('{"type":"USER_INPUT","source":"USER_EXPLICIT","content":"<USER_REQUEST>ask</USER_REQUEST>skip"}\n'
                       '{"type":"USER_INPUT","source":"SYSTEM","content":"skip"}\n'
                       '{"type":"PLANNER_RESPONSE","source":"MODEL","content":"answer"}\n', encoding="utf8")
        original = read("ag")
        assert set(original) == {"ag-test"}
        version, messages = original["ag-test"]
        assert [(r["role"], r["body"]) for r in messages] == [("user", "ask"), ("assistant", "answer")]
        with log.open("ab") as stream:
            stream.write(b'{"partial"')
        assert read("ag")["ag-test"][0] != version
        with closing(archive.connect()) as db, db:
            db.execute("INSERT INTO purged_sessions VALUES('ag-test')")
        assert not read("ag")
    with patch.object(ag_history, "catalog", side_effect=sqlite3.OperationalError("offline")):
        try:
            read("ag")
        except sqlite3.OperationalError:
            pass
        else:
            raise AssertionError("offline provider appeared empty")

print("OK: source versions, linked IDs, message filtering, masking, partial writes, missing providers")
