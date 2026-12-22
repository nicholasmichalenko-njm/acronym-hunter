"""Graphics Review: one effort's review state and every change to it (GR1, open item 162; graphics direction page,
"Graphics Review: the design as tried"). Standard library only, no files: grstore.py keeps the state on disk.

An effort's state is plain JSON. Pictures have versions (v1, v2, ...); only the newest version that is not deleted is
open, and an earlier one is locked. Marks are drawn on a version in picture pixels; each mark has a thread of comments.
Only the person who drew a mark moves, restyles or deletes it; only a comment's poster edits or deletes it; anyone may
give a thumbs-up; only a Designer resolves a thread or (4.285.0) uploads a new version. Decisions are per person: a decision closes the version for the
person who made it, and only them, until they undo it. Deletes leave the id in "gone" so a Review Pack carries them."""
import copy
import datetime
import uuid

FORMAT = 3                                   # formats.py "review file" (an effort's review.json); 3 adds Scribble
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
    p = {"name": name, "role": role, "color": color or COLORS[len(st["people"]) % len(COLORS)]}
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
    add_person(st, name)["color"] = color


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


def is_resolved(m):
    return bool(m.get("resolved"))


def open_count(v):
    return sum(1 for m in v["marks"] if not is_resolved(m))


def strictest(v):
    """The version's result for the Files card: the strictest decision anyone made, or No decision."""
    ds = set((v.get("decisions") or {}).values())
    for d in reversed(DECISIONS):
        if d in ds:
            return d
    return NO_DECISION


def _live(st, pid, n, me):
    if locked(st, pid, n):
        raise Locked("v%d is locked." % n)
    if my_decision(version(st, pid, n), me):
        raise Locked("You have decided on this version. Undo Decision to change it.")


def _own(m, me):
    if m["by"] != me:
        raise NotYours("Only " + m["by"] + " can change this.")


# ------------------------------------------------------------------------------------------------ pictures and versions
def _version(n, name, file, w, h, by, at=None):
    return {"n": n, "name": name, "file": file, "w": int(w), "h": int(h), "by": by, "at": at or now(), "marks": [],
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
    p["versions"].append(_version(n, name, file, w, h, by))
    return n


def may_replace(st, v, name):
    return is_designer(st, name) or v.get("by") == name


def replace_file(st, pid, name, file, w, h, by, keep_marks):
    """Swap the current version's file, keeping its number. Not once anyone has decided on it."""
    v = newest(picture(st, pid))
    if not may_replace(st, v, by):                       # 4.287.0 (call b, review): not another person's version
        raise NotAllowed("Only a Designer or the person who uploaded v%d replaces its file." % v["n"])
    if decided(v):
        raise Locked("Someone has decided on v%d, so its file cannot be replaced." % v["n"])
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
    p["versions"] = [x for x in p["versions"] if x["n"] <= to_n]
    target.pop("deleted", None)
    for m in moved:
        m["no"] = target["next"]
        target["next"] += 1
        target["marks"].append(m)
    p.setdefault("reverts", []).append({"to": to_n, "by": by, "at": now()})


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
    _live(st, pid, n, by)
    v = version(st, pid, n)
    m = {"id": uid(), "no": v["next"], "kind": kind, "geom": _clean_geom(kind, geom), "by": by, "at": at or now(),
         "text": text, "style": dict(style or {}), "resolved": None, "comments": []}
    v["next"] += 1
    if note.strip():
        m["comments"].append(_comment(by, note, at))
    v["marks"].append(m)
    return m["id"]


def move_mark(st, pid, n, mid, dx, dy, by):
    _live(st, pid, n, by)
    m = mark(st, pid, n, mid)
    _own(m, by)
    g = m["geom"]
    if m["kind"] in POINT_KINDS or m["kind"] in LINE_KINDS or m["kind"] in PATH_KINDS:
        m["geom"] = [round(x + (dx if i % 2 == 0 else dy)) for i, x in enumerate(g)]
    else:
        m["geom"] = [round(g[0] + dx), round(g[1] + dy), g[2], g[3]]


def set_geom(st, pid, n, mid, geom, by):
    _live(st, pid, n, by)
    m = mark(st, pid, n, mid)
    _own(m, by)
    m["geom"] = _clean_geom(m["kind"], geom)


def set_text(st, pid, n, mid, text, by):
    _live(st, pid, n, by)
    m = mark(st, pid, n, mid)
    _own(m, by)
    m["text"] = text


def set_style(st, pid, n, mid, style, by):
    _live(st, pid, n, by)
    m = mark(st, pid, n, mid)
    _own(m, by)
    for k, (lo, hi) in STYLE_LIMITS.items():
        if k in style and not lo <= style[k] <= hi:
            raise ValueError("%s must be %d to %d." % (k, lo, hi))
    m["style"].update(style)


def delete_mark(st, pid, n, mid, by):
    _live(st, pid, n, by)
    m = mark(st, pid, n, mid)
    _own(m, by)
    version(st, pid, n)["marks"].remove(m)
    st["gone"]["marks"].append(mid)


# ------------------------------------------------------------------------------------------------ threads
def _comment(by, text, at=None):
    return {"id": uid(), "by": by, "at": at or now(), "text": text.strip(), "acks": []}


def add_comment(st, pid, n, mid, by, text, at=None):
    _live(st, pid, n, by)
    m = mark(st, pid, n, mid)
    if is_resolved(m):
        raise Locked("This thread is resolved.")
    if not text.strip():
        raise ValueError("Write something first.")
    c = _comment(by, text, at)
    m["comments"].append(c)
    return c["id"]


def edit_comment(st, pid, n, mid, cid, by, text):
    _live(st, pid, n, by)
    c = comment(st, pid, n, mid, cid)
    _own(c, by)
    c["text"] = text.strip()
    c["edited"] = now()


def delete_comment(st, pid, n, mid, cid, by):
    _live(st, pid, n, by)
    c = comment(st, pid, n, mid, cid)
    _own(c, by)
    mark(st, pid, n, mid)["comments"].remove(c)
    st["gone"]["comments"].append(cid)


def toggle_ack(st, pid, n, mid, cid, by):
    """A thumbs-up: anyone, the poster included, as a passive 'seen'."""
    _live(st, pid, n, by)
    c = comment(st, pid, n, mid, cid)
    if by in c["acks"]:
        c["acks"].remove(by)
    else:
        c["acks"].append(by)


def resolve(st, pid, n, mid, by):
    if not is_designer(st, by):
        raise NotAllowed("Only a Designer resolves a thread.")
    _live(st, pid, n, by)
    mark(st, pid, n, mid)["resolved"] = {"by": by, "at": now()}


def unresolve(st, pid, n, mid, by):
    if not is_designer(st, by):
        raise NotAllowed("Only a Designer resolves a thread.")
    _live(st, pid, n, by)
    m = mark(st, pid, n, mid)
    m["resolved"] = None
    m["unresolved"] = {"by": by, "at": now()}


# ------------------------------------------------------------------------------------------------ decisions
def decide(st, pid, n, by, word):
    word = renamed(word)
    if word not in DECISIONS:
        raise ValueError(word)
    _live(st, pid, n, by)
    v = version(st, pid, n)
    v["decisions"][by] = word
    v["dlog"].append({"by": by, "d": word, "at": now()})


def undo_decision(st, pid, n, by):
    v = version(st, pid, n)
    if locked(st, pid, n) or by not in v["decisions"]:
        return False
    del v["decisions"][by]
    v["dlog"].append({"by": by, "d": UNDONE, "at": now()})
    return True


def decision_rows(st, pid, n):
    """The Decision List: one row per person, their current decision and when, deciders first (newest first)."""
    v = version(st, pid, n)
    names = [p["name"] for p in st["people"]]
    for k in list(v["decisions"]) + [r["by"] for r in v["dlog"]]:
        if k not in names:
            names.append(k)
    rows = []
    for k in names:
        d = v["decisions"].get(k)
        at = None
        if d:
            hits = [r["at"] for r in v["dlog"] if r["by"] == k and r["d"] == d]
            at = hits[-1] if hits else None
        rows.append({"by": k, "d": d or NO_DECISION, "at": at})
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


def _merge_comments(dm, sm, sender, n):
    for sc in sm["comments"]:
        dc = next((c for c in dm["comments"] if c["id"] == sc["id"]), None)
        if dc is None:
            dm["comments"].append(clone(sc))
            n["comments"] += 1
        else:
            if sc["by"] == sender:
                dc["text"], dc["edited"] = sc["text"], sc.get("edited")
            dc["acks"] = sorted(set(dc["acks"]) | set(sc["acks"])) if sc["by"] != sender else dc["acks"]
            if sender in sc["acks"] and sender not in dc["acks"]:
                dc["acks"].append(sender)
            if sender in dc["acks"] and sender not in sc["acks"]:
                dc["acks"].remove(sender)
    dm["comments"].sort(key=lambda c: c["at"])


def _merge_mark(dm, sm, sender, sender_role, n):
    if sm["by"] == sender:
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
    _merge_comments(dm, sm, sender, n)


def _merge_version(dv, sv, sender, sender_role, gone, n):
    dv["next"] = max(dv["next"], sv["next"])
    if sv.get("deleted") and not dv.get("deleted"):
        dv["deleted"] = dict(sv["deleted"])
    elif dv.get("deleted") and not sv.get("deleted") and sender_role == "Designer":
        dv.pop("deleted", None)
    if sv.get("replaced") and (not dv.get("replaced") or sv["replaced"]["at"] > dv["replaced"]["at"]):
        for k in ("name", "file", "w", "h", "replaced"):
            dv[k] = clone(sv[k])
    for k, d in sv["decisions"].items():
        if k not in dv["decisions"] or k == sender:
            dv["decisions"][k] = renamed(d)
    if sender in dv["decisions"] and sender not in sv["decisions"] and \
            any(r["by"] == sender and r["d"] == UNDONE for r in sv["dlog"]):
        del dv["decisions"][sender]
    have = {(r["by"], r["at"], r["d"]) for r in dv["dlog"]}
    dv["dlog"].extend(clone(r) for r in sv["dlog"] if (r["by"], r["at"], r["d"]) not in have)
    dv["dlog"].sort(key=lambda r: r["at"])
    for sm in sv["marks"]:
        if sm["id"] in gone["marks"]:
            continue
        dm = next((m for m in dv["marks"] if m["id"] == sm["id"]), None)
        if dm is None:
            dv["marks"].append(clone(sm))
            n["marks"] += 1
            n["comments"] += len(sm["comments"])
        else:
            _merge_mark(dm, sm, sender, sender_role, n)
    dv["marks"] = [m for m in dv["marks"] if m["id"] not in gone["marks"]]
    for m in dv["marks"]:
        m["comments"] = [c for c in m["comments"] if c["id"] not in gone["comments"]]


def merge(dst, src, sender):
    """Fold a Review Pack's state into this effort's. New things are added; the sender's own edits and decisions win;
    thumbs-up are joined; resolves come in, and a Designer's later unresolve is honoured; deletes are carried.
    Opening the same pack twice changes nothing the second time. Returns counts for the message."""
    n = {"pics": 0, "versions": 0, "marks": 0, "comments": 0, "res": 0}
    sender_role = role_of(src, sender)
    for pp in src["people"]:
        if not person(dst, pp["name"]):
            dst["people"].append(clone(pp))
        elif pp["name"] == sender:
            person(dst, sender)["color"] = pp["color"]
    gone = {k: sorted(set(dst["gone"][k]) | set(src.get("gone", {}).get(k, []))) for k in dst["gone"]}
    dst["gone"] = gone
    for sp in src["pics"]:
        if sp["id"] in gone["pics"]:
            continue
        dp = next((p for p in dst["pics"] if p["id"] == sp["id"]), None)
        if dp is None:
            dst["pics"].append(clone(sp))
            n["pics"] += 1
            continue
        for rv in sp.get("reverts", []):
            if rv not in dp.get("reverts", []):
                dp.setdefault("reverts", []).append(clone(rv))
                dp["versions"] = [v for v in dp["versions"] if v["n"] <= rv["to"] or
                                  any(s["n"] == v["n"] and s["at"] == v["at"] for s in sp["versions"])]
        for sv in sp["versions"]:
            dv = next((v for v in dp["versions"] if v["n"] == sv["n"]), None)
            if dv is None:
                dp["versions"].append(clone(sv))
                dp["versions"].sort(key=lambda v: v["n"])
                n["versions"] += 1
            else:
                _merge_version(dv, sv, sender, sender_role, gone, n)
    dst["pics"] = [p for p in dst["pics"] if p["id"] not in gone["pics"]]
    for p in dst["pics"]:
        for v in p["versions"]:
            v["marks"] = [m for m in v["marks"] if m["id"] not in gone["marks"]]
    return n
