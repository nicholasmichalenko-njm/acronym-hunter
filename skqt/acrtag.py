"""The type tag before a term (4.168.3, VS1; Nicholas 2026-12-09 11:16 MT: "there needs to be a visual difference between
items identified as acronyms abbs and units and those with or without a definition"; cards T20 "A small letter tag" and
T21 "Hollow until defined").

Acro, Abb, Unit or Sym before the term (AC, AB, UN, SY until 4.169.0), the full word as its hover text; a term with no type yet has no tag. With a definition
the tag is filled; without one it is an outline. The difference is a shape, never a color alone, and status colors stay
as they are. The term's cell keeps the term as its text (search, copy and the tests read it); the tag is drawn by the
column's delegate from two values kept on the cell (TAG, FILLED). Plain Qt; no AI."""
from PySide6.QtCore import QRect, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import QApplication, QGraphicsItem, QStyle, QStyledItemDelegate, QStyleOptionViewItem, QHBoxLayout, QWidget

from . import design as D

# 4.169.0 (his words 2026-12-09 17:18 MT: "The little labels like AC are good but they should be Acro, Abb, Unit, Sym")
TAGS = {"acronym": "Acro", "abbreviation": "Abb", "unit": "Unit", "symbol": "Sym"}
WORDS = {"Acro": "Acronym", "Abb": "Abbreviation", "Unit": "Unit", "Sym": "Symbol"}
WIDEST = "Acro"                      # every tag takes the room of the widest, so the terms stay in one line
TAG, FILLED = Qt.UserRole + 41, Qt.UserRole + 42
NODEF = "no definition yet"
GAP = 6


def tag_of(kind):
    """Acronym, Acronym (Candidate), unit -> Acro, Acro, Unit; anything else has no tag."""
    w = str(kind or "").strip().split(" ")[0].casefold()
    return TAGS.get(w, "")


def tip(kind, defined):
    word = WORDS.get(tag_of(kind), "")
    if defined:
        return word
    return f"{word}, {NODEF}" if word else NODEF[0].upper() + NODEF[1:]


# 4.213.0 (AM4, C35, his words 2026-12-16 18:24 MT: "Color code these types identifiers"): each type its own colour,
# (light, dark). The shape still says filled or not; the colour says the type.
TYPE_COLORS = {"Acro": ("#1F5FAD", "#5B9BEB"), "Abb": ("#0F766E", "#2DD4BF"), "Unit": ("#B45309", "#FBBF24"),
               "Sym": ("#7E22CE", "#C59AF5")}


def _dark(dark):
    return D.tokens() is D.DARK if dark is None else bool(dark)


def edge(text, filled=True, dark=None):
    """The type's colour (the ground of a filled tag, the outline of an empty one); the head colour for no type."""
    t = (D.DARK if dark else D.LIGHT) if dark is not None else D.tokens()
    pair = TYPE_COLORS.get(text)
    return pair[1 if _dark(dark) else 0] if pair else t["head"]


def colors(filled, dark=None, text=None):
    """(letters, ground) of a filled tag; (letters, the cell behind) of an outlined one, whose outline is edge()."""
    t = (D.DARK if dark else D.LIGHT) if dark is not None else D.tokens()
    if filled:
        return t["surface"], edge(text, True, dark)
    return t["head"], t["surface"]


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
    return QFontMetrics(_font(font)).horizontalAdvance(WIDEST) + 10 + GAP


def paint(p, rect, text, filled, dark=None):
    """One tag in rect: filled, or an outline. The same on a selected row (the selection is a light tint). dark=False
    draws it in the light colors whatever the theme (on a page, which is white)."""
    if not text:
        return
    a, b = colors(filled, dark, text)
    p.save()
    p.setRenderHint(QPainter.Antialiasing, True)
    f = _font(p.font()); p.setFont(f)
    fm = QFontMetrics(f)
    w, h = fm.horizontalAdvance(WIDEST) + 10, min(rect.height() - 2, fm.height() + 2)
    r = QRect(rect.left(), rect.top() + (rect.height() - h) // 2, w, h)
    edge = QColor(globals()["edge"](text, filled, dark))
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

    def tag(self, index):
        """(the tag or None for a cell with none, filled)."""
        return index.data(TAG), bool(index.data(FILLED))

    def paint(self, painter, option, index):
        tag, filled = self.tag(index)
        if tag is None:
            return super().paint(painter, option, index)
        option = QStyleOptionViewItem(option)        # a copy: the view's own option is left as it was
        w = width(option.font)
        self.initStyleOption(option, index)
        style = option.widget.style() if option.widget is not None else None
        if style is not None:                        # the row's ground first, across the whole cell
            style.drawPrimitive(QStyle.PE_PanelItemViewItem, option, painter, option.widget)
        if tag:
            paint(painter, option.rect.adjusted(4, 0, 0, 0), tag, filled)
        option.rect = option.rect.adjusted(w + 4, 0, 0, 0)
        super().paint(painter, option, index)

    def sizeHint(self, option, index):
        s = super().sizeHint(option, index)
        s.setWidth(s.width() + width(option.font) + 4)
        return s


class TermTags(TagDelegate):
    """The same tag on a table whose cells hold only the term (Decide's list): look(term) -> (type, defined), or None
    for a row that is not a term."""

    def __init__(self, look, parent=None):
        super().__init__(parent)
        self.look = look

    def tag(self, index):
        got = self.look(str(index.data(Qt.DisplayRole) or ""))
        return (None, False) if got is None else (tag_of(got[0]), bool(got[1]))


def of_find(session):
    """look for a scan's finds: the type the find has, and filled once it has a definition (the list's, or one picked)."""
    def look(term):
        d = (getattr(session(), "results", None) or {}).get(term) if session() is not None else None
        if d is None:
            return None
        L = getattr(session(), "effort", None)
        row = (L.rows.get(term) if L is not None else None) or {}
        dfn = str(row.get("Definition") or d.get("selected_definition") or "").strip()
        return d.get("category", ""), bool(dfn) and not dfn.startswith(("[", "MULTIPLE"))
    return look


class BoxTag(QGraphicsItem):
    """4.168.3 (VS1 on the preview; card T20: "in the list and on the preview box"): the same tag at the top left corner
    of a find's box on a page or picture, just above it. It keeps its size at every zoom and takes no click, so the
    box under it is picked as before. On a white plate, so it reads on any page."""

    def __init__(self, term, text, filled, x, y):
        super().__init__()
        self.term, self.text, self.filled = term, text, bool(filled)
        self.setFlag(QGraphicsItem.ItemIgnoresTransformations, True)
        self.setAcceptedMouseButtons(Qt.NoButton)
        self.setPos(x, y)
        self.setZValue(7)
        self.setToolTip(tip(WORDS.get(text, ""), filled))
        fm = QFontMetrics(_font(QApplication.font()))
        self._w, self._h = fm.horizontalAdvance(WIDEST) + 8, fm.height()

    def boundingRect(self):
        return QRectF(0, -self._h - 1, self._w, self._h)

    def paint(self, p, _option, _widget=None):
        r = self.boundingRect()
        p.fillRect(r, QColor(D.LIGHT["surface"]))            # a page is white in either theme
        f = QApplication.font(); f.setPointSizeF(max(6.0, f.pointSizeF() * 0.85)) if f.pointSizeF() > 0 else None
        p.setFont(f)
        paint(p, r.toRect(), self.text, self.filled, dark=False)


def box_tags(scene, old, boxes, look):
    """The tags of a page's boxes, drawn again: old ones leave the scene; boxes is [(box, term)]; look as of_find."""
    for it in old or []:
        if it.scene() is scene:
            scene.removeItem(it)
    out = []
    for (x0, y0, _x1, _y1), term in boxes:
        got = look(term)
        text = tag_of(got[0]) if got else ""
        if text and term not in {t.term for t in out if abs(t.pos().x() - (x0 - 3)) < 1 and abs(t.pos().y() - (y0 - 3)) < 1}:
            it = BoxTag(term, text, got[1], x0 - 3, y0 - 3)
            scene.addItem(it); out.append(it)
    return out


class Swatch(QWidget):
    """One tag drawn by itself, for the legend: exactly what the list and the page draw."""

    def __init__(self, text, filled):
        super().__init__()
        self.text, self.filled = text, bool(filled)
        fm = QFontMetrics(_font(self.font()))
        self.setFixedSize(fm.horizontalAdvance(WIDEST) + 10, fm.height() + 4)

    def paintEvent(self, _e):
        p = QPainter(self)
        paint(p, self.rect(), self.text, self.filled)
        p.end()


LEGEND = [(t, True, WORDS[t]) for t in TAGS.values()] + [("Abb", True, "filled: it has a definition"),
                                                         ("Abb", False, "outline: no definition yet")]


def legend(row):
    """4.169.0 (his words 17:18 MT: "there needs to be an accurate legend for what they mean and the what the colors
    filled in and not mean up across the top"): each tag with its word, then filled and outline, added to a row.
    Returns the widgets (tag, words, tag, words...)."""
    out = []
    for text, filled, words in LEGEND:
        sw = Swatch(text, filled); lab = D.label(words, "muted", wrap=False)
        pair = QWidget(); h = QHBoxLayout(pair); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(4)   # a tag never parts from its word when the line wraps
        h.addWidget(sw); h.addWidget(lab); h.addStretch(1)
        row.addWidget(pair)
        out += [sw, lab]
    return out
