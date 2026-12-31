"""What the app changed goes to the workbooks Word reads soon after it is saved (4.375.0, error E40): a style changed on
Styles waited for the two-minute check, or for the next start when Formatting had unsaved changes.

soon(win)       a moment after a save; more saves in that moment are one write
left(win, st)   the person goes to another program, Word perhaps: written now, so Word reads what the page shows
send(win)       write the Global sets' workbooks and the effort's where the app holds something they do not. Never while a job runs (it is
                tried again). Unsaved changes on Formatting hold it only when someone changed the workbook: reading that
                changes the effort's set, and Formatting's save would write over it (4.354.1)
The two-minute check (teamlibview.tick) still does everything else. Offline; rules only (No AI)."""
import os

import diag

SOON_MS = 1200
WAIT_MS = 3000                                          # how often a workbook open in Excel is looked at, only while one holds a change
HELD = "This effort's formatting workbook was changed outside the app. It is read, and your changes written, once Formatting is saved."
OPEN = "This effort's formatting workbook is open in Excel: your changes are written when it closes."


def install(win):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication
    from .teamlibview import on
    win.book_soon = QTimer(win, singleShot=True, interval=SOON_MS, timeout=lambda: send(win))
    win.book_wait = QTimer(win, singleShot=True, interval=WAIT_MS, timeout=lambda: again(win))
    win.book_said = ""
    if on():
        QApplication.instance().applicationStateChanged.connect(lambda st: left(win, st))


def soon(win):
    from .teamlibview import on
    t = getattr(win, "book_soon", None)
    if t is not None and on():
        t.start()


def wait(win):
    """4.378.0 (D108, 3): a workbook is open in Excel and waits for a change: written a few seconds after it closes, not at the
    two-minute check."""
    from .teamlibview import on
    t = getattr(win, "book_wait", None)
    if t is not None and on():
        t.start()


def again(win):
    import effort as E
    import teamlib as T
    if getattr(win, "ws", None) is None or not getattr(win, "effort_path", ""):
        return ""
    p = T.effort_book_path(win.effort_path, win.effort_name, T._effort_cfg())
    if os.path.exists(E.lock_file(p)):
        wait(win)
        return "waiting"
    return send(win)


def left(win, state):
    from PySide6.QtCore import Qt
    if state == Qt.ApplicationState.ApplicationInactive:
        send(win)


def held(win):
    """Formatting has changes not saved, and the workbook holds something the app has not read."""
    import teamlib as T
    if not getattr(getattr(win, "prodstd_page", None), "dirty", False):
        return False
    p = T.effort_book_path(win.effort_path, win.effort_name, T._effort_cfg())
    eb = win.ws.get("effort_book") or {}
    return os.path.isfile(p) and T._moved(p, eb.get("stamp"), eb.get("sha"))


def waits(win):
    """The app holds something the workbook does not."""
    import bookreadme as BR
    import effortstyles as ESY
    import teamlib as T
    cfg, eb = T._effort_cfg(), win.ws.get("effort_book") or {}
    return bool(eb.get("dirty")) or BR.starts_moved(cfg, win.ws, eb) or ESY.moved(cfg, win.ws, eb)


def global_books(win):
    """The Global sets' workbooks, where the app changed a set since it wrote them. Returns how many were written."""
    import effortset as ES
    import teamlib as T
    cfg, n = win.config_dir, 0
    with ES.as_global():
        n += bool(T.state(cfg).get("dirty")) and T.write_book(cfg) == "written"
        others = [s["id"] for s in __import__("globalsets").sets(cfg)[1:]]
    for sid in others:
        with ES.as_set(sid):
            n += bool(T.state(cfg).get("dirty")) and T.write_book(cfg) == "written"
    return n


def send(win):
    """Returns what happened to the effort's: "written", "waiting" (open in Excel), "held", "busy" or "" (nothing to write)."""
    from . import offthread as OT
    from .teamlibview import on
    if not on():
        return ""
    try:
        if OT.busy(win):
            soon(win)
            return "busy"
        global_books(win)
        if getattr(win, "ws", None) is None or not getattr(win, "effort_path", "") or not waits(win):
            return ""
        import teamlib as T
        if held(win):
            return _say(win, "held", HELD)
        before = _read(win)
        r = T.write_effort_book(win.ws, win.effort_path, win.effort_name)
        said = T.take_said()                              # a workbook read first, rows changed in both places
        if r == "waiting":
            wait(win)
            return _say(win, "waiting", OPEN)
        win.book_said = ""
        if said or before != _read(win):                  # people's changes came in with it: the page shows them
            pg = win.stack.currentWidget()
            if pg is win.styles_page:
                pg.refresh()
        if said:
            win.status("  ".join(said))
        return str(r or "")
    except Exception:  # noqa: BLE001  the window never stops over the workbook
        diag.swallowed()
        return ""


def _read(win):
    """The effort's set as it is on disk: another stamp after a write means the workbook's changes went into it."""
    import effortset as ES
    import prodrules as PRL
    try:
        return os.path.getmtime(os.path.join(ES.base(win.config_dir), PRL.FILE))
    except OSError:
        return 0


def _say(win, what, words):
    """Said once, until something is written."""
    if win.book_said != what:
        win.book_said = what
        win.status(words)
    return what
