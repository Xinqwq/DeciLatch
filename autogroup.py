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


def manual_hints(db):
    # Keep derived advice separate from the hand-edited relations and rejection/undo state.
    if not board_undo.exists(db, "manual_group_hints"):
        return {}
    return dict(db.execute("SELECT id,stamp FROM manual_group_hints"))


def recommendations(stamp):
    payload = stamp.partition(":")[2]
    if not payload:
        return [], []
    result = json.loads(payload)
    if isinstance(result, list):  # Earlier stamps stored just the content matches.
        return result, []
    return result["matches"], result["common"]


def manual(db, ids, owner=None, remove=False, *, move_from=None):
    ensure(db)
    saved = entries(db)
    for sid in ids:
        current, stamp = saved.get(sid, ("", ""))
        if move_from is not None:
            # Keeping an automatic assignment makes it a confirmed membership.
            if current and current != WAIT and current not in move_from:
                db.execute("INSERT OR IGNORE INTO relations VALUES('group',?,?)", (current, sid))
                current = ""
            if move_from:
                for group, in db.execute("SELECT owner FROM relations WHERE kind='group' AND member=?", (sid,)).fetchall():
                    if group in move_from:
                        db.execute("DELETE FROM relations WHERE kind='group' AND owner=? AND member=?", (group, sid))
                        stamp = group
        if remove:
            if current != owner and not db.execute(
                    "SELECT 1 FROM relations WHERE kind='group' AND owner=? AND member=?", (owner, sid)).fetchone():
                continue
        elif owner != WAIT:
            db.execute("DELETE FROM relations WHERE kind='group' AND owner=? AND member=?", (WAIT, sid))
        # For a manual override, retain only the most recently rejected group for this card.
        rejected = current or stamp
        if remove:
            rejected = owner
        if rejected == WAIT or (not remove and rejected == owner):
            rejected = ""
        db.execute("INSERT OR REPLACE INTO auto_groups VALUES(?,'',?)", (sid, rejected))


def clean(text):
    text = (text or "").split("# My request:")[-1].strip()
    if text.startswith(("# AGENTS.md instructions", "<environment_context>", "<turn_aborted>",
                        "<subagent_notification>", "<system-reminder>", "<local-command-")):
        return ""
    if len(text) > 3200:
        text = text[:1800] + " " + text[-1400:]
    text = unicodedata.normalize("NFKC", text).casefold()
    text = re.sub(r"https?://\S+|\S+@\S+|[a-f0-9-]{20,}|[a-z0-9_-]{60,}", " ", text)
    if re.fullmatch(r"(?:新对话|未命名会话|用户中断|空记录|对话) · [a-f0-9]{8}|\[request interrupted by user\]", text):
        return ""
    text = re.sub(r"(祝福|生日|节日|新年)卡片", r"\1贺卡", text)
    return " ".join(text.split())


def tokens(text):
    # Overlapping pairs support Chinese and Japanese without a dictionary dependency.
    result = set()
    # A drive letter alone is often just a destination, not a disk-cleanup request.
    if (len(text) < 260 and re.search(r"[a-z]\s*盘|硬盘|磁盘|电脑空间|存储空间|清理(?:一下)?空间|disk|ssd|\d+\s*[gt]i?b", text)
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


def features(title, body):
    words = Counter()
    for text, boost in ((title, 3), (body, 1)):
        for word in tokens(text):
            words[word] += boost
        for char in set(re.findall(r"[\u3400-\u9fff]", text)):
            words[char] += .45 * boost
    for number in set(re.findall(r"(?<!\d)\d{1,2}(?!\d)", title)):
        words["#" + number] += 2
    return words


def classifier(groups, texts, cards, rejected=None):
    """A normalized TF-IDF profile per manual group plus individual examples."""
    docs = {i: features(*pair) for i, pair in texts.items()}
    counts = Counter(w for row in docs.values() for w in row)
    weights = {w: log((len(docs) + 2) / (n + 1)) for w, n in counts.items()}

    def vector(row):
        raw = {w: n * weights[w] for w, n in row.items() if w in weights}
        norm = sqrt(sum(v * v for v in raw.values())) or 1
        return {w: v / norm for w, v in raw.items()}

    vectors = {i: vector(row) for i, row in docs.items()}
    index = defaultdict(list)
    for i, row in vectors.items():
        for w, value in row.items():
            index[w].append((i, value))
    norms, labels, terms = {}, {}, {}
    projects, folders, negatives = defaultdict(Counter), defaultdict(Counter), defaultdict(list)
    for i, g in (rejected or {}).items():
        negatives[g].append(i)
    for g, ids in groups.items():
        total = Counter()
        for i in ids:
            total.update(vectors[i])
            card = cards.get(i, {})
            projects[card.get("project")][g] += 1
            folders[card.get("cwd")][g] += 1
        norms[g] = sqrt(sum(v * v for v in total.values())) or 1
        labels[g] = vector(features(clean(g), ""))
        terms[g] = tokens(clean(g))

    def choose(title, body, project, cwd="", suggestions=None, fallbacks=None):
        words = features(title, body)
        if not groups:
            return WAIT
        heading = tokens(title)
        query = vector(words)
        same = projects[project] if project and project != "未归属" else Counter()
        nearby = folders[cwd] if cwd else Counter()
        sims = defaultdict(float)
        for w, value in query.items():
            for i, term in index[w]:
                sims[i] += value * term
        scores, explicit = [], []
        for g, ids in groups.items():
            hits = [sims.get(i, 0) for i in ids]
            centroid = sum(hits) / norms[g]
            label = sum(query.get(w, 0) * v for w, v in labels[g].items())
            nearest = max(hits)
            evidence = centroid + .45 * nearest + 1.2 * label
            if terms[g] and terms[g].issubset(words) and (len(body) < 260 or terms[g].issubset(heading)):
                explicit.append(g)
                evidence = max(evidence, 2.3)
            if not evidence:
                continue
            score = evidence * (1.3 if g in same else 1) + .12 * (g in same)
            # An exclusive worktree helps distinguish near-identical review templates.
            if g in nearby:
                score += 1.5 * min(1, evidence * 3) / len(nearby)
            correction = max((sims.get(i, 0) for i in negatives.get(g, ())), default=0)
            # An explicitly corrected near-duplicate should not repeat the old guess.
            if correction >= .8:
                continue
            score -= 1.5 * correction
            scores.append((score, g, evidence, nearest))
        scores.sort(reverse=True)
        if suggestions is not None:
            suggestions.extend(g for score, g, evidence, _ in scores[:3] if score > 0 and evidence >= .08)
        if fallbacks is not None and not suggestions:
            # Frequency alone can offer a shortcut, never a classification.
            for counts in (nearby, same):
                for g, n in counts.most_common(3):
                    if n >= 2 and g not in fallbacks and len(fallbacks) < 3:
                        fallbacks.append(g)
        if not scores or len(explicit) > 1:
            return WAIT
        score, best, evidence, nearest = scores[0]
        runner = scores[1][0] if len(scores) > 1 else 0
        # Unknown prompts and close matches go to review even inside a known project.
        margin = .25 if best in same else .43
        if evidence < .15 or score - max(0, runner) < margin * sqrt(max(score, .01)):
            return WAIT
        if best not in explicit:
            if best not in same and nearest < .15 and evidence < .45:
                return WAIT
            if sum(len(w) > 1 and w in weights for w in words) < 2:
                return WAIT
        return best

    return choose


def refresh(db, cards, hidden):
    query = "SELECT owner,member FROM relations WHERE kind='group' ORDER BY owner,member"
    links = db.execute(query).fetchall()
    excluded = set(hidden) | {i for g, i in links}
    saved = entries(db)
    manual_wait = {i for g, i in links if g == WAIT and i in cards and i not in hidden}
    cached = manual_hints(db)
    obsolete = cached.keys() - manual_wait
    pool = {i: c for i, c in cards.items() if i not in excluded and not c.get("archived")
            and (i not in saved or saved[i][0] == WAIT)}
    pool.update({i: cards[i] for i in manual_wait})
    if not pool and not obsolete:
        return
    groups = defaultdict(list)
    for g, i in links:
        if i in cards and i not in hidden and g != WAIT:
            groups[g].append(i)
    rejected = {i: stamp for i, (owner, stamp) in saved.items()
                if not owner and stamp in groups and i in cards and i not in hidden}
    seeds = {i: cards[i] for ids in groups.values() for i in ids}
    seeds.update({i: cards[i] for i in rejected})

    # Revisit pending cards after a correction or a change to a training example.
    def location(c):
        return c.get("project"), c.get("cwd")

    training = ("profile-v2", dict(groups), rejected,
                [(location(c), c.get("updated"), c.get("title")) for c in seeds.values()])
    vocabulary = hashlib.sha256(repr(training).encode()).digest()
    incoming = requests(db, pool)
    stamps = {i: hashlib.sha256(vocabulary + repr((text, location(pool[i]))).encode()).hexdigest()
              for i, text in incoming.items()}
    changed = []
    for i in pool:
        prior = cached.get(i, "") if i in manual_wait else saved.get(i, ("", ""))[1]
        if prior.partition(":")[0] != stamps[i]:
            changed.append(i)
    if not changed and not obsolete:
        return
    if changed:
        choose = classifier(groups, requests(db, seeds), cards, rejected)
    decisions, hints = [], []
    for i in changed:
        matches, common = [], []
        group = choose(*incoming[i], *location(pool[i]), matches, common)
        if i not in manual_wait and group != WAIT:
            decisions.append((i, group, ""))
            continue
        if i in manual_wait:
            common = [g for g in common if g != rejected.get(i) and i not in groups[g]]
            matches = [g for g in matches if g != rejected.get(i) and i not in groups[g]]
        stamp = stamps[i] + ":" + json.dumps(dict(matches=matches, common=common), ensure_ascii=False)
        if i in manual_wait:
            hints.append((i, stamp))
        else:
            decisions.append((i, WAIT, stamp))
    with db:
        db.execute("BEGIN IMMEDIATE")
        # A manual edit or hide may have landed while the source logs were being read.
        if (links != db.execute(query).fetchall() or saved != entries(db) or
                (board_undo.exists(db, "hidden_sessions") and
                 hidden != {r[0] for r in db.execute("SELECT id FROM hidden_sessions")})):
            return
        if decisions:
            ensure(db)
            db.executemany("INSERT OR REPLACE INTO auto_groups VALUES(?,?,?)", decisions)
        if hints or obsolete:
            db.execute("CREATE TABLE IF NOT EXISTS manual_group_hints(id TEXT PRIMARY KEY, stamp TEXT NOT NULL)")
            db.executemany("DELETE FROM manual_group_hints WHERE id=?", ((i,) for i in obsolete))
            db.executemany("INSERT OR REPLACE INTO manual_group_hints VALUES(?,?)", hints)
