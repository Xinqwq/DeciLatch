"""Offline regression for local full-text search. No agent clients or real archives."""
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

with TemporaryDirectory() as temp, patch.dict(os.environ, DECILATCH_DATA=temp):
    (Path(temp)/"config.json").write_bytes((ROOT/"config.example.json").read_bytes())
    import archive, board, message_search as search

    with closing(archive.connect()) as db:
        archive.init(db)
        db.execute("CREATE TABLE hidden_sessions(id TEXT PRIMARY KEY)")

    def msg(body, stamp=10, role="user"):
        return dict(body=body, stamp=stamp, role=role)

    ids = ["shared", "ag-test", "many"]
    records = {
        "claude": {"shared": [msg("第一刀，打了两次"), msg("修复", 15, "assistant")]},
        "codex": {"shared": [msg('Test "quote" C++ 🔥'), msg("第一刀 重放", 20, "assistant")]},
        "ag": {"ag-test": [msg("第一刀，重放", 19)],
               "many": [msg("同一条 " + str(i)) for i in range(66)]}
    }
    reads = []

    def sources(provider):
        for sid, rows in records[provider].items():
            def reader(messages=rows, session=sid):
                reads.append(session)
                return iter(messages)
            yield sid, json.dumps(rows), reader

    def query(q, **filters):
        return board.api("/search", {"q": q, "ids": ids, **filters})

    def context(hit):
        return board.api("/context", hit)

    with closing(sqlite3.connect(search.INDEX)) as index, patch.object(search, "sources", sources):
        search.init(index)
        assert not search.refresh(index) and len(reads) == 4
        assert not search.refresh(index) and len(reads) == 4
        hits = query("第一刀")["hits"]
        assert [r["provider"] for r in hits] == ["codex", "ag", "claude"]
        assert query("刀", mine=True)["hits"] == hits[1:]
        assert query("刀", start=19, end=20)["hits"] == hits[1:2]
        assert query("刀", ids=["shared"], provider="claude")["hits"] == hits[-1:]
        assert query("刀", ids=[])["hits"] == []
        assert query("重放   第一")["hits"] == hits[:2]
        assert not query("第一刀 修复")["hits"]  # Terms must match one message.
        assert not query('第一刀 OR "anything"')["hits"]
        assert query('tEst "quote" C++ 🔥')["hits"][0]["id"] == "shared"
        assert [m["body"] for m in context(hits[0])] == ['Test "quote" C++ 🔥', "第一刀 重放"]
        assert not context(dict(hits[0], provider="claude"))
        assert not context(dict(hits[0], id="ag-test"))

        page = query("同一")
        seen = list(page["hits"])
        while page["more"]:
            last = seen[-1]
            page = query("同一", cursor=[last["stamp"], last["mid"]])
            seen.extend(page["hits"])
        assert len(seen) == len({h["mid"] for h in seen}) == 66
        target = seen[40]
        window = context(target)
        assert len(window) == 9 and window[4]["mid"] == target["mid"]
        assert window[4]["body"] == target["snippet"]
        records["ag"]["many"].append(msg("追加"))
        assert not search.refresh(index) and len(reads) == 5 and reads[-1] == "many"
        assert context(target) == window and query("追加")["hits"]
        records["ag"]["many"][25] = msg("订正")
        search.refresh(index)
        assert not context(target) and query("订正")["hits"]
        records["ag"]["many"].clear()
        search.refresh(index)
        assert not query("同一")["hits"] and not query("追加")["hits"]

        with patch.object(search, "sources", side_effect=sqlite3.OperationalError("offline")):
            assert search.refresh(index) == set(records)
        assert query("刀")["hits"] == hits
        with closing(archive.connect()) as db, db:
            db.execute("INSERT INTO hidden_sessions VALUES('ag-test')")
            db.execute("INSERT INTO purged_sessions VALUES('shared')")
        assert not query("刀")["hits"] and not any(map(context, hits))
        with closing(archive.connect()) as db, db:
            db.execute("DELETE FROM hidden_sessions")
        assert query("刀")["hits"] == hits[1:2]
        del records["ag"]["ag-test"]
        search.refresh(index)
        assert not query("刀")["hits"] and not context(hits[1])
        for params in ({"q": ""}, {"q": "x"*161}, {"q": "\x00"}, {"ids": "all"}, {"mine": "no"},
                       {"provider": ".."}, {"end": -1}, {"cursor": [0]}, {"start": 20, "end": 10}):
            try:
                board.api("/search", {"ids": ids, "q": "刀", **params})
                raise AssertionError("invalid search accepted")
            except ValueError:
                pass
print("OK: three agents, literal short terms, filters, pagination, exact context, incremental indexing and visibility")
