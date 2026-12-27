"""Project-scoped exchanges. Only an explicit import or claim writes local records."""
import hashlib
import json
import board_undo
import autogroup
import re
import time
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4, uuid5, NAMESPACE_URL

from archive import CONFIG, PROJECT_NAME, ROOT, clean

SNAPSHOTS = Path(CONFIG.get("snapshot_dir") or ROOT / "snapshots")
STATUSES = ("待派发", "已派发", "进行中", "待验收", "返工", "已完成")
MAX_SIZE = 4 * 1024 * 1024
PROJECTS = {s.strip().casefold() for s in (PROJECT_NAME, Path(CONFIG["project"]).name, *CONFIG["aliases"]) if s.strip()}
SOURCE = re.compile(r"[\w.-]{1,45}")
FIELDS = {"title":300, "assignee":80, "D":80, "E":80, "report":5000, "link":1024}


def project(data, target=PROJECT_NAME):
    if not target or data.get("project") != target:
        raise ValueError("请明确选择当前合作项目")


def text(value, limit=300):
    if not isinstance(value,str) or len(value.strip()) > limit:
        raise ValueError("字段类型或长度不正确")
    return value.strip().encode("utf-8","replace").decode()


def valid_link(value):
    if not value:
        return ""
    if re.search(r"[\s\\\x00-\x1f]",value):
        raise ValueError("链接格式不正确")
    u = urlsplit(value)
    if u.scheme in ("https","http") and u.hostname and not u.username and not u.password:
        return value
    if re.fullmatch(r"(?:codex://threads/|conversation://)[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}",value):
        return value
    raise ValueError("仅支持网页链接和已知的会话链接")


def markdown(content):
    rows, headers = [], []
    for line in content.splitlines():
        line = line.strip()
        if not line:
            headers = []
        elif line.startswith(("- ","* ")):
            parts = re.split(r"\s*[|｜]\s*",line[2:])
            if all(re.search("[:：]",p) for p in parts):
                rows.append(dict(re.split("[:：]",p,1) for p in parts))
        elif "|" in line:
            parts = [s.strip().strip(chr(96)) for s in line.strip("|").split("|")]
            if not headers:
                headers = parts
            elif len(parts)==len(headers) and not re.fullmatch(r":?-+:?",parts[0]):
                rows.append(dict(zip(headers,parts)))
    return rows


def records(content, default_source, target=PROJECT_NAME, reserved=()):
    scope = {target.casefold()}
    if target==PROJECT_NAME:
        scope |= PROJECTS - {s.casefold() for s in reserved if s!=target}
    raw = content.lstrip("\ufeff \r\t\n")
    obj = json.loads(raw) if raw.startswith(("{","[")) else markdown(raw)
    meta = obj if isinstance(obj,dict) else {}
    rows = meta.get("sessions",meta.get("items",obj))
    if not isinstance(rows,list) or len(rows)>10000 or not rows:
        raise ValueError("请提供 JSON 会话列表或 Markdown 表格")
    source = text(default_source or meta.get("source",""),45)
    if not SOURCE.fullmatch(source) or source in (".",".."):
        raise ValueError("请填写来源代号，可用中文、字母、数字、点、下划线或短横线")
    out = {}
    for raw_row in rows:
        if not isinstance(raw_row,dict):
            continue
        row = {re.sub(r"[\s_-]","",str(k)).casefold():v for k,v in raw_row.items()}
        def field(*keys, default=""):
            return next((row[k] for k in keys if k in row),default)
        # The destination, title and author never prove project membership.
        scopes = [meta[k] for k in ("project","projectName","项目","所属项目") if k in meta]
        scopes += [row[k] for k in ("project","projectname","项目","项目名","所属项目") if k in row]
        if not scopes or not all(isinstance(s,str) and s.strip().casefold() in scope for s in scopes):
            continue
        roots = [row[k] for k in ("projectpath","workspace","cwd","项目路径") if k in row and row[k]]
        if any(not isinstance(r,str) or scope.isdisjoint(re.split(r"[/\\]",r.casefold())) for r in roots):
            continue
        try:
            sid = text(field("id","sessionid","threadid","conversationid","会话id","会话编号"),140)
            title = text(field("title","name","标题","会话标题"))
            if not title or not re.fullmatch(r"[\w./:-]+",sid):
                continue
            # Keep old IDs intact. Other projects have distinct namespaces even for the same machine.
            key = f"ext:{source}:{sid}" if target==PROJECT_NAME else f"ext:{source}:@{uuid5(NAMESPACE_URL,target+'/'+sid)}"
            pmp = row.get("pmp") if isinstance(row.get("pmp"),dict) else {}
            item = {k:text(field(k.lower(),default=pmp.get(k,"")),80) for k in "DECI"}
            item.update(id=key,session=sid,source=source,title=clean(title),
                        assignee=text(field("assignee","owner","承接人","负责人"),80),
                        provider=text(field("provider","platform","平台"),40),
                        status=text(field("status","state","状态"),80),
                        report=text(field("report","回传说明","回传"),5000),
                        link=valid_link(text(field("link","url","链接"),1024)),
                        pending=True,project=target)
            out.setdefault(key,item)
        except ValueError:
            continue
    return out,len(rows)-len(out)


def local(db):
    return {i:json.loads(v) for i,v in db.execute("SELECT id,data FROM dispatch")}


def machine(db):
    row = db.execute("SELECT value FROM info WHERE name='snapshot_source'").fetchone()
    return row[0] if row else CONFIG.get("snapshot_source","")


def merged(db, target=PROJECT_NAME, reserved=()):
    items = local(db)
    own = machine(db)
    warnings = []
    if not target:
        return items,warnings
    for p in sorted(SNAPSHOTS.glob("*.json")):
        try:
            if p.is_symlink() or p.stat().st_size>MAX_SIZE:
                raise ValueError
            body = p.read_text(encoding="utf-8-sig")
            meta = json.loads(body)
            if not isinstance(meta,dict) or meta.get("project")!=target or meta.get("source")==own:
                continue
            if not meta.get("sessions"):
                continue
            remote,_ = records(body,"",target,reserved)
            for k,v in remote.items():
                if k not in items:
                    items[k] = v | {"snapshot":True}
                elif v["status"]:
                    items[k]["remoteStatus"] = v["status"]
        except (ValueError,OSError,RecursionError):
            warnings.append("跳过无效快照 "+p.name)
    return items,warnings


def save(db,item):
    db.execute("INSERT OR REPLACE INTO dispatch VALUES(?,?,?)",
               (item["id"],item["project"],json.dumps(item,ensure_ascii=False)))


def ingest(db,data,target=PROJECT_NAME,reserved=()):
    project(data,target)
    items,skipped = records(text(data.get("content"),MAX_SIZE),data.get("source"),target,reserved)
    with board_undo.record(db, "import", "dispatch"):
        new = items.keys()-local(db).keys()
        for key in new:
            save(db,items[key])
    return {"added":len(new),"existing":len(items)-len(new),"skipped":skipped}


def export(db,data,sessions,work=None,target=PROJECT_NAME):
    project(data,target)
    source = machine(db) or "pc-"+uuid4().hex[:12]
    if not SOURCE.fullmatch(source) or source in (".",".."):
        raise ValueError("快照来源代号无效")
    rows = []
    for key,a in sessions.items():
        if a.get("project",target)!=target:
            continue
        if a["scope"]=="exec" or (a["scope"]=="ag" and a["label"] not in ("桌面","场景总控")):
            continue
        title = clean(a["title"]).splitlines()
        title = re.sub(r'(?:[A-Za-z]:[\\/]|https?://|/Users/|/home/)\S+', '[路径]',title[0] if title else "")
        tid = a.get("codexThread")
        state = (work or {}).get(tid,{}).get("status") if tid else a.get("state")
        status = {"inProgress":"进行中","doing":"进行中","new":"新会话","completed":"已回复",
                  "interrupted":"已中断","imported":"已导入","failed":"运行失败","stale":"待核实",
                  "desktop":"桌面对话","resume":"待接续"}.get(state,"待核实")
        rows.append({"id":tid or key.removeprefix("ag-"),"title":title[:120] or "会话",
                     "provider":"Codex" if tid else "Antigravity","status":status})
    if not rows:
        raise ValueError("当前项目没有可导出的会话")
    payload = {"version":1,"source":source,"project":target,"sessions":sorted(rows,key=lambda a:a["id"])}
    encoded = json.dumps(payload,ensure_ascii=False,indent=2).encode()
    if len(encoded)>MAX_SIZE:
        raise ValueError("快照超过 4 MB")
    SNAPSHOTS.mkdir(parents=True,exist_ok=True)
    suffix = "" if target==PROJECT_NAME else "-"+uuid5(NAMESPACE_URL,target).hex[:12]
    path = SNAPSHOTS / (source+suffix+".json")
    with db:
        db.execute("BEGIN IMMEDIATE")
        if path.is_symlink():
            raise ValueError("不能写入符号链接")
        original = None
        if path.exists():
            if path.stat().st_size > MAX_SIZE:
                raise ValueError("快照超过 4 MB")
            original = path.read_bytes().decode("utf8")
            previous = json.loads(original)
            if not isinstance(previous,dict) or previous.get("project")!=target or previous.get("source")!=source:
                raise ValueError("快照文件已被其他来源或项目使用")
        db.execute("INSERT OR IGNORE INTO info VALUES('snapshot_source',?)",(source,))
        if original != encoded.decode("utf8"):
            board_undo.append(db, "export", [str(path.resolve()), original, hashlib.sha256(encoded).hexdigest()], len(rows), "")
            write_snapshot(path, encoded)
    return {"count":len(rows),"path":str(path)}


def write_snapshot(path, encoded):
    tmp = path.with_suffix("."+uuid4().hex+".tmp")
    tmp.write_bytes(encoded)
    tmp.replace(path)


def restore_export(change):
    filename, original, digest = change
    path = Path(filename)
    if (path.parent != SNAPSHOTS.resolve() or path.suffix != ".json" or path.is_symlink()
            or not path.is_file() or path.stat().st_size > MAX_SIZE
            or hashlib.sha256(path.read_bytes()).hexdigest() != digest):
        return False
    if original is None:
        path.unlink()
    else:
        write_snapshot(path, original.encode("utf8"))
    return True


def transfer(db,old,new,tasks):
    # A binding collapses two identities. Never guess between conflicting reviews.
    if old in tasks and new in tasks:
        raise ValueError("双方已有父任务，请先解除其中一条关系")
    parents = {new if k==old else k:new if v["parent"]==old else v["parent"] for k,v in tasks.items()}
    seen,cur = set(),new
    while cur:
        if cur in seen:
            raise ValueError("绑定会造成循环从属")
        seen.add(cur)
        cur = parents.get(cur)
    if old in tasks:
        db.execute("DELETE FROM subtasks WHERE id=? AND parent=''",(new,))
        db.execute("UPDATE subtasks SET id=? WHERE id=?",(new,old))
    else:
        db.execute("DELETE FROM subtasks WHERE id=?",(old,))
    db.execute("UPDATE subtasks SET parent=? WHERE parent=?",(new,old))
    if db.execute("SELECT 1 FROM relations WHERE kind='group' AND member=?", (old,)).fetchone():
        autogroup.manual(db, [new])
    for k,a,b in db.execute("SELECT * FROM relations WHERE member=? OR (owner=? AND kind!='group')",(old,old)).fetchall():
        db.execute("DELETE FROM relations WHERE kind=? AND owner=? AND member=?",(k,a,b))
        if b==old:
            b=new
        if k!="group":
            a,b=sorted((new if a==old else a,b))
            if a==b:
                continue
        db.execute("INSERT OR IGNORE INTO relations VALUES(?,?,?)",(k,a,b))
    if local(db)[old].get("starred") or db.execute("SELECT 1 FROM edits WHERE id=? AND json_extract(data,'$.starred')=1",(old,)).fetchone():
        db.execute("""INSERT INTO edits VALUES(?, '{"starred":true}') ON CONFLICT(id) DO UPDATE SET
                      data=json_set(data,'$.starred',json('true'))""",(new,))
    db.execute("DELETE FROM edits WHERE id=?",(old,))
    db.execute("DELETE FROM dispatch WHERE id=?",(old,))


def dispatch(db,data,sessions,tasks,workspace=PROJECT_NAME,reserved=()):
    project(data,workspace)
    op = data.get("op")
    sid = text(data.get("id",""),200)
    tables = ("dispatch", "relations", "subtasks", "edits", "auto_groups") if op == "bind" else ("dispatch",)
    with board_undo.record(db, "assignment" if op == "edit" else op, *tables):
        known,_ = merged(db,workspace,reserved)
        if op=="create" and not sid:
            sid="dispatch:"+str(uuid4())
            item=dict(id=sid,project=workspace,pending=False,session="",source="",provider="")
        elif sid and sid in known and known[sid]["project"]==workspace:
            item=known[sid].copy()
            if data.get("updated")!=item.get("updated"):
                raise ValueError("卡片已更新，请刷新后重试")
        else:
            raise ValueError("找不到当前项目卡片")
        if op=="bind":
            target = text(data.get("target"),200)
            if not sid.startswith("dispatch:") or item["pending"]:
                raise ValueError("只能绑定未升级的手动派发卡")
            other=known.get(target)
            if other and other["project"]==workspace and other["pending"]:
                for k in ("session","source","provider","link","report","D","E","C","I"):
                    if not item.get(k):
                        item[k]=other.get(k,"")
            elif target in sessions and sessions[target].get("project",workspace)==workspace and not other:
                a=sessions[target]
                item.update(session=a.get("codexThread") or target.removeprefix("ag-"),
                            source="本机",provider="Codex" if a.get("codexThread") else "Antigravity")
            else:
                raise ValueError("请选择本项目的未绑定会话或待认领条目")
            transfer(db,sid,target,tasks(db))
            item["id"]=target
        elif op in ("create","edit","claim"):
            if (op=="claim")!=item["pending"] or (op=="create" and data.get("id")):
                raise ValueError("请先认领会话")
            for k,n in FIELDS.items():
                item[k]=text(data.get(k,item.get(k,"")),n)
            valid_link(item["link"])
            status=data.get("status",item.get("status","已派发"))
            if not item["title"] or not item["assignee"] or status not in STATUSES:
                raise ValueError("请填写标题、承接人和状态")
            item.update(pending=False,status=status)
        else:
            raise ValueError("无效的派发操作")
        item.pop("snapshot",None)
        item.pop("remoteStatus",None)
        item["updated"]=max(int(time.time()*1000),item.get("updated",0)+1)
        save(db,item)
        return item
