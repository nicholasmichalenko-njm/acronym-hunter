"""CS-A (4.282.0; claude/stationkeeper-acronyms-direction.md, "The decision card built for speed"; his card CS-Q1 of
2026-12-21 17:25 MT: "A: a row per kind, icons, color"): the line icons on the acronym decision card's tiles and on the
quick bar under a find. Drawn here as plain lines on a 24 by 24 grid, as the menu's are (railicons): no picture files,
no emoji, nothing fetched. Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

SIZE = 18
SCALE = 3


def _ring(p):
    p.drawEllipse(QPointF(12, 12), 8, 8)


def add(p):           # Add to effort list: a plus
    p.drawLine(QPointF(12, 4), QPointF(12, 20)); p.drawLine(QPointF(4, 12), QPointF(20, 12))


def review(p):        # Author review: a person with a question
    p.drawEllipse(QPointF(9, 8), 3.5, 3.5)
    path = QPainterPath(QPointF(3, 20)); path.cubicTo(3, 13, 15, 13, 15, 20); p.drawPath(path)
    path = QPainterPath(QPointF(17, 5)); path.cubicTo(17, 2, 22, 2, 22, 5); path.cubicTo(22, 7, 19.5, 7.5, 19.5, 10)
    p.drawPath(path); p.drawPoint(QPointF(19.5, 13))


def effort(p):        # Not a term in this effort: a folder crossed
    path = QPainterPath(QPointF(3, 7)); path.lineTo(9, 7); path.lineTo(11, 9); path.lineTo(21, 9)
    path.lineTo(21, 19); path.lineTo(3, 19); path.closeSubpath(); p.drawPath(path)
    p.drawLine(QPointF(9, 11), QPointF(15, 17)); p.drawLine(QPointF(15, 11), QPointF(9, 17))


def doc(p):           # This document: a page crossed
    path = QPainterPath(QPointF(5, 3)); path.lineTo(15, 3); path.lineTo(19, 7); path.lineTo(19, 21); path.lineTo(5, 21)
    path.closeSubpath(); p.drawPath(path)
    p.drawLine(QPointF(9, 10), QPointF(15, 16)); p.drawLine(QPointF(15, 10), QPointF(9, 16))


def page(p):          # This page only: a page with one line marked
    p.drawRoundedRect(QRectF(5, 3, 14, 18), 1.5, 1.5)
    p.drawLine(QPointF(8, 8), QPointF(16, 8)); p.drawLine(QPointF(8, 16), QPointF(16, 16))
    p.drawRect(QRectF(7.5, 10.5, 9, 3))


def inword(p):        # Part of a word: a short bar inside a long one
    p.drawRoundedRect(QRectF(3, 8, 18, 8), 2, 2)
    p.drawLine(QPointF(9, 12), QPointF(13, 12))


def misread(p):       # Misread: an eye with a slash
    path = QPainterPath(QPointF(3, 12)); path.cubicTo(7, 5, 17, 5, 21, 12); path.cubicTo(17, 19, 7, 19, 3, 12)
    p.drawPath(path); p.drawEllipse(QPointF(12, 12), 2.6, 2.6)
    p.drawLine(QPointF(5, 20), QPointF(19, 4))


def nottext(p):       # Not text: lines and marks, no letters
    p.drawLine(QPointF(4, 6), QPointF(20, 6)); p.drawLine(QPointF(4, 18), QPointF(20, 18))
    path = QPainterPath(QPointF(4, 12)); path.cubicTo(8, 8, 10, 16, 14, 12); path.cubicTo(16, 10, 18, 11, 20, 12)
    p.drawPath(path)


def ordinary(p):      # Ordinary word: a speech line
    path = QPainterPath(QPointF(4, 5)); path.lineTo(20, 5); path.lineTo(20, 16); path.lineTo(10, 16); path.lineTo(6, 20)
    path.lineTo(6, 16); path.lineTo(4, 16); path.closeSubpath(); p.drawPath(path)
    p.drawLine(QPointF(8, 9), QPointF(16, 9)); p.drawLine(QPointF(8, 12), QPointF(14, 12))


def excl_effort(p):   # Exclusion list: this effort: a list with a no sign
    for y in (6, 11, 16):
        p.drawLine(QPointF(3, y), QPointF(11, y))
    p.drawEllipse(QPointF(17, 15), 4.5, 4.5); p.drawLine(QPointF(14, 18), QPointF(20, 12))


def excl_every(p):    # every effort: a list with a no sign and a ring round it
    for y in (5, 10, 15):
        p.drawLine(QPointF(3, y), QPointF(10, y))
    p.drawEllipse(QPointF(16, 15), 4.5, 4.5); p.drawLine(QPointF(13, 18), QPointF(19, 12))
    p.drawLine(QPointF(14, 4), QPointF(22, 4)); p.drawLine(QPointF(18, 1.5), QPointF(18, 7))


def excl_only(p):     # only as one meaning: a no sign over one line of two
    p.drawLine(QPointF(3, 7), QPointF(12, 7)); p.drawLine(QPointF(3, 17), QPointF(12, 17))
    p.drawEllipse(QPointF(17, 7), 4, 4); p.drawLine(QPointF(14.2, 9.8), QPointF(19.8, 4.2))


def edit(p):          # Edit the find: a pencil
    path = QPainterPath(QPointF(15, 4)); path.lineTo(20, 9); path.lineTo(9, 20); path.lineTo(4, 20); path.lineTo(4, 15)
    path.closeSubpath(); p.drawPath(path); p.drawLine(QPointF(13, 6), QPointF(18, 11))


def pick(p):          # Pick letters: a box around some letters
    p.drawRect(QRectF(8, 6, 9, 12))
    for x in (4, 12.5, 20):
        p.drawLine(QPointF(x, 10), QPointF(x, 14))


def redraw(p):        # Redraw box: a box half drawn, with the pointer's cross at its corner
    path = QPainterPath(QPointF(16, 5)); path.lineTo(4, 5); path.lineTo(4, 17); path.lineTo(11, 17); p.drawPath(path)
    p.drawLine(QPointF(18, 12), QPointF(18, 22)); p.drawLine(QPointF(13, 17), QPointF(23, 17))


def plural(p):        # Plural of: two pages, one behind
    p.drawRoundedRect(QRectF(8, 3, 12, 14), 1.5, 1.5)
    path = QPainterPath(QPointF(8, 7)); path.lineTo(4, 7); path.lineTo(4, 21); path.lineTo(16, 21); path.lineTo(16, 17)
    p.drawPath(path)


def form(p):          # A form of: two circles joined
    p.drawEllipse(QPointF(8, 12), 4.5, 4.5); p.drawEllipse(QPointF(16, 12), 4.5, 4.5)


def wrong(p):         # Wrong form of: arrows each way
    p.drawLine(QPointF(4, 8), QPointF(19, 8)); p.drawLine(QPointF(15, 4), QPointF(19, 8)); p.drawLine(QPointF(15, 12), QPointF(19, 8))
    p.drawLine(QPointF(5, 16), QPointF(20, 16)); p.drawLine(QPointF(9, 12), QPointF(5, 16)); p.drawLine(QPointF(9, 20), QPointF(5, 16))


def spell(p):         # Misspelling of: a check under letters
    p.drawLine(QPointF(4, 13), QPointF(9, 18)); p.drawLine(QPointF(9, 18), QPointF(20, 6))


def fixonly(p):       # Fix only: a pencil over a line
    p.drawLine(QPointF(4, 20), QPointF(20, 20))
    path = QPainterPath(QPointF(14, 4)); path.lineTo(18, 8); path.lineTo(9, 17); path.lineTo(5, 17); path.lineTo(5, 13)
    path.closeSubpath(); p.drawPath(path)


def notterm(p):       # Not a term (in Edit the find): a ring crossed
    _ring(p); p.drawLine(QPointF(6.5, 17.5), QPointF(17.5, 6.5))


def takeoff(p):       # Take the mark off: a tag with a minus
    path = QPainterPath(QPointF(3, 5)); path.lineTo(12, 5); path.lineTo(20, 12); path.lineTo(12, 19); path.lineTo(3, 19)
    path.closeSubpath(); p.drawPath(path); p.drawLine(QPointF(7, 12), QPointF(13, 12))


DRAW = {f.__name__: f for f in (add, review, effort, doc, page, inword, misread, nottext, ordinary, excl_effort, excl_every,
                                excl_only, edit, pick, redraw, plural, form, wrong, spell, fixonly, notterm, takeoff)}


def pixmap(key, color, size=SIZE):
    px = size * SCALE
    pm = QPixmap(px, px); pm.setDevicePixelRatio(SCALE); pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size / 24.0, size / 24.0)
    pen = QPen(QColor(color)); pen.setWidthF(1.8); pen.setCapStyle(Qt.RoundCap); pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen); p.setBrush(Qt.NoBrush)
    DRAW.get(key, _ring)(p)
    p.end()
    return pm


def icon(key, color, greyed, size=SIZE):
    """The icon in its kind's color, and greyed when the choice does not apply to this find."""
    ic = QIcon()
    for st in (QIcon.Off, QIcon.On):
        ic.addPixmap(pixmap(key, color, size), QIcon.Normal, st)
        ic.addPixmap(pixmap(key, color, size), QIcon.Active, st)
        ic.addPixmap(pixmap(key, greyed, size), QIcon.Disabled, st)
    return ic
