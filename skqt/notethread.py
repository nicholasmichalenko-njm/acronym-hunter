"""Note this, the thread (4.105.0, N3 of claude/stationkeeper-note-this-direction.md): a note about a relationship
between places (a process split across two pages, the same item in two menus, a hand-off that is missing). He starts
it with Ctrl+Enter in the Note this box, keeps working, and adds each place as he meets it.

While a thread is open a strip stays at the foot of the window, in the status bar, one line tall: the thread's line,
how many places it holds, Add this place and Close thread. It stays because he works mid-step: a thread he has to
remember to reopen is a thread he loses. It covers nothing and changes no page.

  - One thread is open at a time. It stays open across a restart, and waits while Note this is turned off.
  - Each page he goes to while it is open joins the thread's route (walknotes.add_step), with how long after the start.
  - Add this place opens the Note this box with no line to type (skqt/notethis): an Alt+click on a control points at it,
    Enter adds the place. Ctrl+Enter on an empty line in the box does the same from the keyboard.
  - No strip in SCIF-ready, nor while an effort above CUI is open: notes are not kept there (walknotes.blocked).
The strip's two buttons never take the keyboard, so the place he was working in keeps it."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout

import diag
import walknotes as WN
from . import design as D
from . import pointat as PA      # noqa: F401  (tests reach the wiring through here)

SHOWN = 64                        # characters of the thread's line the strip shows


class Strip(QFrame):
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        self.path = None                            # the open thread's file; None when no thread is open
        self.setObjectName("noteStrip")
        h = QHBoxLayout(self); h.setContentsMargins(D.SPACE["s"], 0, D.SPACE["s"], 0); h.setSpacing(D.SPACE["s"])
        self.text = D.label("", wrap=False)
        self.add_btn = D.button("Add this place", None, lambda: add_place(host),
                                "Add the page you are on to the open thread, then Alt+click the control you mean")
        self.close_btn = D.button("Close thread", None, lambda: close(host), "The thread is finished: it holds every place it needs")
        for b in (self.add_btn, self.close_btn):
            b.setFocusPolicy(Qt.NoFocus)
        h.addWidget(self.text); h.addWidget(self.add_btn); h.addWidget(self.close_btn)
        self.hide()

    def show_for(self, path, note):
        self.path = path
        line = str(note.get("text", ""))
        n = len(WN.places(note))
        self.text.setText("Thread: " + (line if len(line) <= SHOWN else line[:SHOWN - 3].rstrip() + "...")
                          + f"  ·  {n} place" + ("" if n == 1 else "s") + ("  ·  held until reworded" if note.get("held") else ""))
        self.text.setToolTip(line)
        self.show()

    def clear(self):
        self.path = None
        self.hide()


def install(host):
    """The strip, made once with the window, in the status bar before its other small parts."""
    host.note_strip = Strip(host)
    host.statusBar().insertPermanentWidget(0, host.note_strip)
    host.note_strip.hide()
    refresh(host)
    return host.note_strip


def in_strip(host, widget):
    strip = getattr(host, "note_strip", None)
    return strip is not None and widget is not None and (widget is strip or strip.isAncestorOf(widget))


def refresh(host):
    """Show the strip for the thread that is open, or put it away. Reads the notes folder; called when something
    changed (a thread started, a place added, Walk notes changed a note, the switch, the window made)."""
    strip = getattr(host, "note_strip", None)
    if strip is None:
        return None
    got = None
    try:
        from .notethis import is_on
        if is_on():
            got = WN.open_thread()
    except WN.Blocked:
        got = None
    except Exception:  # noqa: BLE001  the strip never gets in the way of the window
        diag.swallowed()
    if got is None:
        strip.clear()
    else:
        strip.show_for(*got)
    return got


def open_now(host):
    """(path, note) of the open thread as it is on disk now, or None."""
    strip = getattr(host, "note_strip", None)
    if strip is None or strip.path is None:
        return None
    return refresh(host)


def step(host, key):
    """The window went to another page: with a thread open, the page joins its route."""
    strip = getattr(host, "note_strip", None)
    if strip is None or strip.path is None or not key:
        return
    try:
        from .mainwin import TITLES
        WN.add_step(strip.path, key, TITLES.get(key, ("", ""))[0])
    except Exception:  # noqa: BLE001
        diag.swallowed()


def add_place(host):
    """Add this place: the box with no line. An Alt+click on a control points at it; Enter adds the place."""
    from .notethis import open_box
    if open_now(host) is None:
        return None
    return open_box(host, place=True)


def close(host):
    strip = getattr(host, "note_strip", None)
    if strip is None or strip.path is None:
        return None
    box = getattr(host, "note_box", None)
    if box is not None and box.isVisible():
        box.leave()
    try:
        note = WN.close_thread(strip.path)
    except (WN.Blocked, ValueError, OSError):
        diag.swallowed()
        refresh(host)
        return None
    strip.clear()
    n = len(WN.places(note))
    host.status(f"Thread closed: {n} place" + ("" if n == 1 else "s") + ". It is in Walk notes (Ctrl+Shift+I).")
    return note
