"""Start the real demo API with no credentials, configuration or archive."""
import json
import os
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.argv[1:] = ["--demo"]
with TemporaryDirectory() as folder:
    os.environ["AI_KANBAN_DATA"] = folder
    import board
    assert board.DEMO and board.PORT == 47632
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
            live = post("/live")
            assert items["demo"] and not items["script"] and len(live["projects"]) >= 8
            keys = {c["id"] for c in items["cards"]} | live["ag"].keys() | live["native"].keys()
            assert len(keys) == len(items["cards"]) + len(live["ag"]) + len(live["native"]) >= 40
            assert {t["parent"] for t in live["tasks"].values()} | live["tasks"].keys() <= keys
            assert all(member in keys and (kind == "group" or owner in keys)
                       for kind, owner, member in live["relations"])
            for key in keys:
                thread = post("/thread", {"id":key})
                assert len(thread) >= 2 and thread[0]["role"] == "user" and all(m["body"] for m in thread)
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
            for route in ("/open", "/edit", "/sync", "/import", "/export", "/task", "/relate", "/dispatch", "/ag-next"):
                assert "error" in post(route)
            assert not list(Path(folder).iterdir())
        finally:
            server.shutdown()
print("OK read-only demo,", len(live["projects"]), "projects,", len(keys), "sessions, contacts, no local data writes")
