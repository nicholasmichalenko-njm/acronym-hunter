"""Note this (4.103.0, N1 of claude/stationkeeper-note-this-direction.md): the notes a person keeps about the app
while using it, one line each, with a content-free stamp the app adds, kept on this PC and exported as plain text
("Walk notes") when the person chooses. It takes the place of Issues and ideas (3.9.0): the reports that kept are
brought in once as notes, and their files are left where they were.

Rules (the user's, 2026-10-23, and the direction page):
  - No screenshots, video or attachments. A note is about the app's features, never document content.
  - 4.104.0: the stamp may hold "point", the control clicked while the box was open: its kind, its words as the app
    wrote them (left out when they hold content), the name the code keeps it under, where it was made.
  - The stamp holds only the app's own words and counts: the note's number, the time, the version, the page and its
    tab, the page before it and how long ago, the kind of thing selected (never its words), what kind of home is open
    (never its name), the last 20 action names, and the error records near that moment.
  - The line is checked against what this PC knows is content (issuelog.Guard). A match never stops the note: it is
    kept, marked held, and left out of the export until it is reworded.
  - 4.105.0: a note may be a thread ("thread"): one line, several places in order, and the pages passed through
    between them (the route). Its first place is its stamp; the others are in thread["places"], each a stamp's
    place and nothing else. A control a place points at may list the other controls wired to the same action
    ("also"). All optional keys: the format number is unchanged.
  - Never in SCIF-ready, nor while an effort marked above CUI is open (secure.feedback_ok).
Files: <data folder>\\feedback\\notes\\note_<number>.json, one per note (update packs never touch the data folder).
Nothing is sent anywhere. Standard library only."""
import datetime, glob, json, os, re

import diag
import issuelog as IL

FORMAT = 1
KINDS = ["Broken", "Wrong result", "Confusing", "Missing", "Split", "Duplicate", "Rename", "Idea", "Other"]
FROM_REPORT = {"Bug": "Broken", "Improvement": "Other", "Idea": "Idea"}
MAX_LINE = 600
NEAR_S = 120
PLACE_KEYS = ("page", "page_title", "entry", "tab", "from_page", "from_title", "from_s", "selected", "selected_n", "home", "point")
MAX_PLACES = 40                              # places in one thread
MAX_ROUTE = 80                               # pages kept of a thread's route; the rest are counted


class Blocked(Exception):
    """Notes are not kept here now (SCIF-ready, or an effort above CUI is open)."""


def blocked():
    """Why a note cannot be kept now ('' when it can)."""
    import secure
    if not secure.feedback_ok():
        return "Notes are not kept in SCIF-ready, nor while an effort marked above CUI is open."
    return ""


def notes_dir(data_dir=None):
    why = blocked()
    if why:
        raise Blocked(why)
    if data_dir is None:
        import app_gui
        data_dir = getattr(app_gui, "DATA_DIR", app_gui.BASE_DIR)
    d = os.path.join(data_dir, "feedback", "notes")
    os.makedirs(d, exist_ok=True)
    return d


def _write(path, body):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(body, f, indent=1, ensure_ascii=False)
    os.replace(path + ".tmp", path)


def notes(data_dir=None):
    """[(path, note)], by number."""
    out = []
    for p in glob.glob(os.path.join(notes_dir(data_dir), "note_*.json")):
        try:
            with open(p, encoding="utf-8") as f:
                n = json.load(f)
            if isinstance(n, dict) and isinstance(n.get("n"), int):
                out.append((p, n))
        except (OSError, ValueError):
            diag.swallowed()
    return sorted(out, key=lambda x: x[1]["n"])


def next_number(data_dir=None):
    return max([n["n"] for _p, n in notes(data_dir)] or [0]) + 1


def near_errors(now=None, log_dir=None, limit=5):
    """The error records of the last two minutes, as the content-free log wrote them: [{"level", "area", "msg", "type"}]."""
    log_dir = log_dir or diag.LOG_DIR
    now = now or datetime.datetime.now()
    out = []
    try:
        with open(os.path.join(log_dir or "", "events.jsonl"), encoding="utf-8", errors="replace") as f:
            lines = f.readlines()[-200:]
    except OSError:
        return out
    for line in lines:
        try:
            d = json.loads(line)
            when = datetime.datetime.fromisoformat(str(d.get("time", "")))
        except (ValueError, TypeError):
            continue
        if isinstance(d, dict) and 0 <= (now - when).total_seconds() <= NEAR_S:
            out.append({k: str(d.get(k) or "")[:80] for k in ("level", "area", "msg", "type") if d.get(k)})
    return out[-limit:]


def stamp(where=None, app_version="", number=0, now=None):
    """What the app adds by itself. where comes from the window (skqt/notethis.where): page, tab, came from, selected,
    home. Every value is the app's own word or a count."""
    now = now or datetime.datetime.now()
    if not app_version:
        try:
            import app_gui
            app_version = app_gui.APP_VERSION
        except Exception:  # noqa: BLE001
            app_version = ""
    try:
        recent = [a.get("action") for a in diag.recent_activity(20) if a.get("action")]
    except Exception:  # noqa: BLE001
        recent = []
    s = {"n": number, "time": now.isoformat(timespec="seconds"), "version": app_version, "recent_actions": recent,
         "errors_near": near_errors(now)}
    for k in PLACE_KEYS:
        v = (where or {}).get(k)
        if v not in (None, ""):
            s[k] = v
    return s


def held(text, guard):
    """The words a line must lose before it is exported: [matched]."""
    return sorted({m for _a, _b, m in guard.find(str(text or ""))}, key=str.casefold)


def add(text, guard, where=None, kind="", data_dir=None, app_version="", thread=False):
    """Keep a note. Never refused for its words: a match is kept on the note as held. Returns (path, note).
    thread=True (4.105.0) keeps it as a thread, open: its stamp is its first place."""
    line = " ".join(str(text or "").split())[:MAX_LINE]
    if not line:
        raise ValueError("Type one line first.")
    d = notes_dir(data_dir)
    n = next_number(data_dir)
    note = {"format": FORMAT, "n": n, "kind": kind if kind in KINDS else "", "text": line,
            "stamp": stamp(where, app_version, n), "held": held(line, guard), "exported": ""}
    if thread:
        note["thread"] = {"open": True, "closed": "", "places": [], "route": [], "route_more": 0}
    path = os.path.join(d, f"note_{n:04d}.json")
    _write(path, note)
    if thread:
        diag.activity("thread_started")
    else:
        diag.activity("note_kept")
    return path, note


# ---- 4.105.0: the thread (N3)
def open_thread(data_dir=None):
    """(path, note) of the thread that is open, the newest when a file was copied in by hand; None when there is none."""
    got = [(p, n) for p, n in notes(data_dir) if isinstance(n.get("thread"), dict) and n["thread"].get("open")]
    return got[-1] if got else None


def _thread(path, data_dir=None):
    d = notes_dir(data_dir)
    if os.path.dirname(os.path.abspath(path)) != os.path.abspath(d):
        raise ValueError("Not a note.")
    with open(path, encoding="utf-8") as f:
        note = json.load(f)
    if not isinstance(note.get("thread"), dict):
        raise ValueError("Not a thread.")
    return note


def places(note):
    """Every place of a note, in order: its stamp first, then the places a thread added. A note by itself has one."""
    s = note.get("stamp") or {}
    first = {k: s[k] for k in ("time",) + PLACE_KEYS if s.get(k) not in (None, "")}
    return [first] + [p for p in ((note.get("thread") or {}).get("places") or []) if isinstance(p, dict)]


def add_place(path, where=None, data_dir=None, now=None):
    """One more place on an open thread: where he is now, and the control he clicked. Returns the note. A thread that
    was exported goes out again."""
    note = _thread(path, data_dir)
    th = note["thread"]
    if not th.get("open"):
        raise ValueError("That thread is closed.")
    if len(th.setdefault("places", [])) + 1 >= MAX_PLACES:
        raise ValueError(f"A thread holds {MAX_PLACES} places. Close it and start another.")
    place = {"time": (now or datetime.datetime.now()).isoformat(timespec="seconds")}
    place.update({k: v for k, v in (where or {}).items() if k in PLACE_KEYS and v not in (None, "")})
    th["places"].append(place)
    note["exported"] = ""
    _write(path, note)
    diag.activity("thread_place_added")
    return note


def add_step(path, page, title="", data_dir=None, now=None):
    """A page he went to while the thread is open: the route. Returns the note, or None when nothing was kept."""
    try:
        note = _thread(path, data_dir)
    except (OSError, ValueError):
        return None
    th = note["thread"]
    if not th.get("open") or not page:
        return None
    route = th.setdefault("route", [])
    if len(route) >= MAX_ROUTE:
        th["route_more"] = int(th.get("route_more") or 0) + 1
    else:
        try:
            began = datetime.datetime.fromisoformat(str((note.get("stamp") or {}).get("time", "")))
            s = max(0, int(((now or datetime.datetime.now()) - began).total_seconds()))
        except ValueError:
            s = 0
        route.append({"page": page, "title": title, "s": s})
    _write(path, note)
    return note


def close_thread(path, data_dir=None, now=None):
    note = _thread(path, data_dir)
    note["thread"]["open"] = False
    note["thread"]["closed"] = (now or datetime.datetime.now()).isoformat(timespec="seconds")
    _write(path, note)
    diag.activity("thread_closed")
    return note


def reword(path, text, guard, kind=None, data_dir=None):
    """Change a note's line (and its kind). Returns the note; its held words are worked out again."""
    d = notes_dir(data_dir)
    if os.path.dirname(os.path.abspath(path)) != os.path.abspath(d):
        raise ValueError("Not a note.")
    with open(path, encoding="utf-8") as f:
        note = json.load(f)
    line = " ".join(str(text or "").split())[:MAX_LINE]
    if not line:
        raise ValueError("Type one line first.")
    note["text"] = line
    if kind is not None:
        note["kind"] = kind if kind in KINDS else ""
    note["held"] = held(line, guard)
    _write(path, note)
    diag.activity("note_reworded")
    return note


def remove(path, data_dir=None):
    d = notes_dir(data_dir)
    if os.path.dirname(os.path.abspath(path)) != os.path.abspath(d):
        raise ValueError("Not a note.")
    os.remove(path)
    diag.activity("note_removed")


def bring_in_reports(guard, data_dir=None):
    """Once: each report Issues and ideas kept becomes a note (its title and details as the line, its context as the
    stamp). The report's file stays where it was. Returns how many came in."""
    d = notes_dir(data_dir)
    try:
        old = IL.reports(data_dir)
    except IL.Blocked:
        return 0
    have = {n.get("from_report") for _p, n in notes(data_dir)}
    got = 0
    for p, r in old:
        name = os.path.basename(p)
        if name in have:
            continue
        c = r.get("context") or {}
        line = " ".join((str(r.get("title") or "") + ". " + str(r.get("text") or "")).split()).strip(". ")[:MAX_LINE] or "(no words)"
        n = next_number(data_dir)
        note = {"format": FORMAT, "n": n, "kind": FROM_REPORT.get(r.get("type"), "Other"), "text": line,
                "stamp": {"n": n, "time": str(c.get("time") or ""), "version": str(c.get("version") or ""),
                          "page": str(c.get("page") or ""), "recent_actions": list(c.get("recent_actions") or []), "errors_near": []},
                "held": held(line, guard), "exported": "", "from_report": name}
        _write(os.path.join(d, f"note_{n:04d}.json"), note)
        got += 1
    if got:
        diag.activity("reports_brought_in", n=got)
    return got


def _ago(s):
    s = int(s or 0)
    return f"{s} s" if s < 90 else (f"{s // 60} min" if s < 5400 else f"{s // 3600} h")


def _place_lines(p, lead="", pad=""):
    where = " > ".join(x for x in (p.get("entry") if p.get("entry") != p.get("page_title") else "", p.get("page_title") or p.get("page"),
                                   p.get("tab")) if x) or "not recorded"
    lines = [f"{lead}{where}" + (f" (page key {p['page']})" if p.get("page") else "")]
    if p.get("from_title") or p.get("from_page"):
        lines.append(f"{pad}Came from: {p.get('from_title') or p.get('from_page')}, {_ago(p.get('from_s'))} before")
    if p.get("selected"):
        lines.append(f"{pad}Selected: {p.get('selected_n') or 1} {p['selected']}")
    if p.get("point"):                              # 4.104.0: the control clicked while the box was open
        lines.append(f"{pad}Points at: " + point_text(p["point"]))
        if p["point"].get("also"):                  # 4.105.0: the other controls wired to the same action
            lines.append(f"{pad}The same action is also on: " + "; ".join(point_text(a) for a in p["point"]["also"])
                         + (f"; and {p['point']['also_more']} more" if p["point"].get("also_more") else ""))
    return lines


def note_text(note):
    """One note as the export writes it. A thread (4.105.0) writes each place, then the route."""
    s = note.get("stamp") or {}
    th = note.get("thread") if isinstance(note.get("thread"), dict) else None
    all_places = places(note)
    head = f"Note {note['n']} | {str(s.get('time', '')).replace('T', ' ')[:16]} | version {s.get('version', '')}" \
           + (f" | {note['kind']}" if note.get("kind") else "")
    if th is not None:
        head += f" | thread, {len(all_places)} place" + ("" if len(all_places) == 1 else "s") + \
                (", still open" if th.get("open") else ", closed " + str(th.get("closed", "")).replace("T", " ")[:16])
    lines = [head, "Line: " + note.get("text", "")]
    if th is None:
        lines += _place_lines(all_places[0], "Where: ")
    else:
        for i, p in enumerate(all_places, 1):
            lines += _place_lines(p, f"Place {i}: ", "  ")
        route = [f"{r.get('title') or r.get('page')} ({_ago(r.get('s'))})" for r in th.get("route") or []]
        lines.append("Route: " + (" > ".join(route) or "no other page")
                     + (f" > and {th['route_more']} more" if th.get("route_more") else "")
                     + (" (each page gone to, and how long after the thread started)" if route else ""))
    if s.get("home"):
        lines.append("Open: " + s["home"])
    lines.append("Last actions: " + (", ".join(s.get("recent_actions") or []) or "none"))
    errs = s.get("errors_near") or []
    lines.append("Errors near: " + ("; ".join(" ".join(x for x in (e.get("level"), e.get("area"), e.get("msg"), e.get("type")) if x)
                                              for e in errs) or "none"))
    if note.get("from_report"):
        lines.append("Written as a report in Issues and ideas, before Note this.")
    return "\n".join(lines)


def point_text(point):
    """What a note points at, as the export writes it (4.104.0; the same words as skqt/pointat.text_of, kept here so the
    export needs no window)."""
    the = {"button": "the button", "tick box": "the tick box", "choice": "the choice", "tab": "the tab",
           "column heading": "the column heading", "row": "a row of the list", "list": "the list", "box": "the box",
           "text box": "the text box", "page view": "the page view", "area": "an area", "menu entry": "the menu entry"}
    t = the.get(point.get("kind"), "a control")
    if point.get("words"):
        t += f' "{point["words"]}"'
    elif point.get("words_left_out"):
        t += " (its words left out: they hold words from your documents or lists)"
    for k, lead in (("name", "name "), ("made", "made in "), ("inside", "in "), ("page_title", "on ")):
        if point.get(k):
            t += f" | {lead}{point[k]}"
    return t


def walk_text(guard, data_dir=None, app_version="", again=False):
    """The Walk notes text, and what is in it: (text, [paths going out], [numbers held]). Every note is checked again;
    a note that matches now is marked held and left out. again=True takes notes already exported too."""
    going, kept_back = [], []
    for p, n in notes(data_dir):
        bad = held(n.get("text", ""), guard)
        if bad != (n.get("held") or []):
            n["held"] = bad
            _write(p, n)
        if bad:
            kept_back.append(n["n"])
        elif again or not n.get("exported"):
            going.append((p, n))
    head = [f"Walk notes from Stationkeeper {app_version}, written {datetime.datetime.now():%Y-%m-%d %H:%M}.",
            f"{len(going)} note" + ("" if len(going) == 1 else "s") + ". Notes on the app's features only: no document text, "
            "names, terms or file names.",
            "Each note: its number, when, the version and the kind when one was given; the line as typed; then what the app "
            "added by itself.",
            "A thread is one note with several places, in the order they were met, and the pages gone through between them."]
    if kept_back:
        head.append("Held back until reworded: note" + ("" if len(kept_back) == 1 else "s") + " "
                    + ", ".join(str(k) for k in kept_back) + ".")
    text = "\n".join(head) + "\n\n" + "\n\n".join(note_text(n) for _p, n in going) + ("\n" if going else "")
    return text, [p for p, _n in going], kept_back


def export(path, guard, data_dir=None, app_version="", again=False, text=None, paths=None):
    """Write Walk notes as plain text and mark its notes exported. text and paths are what the person was shown
    (walk_text); without them they are worked out here. Returns how many notes went out."""
    if text is None or paths is None:
        text, paths, _held = walk_text(guard, data_dir, app_version, again)
    if not paths:
        raise ValueError("No note to export.")
    if os.path.exists(path):
        raise ValueError("A file with that name is already there.")
    with open(path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(text)
    day = datetime.datetime.now().isoformat(timespec="minutes")
    for p in paths:
        try:
            with open(p, encoding="utf-8") as f:
                n = json.load(f)
            n["exported"] = day
            _write(p, n)
        except (OSError, ValueError):
            diag.swallowed()
    diag.activity("walk_notes_exported", n=len(paths))
    return len(paths)


def words(text):
    """A label of the app's as a stamp may hold it: digits as #, at most 60 characters, a file-like label as '(a file)'."""
    t = " ".join(str(text or "").replace("&", "").split())
    if not t:
        return ""
    if re.search(r"[\\/]|\.(docx?|dotx|dotm|xlsx?|xlsm|pdf|pptx?|csv|txt|png|jpe?g|skpkg|skeffort)\b", t, re.I):
        return "(a file)"
    return re.sub(r"\d+", "#", t)[:60]
