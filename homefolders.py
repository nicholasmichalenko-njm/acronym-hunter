"""The folder a person sees (4.184.0, step ER4 of the effort workbook design; Nicholas's card answer of 2026-12-11
11:50 MT: "Launcher, standards, efforts only"). In the Stationkeeper folder a person sees the launcher, About
Stationkeeper, a Global Standards folder and an Efforts folder. The program's parts and this PC's settings carry
Windows' Hidden mark, set again at each start as hidefolders does for an effort's app data folder.

An install made before this is moved over once, at a start of the window (never while the program is built or tested):
- Stationkeeper Data\\Team library becomes <program folder>\\Global Standards, unless Settings points the Global
  Standards at another folder (a shared SharePoint folder keeps working as it does: the program is never put there).
- Stationkeeper Data\\Efforts becomes <program folder>\\Efforts, with every effort in it. The efforts this PC knows are
  pointed at the new place (the registry, then effortrelink.relink, as when a person finds a moved effort). An effort
  saved in a folder the person picked is not touched (UX decision 184).
Each move is one rename of the folder. When Windows refuses it (a file in it is open), nothing has moved, the old place
stays in use and the move is tried at the next start. Nothing is deleted.

Where the two folders are is written in the data folder (home.json). The zip's folder carries the version, so a newer
download is a new program folder: when its window first starts, the two folders follow it the same way (one rename
each), so the old program folder holds only the program and can be deleted. A build's own output folder is never used
for them. With the data folder moved by Settings (data_location.txt) nothing is
moved and that folder is not hidden: the person chose its place.

read(data_dir) -> {"efforts", "standards"}; efforts(data_dir); standards(data_dir)
setup(base_dir, data_dir, why, settings, config_dir, mover=None) -> {"moved", "said", "efforts", "standards"}
hide(base_dir, data_dir, why, setter=None) -> [paths hidden]
Standard library and the app's own modules. Rules only (No AI); nothing leaves the PC."""
import json, os

import diag

FILE = "home.json"
FORMAT = 1
STANDARDS = "Global Standards"
EFFORTS = "Efforts"
OLD_LIBRARY = "Team library"
SHOWN = ("About Stationkeeper", STANDARDS, EFFORTS)
# what the program folder may hold besides the launcher and the three folders in view: all the program's own
# Folders only. A file is never marked: Windows refuses to write over a hidden file, and the app writes these.
PROGRAM_PARTS = ("_internal", "_local_sandbox", "logs", "_update")
DATA_PARTS = ("config", "training_data", "feedback", "From the old program folder", "Programs", "Quick work",
              "Production Copies", "backups")
_cache = {}


def _norm(p):
    return os.path.normcase(os.path.abspath(p))


def read(data_dir):
    """What home.json says: {"efforts": path or "", "standards": path or ""}."""
    p = os.path.join(data_dir, FILE)
    try:
        key = (p, os.path.getmtime(p), os.path.getsize(p))
    except OSError:
        return {"efforts": "", "standards": ""}
    if _cache.get("key") != key:
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            d = {}
        d = d if isinstance(d, dict) else {}
        _cache.update(key=key, data={k: str(d.get(k) or "") for k in ("efforts", "standards")})
    return dict(_cache["data"])


def _write(data_dir, home):
    p = os.path.join(data_dir, FILE)
    body = {"format": FORMAT, "efforts": home.get("efforts") or "", "standards": home.get("standards") or "",
            "about": "Where this PC's Efforts and Global Standards folders are. Stationkeeper writes this file."}
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(body, f, indent=1)
    os.replace(p + ".tmp", p)
    _cache.clear()


def efforts(data_dir):
    """Where a new effort's folder starts: the Efforts folder beside the launcher once there is one, else the data
    folder's own."""
    p = read(data_dir)["efforts"]
    return p if p and os.path.isdir(p) else os.path.join(data_dir, EFFORTS)


def standards(data_dir):
    """The Global Standards folder when Settings names no other: beside the launcher once there is one, else the data
    folder's Team library."""
    p = read(data_dir)["standards"]
    return p if p and os.path.isdir(p) else os.path.join(data_dir, OLD_LIBRARY)


def _empty(d):
    try:
        return not os.listdir(d)
    except OSError:
        return False


def _take(old, new, mover):
    """Move a folder to its new place by one rename. Returns 'moved', 'made' (there was nothing to move), 'there' (the
    new place is already in use and the old one is gone or empty) or '' (nothing done: the old place stays in use)."""
    have_old = os.path.isdir(old) and not _empty(old) and _norm(old) != _norm(new)
    if os.path.isdir(new) and not _empty(new):
        return "" if have_old else "there"
    try:
        if have_old:
            if os.path.isdir(new):
                os.rmdir(new)                         # an empty folder left by an earlier try
            mover(old, new)
            return "moved"
        os.makedirs(new, exist_ok=True)
        if os.path.isdir(old) and _empty(old) and _norm(old) != _norm(new):
            os.rmdir(old)                             # nothing in it: only the new place is left
        return "made"
    except OSError:
        diag.swallowed()
        return ""


def _swap(value, old, new):
    """A saved value with every path under old pointed under new (text, lists and dictionaries, keys too)."""
    if isinstance(value, str):
        if value and os.path.isabs(value):
            a = _norm(value)
            o = _norm(old)
            if a == o or a.startswith(o + os.sep):
                return os.path.join(new, os.path.relpath(os.path.abspath(value), os.path.abspath(old))) if a != o else new
        return value
    if isinstance(value, list):
        return [_swap(v, old, new) for v in value]
    if isinstance(value, dict):
        return {_swap(k, old, new) if isinstance(k, str) else k: _swap(v, old, new) for k, v in value.items()}
    return value


def _bases(config_dir, old_file, new_file):
    """The copy a workbook's next merge compares with is kept under the workbook's path: it follows the workbook."""
    import bookmerge as BM
    try:
        a, b = BM.base_path(config_dir, old_file), BM.base_path(config_dir, new_file)
        if os.path.isfile(a) and not os.path.isfile(b):
            os.replace(a, b)
    except OSError:
        diag.swallowed()


def _efforts_moved(config_dir, old, new):
    """The efforts this PC knows that were under old: pointed at new. Returns how many."""
    import effort as E
    import effortrelink as ER
    import teamlib as T
    reg = E.Registry(os.path.join(config_dir, "efforts.json"))
    n = 0
    for name in reg.names():
        info = reg.get(name) or {}
        was = info.get("path") or ""
        now = _swap(dict(info), old, new)
        if now == info:
            continue
        info.clear(); info.update(now)
        n += 1
        if not was or not now.get("path"):
            continue
        for book in T.effort_book_names(was, name):   # the effort's standards workbook, under each name it has had
            _bases(config_dir, os.path.join(os.path.dirname(was), book), os.path.join(os.path.dirname(now["path"]), book))
        try:
            ER.relink(now["path"], was)
        except Exception:  # noqa: BLE001  the effort still opens; a path it saved is found when it is next used
            diag.swallowed()
    if n:
        reg.save()
    return n


def _follow(settings, old, new, save_settings):
    """The app's settings: a path saved under the old folder points under the new one."""
    if settings is None or save_settings is None:
        return
    now = _swap(settings, old, new)
    if now != settings:
        settings.clear(); settings.update(now)
        save_settings(settings)


def build_output(base_dir):
    """True when the program folder is a build's own output (dist\\<program> beside build.ps1): the next build clears
    it, so nothing of a person's is ever put there."""
    up = os.path.dirname(os.path.abspath(base_dir))
    return os.path.basename(up).lower() == "dist" and os.path.isfile(os.path.join(os.path.dirname(up), "build.ps1"))


def _from(home, key, default, new):
    """Where a folder is now: the recorded place when it is there (another program folder's, after a newer download),
    else the data folder's own. '' when it is already beside this launcher."""
    cur = home[key] if home[key] and os.path.isdir(home[key]) else ""
    if cur and _norm(cur) == _norm(new):
        return ""
    return cur or default


def setup(base_dir, data_dir, why, settings, config_dir, mover=None, save_settings=None):
    """At each start of the installed window: the Global Standards and Efforts folders beside this launcher. The first
    time, an older install's folders are moved over; after a newer download unzipped beside the old one, they follow
    the launcher that is started, so the old program folder holds only the program and can be deleted. settings: the
    app's settings (read for team_library; its saved paths follow a moved folder and are saved with save_settings).
    Returns {"moved": [names], "said": [lines for the person], "efforts", "standards"}."""
    out = {"moved": [], "said": [], "efforts": "", "standards": ""}
    if why not in ("beside", "program folder") or build_output(base_dir):
        return out
    mover = mover or os.replace
    home = read(data_dir)
    was = dict(home)
    # the Global Standards folder
    new = os.path.join(base_dir, STANDARDS)
    old = _from(home, "standards", os.path.join(data_dir, OLD_LIBRARY), new)
    named = (settings or {}).get("team_library") or ""
    mine = (os.path.join(data_dir, OLD_LIBRARY), home["standards"], new)       # Settings naming one of these is the default
    elsewhere = bool(named) and not any(m and _norm(named) == _norm(m) for m in mine)
    if old and not elsewhere:
        got = _take(old, new, mover)
        if got:
            home["standards"] = new
            if got == "moved":
                import teamlib as T
                for book in (T.BOOK, T.OLD_BOOK):
                    _bases(config_dir, os.path.join(old, book), os.path.join(new, book))
                _follow(settings, old, new, save_settings)
                out["moved"].append(STANDARDS)
                out["said"].append(f"The Global Standards folder is now beside Stationkeeper: {new}")
                diag.activity("home_standards_moved")
    # the Efforts folder
    new = os.path.join(base_dir, EFFORTS)
    old = _from(home, "efforts", os.path.join(data_dir, EFFORTS), new)
    if old:
        got = "there" if _norm(old) == _norm(new) and os.path.isdir(new) else _take(old, new, mover)
        if got:
            home["efforts"] = new
            if got == "moved":
                n = 0
                try:
                    n = _efforts_moved(config_dir, old, new)
                except Exception:  # noqa: BLE001  an effort not pointed over is found from its folder when it is opened
                    diag.swallowed()
                _follow(settings, old, new, save_settings)
                out["moved"].append(EFFORTS)
                out["said"].append(f"The Efforts folder is now beside Stationkeeper: {new}"
                                   + (f" ({n} effort{'s' if n != 1 else ''} moved with it)" if n else ""))
                diag.activity("home_efforts_moved", n=n)
    if home != was:
        try:
            _write(data_dir, home)
        except OSError:
            diag.swallowed()
    out["efforts"] = home["efforts"] if home["efforts"] and os.path.isdir(home["efforts"]) else ""
    out["standards"] = home["standards"] if home["standards"] and os.path.isdir(home["standards"]) else ""
    return out


def hide(base_dir, data_dir, why, setter=None):
    """The program's parts and this PC's settings, out of sight: [folders hidden]. The launcher, About Stationkeeper,
    Global Standards and Efforts are never marked; nor is a file, or anything a person put in the folder themselves."""
    import hidefolders as HF
    if build_output(base_dir):
        return []
    want = [os.path.join(base_dir, n) for n in PROGRAM_PARTS]
    if why == "beside":
        want.append(data_dir)
    elif why == "program folder":
        want += [os.path.join(base_dir, n) for n in DATA_PARTS]
    return [p for p in want if os.path.isdir(p) and HF.hide(p, setter)]
