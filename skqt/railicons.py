"""4.258.0 (AM1; claude/stationkeeper-acronyms-direction.md, his comments C25 and C31 of 2026-12-16): an icon for every menu
entry, drawn here as plain lines in the menu's own colors (no picture files, no emoji, nothing fetched). Each drawing
works on a 24 by 24 grid; icon() turns one into a QIcon with its colors for rest, picked and greyed."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

SIZE = 18          # the icon beside a name, in px
SCALE = 3          # drawn this many times larger, so it stays sharp at any Size setting


def _page(p, x=5, y=3, w=14, h=18, fold=4):
    path = QPainterPath(QPointF(x, y)); path.lineTo(x + w - fold, y); path.lineTo(x + w, y + fold)
    path.lineTo(x + w, y + h); path.lineTo(x, y + h); path.closeSubpath()
    p.drawPath(path)


def _lines(p, x1, x2, ys):
    for y in ys:
        p.drawLine(QPointF(x1, y), QPointF(x2, y))


def home(p):          # Overview: the effort at a glance, four panels
    for x, y, w, h in ((3, 3, 8, 10), (13, 3, 8, 6), (13, 11, 8, 10), (3, 15, 8, 6)):
        p.drawRoundedRect(QRectF(x, y, w, h), 1.5, 1.5)


def library(p):       # Documents: a folder
    path = QPainterPath(QPointF(3, 6)); path.lineTo(9, 6); path.lineTo(11, 8); path.lineTo(21, 8)
    path.lineTo(21, 19); path.lineTo(3, 19); path.closeSubpath()
    p.drawPath(path)


def assign(p):        # Shred: a page cut into its pieces
    _page(p)
    _lines(p, 8, 16, (9, 12))
    p.save(); pen = p.pen(); pen.setStyle(Qt.DashLine); p.setPen(pen); p.drawLine(QPointF(2, 15), QPointF(22, 15)); p.restore()
    _lines(p, 8, 13, (18,))


def acronyms(p):      # Acronyms: a tag on a term
    path = QPainterPath(QPointF(3, 4)); path.lineTo(12, 4); path.lineTo(21, 13); path.lineTo(13, 21); path.lineTo(3, 12)
    path.closeSubpath(); p.drawPath(path)
    p.drawEllipse(QPointF(8, 9), 1.6, 1.6)


def techedit(p):      # Technical Editing: a pencil
    path = QPainterPath(QPointF(15, 4)); path.lineTo(20, 9); path.lineTo(9, 20); path.lineTo(4, 20); path.lineTo(4, 15)
    path.closeSubpath(); p.drawPath(path)
    p.drawLine(QPointF(13, 6), QPointF(18, 11))


def drafts(p):        # Drafts: pages on pages
    p.drawRoundedRect(QRectF(8, 3, 12, 15), 1.5, 1.5)
    path = QPainterPath(QPointF(8, 6)); path.lineTo(5, 6); path.lineTo(5, 21); path.lineTo(16, 21); path.lineTo(16, 18)
    p.drawPath(path)
    _lines(p, 11, 17, (8, 11, 14))


def graphicsreview(p):   # Graphics Review (4.285.0): a picture with a mark circled on it
    p.drawRoundedRect(QRectF(3, 5, 18, 14), 1.5, 1.5)
    path = QPainterPath(QPointF(5, 17)); path.lineTo(10, 11); path.lineTo(13, 14); path.lineTo(15, 12); path.lineTo(19, 17)
    p.drawPath(path)
    p.drawEllipse(QPointF(16, 9), 2.5, 2.5)


def redline(p):       # Redlining: a page marked up
    _page(p)
    _lines(p, 8, 16, (9, 13))
    path = QPainterPath(QPointF(8, 17))
    for i, x in enumerate((10, 12, 14, 16)):
        path.lineTo(x, 15 if i % 2 == 0 else 18)
    p.drawPath(path)


def deliverables(p):  # Submit: out of the tray
    path = QPainterPath(QPointF(3, 14)); path.lineTo(3, 20); path.lineTo(21, 20); path.lineTo(21, 14); p.drawPath(path)
    p.drawLine(QPointF(12, 15), QPointF(12, 3))
    path = QPainterPath(QPointF(7, 8)); path.lineTo(12, 3); path.lineTo(17, 8); p.drawPath(path)


def styles(p):        # Styles: a heading over its text
    p.save(); pen = p.pen(); pen.setWidthF(pen.widthF() * 1.7); p.setPen(pen); p.drawLine(QPointF(4, 6), QPointF(17, 6)); p.restore()
    _lines(p, 4, 20, (11, 15)); _lines(p, 4, 14, (19,))


def prodstd(p):       # Formatting: the sliders that set it
    _lines(p, 3, 21, (6, 12, 18))
    for x, y in ((8, 6), (16, 12), (11, 18)):
        p.save(); p.setBrush(p.pen().color()); p.drawEllipse(QPointF(x, y), 2.2, 2.2); p.restore()


def formatstd(p):     # Page Layout: a page and its margins
    p.drawRect(QRectF(5, 3, 14, 18))
    p.save(); pen = p.pen(); pen.setStyle(Qt.DotLine); p.setPen(pen); p.drawRect(QRectF(8, 6, 8, 12)); p.restore()


def designs(p):       # Quick Parts: blocks to drop in
    p.drawRoundedRect(QRectF(3, 3, 8, 8), 1.5, 1.5); p.drawRoundedRect(QRectF(13, 3, 8, 8), 1.5, 1.5)
    p.drawRoundedRect(QRectF(3, 13, 8, 8), 1.5, 1.5)
    p.drawLine(QPointF(17, 13), QPointF(17, 21)); p.drawLine(QPointF(13, 17), QPointF(21, 17))


def templates(p):     # Templates: a page with its frame laid out
    _page(p)
    p.drawRect(QRectF(8, 7, 8, 4)); _lines(p, 8, 16, (14, 17))


def tplsets(p):       # Template Sets: sheets of the same page, one behind the other (4.333.0)
    p.drawRoundedRect(QRectF(3, 8, 11, 13), 1.5, 1.5)
    for d in (3.5, 7):
        path = QPainterPath(QPointF(3 + d, 8 - d * 0.7)); path.lineTo(14 + d, 8 - d * 0.7); path.lineTo(14 + d, 21 - d * 0.7)
        p.drawPath(path)
    _lines(p, 5.5, 11.5, (12, 15))


def rules(p):         # Rules: a list ticked off
    for y in (6, 12, 18):
        path = QPainterPath(QPointF(3, y)); path.lineTo(5, y + 2); path.lineTo(8, y - 2); p.drawPath(path)
        p.drawLine(QPointF(11, y), QPointF(21, y))


def refs(p):          # Team References: a book
    path = QPainterPath(QPointF(12, 6)); path.cubicTo(9, 4, 6, 4, 3, 5); path.lineTo(3, 19); path.cubicTo(6, 18, 9, 18, 12, 20)
    path.cubicTo(15, 18, 18, 18, 21, 19); path.lineTo(21, 5); path.cubicTo(18, 4, 15, 4, 12, 6); p.drawPath(path)
    p.drawLine(QPointF(12, 6), QPointF(12, 20))


def activity(p):      # Effort Activity: what happened, as a trace
    path = QPainterPath(QPointF(2, 12))
    for x, y in ((7, 12), (9, 6), (13, 18), (16, 9), (18, 12), (22, 12)):
        path.lineTo(x, y)
    p.drawPath(path)


def backup(p):        # Effort Backup: into the box
    p.drawRect(QRectF(3, 5, 18, 4))
    path = QPainterPath(QPointF(5, 9)); path.lineTo(5, 20); path.lineTo(19, 20); path.lineTo(19, 9); p.drawPath(path)
    p.drawLine(QPointF(12, 11), QPointF(12, 17))
    path = QPainterPath(QPointF(9, 14)); path.lineTo(12, 17); path.lineTo(15, 14); p.drawPath(path)


def settings(p):      # Settings: a gear
    p.drawEllipse(QPointF(12, 12), 3, 3)
    path = QPainterPath()
    for i in range(16):
        a = math.pi * 2 * i / 16 - math.pi / 32
        r = 9 if i % 2 == 0 else 6.8
        for da in (0, math.pi / 16):
            pt = QPointF(12 + r * math.cos(a + da), 12 + r * math.sin(a + da))
            path.moveTo(pt) if path.elementCount() == 0 else path.lineTo(pt)
    path.closeSubpath(); p.drawPath(path)


def fold(p):          # the collapse button: chevrons to the left
    for x in (8, 14):
        path = QPainterPath(QPointF(x + 4, 6)); path.lineTo(x - 2, 12); path.lineTo(x + 4, 18); p.drawPath(path)


def unfold(p):        # and to the right, to open the menu again
    for x in (6, 12):
        path = QPainterPath(QPointF(x, 6)); path.lineTo(x + 6, 12); path.lineTo(x, 18); p.drawPath(path)


def other(p):         # an entry with no drawing of its own: a plain dot, never a blank
    p.drawEllipse(QPointF(12, 12), 4, 4)


DRAW = {f.__name__: f for f in (home, library, assign, acronyms, techedit, graphicsreview, drafts, redline, deliverables, styles, prodstd,
                                formatstd, designs, templates, tplsets, rules, refs, activity, backup, settings, fold, unfold)}


def pixmap(key, color, size=SIZE):
    """One drawing in one color."""
    px = size * SCALE
    pm = QPixmap(px, px); pm.setDevicePixelRatio(SCALE); pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size / 24.0, size / 24.0)
    pen = QPen(QColor(color)); pen.setWidthF(1.7); pen.setCapStyle(Qt.RoundCap); pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen); p.setBrush(Qt.NoBrush)
    DRAW.get(key, other)(p)
    p.end()
    return pm


def icon(key, rest, picked=None, greyed="#5E6E84", size=SIZE):
    """An entry's icon: rest color, picked color when its entry is the page you are on, greyed when it cannot be used."""
    ic = QIcon()
    ic.addPixmap(pixmap(key, rest, size), QIcon.Normal, QIcon.Off)
    ic.addPixmap(pixmap(key, picked or rest, size), QIcon.Normal, QIcon.On)
    ic.addPixmap(pixmap(key, picked or rest, size), QIcon.Active, QIcon.On)
    ic.addPixmap(pixmap(key, greyed, size), QIcon.Disabled, QIcon.Off)
    ic.addPixmap(pixmap(key, greyed, size), QIcon.Disabled, QIcon.On)
    return ic
