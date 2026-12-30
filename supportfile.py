"""Help without sending data (2.81.0): the support file, the safe start and what's new.

Support file: one zip for whoever maintains Stationkeeper, made by the person and sent by the person. It holds versions
(the app, Python, Qt, Windows), the content-free logs (events and activity: fixed messages, code locations, counts),
the counts from Verify program files, the effort health problems by kind, and which settings are switched on. It holds
no document text, terms, names, file names or folder paths: every value is checked before it goes in, and anything that
looks like a path, an e-mail address or a name is left out.

Safe start: each start is counted until the window has been up for a few seconds; after two starts in a row that did
not get that far, the next one opens without the last effort, and says why.

What's new: after an update, one card lists what changed in this version.
Standard library only; nothing leaves the PC except the zip the person saves.
"""
import datetime, json, os, platform, re, sys, zipfile

START_FILE = "start_state.json"
SAFE_AFTER = 2
_PATHLIKE = re.compile(r"([A-Za-z]:[\\/])|(\\\\)|(/[^ ]+/)|(@[A-Za-z0-9.-]+\.)")
_SETTINGS_KEEP = {"work_mode", "advanced", "usage_logging", "ocr_sandbox_required", "theme", "text_size"}

from whatsnew import WHATS_NEW  # noqa: E402,F401  the list lives in its own file (4.30.1)


def vt(v):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except ValueError:
        return (0,)


# ---------------------------------------------------------------- safe start
def _start_path(folder):
    return os.path.join(folder, START_FILE)


SOON = 600                 # seconds: a run that reopened the last effort and ended badly sooner than this makes the next start safe
REASON = ""                # why the last begin() said safe: "twice" (two starts never finished) or "soon"
BEGAN = None               # 4.354.1: when this program's own start was counted


def _read(folder):
    try:
        with open(_start_path(folder), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(folder, d):
    try:
        os.makedirs(folder, exist_ok=True)
        with open(_start_path(folder), "w", encoding="utf-8") as f:
            json.dump(d, f)
    except OSError:
        pass


def begin(folder, after_update=False):
    """Count this start. Returns True when this start should be safe: the last two never finished starting, or
    (4.59.3; Nicholas 2026-11-23, the crash loop) the last run reopened the last effort and then ended without being
    closed, less than ten minutes after it began. A start that reopens the same effort would do the same work again.
    after_update: an update or a roll back started it (4.375.0, E37), so the run before it was closed for that."""
    global REASON, BEGAN
    import time
    d = _read(folder)
    pending = int(d.get("pending", 0) or 0)
    try:
        lived = float(d.get("alive") or d.get("began") or 0) - float(d.get("began") or 0)
    except (TypeError, ValueError):
        lived = 0.0
    soon = bool(d.get("began")) and bool(d.get("opened")) and not d.get("clean") and lived < SOON and not after_update
    safe = pending >= SAFE_AFTER or soon
    REASON = ("twice" if pending >= SAFE_AFTER else "soon") if safe else ""
    BEGAN = time.time()
    _write(folder, {"pending": pending + 1, "at": datetime.datetime.now().isoformat(timespec="seconds"), "began": BEGAN,
                    "opened": False, "clean": False})
    return safe


def _mark(folder, **kw):
    """Only on this program's own start: another may have begun while this one was ending (4.354.1; 4.375.0, every mark)."""
    d = _read(folder)
    if BEGAN is not None and d.get("began") != BEGAN:
        return
    d.update(kw)
    _write(folder, d)


def started(folder):
    """The window has been up for a few seconds: this start counts as good."""
    _mark(folder, pending=0, at=datetime.datetime.now().isoformat(timespec="seconds"))


def opened(folder):
    """4.59.3: this start is reopening the effort last open."""
    _mark(folder, opened=True)


def alive(folder):
    """4.59.3: still running (once a minute)."""
    import time
    _mark(folder, alive=time.time())


def ended(folder):
    """4.59.3: the window was closed by the person."""
    _mark(folder, clean=True, pending=0)                  # 4.356.0 (E14): closed by the person, so it came up


def safe_words(why):
    """What a safe start says: (the status line, short enough for Size 150% (4.356.0, E17), the rest over it)."""
    said = ("Stationkeeper stopped soon after it reopened the last effort." if why == "soon" else
            "Stationkeeper did not finish starting twice.")
    return ("Safe start: the last effort was not opened. Open it from the Effort box.",
            f"{said}\nThis time the last effort was not opened. Open it from the Effort box.\n"
            "If it fails again, make a support file: Settings > Help and support.")


# ---------------------------------------------------------------- what's new
def whats_new(last, current):
    """The notes for the versions after last up to current, newest first ([] when nothing new or a first start)."""
    if not last or vt(last) >= vt(current):
        return []
    out = []
    for v in sorted(WHATS_NEW, key=vt, reverse=True):
        if vt(last) < vt(v) <= vt(current):
            out.append((v, WHATS_NEW[v]))
    return out


# ---------------------------------------------------------------- the support file
def _clean(v):
    """A value that may go in: numbers, booleans, short words without paths, names or addresses; else None."""
    if isinstance(v, bool) or isinstance(v, (int, float)) or v is None:
        return v
    if isinstance(v, str) and len(v) <= 60 and not _PATHLIKE.search(v):
        return v
    return None


def _scrub_line(line):
    """A log line kept only when every string value in it is clean (the logs are content-free by design; this checks)."""
    try:
        d = json.loads(line)
    except ValueError:
        return None
    if not isinstance(d, dict):
        return None
    out = {}
    for k, v in d.items():
        if isinstance(v, list):
            v = [x for x in (_clean(i) if not isinstance(i, (list, dict)) else None for i in v) if x is not None]
            out[k] = v
            continue
        if isinstance(v, dict):
            continue
        c = _clean(v)
        if c is not None or v is None:
            out[k] = c
    return json.dumps(out, ensure_ascii=True)


def make(out_path, app_version, log_dir, settings=None, program_check=None, health=None, data_why="", qt_version="", extra=None):
    """Write the support file. Returns {"path", "files"} (the names inside). extra (3.30.0): {name: dict} more files of
    content-free values (problem.json: the error at the moment it happened)."""
    info = {"app_version": app_version, "python": platform.python_version(), "qt": qt_version or "",
            "windows": platform.release() + " " + platform.version() if sys.platform == "win32" else platform.platform(terse=True),
            "made": datetime.datetime.now().isoformat(timespec="minutes"), "data_location": data_why or "",
            "settings_on": sorted(k for k, v in (settings or {}).items() if k in _SETTINGS_KEEP and v not in (None, "", False)),
            "work_mode": (settings or {}).get("work_mode", "") if (settings or {}).get("work_mode", "") in ("secured", "connected") else "",
            "backups_on": bool((settings or {}).get("backup_dir")),
            "health": sorted({i.get("kind", "") for i in (health or []) if _clean(i.get("kind", ""))})}
    if program_check is not None:
        info["program_files"] = {"version": _clean(program_check.get("version", "")), "ok": program_check.get("ok", 0),
                                 "changed": len(program_check.get("changed", [])), "missing": len(program_check.get("missing", [])),
                                 "extra": len(program_check.get("extra", []))}
    files = ["about.json"]
    tmp = out_path + ".part"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("about.json", json.dumps(info, indent=1))
        for name in ("events.jsonl", "activity.jsonl"):
            p = os.path.join(log_dir or "", name)
            if os.path.isfile(p):
                with open(p, encoding="utf-8", errors="replace") as f:
                    lines = [x for x in (_scrub_line(l) for l in f.readlines()[-5000:]) if x]
                z.writestr("logs/" + name, "\n".join(lines) + "\n")
                files.append("logs/" + name)
        for name, val in (extra or {}).items():       # 3.30.0: every value cleaned the same way as the logs
            clean = {k: (_clean(v) if not isinstance(v, list) else [x for x in (_clean(i) for i in v) if x is not None])
                     for k, v in (val or {}).items()}
            z.writestr(name, json.dumps(clean, indent=1))
            files.append(name)
        z.writestr("READ ME.txt", "Stationkeeper support file\r\n\r\nVersions, content-free logs and checks, for whoever maintains "
                                  "Stationkeeper. It holds no document text, terms, names, file names or folder paths.\r\n")
        files.append("READ ME.txt")
    os.replace(tmp, out_path)
    return {"path": out_path, "files": files}
