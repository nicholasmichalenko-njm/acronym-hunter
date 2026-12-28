"""Graphics Review, a round you can trust (4.323.0, GV-1, open item 255; graphics direction page, "Graphics Review, a
round you can trust: the design"). Standard library only, no files, like grmodel.py, whose state it works on.

Carried threads: a thread stays on the version it was drawn on. While it is open it also shows on the newest version,
where the person who opened it, or a Designer, answers Fixed or Not Fixed. Each answer keeps who, when and the version
it was given on ("on", the version's id); the latest counts. Not Fixed is asked again on the version after.

Joining (a Review Pack, or another PC's save in a shared folder): versions are matched by their id, never by number.
Two versions uploaded apart are both kept, in the order they were uploaded, so every PC ends with the same numbers.
A version taken back by a revert stays gone; marks made on it by someone who had not seen that move to the version it
went back to."""
import re

import grmodel as g
import grnum


# ------------------------------------------------------------------------------------------------ older files
def upgrade(st):
    """A review file of format 2 or 3 (or one an older program wrote into) as format 4: a version's id is made from who
    uploaded it and when, the same on every PC; a color outside the standard ones was picked by someone."""
    for p in st["people"]:
        p.setdefault("picked", p.get("color") not in g.COLORS)
    for p in st["pics"]:
        seen = {v["id"] for v in p["versions"] if v.get("id")}
        before = ""
        for v in p["versions"]:
            if not v.get("id"):
                base, k = "%s|%s" % (v.get("by"), v.get("at")), 1
                v["id"] = base
                while v["id"] in seen:
                    k += 1
                    v["id"] = "%s|%d" % (base, k)
                seen.add(v["id"])
                v["at"] = g.after(before, at=v.get("at") or "")      # uploaded after the one before it, whatever the clocks said
            before = v["at"]
        for r in p.get("reverts", []):
            if "to_id" not in r:
                r["to_id"] = next((v["id"] for v in p["versions"] if v["n"] == r["to"]), "")
    return st


# ------------------------------------------------------------------------------------------------ people and marks apart
def initials(st):
    """{name: initials}: JD for Jane Doe; two people with the same initials get more letters of the first name."""
    names = sorted({p["name"] for p in st["people"]} |
                   {m["by"] for p in st["pics"] for v in p["versions"] for m in v["marks"]})

    def short(name, k):
        words = re.findall(r"[^\W_]+", name)
        if not words:
            return name[:2]
        if len(words) == 1:
            return words[0][:k + 1].upper() if k == 1 else words[0][:k + 1].capitalize()
        return words[0][0].upper() + words[0][1:k].lower() + words[-1][0].upper()
    out = {n: short(n, 1) for n in names}
    for k in range(2, 12):
        same = [n for n in names if sum(1 for x in names if out[x] == out[n]) > 1]
        if not same:
            break
        for n in same:
            out[n] = short(n, k)
    return out


def label(st, m, tags=None):
    """A mark's name everywhere: AK 1."""
    return "%s %d" % ((tags or initials(st)).get(m["by"], "?"), m["no"])


def tell_apart(st):
    """Two people whose colors nobody picked never share one while a standard color is free. By name, so every PC with
    the same people gives the same colors."""
    used = {p["color"] for p in st["people"] if p.get("picked")}
    for p in sorted((p for p in st["people"] if not p.get("picked")), key=lambda p: p["name"]):
        if p["color"] in used:
            p["color"] = next((c for c in g.COLORS if c not in used), p["color"])
        used.add(p["color"])


# ------------------------------------------------------------------------------------------------ carried threads
def number_of(p, vid):
    """A version's number now, from its id; None when it is gone."""
    return next((v["n"] for v in p["versions"] if v.get("id") == vid), None)


def shown_of(p, vid):
    """The number that version is shown by (4.358.0), or None."""
    n = number_of(p, vid)
    return grnum.no(p, n) if n else None


def last_answer(m):
    return g.last_answer(m)


def _earlier(p):
    cur = g.newest(p)
    return [v for v in g.live_versions(p) if v["n"] < cur["n"]]


def _on_newest(p, m):
    a = last_answer(m)
    return a is not None and a["on"] == g.newest(p)["id"]


def carried(p):
    """Threads of earlier live versions that show on the newest one: each still open, or answered on it."""
    return [m for v in _earlier(p) for m in v["marks"] if not g.is_resolved(m) or _on_newest(p, m)]


def closed_before(p):
    """Threads of earlier live versions that were closed before the newest version."""
    return [m for v in _earlier(p) for m in v["marks"] if g.is_resolved(m) and not _on_newest(p, m)]


def to_check(p):
    """Carried threads nobody has answered on the newest version yet."""
    return [m for m in carried(p) if not _on_newest(p, m)]


def open_in(p):
    """Every open thread of the picture: its newest version's and the carried ones."""
    return g.open_count(g.newest(p)) + sum(1 for m in carried(p) if not g.is_resolved(m))


def home_of(p, mid):
    """The version a mark was drawn on, or None."""
    return next((v for v in p["versions"] if any(m["id"] == mid for m in v["marks"])), None)


def closed_word(p, m):
    """'Resolved on v1' or 'Fixed on v2'."""
    a = last_answer(m)
    if a and a["fixed"] and not (m.get("resolved") and m["resolved"]["at"] > a["at"]):
        n = shown_of(p, a["on"])
        return "Fixed on v%d" % n if n else "Fixed"
    return "Resolved on " + grnum.word(p, home_of(p, m["id"])["n"])


def scaled(p, m):
    """The mark as drawn on the newest version: its geometry scaled when the picture's size changed."""
    a, b = home_of(p, m["id"]), g.newest(p)
    if not (a["w"] and a["h"] and b["w"] and b["h"]) or (a["w"], a["h"]) == (b["w"], b["h"]):
        return dict(m)
    fx, fy = b["w"] / a["w"], b["h"] / a["h"]
    return dict(m, geom=[round(v * (fy if i % 2 else fx)) for i, v in enumerate(m["geom"])])


def may_answer(st, m, me):
    return m["by"] == me or g.is_designer(st, me)


def answer(st, pid, mid, by, fixed):
    """Fixed or Not Fixed, on the newest version, for a thread of an earlier one."""
    p = g.picture(st, pid)
    cur, home = g.newest(p), home_of(p, mid)
    if home is None:
        raise KeyError(mid)
    if home is cur or home.get("deleted"):
        raise ValueError("Only a comment from an earlier version is checked.")
    m = g.mark(st, pid, home["n"], mid)
    if not may_answer(st, m, by):
        raise g.NotAllowed("Only %s or a Designer says whether this is fixed." % m["by"])
    g.need_live(st, pid, cur["n"], by)
    m.setdefault("answers", []).append({"by": by, "at": g.after(g.last_say(m)), "on": cur["id"], "fixed": bool(fixed)})


# ------------------------------------------------------------------------------------------------ what needs to change
def said_why(p, v, me):
    """Has this person said anything on this version: a comment, or a mark's own words? On the newest version their open
    threads from earlier ones count too (4.360.0, GR-Q3)."""
    marks = v["marks"] + ([m for m in carried(p) if not g.is_resolved(m)] if v is g.newest(p) else [])
    return any(m["by"] == me and (m.get("text") or "").strip() or any(c["by"] == me for c in m["comments"]) for m in marks)


def _pin_spot(v):
    """A free place for a Pin at the picture's top left."""
    step = max(1, min(round(max(v["w"], v["h"]) * 0.05), v["w"] // 3, v["h"] // 3))
    taken = [m["geom"] for m in v["marks"] if m["kind"] == "pin"]
    spots = [(x, y) for y in range(step, max(v["h"], step + 1), step) for x in range(step, max(v["w"], step + 1), step)]
    return list(next((s for s in spots if not any(abs(s[0] - t[0]) < step and abs(s[1] - t[1]) < step for t in taken)), spots[0]))


def decide_saying(st, pid, n, by, word, words=""):
    """A decision, and what the person wrote with it as their comment, on a Pin: every comment belongs to a mark."""
    if words.strip():
        g.add_mark(st, pid, n, "pin", _pin_spot(g.version(st, pid, n)), by, words)
    g.decide(st, pid, n, by, word)


# ------------------------------------------------------------------------------------------------ how wide it is printed
def printed(p):
    """How wide the picture is printed (picsize.WIDTHS): full, half or turned."""
    return p.get("printed", {}).get("w", "full")


def set_printed(st, pid, w):
    p = g.picture(st, pid)
    p["printed"] = {"w": w, "at": g.after(p.get("printed", {}).get("at", ""))}


# ------------------------------------------------------------------------------------------------ joining
def _join_comments(dm, sm, own, n):
    for sc in sm["comments"]:
        dc = next((c for c in dm["comments"] if c["id"] == sc["id"]), None)
        if dc is None:
            dm["comments"].append(g.clone(sc))
            n["comments"] += 1
            continue
        if own(sc["by"]):
            dc["text"] = sc["text"]
            if sc.get("edited"):
                dc["edited"] = sc["edited"]
        theirs = set(sc["acks"])
        dc["acks"] = sorted({a for a in set(dc["acks"]) | theirs
                             if (a in theirs if own(a) else a in dc["acks"] or not own(sc["by"]))})
    dm["comments"].sort(key=lambda c: (c["at"], c["id"]))


def _join_answers(dm, sm):
    """Every answer is kept, once. In the same second Not Fixed comes last, so it counts: the thread stays open."""
    have = {(a["by"], a["at"], a["on"], a["fixed"]) for a in dm.get("answers", [])}
    new = [{"by": str(a["by"]), "at": str(a["at"]), "on": str(a["on"]), "fixed": bool(a["fixed"])}
           for a in sm.get("answers", []) if (a["by"], a["at"], a["on"], bool(a["fixed"])) not in have]
    if new:
        dm["answers"] = sorted(dm.get("answers", []) + new, key=lambda a: (a["at"], not a["fixed"], a["by"], a["on"]))
    return len(new)


def _join_mark(dm, sm, own, sender_role, n):
    if own(sm["by"]):
        dm["geom"], dm["text"], dm["style"] = list(sm["geom"]), sm["text"], dict(sm["style"])
    if sm.get("resolved") and not dm.get("resolved"):
        u = dm.get("unresolved")
        if not u or u["at"] < sm["resolved"]["at"]:
            dm["resolved"] = dict(sm["resolved"])
            n["res"] += 1
    elif dm.get("resolved") and not sm.get("resolved") and sender_role == "Designer" and sm.get("unresolved") \
            and sm["unresolved"]["at"] > dm["resolved"]["at"]:
        dm["resolved"] = None
        dm["unresolved"] = dict(sm["unresolved"])
        n["res"] += 1
    n["answers"] += _join_answers(dm, sm)
    _join_comments(dm, sm, own, n)


def _join_marks(dp, dv, sv, own, sender_role, gone, n):
    """sv's marks into the picture: one already there (on any version: a revert moves them) is joined, else it goes on dv."""
    here = {m["id"]: m for v in dp["versions"] for m in v["marks"]}
    for sm in sv["marks"]:
        if sm["id"] in gone["marks"]:
            continue
        if sm["id"] in here:
            _join_mark(here[sm["id"]], sm, own, sender_role, n)
        else:
            m = g.clone(sm)
            g.fit_number(dv, m)
            dv["marks"].append(m)
            n["marks"] += 1
            n["comments"] += len(sm["comments"])
    dv["next"] = max(dv["next"], sv["next"])


def _join_decisions(dv, sv, own):
    have = {(r["by"], r["at"], r["d"]) for r in dv["dlog"]}
    dv["dlog"].extend(g.clone(r) for r in sv["dlog"] if (r["by"], r["at"], r["d"]) not in have)
    dv["dlog"].sort(key=lambda r: (r["at"], r["d"] == g.UNDONE))
    last = {r["by"]: r["d"] for r in dv["dlog"]}         # 4.356.0 (E31): what each person said last, on either side
    for k, d in last.items():
        if k in dv["decisions"] and not own(k):
            continue                                     # theirs to change: it waits for their own pack
        if d == g.UNDONE:
            dv["decisions"].pop(k, None)
        else:
            dv["decisions"][k] = g.renamed(d)
    for k, d in sv["decisions"].items():                 # one with no line in the log (an older file)
        if k not in last and (k not in dv["decisions"] or own(k)):
            dv["decisions"][k] = g.renamed(d)


def _join_version(dv, sv, own, sender_role):
    dv["at"] = max(dv["at"], sv["at"])
    if sv.get("deleted") and not dv.get("deleted"):
        dv["deleted"] = dict(sv["deleted"])
    elif dv.get("deleted") and not sv.get("deleted") and sender_role == "Designer":
        dv.pop("deleted", None)
    if sv.get("replaced") and (not dv.get("replaced") or sv["replaced"]["at"] > dv["replaced"]["at"]):
        for k in ("name", "file", "w", "h", "replaced"):
            dv[k] = g.clone(sv[k])
    _join_decisions(dv, sv, own)


def _reverts(dp, sp):
    """Both sides' reverts as one list, each with the ids it took away. One written by an older program names no ids: it
    took what the other side still has after the version it went back to, uploaded before the revert."""
    out = []
    for p, other in ((dp, sp), (sp, dp)):
        mine = {v["id"] for v in p["versions"]}
        for r in p.get("reverts", []):
            r = g.clone(r)
            at = next((v["at"] for v in other["versions"] if v["id"] == r.get("to_id")), None)
            if "gone" not in r:
                r["gone"] = [v["id"] for v in other["versions"] if at is not None and at < v["at"] <= r["at"]
                             and v["id"] not in mine]
            same = next((x for x in out if (x["by"], x["at"], x["to_id"]) == (r["by"], r["at"], r["to_id"])), None)
            if same:
                same["gone"] = sorted(set(same["gone"]) | set(r["gone"]))
            else:
                out.append(r)
    return sorted(out, key=lambda r: (r["at"], r["by"]))


def _join_picture(dp, sp, own, sender_role, gone, n):
    pr = max((x.get("printed", {}) for x in (dp, sp)), key=lambda x: (x.get("at", ""), x.get("w", "")))
    if pr:
        dp["printed"] = dict(pr)                          # the later pick
    reverts = _reverts(dp, sp)
    taken = {vid: r["to_id"] for r in reverts for vid in r["gone"]}

    def standing(vid):
        """The version a taken-back one went back to, itself followed when it was taken back too."""
        for _ in range(len(taken) + 1):
            if vid not in taken:
                break
            vid = taken[vid]
        return next((v for v in dp["versions"] if v["id"] == vid), dp["versions"][0])
    if reverts:
        dp["reverts"] = reverts
    removed = [v for v in dp["versions"] if v["id"] in taken]
    dp["versions"] = [v for v in dp["versions"] if v["id"] not in taken] or dp["versions"][:1]
    late = []
    for sv in sp["versions"]:
        dv = next((v for v in dp["versions"] if v["id"] == sv["id"]), None)
        if dv is not None:
            _join_version(dv, sv, own, sender_role)
        elif sv["id"] in taken:
            late.append(sv)
            continue
        else:
            dv = dict(g.clone(sv), marks=[], decisions={k: g.renamed(d) for k, d in sv["decisions"].items()})
            dp["versions"].append(dv)
            n["versions"] += 1
        _join_marks(dp, dv, sv, own, sender_role, gone, n)
    first = dp["versions"][0]
    dp["versions"] = [first] + sorted((v for v in dp["versions"] if v is not first), key=lambda v: (v["at"], v["by"], v["id"]))
    for i, v in enumerate(dp["versions"], 1):
        v["n"] = i
    for v in late + removed:
        _join_marks(dp, standing(v["id"]), dict(v, next=0), own, sender_role, gone, n)


def merge(dst, src, sender, me=None):
    """Fold another state into this one. New things are added; what a person made or decided is theirs to change: the
    sender's in a Review Pack; with no sender (a shared folder), everyone's but me's. Thumbs-up are joined; resolves
    come in, and a Designer's later unresolve is honoured; deletes are carried. The same pack twice changes nothing
    the second time. Returns counts."""
    n = {"pics": 0, "versions": 0, "marks": 0, "comments": 0, "res": 0, "answers": 0}
    upgrade(dst); upgrade(src)
    sender_role = g.role_of(src, sender)

    def own(name):
        return name == sender if sender else me is not None and name != me
    for pp in src["people"]:
        dp = g.person(dst, pp["name"])
        if not dp:
            dst["people"].append(g.clone(pp))
        elif pp["picked"] and (own(pp["name"]) or not dp["picked"]):
            dp["color"], dp["picked"] = pp["color"], True
    gone = {k: sorted(set(dst["gone"][k]) | set(src.get("gone", {}).get(k, []))) for k in dst["gone"]}
    dst["gone"] = gone
    for sp in src["pics"]:
        if sp["id"] in gone["pics"]:
            continue
        dp = next((p for p in dst["pics"] if p["id"] == sp["id"]), None)
        if dp is None:
            dst["pics"].append(g.clone(sp))
            n["pics"] += 1
        else:
            _join_picture(dp, sp, own, sender_role, gone, n)
    dst["pics"] = [p for p in dst["pics"] if p["id"] not in gone["pics"]]
    for p in dst["pics"]:
        for v in p["versions"]:
            v["marks"] = sorted((m for m in v["marks"] if m["id"] not in gone["marks"]), key=lambda m: (m["at"], m["no"], m["by"]))
            for m in v["marks"]:
                m["comments"] = [c for c in m["comments"] if c["id"] not in gone["comments"]]
    tell_apart(dst)
    return n


# ------------------------------------------------------------------------------------------------ what came in
def _some(k, one, many=None):
    return ["%d %s" % (k, one if k == 1 else many or one + "s")] if k else []


def _decided(p, v, was, late_from):
    """What changed among a version's decisions: which, whose, and any withdrawn. Late: made after the next version came."""
    said = {r["by"]: r["at"] for r in v["dlog"]}
    fresh = [(k, d) for k, d in v["decisions"].items() if was.get(k) != d]
    where = " on " + grnum.word(p, v["n"]) if len(p["versions"]) > 1 else ""
    out = []
    for late in ("", "late "):
        some = [(k, d) for k, d in fresh if bool(late_from and said.get(k, "") >= late_from) == bool(late)]
        out += [x + where + " (%s)" % "; ".join("%s, %s" % (d, k) for k, d in some) for x in _some(len(some), late + "decision")]
    back = [k for k in was if k not in v["decisions"]]
    return out + [x + " withdrawn" + where + " (%s)" % ", ".join(back) for x in _some(len(back), "decision")]


def news(old, new, src=None):
    """What a join brought in, one line for each picture it changed: 'Flight Path: v2 from Jordan Pike, 1 late decision
    on v1'. src: the state that came in, to say when two people uploaded a version apart."""
    out = []
    was = {p["id"]: p for p in old["pics"]}
    theirs = {p["id"]: {v["id"] for v in p["versions"]} for p in (src or {}).get("pics", [])}
    for p in new["pics"]:
        o = was.pop(p["id"], None)
        if o is None:
            out.append("%s: new, from %s" % (p["name"], p["by"]))
            continue
        said, cur = [], g.newest(p)
        ov = {v["id"]: v for v in o["versions"]}
        om = {m["id"]: m for v in o["versions"] for m in v["marks"]}
        fresh = [v for v in p["versions"] if v["id"] not in ov]
        apart = bool(fresh) and src is not None and any(i not in theirs.get(p["id"], set()) for i in ov)
        for v in fresh:
            said.append("%s %sfrom %s" % (grnum.word(p, v["n"]), "also " if apart else "", v["by"]))
        said += ["%s from %s is now %s" % (grnum.word(o, ov[v["id"]]["n"]), v["by"], grnum.word(p, v["n"])) for v in p["versions"]
                 if v["id"] in ov and grnum.no(o, ov[v["id"]]["n"]) != grnum.no(p, v["n"])]
        if any(i not in {v["id"] for v in p["versions"]} for i in ov):
            said.append("went back to " + grnum.word(p, cur["n"]))
        answers = closed = 0
        for v in p["versions"]:
            where = " on " + grnum.word(p, v["n"]) if v is not cur and v["id"] in ov else ""
            after = next((x["at"] for x in p["versions"] if x["n"] > v["n"]), "") if where else ""   # 4.356.0 (E34): late only when said after it
            marks = [m for m in v["marks"] if m["id"] not in om]
            have = {c["id"] for m in v["marks"] if m["id"] in om for c in om[m["id"]]["comments"]}
            comments = [c for m in v["marks"] if m["id"] in om for c in m["comments"] if c["id"] not in have]
            new_say = [c for c in comments if c.get("on") == cur["id"]]            # a reply given on the newest version
            for things, word in ((marks, "mark"), ([c for c in comments if c.get("on") != cur["id"]], "comment")):
                k = sum(1 for x in things if after and x["at"] >= after)
                said += [x + where for x in _some(len(things) - k, word) + _some(k, "late " + word)]
            said += _decided(p, v, ov.get(v["id"], {}).get("decisions", {}), after)
            said += _some(len(new_say), "reply", "replies")
            for m in v["marks"]:
                if m["id"] in om:
                    more = len(m.get("answers", [])) - len(om[m["id"]].get("answers", []))
                    answers += more > 0
                    closed += more <= 0 and g.is_resolved(m) and not g.is_resolved(om[m["id"]])
        said += _some(answers, "comment checked", "comments checked") + _some(closed, "thread resolved", "threads resolved")
        if said:
            out.append(p["name"] + ": " + ", ".join(said))
    return out + ["%s: deleted" % p["name"] for p in was.values()]
