"""The type tag before a term (4.168.3, VS1; Nicholas 2026-12-09 11:16 MT: "there needs to be a visual difference between
items identified as acronyms abbs and units and those with or without a definition"; cards T20 "A small letter tag" and
T21 "Hollow until defined").

AC, AB, UN or SY before the term, the full word as its hover text; a term with no type yet has no tag. With a definition
the tag is filled; without one it is an outline. The difference is a shape, never a color alone, and status colors stay
as they are. The term's cell keeps the term as its text (search, copy and the tests read it); the tag is drawn by the
column's delegate from two values kept on the cell (TAG, FILLED). Plain Qt; no AI."""
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import QStyle, QStyledItemDelegate, QStyleOptionViewItem

from . import design as D

TAGS = {"acronym": "AC", "abbreviation": "AB", "unit": "UN", "symbol": "SY"}
WORDS = {"AC": "Acronym", "AB": "Abbreviation", "UN": "Unit", "SY": "Symbol"}
TAG, FILLED = Qt.UserRole + 41, Qt.UserRole + 42
NODEF = "no definition yet"
GAP = 6


def tag_of(kind):
    """Acronym, Acronym (Candidate), unit -> AC, AC, UN; anything else has no tag."""
    w = str(kind or "").strip().split(" ")[0].casefold()
    return TAGS.get(w, "")


def tip(kind, defined):
    word = WORDS.get(tag_of(kind), "")
    if defined:
        return word
    return f"{word}, {NODEF}" if word else NODEF[0].upper() + NODEF[1:]


def colors(filled, dark=None):
    """(letters, ground) of a filled tag; (outline and letters, the cell behind) of an outlined one."""
    t = (D.DARK if dark else D.LIGHT) if dark is not None else D.tokens()
    return (t["surface"], t["head"]) if filled else (t["head"], t["surface"])


def _lum(c):
    c = QColor(c)
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(c.redF()) + 0.7152 * f(c.greenF()) + 0.0722 * f(c.blueF())


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _font(font):
    f = QFont(font); f.setBold(True)
    if f.pointSizeF() > 0:
        f.setPointSizeF(max(6.5, f.pointSizeF() * 0.8))
    return f


def width(font):
    """The room a tag takes before the term, its gap included (it follows the font, so 150% scaling keeps it whole)."""
    return QFontMetrics(_font(font)).horizontalAdvance("AB") + 10 + GAP


def paint(p, rect, text, filled):
    """One tag in rect: filled, or an outline. The same on a selected row (the selection is a light tint)."""
    if not text:
        return
    a, b = colors(filled)
    p.save()
    p.setRenderHint(QPainter.Antialiasing, True)
    f = _font(p.font()); p.setFont(f)
    fm = QFontMetrics(f)
    w, h = fm.horizontalAdvance("AB") + 10, min(rect.height() - 2, fm.height() + 2)
    r = QRect(rect.left(), rect.top() + (rect.height() - h) // 2, w, h)
    edge = QColor(b if filled else a)
    p.setPen(QPen(edge, 1.4))
    p.setBrush(edge if filled else Qt.NoBrush)
    p.drawRoundedRect(r.adjusted(1, 1, -1, -1), 3, 3)
    p.setPen(QColor(a))
    p.drawText(r, Qt.AlignCenter, text)
    p.restore()


def mark(item, kind, defined):
    """The tag's values and hover text on a term's cell."""
    t = tag_of(kind)
    item.setData(TAG, t)
    item.setData(FILLED, bool(defined))
    word = tip(kind, defined)
    if word:
        item.setToolTip(word)
    return t


class TagDelegate(QStyledItemDelegate):
    """Draws the cell as it is, moved right by the tag's width, with the tag before it. A cell with no tag keeps the
    room, so the terms stay in one line down the column."""

    def paint(self, painter, option, index):
        tag = index.data(TAG)
        if tag is None:
            return super().paint(painter, option, index)
        option = QStyleOptionViewItem(option)        # a copy: the view's own option is left as it was
        w = width(option.font)
        self.initStyleOption(option, index)
        style = option.widget.style() if option.widget is not None else None
        if style is not None:                        # the row's ground first, across the whole cell
            style.drawPrimitive(QStyle.PE_PanelItemViewItem, option, painter, option.widget)
        if tag:
            paint(painter, option.rect.adjusted(4, 0, 0, 0), tag, bool(index.data(FILLED)))
        option.rect = option.rect.adjusted(w + 4, 0, 0, 0)
        super().paint(painter, option, index)

    def sizeHint(self, option, index):
        s = super().sizeHint(option, index)
        s.setWidth(s.width() + width(option.font) + 4)
        return s
