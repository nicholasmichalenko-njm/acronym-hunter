"""Graphics Review's Size (4.205.0, WS2): View > Size, 90 to 150%, kept in window.json in its own folder (skqt/winfit.py),
applied when Graphics Review starts again, with Restart now; and its window kept as it was closed (WS1)."""
from PySide6.QtGui import QActionGroup

from . import grdialogs as D
from . import winfit as W


def add(win, view_menu):
    """View > Size: one checked choice per size, the one kept on this PC ticked."""
    view_menu.addSeparator()
    m = view_menu.addMenu("Size")
    win.size_group = QActionGroup(win)
    kept = W.review_read(win.store.home)["size"]
    win.size_actions = {}
    for n in W.SIZES:
        a = m.addAction(W.size_text(n)); a.setCheckable(True); a.setChecked(n == kept)
        a.triggered.connect(lambda _=False, n=n: choose(win, n))
        win.size_group.addAction(a)
        win.size_actions[n] = a
    return m


def choose(win, n):
    """A size picked: kept now, used at the next start; Restart now offered when it differs from the running size.
    Returns 'restart', 'later' or 'same'."""
    n = W.clean_size(n)
    W.review_save(win.store.home, size=n)
    if n == W.running_size():
        return "same"
    word = D.ask(win, "Size", f"Graphics Review changes to {W.size_text(n)} when it starts again.",
                 ["Restart now", "Later"])
    if word == "Restart now":
        win.save_now() if hasattr(win, "save_now") else None
        return "restart" if W.restart(win) else "later"
    return "later"


def keep_window(win):
    """On close: the window's size, place and maximized state, for the next start."""
    W.review_save(win.store.home, window=W.capture(win))
