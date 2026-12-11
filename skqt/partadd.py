"""Add... on Quick Parts (4.175.0, RA1 of claude/stationkeeper-the-record-and-the-app-direction.md, 5c; Claude's call 5:
"Add on Quick Parts opens a blank Word file to build the part in, kept when it is saved"). A part is Word content, so
it cannot be typed in the app: a blank Word file opens, the person builds the page or the Quick Parts in it, saves it
and closes it, and what it holds is then offered the same way Bring in from a Word file... offers it. A file closed
with nothing saved is taken away. Rules only (No AI); nothing leaves the PC."""
import datetime, os

import diag
import wordedit as WE

FOLDER = "New parts"
EVERY_MS = 2000
GIVE_UP = 900                       # seconds a file never opened in Word is waited for


def blank(folder, when=None):
    """A blank Word file in folder, named with the time. Returns (path, its time when made)."""
    import docxw
    when = when or datetime.datetime.now()
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"New part {when:%Y-%m-%d %H%M%S}.docx")
    d = docxw.Doc(); d.para("")
    d.save(path)
    return path, os.path.getmtime(path)


def start(page, opener=None, when=None):
    """Add...: the blank file, opened in Word, watched until it is saved and closed. Returns the watch (a dict)."""
    from PySide6.QtCore import QTimer
    old = getattr(page, "part_add", None)
    if old and old.get("timer") is not None and old["timer"].isActive():
        page.host.status("A new Word file is already open for a part. Save it and close it first.")
        return old
    try:
        path, since = blank(os.path.join(page.host.config_dir, FOLDER), when)
    except OSError as e:
        page.host.status(f"The new Word file could not be made: {e}")
        return None
    w = page.part_add = {"path": path, "since": since, "seen": False, "ticks": 0, "timer": None, "done": ""}
    if not WE.open_in_word(path, opener):
        _drop(w)
        page.host.status("Word could not be opened on this PC. Build the part in a Word file, then use Bring in from a Word file....")
        w["done"] = "no word"
        return w
    diag.activity("part_add_started")
    page.host.status("A blank Word file is open. Build the part in it, save it and close it: what it holds is then offered to keep.")
    t = w["timer"] = QTimer(page); t.setInterval(EVERY_MS); t.timeout.connect(lambda: look(page)); t.start()
    return w


def _drop(w):
    try:
        os.remove(w["path"])
    except OSError:
        pass


def look(page, run=True):
    """One look at the file: still open, saved and closed (bring it in), or closed with nothing saved. Returns the state."""
    w = getattr(page, "part_add", None)
    if not w or w["done"]:
        return ""
    st = WE.state(w["path"], w["since"])
    w["ticks"] += 1
    if st == "editing":
        w["seen"] = True
        return st
    if st == "unchanged" and not w["seen"] and w["ticks"] * EVERY_MS / 1000 < GIVE_UP and os.path.isfile(w["path"]):
        return "waiting"                                    # Word has not opened it yet
    if w["timer"] is not None:
        w["timer"].stop()
    w["done"] = st
    if st != "saved":
        _drop(w)
        page.host.status("Nothing was saved in the new Word file, so no part was added.")
        return st
    diag.activity("part_add_saved")
    w["dialog"] = page.bring_in(w["path"], run)
    if w["dialog"] is None or run:                           # nothing in it to keep, or the choice is made
        _drop(w)
    page.refresh()
    return st
