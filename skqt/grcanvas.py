"""Graphics Review's picture: the picture on a white backing in a dark surround, its marks, zoom and pan, and the nine
tools (Select, Box, Circle, Arrow, Highlight, Text, Pin, Strike out, Replace text, Scribble).
Marks live in picture pixels, so they sit on the same spot at any zoom. A press on the edge of one of your own marks
moves it with any tool; a press inside an empty place draws. Your own marks show a small trash can outside their top
right corner on hover, and a right-click offers Delete. The window owns the review: the canvas only reports what the
mouse did (picked, drawn, reshaped, delete_asked, text_asked)."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (QBrush, QColor, QFont, QIcon, QPainter, QPainterPath, QPainterPathStroker, QPen, QPixmap,
                           QPolygonF, QTransform)
from PySide6.QtWidgets import QGraphicsItem, QGraphicsPixmapItem, QGraphicsRectItem, QGraphicsScene, QGraphicsView, QMenu

from . import grstyle as S

TOOLS = ("select", "box", "circle", "arrow", "highlight", "text", "pin", "strike", "replace", "scribble")
TOOL_NAMES = {"select": "Select", "box": "Box", "circle": "Circle", "arrow": "Arrow", "highlight": "Highlight",
              "text": "Text", "pin": "Pin", "strike": "Strike out", "replace": "Replace text", "scribble": "Scribble"}
LINES = ("arrow", "strike")
PATHS = ("scribble",)                       # freehand: [x1, y1, x2, y2, ...]
SCRIBBLE_MAX = 4000                         # grmodel.SCRIBBLE_MAX: points kept in one Scribble
SCRIBBLE_STEP_PX = 2                        # a new point once the mouse has gone this far, on screen
SURROUND = QColor(S.SURROUND)              # the dark area around the picture (his ask: keep it dark)
HIGHLIGHT = QColor(253, 224, 71, 170)
HANDLE_PX = 9                               # a handle's size on screen
EDGE_PX = 8                                 # how near a mark's edge a press must be to move it, on screen
TRASH_PX = 20                               # the hover trash can, on screen
STANDARD = {"box": (160, 100), "circle": (160, 100), "highlight": (220, 40), "text": (220, 44), "replace": (180, 36)}
MIN_DRAG = 6                                # a drag shorter than this (picture pixels) is a click


def norm(a, b):
    """[x, y, w, h] from two corners, in whole picture pixels."""
    x0, x1 = sorted((a.x(), b.x())); y0, y1 = sorted((a.y(), b.y()))
    return [round(x0), round(y0), round(x1 - x0), round(y1 - y0)]


def handles(kind, g):
    """The handle points of a mark: a line's two ends, a pin's point, else the four corners."""
    if kind in LINES:
        return [QPointF(g[0], g[1]), QPointF(g[2], g[3])]
    if kind == "pin" or kind in PATHS:
        return []                                    # a freehand line is moved, never stretched
    x, y, w, h = g
    return [QPointF(x, y), QPointF(x + w, y), QPointF(x, y + h), QPointF(x + w, y + h)]


def resized(kind, g, i, p):
    """The geometry after handle i is dragged to p."""
    if kind in LINES:
        g = list(g)
        g[i * 2], g[i * 2 + 1] = round(p.x()), round(p.y())
        return g
    return norm(handles(kind, g)[3 - i], p)          # the opposite corner stays put


def moved(kind, g, dx, dy):
    if kind in LINES or kind in PATHS or kind == "pin":
        return [round(v + (dx if i % 2 == 0 else dy)) for i, v in enumerate(g)]
    return [round(g[0] + dx), round(g[1] + dy), g[2], g[3]]


def points(g):
    return [QPointF(g[i], g[i + 1]) for i in range(0, len(g) - 1, 2)]


def thinned(g, most=SCRIBBLE_MAX):
    """A freehand line with at most `most` points: every k-th point, the last one always kept."""
    pts = [g[i:i + 2] for i in range(0, len(g) - 1, 2)]
    if len(pts) <= most:
        return list(g)
    k = -(-len(pts) // most)
    keep = pts[:-1][::k][:most - 1] + [pts[-1]]
    return [v for p in keep for v in p]


def smooth_path(g):
    """A smooth line through the points: curves through the midpoints between them."""
    pts = points(g)
    path = QPainterPath()
    if not pts:
        return path
    path.moveTo(pts[0])
    if len(pts) < 3:
        for q in pts[1:]:
            path.lineTo(q)
        return path
    for a, b in zip(pts[1:-1], pts[2:]):
        path.quadTo(a, (a + b) / 2)
    path.lineTo(pts[-1])
    return path


def text_font(style, px):
    f = QFont(style.get("font") or "Segoe UI")
    f.setPixelSize(max(6, int(style.get("size") or px)))
    f.setBold(style.get("bold", True)); f.setItalic(bool(style.get("italic")))
    f.setUnderline(bool(style.get("underline")))
    return f


def draw_words(p, rect, words, style, color, px, s):
    """A Text mark's words with its style: font, size, bold/italic/underline, color, shadow, outline, highlight."""
    f = text_font(style, px)
    p.setFont(f)
    col = QColor(style.get("color") or color)
    flags = Qt.AlignVCenter | Qt.AlignLeft | Qt.TextWordWrap
    inner = rect.adjusted(6 / s, 2 / s, -6 / s, -2 / s)
    if style.get("highlight"):
        used = p.fontMetrics().boundingRect(inner.toRect(), int(flags), words)
        p.fillRect(QRectF(used).adjusted(-2 / s, 0, 2 / s, 0), QColor(253, 224, 71, 200))
    if style.get("shadow"):
        p.setPen(QColor(0, 0, 0, 110)); p.drawText(inner.translated(2 / s, 2 / s), flags, words)
    if style.get("outline"):
        p.setPen(QColor("#FFFFFF"))
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            p.drawText(inner.translated(dx * 1.5 / s, dy * 1.5 / s), flags, words)
    p.setPen(col)
    p.drawText(inner, flags, words)


def tool_icon(tool, color="#ffffff"):
    """The tools as drawn icons (his ask 21:30 MT: "Make these icons")."""
    pm = QPixmap(40, 40); pm.fill(Qt.transparent)
    p = QPainter(pm); p.setRenderHint(QPainter.Antialiasing)
    c = QColor(color)
    pen = QPen(c, 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin); p.setPen(pen); p.setBrush(Qt.NoBrush)
    if tool == "select":
        p.setBrush(c); p.setPen(Qt.NoPen)
        p.drawPolygon(QPolygonF([QPointF(12, 6), QPointF(12, 32), QPointF(19, 25), QPointF(24, 35), QPointF(28, 33),
                                 QPointF(23, 23), QPointF(32, 23)]))
    elif tool == "box":
        p.drawRect(QRectF(7, 10, 26, 20))
    elif tool == "circle":
        p.drawEllipse(QRectF(7, 9, 26, 22))
    elif tool == "arrow":
        p.drawLine(QPointF(8, 32), QPointF(30, 10))
        p.setBrush(c); p.drawPolygon(QPolygonF([QPointF(32, 8), QPointF(21, 11), QPointF(29, 19)]))
    elif tool == "highlight":
        p.setPen(Qt.NoPen); p.setBrush(QColor(253, 224, 71)); p.drawRect(QRectF(5, 15, 30, 11))
        p.setPen(QPen(c, 2)); p.drawLine(QPointF(5, 30), QPointF(35, 30))
    elif tool == "text":
        f = QFont(); f.setPixelSize(28); f.setBold(True); p.setFont(f); p.drawText(QRectF(0, 0, 40, 40), Qt.AlignCenter, "T")
    elif tool == "pin":
        p.setBrush(c); p.setPen(Qt.NoPen)
        path = QPainterPath(); path.addEllipse(QRectF(11, 5, 18, 18))
        path.addPolygon(QPolygonF([QPointF(13, 18), QPointF(27, 18), QPointF(20, 35)]))
        p.drawPath(path.simplified())
        p.setBrush(QColor(0, 0, 0, 0)); p.setPen(QPen(QColor("#495057"), 3)); p.drawEllipse(QRectF(17, 11, 6, 6))
    elif tool == "strike":
        f = QFont(); f.setPixelSize(20); f.setBold(True); p.setFont(f); p.drawText(QRectF(0, 0, 40, 40), Qt.AlignCenter, "abc")
        p.setPen(QPen(QColor("#ff6b6b"), 3)); p.drawLine(QPointF(4, 21), QPointF(36, 21))
    elif tool == "replace":
        p.drawRect(QRectF(6, 22, 28, 12)); p.drawLine(QPointF(6, 28), QPointF(34, 28))
        p.drawLine(QPointF(14, 16), QPointF(20, 8)); p.drawLine(QPointF(20, 8), QPointF(26, 16))
    elif tool == "scribble":
        p.drawPath(smooth_path([6, 28, 11, 14, 16, 26, 22, 12, 27, 27, 34, 13]))
    p.end()
    return QIcon(pm)


class MarkItem(QGraphicsItem):
    """One mark. mark carries the model's fields plus color, mine and (for the canvas) faint."""

    def __init__(self, mark):
        super().__init__()
        self.mark = dict(mark)
        self.geom = list(mark["geom"])
        self.color = QColor(mark.get("color") or "#1971c2")
        self.selected_look = False
        self.hover = False
        self.setAcceptHoverEvents(True)
        if mark.get("faint") and not mark.get("old"):    # an earlier version's (old): faint in paint, its label kept readable
            self.setOpacity(0.35)
        elif mark.get("resolved"):
            self.setOpacity(0.6)

    @property
    def kind(self):
        return self.mark["kind"]

    def set_geom(self, g):
        self.prepareGeometryChange()
        self.geom = list(g)
        self.update()

    def _s(self):
        views = self.scene().views() if self.scene() else []
        return max(views[0].transform().m11(), 0.05) if views else 1.0

    def rect(self):
        g = self.geom
        if self.kind in LINES:
            return QRectF(QPointF(g[0], g[1]), QPointF(g[2], g[3])).normalized()
        if self.kind in PATHS:
            return smooth_path(g).boundingRect()
        if self.kind == "pin":
            d = 26 / self._s()
            return QRectF(g[0] - d / 2, g[1] - d * 1.4, d, d * 1.4)
        return QRectF(g[0], g[1], g[2], g[3])

    def trash_rect(self):
        """The hover trash can, just outside the top right corner."""
        s = self._s(); t = TRASH_PX / s
        r = self.rect()
        return QRectF(r.right() + 4 / s, r.top() - t - 4 / s, t, t)

    def boundingRect(self):
        pad = 40 / self._s()
        r = self.rect().adjusted(-pad, -pad, pad, pad)
        if self.kind == "replace":
            r = r.adjusted(0, -60 / self._s(), 120 / self._s(), 0)
        return r.adjusted(0, 0, 60 / self._s(), 0)       # room for the label (AK 1) beside a pin or a narrow mark

    def path(self):
        return smooth_path(self.geom)

    def line_path(self):
        g = self.geom
        path = QPainterPath(); path.moveTo(g[0], g[1]); path.lineTo(g[2], g[3])
        return path

    def shape(self):
        if self.kind in LINES or self.kind in PATHS:
            st = QPainterPathStroker(); st.setWidth(16 / self._s())
            return st.createStroke(self.path() if self.kind in PATHS else self.line_path())
        path = QPainterPath()
        path.addRect(self.rect().adjusted(-6 / self._s(), -6 / self._s(), 6 / self._s(), 6 / self._s()))
        return path

    def on_edge(self, sp):
        """Is the scene point on this mark's edge (or on a line or pin), where a press moves it?"""
        if self.kind in LINES or self.kind in PATHS or self.kind == "pin":
            return self.shape().contains(sp)
        tol = EDGE_PX / self._s()
        r = self.rect()
        outer, inner = r.adjusted(-tol, -tol, tol, tol), r.adjusted(tol, tol, -tol, -tol)
        return outer.contains(sp) and not (inner.isValid() and inner.contains(sp))

    def hoverEnterEvent(self, e):
        self.hover = True; self.update()

    def hoverLeaveEvent(self, e):
        self.hover = False; self.update()

    def paint(self, p, _opt, _w=None):
        k, g, c, s = self.kind, self.geom, self.color, self._s()
        p.setRenderHint(QPainter.Antialiasing)
        if self.mark.get("old"):
            p.setOpacity(0.45)
        pen = QPen(c, 3); pen.setCosmetic(True)
        p.setPen(pen); p.setBrush(Qt.NoBrush)
        r = self.rect()
        style = self.mark.get("style") or {}
        if k == "box":
            p.drawRect(r)
        elif k == "circle":
            p.drawEllipse(r)
        elif k == "highlight":
            p.save(); p.setCompositionMode(QPainter.CompositionMode_Multiply)
            p.setBrush(HIGHLIGHT); p.setPen(Qt.NoPen); p.drawRect(r); p.restore()
        elif k == "text":
            if style.get("box", True):
                p.setBrush(QColor(255, 255, 255, 230)); p.drawRect(r)
            elif self.selected_look or self.hover:
                faint = QPen(c, 1, Qt.DotLine); faint.setCosmetic(True); p.setPen(faint); p.drawRect(r)
            draw_words(p, r, self.mark.get("text") or "Text", style, c, min(r.height() * 0.55, 48), s)
        elif k == "arrow":
            a, b = QPointF(g[0], g[1]), QPointF(g[2], g[3])
            p.drawLine(a, b)
            ang = math.atan2(b.y() - a.y(), b.x() - a.x()); size = 16 / s
            p.setBrush(c)
            p.drawPolygon(QPolygonF([b, b - QPointF(math.cos(ang - 0.45) * size, math.sin(ang - 0.45) * size),
                                     b - QPointF(math.cos(ang + 0.45) * size, math.sin(ang + 0.45) * size)]))
        elif k == "strike":
            thick = QPen(c, 4); thick.setCosmetic(True); thick.setCapStyle(Qt.FlatCap)
            p.setPen(thick); p.drawPath(self.line_path())
        elif k == "scribble":
            ink = QPen(c, 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin); ink.setCosmetic(True)
            p.setPen(ink); p.drawPath(self.path())
        elif k == "replace":
            p.drawRect(r)
            thick = QPen(c, 3); thick.setCosmetic(True)
            p.setPen(thick); p.drawLine(QPointF(r.left(), r.center().y()), QPointF(r.right(), r.center().y()))
            new = self.mark.get("text") or "New text"
            f = text_font(style, 15 / s); p.setFont(f)
            w = max(r.width(), p.fontMetrics().horizontalAdvance(new) + 14 / s)
            h = p.fontMetrics().height() + 8 / s
            box = QRectF(r.left(), r.top() - h - 6 / s, w, h)
            p.setPen(pen); p.setBrush(QColor(255, 255, 255, 240)); p.drawRect(box)
            p.setPen(c); p.drawText(box.adjusted(6 / s, 0, -4 / s, 0), Qt.AlignVCenter | Qt.AlignLeft, new)
        if k == "pin":
            self._pin(p, c, s)
        else:
            self._badge(p, c, s)
        p.setOpacity(1.0)                            # what is picked shows plainly, an earlier version's mark too
        if self.selected_look:
            sel = QPen(QColor("#4dabf7"), 1, Qt.DashLine); sel.setCosmetic(True)
            p.setPen(sel); p.setBrush(Qt.NoBrush)
            if k not in LINES:                       # a Scribble shows a dashed box round it too
                p.drawRect(r.adjusted(-4 / s, -4 / s, 4 / s, 4 / s))
            if self.mark.get("mine") and self.mark.get("editable"):
                h = HANDLE_PX / s
                p.setBrush(QColor("#FFFFFF")); p.setPen(QPen(QColor("#1971c2"), 0))
                for pt in handles(k, g):
                    p.drawRect(QRectF(pt.x() - h / 2, pt.y() - h / 2, h, h))
        if self.hover and self.mark.get("mine") and self.mark.get("editable"):
            self._trash(p, s)

    def _label(self, p, c, left, middle, d):
        """AK 1 on the person's color, from left, the same as its comment thread's (4.323.0: initials, so two people's
        first marks are told apart)."""
        words = str(self.mark.get("label") or self.mark.get("no", ""))
        whole = p.opacity()
        p.setOpacity(0.85 if self.mark.get("old") else whole)
        f = QFont(); f.setPixelSize(max(1, int(d * 0.6))); f.setBold(True); p.setFont(f)
        r = QRectF(left, middle - d / 2, max(d, p.fontMetrics().horizontalAdvance(words) + d * 0.6), d)
        p.setPen(Qt.NoPen); p.setBrush(c); p.drawRoundedRect(r, d / 2, d / 2)
        p.setPen(QColor("#FFFFFF")); p.drawText(r, Qt.AlignCenter, words)
        p.setOpacity(whole)

    def _badge(self, p, c, s):
        d = 22 / s
        g = self.geom
        at = QPointF(g[0], g[1]) if self.kind in LINES or self.kind in PATHS else self.rect().topLeft()
        self._label(p, c, at.x() - d / 2, at.y(), d)

    def _pin(self, p, c, s):
        r = self.rect()
        tip = QPointF(self.geom[0], self.geom[1])
        head = QRectF(r.left(), r.top(), r.width(), r.width())
        path = QPainterPath(); path.addEllipse(head)
        tri = QPolygonF([QPointF(head.left() + head.width() * 0.2, head.center().y() + head.height() * 0.3),
                         QPointF(head.right() - head.width() * 0.2, head.center().y() + head.height() * 0.3), tip])
        path.addPolygon(tri)
        p.setPen(QPen(QColor("#FFFFFF"), 1.5 / s)); p.setBrush(c); p.drawPath(path.simplified())
        dot = head.width() * 0.3
        p.setPen(Qt.NoPen); p.setBrush(QColor("#FFFFFF")); p.drawEllipse(head.center(), dot / 2, dot / 2)
        self._label(p, c, head.right() + 2 / s, head.center().y(), 20 / s)

    def _trash(self, p, s):
        t = self.trash_rect()
        p.setPen(Qt.NoPen); p.setBrush(QColor(33, 37, 41, 220)); p.drawRoundedRect(t, 4 / s, 4 / s)
        pen = QPen(QColor("#FFFFFF"), 1.6); pen.setCosmetic(True); p.setPen(pen); p.setBrush(Qt.NoBrush)
        w = t.width()
        body = QRectF(t.left() + w * 0.3, t.top() + w * 0.38, w * 0.4, w * 0.42)
        p.drawRect(body)
        p.drawLine(QPointF(t.left() + w * 0.22, t.top() + w * 0.3), QPointF(t.right() - w * 0.22, t.top() + w * 0.3))
        p.drawLine(QPointF(t.left() + w * 0.42, t.top() + w * 0.22), QPointF(t.right() - w * 0.42, t.top() + w * 0.22))


class ReviewCanvas(QGraphicsView):
    picked = Signal(object)                  # a mark id, or None
    drawn = Signal(str, list)                # kind, geometry
    reshaped = Signal(str, list)             # mark id, new geometry (moved or resized)
    delete_asked = Signal(str)               # mark id (trash can, right-click Delete, Delete key)
    text_asked = Signal(str)                 # mark id: change a Text or Replace text mark's words
    zoomed = Signal(int)                     # the zoom in percent
    undo_pressed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.Antialiasing)
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setBackgroundBrush(QBrush(SURROUND))
        self.setMouseTracking(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)      # drag an empty place, or the middle button, to pan
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setAcceptDrops(False)           # the window takes dropped files
        self.tool = "select"
        self.editable = True
        self.selected = None
        self.items = {}
        self.pixmap_item = None
        self.backing = None
        self._op = None                      # ("draw", kind, start, item, points) / ("move", id, start, geom) / ("size", id, i)
        self._pan = None
        self._auto_fit = True

    # ---------------------------------------------------------------- what is shown
    def show_version(self, data, marks, editable, keep_view=False, size=None):
        """data: the picture's bytes; marks: dicts with the model's fields plus color, mine, faint."""
        sc = self.scene()
        sc.clear()
        self.items, self._op = {}, None
        self.pixmap_item = self.backing = None
        pm = QPixmap()
        if data and pm.loadFromData(data):
            rect = QRectF(pm.rect())
            self.backing = QGraphicsRectItem(rect)            # white behind see-through pictures (his ask 12-14)
            self.backing.setBrush(QColor("#FFFFFF")); self.backing.setPen(Qt.NoPen); self.backing.setZValue(-2)
            sc.addItem(self.backing)
            self.pixmap_item = QGraphicsPixmapItem(pm)
            self.pixmap_item.setZValue(-1)
            self.pixmap_item.setTransformationMode(Qt.SmoothTransformation)
            sc.addItem(self.pixmap_item)
            sc.setSceneRect(rect.adjusted(-400, -400, 400, 400))
        self.editable = editable
        for i, m in enumerate(marks):
            it = MarkItem(dict(m, editable=editable and not m.get("faint")))
            it.setZValue(1 + i)
            sc.addItem(it)
            self.items[m["id"]] = it
        if self.selected not in self.items:
            self.selected = None
        self._paint_selection()
        if not keep_view:
            self.fit_always()

    def select(self, mid):
        self.selected = mid if mid in self.items else None
        self._paint_selection()
        it = self.items.get(self.selected)
        if it and not self.mapToScene(self.viewport().rect()).boundingRect().contains(it.rect().center()):
            self.centerOn(it)

    def _paint_selection(self):
        for mid, it in self.items.items():
            it.selected_look = mid == self.selected
            it.update()

    # ---------------------------------------------------------------- zoom
    def percent(self):
        return round(self.transform().m11() * 100)

    def fit(self):
        if self.pixmap_item:
            self.fitInView(self.pixmap_item.sceneBoundingRect().adjusted(-12, -12, 12, 12), Qt.KeepAspectRatio)
            self.zoomed.emit(self.percent())

    def fit_always(self):
        """Fit: the whole picture, kept so as the window changes size."""
        self._auto_fit = True
        self.fit()

    def zoom_to(self, factor):
        self._auto_fit = False
        self.setTransform(QTransform.fromScale(factor, factor))
        self.zoomed.emit(self.percent())

    def zoom_by(self, f):
        s = self.transform().m11() * f
        if 0.05 <= s <= 16:
            self._auto_fit = False
            self.scale(f, f)
            self.zoomed.emit(self.percent())

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self._auto_fit:
            self.fit()

    def showEvent(self, e):
        super().showEvent(e)
        if self._auto_fit:
            self.fit()

    def wheelEvent(self, e):
        steps = e.angleDelta().y() / 120.0
        if steps:
            self.zoom_by(1.15 ** steps)

    # ---------------------------------------------------------------- the mouse
    def _mark_at(self, sp):
        for it in self.scene().items(sp):
            if isinstance(it, MarkItem) and it.shape().contains(sp):
                return it
        return None

    def _mine(self, it):
        return it is not None and it.mark.get("mine") and it.mark.get("editable")

    def _id(self, it):
        return next((k for k, v in self.items.items() if v is it), None)

    def _trash_at(self, sp):
        for mid, it in self.items.items():
            if it.hover and self._mine(it) and it.trash_rect().contains(sp):
                return mid
        return None

    def _handle_at(self, sp):
        it = self.items.get(self.selected)
        if not self._mine(it):
            return None
        tol = EDGE_PX / max(self.transform().m11(), 0.05)
        for i, pt in enumerate(handles(it.kind, it.geom)):
            if abs(pt.x() - sp.x()) <= tol and abs(pt.y() - sp.y()) <= tol:
                return i
        return None

    def _edge_mark(self, sp):
        """One of your own marks whose edge is under the point (moving works with any tool)."""
        for it in self.scene().items(sp):
            if isinstance(it, MarkItem) and self._mine(it) and it.on_edge(sp):
                return it
        return None

    def mousePressEvent(self, e):
        if e.button() == Qt.MiddleButton:
            self._pan = e.position(); return
        sp = self.mapToScene(e.position().toPoint())
        if e.button() == Qt.RightButton:
            it = self._mark_at(sp)
            if self._mine(it):
                mid = self._id(it); self.select(mid); self.picked.emit(mid)
                menu = QMenu(self); act = menu.addAction("Delete")
                if menu.exec(e.globalPosition().toPoint()) is act:
                    self.delete_asked.emit(mid)
            return
        if e.button() != Qt.LeftButton:
            return super().mousePressEvent(e)
        self.setFocus()
        gone = self._trash_at(sp)
        if gone:
            self.delete_asked.emit(gone); return
        h = self._handle_at(sp)
        if h is not None:
            self._op = ("size", self.selected, h); return
        edge = self._edge_mark(sp)
        if edge is not None:
            mid = self._id(edge); self.select(mid); self.picked.emit(mid)
            self._op = ("move", mid, sp, list(edge.geom)); return
        inside = self._mark_at(sp)
        if self.tool == "text" and self._mine(inside) and inside.kind in ("text", "replace"):
            mid = self._id(inside); self.select(mid); self.picked.emit(mid)       # click in and type, Text tool on
            self.text_asked.emit(mid); return
        if self.tool != "select":
            if self.editable and self.pixmap_item:
                start = [sp.x(), sp.y()] if self.tool == "pin" else (
                    [sp.x(), sp.y(), sp.x(), sp.y()] if self.tool in LINES or self.tool in PATHS else
                    [sp.x(), sp.y(), 0, 0])
                it = MarkItem({"kind": self.tool, "geom": start, "no": "", "color": "#4dabf7"})
                it.setZValue(1000)
                self.scene().addItem(it)
                self._op = ("draw", self.tool, sp, it, [round(sp.x()), round(sp.y())])
            return
        it = self._mark_at(sp)
        mid = self._id(it)
        self.select(mid)
        self.picked.emit(mid)
        if self._mine(it):
            self._op = ("move", mid, sp, list(it.geom))
        elif it is None:
            self._pan = e.position()

    def mouseDoubleClickEvent(self, e):
        it = self._mark_at(self.mapToScene(e.position().toPoint()))
        if self._mine(it) and it.kind in ("text", "replace"):
            self.text_asked.emit(self._id(it))

    def _temp_geom(self, sp):
        op = self._op
        if op[0] == "draw":
            _k, kind, start, _it, pts = op
            if kind in PATHS:
                last = pts[-2:]
                step = SCRIBBLE_STEP_PX / max(self.transform().m11(), 0.05)
                if math.hypot(sp.x() - last[0], sp.y() - last[1]) >= step:
                    pts += [round(sp.x()), round(sp.y())]
                return pts if len(pts) >= 4 else pts + pts
            if kind == "pin":
                return [round(sp.x()), round(sp.y())]
            if kind in LINES:
                return [round(start.x()), round(start.y()), round(sp.x()), round(sp.y())]
            return norm(start, sp)
        if op[0] == "move":
            _k, mid, start, g = op
            return moved(self.items[mid].kind, g, round(sp.x() - start.x()), round(sp.y() - start.y()))
        _k, mid, i = op
        it = self.items[mid]
        return resized(it.kind, it.mark["geom"], i, sp)

    def mouseMoveEvent(self, e):
        if self._pan is not None:
            d = e.position() - self._pan
            self._pan = e.position()
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - int(d.x()))
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - int(d.y()))
            return
        sp = self.mapToScene(e.position().toPoint())
        if not self._op:
            over = self._trash_at(sp) or self._handle_at(sp) is not None or self._edge_mark(sp)
            self.viewport().setCursor(Qt.PointingHandCursor if self._trash_at(sp) else
                                      Qt.SizeAllCursor if over else
                                      Qt.CrossCursor if self.tool != "select" and self.editable else Qt.ArrowCursor)
            return super().mouseMoveEvent(e)
        g = self._temp_geom(sp)
        (self._op[3] if self._op[0] == "draw" else self.items[self._op[1]]).set_geom(g)

    def mouseReleaseEvent(self, e):
        if self._pan is not None:
            self._pan = None; return
        op = self._op
        if not op:
            return super().mouseReleaseEvent(e)
        g = self._temp_geom(self.mapToScene(e.position().toPoint()))
        self._op = None
        if op[0] == "draw":
            self.scene().removeItem(op[3])
            kind, start = op[1], op[2]
            if kind in PATHS:
                if smooth_path(g).length() < MIN_DRAG:
                    return
                g = thinned(g)
            elif kind in LINES:
                if math.hypot(g[2] - g[0], g[3] - g[1]) < MIN_DRAG:
                    return
            elif kind != "pin" and g[2] < MIN_DRAG and g[3] < MIN_DRAG:
                w, h = STANDARD[kind]
                g = [round(start.x()), round(start.y()), w, h]
            self.drawn.emit(kind, g)
            return
        mid = op[1]
        if g != list(self.items[mid].mark["geom"]):
            self.reshaped.emit(mid, g)

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Delete, Qt.Key_Backspace) and self._mine(self.items.get(self.selected)):
            self.delete_asked.emit(self.selected)
        elif e.modifiers() & Qt.ControlModifier and e.key() == Qt.Key_Z:
            self.undo_pressed.emit()
        else:
            super().keyPressEvent(e)
