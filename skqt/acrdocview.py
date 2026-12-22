"""The pages of a Word file's page copy in one scrolling view, for Decide (4.288.0, step WP-A; acrwordview holds the
rules). Pages are drawn by PDFium as they come into view (one thread at a time: foundview.READ_LOCK); the view glides,
eased in and out, to a find out of view (his words 2026-12-21 17:42 MT: "ease in and out into the next one"); the
mouse's Back button is Back. Plain Qt; no AI; files are only read."""
from PySide6.QtCore import QEasingCurve, QRectF, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QBrush, QColor, QPen, QPixmap
from PySide6.QtWidgets import QGraphicsPixmapItem, QGraphicsRectItem

import diag
from . import foundview as FV
from . import motion as MO

S = 2.0                      # scene units a point (a page drawn at 144 dots an inch, like a page picture)
GAP = 18                     # between two pages, in scene units
KEEP = 14                    # pages kept drawn
GLIDE = 333                  # ms: the move to a find out of view


def stop_glide(view):
    """The view's glide, when one runs, ends where it is; it is let go."""
    g = getattr(view, "glide", None)
    view.glide = None
    if g is not None:
        try:
            g.stop(); g.deleteLater()
        except RuntimeError:                         # deleted with its view
            pass


def glide_at(view, h, v, done=None, at_once=False):
    """The view's scroll bars taken to (h, v), eased in and out; at once with motion off. done: called at the end (not
    when another glide takes its place). Returns the milliseconds it takes."""
    hb, vb = view.horizontalScrollBar(), view.verticalScrollBar()
    tx, ty = int(max(hb.minimum(), min(hb.maximum(), h))), int(max(vb.minimum(), min(vb.maximum(), v)))
    stop_glide(view)
    if at_once or not MO.enabled():
        vb.setValue(ty); hb.setValue(tx)
        if done is not None:
            done()
        return 0
    anim = QVariantAnimation(view)
    anim.setDuration(GLIDE); anim.setEasingCurve(QEasingCurve(QEasingCurve.InOutCubic))
    y0, x0 = vb.value(), hb.value()
    anim.setStartValue(0.0); anim.setEndValue(1.0)
    anim.valueChanged.connect(lambda f: (vb.setValue(int(y0 + (ty - y0) * f)), hb.setValue(int(x0 + (tx - x0) * f))))
    if done is not None:
        anim.finished.connect(done)
    view.glide = anim
    anim.start()
    return GLIDE


class _Whole:
    """Stands for the picture of foundview.PicView: the whole stack of pages (a drag box stays inside it)."""
    def __init__(self, view):
        self.view = view

    def pixmap(self):
        return self

    def width(self):
        return self.view.scene_.sceneRect().width()

    def height(self):
        return self.view.scene_.sceneRect().height()


class DocView(FV.PicView):
    """Every page of a page copy, one under another, in one scrolling view (scene units: S a point)."""

    ROOM = 0.04                  # a little room past the pages' edges (a picture has half a view)

    def __init__(self):
        super().__init__()
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.pdf, self.sizes, self.tops, self.drawn, self.fitted = None, [], [], {}, True
        self.on_back = None
        self._doc = None
        self._later = QTimer(self, singleShot=True, interval=40, timeout=self.draw_visible)
        self.verticalScrollBar().valueChanged.connect(lambda _v: self._later.start())
        self.glide = None

    def load(self, pdf, sizes):
        """A new copy: blank pages at their sizes; each is drawn when it comes into view."""
        self.close_doc()
        self.scene_.clear(); self._mark = None; self._area_item = None; self.area = None; self._marks = []
        self.pdf, self.sizes, self.tops, self.drawn = pdf, list(sizes), [], {}
        y, wide = 0.0, max([w for w, _h in sizes] or [612.0]) * S
        for w, h in sizes:
            self.tops.append(y)
            sheet = QGraphicsRectItem(QRectF(0, y, w * S, h * S))
            sheet.setBrush(QBrush(QColor("#FFFFFF"))); pen = QPen(QColor("#C8CDD4")); pen.setCosmetic(True); sheet.setPen(pen)
            sheet.setZValue(-2); self.scene_.addItem(sheet)
            y += h * S + GAP
        self.scene_.setSceneRect(QRectF(0, 0, wide, max(1.0, y - GAP)))
        self.pix = _Whole(self)
        self.fitted = True
        return len(sizes)

    def close_doc(self):
        if self._doc is not None:
            try:
                with FV.READ_LOCK:
                    self._doc.close()
            except Exception:  # noqa: BLE001
                diag.swallowed()
        self._doc = None

    def to_scene(self, pg, box):
        top = self.tops[pg] if 0 <= pg < len(self.tops) else 0.0
        return (box[0] * S, top + box[1] * S, box[2] * S, top + box[3] * S)

    def page_at(self, y):
        k = 0
        for i, t in enumerate(self.tops):
            if t <= y:
                k = i
        return k

    def shown(self):
        return self.mapToScene(self.viewport().rect()).boundingRect()

    def fit_width(self):
        """The page fills the view's width (its text readable at once)."""
        r = self.scene_.sceneRect()
        if r.width() <= 0:
            return None
        sc = self.viewport().width() * 0.98 / r.width()
        self.resetTransform(); self.scale(sc, sc); self._room()
        self.fitted = True
        self._later.start()
        return sc

    def _fit_scale(self):
        """Zooming out stops at half of one whole page in view (not the whole document: its pages would all be
        drawn at once)."""
        tall = max([h for _w, h in self.sizes] or [792.0]) * S
        r = self.scene_.sceneRect()
        return min(self.viewport().width() / max(1.0, r.width()), self.viewport().height() / max(1.0, tall))

    def zoom(self, f):
        self.fitted = False
        super().zoom(f)
        self._later.start()

    def resizeEvent(self, e):
        y = self.shown().top() if self.sizes else None
        super().resizeEvent(e)
        if self.fitted and self.sizes:
            self.fit_width()
        if y is not None:                        # the line at the top stays at the top (a line shown or hidden
            v = self.verticalScrollBar()         # under the page never moves the page)
            v.setValue(int(v.value() + (y - self.shown().top()) * self.transform().m11()))
        self._later.start()

    def draw_visible(self):
        """The pages in view (and one each side) drawn; far ones let go. PDFium is used by one thread at a time
        (foundview.READ_LOCK): when a page is being read elsewhere, this tries again in a moment."""
        if not self.pdf or not self.sizes:
            return 0
        r = self.shown()
        want = [i for i, t in enumerate(self.tops) if t < r.bottom() + 800 and t + self.sizes[i][1] * S > r.top() - 800]
        todo = [i for i in want if i not in self.drawn]
        if todo and not FV.READ_LOCK.acquire(blocking=False):
            self._later.start(); return 0
        try:
            for i in todo:
                if self._doc is None:
                    import pypdfium2 as pdfium
                    self._doc = pdfium.PdfDocument(self.pdf)
                pil = self._doc[i].render(scale=S).to_pil()
                it = QGraphicsPixmapItem(QPixmap.fromImage(FV._qimage(pil)))
                it.setTransformationMode(Qt.SmoothTransformation); it.setPos(0, self.tops[i]); it.setZValue(-1)
                self.scene_.addItem(it); self.drawn[i] = it
        except Exception:  # noqa: BLE001  the page stays blank; its boxes still show
            diag.swallowed()
        finally:
            if todo:
                FV.READ_LOCK.release()
        mid = (r.top() + r.bottom()) / 2
        far = [k for k in self.drawn if k not in want]           # a page in view is never let go
        for i in sorted(far, key=lambda k: -abs(self.tops[k] - mid))[:max(0, len(self.drawn) - max(KEEP, len(want)))]:
            it = self.drawn.pop(i)
            if it.scene() is self.scene_:
                self.scene_.removeItem(it)
        return len(todo)

    def draw_area(self, a, b):
        r = self.scene_.sceneRect()
        x0, x1 = sorted((max(r.left(), min(r.right(), a.x())), max(r.left(), min(r.right(), b.x()))))
        y0, y1 = sorted((max(r.top(), min(r.bottom(), a.y())), max(r.top(), min(r.bottom(), b.y()))))
        if x1 - x0 < 3 or y1 - y0 < 3:
            return None
        return super().draw_area(type(a)(x0, y0), type(a)(x1, y1))

    def mousePressEvent(self, e):
        if e.button() == Qt.BackButton and self.on_back is not None:
            self.on_back(); e.accept(); return
        super().mousePressEvent(e)

    def glide_to(self, sx, sy, half=0):
        """Scroll so the scene point (sx, sy) sits a third of the way down the view, eased in and out."""
        return glide_at(self, *self.aim(sx, sy, half), done=self.draw_visible)

    def aim(self, sx, sy, half=0):
        """Where the scroll bars (across, down) go for glide_to; half: half the find's width, so its whole box shows."""
        v, h = self.verticalScrollBar(), self.horizontalScrollBar()
        r, sc = self.shown(), self.transform().m11()
        ty = int(max(v.minimum(), min(v.maximum(), v.value() + (sy - (r.top() + r.height() / 3)) * sc)))
        tx = h.value()
        side = max(20, half + 10)
        if not (r.left() + side <= sx <= r.right() - side):
            tx = int(max(h.minimum(), min(h.maximum(), h.value() + (sx - r.center().x()) * sc)))
        return tx, ty
