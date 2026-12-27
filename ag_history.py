"""Read the project's local Antigravity catalog and user-visible dialogue only."""
import json
import ntpath
import live
import re
import sqlite3
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote, urlsplit
from uuid import UUID

from archive import CONFIG, PROJECT_NAME, clean, millis
from live import PROJECT, WORKTREES, git_roots, path_key

HOME = Path.home() / ".gemini"
MANAGER = CONFIG["ag_manager"]
PROJECT_ID = CONFIG["ag_project"]


def catalog():
    roots = git_roots() | {path_key(HOME/"antigravity/worktrees"/PROJECT.name),
                          *map(path_key, WORKTREES)}
    try:
        with closing(sqlite3.connect(live.STATE.as_uri()+"?mode=ro",uri=True,timeout=1)) as state:
            _, known = live.project_roots(state)
    except sqlite3.Error:
        known = []
    index = HOME/"antigravity/conversation_summaries.db"
    old_codex = path_key(Path.home()/".codex/worktrees") + "\\"
    with closing(sqlite3.connect(index.as_uri()+"?mode=ro", uri=True, timeout=1)) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute("""
            SELECT conversation_id, title, preview, workspace_uris, project_id, app_data_dir,
                   status, not_fully_idle, killed, step_count, last_modified_time,
                   conversation_id IN (SELECT parent_conversation_id FROM conversation_summaries
                                       WHERE parent_conversation_id!='') AS has_children
            FROM conversation_summaries WHERE nesting_depth=0 AND parent_conversation_id=''
            AND app_data_dir IN ('antigravity','antigravity-cli') ORDER BY conversation_id
        """)
        for r in rows:
            tid = r["conversation_id"]
            try:
                if str(UUID(tid)) != tid:
                    continue
                uris = json.loads(r["workspace_uris"] or "[]")
                paths = [unquote(urlsplit(u).path).lstrip("/").replace("/", "\\")
                         for u in uris if isinstance(u, str) and u.startswith("file:///")]
            except (ValueError, TypeError):
                continue
            directories = [path_key(p) for p in paths]
            if (PROJECT_ID and r["project_id"]==PROJECT_ID) or any(
                    any(p==root or p.startswith(root+"\\") for root in roots)
                    or (p.startswith(old_codex) and PROJECT.name.lower() in p.split("\\"))
                    for p in directories):
                project = PROJECT_NAME
            elif directories:
                project = live.path_project(directories[0],known)
                if not project and r["app_data_dir"]=="antigravity-cli":
                    project = "未归属"
                if not project:
                    workspace = re.split(r"\\\.claude\\worktrees\\",paths[0],flags=re.I)[0]
                    project = ntpath.basename(ntpath.normpath(workspace)) or "未归属"
            elif not r["workspace_uris"]:
                project = "未归属"
            else:
                continue
            yield r, paths[0] if paths else str(PROJECT) if project==PROJECT_NAME else "", project


def logfile(row):
    return HOME / row["app_data_dir"] / "brain" / row["conversation_id"] / ".system_generated/logs/transcript.jsonl"


def can_remove_index(db, row):
    """Only a verified empty, idle CLI index entry may be excluded from this board."""
    tid = row["conversation_id"]
    if (tid == MANAGER or row["app_data_dir"] != "antigravity-cli" or row["has_children"]
            or row["status"] != "CASCADE_RUN_STATUS_IDLE" or row["not_fully_idle"] != 0
            or row["killed"] != 0 or row["step_count"] != 0
            or row["title"] not in (None, "") or row["preview"] not in (None, "")):
        return False
    try:
        logfile(row).lstat()  # Even an empty file or broken link is not an index-only entry.
    except FileNotFoundError:
        pass
    except OSError:
        return False
    else:
        return False
    return not db.execute("""
        SELECT 1 FROM subtasks WHERE id=?1 OR parent=?1
        UNION ALL SELECT 1 FROM relations WHERE kind!='group' AND (owner=?1 OR member=?1)
        UNION ALL SELECT 1 FROM dispatch WHERE id=?1 OR json_extract(data,'$.session') IN (?1,?2)
        UNION ALL SELECT 1 FROM cards WHERE id=?1
        UNION ALL SELECT 1 FROM edits WHERE id=?1 AND json_extract(data,'$.codexThread') IS NOT NULL
        LIMIT 1""", ("ag-" + tid, tid)).fetchone()


def message(line):
    if b'PLANNER_RESPONSE' not in line and b'USER_INPUT' not in line:
        return
    try:
        m = json.loads(line)
        body = m.get("content")
        if not isinstance(body, str) or not body.strip():
            return
        if m.get("type") == "PLANNER_RESPONSE" and m.get("source") == "MODEL":
            role = "antigravity"
        elif m.get("type") == "USER_INPUT" and m.get("source") == "USER_EXPLICIT":
            role = "user"
            if "<USER_REQUEST>" in body:
                body = body.split("<USER_REQUEST>",1)[1].split("</USER_REQUEST>",1)[0]
        else:
            return
        if body.strip():
            return dict(role=role, stamp=millis(m.get("created_at")), body=clean(body))
    except (ValueError, TypeError, AttributeError):
        return


@lru_cache(maxsize=512)
def last_text(path, mtime, size):
    # Most recent events can be long tool outputs. Read backwards until there is visible text.
    with path.open("rb") as f:
        end, tail = size, b""
        while end:
            start = max(0, end-32768)
            f.seek(start)
            lines = (f.read(end-start)+tail).split(b"\n")
            tail = lines.pop(0) if start else b""
            for line in reversed(lines):
                if m := message(line):
                    return m["role"], m["body"][:420]
            end = start
    return "", ""


def cards(db, sid=None):
    stars = {key for key, in db.execute("SELECT id FROM edits WHERE id LIKE 'ag-%' AND json_extract(data,'$.starred')=1")}
    removed = {key for key, in db.execute("SELECT id FROM purged_sessions WHERE id GLOB 'ag-*'")}
    result = {}
    for r, cwd, project in catalog():
        tid = r["conversation_id"]
        key = "ag-"+tid
        if key in removed or (sid and sid != key):
            continue
        cli = r["app_data_dir"] == "antigravity-cli"
        prefix = CONFIG.get("audit_prefix")
        audit = bool(prefix) and (r["preview"] or "").startswith(prefix)
        label = "场景总控" if tid == MANAGER else "命令行" if cli else "画面审核" if audit else "桌面"
        title = clean(r["title"] or r["preview"])
        if not r["title"]:
            brief = re.match(r"【([^】]+)】", title)
            title = (brief[1] if brief else "画面审核" if audit else title[:65] or "未命名会话") + " · " + tid[:8]
        path = logfile(r)
        try:
            stat = path.stat()
            role, preview = last_text(path, stat.st_mtime_ns, stat.st_size)
        except OSError:
            role, preview = "", ""
        status = (r["status"] or "").removeprefix("CASCADE_RUN_STATUS_")
        if r["killed"] or status in ("ERROR","CANCELED","CANCELLED","FAILED"):
            state = "resume"
        elif r["not_fully_idle"] or status in ("RUNNING","IN_PROGRESS","STREAMING"):
            state = "doing"
        else:
            state = "terminal" if cli else "audit" if audit else "desktop"
        result[key] = dict(id=key, ids=[tid], title=title[:180], project=project, scope="ag", label=label,
                           cliRelay=cli and live.cli_relay(r["preview"] or title), canRemoveIndex=can_remove_index(db, r),
                           agDesktop=not cli, cwd=cwd, state=state, starred=key in stars, updated=millis(r["last_modified_time"]),
                           steps=r["step_count"], preview=preview or clean(r["preview"])[:420],
                           lastRole=role, note="", detail="", action="")
    return result


def transcript(sid):
    for row, _, _ in catalog():
        if sid == "ag-"+row["conversation_id"]:
            try:
                with logfile(row).open("rb") as f:
                    return [m for line in f if (m := message(line))]
            except FileNotFoundError:
                return []
    raise ValueError
