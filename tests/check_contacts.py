"""All inputs are synthetic. No real agent calls or transcript changes."""
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import contacts


def uid():
    return str(uuid4())


src, other, first, second, missing = (uid() for i in range(5))
a, b = "ag-"+first, "ag-"+second
native = {other: {}}
agents = {a: {"agDesktop": True}, b: {"agDesktop": False}}


def snapshot(db, visible=agents):
    # Wait for a background refresh only in tests.
    contacts._next = 0
    contacts.snapshot(db, native, visible)
    assert contacts._LOCK.acquire(timeout=5)
    contacts._LOCK.release()
    return {(r["from"], r["to"]): (r["count"], r["updated"])
            for r in contacts.snapshot(db, native, visible)}


def receipt(target):
    return json.dumps({"response": {"sendMessage": {"recipientId": target}}})


def put(db, ordinal, item, kind="commandExecution"):
    raw = json.dumps(dict(type=kind, status="completed") | item)
    db.execute("INSERT INTO thread_items VALUES(?,?,?,?,?,?)", (src, uid(), ordinal, ordinal*1000, kind, raw))
    db.execute("UPDATE thread_history_projection_state SET next_rollout_ordinal=?", (ordinal+1,))
    db.commit()


def event(text, stamp, kind="GENERIC"):
    return json.dumps(dict(content=text, created_at=stamp, type=kind, status="DONE")) + "\n"


with TemporaryDirectory() as tmp, patch.object(contacts.ag_history, "HOME", Path(tmp)), \
        patch.object(contacts.live, "HISTORY", Path(tmp)/"history.sqlite"), \
        closing(sqlite3.connect(":memory:")) as board, closing(sqlite3.connect(contacts.live.HISTORY)) as history:
    board.execute("CREATE TABLE edits(id,data)")
    board.execute("INSERT INTO edits VALUES('imported',?)", (json.dumps({"codexThread": src}),))
    history.executescript("""
        CREATE TABLE thread_history_projection_state(thread_id,next_rollout_ordinal,items_revision);
        CREATE TABLE thread_items(thread_id,item_id,updated_at_ordinal,created_at_ms,item_type,item_json);
    """)
    history.execute("INSERT INTO thread_history_projection_state VALUES(?,0,'test')", (src,))
    command = dict(command="agentapi send-message ...", aggregatedOutput=receipt(first)+"\n"+receipt(second))
    put(history, 1, command)
    put(history, 2, dict(command="cat notes.txt", aggregatedOutput=receipt(first)))
    put(history, 3, command | {"status":"failed"})
    put(history, 4, command | {"aggregatedOutput":"mention only "+first})
    put(history, 5, command | {"aggregatedOutput":receipt(missing)})
    sent = dict(tool="send_message_to_thread", arguments={"threadId":other},
                result={"content":[{"text":json.dumps({"threadId":other})}]})
    put(history, 6, sent, "mcpToolCall")
    put(history, 7, sent | {"tool":"read_thread"}, "mcpToolCall")
    put(history, 8, sent | {"arguments":{"threadId":src}}, "mcpToolCall")
    put(history, 9, sent | {"result":{"isError":True}}, "mcpToolCall")
    queued = dict(request_id=uid(), dispatch="queued", queue_id=uid(), thread_id=other)
    put(history, 10, dict(tool="send", arguments={"request_id":queued["request_id"]},
                          result={"structuredContent":queued}), "mcpToolCall")

    path = contacts.ag_history.logfile({"app_data_dir":"antigravity", "conversation_id":first})
    path.parent.mkdir(parents=True)
    queued["thread_id"] = src
    body = json.dumps(queued)
    delivered = f'Message sent to "{second}".'
    path.write_text(event(body,11000)+event(body,12000)+event(delivered,13000)
                    +event(delivered,14000,"USER_INPUT")+event(first,15000)+'{"incomplete"', encoding="utf8")
    expected = {("imported",a):(1,1000), ("imported",b):(1,1000), ("imported",other):(2,10000),
                (a,"imported"):(1,11000), (a,b):(1,13000)}
    assert snapshot(board)==expected
    with patch.object(contacts, "_codex_targets", side_effect=AssertionError("cold rescan")):
        assert snapshot(board)==expected
    put(history, 11, dict(command=f"notify-send.ps1 -ConversationId '{first}' -Message ...",
                          aggregatedOutput="agentapi exit=0 replyLength=234, matchesError=False"))
    put(history, 12, dict(command=f"notify-send.ps1 -ConversationId '{first}' -Message ...",
                          aggregatedOutput="agentapi exit=0 replyLength=234, matchesError=True"))
    put(history, 13, dict(tool="sendInput", receiverThreadIds=[other, missing, src]), "collabAgentToolCall")
    put(history, 14, command | {"aggregatedOutput":json.dumps(dict(recipientId=second, recipientMatch=True,
                                                                    contentMatch=True))})
    with path.open("a",encoding="utf8") as f:
        f.write(':true}\n'+event(delivered,16000).strip())
    expected["imported",a] = (2,11000)
    expected["imported",b] = (2,14000)
    expected["imported",other] = (3,13000)
    expected[a,b] = (2,16000)
    assert snapshot(board)==expected
    path.write_text(event(delivered,17000), encoding="utf8")
    expected.pop((a,"imported"))
    expected[a,b] = (1,17000)
    assert snapshot(board)==expected
    assert snapshot(board,None)=={("imported",other):(3,13000)}
    assert snapshot(board)==expected
    path.unlink()
    history.execute("DELETE FROM thread_history_projection_state")
    history.commit()
    assert snapshot(board)=={}
print("OK local directed contacts, receipts, one-to-many, remapping, invalid evidence, refresh and removal")
