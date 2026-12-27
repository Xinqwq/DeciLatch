"""Fictional sessions for the read-only demo. No archive or agent access."""
import json
import time
from pathlib import Path

sample = json.loads(Path(__file__).with_name("demo.json").read_text(encoding="utf8"))
sessions = sample["sessions"]
now = int(time.time() * 1000)
archive = []
messages = {}
live = dict(native={}, ag={}, tasks={}, work={}, scenes={}, external={}, warnings=[],
            contacts=[], relations=sample["relations"], projects=sorted({s["project"] for s in sessions}))

for index, session in enumerate(sessions):
    sid, agent, state = session["id"], session["agent"], session["state"]
    stamp = now - (index + 1) * 60000
    role = {"codex":"codex", "ag":"antigravity", "claude":"assistant"}[agent]
    messages[sid] = [dict(role="user", stamp=stamp-30000, body=session["ask"]),
                     dict(role=role, stamp=stamp, body=session["reply"])]
    if "earlier" in session:
        question, answer = session["earlier"]
        messages[sid][:0] = [dict(role="user", stamp=stamp-90000, body=question),
                             dict(role=role, stamp=stamp-60000, body=answer)]
    card = dict(id=sid, ids=[sid], scope=agent, project=session["project"], title=session["title"],
                updated=stamp, state=state, preview=session["reply"], lastRole=role,
                starred=False, cwd="", detail="", action="", note="", label="示例",
                issue=sample["issues"].get(session["project"]))
    if agent == "codex":
        live["native"][sid] = dict(card, codexThread=sid)
        live["work"][sid] = dict(status="completed" if state=="waiting" else state,
                                 updated=stamp, text=session["reply"])
        if state == "waiting":
            live["scenes"][sid] = dict(number=str(index+1), result="待验收", score="", detail="")
    elif agent == "ag":
        live["ag"][sid] = dict(card, steps=len(messages[sid]), agDesktop=False)
    else:
        archive.append(dict(card, scope="main", label="有原回复", counts=dict(user=1, assistant=1)))
    if sid in sample["tasks"]:
        live["tasks"][sid] = dict(parent=sample["tasks"][sid], title="", done=state=="done")

for sender, recipient, count in sample["contacts"]:
    live["contacts"].append({"from":sender, "to":recipient, "count":count, "updated":messages[sender][-1]["stamp"]})


def api(route, data):
    if route == "/cards":
        stats = dict(main=len(archive), prompts=len(archive), replies=len(archive), 有原回复=len(archive),
                     输入和摘要=0, 仅有输入=0, agent=0, observer=0, empty=0, files=0, synced=now, invalid=0)
        return dict(project=sessions[0]["project"], demo=True, cards=archive, script="", stats=stats)
    if route == "/live":
        return live
    if route == "/thread":
        return messages.get(data.get("id"), [])
    if route == "/find":
        return [sid for sid, rows in messages.items() if any(str(data.get("q")).lower() in m["body"].lower() for m in rows)]
    return {"error":"演示模式只读，不会修改数据或打开真实会话。"}
