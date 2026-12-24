"""Effort Standards (4.32.0, Standards step 3; Nicholas's decisions ST3 and ST4 of 2026-11-14): an effort's own set
of standards. The set is taken from the Global Standards on this PC the first time the effort opens after this
release (or when it is made) and is independent from then on: a change made on a standards page while the effort is
open changes the effort's set and nothing else. The Global Standards are changed with no effort open.

How: the set is a folder in the effort's working folder holding the same files, under the same names, as the config
folder holds for the parts in OWN. While an effort is open in this program, every module that keeps one of those files
asks base(config_dir) where it is and gets the effort's folder. Nothing is copied back and forth, so a second window
with another effort open, or a crash, cannot mix two sets. Code that means the Global Standards themselves (the
workbook, Update Global Standards) reads inside `with as_global():`.

    OWN                      the parts an effort owns (the others are this PC's lists and what it has learned)
    base(config_dir)         where the OWN files are now: the open effort's set, or the Global set in view
    shared(config_dir)       the same for rules and field recipes, which every Global set shares
    enter(config_dir, root)  the effort opens: its set is made when it has none, and is the one in use
    leave()                  the effort closes: the config folder is the one in use again
    info(root)               {"from_version", "taken", "files"}: what the set was when it was taken
    changed(config_dir, root)   the effort's own changes since then, one row a change
    offer(config_dir, root)     what the Global Standards on this PC would change in the set, one row a change
    take(config_dir, root, files=None)   take those changes (every one when None) into the effort's set
    give(config_dir, root, files=None)   the effort's own changes become changes waiting in the Global Standards

4.332.0 (TS-1, claude/stationkeeper-template-sets-direction.md): there are several Global sets (globalsets). The first
is the config folder itself, so an older app reads it as it always did; another is <config>/template_sets/<id>/ with the
SET parts under the same names. An effort's set.json names the set it started from ("starts").

    as_set(sid)              inside it, on this thread, base() is that Global set
    as_effort(root)          the same for an effort's own set, open or not (4.334.0)
    own(ws)                  the same when there is an effort with a set, else as it is (4.344.0)
    dir_of(config_dir, sid)  a Global set's folder

Standard library only. Rules only (No AI); nothing leaves the PC."""
import contextlib, datetime, json, os, shutil, threading

import globalstd as GS
from saydate import moment as say_moment

FOLDER = "effort_standards"
FILE = "set.json"
FORMAT = 2                                      # formats.py "effort standards"; 2: 4.332.0, the set it starts from
# what a document is produced to. Left with the PC: the acronym list, dictionaries, fixes, people and the other lists.
OWN = ("standards", "library", "rules", "named", "sections", "outline", "recipes")
SET = ("standards", "library", "named", "sections", "outline")     # 4.332.0: what each Global set holds of its own
SETS, FIRST = "template_sets", "efforts"
_ACTIVE = {}                                    # {"config": abspath, "dir": the open effort's set}
_local = threading.local()


def set_dir(root):
    return os.path.join(root, FOLDER)


def dir_of(config_dir, sid=""):
    """A Global set's folder: the config folder for the first, a folder of its own for another. A folder that is already
    that set's is itself (4.335.0: a standard names its set's folder, templatesets.config_of)."""
    if sid in ("", None, FIRST) or os.path.normpath(config_dir).endswith(os.path.join(SETS, sid)):
        return config_dir
    return os.path.join(config_dir, SETS, sid)


_VIEW = {"glob": False, "set": ""}                         # 4.34.0 (ST9): the Global Standards page and the editors it opens


def view_global(on, sid=None):
    """The window is (or is no longer) in a Global set: every thread reads that set while it is. sid: which one; None
    keeps the one in view (the first when none was). Returns whether it was in one."""
    was = _VIEW["glob"]
    _VIEW["set"] = "" if not on else (_VIEW["set"] if sid is None else ("" if sid == FIRST else sid))
    _VIEW["glob"] = bool(on)
    return was


def viewing_global():
    return _VIEW["glob"]


def _global_here():
    """The Global set in use on this thread ("" the first), or None when it is an effort's own."""
    if getattr(_local, "dir", ""):
        return None
    if getattr(_local, "glob", 0):
        return getattr(_local, "set", "")
    return _VIEW["set"] if _VIEW["glob"] or not _ACTIVE else None


def in_global():
    """True while a Global set is what this thread reads: no effort open, or a Global set in view."""
    return _global_here() is not None


def set_here():
    """The id of the Global set in view ("" for the first one, and while an effort's own set is in use)."""
    return _global_here() or ""


def _effort_here(config_dir):
    """The effort's folder in use here, "" when it is a Global set."""
    if getattr(_local, "dir", ""):
        return _local.dir
    return _ACTIVE["dir"] if _global_here() is None and os.path.abspath(config_dir) == _ACTIVE["config"] else ""


def base(config_dir):
    """Where the OWN files are now."""
    return _effort_here(config_dir) or dir_of(config_dir, set_here())


def shared(config_dir):
    """Where the rules and the field recipes are now: kept once for every Global set, and with each effort."""
    return _effort_here(config_dir) or config_dir


@contextlib.contextmanager
def as_set(sid=""):
    """Inside it, on this thread, base() is that Global set ("" the first)."""
    was = getattr(_local, "glob", 0), getattr(_local, "set", ""), getattr(_local, "dir", "")
    _local.glob, _local.set, _local.dir = was[0] + 1, "" if sid in (None, FIRST) else sid, ""
    try:
        yield
    finally:
        _local.glob, _local.set, _local.dir = was


@contextlib.contextmanager
def as_effort(root):
    """Inside it, on this thread, base() is that effort's own set, open or not (4.334.0)."""
    was = getattr(_local, "dir", "")
    _local.dir = set_dir(root)
    try:
        yield
    finally:
        _local.dir = was


def own(ws):
    """Inside it, on this thread, base() is the effort's own set, whatever the window has in view; nothing changes for no
    effort or one without a set (4.344.0)."""
    return as_effort(ws.root) if ws is not None and has(ws.root) else contextlib.nullcontext()


def as_global():
    """Inside it, on this thread, base() is the config folder: the first Global set on this PC."""
    return as_set("")


def active():
    """The open effort's set folder ("" when no effort is open)."""
    return _ACTIVE.get("dir", "")


def _members(where):
    """{file under the folder, with forward slashes: path} of the OWN parts kept in a config-shaped folder."""
    import teamdata as TD
    out = {}
    specs = GS._specs()
    for k in OWN:
        if k in specs:
            for m, p in TD._members(where, k, specs[k]).items():
                if m.startswith("config/"):
                    out[m[7:]] = p
    return out


def _set_members(config_dir, sid=""):
    """{file: path} of a whole Global set: its own parts, and the rules and recipes every set shares."""
    out = _members(config_dir)
    if dir_of(config_dir, sid) != config_dir:
        out = {m: p for m, p in out.items() if not in_set(m)}
        out.update({m: p for m, p in _members(dir_of(config_dir, sid)).items() if in_set(m)})
    return out


def in_set(rel):
    """True for a file each Global set holds of its own."""
    specs = GS._specs()
    return any(rel in specs[k][2] or any(rel.startswith(f + "/") for f in specs[k][3]) for k in SET)


def starts(config_dir, root):
    """The id of the Global set an effort starts from ("" the first; the first too when that set is gone)."""
    sid = (info(root).get("starts") or {}).get("id") or ""
    return sid if sid and sid != FIRST and os.path.isdir(dir_of(config_dir, sid)) else ""


def _glob_path(config_dir, sid, rel):
    return os.path.join(dir_of(config_dir, sid) if in_set(rel) else config_dir, rel.replace("/", os.sep))


def _part_of(rel):
    specs = GS._specs()
    for k in OWN:
        _n, _v, files, folders, _d = specs[k]
        if rel in files or any(rel.startswith(f + "/") for f in folders):
            return specs[k][0]
    return ""


def _shas(where):
    return {m: GS._sha_file(p) for m, p in _members(where).items()}


def _copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst + ".tmp")
    os.replace(dst + ".tmp", dst)


def info(root):
    """What the set was when it was taken ({} when the effort has no set)."""
    try:
        with open(os.path.join(set_dir(root), FILE), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) and isinstance(d.get("files"), dict) else {}
    except (OSError, ValueError):
        return {}


def _save_info(root, d):
    p = os.path.join(set_dir(root), FILE)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1)
    os.replace(p + ".tmp", p)


def has(root):
    return bool(info(root))


def start(config_dir, root, when=None, sid="", name=""):
    """Give the effort its set: the OWN files as a Global set (the first unless named) holds them now. An effort that
    has one keeps it."""
    if has(root):
        return info(root)
    for m, p in _set_members(config_dir, sid).items():
        _copy(p, os.path.join(set_dir(root), m.replace("/", os.sep)))
    d = {"format": FORMAT, "from_version": GS.state(config_dir)["version"],
         "taken": (when or datetime.datetime.now()).strftime("%Y-%m-%d %H:%M"), "files": _shas(set_dir(root))}
    if name:                                                    # picked when the effort was made; else globalsets.adopt says
        d["starts"] = {"id": sid or FIRST, "name": name}
    _save_info(root, d)
    return d


def enter(config_dir, root, when=None):
    """The effort opens. Returns its info; {} (and nothing is in use but the config folder) when the set cannot be kept."""
    leave()
    try:
        d = start(config_dir, root, when)
    except OSError:
        return {}
    _ACTIVE.update(config=os.path.abspath(config_dir), dir=set_dir(root))
    return d


def leave():
    _ACTIVE.clear()


def _rows(old_of, new_of, names):
    """One row a change between two {file: path} maps (only the files in names)."""
    import globalfolder as GF
    rows = []
    for m in sorted(names):
        a, b = old_of.get(m), new_of.get(m)
        part = _part_of(m)
        vals = GF._values(a, b) if a and b and m.endswith(".json") else None
        if vals:
            rows += [{"part": part, "file": m, "what": w, "old": GF._say(o), "new": GF._say(n)} for w, o, n in vals]
        else:
            rows.append({"part": part, "file": m, "what": os.path.basename(m),
                         "old": "" if a else "(not there)", "new": "changed" if a and b else ("added" if b else "removed")})
    return rows


def changed(config_dir, root):
    """The files the effort itself changed since its set was taken (their names)."""
    was, now = info(root).get("files") or {}, _shas(set_dir(root))
    return sorted(m for m in set(was) | set(now) if was.get(m) != now.get(m))


def _seen(d):
    """The Global files as the effort last took or was shown them: what an offer compares with."""
    return d.get("seen") or d.get("files") or {}


def _now_seen(d, rel, sha):
    for k in ("files", "seen"):
        if k == "files" or d.get("seen"):
            if sha is None:
                d.setdefault(k, {}).pop(rel, None)
            else:
                d.setdefault(k, {})[rel] = sha


def offer(config_dir, root):
    """What the Global Standards on this PC would change in the effort's set: {"version", "rows", "files",
    "also_here": the files the effort changed too}. rows is empty when the Global Standards are as the set took them."""
    was = _seen(info(root))
    glob = _set_members(config_dir, starts(config_dir, root))
    gsha = {m: GS._sha_file(p) for m, p in glob.items()}
    mine = _members(set_dir(root))
    files = sorted(m for m in set(was) | set(gsha) if was.get(m) != gsha.get(m)
                   and gsha.get(m) != (GS._sha_file(mine[m]) if m in mine else None))
    return {"version": GS.state(config_dir)["version"], "files": files, "rows": _rows(mine, glob, files),
            "also_here": [m for m in files if m in changed(config_dir, root)]}


def take(config_dir, root, files=None, when=None):
    """Take the Global Standards' changes into the effort's set: every offered file, or the ones named. A file the
    effort changed too is replaced (the offer names it first). Returns how many files changed."""
    of = offer(config_dir, root)
    glob = _set_members(config_dir, starts(config_dir, root))
    d = info(root)
    n = 0
    for m in of["files"]:
        if files is not None and m not in files:
            continue
        dst = os.path.join(set_dir(root), m.replace("/", os.sep))
        if m in glob:
            _copy(glob[m], dst)
            _now_seen(d, m, GS._sha_file(dst))
        else:
            try:
                os.remove(dst)
            except OSError:
                pass
            _now_seen(d, m, None)
        n += 1
    if n:
        if files is None or not offer_left(config_dir, root, d):
            d["from_version"] = of["version"]
        d["taken"] = (when or datetime.datetime.now()).strftime("%Y-%m-%d %H:%M")
        _save_info(root, d)
    return n


def give(config_dir, root, files=None):
    """The effort's own changes (every one, or the files named) become changes waiting in the Global Standards on this
    PC: the one way a change made in an effort reaches the others, and it is asked for by name. Returns how many."""
    d, sid = info(root), starts(config_dir, root)
    mine = _members(set_dir(root))
    n = 0
    for m in changed(config_dir, root):
        if files is not None and m not in files:
            continue
        dst = _glob_path(config_dir, sid, m)
        if m in mine:
            _copy(mine[m], dst)
            _now_seen(d, m, GS._sha_file(dst))
        else:
            try:
                os.remove(dst)
            except OSError:
                pass
            _now_seen(d, m, None)
        n += 1
    if n:
        _save_info(root, d)
        try:
            for one in {"", sid}:
                with as_set(one):
                    __import__("teamlib").mark_dirty(config_dir)  # the workbook follows
        except Exception:                                         # noqa: BLE001  the workbook is a copy
            pass
    return n


def offer_left(config_dir, root, d):
    """True when, with this info, the Global Standards would still change something."""
    was = _seen(d)
    gsha = {m: GS._sha_file(p) for m, p in _set_members(config_dir, starts(config_dir, root)).items()}
    return any(was.get(m) != gsha.get(m) for m in set(was) | set(gsha))


def line(config_dir, root):
    """The effort's set in one sentence."""
    d = info(root)
    if not d:
        return "This effort has no set of its own yet."
    n = d.get("from_version") or 0
    src = f"Global Standards version {n}" if n else "the Global Standards on this PC"
    if (d.get("starts") or {}).get("name"):
        src = f"{d['starts']['name']} in " + src
    k = len(changed(config_dir, root))
    return (f"This effort's standards are its own set, taken from {src} on {say_moment(d.get('taken', ''))}."
            + (f" The effort has changed {k} file{'s' if k != 1 else ''} since." if k else ""))
