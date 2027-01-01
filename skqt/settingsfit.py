"""Settings in a narrow window (4.378.0): at Size 150% the cards ran past the right edge and the page scrolled sideways.

keep(scroll) -> the section's cards fit its width from now on: a card's buttons go under its title when they do not fit
beside it, a form's field goes under its label, a drop-down gets narrower, a long check box takes a second line, and a folder's
path may break after a slash. With room again, all of it is as it was. Plain Qt; nothing leaves the PC."""
import re

from PySide6.QtCore import QCoreApplication, QEvent, QObject, Qt, QTimer
from PySide6.QtGui import Qt as GuiQt
from PySide6.QtWidgets import QBoxLayout, QCheckBox, QComboBox, QFormLayout, QGridLayout, QLabel, QLineEdit, QWidget

from . import design as D
from .namewrap import BREAK

NARROW = 420                                               # where a folder's Browse goes under its box
LEAST = 110                                                # how narrow a drop-down may get


class _Keep(QObject):
    def __init__(self, scroll):
        super().__init__(scroll)
        self.scroll, self.wide = scroll, -1
        self.soon = QTimer(self, singleShot=True, interval=0, timeout=self.fit)
        scroll.viewport().installEventFilter(self); scroll.widget().installEventFilter(self)

    def eventFilter(self, obj, ev):
        if ev.type() in (QEvent.Resize, QEvent.Show) and self.scroll.viewport().width() != self.wide:
            self.soon.start()
        elif ev.type() == QEvent.LayoutRequest and obj is self.scroll.widget() and self.wide > 0:      # new words on a card
            self.paths(obj)
        return False

    def paths(self, page):
        for x in page.findChildren(QLabel):
            _path(x, (self.wide - 2 * D.SPACE["l"]) // 2)

    def fit(self):
        self.wide = self.scroll.viewport().width()
        page = self.scroll.widget()
        side = D.SPACE["l"] if self.wide < 420 else D.SPACE["xl"]
        page.layout().setContentsMargins(side, D.SPACE["l"], side, D.SPACE["l"])
        room = self.wide - 2 * side - 2
        for c in page.findChildren(QComboBox):
            if c.property("least") is None:
                c.setProperty("least", c.minimumWidth())
            c.setMinimumWidth(max(LEAST, min(c.property("least"), room - 160)))
        for f in page.findChildren(QFormLayout):
            f.setRowWrapPolicy(QFormLayout.WrapLongRows)
        for row in page.findChildren(QBoxLayout, "narrowUnder"):      # 4.379.0 (D117, 3): a folder's box and Browse under it
            row.setDirection(QBoxLayout.TopToBottom if room < NARROW else QBoxLayout.LeftToRight)
            box = row.itemAt(0).widget()
            if isinstance(box, QLineEdit):                   # wide enough that its form puts it under its label
                box.setMinimumWidth(max(0, min(250, room - 2 * D.SPACE["l"])) if room < NARROW else 0)
        self.paths(page)
        for card in page.findChildren(D.Card):
            _head(card, room)
        cols = {g.itemAt(i).widget(): g.columnCount() for g in page.findChildren(QGridLayout) for i in range(g.count())}
        for b in page.findChildren(QCheckBox):
            _lines(b, (room - 2 * D.SPACE["l"]) // cols.get(b, 1) - (D.SPACE["l"] if b in cols else 0))
        for x in reversed(page.findChildren(QWidget)):       # the innermost first, so the new widths count now, not one look later
            if x.layout() is not None:
                x.layout().activate()
        page.layout().activate(); QCoreApplication.sendEvent(self.scroll, QEvent(QEvent.LayoutRequest))


def _head(card, room):
    """The card's buttons beside its title, or under it."""
    acts, title = getattr(card, "acts", None), getattr(card, "title", None)
    if acts is None or title is None or card.head is None:
        return
    v = card.head.layout(); h = v.itemAt(0).layout(); m = v.contentsMargins()
    under = title.sizeHint().width() + h.spacing() + acts.minimumSizeHint().width() + m.left() + m.right() + 2 > room
    if under == bool(card.property("under")):
        return
    card.setProperty("under", under)
    if under:
        h.removeWidget(acts); v.insertWidget(1, acts)
    else:
        v.removeWidget(acts); h.addWidget(acts, 0, Qt.AlignTop)


def _path(x, room):
    """A path is one long word, which holds a card wide: where it is long for the window, a line may end after a slash, and
    anywhere in a very long name. Nothing is drawn there."""
    words = x.text()
    if not x.wordWrap() or not ("/" in words or "\\" in words) or GuiQt.mightBeRichText(words):
        return
    whole, wide = words.replace(BREAK, ""), x.fontMetrics().horizontalAdvance

    def broken(m):
        if wide(m.group(0)) <= room or not ("/" in m.group(0) or "\\" in m.group(0)):
            return m.group(0)
        return BREAK.join(p if wide(p) <= room else BREAK.join(p) for p in re.split(r"(?<=[\\/])", m.group(0)) if p)
    whole = re.sub(r"\S+", broken, whole)
    if whole != words:
        x.setText(whole)


def _lines(box, room):
    """A check box's words on as many lines as they need."""
    whole = " ".join(box.text().split())
    if not whole or box.parentWidget() is None:
        return
    fm, room = box.fontMetrics(), room - 30                # the box itself and its gap
    out = [""]
    for w in whole.split(" "):
        more = f"{out[-1]} {w}".strip()
        if out[-1] and fm.horizontalAdvance(more) > room:
            out.append(w)
        else:
            out[-1] = more
    if "\n".join(out) != box.text():
        box.setText("\n".join(out))


def keep(scroll):
    scroll.fits = _Keep(scroll)
    return scroll.fits
