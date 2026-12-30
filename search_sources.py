"""Read user-visible messages only when a local transcript's version changes."""
import json
import sqlite3
from contextlib import closing
from functools import partial

import ag_history
import archive
import live


def _readonly(path):
    return closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1))


def _claude_messages(sid):
    with _readonly(archive.DB) as db:
        rows = db.execute("""SELECT role, stamp, body FROM members JOIN lines USING(mid)
            WHERE id=? AND role IN ('user','input','assistant') ORDER BY stamp,mid""", (sid,)).fetchall()
    for role, stamp, body in rows:
        yield dict(role="user" if role == "input" else role, stamp=stamp, body=body)


def _claude(db):
    # The archive already redacts bodies and merges prior session IDs on rebuild.
    files = {}
    for sid, size, mtime in db.execute("SELECT sid,size,mtime FROM sources ORDER BY src"):
        files.setdefault(sid, []).append((size, mtime))
    for sid, ids, stamp, counts in db.execute("""SELECT id,json_extract(data,'$.ids'),
            json_extract(data,'$.updated'),json_extract(data,'$.counts') FROM cards
            WHERE id NOT IN (SELECT id FROM purged_sessions)""").fetchall():
        versions = [(key, files.get(key)) for key in json.loads(ids or "[]")]
        yield sid, json.dumps((versions, stamp, counts)), partial(_claude_messages, sid)


def _codex_prompt(parts):
    if not isinstance(parts, list):
        return ""
    prompts = []
    for part in parts:
        if not isinstance(part, dict) or part.get("type") != "text" or not isinstance(part.get("text"), str):
            continue
        text = part["text"].strip()
        if text.startswith(("# AGENTS.md instructions", "<environment_context>", "<turn_aborted>",
                            "<subagent_notification>", "<system-reminder>", "<local-command-")):
            continue
        if text.startswith(("# Files mentioned by the user:", "# Files pasted by the user:",
                            "# Context from my IDE", "## My request:", "# My request:")):
            text = text.partition("# My request:")[2].strip()
        if text:
            prompts.append(text)
    return "\n".join(prompts)


def _codex_messages(tid):
    # Finish the SQLite read before cleaning text or writing to the separate index.
    with _readonly(live.HISTORY) as db:
        rows = db.execute("""SELECT item_type, created_at_ms, item_json FROM thread_items
            WHERE thread_id=? AND item_type IN ('userMessage','agentMessage')
            ORDER BY rollout_ordinal""", (tid,)).fetchall()
    for kind, stamp, raw in rows:
        try:
            item = json.loads(raw)
        except (ValueError, TypeError, RecursionError):
            continue
        if not isinstance(item, dict) or item.get("phase") in ("analysis", "reasoning"):
            continue
        user = kind == "userMessage"
        text = _codex_prompt(item.get("content")) if user else item.get("text")
        if isinstance(text, str) and text.strip():
            yield dict(role="user" if user else "assistant", stamp=stamp, body=archive.clean(text))


def _codex(db):
    ids = dict(db.execute("""SELECT json_extract(edits.data,'$.codexThread'),id
        FROM edits JOIN cards USING(id) WHERE json_extract(edits.data,'$.codexThread') IS NOT NULL"""))
    ids.update((tid, tid) for tid in live.native_cards(db, ids))
    with _readonly(live.HISTORY) as history:
        rows = history.execute("""SELECT thread_id,next_rollout_ordinal,items_revision
            FROM thread_history_projection_state""").fetchall()
    for tid, ordinal, revision in rows:
        if tid in ids:
            yield ids[tid], json.dumps((tid, ordinal, revision)), partial(_codex_messages, tid)


def _ag_messages(path):
    with path.open("rb") as stream:
        for line in stream:
            if msg := ag_history.message(line):
                if msg["role"] == "antigravity":
                    msg["role"] = "assistant"
                yield msg


def _ag(db):
    removed = {sid for sid, in db.execute("SELECT id FROM purged_sessions")}
    # Close the catalog cursor before the indexer starts reading any logs.
    paths = {"ag-" + row["conversation_id"]: ag_history.logfile(row)
             for row, _, _ in ag_history.catalog()}
    for sid, path in paths.items():
        if sid in removed:
            continue
        try:
            stat = path.stat()
        except FileNotFoundError:
            continue
        yield sid, f"{stat.st_ino}:{stat.st_size}:{stat.st_mtime_ns}", partial(_ag_messages, path)


def sources(provider):
    """Yield (board card ID, version, lazy reader). An offline provider must raise."""
    with _readonly(archive.DB) as db:
        yield from {"codex": _codex, "ag": _ag, "claude": _claude}[provider](db)
