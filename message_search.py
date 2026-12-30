"""Private incremental index for the board. Only the background worker reads transcripts."""
import json
import sqlite3
import threading
from contextlib import closing

from archive import DATA
from search_sources import sources

INDEX = DATA / "message-search.sqlite3"
PROVIDERS = ("claude", "codex", "ag")
PAGE = 30
pending = threading.Event()
building = True
unavailable = set()


def padded(text):
    # FTS5 trigram normally skips terms shorter than 3 characters. Separators make
    # even a single CJK character searchable. The expanded text is never stored.
    return " " + " ".join(text) + " "


def init(db):
    db.create_function("padded", 1, padded)
    db.executescript("""
        PRAGMA journal_mode=WAL;
        PRAGMA synchronous=NORMAL;
        CREATE TABLE IF NOT EXISTS versions(
            provider TEXT, sid TEXT, version TEXT, PRIMARY KEY(provider,sid));
        CREATE TABLE IF NOT EXISTS messages(
            mid INTEGER PRIMARY KEY AUTOINCREMENT, provider TEXT, sid TEXT,
            role TEXT, stamp INTEGER, body TEXT);
        CREATE INDEX IF NOT EXISTS by_thread ON messages(provider,sid,mid);
        CREATE VIRTUAL TABLE IF NOT EXISTS words USING fts5(
            body, content='', tokenize='trigram', columnsize=0);
        CREATE TRIGGER IF NOT EXISTS index_message AFTER INSERT ON messages BEGIN
            INSERT INTO words(rowid,body) VALUES(new.mid,padded(new.body));
        END;
        CREATE TRIGGER IF NOT EXISTS forget_message AFTER DELETE ON messages BEGIN
            INSERT INTO words(words,rowid,body) VALUES('delete',old.mid,padded(old.body));
        END;
    """)


def replace_tail(db, provider, sid, version, read):
    # Appending to a long conversation keeps all existing links and index entries.
    old = db.execute("SELECT mid,role,stamp,body FROM messages WHERE provider=? AND sid=? ORDER BY mid",
                     (provider, sid))

    def rows():
        for m in read():
            yield (provider, sid, m["role"], m["stamp"] or 0, m["body"])

    remaining = rows()
    with db:
        for mid, role, stamp, body in old:
            current = next(remaining, None)
            if current and current[2:] == (role, stamp, body):
                continue
            old.close()
            db.execute("DELETE FROM messages WHERE provider=? AND sid=? AND mid>=?", (provider, sid, mid))
            if current:
                db.execute("INSERT INTO messages(provider,sid,role,stamp,body) VALUES(?,?,?,?,?)", current)
            break
        db.executemany("INSERT INTO messages(provider,sid,role,stamp,body) VALUES(?,?,?,?,?)", remaining)
        db.execute("INSERT OR REPLACE INTO versions VALUES(?,?,?)", (provider, sid, version))


def refresh(db):
    failed = set()
    for provider in PROVIDERS:
        versions = dict(db.execute("SELECT sid,version FROM versions WHERE provider=?", (provider,)))
        try:
            for sid, version, read in sources(provider):
                if versions.pop(sid, None) == version:
                    continue
                try:
                    replace_tail(db, provider, sid, version, read)
                except (OSError, ValueError, TypeError, OverflowError, RecursionError, sqlite3.Error):
                    failed.add(provider)
        except (OSError, ValueError, TypeError, AttributeError, KeyError, RecursionError, sqlite3.Error):
            failed.add(provider)
            continue  # An unavailable provider is not an empty catalog.
        with db:
            for sid in versions:
                db.execute("DELETE FROM messages WHERE provider=? AND sid=?", (provider, sid))
                db.execute("DELETE FROM versions WHERE provider=? AND sid=?", (provider, sid))
    return failed


def worker():
    global building, unavailable
    while True:
        pending.wait()
        pending.clear()
        try:
            with closing(sqlite3.connect(INDEX)) as db:
                init(db)
                unavailable = refresh(db)
        except (OSError, sqlite3.Error):
            unavailable = set(PROVIDERS)
        finally:
            building = False


def valid_number(value):
    return type(value) is int and 0 <= value < 2**63


def context(db, params, excluded):
    mid, sid, provider = (params.get(k) for k in ("mid", "id", "provider"))
    if not valid_number(mid) or not isinstance(sid, str) or provider not in PROVIDERS:
        raise ValueError
    if sid in excluded:
        return []
    sql = "SELECT mid,role,stamp,body FROM messages WHERE provider=? AND sid=? AND mid"
    key = (provider, sid, mid)
    before = db.execute(sql + "<? ORDER BY mid DESC LIMIT 5", key).fetchall()
    after = db.execute(sql + ">=? ORDER BY mid LIMIT 6", key).fetchall()
    if not after or after[0][0] != mid:
        return []
    rows = [dict(mid=i, role=r, stamp=s, body=b) for i, r, s, b in before[:4][::-1] + after[:5]]
    rows[0]["earlier"] = len(before) > 4
    rows[-1]["later"] = len(after) > 5
    return rows


def search(db, params, excluded):
    q, ids = params.get("q"), params.get("ids")
    provider, mine = params.get("provider", ""), params.get("mine", False)
    start, end = params.get("start", 0), params.get("end", 0)
    cursor = params.get("cursor")
    if (not isinstance(q, str) or not q.strip() or len(q) > 160 or "\x00" in q
            or not isinstance(ids, list) or not all(isinstance(v, str) and 0 < len(v) <= 256 for v in ids)
            or provider not in ("", *PROVIDERS) or type(mine) is not bool
            or not valid_number(start) or not valid_number(end) or (end and end <= start)):
        raise ValueError
    terms = list(dict.fromkeys(q.split()))
    phrase = " AND ".join('"' + padded(t).replace('"', '""') + '"' for t in terms)
    where = ["words MATCH ?", "sid IN (SELECT value FROM json_each(?))"]
    args = [phrase, json.dumps([i for i in ids if i not in excluded])]
    for predicate, value in (("provider=?", provider), ("role=?", "user" if mine else ""),
                             ("stamp>=?", start), ("stamp<?", end)):
        if value:
            where.append(predicate)
            args.append(value)
    if cursor is not None:
        if not isinstance(cursor, list) or len(cursor) != 2 or not all(map(valid_number, cursor)):
            raise ValueError
        where.append("(stamp,mid)<(?,?)")
        args.extend(cursor)
    sql = """SELECT mid,sid,provider,role,stamp FROM words CROSS JOIN messages ON mid=words.rowid
             WHERE """ + " AND ".join(where) + " ORDER BY stamp DESC, mid DESC LIMIT ?"
    rows = db.execute(sql, (*args, PAGE + 1)).fetchall()
    hits = []
    for mid, sid, source, role, stamp in rows[:PAGE]:
        body = db.execute("SELECT body FROM messages WHERE mid=?", (mid,)).fetchone()[0]
        lower = body.lower()
        pos = min((i for t in terms if (i := lower.find(t.lower())) >= 0), default=0)
        left, right = max(0, pos - 40), pos + 160
        snippet = ("…" if left else "") + body[left:right] + ("…" if right < len(body) else "")
        hits.append(dict(mid=mid, id=sid, provider=source, role=role, stamp=stamp, snippet=snippet))
    return {"hits": hits, "more": len(rows) > PAGE}


def api(route, params, excluded):
    if not INDEX.exists():
        result = {"hits": [], "more": False}
        if route == "/context":
            return []
    else:
        with closing(sqlite3.connect(INDEX.as_uri()+"?mode=ro", uri=True, timeout=1)) as db:
            db.execute("BEGIN")
            if route == "/context":
                return context(db, params, excluded)
            result = search(db, params, excluded)
    return dict(result, building=building, unavailable=sorted(unavailable))
