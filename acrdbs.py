"""The acronym databases this PC reads (4.252.0, AM2; claude/stationkeeper-acronyms-direction.md, C7, C8, C11).

His words, 2026-12-16 18:07 MT: "I want to be able to add the database, add multiple, remove one or all. And even if they
are loaded, toggle ones on or off for processed docs to run against"; 18:08: "Adding Acronym database files should be in
the Settings since they are global. I need to be able to add multiple global ones and have it clear about which ones the
process is running against."

Acronym Database is the app's own file (app_gui.DB_FILE), the one Add to database writes to. Any number of other
database files (CSV or Excel, the database's columns, or a two-column list) are added in Settings and read where they are,
never written. Each is ticked on or off; the scan (app_gui.load_database) reads only the ticked ones. Kept in
acronym_databases.json in the Stationkeeper Data folder (this PC), formats.py "acronym databases".

entries() -> [(key, words, on)]   MINE first
add(paths), remove(key), remove_all(), set_on(key, on)
in_use() -> (ticked, all); summary() -> "N of M in use"
stamp() -> changes when a ticked database or a tick changes
raw_rows() -> the rows of every ticked database, as the database file's own rows (dicts)
Rules only (No AI); nothing leaves the PC."""
import json, os

import diag

FORMAT = 1
MINE = "mine"
MINE_WORDS = "Acronym Database"
PATH = None                                   # tests point it elsewhere; else beside the database file


def _path():
    if PATH:
        return PATH
    import app_gui as A
    return os.path.join(A.DATA_DIR, "acronym_databases.json")


def _load():
    try:
        with open(_path(), encoding="utf-8") as fh:
            d = json.load(fh)
        if not isinstance(d, dict):
            raise ValueError("not a dict")
    except FileNotFoundError:
        return {"format": FORMAT, "mine": True, "more": []}
    except (OSError, ValueError):
        diag.swallowed()
        return {"format": FORMAT, "mine": True, "more": []}
    more = [m for m in d.get("more") or [] if isinstance(m, dict) and m.get("path")]
    return {"format": FORMAT, "mine": d.get("mine", True) is not False, "more": more}


def _save(d):
    d = dict(d, format=FORMAT)
    p = _path()
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, indent=1)
    os.replace(tmp, p)
    return d


def _same(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def label_of(path):
    name = os.path.splitext(os.path.basename(path))[0]
    return name if os.path.exists(path) else f"{name} (file not found)"


def entries():
    d = _load()
    return [(MINE, MINE_WORDS, d["mine"])] + [(m["path"], label_of(m["path"]), m.get("on", True) is not False)
                                              for m in d["more"]]


def add(paths):
    d = _load()
    for p in paths or []:
        if p and not any(_same(p, m["path"]) for m in d["more"]):
            d["more"].append({"path": os.path.abspath(p), "on": True})
    return _save(d)


def remove(key):
    d = _load()
    d["more"] = [m for m in d["more"] if not _same(m["path"], key)]
    return _save(d)


def remove_all():
    d = _load()
    d["more"] = []
    return _save(d)


def set_on(key, on):
    d = _load()
    if key == MINE:
        d["mine"] = bool(on)
    for m in d["more"]:
        if _same(m["path"], key):
            m["on"] = bool(on)
    return _save(d)


def in_use():
    e = entries()
    return sum(1 for x in e if x[2]), len(e)


def summary():
    n, m = in_use()
    return f"{n} of {m} in use"


def stamp():
    """What the scan's database depends on: the ticks and each ticked file's time (a cache is read again when it changes)."""
    import app_gui as A

    def mt(p):
        try:
            return os.path.getmtime(p)
        except OSError:
            return 0
    d = _load()
    return (A.DB_FILE, mt(A.DB_FILE), d["mine"], mt(_path()),
            tuple((m["path"], m.get("on", True), mt(m["path"])) for m in d["more"]))


def _rows_of(path):
    """An added database's rows as the database file's own rows (Term, Category, Definition, Action and the extras)."""
    import master_db as MD
    out = []
    for term, cat, defn, action, extras in MD.read_master_file(path):
        if (action or "").capitalize() == "Exclude" or (cat or "").lower() in {"exclude", "ignore", "noise"}:
            continue                       # only read: its Exclude rows are never carried to the Exclusion Lists
        out.append(dict(extras or {}, Term=term, Category=cat, Definition=defn, Action=action))
    return out


def raw_rows():
    """Every ticked database's rows, the Acronym Database first. A file that is gone, open or unreadable is passed over."""
    import app_gui as A
    d = _load()
    out = []
    if d["mine"] and os.path.exists(A.DB_FILE):
        out += A.read_csv_rows(A.DB_FILE)
    for m in d["more"]:
        if m.get("on", True) is False or not os.path.exists(m["path"]):
            continue
        try:
            out += _rows_of(m["path"])
        except Exception:  # noqa: BLE001  open in Excel or not a list: the scan carries on with the others
            diag.swallowed()
    return out
