"""Graphics Review: one effort's review state and every change to it (GR1, open item 162; graphics direction page,
"Graphics Review: the design as tried"). Standard library only, no files: grstore.py keeps the state on disk, grjoin.py
joins two states and checks an earlier version's threads on the newest one (4.323.0).

An effort's state is plain JSON. Pictures have versions (v1, v2, ...); only the newest version that is not deleted is
open, and an earlier one is locked. Marks are drawn on a version in picture pixels; each mark has a thread of comments.
Only the person who drew a mark moves, restyles or deletes it; only a comment's poster edits or deletes it; anyone may
give a thumbs-up; only a Designer resolves a thread or (4.285.0) uploads a new version. Decisions are per person: a
decision closes the version for the person who made it, and only them, until they undo it. Deletes leave the id in "gone"
so a Review Pack carries them."""
import copy
import datetime
import uuid

import grnum

FORMAT = 4                                   # formats.py "review file" (an effort's review.json); 4: grjoin.py
APP = "Graphics Review"
KINDS = ("box", "circle", "arrow", "highlight", "text", "pin", "strike", "replace", "scribble")
KIND_NAMES = {"box": "Box", "circle": "Circle", "arrow": "Arrow", "highlight": "Highlight", "text": "Text",
              "pin": "Pin", "strike": "Strike out", "replace": "Replace text", "scribble": "Scribble"}
POINT_KINDS = ("pin",)                       # geometry [x, y]; arrow and strike are [x1, y1, x2, y2]; the rest [x, y, w, h]
LINE_KINDS = ("arrow", "strike")
PATH_KINDS = ("scribble",)                   # geometry is its points: [x1, y1, x2, y2, ...], 2 or more
SCRIBBLE_MAX = 4000                          # points in one Scribble
APPROVED_AS_IS = "Approved As-Is"
WITH_CHANGES = "Approved with Changes"
NOT_APPROVED = "Not Approved, Changes Required"
NO_DECISION = "No decision"
DECISIONS = [APPROVED_AS_IS, WITH_CHANGES, NOT_APPROVED]
_OLD = {"approved as is": APPROVED_AS_IS, "approved with changes": WITH_CHANGES, "not approved": NOT_APPROVED,
        "changes required": NOT_APPROVED, "not approved, changes required": NOT_APPROVED,
        "approved as-is": APPROVED_AS_IS}
BASE_ROLES = ("Author", "Designer")
COLORS = ("#e8590c", "#7048e8", "#1971c2", "#2b8a3e", "#c2255c", "#0c8599", "#e67700", "#495057")
FONTS = ("Segoe UI", "Arial", "Georgia", "Consolas")
STYLE_LIMITS = {"size": (8, 200)}
UNDONE = "Undone"


class NotYours(Exception):
    """Only the person who made it may change it."""


class NotAllowed(Exception):
    """The person's role does not allow this."""


class Locked(Exception):
    """An earlier version, a deleted one, or one this person has decided on."""


def now():
    return datetime.datetime.now().replace(microsecond=0).isoformat()


def after(*ats, at=None):
    """A time (now, or at) later than every one given, so what happened next always sorts next: two changes in one
    second, or a PC whose clock is behind."""
    at, last = now() if at is None else at, max((a for a in ats if a), default="")
    if at > last:
        return at
    try:
        return (datetime.datetime.fromisoformat(last) + datetime.timedelta(seconds=1)).isoformat()
    except ValueError:
        return last + "+"


def uid():
    return uuid.uuid4().hex[:12]


def renamed(word):
    """A decision in today's words; older files said Not approved, Changes required, Approved as is."""
    return _OLD.get((word or "").strip().lower(), word)


def clone(x):
    return copy.deepcopy(x)


# ------------------------------------------------------------------------------------------------ state and people
def new_state(eid, name):
    return {"format": FORMAT, "app": APP, "effort": {"id": eid, "name": name}, "people": [], "pics": [],
            "gone": {"pics": [], "marks": [], "comments": []}}


def person(st, name):
    for p in st["people"]:
        if p["name"] == name:
            return p
    return None


def add_person(st, name, role="Author", color=None):
    name = (name or "").strip()
    if not name:
        raise ValueError("A name is needed.")
    p = person(st, name)
    if p:
        return p
    used = {x["color"] for x in st["people"]}
    free = next((c for c in COLORS if c not in used), COLORS[len(st["people"]) % len(COLORS)])
    p = {"name": name, "role": role, "color": color or free, "picked": bool(color)}   # picked: someone chose it (4.323.0)
    st["people"].append(p)
    return p


def role_of(st, name):
    p = person(st, name)
    return p["role"] if p else "Author"


def is_designer(st, name):
    return role_of(st, name) == "Designer"


def color_of(st, name):
    p = person(st, name)
    return p["color"] if p else COLORS[sum(map(ord, name or "")) % len(COLORS)]


def set_color(st, name, color):
    add_person(st, name).update(color=color, picked=True)


def set_role(st, name, role, roles):
    if role not in roles:
        raise ValueError(role + " is not a role.")
    add_person(st, name)["role"] = role


def add_role(roles, role):
    role = (role or "").strip()
    if not role:
        raise ValueError("A role needs a name.")
    if role.lower() in (r.lower() for r in roles):
        return list(roles)
    return list(roles) + [role]


def remove_role(roles, role, states):
    """Remove a role made here; its holders in every effort become Authors. Author and Designer stay."""
    if role in BASE_ROLES:
        raise ValueError(role + " cannot be removed.")
    for st in states:
        for p in st["people"]:
            if p["role"] == role:
                p["role"] = "Author"
    return [r for r in roles if r != role]


# ------------------------------------------------------------------------------------------------ reading
def picture(st, pid):
    for p in st["pics"]:
        if p["id"] == pid:
            return p
    raise KeyError(pid)


def live_pictures(st):
    return list(st["pics"])


def live_versions(p):
    return [v for v in p["versions"] if not v.get("deleted")]


def newest(p):
    vs = live_versions(p)
    return vs[-1] if vs else p["versions"][-1]


def earlier(p, v):
    """The live version just before v, or None."""
    vs = [x for x in live_versions(p) if x["n"] < v["n"]]
    return vs[-1] if vs else None


def version(st, pid, n):
    for v in picture(st, pid)["versions"]:
        if v["n"] == n:
            return v
    raise KeyError((pid, n))


def mark(st, pid, n, mid):
    for m in version(st, pid, n)["marks"]:
        if m["id"] == mid:
            return m
    raise KeyError(mid)


def comment(st, pid, n, mid, cid):
    for c in mark(st, pid, n, mid)["comments"]:
        if c["id"] == cid:
            return c
    raise KeyError(cid)


def locked(st, pid, n):
    """An earlier or deleted version: read only for everyone."""
    v = version(st, pid, n)
    return bool(v.get("deleted")) or v is not newest(picture(st, pid))


def decided(v):
    return bool(v.get("decisions"))


def my_decision(v, me):
    return (v.get("decisions") or {}).get(me)


def live(st, pid, n, me):
    """May this person mark up, comment and decide on this version?"""
    return not locked(st, pid, n) and not my_decision(version(st, pid, n), me)


def last_answer(m):
    """The answer that counts for a thread checked on a later version (grjoin.answer): the latest."""
    return max(m.get("answers") or [], key=lambda a: (a["at"], not a["fixed"], a["by"]), default=None)


def last_say(m):
    """When a thread was last resolved, unresolved or answered."""
    return max([(m.get(k) or {}).get("at", "") for k in ("resolved", "unresolved")] +
               [a["at"] for a in m.get("answers") or []])


def is_resolved(m):
    """Closed: resolved by a Designer, or answered Fixed on a later version; whichever was said last."""
    a = last_answer(m)
    if a is None or a["at"] < last_say(m):
        return bool(m.get("resolved"))
    return a["fixed"]


def open_count(v):
    return sum(1 for m in v["marks"] if not is_resolved(m))


def strictest(v):
    """The version's result for the Files card: the strictest decision anyone made, or No decision."""
    ds = set((v.get("decisions") or {}).values())
    for d in reversed(DECISIONS):
        if d in ds:
            return d
    return NO_DECISION


def need_live(st, pid, n, me):
    if locked(st, pid, n):
        raise Locked("%s is locked." % grnum.word(picture(st, pid), n))
    if my_decision(version(st, pid, n), me):
        raise Locked("You have decided on this version. Undo Decision to change it.")


def may_reply(st, m, on_newest=False):
    """May a reply be posted in this thread? On the newest version, also by someone who has decided on it (4.356.0, GR-Q1,
    his card 2026-12-27: "Yes, replies only": the decision stands). on_newest: an earlier version's thread shown on it."""
    p = next((p for p in st["pics"] if any(m is x for v in p["versions"] for x in v["marks"])), None)
    if p is None or is_resolved(m):
        return False
    home = next(v for v in p["versions"] if any(m is x for x in v["marks"]))
    return not home.get("deleted") and (home is newest(p) or on_newest)


def _talk(st, pid, n, me, reply=False):
    """May this person add to a thread of version n? As on any live version; and an earlier version's threads take
    replies on the newest one (4.323.0). Returns the newest version's id then, else None."""
    p = picture(st, pid)
    v, cur = version(st, pid, n), newest(p)
    need = (lambda k: None if reply and not locked(st, pid, k) else need_live(st, pid, k, me))
    if v is cur or v.get("deleted"):
        need(n)
        return None
    need(cur["n"])
    return cur["id"]


def _said_here(c, on):
    if on and c.get("on") != on:
        raise Locked("This was written on an earlier version, which is locked.")


def _own(m, me):
    if m["by"] != me:
        raise NotYours("Only " + m["by"] + " can change this.")


# ------------------------------------------------------------------------------------------------ pictures and versions
def _version(n, name, file, w, h, by, at=None):
    return {"id": uid(), "n": n, "name": name, "file": file, "w": int(w), "h": int(h), "by": by, "at": at or now(), "marks": [],
            "next": 1, "decisions": {}, "dlog": []}


def add_picture(st, name, file, w, h, by):
    pid = uid()
    st["pics"].append({"id": pid, "name": name, "by": by, "at": now(), "versions": [_version(1, name, file, w, h, by)]})
    return pid


def add_version(st, pid, name, file, w, h, by):
    if not is_designer(st, by):                          # 4.285.0 (call b): a new version is the designer's to upload
        raise NotAllowed("Only a Designer uploads a new version.")
    p = picture(st, pid)
    n = max(v["n"] for v in p["versions"]) + 1
    v = _version(n, name, file, w, h, by, after(*(x["at"] for x in p["versions"])))
    v["next"] = max(x["next"] for x in p["versions"])     # 4.323.0: a mark's number is used once in a picture
    p["versions"].append(v)
    return n


def may_replace(st, v, name):
    return is_designer(st, name) or v.get("by") == name


def replace_file(st, pid, name, file, w, h, by, keep_marks):
    """Swap the current version's file, keeping its number. Not once anyone has decided on it."""
    v = newest(picture(st, pid))
    if not may_replace(st, v, by):                       # 4.287.0 (call b, review): not another person's version
        raise NotAllowed("Only a Designer or the person who uploaded %s replaces its file." % grnum.word(picture(st, pid), v["n"]))
    if decided(v):
        raise Locked("Someone has decided on %s, so its file cannot be replaced." % grnum.word(picture(st, pid), v["n"]))
    v.update(name=name, file=file, w=int(w), h=int(h), replaced={"by": by, "at": now()})
    if not keep_marks:
        st["gone"]["marks"].extend(m["id"] for m in v["marks"])
        v["marks"] = []
        v["next"] = 1
    return v["n"]


def revert(st, pid, to_n, by, keep_marks):
    """Go back to an earlier version: every version after it is deleted for good. Marks on the current version move
    onto it (renumbered after its own) or are deleted."""
    if not is_designer(st, by):                          # 4.287.0 (call b, review): versions are the designer's
        raise NotAllowed("Only a Designer reverts to an earlier version.")
    p = picture(st, pid)
    target = version(st, pid, to_n)
    cur = newest(p)
    if cur is target:
        return
    moved = [m for m in cur["marks"]] if keep_marks else []
    for v in [x for x in p["versions"] if x["n"] > to_n]:
        st["gone"]["marks"].extend(m["id"] for m in v["marks"] if m not in moved)
    gone = [x["id"] for x in p["versions"] if x["n"] > to_n]
    last = max(x["next"] for x in p["versions"])
    p["versions"] = [x for x in p["versions"] if x["n"] <= to_n]
    target.pop("deleted", None)
    for m in moved:
        fit_number(target, m)
        target["marks"].append(m)
    target["next"] = max(last, target["next"])
    p.setdefault("reverts", []).append({"to": to_n, "to_id": target["id"], "gone": gone, "by": by, "at": now()})


def fit_number(v, m):
    """A mark joining version v keeps its number, unless the same person already has that number there."""
    if any(x["by"] == m["by"] and x["no"] == m["no"] for x in v["marks"]):
        m["no"] = max([v["next"]] + [x["no"] + 1 for x in v["marks"]])
    v["next"] = max(v["next"], m["no"] + 1)


def delete_version(st, pid, n, by):
    """Only a Designer, and never the current version. The number stays; the list shows 'vN Deleted'."""
    if not is_designer(st, by):
        raise NotAllowed("Only a Designer can delete a version.")
    v = version(st, pid, n)
    if v is newest(picture(st, pid)):
        raise NotAllowed("The current version cannot be deleted.")
    v["deleted"] = {"by": by, "at": now()}


def restore_version(st, pid, n, by):
    if not is_designer(st, by):
        raise NotAllowed("Only a Designer can restore a version.")
    version(st, pid, n).pop("deleted", None)


def may_delete_picture(st, pid, by):
    return picture(st, pid)["by"] == by or is_designer(st, by)


def delete_picture(st, pid, by):
    if not may_delete_picture(st, pid, by):
        raise NotAllowed("Only the person who added it or a Designer can delete it.")
    p = picture(st, pid)
    st["pics"].remove(p)
    st["gone"]["pics"].append(pid)


def files_used(st):
    return {v["file"] for p in st["pics"] for v in p["versions"]}


# ------------------------------------------------------------------------------------------------ marks
def _clean_geom(kind, geom):
    if kind in PATH_KINDS:
        if len(geom) < 4 or len(geom) % 2 or len(geom) > SCRIBBLE_MAX * 2:
            raise ValueError("A %s needs 2 to %d points." % (kind, SCRIBBLE_MAX))
        return [round(float(x)) for x in geom]
    want = 2 if kind in POINT_KINDS else 4
    if len(geom) != want:
        raise ValueError("A %s needs %d numbers." % (kind, want))
    return [round(float(x)) for x in geom]


def add_mark(st, pid, n, kind, geom, by, note="", text="", style=None, at=None):
    if kind not in KINDS:
        raise ValueError(kind)
    need_live(st, pid, n, by)
    v = version(st, pid, n)
    m = {"id": uid(), "no": v["next"], "kind": kind, "geom": _clean_geom(kind, geom), "by": by, "at": at or now(),
         "text": text, "style": dict(style or {}), "resolved": None, "comments": []}
    v["next"] += 1
    if note.strip():
        m["comments"].append(_comment(by, note, at))
    v["marks"].append(m)
    return m["id"]


def move_mark(st, pid, n, mid, dx, dy, by):
    need_live(st, pid, n, by)
    m = mark(st, pid, n, mid)
    _own(m, by)
    g = m["geom"]
    if m["kind"] in POINT_KINDS or m["kind"] in LINE_KINDS or m["kind"] in PATH_KINDS:
        m["geom"] = [round(x + (dx if i % 2 == 0 else dy)) for i, x in enumerate(g)]
    else:
        m["geom"] = [round(g[0] + dx), round(g[1] + dy), g[2], g[3]]


def set_geom(st, pid, n, mid, geom, by):
    need_live(st, pid, n, by)
    m = mark(st, pid, n, mid)
    _own(m, by)
    m["geom"] = _clean_geom(m["kind"], geom)


def set_text(st, pid, n, mid, text, by):
    need_live(st, pid, n, by)
    m = mark(st, pid, n, mid)
    _own(m, by)
    m["text"] = text


def set_style(st, pid, n, mid, style, by):
    need_live(st, pid, n, by)
    m = mark(st, pid, n, mid)
    _own(m, by)
    for k, (lo, hi) in STYLE_LIMITS.items():
        if k in style and not lo <= style[k] <= hi:
            raise ValueError("%s must be %d to %d." % (k, lo, hi))
    m["style"].update(style)


def delete_mark(st, pid, n, mid, by):
    need_live(st, pid, n, by)
    m = mark(st, pid, n, mid)
    _own(m, by)
    version(st, pid, n)["marks"].remove(m)
    st["gone"]["marks"].append(mid)


# ------------------------------------------------------------------------------------------------ threads
def _comment(by, text, at=None):
    return {"id": uid(), "by": by, "at": at or now(), "text": text.strip(), "acks": []}


def add_comment(st, pid, n, mid, by, text, at=None):
    on = _talk(st, pid, n, by, reply=True)
    m = mark(st, pid, n, mid)
    if is_resolved(m):
        raise Locked("This thread is resolved.")
    if not text.strip():
        raise ValueError("Write something first.")
    c = _comment(by, text, at)
    if on:
        c["on"] = on                                     # a reply given on a later version
    m["comments"].append(c)
    return c["id"]


def edit_comment(st, pid, n, mid, cid, by, text):
    on = _talk(st, pid, n, by)
    c = comment(st, pid, n, mid, cid)
    _own(c, by)
    _said_here(c, on)
    c["text"] = text.strip()
    c["edited"] = now()


def delete_comment(st, pid, n, mid, cid, by):
    on = _talk(st, pid, n, by)
    c = comment(st, pid, n, mid, cid)
    _own(c, by)
    _said_here(c, on)
    mark(st, pid, n, mid)["comments"].remove(c)
    st["gone"]["comments"].append(cid)


def toggle_ack(st, pid, n, mid, cid, by):
    """A thumbs-up: anyone, the poster included, as a passive 'seen'."""
    _talk(st, pid, n, by)
    c = comment(st, pid, n, mid, cid)
    if by in c["acks"]:
        c["acks"].remove(by)
    else:
        c["acks"].append(by)


def resolve(st, pid, n, mid, by):
    if not is_designer(st, by):
        raise NotAllowed("Only a Designer resolves a thread.")
    need_live(st, pid, n, by)
    m = mark(st, pid, n, mid)
    m["resolved"] = {"by": by, "at": after(last_say(m))}


def unresolve(st, pid, n, mid, by):
    if not is_designer(st, by):
        raise NotAllowed("Only a Designer resolves a thread.")
    need_live(st, pid, n, by)
    m = mark(st, pid, n, mid)
    at = after(last_say(m))
    m["resolved"] = None
    m["unresolved"] = {"by": by, "at": at}


# ------------------------------------------------------------------------------------------------ decisions
def _next_say(v, by):
    return after(*(r["at"] for r in v["dlog"] if r["by"] == by))


def decide(st, pid, n, by, word):
    word = renamed(word)
    if word not in DECISIONS:
        raise ValueError(word)
    need_live(st, pid, n, by)
    v = version(st, pid, n)
    v["decisions"][by] = word
    v["dlog"].append({"by": by, "d": word, "at": _next_say(v, by)})


def undo_decision(st, pid, n, by):
    v = version(st, pid, n)
    if locked(st, pid, n) or by not in v["decisions"]:
        return False
    del v["decisions"][by]
    v["dlog"].append({"by": by, "d": UNDONE, "at": _next_say(v, by)})
    return True


def decision_rows(st, pid, n):
    """The Decision List: one row per person, their current decision and when, deciders first (newest first). was: for
    someone with no decision here, (version, decision) of the last earlier version they decided on (4.323.0): shown,
    never counted for this one."""
    p, v = picture(st, pid), version(st, pid, n)
    before = {k: (x["n"], d) for x in live_versions(p) if x["n"] < n for k, d in x["decisions"].items()}
    names = [p["name"] for p in st["people"]]
    for k in list(v["decisions"]) + [r["by"] for r in v["dlog"]] + list(before):
        if k not in names:
            names.append(k)
    rows = []
    for k in names:
        d = v["decisions"].get(k)
        at = None
        if d:
            hits = [r["at"] for r in v["dlog"] if r["by"] == k and r["d"] == d]
            at = hits[-1] if hits else None
        rows.append({"by": k, "d": d or NO_DECISION, "at": at, "was": None if d else before.get(k),
                     "was_on": grnum.word(p, before[k][0]) if k in before and not d else ""})       # 4.358.0
    decided_rows = sorted([r for r in rows if r["d"] != NO_DECISION], key=lambda r: r["at"] or "", reverse=True)
    rest = sorted([r for r in rows if r["d"] == NO_DECISION], key=lambda r: r["by"].lower())
    return decided_rows + rest


# ------------------------------------------------------------------------------------------------ sort and filter
SORTS = (("new", "Newest first"), ("old", "Oldest first"), ("act", "Latest reply"), ("num", "Mark number"),
         ("status", "Open first"), ("person", "Person, A to Z"))
FILTERS = (("all", "All"), ("open", "Open"), ("resolved", "Resolved"))


def last_activity(m):
    return max([m["at"]] + [c["at"] for c in m["comments"]])


def filter_marks(marks, which):
    if which == "open":
        return [m for m in marks if not is_resolved(m)]
    if which == "resolved":
        return [m for m in marks if is_resolved(m)]
    return list(marks)


def sort_marks(marks, how="new", people=()):
    newest_first = sorted(marks, key=lambda m: m["at"], reverse=True)
    if how == "old":
        out = sorted(marks, key=lambda m: m["at"])
    elif how == "act":
        out = sorted(marks, key=last_activity, reverse=True)
    elif how == "num":
        out = sorted(marks, key=lambda m: m["no"])
    elif how == "status":
        out = [m for m in newest_first if not is_resolved(m)] + [m for m in newest_first if is_resolved(m)]
    elif how == "person":
        out = sorted(newest_first, key=lambda m: m["by"].lower())
    else:
        out = newest_first
    if people:
        def has(m):
            return m["by"] in people or any(c["by"] in people for c in m["comments"])
        out = [m for m in out if has(m)] + [m for m in out if not has(m)]
    return out


def sort_label(how, people=()):
    base = dict(SORTS).get(how, SORTS[0][1])
    if not people:
        return base
    who = people[0] if len(people) == 1 else "%d people" % len(people)
    return "%s first, %s" % (who, base.lower())


# ------------------------------------------------------------------------------------------------ Review Packs
def pack_state(st):
    """What a Review Pack carries of an effort: the whole state (pictures travel beside it, by fingerprint)."""
    return clone(st)
