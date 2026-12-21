"""4.258.0 (AM1; claude/stationkeeper-acronyms-direction.md, his comments C24 and C25 of 2026-12-16): the left menu's width.
Its right edge drags it wider or narrower (LEAST to MOST px), and the button at its top collapses it to its icons, each
name on hover, and opens it again. Both are kept on this PC for the next start (settings rail_width, rail_mini)."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QToolButton, QWidget

import diag
from . import design as D
from . import railicons as RI

WIDTH, LEAST, MOST, MINI = 232, 184, 360, 60      # the usual width, the least the names fit in, the most, collapsed
GRIP = 5


class Grip(QWidget):
    """The menu's right edge: drag it to make the menu wider or narrower."""

    def __init__(self, host):
        super().__init__()
        self.host = host
        self.setObjectName("railGrip"); self.setFixedWidth(GRIP); self.setCursor(Qt.SizeHorCursor)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setToolTip("Drag to make the menu wider or narrower")
        D.themed(self, lambda t: f"QWidget#railGrip{{background:{t['rail']};}}QWidget#railGrip:hover{{background:{t['rail_sel_bar']};}}")
        self._from = None

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._from = (e.globalPosition().x(), self.host.rail_col.width())
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self._from is not None:
            x0, w0 = self._from
            set_width(self.host, int(round(w0 + e.globalPosition().x() - x0)), save=False)
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if self._from is not None:
            self.mouseMoveEvent(e)
            self._from = None
            keep(rail_width=self.host.rail_col.width())
        super().mouseReleaseEvent(e)


def keep(**kv):
    try:
        from .modes import save
        save(**kv)
    except Exception:  # noqa: BLE001  the menu's width is never worth stopping for
        diag.swallowed()


def install(w, rail, scroll, col, row):
    """Called once the menu is built: the collapse button above the menu, the drag handle on its right edge, and the
    width and collapse kept from last time."""
    w.rail_box, w.rail_scroll, w.rail_col = rail, scroll, col
    w.rail_mini = False
    top = QWidget(); top.setObjectName("railbox"); h = QHBoxLayout(top); h.setContentsMargins(D.SPACE["s"], 0, D.SPACE["s"], 0)
    w.rail_fold = QToolButton(); w.rail_fold.setObjectName("railFold"); w.rail_fold.setAutoRaise(True)
    w.rail_fold.setCursor(Qt.PointingHandCursor); w.rail_fold.setFixedSize(28, 24)
    w.rail_fold.setStyleSheet("QToolButton#railFold{border:none;border-radius:4px;background:transparent;}"
                              "QToolButton#railFold:hover{background:rgba(255,255,255,0.08);}")
    w.rail_fold.clicked.connect(lambda: set_mini(w, not w.rail_mini))
    w.rail_fold_row = h
    h.addStretch(1); h.addWidget(w.rail_fold)
    col.layout().insertWidget(1, top)                 # under the logos, above the effort
    w.rail_grip = Grip(w)
    row.insertWidget(row.indexOf(col) + 1, w.rail_grip)
    from .modes import settings
    st = settings() or {}
    try:
        w.rail_width = max(LEAST, min(MOST, int(st.get("rail_width") or WIDTH)))
    except (TypeError, ValueError):
        w.rail_width = WIDTH
    set_mini(w, bool(st.get("rail_mini")), save=False)


def set_width(w, width, save=True):
    """The menu at this width, within LEAST and MOST (a collapsed menu stays at MINI)."""
    width = max(LEAST, min(MOST, int(width)))
    if not w.rail_mini:
        w.rail_width = width
        _size(w, width)
    if save:
        keep(rail_width=width)
    return width


def _size(w, width):
    w.rail_col.setFixedWidth(width); w.rail_scroll.setFixedWidth(width); w.rail_box.setFixedWidth(width - 2)
    m = getattr(w, "rail_marker", None)
    if m is not None:
        m.follow()


def set_mini(w, on, save=True):
    """Collapsed: only the icons, each name on hover; opened: the names, at the width last dragged to."""
    t = D.tokens()
    w.rail_mini = bool(on)
    for b in w.step_btns.values():
        b.set_mini(w.rail_mini)
    for h in getattr(w, "group_heads", {}).values():
        if h is not None:
            h.setProperty("mini", w.rail_mini)
            h.setVisible(not w.rail_mini and h.property("wanted") is not False)
    w.rail_hint.setVisible(not w.rail_mini)
    w.rail_brand.setVisible(not w.rail_mini)
    for x in (w.rail_footer.word, w.rail_footer.sub):
        x.setVisible(not w.rail_mini)
    w.rail_effort.set_mini(w.rail_mini)
    w.rail_grip.setVisible(not w.rail_mini)
    w.rail_fold.setIcon(RI.icon("unfold" if w.rail_mini else "fold", t["rail_text"], t["rail_active_text"], size=16))
    w.rail_fold.setToolTip("Show the menu names" if w.rail_mini else "Show only icons")
    w.rail_fold_row.setAlignment(w.rail_fold, Qt.AlignHCenter if w.rail_mini else Qt.AlignRight)
    _size(w, MINI if w.rail_mini else w.rail_width)
    if save:
        keep(rail_mini=w.rail_mini)
    return w.rail_mini
