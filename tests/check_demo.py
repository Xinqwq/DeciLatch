"""Start the real demo API with no credentials, configuration or archive."""
import json
import os
import sys
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.argv[1:] = ["--demo"]
source = json.loads((ROOT / "demo.json").read_text(encoding="utf8"))
sessions = {row["id"]: row for row in source["sessions"]}
records = {row["id"]: row for row in source["records"]}
projects = {row["project"] for row in sessions.values()}
groups = {owner for kind, owner, _ in source["relations"] if kind == "group"}
queries = {"zh":"我就按了一下普攻", "en":"i tapped basic attack once", "ja":"通常攻撃を1回"}


def check_language(lang):
    def request(route, **params):
        return post(route, dict(params, lang=lang))

    translations = {}
    if lang != "zh":
        translations = json.loads((ROOT / f"demo.{lang}.json").read_text(encoding="utf8"))
        assert translations.keys() == {"projects", "groups", "sessions", "records"}
        assert translations["projects"].keys() == projects
        assert translations["groups"].keys() == groups
        for section, original in (("sessions", sessions), ("records", records)):
            assert translations[section].keys() == original.keys()
            for sid, text in translations[section].items():
                assert text.keys() == original[sid].keys() & {"title", "ask", "reply", "earlier", "body"}
                assert all(text[k] and text[k] != original[sid][k] for k in text)

    items, live = request("/cards"), request("/live")
    names = translations.get("projects", {p:p for p in projects})
    assert items["project"] == names[source["sessions"][0]["project"]]
    assert items["projectKeys"] == {name:key for key, name in names.items()}
    assert len(items["projectKeys"]) == len(projects) == 8
    assert live["projects"] == sorted(names.values())
    assert live["relations"] == [[kind, translations.get("groups", {}).get(owner, owner), member]
                                 for kind, owner, member in source["relations"]]
    for key in ("tasks", "contacts", "scenes"):
        assert live[key] == baseline[key]

    archived = {card["id"]:card for card in items["cards"]}
    counts = Counter(card["scope"] for card in archived.values())
    assert counts == {"main":8, "agent":1, "observer":1, "empty":1}
    assert all(items["stats"][key] == count for key, count in counts.items())
    assert Counter(card["scope"] for card in live["native"].values()) == {"codex":16, "exec":1}
    assert {card["project"] for card in archived.values()} == set(live["projects"])
    for sid, record in records.items():
        card = archived[sid]
        text = translations.get("records", records)[sid]
        assert card["project"] == names[record["project"]] and card["title"] == text["title"]
        assert card["scope"] == record["scope"] and sid not in live["tasks"]
        thread = request("/thread", id=sid)
        if card["scope"] == "empty":
            assert thread == [] and not card["preview"] and not card["counts"]
        else:
            assert [m["role"] for m in thread] == ["input", "memory"]
            assert [m["body"] for m in thread] == [text["ask"], text["body"]]
            assert request("/find", q=text["body"]) == [sid]
    providers = {"claude":archived, "codex":live["native"], "ag":live["ag"]}
    for sid, row in sessions.items():
        text = translations.get("sessions", sessions)[sid]
        card = providers[row["agent"]][sid]
        if row["agent"] == "claude":
            assert card["lastRole"] == "assistant" and card["scope"] in ("main", "agent")
            if card["scope"] == "agent":
                assert card["parent"] == live["tasks"][sid]["parent"] == source["tasks"][sid]
        assert card["project"] == names[row["project"]]
        assert card["title"] == text["title"] and card["preview"] == text["reply"]
        assert card["state"] == row["state"] and card["issue"] == source["issues"].get(row["project"])
        if row["agent"] == "codex":
            assert live["work"][sid]["text"] == text["reply"]
        thread = request("/thread", id=sid)
        assert [m["body"] for m in thread] == [*text.get("earlier", []), text["ask"], text["reply"]]
        assert all(m["body"] for m in thread)
        assert [m["role"] for m in thread] == ["user", card["lastRole"]] * (2 if "earlier" in row else 1)
        assert thread[-1]["stamp"] == card["updated"]

    # Each query occurs only in the first turn of its own translation.
    for language, query in queries.items():
        assert request("/find", q=query) == (["strike"] if language == lang else [])


with TemporaryDirectory() as folder:
    os.environ["DECILATCH_DATA"] = folder
    os.environ["AI_KANBAN_DATA"] = str(Path(folder) / "old")
    import board
    assert board.DEMO and board.PORT == 47632 and board.DATA == Path(folder)
    with ThreadingHTTPServer((board.HOST, 0), board.Handler) as server:
        board.PORT = server.server_port
        board.URL = f"http://{board.HOST}:{board.PORT}"
        threading.Thread(target=server.serve_forever, daemon=True).start()
        def post(route, body=None):
            req = Request(board.URL+route, data=json.dumps(body or {}).encode(),
                          headers={"X-Board":"local", "Origin":board.URL, "Content-Type":"application/json"})
            with urlopen(req, timeout=4) as reply:
                return json.load(reply)
        try:
            items = post("/cards")
            baseline = live = post("/live")
            assert items["demo"] and not items["script"] and len(live["projects"]) >= 8
            keys = {c["id"] for c in items["cards"] if c["scope"] in ("main", "agent")}
            keys |= live["ag"].keys() | live["native"].keys()
            assert keys == sessions.keys() and len(keys) == 40 and keys.isdisjoint(records)
            assert len(keys) + len(records) == len(items["cards"]) + len(live["ag"]) + len(live["native"]) == 42
            assert {t["parent"] for t in live["tasks"].values()} | live["tasks"].keys() <= keys
            assert all(member in keys and (kind == "group" or owner in keys)
                       for kind, owner, member in live["relations"])
            with ThreadPoolExecutor(max_workers=3) as pool:
                list(pool.map(check_language, queries))
            for invalid in ("fr", "", None, ["ja"]):
                assert post("/cards", {"lang":invalid}) == items
                assert post("/live", {"lang":invalid}) == live
                assert post("/thread", {"lang":invalid, "id":"strike"}) == post("/thread", {"id":"strike"})
                assert post("/find", {"lang":invalid, "q":queries["zh"]}) == ["strike"]
            assert len(post("/thread", {"id":"strike"})) >= 4
            pairs = {(e["from"],e["to"]) for e in live["contacts"]}
            assert len(pairs) == len(live["contacts"])
            assert all(src != dst and {src,dst} <= keys for src,dst in pairs)
            for kind, left, right in live["relations"]:
                if kind == "related":
                    assert live["tasks"].get(left, {}).get("parent") != right
                    assert live["tasks"].get(right, {}).get("parent") != left
            assert {("quant","manifest"), ("manifest","quant")} <= pairs
            assert live["tasks"]["trace"]["parent"] == "quant"
            assert "INT4" in live["native"]["quant"]["title"]
            assert live["native"]["quant"]["issue"] == "google-deepmind/gemma/issues/904"
            assert not live["native"]["strike"]["issue"]
            assert len({c["issue"] for c in [*items["cards"], *live["ag"].values(),
                                              *live["native"].values()] if c["issue"]}) == 6
            assert {dst for src,dst in pairs if src=="strike"} == {"hitbox","popup"}
            assert {("hitbox","timeline"), ("timeline","hitbox")} <= pairs
            for route in ("/open", "/edit", "/sync", "/import", "/export", "/task", "/relate", "/dispatch", "/ag-next", "/language"):
                assert "error" in post(route)
            assert not list(Path(folder).iterdir())
        finally:
            server.shutdown()
print("OK read-only demo, zh/en/ja,", len(live["projects"]), "projects,", len(keys),
      "sessions,", len(records), "auxiliary records, contacts, no local data writes")
