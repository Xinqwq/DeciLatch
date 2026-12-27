"""Run with python -B migrate.py. Also invoked once at board startup."""
import sqlite3
from contextlib import closing
from datetime import datetime
from archive import DATA, DB, connect


def migrate(db, backups=DATA / "Backups"):
    tables = {t for t, in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    legacy = "relations" in tables and db.execute(
        "SELECT 1 FROM relations WHERE kind IN ('parent','peer')").fetchone()
    if "dispatch" in tables and not legacy:
        return
    backups.mkdir(exist_ok=True)
    path = backups / ("before-dispatch-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".sqlite3")
    with closing(sqlite3.connect(path)) as dest:
        db.backup(dest)
        if dest.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("备份校验失败")
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS dispatch(
            id TEXT PRIMARY KEY, project TEXT NOT NULL, data TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS subtasks(
            id TEXT PRIMARY KEY, parent TEXT NOT NULL, title TEXT NOT NULL, done INTEGER NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS relations(
            kind TEXT NOT NULL, owner TEXT NOT NULL, member TEXT NOT NULL, PRIMARY KEY(kind,owner,member))""")
        if legacy:
            parents = dict(db.execute("SELECT id,parent FROM subtasks WHERE parent!=''"))
            for owner, member in db.execute("SELECT owner,member FROM relations WHERE kind='parent' ORDER BY rowid"):
                if member in parents and parents[member] != owner:
                    raise ValueError("旧关系存在多个父节点，已回滚")
                parents[member] = owner
                seen, cur = set(), member
                while cur:
                    if cur in seen:
                        raise ValueError("旧关系存在循环，已回滚")
                    seen.add(cur)
                    cur = parents.get(cur)
                # -1 follows a scene review until the parent makes an explicit decision.
                db.execute("""INSERT INTO subtasks VALUES(?,?,'',-1)
                              ON CONFLICT(id) DO UPDATE SET parent=excluded.parent,done=-1
                              WHERE subtasks.parent=''""", (member,owner))
            db.execute("""INSERT OR IGNORE INTO relations
                          SELECT 'related',min(owner,member),max(owner,member) FROM relations
                          WHERE kind IN ('peer','related') AND owner!=member""")
            db.execute("DELETE FROM relations WHERE kind IN ('parent','peer') OR (kind='related' AND owner>=member)")
    return path


if __name__ == "__main__":
    if not DB.exists():
        raise SystemExit("找不到原数据库，请先启动看板")
    with closing(connect()) as db:
        print(migrate(db) or "已是当前版本")
