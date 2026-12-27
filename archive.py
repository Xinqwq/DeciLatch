"""Read Claude Code's local logs without invoking Claude or changing its files."""
import json
import os
import re
import sqlite3
import sys
from collections import defaultdict, Counter
from contextlib import closing
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def data_directory(drive=Path(ROOT.anchor), root=ROOT):
    override = os.environ.get("DECILATCH_DATA") or os.environ.get("AI_KANBAN_DATA")
    if override:
        return Path(override)
    folders = (root / ".local" / "data", drive / "DeciLatch-Data", drive / "AI-Kanban-Data")
    # A fresh config or an empty database must not hide an existing archive.
    for name in ("archive.sqlite3", "config.json"):
        for folder in folders:
            path = folder / name
            if path.is_file() and path.stat().st_size:
                return folder
    return folders[0]


DATA = data_directory()
DEMO = sys.argv[1:2] == ["--demo"]
CONFIG = json.loads(((ROOT / "config.example.json") if DEMO else (DATA / "config.json")).read_text(encoding="utf-8-sig"))
PROJECT_NAME = CONFIG["name"]
DB = DATA / "archive.sqlite3"
CLAUDE = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
PROJECTS = CLAUDE / "projects"


def connect():
    db = sqlite3.connect(DB, timeout=15)
    db.row_factory = sqlite3.Row
    return db


def init(db):
    db.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS sources(
            src TEXT PRIMARY KEY, sid TEXT, size INTEGER, mtime INTEGER, stamp INTEGER,
            cwd TEXT, title TEXT, bad INTEGER, kind TEXT);
        CREATE TABLE IF NOT EXISTS lines(
            mid INTEGER PRIMARY KEY, src TEXT, uid TEXT, stamp INTEGER, role TEXT, body TEXT);
        CREATE INDEX IF NOT EXISTS by_src ON lines(src);
        CREATE TABLE IF NOT EXISTS cards(id TEXT PRIMARY KEY, data TEXT);
        CREATE TABLE IF NOT EXISTS members(id TEXT, mid INTEGER PRIMARY KEY);
        CREATE INDEX IF NOT EXISTS by_card ON members(id);
        CREATE TABLE IF NOT EXISTS edits(id TEXT PRIMARY KEY, data TEXT);
        CREATE TABLE IF NOT EXISTS purged_sessions(id TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS info(name TEXT PRIMARY KEY, value TEXT);
    """)


def millis(value):
    if isinstance(value, (float, int)):
        return int(value)
    return int(datetime.fromisoformat(value).timestamp() * 1000) if value else 0


secret = re.compile(
    r"\b(?:sk-(?:ant-|proj-)?[\w-]{20,}|gh[pousr]_[\w]{20,}|github_pat_[\w]{20,}|AIza[\w-]{32,})"
    r"|(?i:\bBearer\s+[A-Za-z0-9._~+/=-]{12,})"
    r"|(?i:\b(?:api[_-]?key|access[_-]?token|password|secret[_-]?key)\b[\"']?\s*[:=]\s*[\"']?[^\s,;\"'`]{8,})")


def clean(text):
    return secret.sub("[已隐藏凭据]", text).replace("\x00", "").encode("utf-8", "replace").decode().strip()


def extract(obj):
    role = obj.get("type")
    if role == "attachment":
        queued = obj.get("attachment") or {}
        if queued.get("type") != "queued_command" or queued.get("commandMode") == "task-notification":
            return None
        human = queued.get("humanTurn") or (queued.get("origin") or {}).get("kind") == "human"
        role = "user" if human else "event"
        content = queued.get("prompt")
    elif role in ("user", "assistant") and not obj.get("isMeta"):
        content = (obj.get("message") or {}).get("content")
    else:
        return None
    if isinstance(content, list):
        parts = []
        for part in content:
            if not isinstance(part, dict):
                continue
            kind = part.get("type")
            if kind == "text":
                parts.append(part.get("text") or "")
            elif kind in ("image", "document", "audio"):
                parts.append({"image": "[图片]", "document": "[附件]", "audio": "[音频]"}[kind])
        content = "\n".join(parts)
    if not isinstance(content, str):
        return None
    if role == "user":
        content = re.sub(r"<system-reminder>.*?</system-reminder>", "", content, flags=re.S).strip()
        if obj.get("isCompactSummary"):
            role = "summary"
        elif content.startswith(("<task-notification", "<side-sessions-event", "<local-command-", "<teammate-message", "<system-reminder")):
            role = "event"
    content = clean(content)
    if content:
        return role, content


def scan_file(db, f, old, *, automatic=False):
    stat = f.stat()
    src = str(f)
    if old and (stat.st_size, stat.st_mtime_ns) == (old["size"], old["mtime"]) and (automatic or not old["bad"]):
        return False
    if old and stat.st_size < old["size"]:
        return False  # Preserve the cached transcript if Claude has truncated it.
    kind = ("agent" if f.parent.name == "subagents" else
            "observer" if "claude-mem-observer-sessions" in f.parent.name else "main")
    title = ai = cwd = ""
    stamp = bad = 0
    with f.open("rb", buffering=1024 * 1024) as stream:
        db.execute("DELETE FROM lines WHERE src=?", (src,))
        for n, raw in enumerate(stream, 1):
            if raw.startswith((b'{"type":"api-request', b'{"type":"data-flow-', b'{"type":"file-history-')):
                continue
            try:
                obj = json.loads(raw)
                typ = obj.get("type")
                if typ == "custom-title":
                    title = obj.get("customTitle") or title
                if typ == "ai-title":
                    ai = obj.get("aiTitle") or ai
                if typ not in ("user", "assistant", "attachment"):
                    continue
                if typ == "attachment" and obj.get("attachment", {}).get("type") != "queued_command":
                    continue
                cwd = obj.get("cwd") or cwd
                queued = obj.get("attachment") or {}
                when = millis(queued.get("timestamp") or obj.get("timestamp"))
                stamp = max(stamp, when)
                msg = extract(obj)
                if msg:
                    db.execute("INSERT INTO lines(src,uid,stamp,role,body) VALUES(?,?,?,?,?)",
                               (src, queued.get("source_uuid") or obj.get("uuid") or f"{src}:{n}", when, *msg))
            except (ValueError, AttributeError, TypeError, RecursionError):
                bad += 1
        if kind == "agent":
            meta = f.with_suffix(".meta.json")
            if meta.exists():
                title = json.loads(meta.read_bytes()).get("description") or title
        else:
            meta = f.with_suffix("") / "custom-title.json"
            if meta.exists():
                title = json.loads(meta.read_bytes()).get("customTitle") or title
        db.execute("INSERT OR REPLACE INTO sources VALUES(?,?,?,?,?,?,?,?,?)",
                   (src, f.stem, stat.st_size, stat.st_mtime_ns, stamp or stat.st_mtime_ns // 1000000,
                    cwd, clean(title or ai), bad, kind))
    return True


def scan(db, *, automatic=False):
    init(db)
    files = sorted([*PROJECTS.glob("*/*.jsonl"), *PROJECTS.glob("*/*/subagents/*.jsonl")],
                   key=lambda p: p.stat().st_size)
    old = {r["src"]: r for r in db.execute("SELECT * FROM sources")}
    purged = {sid for sid, in db.execute("SELECT id FROM purged_sessions")}
    changed = 0
    for f in files:
        if f.stem in purged:
            continue
        updated = scan_file(db, f, old.get(str(f)), automatic=automatic)
        changed += updated
        if updated and changed % 50 == 0:
            print(f"{changed} updated", flush=True)
    return changed


def desktop():
    base = Path(os.environ["LOCALAPPDATA"]) / "Claude-Data"
    stores = [*base.glob("*/claude-code-sessions"), Path(os.environ["APPDATA"]) / "Claude/claude-code-sessions"]
    by_id, aliases = {}, {}
    for store in stores:
        for f in store.glob("*/*/local_*.json"):
            item = json.loads(f.read_bytes())
            sid = item.get("cliSessionId")
            if sid:
                by_id[sid] = item
                for prior in item.get("priorCliSessionIds", []):
                    aliases[prior] = sid
    return by_id, aliases


def supplements(db):
    # Keep history prompts, even where a corresponding transcript has expired.
    history = CLAUDE / "history.jsonl"
    rows = defaultdict(list)
    paths = {}
    if history.exists():
        with history.open("rb") as stream:
            for n, line in enumerate(stream):
                h = json.loads(line)
                sid = h.get("sessionId")
                if not sid or not h.get("display"):
                    continue
                body = h["display"]
                for i, pasted in (h.get("pastedContents") or {}).items():
                    if pasted.get("type") == "text" and pasted.get("content"):
                        body = re.sub(r"\[Pasted text #" + re.escape(i) + r"[^\]]*\]", lambda _: pasted["content"], body)
                paths[sid] = h.get("project", "")
                rows[sid].append((f"h{n}", millis(h["timestamp"]), "input", clean(body)))
    mem = Path.home() / ".claude-mem/claude-mem.db"
    logs = {r[0] for r in db.execute("SELECT sid FROM sources WHERE kind='main' AND size>0")}
    if mem.exists():
        with closing(sqlite3.connect(mem.as_uri() + "?mode=ro", uri=True)) as m:
            m.row_factory = sqlite3.Row
            for a in m.execute("SELECT * FROM sdk_sessions WHERE platform_source='claude'"):
                sid = a["content_session_id"]
                if sid in logs:
                    continue
                paths[sid] = a["cwd"] or a["project"]
                existing = Counter(row[3] for row in rows[sid])
                for p in m.execute("SELECT * FROM user_prompts WHERE content_session_id=?", (sid,)):
                    body = clean(p["prompt_text"] or "")
                    if existing[body]:
                        existing[body] -= 1
                    elif body:
                        rows[sid].append((f"p{p['id']}", p["created_at_epoch"], "input", body))
                for s in m.execute("SELECT * FROM session_summaries WHERE memory_session_id=?", (a["memory_session_id"],)):
                    fields = [("request", "请求"), ("investigated", "调查"), ("learned", "发现"),
                              ("completed", "完成"), ("next_steps", "后续"), ("notes", "备注")]
                    body = "\n\n".join(label + " · " + s[k] for k, label in fields if s[k])
                    if body:
                        rows[sid].append((f"m{s['id']}", s["created_at_epoch"], "memory", clean(body)))
    purged = {sid for sid, in db.execute("SELECT id FROM purged_sessions")}
    for sid, entries in rows.items():
        if sid in purged:
            continue
        src = "history/" + sid
        db.execute("INSERT OR IGNORE INTO sources VALUES(?,?,0,0,?,?,'',0,'history')",
                   (src, sid, max(e[1] for e in entries), paths[sid]))
        known = {(r["stamp"], r["role"], r["body"]) for r in db.execute("SELECT * FROM lines WHERE src=?", (src,))}
        db.executemany("INSERT INTO lines(src,uid,stamp,role,body) VALUES(?,?,?,?,?)",
                       [(src, uid, ts, role, text) for uid, ts, role, text in entries if (ts, role, text) not in known])


def project_name(path):
    root = Path(CONFIG["project"])
    if Path(path).is_relative_to(root):
        return PROJECT_NAME
    for folder in CONFIG.get("repository_folders", []):
        match = re.search(re.escape(folder) + r"[\\/-]([^\\/]+)", path, re.I)
        if match:
            return match[1].split("--")[0]
    if any(alias.lower() in path.lower() for alias in CONFIG["aliases"]):
        return PROJECT_NAME
    if "scratch-workspaces" in path:
        return "Claude 临时工作区"
    if "observer-sessions" in path:
        return "Claude Mem"
    if "\\Temp\\" in path:
        return "临时目录"
    return Path(path).name or path or "未指定项目"


def short(text, n):
    return " ".join(text.split())[:n]


def rebuild(db):
    desk, aliases = desktop()
    # Claude may remove desktop metadata after a subscription expires.
    for row in db.execute("SELECT data FROM cards"):
        old = json.loads(row[0])
        sid = old["id"]
        if old["scope"] != "main" or sid in desk or sid in aliases:
            continue
        for prior in old["ids"]:
            aliases.setdefault(prior, sid)
        if old["packed"] or old["archived"] or len(old["ids"]) > 1:
            desk[sid] = dict(title=old["title"], cwd=old["cwd"], isArchived=old["archived"],
                             isStarred=old["starred"], postTurnSummary=dict(status_category=old["packed"],
                             status_detail=old["detail"], needs_action=old["action"]))
    for prior, sid in aliases.items():
        db.execute("INSERT OR IGNORE INTO edits SELECT ?,data FROM edits WHERE id=?", (sid, prior))
    groups = defaultdict(list)
    for r in db.execute("SELECT * FROM sources ORDER BY stamp"):
        if r["kind"] == "agent":
            sid = Path(r["src"]).parts[-3] + "/" + r["sid"]
        else:
            sid = aliases.get(r["sid"], r["sid"])
        groups[sid].append(r)
    db.execute("DELETE FROM members")
    db.execute("DELETE FROM cards")
    stats = Counter()
    stats["files"], stats["invalid"] = db.execute("SELECT count(*),sum(bad) FROM sources WHERE kind!='history'").fetchone()
    for sid, sources in groups.items():
        meta = desk.get(sid, {})
        summary = meta.get("postTurnSummary") or {}
        kind = next((s["kind"] for s in sources if s["kind"] != "history"), "history")
        parent = sid.split("/")[0] if kind == "agent" else ""
        rows, seen, prompts = [], set(), Counter()
        for s in sorted(sources, key=lambda s: s["kind"] == "history"):
            for r in db.execute("SELECT * FROM lines WHERE src=? ORDER BY mid", (s["src"],)):
                if r["role"] == "input" and prompts[r["body"]]:
                    prompts[r["body"]] -= 1
                    continue
                if r["role"] not in ("input", "memory") and r["uid"] in seen:
                    continue
                seen.add(r["uid"])
                if r["role"] == "user":
                    prompts[r["body"]] += 1
                rows.append(r)
        rows.sort(key=lambda r: r["stamp"])
        db.executemany("INSERT INTO members VALUES(?,?)", ((sid, r["mid"]) for r in rows))
        counts = Counter(r["role"] for r in rows)
        asks = [r["body"] for r in rows if r["role"] in ("user", "input")]
        first = next((x for x in asks if not x.startswith(("/", "<command-"))), asks[0] if asks else "")
        latest = next((r["body"] for r in reversed(rows) if r["role"] in ("user", "assistant", "input")), "")
        interrupted = latest.startswith("Claude Code can't use your Claude subscription")
        if interrupted:
            latest = next((r["body"] for r in reversed(rows) if r["role"] in ("user", "assistant")
                           and not r["body"].startswith("Claude Code can't use your Claude subscription")), "")
        title = meta.get("title") or next((s["title"] for s in reversed(sources) if s["title"]), "")
        title = clean(title) or short(re.sub(r"<[^>]+>", "", first), 68) or ("空记录 · " if not rows else "对话 · ") + sid[:8]
        if title == "[Request interrupted by user]":
            title = "用户中断 · " + sid[:8]
        cwd = meta.get("originCwd") or meta.get("cwd") or next((s["cwd"] for s in reversed(sources) if s["cwd"]), "")
        if not cwd and kind == "main":
            cwd = Path(sources[0]["src"]).parent.name
        stamp = max([s["stamp"] for s in sources] + [r["stamp"] for r in rows])
        packed = summary.get("status_category")
        state = {"completed": "done", "blocked": "waiting", "review_ready": "waiting"}.get(packed, "inbox")
        if meta.get("isArchived"):
            state = "done"
        if interrupted:
            state = "resume"
        scope = "main" if kind in ("history", "main") else kind
        if not rows:
            scope = "empty"
        label = ("有原回复" if counts["assistant"] else "输入和摘要" if counts["memory"] else "仅输入" if rows else "空文件")
        stats[scope] += 1
        if scope == "main":
            stats[label] += 1
            stats["replies"] += counts["assistant"]
            stats["prompts"] += counts["user"] + counts["input"]
        record = dict(id=sid, title=title, project=project_name(cwd), cwd=cwd,
                      scope=scope, parent=aliases.get(parent, parent), updated=stamp, state=state, interrupted=interrupted,
                      starred=bool(meta.get("isStarred")), label=label, counts=counts,
                      detail=clean(summary.get("status_detail") or ""), action=clean(summary.get("needs_action") or ""),
                      preview=short(latest, 180), archived=bool(meta.get("isArchived")), packed=packed,
                      ids=sorted(set(s["sid"] for s in sources)), note="")
        db.execute("INSERT INTO cards VALUES(?,?)", (sid, json.dumps(record, ensure_ascii=False)))
    stats["synced"] = millis(datetime.now().isoformat())
    db.execute("INSERT OR REPLACE INTO info VALUES('stats',?)", (json.dumps(stats),))
    return stats


def sync(*, automatic=False):
    with closing(connect()) as db, db:
        changed = scan(db, automatic=automatic)
        if automatic and not changed:
            return 0, None
        if not automatic:
            supplements(db)
        return changed, dict(rebuild(db))


if __name__ == "__main__":
    print(sync())
