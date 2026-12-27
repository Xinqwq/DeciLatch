"""Local send receipts only. Keep IDs and timestamps, never message bodies."""
import json
import re
import sqlite3
import threading
import time
from contextlib import closing

import ag_history
import live
from archive import millis


_UUID = r"[\da-fA-F]{8}(?:-[\da-fA-F]{4}){3}-[\da-fA-F]{12}"
_SENT = re.compile(r'(?m)^Message sent to "(' + _UUID + r')"')
_SEND = re.compile(r"""(?i)\b[\w-]*send\.ps1['"]*\s+|\bagentapi[\s,'"]+send-message\b""")
_ADDRESSEE = re.compile(r"""(?i)-ConversationId\s+['"]*(""" + _UUID + r")\b")
_CACHE = {}
_LOCK = threading.Lock()
_next = 0


def _json(text):
    try:
        obj = json.loads(text)
        return obj if isinstance(obj, dict) else {}
    except (TypeError, ValueError, RecursionError):
        return {}


def _receipts(text, key):
    if not isinstance(text, str):
        return
    for match in re.finditer(r'\{\s*"' + key + r'"\s*:', text):
        try:
            obj, _ = json.JSONDecoder().raw_decode(text, match.start())
            yield obj
        except (ValueError, RecursionError):
            continue


def _queue(obj):
    if obj.get("dispatch") == "queued" and obj.get("request_id") and obj.get("queue_id") and not obj.get("state"):
        return obj.get("thread_id")


def _codex_targets(item):
    if item.get("status") != "completed" or item.get("error"):
        return
    if item.get("type") == "commandExecution":
        cmd = item.get("command")
        if item.get("exitCode") not in (None, 0) or not isinstance(cmd, str) or not _SEND.search(cmd):
            return
        output = item.get("aggregatedOutput")
        if not isinstance(output, str):
            return
        for obj in _receipts(output, "response"):
            response = obj.get("response")
            sent = response.get("sendMessage") if isinstance(response, dict) else None
            if isinstance(sent, dict) and isinstance(sent.get("recipientId"), str):
                yield "ag-" + sent["recipientId"]
        # Some wrappers report only a validated destination or a success summary.
        ack = _json(output)
        if ack.get("recipientMatch") is True and ack.get("contentMatch") is True:
            yield "ag-" + str(ack.get("recipientId"))
        if ack.get("right_recipient") is True and ack.get("correct_content") is True:
            yield "ag-" + str(ack.get("recipient"))
        if re.match(r"(?i)^agentapi exit=0\b.*\bmatchesError=False\b", output):
            recipients = _ADDRESSEE.findall(cmd)
            if len(recipients) == 1:
                yield "ag-" + recipients[0]
        return
    if item.get("type") == "collabAgentToolCall" and item.get("tool") in ("sendInput","sendMessage","send_message"):
        if isinstance(item.get("receiverThreadIds"), list):
            yield from item["receiverThreadIds"]
        return
    tool, args, result = item.get("tool"), item.get("arguments"), item.get("result")
    if not isinstance(args, dict) or not isinstance(result, dict) or result.get("isError"):
        return
    blocks = result.get("content")
    receipts = [result.get("structuredContent")]
    if isinstance(blocks, list):
        receipts.extend(_json(b.get("text")) for b in blocks if isinstance(b, dict))
    for receipt in receipts:
        if not isinstance(receipt, dict):
            continue
        if tool == "send_message_to_thread" and receipt.get("threadId") == args.get("threadId"):
            yield receipt.get("threadId")
        elif tool == "send" and receipt.get("request_id") == args.get("request_id"):
            yield _queue(receipt)


def _codex(history, src, previous):
    meta = history.execute("SELECT next_rollout_ordinal,items_revision FROM thread_history_projection_state "
                           "WHERE thread_id=?", (src,)).fetchone()
    if not meta:
        return None, {}
    cursor, events = previous
    if cursor == meta:
        return previous
    if cursor and meta[0] > cursor[0]:
        start, events = cursor[0], events.copy()
    else:
        start, events = 0, {}
    rows = history.execute("""
        SELECT item_id,created_at_ms,item_json FROM thread_items
        WHERE thread_id=? AND updated_at_ordinal>=? AND item_type IN ('mcpToolCall','commandExecution','collabAgentToolCall')
        AND instr(item_json,'send')>0
    """, (src, start))
    for key, stamp, raw in rows:
        targets = {v.lower() for v in _codex_targets(_json(raw))
                   if isinstance(v, str) and re.fullmatch("(?:ag-)?"+_UUID, v)}
        if targets:
            events[key] = (targets, stamp)
        else:
            events.pop(key, None)
    return meta, events


def _ag(path, previous):
    stat = path.stat()
    cursor, events = previous
    version = stat.st_ino, stat.st_size, stat.st_mtime_ns
    if cursor and version == cursor[:3]:
        return previous
    if cursor and version[0] == cursor[0] and version[1] > cursor[1]:
        offset, events = cursor[3], events.copy()
    else:
        offset, events = 0, {}
    with path.open("rb") as stream:
        stream.seek(offset)
        for line in stream:
            start = offset
            if line.endswith(b"\n"):
                offset += len(line)
            if b"Message sent to" not in line and b"queue_id" not in line:
                continue
            msg = _json(line)
            text = msg.get("content")
            if msg.get("type") != "GENERIC" or msg.get("status") != "DONE" or not isinstance(text, str):
                continue
            try:
                stamp = millis(msg.get("created_at"))
            except (ValueError, TypeError, OSError, OverflowError):
                continue
            if sent := _SENT.search(text):
                events[start] = ({"ag-" + sent[1].lower()}, stamp)
            for receipt in _receipts(text, "request_id"):
                target, request = _queue(receipt), receipt.get("request_id")
                if isinstance(target, str) and re.fullmatch(_UUID, target) and isinstance(request, str):
                    events.setdefault(request, ({target.lower()}, stamp))
    return (*version, offset), events


def _refresh(codex, ag):
    global _CACHE, _next
    try:
        cache = {k: v for k, v in _CACHE.items() if k in codex or k in ag}
        try:
            with closing(sqlite3.connect(live.HISTORY.as_uri()+"?mode=ro", uri=True, timeout=1)) as history:
                for key in codex:
                    cache[key] = _codex(history, key, cache.get(key, (None, {})))
        except sqlite3.Error:
            pass
        for key, path in ag.items():
            try:
                cache[key] = _ag(path, cache.get(key, (None, {})))
            except FileNotFoundError:
                cache.pop(key, None)
            except OSError:
                continue
        _CACHE = cache
    finally:
        _next = time.monotonic()+2
        _LOCK.release()


def snapshot(db, native, ag):
    """Resolve native IDs to local card IDs, including imported Codex threads."""
    codex = {key: key for key in native or {}}
    codex.update(db.execute("SELECT json_extract(data,'$.codexThread'), id FROM edits "
                            "WHERE json_extract(data,'$.codexThread') IS NOT NULL"))
    paths = {key: ag_history.logfile({"app_data_dir": "antigravity" if card.get("agDesktop") else "antigravity-cli",
                                      "conversation_id": key[3:]})
             for key, card in (ag or {}).items() if re.fullmatch("ag-"+_UUID, key)}
    if time.monotonic() >= _next and _LOCK.acquire(False):
        threading.Thread(target=_refresh, args=(codex, paths), daemon=True).start()
    ids = codex | {key: key for key in paths}
    pairs = {}
    for src, (_, events) in _CACHE.items():
        if src not in ids:
            continue
        for targets, stamp in events.values():
            for dest in targets:
                if dest not in ids or ids[src] == ids[dest]:
                    continue
                pair = ids[src], ids[dest]
                count, updated = pairs.get(pair, (0, 0))
                pairs[pair] = count + 1, max(updated, stamp)
    return [{"from": src, "to": dest, "count": count, "updated": stamp}
            for (src, dest), (count, stamp) in sorted(pairs.items())]
