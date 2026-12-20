"""The "?" beside each option of Shred's menu and the card it opens (4.113.0; step SM2 of
claude/stationkeeper-shred-one-menu-direction.md, section 2). The card shows while the pointer rests on the "?", stays
open after a click on it, and opens from the keyboard with ? on an option that has the focus (F1 stays the Guide). It
sits over the menu, under its option, as wide as the menu, so it never covers the page. Esc, a second click or a second ?
closes it, and so does any change of the menu. The "?" is a mark, not a command: it does nothing to the shred. The words
are in shredcards.py. Rules only; nothing leaves the PC."""
import html

from PySide6.QtCore import QEvent, QObject, QPoint, Qt
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

import shredcards as SC
from . import design as D

SIZE = 22                                        # the "?" mark, square


class Mark(QLabel):
    """The "?" of one option."""

    def __init__(self, page, key, row):
        super().__init__("?")
        self.page, self.key, self.row = page, key, row
        self.setFixedSize(SIZE, SIZE)
        self.setAlignment(Qt.AlignCenter)
        self.setCursor(Qt.PointingHandCursor)
        self.setObjectName("shredMark")
        t = D.tokens()
        self.setStyleSheet(f"QLabel#shredMark{{color:{t['muted']};border:1px solid {t['border']};border-radius:{SIZE // 2}px;"
                           f"font-weight:600;}} QLabel#shredMark:hover{{color:{t['accent']};border-color:{t['accent']};}}")

    def enterEvent(self, ev):                    # noqa: N802 (Qt's name)
        show(self.page, self.key, pinned=False)
        super().enterEvent(ev)

    def leaveEvent(self, ev):                    # noqa: N802
        c = getattr(self.page, "menu_card", None)
        if c is not None and not c.pinned and c.key == self.key:
            hide(self.page)
        super().leaveEvent(ev)

    def mousePressEvent(self, ev):               # noqa: N802
        if ev.button() == Qt.LeftButton:
            toggle(self.page, self.key)
            ev.accept()
            return
        super().mousePressEvent(ev)


class _Keys(QObject):
    """? on an option that has the focus opens or closes its card."""

    def __init__(self, page, key, parent):
        super().__init__(parent)
        self.page, self.key = page, key

    def eventFilter(self, obj, ev):              # noqa: N802
        if ev.type() == QEvent.KeyPress and ev.text() == "?":
            toggle(self.page, self.key)
            return True
        return False


def attach(page, key, row, button):
    """The "?" for one option: returned to sit at the end of its row; ? on the option's button opens its card."""
    m = Mark(page, key, row)
    m.setAccessibleName("What " + button.text().replace("&&", "&") + " is for")
    m.setToolTip("")
    button.installEventFilter(_Keys(page, key, button))
    return m


def _frame(page):
    c = getattr(page, "menu_card", None)
    if c is None:
        c = page.menu_card = QFrame(page.menu_scroll)
        c.setObjectName("shredCard")
        c.setAttribute(Qt.WA_TransparentForMouseEvents, False)
        lay = QVBoxLayout(c); lay.setContentsMargins(10, 8, 10, 10); lay.setSpacing(4)
        c.title = QLabel(); c.title.setWordWrap(True); lay.addWidget(c.title)
        c.body = QLabel(); c.body.setWordWrap(True); c.body.setTextFormat(Qt.RichText); lay.addWidget(c.body)
        c.key, c.pinned = "", False
        c.hide()
    t = D.tokens()
    c.setStyleSheet(f"QFrame#shredCard{{background:{t['surface']};border:1px solid {t['border_strong']};border-radius:8px;}}"
                    f"QFrame#shredCard QLabel{{color:{t['text']};background:transparent;border:none;}}")
    c.title.setStyleSheet("font-weight:600;")
    return c


def show(page, key, pinned=False):
    """The card for one option, over the menu under its option. Returns the card, or None when the option has none."""
    rows = SC.lines(key)
    k = __import__("skqt.shredmenu", fromlist=["x"]).key_of(key)
    if rows and k:                                    # 4.256.0 (H3): the key he set for it
        rows = list(rows) + [("Key", k)]
    f = getattr(page, "sel_bar", None)
    row = (getattr(f, "rows", None) or {}).get(key) if f is not None else None
    if not rows or row is None:
        return None
    c = _frame(page)
    words = (getattr(f, "options", {}).get(key).text() if getattr(f, "options", {}).get(key) is not None else key).replace("&&", "&")
    c.title.setText(words)
    c.body.setText("<br>".join(f"<b>{html.escape(n)}:</b> {html.escape(t)}" for n, t in rows))
    c.key, c.pinned = key, bool(pinned)
    sc = page.menu_scroll
    wdt = max(160, sc.width() - 12)
    c.setFixedWidth(wdt)
    lay = c.layout()                                  # the wrapped words' height at this width (sizeHint alone cuts the last line)
    h = lay.heightForWidth(wdt) if lay.hasHeightForWidth() else c.sizeHint().height()
    h = max(h, c.sizeHint().height()) + 2
    c.setFixedHeight(h)
    top = row.mapTo(sc, QPoint(0, row.height())).y() + 2
    if top + h > sc.height():                         # no room under the option: above it
        top = max(0, row.mapTo(sc, QPoint(0, 0)).y() - h - 2)
    c.move(6, top)
    c.raise_(); c.show()
    return c


def hide(page):
    c = getattr(page, "menu_card", None)
    if c is not None and c.isVisible():
        c.hide(); c.pinned = False; c.key = ""
        return True
    return False


def toggle(page, key):
    """A click on the "?" or ? on its option: the card stays open; again, it closes."""
    c = getattr(page, "menu_card", None)
    if c is not None and c.isVisible() and c.key == key and c.pinned:
        return not hide(page)
    return show(page, key, pinned=True) is not None


def shown(page):
    """The option whose card is open, or ""."""
    c = getattr(page, "menu_card", None)
    return c.key if c is not None and c.isVisible() else ""
