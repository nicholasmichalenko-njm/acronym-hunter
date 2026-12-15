"""Stationkeeper Review's picture (GR1): the picture with the marks drawn on it, zoom and pan, and the six tools.
Marks live in picture pixels (the scene's units), so they sit on the same spot at any zoom and on any PC. Select moves a
mark (only your own), its handles resize it; Box, Circle, Arrow, Highlight and Text draw with a drag (a click makes one
of a standard size). The window owns the review: the canvas only reports what the mouse did (drawn, moved, picked)."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (QBrush, QColor, QFont, QPainter, QPainterPath, QPainterPathStroker, QPen, QPixmap,
                           QPolygonF, QTransform)
from PySide6.QtWidgets import QGraphicsItem, QGraphicsPixmapItem, QGraphicsScene, QGraphicsView

PEOPLE = ("#DC2626", "#2563EB", "#9333EA", "#EA580C", "#0D9488", "#DB2777")   # one color per person's marks
HIGHLIGHT = QColor(253, 224, 71, 200)
HANDLE_PX = 9                       # a handle's size on screen
GRAB_PX = 10                        # how near a handle the pointer must be, on screen
STANDARD = {"box": (160, 100), "circle": (160, 100), "highlight": (220, 40), "text": (220, 44)}
MIN_DRAG = 6                        # a drag shorter than this (picture pixels) is a click


def person_color(name):
    return QColor(PEOPLE[sum(map(ord, name or "")) % len(PEOPLE)])


def norm(a, b):
    """[x, y, w, h] from two corners, in whole picture pixels."""
    x0, x1 = sorted((a.x(), b.x())); y0, y1 = sorted((a.y(), b.y()))
    return [round(x0), round(y0), round(x1 - x0), round(y1 - y0)]


def handles(kind, g):
    """The handle points of a mark, in picture pixels: the arrow's two ends, else the four corners."""
    if kind == "arrow":
        return [QPointF(g[0], g[1]), QPointF(g[2], g[3])]
    x, y, w, h = g
    return [QPointF(x, y), QPointF(x + w, y), QPointF(x, y + h), QPointF(x + w, y + h)]


def resized(kind, g, i, p):
    """The geometry after handle i is dragged to p."""
    if kind == "arrow":
        g = list(g)
        g[i * 2], g[i * 2 + 1] = round(p.x()), round(p.y())
        return g
    corners = handles(kind, g)
    return norm(corners[3 - i], p)          # the opposite corner stays put


class MarkItem(QGraphicsItem):
    def __init__(self, mark, color, ghost=False):
        super().__init__()
        self.mark = dict(mark)
        self.geom = list(mark["geom"])
        self.color = QColor(color)
        self.ghost = ghost
        self.selected_look = False
        if ghost:
            self.setOpacity(0.38)

    def set_geom(self, g):
        self.prepareGeometryChange()
        self.geom = list(g)
        self.update()

    def rect(self):
        g = self.geom
        if self.mark["kind"] == "arrow":
            return QRectF(QPointF(g[0], g[1]), QPointF(g[2], g[3])).normalized()
        return QRectF(g[0], g[1], g[2], g[3])

    def boundingRect(self):
        return self.rect().adjusted(-30, -30, 30, 30)

    def shape(self):
        path = QPainterPath()
        if self.mark["kind"] == "arrow":
            g = self.geom
            path.moveTo(g[0], g[1]); path.lineTo(g[2], g[3])
            st = QPainterPathStroker(); st.setWidth(16)
            return st.createStroke(path)
        path.addRect(self.rect().adjusted(-6, -6, 6, 6))
        return path

    def _scale(self):
        views = self.scene().views() if self.scene() else []
        return views[0].transform().m11() if views else 1.0

    def paint(self, p, _opt, _w=None):
        k, g, c = self.mark["kind"], self.geom, self.color
        s = self._scale()
        pen = QPen(c, 3); pen.setCosmetic(True)
        if self.ghost:
            pen.setStyle(Qt.DashLine)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(pen); p.setBrush(Qt.NoBrush)
        r = self.rect()
        if k == "box":
            p.drawRect(r)
        elif k == "circle":
            p.drawEllipse(r)
        elif k == "highlight":
            p.save(); p.setCompositionMode(QPainter.CompositionMode_Multiply)
            p.setBrush(HIGHLIGHT); p.setPen(Qt.NoPen); p.drawRect(r); p.restore()
            thin = QPen(c, 1); thin.setCosmetic(True); p.setPen(thin); p.setBrush(Qt.NoBrush); p.drawRect(r)
        elif k == "text":
            p.setBrush(QColor(255, 255, 255, 225)); p.drawRect(r)
            f = QFont(); f.setPixelSize(max(10, int(min(r.height() * 0.55, 48)))); f.setBold(True)
            p.setFont(f); p.setPen(c)
            p.drawText(r.adjusted(6, 2, -6, -2), Qt.AlignVCenter | Qt.AlignLeft | Qt.TextWordWrap, self.mark.get("text") or "Text")
        elif k == "arrow":
            a, b = QPointF(g[0], g[1]), QPointF(g[2], g[3])
            p.drawLine(a, b)
            ang = math.atan2(b.y() - a.y(), b.x() - a.x())
            size = 16 / max(s, 0.05)
            head = QPolygonF([b, b - QPointF(math.cos(ang - 0.45) * size, math.sin(ang - 0.45) * size),
                              b - QPointF(math.cos(ang + 0.45) * size, math.sin(ang + 0.45) * size)])
            p.setBrush(c); p.drawPolygon(head)
        # the mark's number, the same as its card's
        d = 22 / max(s, 0.05)
        at = QPointF(g[0], g[1]) if k == "arrow" else r.topLeft()
        badge = QRectF(at.x() - d / 2, at.y() - d / 2, d, d)
        p.setPen(Qt.NoPen); p.setBrush(c); p.drawEllipse(badge)
        f = QFont(); f.setPixelSize(max(1, int(d * 0.6))); f.setBold(True); p.setFont(f); p.setPen(QColor("#FFFFFF"))
        p.drawText(badge, Qt.AlignCenter, str(self.mark["no"]))
        if self.selected_look:
            sel = QPen(QColor("#1F5FAD"), 1, Qt.DashLine); sel.setCosmetic(True)
            p.setPen(sel); p.setBrush(Qt.NoBrush)
            if k != "arrow":
                p.drawRect(r.adjusted(-4 / s, -4 / s, 4 / s, 4 / s))
            if self.mark.get("mine"):
                h = HANDLE_PX / max(s, 0.05)
                p.setBrush(QColor("#FFFFFF")); p.setPen(QPen(QColor("#1F5FAD"), 0))
                for pt in handles(k, g):
                    p.drawRect(QRectF(pt.x() - h / 2, pt.y() - h / 2, h, h))


class ReviewCanvas(QGraphicsView):
    picked = Signal(object)                  # a mark id, or None
    drawn = Signal(str, list)                # kind, geometry
    reshaped = Signal(str, list)             # mark id, new geometry (moved or resized)
    delete_pressed = Signal()
    duplicate_pressed = Signal()
    undo_pressed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.Antialiasing)
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setBackgroundBrush(QBrush(QColor("#DCE3EC")))
        self.setAcceptDrops(False)           # the window takes dropped files
        self.tool = "select"
        self.editable = True
        self.selected = None
        self.items = {}
        self.ghost_items = []
        self.pixmap_item = None
        self._op = None                      # ("draw", kind, start, item) / ("move", id, start, geom) / ("size", id, i)
        self._pan = None
        self._auto_fit = True                # the whole picture shows until the person zooms

    # ---------------------------------------------------------------- what is shown
    def show_version(self, data, marks, me, editable, keep_view=False):
        sc = self.scene()
        sc.clear()
        self.items, self.ghost_items, self._op = {}, [], None
        self.pixmap_item = None
        pm = QPixmap()
        if data and pm.loadFromData(data):
            self.pixmap_item = QGraphicsPixmapItem(pm)
            self.pixmap_item.setZValue(-1)
            self.pixmap_item.setTransformationMode(Qt.SmoothTransformation)
            sc.addItem(self.pixmap_item)
            sc.setSceneRect(QRectF(pm.rect()).adjusted(-200, -200, 200, 200))
        self.editable = editable
        for i, m in enumerate(marks):
            it = MarkItem(dict(m, mine=(m["by"] == me)), person_color(m["by"]))
            it.setZValue(1 + i)
            sc.addItem(it)
            self.items[m["id"]] = it
        if self.selected not in self.items:
            self.selected = None
        self._paint_selection()
        if not keep_view:
            self._auto_fit = True
            self.fit()

    def set_ghosts(self, marks):
        for g in self.ghost_items:
            self.scene().removeItem(g)
        self.ghost_items = []
        for m in marks or []:
            it = MarkItem(m, person_color(m["by"]), ghost=True)
            it.setZValue(0)
            self.scene().addItem(it)
            self.ghost_items.append(it)

    def select(self, mid):
        self.selected = mid if mid in self.items else None
        self._paint_selection()

    def _paint_selection(self):
        for mid, it in self.items.items():
            it.selected_look = mid == self.selected
            it.update()

    def fit(self):
        if self.pixmap_item:
            self.fitInView(self.pixmap_item, Qt.KeepAspectRatio)

    def fit_always(self):
        """The Fit button: the whole picture, and kept so as the window changes size."""
        self._auto_fit = True
        self.fit()

    def zoom_to(self, factor):
        self._auto_fit = False
        self.setTransform(QTransform.fromScale(factor, factor))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self._auto_fit:
            self.fit()

    def wheelEvent(self, e):
        steps = e.angleDelta().y() / 120.0
        if not steps:
            return
        f = 1.15 ** steps
        s = self.transform().m11() * f
        if 0.05 <= s <= 16:
            self._auto_fit = False
            self.scale(f, f)

    # ---------------------------------------------------------------- the mouse
    def _mark_at(self, sp):
        for it in self.scene().items(sp):
            if isinstance(it, MarkItem) and not it.ghost and it.shape().contains(sp):
                return it
        return None

    def _handle_at(self, sp):
        it = self.items.get(self.selected)
        if not it or not it.mark.get("mine") or not self.editable:
            return None
        tol = GRAB_PX / max(self.transform().m11(), 0.05)
        for i, pt in enumerate(handles(it.mark["kind"], it.geom)):
            if abs(pt.x() - sp.x()) <= tol and abs(pt.y() - sp.y()) <= tol:
                return i
        return None

    def mousePressEvent(self, e):
        if e.button() == Qt.MiddleButton:
            self._pan = e.position()
            return
        if e.button() != Qt.LeftButton:
            return super().mousePressEvent(e)
        self.setFocus()
        sp = self.mapToScene(e.position().toPoint())
        if self.tool != "select":
            if self.editable and self.pixmap_item:
                it = MarkItem({"kind": self.tool, "geom": [sp.x(), sp.y(), 0, 0] if self.tool != "arrow"
                               else [sp.x(), sp.y(), sp.x(), sp.y()], "no": "", "by": ""}, QColor("#1F5FAD"))
                it.setZValue(1000)
                self.scene().addItem(it)
                self._op = ("draw", self.tool, sp, it)
            return
        h = self._handle_at(sp)
        if h is not None:
            self._op = ("size", self.selected, h)
            return
        it = self._mark_at(sp)
        mid = next((k for k, v in self.items.items() if v is it), None)
        self.select(mid)
        self.picked.emit(mid)
        if it and it.mark.get("mine") and self.editable:
            self._op = ("move", mid, sp, list(it.geom))

    def _temp_geom(self, sp):
        op = self._op
        if op[0] == "draw":
            _k, kind, start, _it = op
            if kind == "arrow":
                return [round(start.x()), round(start.y()), round(sp.x()), round(sp.y())]
            return norm(start, sp)
        if op[0] == "move":
            _k, mid, start, g = op
            dx, dy = round(sp.x() - start.x()), round(sp.y() - start.y())
            it = self.items[mid]
            if it.mark["kind"] == "arrow":
                return [g[0] + dx, g[1] + dy, g[2] + dx, g[3] + dy]
            return [g[0] + dx, g[1] + dy, g[2], g[3]]
        _k, mid, i = op                        # a resize is worked out from the geometry before the drag
        return resized(self.items[mid].mark["kind"], self.items[mid].mark["geom"], i, sp)

    def mouseMoveEvent(self, e):
        if self._pan is not None:
            d = e.position() - self._pan
            self._pan = e.position()
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - int(d.x()))
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - int(d.y()))
            return
        if not self._op:
            return super().mouseMoveEvent(e)
        sp = self.mapToScene(e.position().toPoint())
        g = self._temp_geom(sp)
        it = self._op[3] if self._op[0] == "draw" else self.items[self._op[1]]
        it.set_geom(g)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MiddleButton:
            self._pan = None
            return
        op, self._op = self._op, None
        if not op:
            return super().mouseReleaseEvent(e)
        sp = self.mapToScene(e.position().toPoint())
        self._op = op
        g = self._temp_geom(sp)
        self._op = None
        if op[0] == "draw":
            self.scene().removeItem(op[3])
            kind, start = op[1], op[2]
            if kind == "arrow":
                if math.hypot(g[2] - g[0], g[3] - g[1]) < MIN_DRAG:
                    return
            elif g[2] < MIN_DRAG and g[3] < MIN_DRAG:
                w, h = STANDARD[kind]
                g = [round(start.x()), round(start.y()), w, h]
            self.drawn.emit(kind, g)
            return
        mid = op[1]
        if g != list(self.items[mid].mark["geom"]):
            self.reshaped.emit(mid, g)

    def keyPressEvent(self, e):
        ctrl = e.modifiers() & Qt.ControlModifier
        if e.key() in (Qt.Key_Delete, Qt.Key_Backspace) and self.selected:
            self.delete_pressed.emit()
        elif ctrl and e.key() == Qt.Key_D:
            self.duplicate_pressed.emit()
        elif ctrl and e.key() == Qt.Key_Z:
            self.undo_pressed.emit()
        else:
            super().keyPressEvent(e)
