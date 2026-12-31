"""The window and the app's size (4.205.0, WS1 and WS2, open item 175; claude/stationkeeper-window-and-size-direction.md).

WS1: a window fits the screen it is on. The first start opens the main window to the screen's room (what the taskbar
leaves, a small margin round it), maximized when the screen is smaller than the old default. After that it opens at
the size, place and maximized state it was closed at, kept on this PC; a place no longer on any screen (a monitor
unplugged, a smaller screen) is moved and shrunk onto the nearest one. No pop-up window opens bigger than the screen's
room or partly off it (fit_popup, run once per window when it first takes the focus); a window whose size cannot
change keeps its size only when it fits.

WS2: Size of everything, 90 to 150%, on top of the Windows display scale. Qt reads the factor (QT_SCALE_FACTOR) only
when the app starts, so a new size applies at the next start; Restart now closes the app the way closing does (the
work is saved first) and starts it again. Stationkeeper keeps the size in its settings ("ui_size") and the window
under "window"; Graphics Review keeps both in window.json in its own folder, so its settings file keeps its number.

On the offscreen platform (the tests) there is no real screen: nothing is fitted unless a test sets ROOM."""
import json
import os
import sys

SIZES = (90, 100, 110, 125, 150)
DEFAULT_SIZE = 100
MARGIN = 16                       # logical pixels left round a window that fills the room
ROOM = None                       # tests: a pretend screen room, QRect(x, y, w, h), on the offscreen platform
RESTART = {"asked": False, "argv": None}      # Restart now: the program to start once the app has ended
REVIEW_FILE = "window.json"
REVIEW_FORMAT = 1                 # formats.py "review window"
_FITTED = "skFitted"              # a window fitted once is left where the person puts it


# ------------------------------------------------------------------------------------------------- the size (WS2)
def clean_size(v):
    """One of SIZES; anything else is 100."""
    try:
        v = int(v)
    except (TypeError, ValueError):
        return DEFAULT_SIZE
    return v if v in SIZES else DEFAULT_SIZE


def size_text(v):
    return f"{clean_size(v)}%"


def apply_size(size):
    """Before the QApplication is made: set Qt's whole-app factor. Always written, so a restarted app does not inherit
    the factor of the one that started it. Returns the factor."""
    f = clean_size(size) / 100.0
    os.environ["QT_SCALE_FACTOR"] = ("%g" % f)
    return f


def running_size():
    """The size this app started with (from the factor Qt read at start)."""
    try:
        return clean_size(round(float(os.environ.get("QT_SCALE_FACTOR") or 1) * 100))
    except ValueError:
        return DEFAULT_SIZE


def restart_argv():
    """The program to start again: the installed program alone, or Python and the script it was started from."""
    if getattr(sys, "frozen", False):
        return [sys.executable]
    return [sys.executable, os.path.abspath(sys.argv[0])] if sys.argv and sys.argv[0] else [sys.executable]


def restart(window):
    """Restart now: close the window as closing does (the work is saved first; a running read may say no). When it
    closed, the app ends and starts again (start_again, after app.exec()). Returns True when the window closed."""
    if not window.close():
        return False
    return go_again()


def go_again():
    """The window is closed: the app ends and starts again."""
    RESTART["asked"] = True
    RESTART["argv"] = restart_argv()
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    if app is not None:
        app.quit()
    return True


def start_again():
    """After app.exec() has returned: start the program again when Restart now was pressed. Never under the tests.
    Returns the argv started (or None)."""
    if not RESTART["asked"] or os.environ.get("AH_TEST"):
        return None
    argv = RESTART["argv"] or restart_argv()
    import subprocess
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    try:
        subprocess.Popen(argv, close_fds=True, creationflags=flags) if os.name == "nt" else subprocess.Popen(argv, close_fds=True)
    except OSError:                                  # the work is saved; the person opens it again themselves
        return None
    return argv


# --------------------------------------------------------------------------------------------- the screens (WS1)
def _offscreen():
    from PySide6.QtGui import QGuiApplication
    return QGuiApplication.platformName() == "offscreen"


def rooms():
    """Each screen's room (QRect, the taskbar left out), the main screen first; [] when there is no real screen."""
    from PySide6.QtCore import QRect
    from PySide6.QtGui import QGuiApplication
    if ROOM is not None:
        return [QRect(*ROOM) if isinstance(ROOM, tuple) else QRect(ROOM)]
    if _offscreen():
        return []
    main = QGuiApplication.primaryScreen()
    out = [main.availableGeometry()] if main else []
    out += [s.availableGeometry() for s in QGuiApplication.screens() if s is not main]
    return [r for r in out if r.width() > 0 and r.height() > 0]


def room_for(widget):
    """The room of the screen a window is on (its centre), else the main screen's; None when there is no screen."""
    rs = rooms()
    if not rs:
        return None
    if ROOM is None and widget is not None:
        try:
            scr = widget.screen()
            if scr is not None:
                return scr.availableGeometry()
        except Exception:                            # noqa: BLE001  not shown yet: the main screen
            pass
    return rs[0]


def first_rect(room, want_w, want_h):
    """(QRect, maximized): the window at the size it wants, shrunk to the room less the margin, centred; maximized when
    the room is smaller than what it wants."""
    from PySide6.QtCore import QRect
    mx = want_w > room.width() or want_h > room.height()
    w = max(200, min(want_w, room.width() - 2 * MARGIN))
    h = max(150, min(want_h, room.height() - 2 * MARGIN))
    return QRect(room.x() + (room.width() - w) // 2, room.y() + (room.height() - h) // 2, w, h), mx


def inside(rect, room):
    """rect shrunk to the room and moved fully into it."""
    from PySide6.QtCore import QRect
    w, h = min(rect.width(), room.width()), min(rect.height(), room.height())
    x = min(max(rect.x(), room.x()), room.x() + room.width() - w)
    y = min(max(rect.y(), room.y()), room.y() + room.height() - h)
    return QRect(x, y, w, h)


def _saved_rect(saved):
    from PySide6.QtCore import QRect
    if not isinstance(saved, dict):
        return None
    try:
        r = QRect(int(saved["x"]), int(saved["y"]), int(saved["w"]), int(saved["h"]))
    except (KeyError, TypeError, ValueError):
        return None
    return r if r.width() >= 100 and r.height() >= 80 else None


def saved_place(saved, rs):
    """Where a saved window goes: on the screen it overlaps most, inside it; on the main screen when it is on none."""
    r = _saved_rect(saved)
    if r is None or not rs:
        return None
    best = max(rs, key=lambda room: (lambda i: i.width() * i.height() if i.isValid() else 0)(room.intersected(r)))
    if not best.intersects(r):
        best = rs[0]
    return inside(r, best)


def place(win, saved=None, default=(1600, 1000)):
    """Before the window is first shown: the saved place, else the first start's fit. Returns 'saved', 'fit' or
    'fixed' (no screen to fit: the default size)."""
    from PySide6.QtCore import Qt
    win.setProperty(_FITTED, True)
    rs = rooms()
    if not rs:
        win.resize(*default)
        return "fixed"
    r = saved_place(saved, rs)
    how = "saved"
    mx = bool(isinstance(saved, dict) and saved.get("max"))
    if r is None:
        r, mx = first_rect(rs[0], *default)
        how = "fit"
    _lower_minimum(win, r.width(), r.height())
    win.resize(r.width(), r.height())
    win.move(r.x(), r.y())
    if mx:
        win.setWindowState(win.windowState() | Qt.WindowMaximized)
    return how


def capture(win):
    """The window's size, place and maximized state, to keep: the size it goes back to when not maximized."""
    mx = bool(win.isMaximized())
    g = win.normalGeometry() if mx else win.geometry()
    if not g.isValid() or g.width() <= 0:
        g = win.geometry()
    return {"x": g.x(), "y": g.y(), "w": g.width(), "h": g.height(), "max": mx}


def _lower_minimum(w, width, height):
    """A window whose least (or fixed) size is bigger than the room may shrink to it."""
    if w.minimumWidth() > width:
        w.setMinimumWidth(width)
    if w.minimumHeight() > height:
        w.setMinimumHeight(height)


def fit_popup(w):
    """A pop-up window no bigger than its screen's room and not partly off it. Once per window. Returns True when it
    was changed."""
    if w is None or w.property(_FITTED):
        return False
    w.setProperty(_FITTED, True)
    room = room_for(w)
    if room is None:
        return False
    fr, g = w.frameGeometry(), w.geometry()
    fw, fh = fr.width() - g.width(), fr.height() - g.height()          # the title bar and edges Windows adds
    want = inside(fr, room)
    if want == fr:
        return False
    cw, ch = want.width() - fw, want.height() - fh
    if cw < g.width() or ch < g.height():
        _lower_minimum(w, cw, ch)
        w.resize(min(g.width(), cw), min(g.height(), ch))
    w.move(want.x(), want.y())
    return True


class _Guard:
    """Every window that takes the focus for the first time is fitted (the main window is fitted by place)."""
    def __init__(self, app):
        self.app = app

    def focus(self, _win):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication
        w = QApplication.activeWindow()
        try:
            if w is not None and w.windowType() in (Qt.Window, Qt.Dialog, Qt.Sheet):
                fit_popup(w)
        except Exception:                            # noqa: BLE001  a window closing as it is fitted
            pass


def install(app):
    """Fit pop-up windows as they first open. Once per app."""
    if getattr(app, "_sk_fit_guard", None) is None:
        app._sk_fit_guard = _Guard(app)
        app.focusWindowChanged.connect(app._sk_fit_guard.focus)
    return app._sk_fit_guard


# ------------------------------------------------------------------------------------------- Graphics Review's file
def review_path(home):
    return os.path.join(home, REVIEW_FILE)


def review_read(home):
    """Graphics Review's size and window: {"format", "size", "window"}; defaults when the file is missing or unreadable."""
    d = {}
    try:
        with open(review_path(home), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        pass
    if not isinstance(d, dict):
        d = {}
    return {"format": REVIEW_FORMAT, "size": clean_size(d.get("size", DEFAULT_SIZE)),
            "window": d.get("window") if isinstance(d.get("window"), dict) else None}


def review_save(home, **kv):
    d = review_read(home)
    d.update(kv)
    d["format"] = REVIEW_FORMAT
    try:
        os.makedirs(home, exist_ok=True)
        tmp = review_path(home) + ".saving"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=1)
        os.replace(tmp, review_path(home))
    except OSError:
        pass
    return d
