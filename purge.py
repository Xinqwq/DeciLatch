"""Confirmed local removal of standalone Claude inputs or empty Antigravity CLI entries."""
import hashlib
import json
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from uuid import UUID, uuid4

import ag_history
import archive
import board_undo

UNSAFE = "这条记录有回复、关联任务或无法单独核实来源。请改用隐藏。"
CHANGED = "确认已过期或记录有变化，请刷新后重新确认。"
FAILED = "无法完成删除，请检查文件占用和写入权限。"
pending = {}


def inspect_ag(db, sid):
    tid = sid[3:]
    if str(UUID(tid)) != tid or db.execute("SELECT 1 FROM purged_sessions WHERE id=?", (sid,)).fetchone():
        raise ValueError
    rows = [row for row, _, _ in ag_history.catalog() if row["conversation_id"] == tid]
    if len(rows) != 1 or not ag_history.can_remove_index(db, rows[0]):
        raise ValueError
    if db.execute("SELECT 1 FROM cards WHERE json_extract(data,'$.parent')=?", (sid,)).fetchone():
        raise ValueError
    # Confirm exactly the inspected catalog row and local memberships. No source path is returned.
    groups = [name for name, in db.execute(
        "SELECT owner FROM relations WHERE kind='group' AND member=? ORDER BY owner", (sid,))]
    state = [tuple(rows[0]), groups]
    for table in ("edits", "hidden_sessions", "auto_groups"):
        if board_undo.exists(db, table):
            state.extend(tuple(r) for r in db.execute("SELECT * FROM " + table + " WHERE id=?", (sid,)))
    version = hashlib.sha256(repr(state).encode()).digest()
    return {"title": "未命名会话 · " + tid[:8], "counts": {}}, None, version


def inspect(db, sid):
    if isinstance(sid, str) and sid.startswith("ag-"):
        return inspect_ag(db, sid)
    if not isinstance(sid, str) or str(UUID(sid)) != sid:
        raise ValueError
    row = db.execute("SELECT cards.data,edits.data FROM cards LEFT JOIN edits USING(id) WHERE id=?", (sid,)).fetchone()
    if not row:
        raise ValueError
    card = json.loads(row[0]) | json.loads(row[1] or "{}")
    if (card["scope"] not in ("main", "empty") or card["ids"] != [sid] or card.get("codexThread")
            or set(card["counts"]) - {"user", "input"} or card.get("parent")):
        raise ValueError
    if (db.execute("SELECT 1 FROM subtasks WHERE id=?1 OR parent=?1", (sid,)).fetchone()
            or db.execute("SELECT 1 FROM dispatch WHERE id=?", (sid,)).fetchone()
            or db.execute("SELECT 1 FROM relations WHERE kind!='group' AND (owner=?1 OR member=?1)", (sid,)).fetchone()
            or db.execute("SELECT 1 FROM cards WHERE json_extract(data,'$.parent')=?", (sid,)).fetchone()):
        raise ValueError
    _, aliases = archive.desktop()
    if sid in aliases or sid in aliases.values():
        raise ValueError
    sources = db.execute("SELECT * FROM sources WHERE sid=?", (sid,)).fetchall()
    files = [s for s in sources if s["kind"] != "history"]
    if not sources or len(files) > 1 or any(s["bad"] or s["kind"] not in ("main", "history") for s in sources):
        raise ValueError
    # Resolve the path from the local index only. Shared history files are never deletion targets.
    path = Path(files[0]["src"]) if files else None
    if list(archive.PROJECTS.glob(f"*/{sid}.jsonl")) != ([path] if path else []):
        raise ValueError
    digest = hashlib.sha256(repr((tuple(row), [tuple(s) for s in sources])).encode())
    if path:
        if (path.resolve(strict=True) != archive.PROJECTS.resolve() / path.parent.name / (sid + ".jsonl")
                or path.with_suffix("").exists() or not path.is_file()):
            raise ValueError
        stat = path.stat()
        if (stat.st_nlink != 1 or (stat.st_size, stat.st_mtime_ns) != (files[0]["size"], files[0]["mtime"])
                or (card["scope"] == "empty" and stat.st_size)):
            raise ValueError
        with path.open("rb") as stream:
            for line in stream:
                obj = json.loads(line)
                if (not isinstance(obj, dict) or obj.get("sessionId", sid) != sid
                        or obj.get("type") in ("assistant", "summary") or obj.get("isSidechain")
                        or obj.get("isCompactSummary")):
                    raise ValueError
                digest.update(line)
        digest.update(str(stat.st_ino).encode())
    return card, path, digest.digest()


def remove(db, sid):
    board_undo.forget(db, sid)
    for table in ("hidden_sessions", "auto_groups", "manual_group_hints", "edits"):
        if board_undo.exists(db, table):
            db.execute("DELETE FROM " + table + " WHERE id=?", (sid,))
    db.execute("DELETE FROM relations WHERE kind='group' AND member=?", (sid,))
    db.execute("INSERT INTO purged_sessions VALUES(?)", (sid,))
    if sid.startswith("ag-"):
        return  # This exclusion is board-only. Never delete an AG source or rebuild Claude.
    db.execute("DELETE FROM lines WHERE src IN (SELECT src FROM sources WHERE sid=?)", (sid,))
    db.execute("DELETE FROM sources WHERE sid=?", (sid,))
    db.execute("DELETE FROM cards WHERE id=?", (sid,))
    archive.rebuild(db)


def handle(data, *, confirm):
    # The sync lock serializes previews, confirmations and archive rebuilds.
    sid = data.get("id")
    if not isinstance(sid, str) or data.keys() != ({"id", "token"} if confirm else {"id"}):
        raise ValueError
    now = time.monotonic()
    if confirm:
        ticket = pending.pop(sid, None)
        if not ticket or ticket[0] != data["token"] or now > ticket[1]:
            return {"error": CHANGED}
    try:
        with closing(archive.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE" if confirm else "BEGIN")
            card, path, version = inspect(db, sid)
            if not confirm:
                token = uuid4().hex
                pending[sid] = token, now + 120, version
                return dict(token=token, title=card["title"], file=path.name if path else "",
                            count=sum(card["counts"].values()))
            if version != ticket[2]:
                return {"error": CHANGED}
            if path:
                stamp = path.stat()
            remove(db, sid)
            if path:
                # A writer can append to a session during reindexing.
                stat = path.stat()
                if (path.resolve() != archive.PROJECTS.resolve() / path.parent.name / (sid + ".jsonl")
                        or path.with_suffix("").exists() or stat != stamp or stat.st_mtime_ns != stamp.st_mtime_ns):
                    raise ValueError
                path.unlink()
        return {"ok": True}
    except (ValueError, TypeError, KeyError, RecursionError, AttributeError):
        return {"error": CHANGED if confirm else UNSAFE}
    except (OSError, sqlite3.Error):
        return {"error": FAILED}
