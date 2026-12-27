"""Read project threads, their visible Codex updates and the controller's verdicts."""
import ntpath
import re
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from uuid import UUID

from archive import CONFIG, PROJECT_NAME, clean

HISTORY = Path.home() / ".codex/thread_history_1.sqlite"
STATE = HISTORY.with_name("state_5.sqlite")
PROJECT = Path(CONFIG["project"])
REVIEWS = Path(CONFIG["reviews"])
SCENE_TITLES = CONFIG["scene_titles"]
WORKTREES = [Path(path) for path in CONFIG["worktrees"]]


def cli_relay(prompt):
    """Require an explicit hand-off or a structured CLI review, not merely a CLI origin."""
    text = (prompt or "").strip()[:300]
    if re.match(r"^(?:转发自|转交自|来自.{1,32}的消息|<agent_message\b|message from\b|\[agent[- ]message\])", text, re.I):
        return True
    return bool(re.match(r"^(?:【[^】]{1,90}】|\[[^\]]{1,90}\]|你是|你作为|请作为|you are\b|あなたは)", text, re.I)
                and re.search(r"只读|转达|转告|回传|协作请求|审查|评审|复核|审核|派单|联络|禁止执行|不要执行|read.only|review|レビュー|読み取り専用", text, re.I))


def path_key(path):
    return ntpath.normcase(ntpath.normpath(str(path).replace("/", "\\").removeprefix("\\\\?\\")))


def git_roots():
    roots = {path_key(PROJECT)}
    for gitdir in (PROJECT / ".git/worktrees").glob("*/gitdir"):
        try:
            path = gitdir.read_text(encoding="utf-8").strip()
        except (OSError, UnicodeError):
            continue
        if ntpath.isabs(path) and ntpath.basename(path) == ".git":
            roots.add(path_key(ntpath.dirname(path)))
    return roots


def project_roots(state):
    paths = list(state.execute("""SELECT r.project_id,r.path,p.name FROM project_roots r
                                  LEFT JOIN projects p ON p.id=r.project_id ORDER BY r.position"""))
    names = {}
    for pid, path, name in paths:
        if path_key(path) == path_key(PROJECT):
            names[pid] = PROJECT_NAME
        else:
            names.setdefault(pid, name or ntpath.basename(ntpath.normpath(path)))
    roots = {path_key(path):names[pid] for pid,path,_ in paths}
    roots.update({p:PROJECT_NAME for p in git_roots() if p not in roots})
    return names, sorted(roots.items(), key=lambda r:len(r[0]), reverse=True)


def path_project(directory, roots):
    return next((name for root,name in roots if directory==root or directory.startswith(root+"\\")), None)


def project_threads(state):
    root = path_key(PROJECT)
    projects, roots = project_roots(state)
    scratch = path_key(Path.home()/"Documents/Codex") + "\\"
    # Retired worktrees survive in Codex history. Match both the repository and the worktree location.
    origins = {}
    for path, url in state.execute("SELECT DISTINCT cwd,git_origin_url FROM threads WHERE git_origin_url IS NOT NULL"):
        directory = path_key(path)
        project = path_project(directory,roots)
        if url and project and (directory==root or url not in origins):
            origins[url] = project
    old_trees = {path_key(Path.home()/".codex/worktrees"),
                 path_key(Path.home()/".gemini/antigravity/worktrees"/PROJECT.name),
                 *map(path_key, WORKTREES)}
    rows = state.execute("""
        SELECT id,project_id,cwd,git_origin_url,source,archived,updated_at_ms,name,title
        FROM threads WHERE source IN ('vscode','cli','exec','appServer')
        AND coalesce(thread_source,'') NOT IN ('subagent','guardian_review')
        AND id NOT IN (SELECT child_thread_id FROM thread_spawn_edges)
        ORDER BY id
    """)
    for tid, pid, cwd, origin, source, archived, updated, name, title in rows:
        directory = path_key(cwd)
        project = projects.get(pid) if pid else path_project(directory, roots)
        if not pid and not project:
            if origin in origins and any(directory.startswith(p+"\\") for p in old_trees):
                project = origins[origin]
            elif directory.startswith(scratch):
                project = "未归属"
            elif origin and ntpath.basename(directory)==ntpath.basename(origin).removesuffix(".git").casefold():
                project = ntpath.basename(ntpath.normpath(cwd))
        if not project:
            continue
        name = clean(name or title or "").splitlines()
        title = name[0][:180] if name else "新对话 · " + tid[:8]
        yield dict(id=tid, codexThread=tid, scope="exec" if source in ("exec","cli") else "codex",
                   cliRelay=source in ("exec", "cli") and cli_relay(title),
                   title=SCENE_TITLES.get(tid, title), project=project, cwd=cwd.removeprefix("\\\\?\\"),
                   archived=bool(archived), updated=updated or 0, ids=[])


def imported(db):
    rows = db.execute("""
        SELECT json_extract(edits.data,'$.codexThread'), json_extract(cards.data,'$.title')
        FROM edits JOIN cards USING(id)
        WHERE json_extract(edits.data,'$.codexThread') IS NOT NULL
    """)
    return dict(rows)


def native_cards(db, linked):
    stars = {sid for sid, in db.execute("SELECT id FROM edits WHERE json_extract(data,'$.starred')=1")}
    with closing(sqlite3.connect(STATE.as_uri()+"?mode=ro", uri=True, timeout=1)) as state:
        state.execute("BEGIN")
        return {c["id"]: c | {"starred": c["id"] in stars}
                for c in project_threads(state) if c["id"] not in linked}


def thread_url(db, tid):
    if not isinstance(tid, str) or str(UUID(tid)) != tid:
        raise ValueError
    linked = imported(db)
    if tid not in linked and tid not in native_cards(db, linked):
        raise ValueError
    return "codex://threads/" + tid


def verdict(text):
    text = clean(text.replace("*", ""))
    score = re.search(r"(?<![\d.])(10|[0-9](?:\.\d+)?)\s*/\s*10\b", text)
    if re.search(r"未通过|不通过|退回|(?<!无)(?<!不)需返工|待返工|待整改|待修复|驳回|\bFAIL\b", text, re.I):
        state = "返工"
    elif re.search(r"待验收|待逐帧|待复审|待复验|尚未|未验收|未\s*PASS|暂缓|自评|预计|目标|待封板", text, re.I):
        state = "待验收"
    elif re.search(r"\bPASS\b|验收通过|已封板", text, re.I):
        state = "PASS"
    else:
        state = "待验收"
    return {"result": state, "score": score[1] if score else "", "detail": text[:250]}


def reviews():
    results = {}
    for line in REVIEWS.read_text(encoding="utf-8-sig").splitlines():
        cells = line.strip().strip("|").split("|")
        if len(cells) == 7 and re.fullmatch(r"\d{2}", number := cells[0].strip(" *")):
            results[number] = verdict(cells[-1])
    return results


def progress(db, tid, from_claude=False):
    turns = db.execute("""
        SELECT turn_id,status,started_at,completed_at FROM thread_turns
        WHERE thread_id=? ORDER BY rollout_ordinal DESC LIMIT 2
    """, (tid,)).fetchall()
    if not turns:
        return None
    turn, status, started, ended = turns[0]
    row = db.execute("""
        SELECT created_at_ms, json_extract(item_json,'$.text') FROM thread_items
        WHERE thread_id=? AND turn_id=? AND item_type='agentMessage'
        ORDER BY rollout_ordinal DESC LIMIT 1
    """, (tid, turn)).fetchone()
    stamp = max((ended or started or 0)*1000, row[0] if row else 0)
    if status == "inProgress":
        last = db.execute("""
            SELECT created_at_ms FROM thread_items WHERE thread_id=? AND turn_id=?
            ORDER BY rollout_ordinal DESC LIMIT 1
        """, (tid, turn)).fetchone()
        stamp = max(stamp, last[0] if last else 0)
        if stamp < (time.time()-900)*1000:
            status = "stale"
    elif status == "completed" and len(turns) == 1 and from_claude:
        status = "imported"
    message = clean(row[1]) if row and isinstance(row[1], str) else ""
    return {"status": status, "updated": stamp, "text": message[:420]}


def snapshot(db):
    linked = imported(db)
    warnings = []
    try:
        native = native_cards(db, linked)
    except sqlite3.Error:
        native = None
        warnings.append("Codex 项目索引暂不可用")
    threads = linked | {tid: c["title"] for tid,c in (native or {}).items()}
    work = {}
    try:
        with closing(sqlite3.connect(HISTORY.as_uri()+"?mode=ro", uri=True, timeout=1)) as history:
            history.execute("BEGIN")
            for tid in threads:
                if entry := progress(history, tid, tid in linked):
                    work[tid] = entry
                elif tid not in linked:
                    work[tid] = {"status": "new", "updated": native[tid]["updated"], "text": ""}
    except sqlite3.Error:
        warnings.append("Codex 记录暂不可用")
    if not warnings and len(work) != len(threads):
        warnings.append(f"{len(threads)-len(work)} 条进度未读到")
    try:
        table = reviews()
    except (OSError, UnicodeError):
        table = {}
    scenes = {}
    for tid, title in threads.items():
        if tid not in linked and native[tid]["project"] != PROJECT_NAME:
            continue
        if match := re.match(re.escape(CONFIG.get("scene_prefix", "场景")) + r"(\d{2})\b", title):
            number = match[1]
            scenes[tid] = {"number": number, **table.get(number, {})}
    if any(not s.get("result") for s in scenes.values()):
        warnings.append("验收总表未读全")
    return {"work": work, "scenes": scenes, "warnings": warnings, "native": native}
