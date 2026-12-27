"""Reversible board edits. Only local differences are retained, never session logs."""
import json
import threading
import time
from contextlib import contextmanager

# Each key names the first column(s) of the corresponding table.
KEYS = {"hidden_sessions": "id", "edits": "id", "subtasks": "id",
        "dispatch": "id", "relations": "kind,owner,member", "auto_groups": "id"}
receipt = threading.local()
CONFLICT = "这项内容后来有改动，请先撤回相关的新操作。"


def exists(db, table):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()


def rows(db, table):
    width = len(KEYS[table].split(","))
    if not exists(db, table):
        return {}
    return {tuple(row[:width]): tuple(row) for row in db.execute("SELECT * FROM " + table)}


def append(db, kind, changes, count, sample):
    db.execute("""CREATE TABLE IF NOT EXISTS board_history(
        id INTEGER PRIMARY KEY AUTOINCREMENT, at INTEGER, kind TEXT, count INTEGER, sample TEXT, changes TEXT)""")
    receipt.id = db.execute("INSERT INTO board_history(at,kind,count,sample,changes) VALUES(?,?,?,?,?)",
                            (int(time.time()*1000), kind, count, sample,
                             json.dumps(changes, ensure_ascii=False, separators=(",", ":")))).lastrowid
    db.execute("DELETE FROM board_history WHERE id<=?", (receipt.id-50,))


@contextmanager
def record(db, kind, *tables):
    with db:
        db.execute("BEGIN IMMEDIATE")
        before = {table: rows(db, table) for table in tables}
        yield
        changes = []
        for table, old in before.items():
            new = rows(db, table)
            for key in old.keys() | new.keys():
                if old.get(key) != new.get(key):
                    changes.append((table, key, old.get(key), new.get(key)))
        if changes:
            sample = next((key[-1] for table, key, old, new in changes if new is not None), changes[0][1][-1])
            count = len({key[-1] for _, key, _, _ in changes}) if kind in ("link-group", "unlink-group", "move-group") else len(changes)
            append(db, kind, changes, 1 if kind == "bind" else count, sample)


def forget(db, sid):
    """Drop only the deleted card's changes, preserving undo for the rest of a batch."""
    if not exists(db, "board_history"):
        return
    db.execute("DELETE FROM board_history WHERE sample=? AND changes IS NULL", (sid,))
    for row, kind, payload in db.execute(
            "SELECT id,kind,changes FROM board_history WHERE kind!='export' AND instr(changes,?)", (sid,)).fetchall():
        changes = json.loads(payload)
        keep = [c for c in changes if not any(sid in key for _, key in affected([c]))]
        if not keep:
            db.execute("DELETE FROM board_history WHERE id=?", (row,))
        elif len(keep) != len(changes):
            if kind == "bind":
                raise ValueError
            count = len({c[1][-1] for c in keep}) if kind in ("link-group", "unlink-group", "move-group") else len(keep)
            db.execute("UPDATE board_history SET count=?,sample=?,changes=? WHERE id=?",
                       (count, keep[0][1][-1], json.dumps(keep, ensure_ascii=False), row))


def recent(db):
    if not exists(db, "board_history"):
        return []
    return [dict(id=i, at=at, kind=k, count=n, sample=s, undone=bool(done))
            for i, at, k, n, s, done in db.execute(
                "SELECT id,at,kind,count,sample,changes IS NULL FROM board_history ORDER BY id DESC")]


def affected(changes):
    # Check both endpoints of a reparenting so undo cannot create a cycle.
    for table, key, old, new in changes:
        yield table, tuple(key)
        # Restoring an automatic guess must not override a later manual group.
        if table == "relations" and key[0] == "group":
            yield "auto_groups", (key[-1],)
        if table == "subtasks":
            for row in (old, new):
                if row:
                    yield "parent", row[0]
                    yield "parent", row[1]


def undo(db, data, restore_export):
    if not isinstance(data, dict) or data.keys() != {"id"} or type(data["id"]) is not int or not 0 < data["id"] < 2**63:
        raise ValueError
    with db:
        db.execute("BEGIN IMMEDIATE")
        entry = exists(db, "board_history") and db.execute(
            "SELECT kind,changes FROM board_history WHERE id=?", (data["id"],)).fetchone()
        if not entry or not entry[1]:
            return {"error": "操作已撤回或记录已过期。"}
        kind, changes = entry[0], json.loads(entry[1])
        if kind == "export":
            if db.execute("""SELECT 1 FROM board_history WHERE id>? AND kind='export'
                             AND json_extract(changes,'$[0]')=?""", (data["id"], changes[0])).fetchone():
                return {"error": CONFLICT}
            if not restore_export(changes):
                return {"error": "快照文件已变动，无法安全撤回。"}
        else:
            keys = set(affected(changes))
            for payload, in db.execute("""SELECT changes FROM board_history
                    WHERE id>? AND changes IS NOT NULL AND kind!='export'""", (data["id"],)):
                if not keys.isdisjoint(affected(json.loads(payload))):
                    return {"error": CONFLICT}
            for table, key, old, new in changes:
                where = " AND ".join(name+"=?" for name in KEYS[table].split(","))
                row = db.execute(f"SELECT * FROM {table} WHERE {where}", key).fetchone()
                if (list(row) if row else None) != new:
                    return {"error": CONFLICT}
                if table == "dispatch" and old is None and kind != "bind":
                    # Removing a newly created card cannot orphan later associations.
                    if any(exists(db, t) and db.execute(f"SELECT 1 FROM {t} WHERE "+condition, key).fetchone()
                           for t, condition in (("subtasks","id=?1 OR parent=?1"),
                                                ("relations","(kind!='group' AND owner=?1) OR member=?1"),
                                                ("hidden_sessions","id=?1"), ("edits","id=?1"))):
                        return {"error": CONFLICT}
            for table, key, old, new in changes:
                if old is None:
                    where = " AND ".join(name+"=?" for name in KEYS[table].split(","))
                    db.execute(f"DELETE FROM {table} WHERE {where}", key)
                else:
                    db.execute(f"INSERT OR REPLACE INTO {table} VALUES({','.join('?' for _ in old)})", old)
        db.execute("UPDATE board_history SET changes=NULL WHERE id=?", (data["id"],))
        return {"ok": True}
