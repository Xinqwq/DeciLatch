"""Local topic suggestions. Only user-approved group memberships are examples."""
import hashlib
import json
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict
from contextlib import closing
from math import log, sqrt

import ag_history
import board_undo
import live

WAIT = "待确认 · 内容不足"


def ensure(db):
    # An empty owner is a durable opt-out, even after removing the last manual group.
    db.execute("""CREATE TABLE IF NOT EXISTS auto_groups(
        id TEXT PRIMARY KEY, owner TEXT NOT NULL, stamp TEXT NOT NULL)""")


def entries(db):
    if not board_undo.exists(db, "auto_groups"):
        return {}
    return {sid: (group, stamp) for sid, group, stamp in db.execute("SELECT * FROM auto_groups")}


def manual(db, ids, owner=None, remove=False):
    ensure(db)
    for sid in ids:
        if remove:
            current = db.execute("SELECT owner FROM auto_groups WHERE id=?", (sid,)).fetchone()
            if (not current or current[0] != owner) and not db.execute(
                    "SELECT 1 FROM relations WHERE kind='group' AND owner=? AND member=?", (owner, sid)).fetchone():
                continue
        elif owner != WAIT:
            db.execute("DELETE FROM relations WHERE kind='group' AND owner=? AND member=?", (WAIT, sid))
        db.execute("INSERT OR REPLACE INTO auto_groups VALUES(?,'','')", (sid,))


def clean(text):
    text = (text or "").split("# My request:")[-1].strip()
    if text.startswith(("# AGENTS.md instructions", "<environment_context>", "<turn_aborted>",
                        "<subagent_notification>", "<system-reminder>", "<local-command-")):
        return ""
    text = unicodedata.normalize("NFKC", text[:1600]).casefold()
    text = re.sub(r"https?://\S+|[a-z]:[\\/]\S+|\S+@\S+|[a-z0-9_-]{26,}", " ", text)
    if re.fullmatch(r"(?:新对话|未命名会话|用户中断|空记录|对话) · [a-f0-9]{8}|\[request interrupted by user\]", text):
        return ""
    text = re.sub(r"(祝福|生日|节日|新年)卡片", r"\1贺卡", text)
    return " ".join(text.split())[:480]


def tokens(text):
    # Overlapping pairs support Chinese and Japanese without a dictionary dependency.
    result = set()
    # A drive letter alone is often just a destination, not a disk-cleanup request.
    if (len(text) < 260 and re.search(r"[a-z]\s*盘|硬盘|磁盘|电脑空间|存储空间|清理空间|disk|ssd|\d+\s*[gt]i?b", text)
            and re.search(r"清理|清空|清掉|清一清|占用|占了|释放|满了|盘空间|空间.{0,3}不够|disk space|free up|cleanup", text)):
        text += " 磁盘空间清理"
    for word in re.findall(r"[a-z][a-z0-9+#-]*|[\u3040-\u30ff\u3400-\u9fff]+", text):
        if word.isascii():
            if len(word) >= 2:
                result.add(word)
        else:
            result.update(word[i:i+2] for i in range(len(word)-1))
    return result.difference({"帮我", "一下", "看看", "请你", "继续", "这个", "项目", "会话", "新会", "新对",
                              "对话", "能不", "不能", "未命", "命名", "the", "and", "for", "please", "this"})


def requests(db, cards):
    """Bounded first and recent requests. Never use model/tool output as instructions or training text."""
    found = defaultdict(list)
    codex = {}
    agents = set()
    for sid, card in cards.items():
        if card.get("codexThread"):
            codex[card["codexThread"]] = sid
        if card["scope"] == "ag":
            agents.add(sid)
        if card["scope"] in ("main", "agent"):
            for order in ("ASC", "DESC"):
                for body, in db.execute(f"""SELECT substr(body,1,3000) FROM members JOIN lines USING(mid)
                        WHERE id=? AND role IN ('user','input') ORDER BY members.mid {order} LIMIT 2""", (sid,)):
                    found[sid].append(clean(body))
    if codex:
        try:
            with closing(sqlite3.connect(live.HISTORY.as_uri()+"?mode=ro", uri=True, timeout=1)) as history:
                for tid, sid in codex.items():
                    for order in ("ASC", "DESC"):
                        for item, in history.execute(f"""SELECT item_json FROM thread_items
                                WHERE thread_id=? AND item_type='userMessage'
                                ORDER BY rollout_ordinal {order} LIMIT 2""", (tid,)):
                            try:
                                parts = json.loads(item)["content"]
                                found[sid].append(clean(" ".join(p["text"] for p in parts if p.get("type") == "text")))
                            except (ValueError, KeyError, AttributeError, TypeError):
                                continue
        except sqlite3.Error:
            pass
    if agents:
        try:
            for row, _, _ in ag_history.catalog():
                sid = "ag-" + row["conversation_id"]
                if sid not in agents:
                    continue
                try:
                    with ag_history.logfile(row).open("rb") as f:
                        lines = f.read(65536).splitlines()
                        if f.tell() == 65536:
                            f.seek(-65536, 2)
                            lines.extend(f.read(65536).splitlines())
                    for line in lines:
                        msg = ag_history.message(line)
                        if msg and msg["role"] == "user":
                            found[sid].append(clean(msg["body"]))
                except OSError:
                    continue
        except (sqlite3.Error, OSError):
            pass
    result = {}
    for sid, card in cards.items():
        parts = list(dict.fromkeys(filter(None, found[sid])))
        result[sid] = (clean(card["title"]), " ".join(dict.fromkeys(parts[:2]+parts[-2:])))
    return result


def classifier(groups, texts, cards):
    """Rank by group name and nearest examples. A project on its own cannot win."""
    labels = {g: clean(g) for g in groups}
    names = {g: frozenset(tokens(labels[g])) for g in groups}
    titles = {i: tokens(title) for i, (title, _) in texts.items()}
    examples = {i: titles[i] | tokens(body) for i, (_, body) in texts.items()}
    frequency = Counter()
    for g, ids in groups.items():
        frequency.update(names[g].union(*(examples[i] for i in ids)))
    # Weight distinctive terms above repeated project names and boilerplate.
    scale = max(5, 1 + log(len(groups) + 1))
    weight = {w: min(5, scale - log(n)) for w, n in frequency.items()}
    common = {w for w, n in Counter(w for name in names.values() for w in name).items() if n > 1}
    repeated = Counter(names.values())

    def choose(title, body, project):
        heading = tokens(title)
        words = heading | tokens(body)
        if not words:
            return WAIT
        query = heading or words
        scores = []
        for g, ids in groups.items():
            matched = words & names[g]
            name = labels[g]
            exact = matched and len(name) >= 2 and (name in title[:85] or name in body[:150])
            label = 0
            if not exact and repeated[names[g]] > 1:
                continue
            if exact:
                label = 1 if name in title[:85] or len(body) < 260 else .45
            elif (len(matched) >= 2 and any(frequency[w] <= 10 for w in matched - common)
                  and (matched & heading or len(body) < 260)):
                label = sum(weight[w] for w in matched) / sum(weight[w] for w in names[g])
                if label < .66:
                    label = 0
            best = second = 0
            for sid in ids:
                overlap = words & examples[sid]
                if len(overlap) < 2 or not any(frequency[w] < 5 for w in overlap):
                    continue
                score = sum(weight[w] for w in overlap) / (5 * sqrt(max(5, len(words)) * max(5, len(examples[sid]))))
                title_hits = query & titles[sid]
                if len(title_hits) >= 2 and any(frequency[w] < 5 for w in title_hits):
                    title_score = sum(weight[w] for w in title_hits) / (5 * sqrt(max(4, len(query)) * max(4, len(titles[sid]))))
                    score = max(score, title_score)
                if score > best:
                    best, second = score, best
                elif score > second:
                    second = score
            if len(body) > 240 and best < .30 and name not in title[:50]:
                continue
            if not label and best < .48:
                continue
            bonus = .035 if project and project != "未归属" and any(cards[i]["project"] == project for i in ids) else 0
            scores.append((max(label, best) + min(.08, .12 * second) + bonus, g))
        scores.sort(reverse=True)
        # A close runner-up is ambiguous even when the strongest match looks good.
        if not scores or scores[0][0] < .68 or (len(scores) > 1 and scores[0][0] - scores[1][0] < .20):
            return WAIT
        return scores[0][1]
    return choose


def refresh(db, cards, hidden):
    query = "SELECT owner,member FROM relations WHERE kind='group' ORDER BY owner,member"
    manual_links = db.execute(query).fetchall()
    excluded = set(hidden) | {i for g, i in manual_links}
    saved = entries(db)
    pool = {i: c for i, c in cards.items() if i not in excluded and not c.get("archived")
            and (i not in saved or saved[i][0] == WAIT)}
    if not pool:
        return
    groups = defaultdict(list)
    for g, i in manual_links:
        if i in cards and i not in hidden and g != WAIT:
            groups[g].append(i)
    incoming = requests(db, pool)
    vocabulary = hashlib.sha256(repr(dict(groups)).encode()).digest()
    stamps = {i: hashlib.sha256(vocabulary + repr(t).encode()).hexdigest() for i, t in incoming.items()}
    changed = [i for i in pool if i not in saved or stamps[i] != saved[i][1]]
    if not changed:
        return
    seeds = {i: cards[i] for ids in groups.values() for i in ids}
    choose = classifier(groups, requests(db, seeds), cards)
    decisions = {i: choose(*incoming[i], pool[i]["project"]) for i in changed}
    with db:
        db.execute("BEGIN IMMEDIATE")
        ensure(db)
        # A manual edit or a hide may have landed while the source logs were being read.
        current = entries(db)
        if manual_links != db.execute(query).fetchall():
            return
        blocked = set()
        if board_undo.exists(db, "hidden_sessions"):
            blocked = {r[0] for r in db.execute("SELECT id FROM hidden_sessions")}
        db.executemany("INSERT OR REPLACE INTO auto_groups VALUES(?,?,?)",
                       ((i, g, stamps[i] if g == WAIT else "") for i, g in decisions.items()
                        if i not in blocked and saved.get(i) == current.get(i)))
