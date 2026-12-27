"""Graphics Review's compare (4.323.0, GV-1; graphics direction page, "Graphics Review, a round you can trust: the
design"): the version shown beside the live one before it. One row above the picture: v2 | v1 | Slide | What Changed.
Slide puts one over the other with a divider to drag. What Changed outlines each changed area: a guide, never saved and
never a mark. Qt only: the Author edition carries no picture package.

A picture saved again as a JPEG differs a little everywhere. Both are averaged over small cells first, which takes most
of that away, and when what is left looks like JPEG wear the cells must differ more to count (tried on the three
test figures, JPEG quality 60 to 95, and one changed digit). When it cannot tell, it says so and outlines nothing."""
from PySide6.QtCore import QEvent, QObject, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QButtonGroup, QGraphicsItem, QGraphicsRectItem, QHBoxLayout, QPushButton, QWidget

import grmodel as M
import grnum

from . import grstyle as S

CELL = 6                                     # picture pixels averaged into one cell
WORK = 2400                                  # a larger picture is compared at this size
CLEAR, WORN = 10, 20                         # how far a cell's color must move (of 255): clean pictures, JPEG wear
NEAR = 3                                     # changed cells this close are one area
AREAS = 40
NONE = "Nothing looks changed. Look at both pictures too."
MOST = "Most of the picture changed, so nothing is outlined. Use Slide to compare."
SHAPE = "The two versions have different shapes, so changes can't be outlined. Use Slide to compare."
ROUGH = "One of the versions was saved at a low quality, so changes can't be told apart. Use Slide to compare."
SMALL = "One of the versions looks saved as a JPEG, so very small changes may be missed."
OUTLINE = QColor("#0ca678")
MODES = ("cur", "prev", "slide", "changed")


def _on_white(img, w, h):
    out = QImage(w, h, QImage.Format_RGB32); out.fill(Qt.white)
    p = QPainter(out)
    p.drawImage(QRect(0, 0, w, h), img.scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation))
    p.end()
    return out


def _cells(img, w, h):
    """The picture as w by h cells, each the average of its pixels: (bytes, bytes in a row)."""
    small = _on_white(img, w * CELL, h * CELL).scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    small = small.convertToFormat(QImage.Format_RGB888)
    return bytes(small.constBits()), small.bytesPerLine()


def same_shape(a, b):
    return abs(a.width() * b.height() - b.width() * a.height()) <= 0.02 * a.width() * b.height()


def _areas(hit):
    """Changed cells grouped: [(left, top, right, bottom)] in cells, right and bottom past the last one."""
    out = []
    while hit:
        todo = [hit.pop()]
        x0, y0 = x1, y1 = todo[0]
        while todo:
            x, y = todo.pop()
            x0, y0, x1, y1 = min(x0, x), min(y0, y), max(x1, x), max(y1, y)
            for dy in range(-NEAR, NEAR + 1):
                for dx in range(-NEAR, NEAR + 1):
                    q = (x + dx, y + dy)
                    if q in hit:
                        hit.remove(q); todo.append(q)
        out.append((x0, y0, x1 + 1, y1 + 1))
    return sorted(out, key=lambda r: (r[1], r[0]))


def changes(a, b):
    """([(x, y, w, h)] in b's pixels, what to say): the areas of b that differ from a."""
    if a.isNull() or b.isNull() or not same_shape(a, b):
        return [], SHAPE
    k = min(1.0, WORK / max(b.width(), b.height()))
    w, h = max(1, round(b.width() * k / CELL)), max(1, round(b.height() * k / CELL))
    (x, row), (y, _row) = _cells(a, w, h), _cells(b, w, h)
    moved = {}
    for j in range(h):
        s = j * row
        if x[s:s + w * 3] == y[s:s + w * 3]:
            continue
        for i in range(w):
            c = s + i * 3
            if x[c:c + 3] != y[c:c + 3]:
                moved[(i, j)] = max(abs(x[c] - y[c]), abs(x[c + 1] - y[c + 1]), abs(x[c + 2] - y[c + 2]))
    n = w * h
    big = sum(1 for v in moved.values() if v > CLEAR)
    little = sum(1 for v in moved.values() if 3 <= v <= CLEAR)
    worn = little > 0.004 * n and little > big / 2       # a little everywhere: JPEG wear, not someone's edit
    hit = {q for q, v in moved.items() if v > (WORN if worn else CLEAR)}
    if len(hit) > n / 2:
        return [], MOST
    if worn and little > n / 2:
        return [], ROUGH
    areas = _areas(hit)
    if len(areas) > AREAS:
        return [], ROUGH if worn else MOST
    fx, fy = b.width() / w, b.height() / h
    boxes = [(round(x0 * fx), round(y0 * fy), round((x1 - x0) * fx), round((y1 - y0) * fy)) for x0, y0, x1, y1 in areas]
    return boxes, (SMALL if worn else "") if boxes else (NONE + " " + SMALL if worn else NONE)


class _Over(QGraphicsItem):
    """The version before, over the picture: all of it (v1) or the part left of the divider (Slide)."""

    def __init__(self, pm, rect, words):
        super().__init__()
        self.pm, self.area, self.words = pm, rect, words
        self.at = None                                    # the divider, 0 to 1; None shows all of it
        size = pm.size().scaled(rect.size().toSize(), Qt.KeepAspectRatio)
        self.place = QRectF(rect.x() + (rect.width() - size.width()) / 2, rect.y() + (rect.height() - size.height()) / 2,
                            size.width(), size.height())
        self.setZValue(600)

    def boundingRect(self):
        return self.area

    def paint(self, p, _opt, _w=None):
        k = max(p.worldTransform().m11(), 0.05)
        x = self.area.right() if self.at is None else self.area.x() + self.area.width() * self.at
        p.save()
        p.setClipRect(QRectF(self.area.topLeft(), QRectF(self.area.x(), self.area.y(), x - self.area.x(), self.area.height()).size()))
        p.fillRect(self.area, Qt.white)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawPixmap(self.place, self.pm, QRectF(self.pm.rect()))
        p.restore()
        if self.at is None:
            return
        pen = QPen(OUTLINE, 3); pen.setCosmetic(True); p.setPen(pen)
        p.drawLine(QRectF(x, self.area.y(), 0, self.area.height()).topLeft(), QRectF(x, self.area.bottom(), 0, 0).topLeft())
        f = p.font(); f.setPixelSize(max(1, round(14 / k))); f.setBold(True); p.setFont(f)
        w, h = 46 / k, 22 / k
        for word, left in ((self.words[0], x - w - 6 / k), (self.words[1], x + 6 / k)):
            r = QRectF(left, self.area.bottom() - h - 8 / k, w, h)
            p.setPen(Qt.NoPen); p.setBrush(OUTLINE); p.drawRoundedRect(r, 4 / k, 4 / k)
            p.setPen(QColor("#ffffff")); p.drawText(r, Qt.AlignCenter, word)


class Compare(QObject):
    """The row and what it draws. The window calls refresh() after the picture is drawn."""

    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.mode, self.key, self.items, self.at, self.found = "cur", None, [], 0.5, None
        self.dragging = False
        self.bar = QWidget(); row = QHBoxLayout(self.bar); row.setContentsMargins(0, 0, 0, 0); row.setSpacing(4)
        row.addStretch(1)
        self.group = QButtonGroup(self); self.group.setExclusive(True)
        self.btns = {}
        for k in MODES:
            b = QPushButton(); b.setCheckable(True); b.setStyleSheet(S.compare_sheet())
            b.clicked.connect(lambda _=False, k=k: self.set_mode(k))
            self.group.addButton(b); self.btns[k] = b; row.addWidget(b)
        self.btns["slide"].setText("Slide"); self.btns["slide"].setToolTip("One over the other: drag the line across the picture, or use the arrow keys")
        self.btns["changed"].setText("What Changed")
        self.btns["changed"].setToolTip("Outline what looks changed since the version before. A guide only: look at the picture too.")
        row.addStretch(1)
        self.bar.hide()
        win.canvas.viewport().installEventFilter(self)
        win.canvas.installEventFilter(self)
        win.bus.picked.connect(self._picked)

    def pair(self):
        """(the version shown, the live one before it), or None."""
        w = self.win
        v = w.version()
        before = M.earlier(M.picture(w.st, w.pid), v) if v and not v.get("deleted") else None
        return (v, before) if before else None

    def set_mode(self, mode):
        self.mode = mode
        self.win.refresh()
        self.win.statusBar().clearMessage()
        if mode == "slide":
            self.win.canvas.setFocus()                    # the arrow keys move the line too
        if mode == "changed" and self.found:
            boxes, said = self.found[1]
            n = len(boxes)
            head = "%d changed area%s outlined. A guide only: look at the picture too." % (n, "" if n == 1 else "s") if n else ""
            self.win.statusBar().showMessage((head + " " + said).strip(), 15000)

    def _picked(self, mid):
        if mid and self.mode in ("prev", "slide"):        # a comment was picked: show the picture with its marks
            self.set_mode("cur")

    def refresh(self):
        w, pair = self.win, self.pair()
        self.items, self.dragging = [], False
        key = (w.pid, pair[0]["file"], pair[1]["file"]) if pair else None
        if key != self.key:
            self.mode, self.key, self.found = "cur", key, None
        self.bar.setVisible(bool(pair))
        self.btns[self.mode].setChecked(True)
        if not pair:
            return
        v, before = pair
        p = M.picture(w.st, w.pid)
        now, was = grnum.word(p, v["n"]), grnum.word(p, before["n"])      # 4.358.0: the number in the file's name
        self.btns["cur"].setText(now); self.btns["prev"].setText(was)
        self.btns["cur"].setToolTip("The version shown"); self.btns["prev"].setToolTip("The version before it")
        cv = w.canvas
        if self.mode == "cur" or cv.pixmap_item is None:
            return
        rect = cv.pixmap_item.boundingRect()
        if self.mode == "changed":
            if self.found is None:
                self.found = (key, changes(QImage.fromData(w.data(before["file"])), cv.pixmap_item.pixmap().toImage()))
            for x, y, bw, bh in self.found[1][0]:
                it = QGraphicsRectItem(QRectF(x - 4, y - 4, bw + 8, bh + 8))
                pen = QPen(OUTLINE, 3, Qt.DashLine); pen.setCosmetic(True); it.setPen(pen); it.setBrush(Qt.NoBrush)
                it.setZValue(490); it.setAcceptedMouseButtons(Qt.NoButton); it.setToolTip("Changed since " + was)
                self.items.append(it)
        else:
            pm = QPixmap(); pm.loadFromData(w.data(before["file"]))
            it = _Over(pm, rect, (was, now))
            it.at = self.at if self.mode == "slide" else None
            self.items.append(it)
            for m in cv.items.values():
                m.hide()
            cv.editable = False
            w.set_tool("select")
            for t, b in w.tool_btns.items():
                b.setEnabled(t == "select")
        for it in self.items:
            cv.scene().addItem(it)

    def _slide_to(self, e):
        cv = self.win.canvas
        r = self.items[0].area
        self._put((cv.mapToScene(e.position().toPoint()).x() - r.x()) / r.width())

    def _put(self, at):
        self.at = min(1.0, max(0.0, at))
        self.items[0].at = self.at
        self.items[0].update()

    def eventFilter(self, o, e):
        if self.mode != "slide" or not self.items:
            return False
        t = e.type()
        if o is self.win.canvas:
            if t == QEvent.KeyPress and e.key() in (Qt.Key_Left, Qt.Key_Right):
                self._put(self.at + (0.02 if e.key() == Qt.Key_Right else -0.02))
                return True
            return False
        if t == QEvent.MouseButtonPress and e.button() == Qt.LeftButton:
            self.dragging = True
            self._slide_to(e)
        elif t == QEvent.MouseMove:
            self.win.canvas.viewport().setCursor(Qt.SplitHCursor)
            if self.dragging:
                self._slide_to(e)
            elif e.buttons() & Qt.MiddleButton:           # the middle button still moves the picture
                return False
        elif t == QEvent.MouseButtonRelease and self.dragging:
            self.dragging = False
        else:
            return False
        return True
