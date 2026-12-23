"""RB-A (open item 220; claude/stationkeeper-acronyms-direction.md, "Resizing a find's box on a picture, then correcting
it"). His words 2026-12-21 16:35 MT: "Could the selection and correction be solved by being able to resize the box for found
items then correct? It might make the training more accurate". His cards 16:42 to 16:44 MT: "Pictures only", "Read it
again, then let me correct", "Both fixes and right re-reads".

On Decide, the one selected find's box on a picture has handles on its corners and edges while its card is open. Dragging
one resizes the box (Esc while dragging puts it back). On letting go the app reads only the new box and puts what it read in
Edit the find, where he fixes any letters and decides as before. The resized box is the term's box on that page, and the
training line is cut from it: a fix when he changed the letters, a right reading when he kept what was read. Back drops the
resize. A drag that starts off the handles does what it did before. Rules and the trained readers only (No AI); nothing
leaves the PC."""
from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QPen
from PySide6.QtWidgets import QApplication, QGraphicsItem, QGraphicsRectItem

import diag
from . import acrpdfview as PD

SIZE, NEAR, SMALL, PAD = 8, 7, 6, 3      # handle size and reach (screen pixels); smallest box read; the drawn box's margin
RING = "#D6008F"                         # the selected find's ring (acrpageview.draw_boxes)
READING = "Reading this box..."
NOTHING = "Nothing read in that box. Type what it says, or drag a handle again."
TOO_SMALL = "That box is too small to read. Drag a handle to make it a little larger than the letters."
TIP = "Drag a handle to fit the box to the letters; the box is read again into Edit the find"
EDGES = {"tl": "lt", "t": "t", "tr": "rt", "r": "r", "br": "rb", "b": "b", "bl": "lb", "l": "l"}
CURSORS = {"tl": Qt.SizeFDiagCursor, "br": Qt.SizeFDiagCursor, "tr": Qt.SizeBDiagCursor, "bl": Qt.SizeBDiagCursor,
           "t": Qt.SizeVerCursor, "b": Qt.SizeVerCursor, "l": Qt.SizeHorCursor, "r": Qt.SizeHorCursor}


# ------------------------------------------------------------------ the find and its box
def card(op):
    """The open card whose find may be resized (a picture, one find selected, a card with Edit the find), or None."""
    f = getattr(op, "bar", None)
    try:
        if f is None or not PD.pictured(op) or len(op.sel) != 1 or getattr(f, "fix_w", None) is None:
            return None
        if len(getattr(f, "terms", []) or []) != 1 or getattr(op.view, "pix", None) is None:
            return None
        x = op.items[op.sel[0]]
        if getattr(f, "redraw", None) is not None and getattr(f, "resized", None) is None:    # 4.316.0: waiting for a new box
            return None
        if __import__("skqt.parttabs", fromlist=["x"]).on_part(op):    # 4.297.0: a part's tab, the full find's box
            return None
    except (RuntimeError, IndexError, AttributeError):
        return None
    if PD.on(op) and x.get("conf") is None and not x.get("drawn"):    # 4.300.0: typed words: there is no reading to correct,
        return None                                                  # and the handles covered their letters on the scrolling page
    return f if x.get("box") and not x.get("behind") else None


def resized(op, x):
    """The box find x was resized to on its open card, or None."""
    r = getattr(getattr(op, "bar", None), "resized", None)
    return r[1] if r and x is not None and r[0] is x else None


def box_of(op, x):
    """The box find x shows and is cut from: its resized box, else the box it was read in."""
    return resized(op, x) or (x or {}).get("box")


def forget(op):
    """A new selection: the card's resize is gone with it (the card is replaced)."""
    f = getattr(op, "bar", None)
    if f is not None:
        _stop(op, f)
        f.resized, f.reread = None, None


def _stop(op, f):
    return __import__("skqt.redrawbox", fromlist=["x"]).stop(op, f)      # 4.316.0: Redraw Box is over


def drop(op, f):
    """Back on Edit the find: the box as it was read."""
    if _stop(op, f) or getattr(f, "resized", None):
        f.resized, f.reread = None, None
        op.draw_boxes()


# ------------------------------------------------------------------ the handles
def _corners(b):
    x0, y0, x1, y1 = b[0] - PAD, b[1] - PAD, b[2] + PAD, b[3] + PAD
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    return {"tl": (x0, y0), "t": (mx, y0), "tr": (x1, y0), "r": (x1, my), "br": (x1, y1), "b": (mx, y1), "bl": (x0, y1),
            "l": (x0, my)}


def draw(op, box=None):
    """The handles on the selected find's box (or on box while dragging); none when no find may be resized."""
    view = op.view
    sc = view.scene_
    for it in getattr(op, "_grips", []) or []:
        try:
            if it.scene() is sc:
                sc.removeItem(it)
        except RuntimeError:
            pass
    op._grips = []
    if card(op) is None:
        return 0
    b = box or box_of(op, op.items[op.sel[0]])
    if box is not None or resized(op, op.items[op.sel[0]]):       # the new box, solid, while dragging and after
        it = QGraphicsRectItem(QRectF(b[0] - PAD, b[1] - PAD, b[2] - b[0] + 2 * PAD, b[3] - b[1] + 2 * PAD))
        pen = QPen(QColor(RING)); pen.setWidthF(2); pen.setCosmetic(True); it.setPen(pen); it.setZValue(7)
        sc.addItem(it); op._grips.append(it)
    for name, (px, py) in _corners(b).items():
        it = QGraphicsRectItem(QRectF(-SIZE / 2, -SIZE / 2, SIZE, SIZE))
        it.setFlag(QGraphicsItem.ItemIgnoresTransformations, True)        # the same size at any zoom
        pen = QPen(QColor(RING)); pen.setWidthF(1.5); pen.setCosmetic(True); it.setPen(pen)
        it.setBrush(QBrush(QColor("#FFFFFF"))); it.setPos(px, py); it.setZValue(8); it.setToolTip(TIP)
        it.grip = name
        sc.addItem(it); op._grips.append(it)
    return len(_corners(b))


def handle_at(op, vp):
    """The handle under a point of the view's viewport ("tl", "t", ... "l"), or None."""
    if card(op) is None:
        return None
    b = box_of(op, op.items[op.sel[0]])
    best = None
    for name, (px, py) in _corners(b).items():
        p = op.view.mapFromScene(QPointF(px, py))
        d = max(abs(p.x() - vp.x()), abs(p.y() - vp.y()))
        if d <= NEAR and (best is None or d < best[0]):
            best = (d, name)
    return best[1] if best else None


def moved(box, name, pt, pic):
    """box with the edges of handle name taken to the scene point pt (inside the picture pic = (w, h)); its edges sorted."""
    x0, y0, x1, y1 = [float(c) for c in box]
    px, py = max(0.0, min(float(pic[0]), pt.x())), max(0.0, min(float(pic[1]), pt.y()))
    e = EDGES[name]
    x0, x1 = (px + PAD if "l" in e else x0), (px - PAD if "r" in e else x1)
    y0, y1 = (py + PAD if "t" in e else y0), (py - PAD if "b" in e else y1)
    x0, x1 = sorted((max(0.0, x0), min(float(pic[0]), x1)))
    y0, y1 = sorted((max(0.0, y0), min(float(pic[1]), y1)))
    return (x0, y0, x1, y1)


class Grip(QObject):
    """Watches the page's picture for a drag that starts on a handle; every other press goes on as before (call e)."""
    read = Signal(object)

    def __init__(self, op):
        super().__init__(op)
        self.op, self.drag, self.cursor = op, None, False
        self.worker, self.f = None, None
        self.watch(op.view)
        self.read.connect(self.got)

    def watch(self, view):
        view.viewport().installEventFilter(self)
        view.viewport().setMouseTracking(True)

    def eventFilter(self, obj, e):           # noqa: N802 (Qt's name)
        t = e.type()
        try:
            if self.drag is not None and t in (QEvent.ShortcutOverride, QEvent.KeyPress) and e.key() == Qt.Key_Escape:
                e.accept()                    # call (c): Esc while dragging puts the box back (not the card's Back)
                if t == QEvent.KeyPress:
                    self.cancel()
                return True
            if obj is not self.op.view.viewport():
                return False
            if t == QEvent.MouseButtonPress and e.button() == Qt.LeftButton and not getattr(self.op.view, "_space", False):
                name = handle_at(self.op, e.position().toPoint())
                if name:
                    return self.start(name, e.position().toPoint())
            elif t == QEvent.MouseMove:
                if self.drag is not None:
                    return self.move(e.position().toPoint())
                self.hover(e.position().toPoint())
            elif t == QEvent.MouseButtonRelease and self.drag is not None and e.button() == Qt.LeftButton:
                return self.release(e.position().toPoint())
        except RuntimeError:                  # the page or its card was closed meanwhile
            self.drag = None
        return False

    def hover(self, vp):
        name = None if self.op.view._pan is not None else handle_at(self.op, vp)
        if name:
            self.op.view.viewport().setCursor(CURSORS[name]); self.cursor = True
        elif self.cursor:
            self.op.view.viewport().unsetCursor(); self.cursor = False

    def start(self, name, vp):
        x = self.op.items[self.op.sel[0]]
        b0 = tuple(box_of(self.op, x))
        self.drag = {"name": name, "x": x, "was": b0, "box": b0, "at": vp, "f": self.op.bar}
        QApplication.instance().installEventFilter(self)           # Esc, wherever the keys go
        return True

    def move(self, vp):
        d = self.drag
        if (vp - d["at"]).manhattanLength() < 3 and d["box"] == d["was"]:
            return True
        pm = self.op.view.pix.pixmap()
        d["box"] = moved(d["was"], d["name"], self.op.view.mapToScene(vp), (pm.width(), pm.height()))
        draw(self.op, d["box"])
        return True

    def _end(self):
        QApplication.instance().removeEventFilter(self)
        d, self.drag = self.drag, None
        return d

    def cancel(self):
        if self.drag is None:
            return False
        self._end()
        draw(self.op)
        diag.activity("acronym_box_resize_cancelled")
        return True

    def release(self, vp):
        d = self._end()
        op, f, b = self.op, d["f"], d["box"]
        if b == d["was"] or (vp - d["at"]).manhattanLength() < 3:
            draw(op)                          # a click on a handle is a click on the find, as before
            if op.view.on_click is not None:
                op.view.on_click(op.view.mapToScene(vp))
            return True
        if b[2] - b[0] < SMALL or b[3] - b[1] < SMALL:          # call (b)
            draw(op)
            say(op, f, TOO_SMALL)
            return True
        f.resized, f.reread = (d["x"], b), None
        op.draw_boxes()
        from . import decidecard as DD
        if not f.fix_w.isVisible():
            DD.open_fix(op, f)
        self.reread(f, b)
        diag.activity("acronym_box_resized")
        return True

    # ------------------------------------------------------------ the new box read again (call d)
    def reread(self, f, box, wait=False):
        from . import acrselbar as SB
        from .progress import JobWorker
        c = SB.crop(self.op, box)
        if c is None or min(c.size) < SMALL:
            say(self.op, f, TOO_SMALL)
            return None
        reading(f, True)
        self.f = f
        w = self.worker = JobWorker(lambda _p, _s, c=c, b=tuple(box): (b, SB.read_text(c)))
        w.done.connect(self.read.emit)
        from . import foundview as FV
        FV._ALIVE.append(w); w.finished.connect(lambda w=w: FV._ALIVE.remove(w) if w in FV._ALIVE else None)
        w.start()
        if wait:
            import time
            t0 = time.time()
            while w.isRunning() and time.time() - t0 < 60:
                QApplication.processEvents(); time.sleep(0.02)
            QApplication.processEvents()
        return w

    def got(self, res):
        f = self.f
        try:
            if f is None or f is not self.op.bar:
                return None                   # another card meanwhile
            b, res = res if isinstance(res, tuple) else (None, res)
            r = getattr(f, "resized", None)
            if r and b is not None and tuple(r[1]) != b:
                return None                   # an earlier box: the last one dragged is still being read
            self.f = None
            reading(f, False)
            if not r:
                return None                   # Back pressed meanwhile
            text = " ".join(res.split()) if isinstance(res, str) else ""
            if not text:
                f.reread = ""
                say(self.op, f, NOTHING)
                return None
            f.reread = text
            f.cand.setText(text)
            f.cand.setFocus(); f.cand.selectAll()
            return text
        except RuntimeError:                  # the card was closed meanwhile
            return None


def reading(f, on):
    """The card says it is reading the box, and takes no decision until it has."""
    for b in [f.cand, f.fix_add] + list((getattr(f, "fix_btns", None) or {}).values()) + list((getattr(f, "fix_excl", None) or {}).values()):
        b.setEnabled(not on)
    if on:
        f.fix_hint.setText(READING)
    else:
        from . import acrdecide as DC
        DC.relabel(f)


def say(op, f, text):
    """A line on the card's Edit the find (or the status line when it is not open)."""
    try:
        if getattr(f, "fix_w", None) is not None and f.fix_w.isVisible():
            f.fix_hint.setText(text)
    except RuntimeError:
        pass
    op.page.host.status(text)


def attach(op):
    op.grip = Grip(op)
    return op.grip


# ------------------------------------------------------------------ the training line (card 3)
def train(op, f, term, right):
    """The line kept from the resized box when the find is decided with Edit the find: a right reading ("confirmed") when
    what was read in the new box is kept as it is, else a fix ("misread", what was read and what it should be). Only where
    training data may be kept (efftrain.add). Returns the undo, or None (no resize, or nothing kept)."""
    import efftrain as ET
    from . import acrselbar as SB
    x = op.selected()[0] if op.selected() else None
    box = resized(op, x)
    if box is None or not right or (x.get("conf") is None and not x.get("drawn")):    # 4.316.0: typed words teach nothing
        return None
    read = getattr(f, "reread", None) or term            # nothing read in the box: what the scan first read
    kind = "confirmed" if read == right else "misread"
    s = op.session
    root = ET._root(s)
    have = {r.get("id") for r in ET.load(root)} if root else set()
    got = ET.add(s, kind, read, right, [op.key], crop=SB.crop(op, box))
    if got is None or got["id"] in have:
        return None
    if kind == "confirmed":
        diag.activity("acronym_resized_confirmed_kept")
    else:
        diag.activity("acronym_resized_misread_kept")
    return lambda: ET.remove(s, got["id"])
