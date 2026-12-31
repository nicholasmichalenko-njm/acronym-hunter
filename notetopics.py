"""The topics a note can have, each with a name and a color (4.330.0, NT-1; his words 2026-12-23: "categorizing notes is a good
idea so they can be viewed by custom topics, color coded"). The Global set starts every effort (note_topics.json in the
config folder, shared with the Global Standards); an effort adds its own ("note_topics" in its record). A note keeps the
topic's id, so a new name or color reaches it everywhere. A topic removed is kept, marked "gone": no longer offered,
still on the notes that have it. The effort also keeps the names its notes use ("note_topic_names"), for a PC without
the Global list.
Rules only (No AI); no Qt; nothing leaves the PC."""
import contextlib
import json
import os
import re
import time
import uuid

HERE = ""                                         # the config folder, set when the window opens, for a caller that has none
FILE, FORMAT = "note_topics.json", 1              # formats.py "note topics"
OWN, NAMES = "note_topics", "note_topic_names"
LONGEST = 40                                      # letters in a topic's name
START = (("customer", "Customer", "#0369A1"), ("technical", "Technical", "#0D9488"), ("management", "Management", "#7C3AED"),
         ("price", "Price", "#B45309"), ("submission", "Submission", "#16A34A"), ("risk", "Risk", "#DC2626"))
COLORS = ("#0369A1", "#0D9488", "#16A34A", "#B45309", "#EA580C", "#DC2626", "#DB2777", "#7C3AED", "#4F46E5", "#64748B")


def _clean(s, n=LONGEST):
    return " ".join(str(s or "").split())[:n]


def _rows(xs):
    out = []
    for t in xs if isinstance(xs, list) else []:
        if isinstance(t, dict) and t.get("id") and _clean(t.get("name")):
            out.append(dict({"id": str(t["id"]), "name": _clean(t["name"]), "color": str(t.get("color") or COLORS[-1])}, **({"gone": True} if t.get("gone") else {})))
    return out


def _read(config_dir):
    """The rows in the file; None when it is there and can't be read; the six when there is no file yet."""
    config_dir = config_dir or HERE
    if not config_dir:
        return _six()
    try:
        with open(os.path.join(config_dir, FILE), encoding="utf-8") as f:
            d = json.load(f)
        return _rows(d["topics"]) if isinstance(d, dict) and isinstance(d.get("topics"), list) else None
    except FileNotFoundError:
        return _six()
    except (OSError, ValueError):
        return None


def _six():
    return [{"id": i, "name": n, "color": c} for i, n, c in START]


def _load(config_dir):
    rows = _read(config_dir)
    return _six() if rows is None else rows


def writable(config_dir):
    """False while the Global topics can't be read: a change then would write over the ones in the file."""
    return _read(config_dir) is not None


def _save(config_dir, rows):
    os.makedirs(config_dir, exist_ok=True)
    p = os.path.join(config_dir, FILE)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"format": FORMAT, "topics": rows}, f, indent=1)
    os.replace(p + ".tmp", p)


@contextlib.contextmanager
def _one(config_dir):
    """4.378.0 (D42 v): one change of the Global topics at a time, so of two windows of the app neither undoes the other's.
    A window that stopped halfway holds the next one for two seconds, no longer."""
    p, mine = os.path.join(config_dir, FILE + ".lock"), False
    os.makedirs(config_dir, exist_ok=True)
    until = time.monotonic() + 2
    while not mine and time.monotonic() < until:
        try:
            os.close(os.open(p, os.O_CREAT | os.O_EXCL)); mine = True
        except FileExistsError:
            time.sleep(0.02)
        except OSError:                                    # a folder that takes no new file: the save says so itself
            break
    try:
        yield
    finally:
        try:
            os.remove(p)
        except OSError:
            pass


def cut(name):
    """What is said when a name is longer than a topic's can be, else "" (4.378.0, D42 w)."""
    whole = " ".join(str(name or "").split())
    return "" if len(whole) <= LONGEST else f"A topic's name has {LONGEST} letters at most, so it reads: {_clean(name)}"


def shared(config_dir):
    """The Global topics on offer, in order."""
    return [t for t in _load(config_dir) if not t.get("gone")]


def own(rec):
    return [t for t in _rows(rec.data.get(OWN)) if not t.get("gone")]


def offered(rec, config_dir):
    """What a note can be given here: the Global set, then the effort's own."""
    return shared(config_dir) + (own(rec) if rec is not None else [])


def book(rec, config_dir):
    """{id: topic}: every topic a note of this effort may have, the removed ones too, as they are named now."""
    out = {t["id"]: t for t in _load(config_dir)}
    out.update({t["id"]: t for t in _rows(rec.data.get(OWN))})
    for i, t in (rec.data.get(NAMES) or {}).items():
        if isinstance(t, dict) and _clean(t.get("name")):
            out.setdefault(i, {"id": i, "name": t["name"], "color": t.get("color") or COLORS[-1], "gone": True})
    return out


def find(rec, config_dir, name):
    want = _clean(name).casefold()
    return next((t for t in offered(rec, config_dir) if t["name"].casefold() == want), None)


def of(rec, config_dir, n, look=None):
    """A note's topics, in its order."""
    look = look if look is not None else book(rec, config_dir)
    return [look[i] for i in n.get("topics") or [] if i in look]


def color_of(rec, config_dir, n, look=None):
    ts = of(rec, config_dir, n, look)
    return ts[0]["color"] if ts else ""


def remember(rec, ids, look):
    """The names and colors of the topics its notes use are kept with the effort. The caller saves."""
    rec.data.setdefault(NAMES, {}).update({i: {"name": look[i]["name"], "color": look[i]["color"]} for i in ids if i in look})


def named(rec, words, config_dir=None):
    """The ids of topics written as words with commas between (the workbook); a name nobody has becomes the effort's own.
    The caller saves."""
    out = []
    for w in dict.fromkeys(_clean(x) for x in re.split(r"[,;\n]", str(words or ""))):
        if w:
            t = find(rec, config_dir, w)
            out.append(t["id"] if t else add_own(rec, w, config_dir=config_dir))
    return [i for i in out if i]


# ------------------------------------------------------------------ changing a set (rows -> rows, or None when it cannot be)
def _add(rows, name, color):
    name = _clean(name)
    if not name or rows is None:
        return None, None
    same = [x for x in rows if x["name"].casefold() == name.casefold()]
    t = next((x for x in same if not x.get("gone")), same[0] if same else None)     # a live one counts before one taken away
    if t is not None and not t.get("gone"):
        return None, None
    if t is None:
        t = {"id": uuid.uuid4().hex[:8]}
        rows.append(t)
    t.pop("gone", None)
    t.update(name=name, color=color or t.get("color") or COLORS[len(rows) % len(COLORS)])
    return rows, t["id"]


def _change(rows, tid, name=None, color=None):
    t = next((x for x in rows or [] if x["id"] == tid), None)
    if t is None or name is not None and (not _clean(name) or any(x is not t and not x.get("gone") and x["name"].casefold() == _clean(name).casefold()
                                                                   for x in rows)):
        return None
    if name is not None:
        t["name"] = _clean(name)
    if color:
        t["color"] = color
    return rows


def _gone(rows, tid):
    t = next((x for x in rows or [] if x["id"] == tid), None)
    if t is None:
        return None
    t["gone"] = True
    return rows


def add_shared(config_dir, name, color=""):
    with _one(config_dir):
        rows, tid = _add(_read(config_dir), name, color)
        if rows:
            _save(config_dir, rows)
    return tid


def change_shared(config_dir, tid, name=None, color=None):
    with _one(config_dir):
        rows = _change(_read(config_dir), tid, name, color)
        if rows:
            _save(config_dir, rows)
    return bool(rows)


def remove_shared(config_dir, tid):
    with _one(config_dir):
        rows = _gone(_read(config_dir), tid)
        if rows:
            _save(config_dir, rows)
    return bool(rows)


def _keep(rec, rows):
    if rows:
        rec.data[OWN] = rows
        rec.save()
    return bool(rows)


def add_own(rec, name, color="", config_dir=None):
    """An effort's own topic; None when the Global set or the effort has one of that name."""
    if any(t["name"].casefold() == _clean(name).casefold() for t in shared(config_dir)):
        return None
    rows, tid = _add(_rows(rec.data.get(OWN)), name, color)
    return tid if _keep(rec, rows) else None


def change_own(rec, tid, name=None, color=None, config_dir=None):
    if name is not None and any(t["name"].casefold() == _clean(name).casefold() for t in shared(config_dir)):
        return False
    return _keep(rec, _change(_rows(rec.data.get(OWN)), tid, name, color))


def remove_own(rec, tid):
    return _keep(rec, _gone(_rows(rec.data.get(OWN)), tid))
