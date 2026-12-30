"""Fictional sessions for the read-only demo. No archive or agent access."""
import json
import time
from collections import Counter
from pathlib import Path

def read_sample(name):
    return json.loads(Path(__file__).with_name(name).read_text(encoding="utf8"))


sample = read_sample("demo.json")
now = int(time.time() * 1000)


def build(translations):
    """Build one read-only view. IDs, timestamps and workflow fields always come from the original."""
    archive = []
    messages = {}
    projects = translations.get("projects", {})
    groups = translations.get("groups", {})
    project_keys = {}
    relations = [[kind, groups[owner] if groups and kind == "group" else owner, member]
                 for kind, owner, member in sample["relations"]]
    live = dict(native={}, ag={}, tasks={}, work={}, scenes={}, external={}, warnings=[],
                contacts=[], relations=relations)

    for index, session in enumerate(sample["sessions"]):
        sid, agent, state = session["id"], session["agent"], session["state"]
        text = translations["sessions"][sid] if translations else session
        project = projects[session["project"]] if projects else session["project"]
        project_keys[project] = session["project"]
        stamp = now - (index + 1) * 60000
        role = {"codex":"codex", "ag":"antigravity", "claude":"assistant"}[agent]
        messages[sid] = [dict(role="user", stamp=stamp-30000, body=text["ask"]),
                         dict(role=role, stamp=stamp, body=text["reply"])]
        if "earlier" in session:
            question, answer = text["earlier"]
            messages[sid][:0] = [dict(role="user", stamp=stamp-90000, body=question),
                                 dict(role=role, stamp=stamp-60000, body=answer)]
        scope = session.get("scope", "main" if agent == "claude" else agent)
        card = dict(id=sid, ids=[sid], scope=scope, project=project, title=text["title"],
                    updated=stamp, state=state, preview=text["reply"], lastRole=role,
                    starred=False, cwd="", detail="", action="", note="", label="示例",
                    issue=sample["issues"].get(session["project"]))
        if agent == "codex":
            live["native"][sid] = dict(card, codexThread=sid)
            live["work"][sid] = dict(status="completed" if state=="waiting" else state,
                                     updated=stamp, text=text["reply"])
            if state == "waiting":
                live["scenes"][sid] = dict(number=str(index+1), result="待验收", score="", detail="")
        elif agent == "ag":
            live["ag"][sid] = dict(card, steps=len(messages[sid]), agDesktop=False)
        else:
            if scope == "agent":
                card["parent"] = sample["tasks"][sid]
            archive.append(dict(card, label="有原回复", counts=dict(user=1, assistant=1)))
        if sid in sample["tasks"]:
            live["tasks"][sid] = dict(parent=sample["tasks"][sid], title="", done=state=="done")

    # Background notes and empty files are searchable records, not conversations.
    for index, record in enumerate(sample["records"], start=len(sample["sessions"]) + 1):
        sid, scope = record["id"], record["scope"]
        text = translations["records"][sid] if translations else record
        stamp = now - index * 60000
        rows = []
        if scope == "observer":
            rows = [dict(role="input", stamp=stamp-30000, body=text["ask"]),
                    dict(role="memory", stamp=stamp, body=text["body"])]
        messages[sid] = rows
        archive.append(dict(id=sid, ids=[sid], scope=scope, title=text["title"],
                            project=projects.get(record["project"], record["project"]),
                            updated=stamp, state="inbox", preview=text.get("body", ""),
                            lastRole=rows[-1]["role"] if rows else "", counts=Counter(m["role"] for m in rows),
                            label="输入和摘要" if rows else "空文件", issue=None,
                            starred=False, cwd="", detail="", action="", note=""))

    for sender, recipient, count in sample["contacts"]:
        live["contacts"].append({"from":sender, "to":recipient, "count":count, "updated":messages[sender][-1]["stamp"]})

    live["projects"] = sorted(project_keys)
    counts = Counter(card["scope"] for card in archive)
    stats = dict(counts, prompts=counts["main"], replies=counts["main"], 有原回复=counts["main"],
                 输入和摘要=0, 仅有输入=0, files=0, synced=now, invalid=0)
    main = sample["sessions"][0]["project"]
    cards = dict(project=projects.get(main, main), projectKeys=project_keys,
                 demo=True, cards=archive, script="", stats=stats)
    return cards, live, messages


# Different browser tabs may request different languages at the same time.
views = {"zh": build({}), "en": build(read_sample("demo.en.json")), "ja": build(read_sample("demo.ja.json"))}


def api(route, data):
    lang = data.get("lang")
    cards, live, messages = views[lang if lang in ("en", "ja") else "zh"]
    if route == "/cards":
        return dict(cards, threads=messages)
    if route == "/live":
        return live
    if route == "/thread":
        return messages.get(data.get("id"), [])
    if route == "/find":
        query = str(data.get("q")).casefold()
        return [sid for sid, rows in messages.items() if any(query in m["body"].casefold() for m in rows)]
    return {"error":"演示模式只读，不会修改数据或打开真实会话。"}
