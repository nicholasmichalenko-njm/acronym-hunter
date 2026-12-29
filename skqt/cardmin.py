"""4.296.0 (claude/stationkeeper-acronyms-direction.md, "The Decision Card minimized, or the Quick Bar: one at a time"). His
words, 2026-12-22 14:09 MT: "With the quick decison menu when clicking on an item in the acronym process, it overlaps
sometime over the decision card. I need to be able to minimize the decision card out of view and maybe the quick decision
menu only appears if the decision card is minimized. And it disappears when the decision card is expanded."

The line at the right of the Grip Strip puts the Decision Card away (kept on this PC): the page takes its room, and the
Quick Bar shows at each find picked. Show Decision Card, on the Place Line and so never over the page, brings the card back
and the Quick Bar goes. The two never show together.
While it is minimized the card still opens for what the Quick Bar cannot do, for that find only: Edit the find, Pick
letters, a meaning to pick when several are known, several finds picked, words picked to make a term, a read with doubt.
It opens over the page's right side (or where he put it) and the page slides the find clear of it (cardclear); its margin
is not taken back, so the page keeps its size from find to find. Plain Qt; no AI."""
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QHBoxLayout, QToolButton

import diag
from . import design as D

SETTING = "acr_card_min"
BAR = 22                     # room for the page's own scroll bar beside the card
SHOW = "Show Decision Card"
SHOW_TIP = "Brings the Decision Card back; the Quick Bar goes"
MIN = "Minimize"
MIN_TIP = "Minimize the Decision Card: the Quick Bar shows at each find instead"


def on():
    """The Decision Card is minimized on this PC."""
    try:
        import app_gui as A
        return bool((A.load_settings() or {}).get(SETTING))
    except Exception:  # noqa: BLE001  settings unreadable: the card shows
        diag.swallowed()
        return False


def _save(yes):
    try:
        import app_gui as A
        st = A.load_settings() or {}
        st[SETTING] = bool(yes)
        A.save_settings(st)
    except Exception:  # noqa: BLE001
        diag.swallowed()


def hidden(op):
    """The open card is out of view: minimized, and the Quick Bar can stand in for it (or he put this very card away)."""
    f = getattr(op, "bar", None)
    if f is None or not on():
        return False
    if getattr(op, "card_away", None) is f:
        return True
    if getattr(op, "card_peek", None) is f:
        return False
    from . import quickbar as QB
    mid = getattr(f, "middle", None)
    return QB._card(op) is not None and (mid is None or mid.isVisibleTo(f))


def overlay(op):
    """Where the card opens for one find while it is minimized and was never moved: over the page's right side. From the
    view's own width, never its viewport's: the text view's lines wrap beside the card, which changes that."""
    from . import acrmargin as MG
    return (max(0, MG.host(op).width() - MG.width(op) - BAR), 0)


def minimize(op):
    """The line on the Grip Strip."""
    _save(True)
    op.card_away, op.card_peek = getattr(op, "bar", None), None
    diag.activity("acronym_card_minimized")
    return _again(op)


def expand(op):
    """Show Decision Card: back where it was, for every find."""
    _save(False)
    op.card_away = op.card_peek = None
    diag.activity("acronym_card_expanded")
    return _again(op)


def keep_open(op):
    """Pin to the right: the card is open for every find from now on."""
    if on():
        _save(False)
        op.card_away = op.card_peek = None
        follow(op)


def _again(op):
    from . import acrmargin as MG, cardclear as CC
    if on():
        CC.settle(op, glide=False)                       # the page back at its usual place
    follow(op)
    MG.gutter(op, bool(getattr(op, "margin_on", True)))
    MG.place(op)
    CC.room(op)
    if not on():
        CC.clear(op)
    return MG.place(op)


def peek(op):
    """The card shown for this find only (a meaning to pick, a panel opened on it); minimized again at the next find."""
    if not on() or getattr(op, "bar", None) is None:
        return None
    op.card_away, op.card_peek = None, op.bar
    return opened(op)


def opened(op):
    """The card has just come into view over the page: the page slides its find clear of it."""
    from . import acrmargin as MG, cardclear as CC
    if not on() or hidden(op):
        return None
    MG.place(op)
    CC.room(op)
    CC.clear(op)
    return op.bar


# ------------------------------------------------------------------ the two buttons
class MinButton(QToolButton):
    """A short line, as Windows' own Minimize, drawn in code; big enough to hit without aiming."""

    def __init__(self, op):
        super().__init__()
        t = D.tokens()
        self.setFixedSize(30, 24); self.setCursor(Qt.PointingHandCursor); self.setFocusPolicy(Qt.NoFocus)
        self.setToolTip(MIN_TIP); self.setAccessibleName(MIN)
        self.setStyleSheet(f"QToolButton{{border:0;border-radius:5px;background:transparent}}"
                           f"QToolButton:hover{{background:{t['surface2']}}}")
        self.clicked.connect(lambda _c=False: minimize(op))

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setPen(QPen(QColor(D.tokens()["text"]), 2))
        r = QRect(self.rect())
        p.drawLine(r.center().x() - 5, r.center().y() + 3, r.center().x() + 6, r.center().y() + 3)
        p.end()


def install(op, col, where):
    """The Place Line's row in col, with Show Decision Card at its right while the card is minimized."""
    row = QHBoxLayout(); row.setContentsMargins(0, 0, 0, 0); row.setSpacing(D.SPACE["s"])
    row.addWidget(where, 1)
    op.quick = None
    op.b_show_card = D.button(SHOW, "ghost", lambda: expand(op), SHOW_TIP)
    row.addWidget(op.b_show_card, 0, Qt.AlignTop)
    col.addLayout(row)
    op.card_away = op.card_peek = None
    follow(op)


def follow(op):
    b = getattr(op, "b_show_card", None)
    if b is not None:
        b.setVisible(on())
