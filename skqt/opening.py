"""The window shown while Stationkeeper opens (4.30.1; Nicholas 2026-11-13 14:21: opening takes several seconds and looks
like nothing is happening, so people double-click again). It shows as soon as the program starts, before the main
window is built, says the app is opening and that there is no need to click again, and goes when the main window shows.
A small window with no buttons; it reads nothing and writes nothing. Rules only (No AI); nothing leaves the PC.

4.383.0 (D46): the main window builds its pages in one go, so this window stood still and Windows could call it "not
responding". mainwin now calls tick() between pages: the bar moves on and Windows is told the program is alive. No event
is handled there (processEvents would run a page's timers on a window that is half built)."""
import sys
import time

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QProgressBar, QVBoxLayout, QWidget

from . import design as D

TITLE = "Stationkeeper is opening"
SAYS = "This takes a few seconds. There is no need to click again."


EVERY = 0.04                     # seconds: a tick sooner than this after the last one does nothing
ROUND = 1.6                      # seconds for the bar's mark to go from one end to the other
_now = {"win": None, "at": 0.0}


class Bar(QProgressBar):
    """A bar with no end to count to, its mark placed by the clock: it moves each time it is painted, with no timer."""

    def paintEvent(self, _e):
        t, r = D.tokens(), QRectF(self.rect())
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing); p.setPen(Qt.NoPen)
        p.setBrush(QColor(t["border"])); p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        wide = r.width() / 4
        x = (time.monotonic() % ROUND) / ROUND * (r.width() - wide)
        p.setBrush(QColor(t["accent"])); p.drawRoundedRect(QRectF(x, 0, wide, r.height()), r.height() / 2, r.height() / 2)
        p.end()


class Opening(QWidget):
    def __init__(self, version="", icon_path=""):
        super().__init__(None, Qt.SplashScreen | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_ShowWithoutActivating, False)
        t = D.tokens()
        self.setObjectName("opening")
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0)
        box = QFrame(); box.setObjectName("openingBox"); v.addWidget(box)
        box.setStyleSheet(f"QFrame#openingBox{{background:{t['surface']};border:1px solid {t['border_strong']};border-radius:10px;}}")
        bv = QVBoxLayout(box); bv.setContentsMargins(D.SPACE["xl"], D.SPACE["xl"], D.SPACE["xl"], D.SPACE["l"]); bv.setSpacing(D.SPACE["s"])
        top = QHBoxLayout(); top.setSpacing(D.SPACE["m"]); bv.addLayout(top)
        self.pic = QLabel()
        if icon_path:
            pm = QIcon(icon_path).pixmap(40, 40)
            if not pm.isNull():
                self.pic.setPixmap(pm)
        top.addWidget(self.pic, 0, Qt.AlignTop)
        words = QVBoxLayout(); words.setSpacing(2); top.addLayout(words, 1)
        self.title = QLabel(TITLE); self.title.setStyleSheet(f"font-size:{D.TYPE['display'] - 4}pt;font-weight:600;color:{t['text']};background:transparent;")
        self.says = QLabel(SAYS); self.says.setStyleSheet(f"color:{t['muted']};background:transparent;")
        words.addWidget(self.title); words.addWidget(self.says)
        self.bar = Bar(); self.bar.setRange(0, 0); self.bar.setTextVisible(False); self.bar.setFixedHeight(6)
        bv.addSpacing(D.SPACE["s"]); bv.addWidget(self.bar)
        self.ver = QLabel(f"Version {version}" if version else ""); self.ver.setStyleSheet(f"color:{t['faint']};font-size:{D.TYPE['small']}pt;background:transparent;")
        bv.addWidget(self.ver, 0, Qt.AlignRight)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedWidth(460)
        self.adjustSize()

    def center(self, app):
        scr = app.primaryScreen()
        if scr is not None:
            g = scr.availableGeometry()
            self.move(g.center().x() - self.width() // 2, g.center().y() - self.height() // 2)


def show(app, version="", icon_path=""):
    """Show the window now and paint it before the slow part starts. Returns it (None if it could not be shown: the
    app opens all the same)."""
    try:
        w = Opening(version, icon_path)
        w.center(app)
        w.show()
        app.processEvents()
        _now["win"] = w
        return w
    except Exception:  # noqa: BLE001
        return None


def tick():
    """Between two slow steps of the start: the bar moves on, and Windows sees a program that answers."""
    w, at = _now["win"], time.monotonic()
    if w is None or at - _now["at"] < EVERY:
        return False
    _now["at"] = at
    try:
        w.bar.repaint()
        if sys.platform == "win32":
            _alive()
    except Exception:  # noqa: BLE001  the opening window must never stop the start
        _now["win"] = None
        return False
    return True


def _alive():
    """Look at the message queue and take nothing from it: Windows calls a window "not responding" when nobody has looked
    for 5 seconds."""
    import ctypes
    from ctypes import wintypes
    ctypes.windll.user32.PeekMessageW(ctypes.byref(wintypes.MSG()), None, 0, 0, 0)          # 0: PM_NOREMOVE


def done(w):
    """The main window is up: the opening window goes."""
    _now["win"] = None
    try:
        if w is not None:
            w.close(); w.deleteLater()
    except RuntimeError:
        pass
    return None
