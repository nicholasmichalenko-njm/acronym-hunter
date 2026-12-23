"""First use shows the draft's own pages beside the findings (4.311.0, step WP-C of
claude/stationkeeper-acronyms-direction.md, "PDFs scroll too, and First Use"; his words 2026-12-22 17:40 MT, "I def want PDF
scrolling like word especially for acronyms and first use", and his card pick 17:46 MT, "Draft's own pages beside the
findings").

- Every page of the draft (the page copy Word makes on this PC, the one Decide uses) in one scrolling view, between the
  list and the fix. The finding picked is ringed where it is, and at the other place its fix touches; every other
  finding is boxed in its state's color: to decide, accepted, denied. A click on a box picks its finding.
- The next finding glides into view only when it is off screen (as on Decide), else its ring fades in.
- No page copy yet: a line says Word is making the pages, and the findings can be answered meanwhile. No Word on this
  PC, or Word cannot make them: First use as before, and the line says why.
- A draft saved again since it was read is not boxed from its old text: the line offers to read it again.
The findings, their counts and the answers come from the draft's text as before (acrfix); the copy only places the boxes
(firstuseplaces). Files are only read. Rules only (No AI); nothing leaves the PC."""
import html
import os

from PySide6.QtCore import QEasingCurve, QObject, QRectF, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QBrush, QColor, QPen
from PySide6.QtWidgets import QGraphicsRectItem

import acrpages as AG
import diag
import firstuseplaces as FP
from . import acrwordview as WV
from . import design as D
from . import foundview as FV
from . import motion as MO
from .acrdocview import DocView, glide_at, stop_glide

NO_WORD = "Word is not on this PC, so the draft's pages are not shown beside the findings."
MAKING = "Word is making the draft's pages; they show here when they are ready. You can answer the findings meanwhile."
DRAWING = "Drawing the draft's pages..."
AGAIN = "This draft was saved again since it was read, so its pages are not shown. <a href='again'>Read it again</a>"
RING, PAD = "sel", 3
STATE_COLOR = {"To decide": "decide", "Accepted": "list", "Denied": "skipped", "On Purpose": "list"}


def stamp(path):
    try:
        st = os.stat(path)
        return (st.st_mtime, st.st_size)
    except OSError:
        return None


class Pages(QObject):
    """The pages beside a DraftsCheck's findings: .view (the pages) and .line (which page, or why there are none)."""

    def __init__(self, rv):
        super().__init__(rv)
        self.rv = rv
        self.view = DocView()
        self.view.setMinimumWidth(300); self.view.setVisible(False)
        self.view.on_click = self.click
        self.line = D.label("", "muted"); self.line.setTextFormat(Qt.RichText); self.line.setWordWrap(True)
        self.line.linkActivated.connect(lambda h: self.read_again() if h == "again" else None)
        self.places, self.at, self.rings, self._items = {}, None, [], []
        self.path = self.read = None                 # the draft shown, and its stamp when its findings were read
        self._asked = 0                              # the last layout asked for: an earlier one's answer is dropped

    # ------------------------------------------------------------ the draft
    def say(self, line):
        self.line.setText(line)                      # always there, so the counts beside it never move
        return line

    def _show(self, on):
        self.view.setVisible(on)
        self.rv.body.setStretch(self.rv.body.indexOf(self.view), 3 if on else 0)
        self.rv.body.setStretch(self.rv.body.indexOf(self.rv.card), 1 if on else 2)
        if not on:
            stop_glide(self.view)

    def off(self, line=""):
        """No pages: the list and the fix as before, and why."""
        self._asked += 1
        self.places, self.at = {}, None
        self._show(False)
        return self.say(line)

    def load(self, path, read):
        """The findings of a draft were read (read: its stamp when they were): its pages are found, or made."""
        if path != self.path:
            self._show(False)
        self.path, self.read, self.places, self.at = path, read, {}, None
        self._asked += 1
        self.draw()
        op = getattr(self.rv.page, "onpage", None)
        if op is None or not path.lower().endswith(WV.WORD_EXT):
            return self.off()
        if stamp(path) != read:
            return self.off(AGAIN)
        folder = WV._folder(op)
        pdf = WV._copy(op, path, folder)
        if pdf:
            return self._layout(path, pdf)
        self._show(False)
        import wordpages as WPG
        if path not in WPG.FAILED:
            got = WV._make_copy(op, path, folder, then=lambda: self._made(path))
            if got == WV.MAKING:
                return self.say(MAKING)
            if got == WV.NO_WORD:
                return self.say(NO_WORD)
        return self.say(html.escape(f"Word could not make the draft's pages ({WPG.FAILED.get(path, '')}), so they are not shown."))

    def _made(self, path):
        """Word is done with a copy (or could not make it): shown when its draft is still the one picked."""
        if path != self.path:
            return None
        op = self.rv.page.onpage
        import wordpages as WPG
        if stamp(path) == self.read and path not in WPG.FAILED and not WV._copy(op, path, WV._folder(op)):
            return self.off()                        # stopped (Stationkeeper is closing): never asked again from here
        return self.load(path, self.read)

    def read_again(self):
        path, rep = self.rv.path, self.rv.report or {}
        return self.rv.load(path, rep.get("figures")) if path else None

    def _layout(self, path, pdf):
        from .progress import JobWorker
        found = (self.rv.report or {}).get("findings", [])
        wanted = {id(f): FP.spots(f) for f in found if f["kind"] != "unlisted"}
        self._keep = found                           # the ids stay theirs while the job runs
        mine = self._asked
        w = JobWorker(lambda _p, _s: FV.one_at_a_time(FP.layout)(path, pdf, wanted))

        def done(res):
            try:
                if mine != self._asked:
                    return None                      # another draft was picked, or this one was read again, meanwhile
                if stamp(path) != self.read:
                    return self.off(AGAIN)
                if not isinstance(res, dict):
                    return self.off(html.escape(f"The draft's pages could not be drawn ({type(res).__name__})."))
                return self._arrive(pdf, res)
            except RuntimeError:                     # the page was closed meanwhile
                return None
        w.done.connect(done)
        FV._ALIVE.append(w); w.finished.connect(lambda w=w: FV._ALIVE.remove(w) if w in FV._ALIVE else None)
        diag.activity("first_use_pages")
        w.start()
        if self.view.isHidden():
            self.say(DRAWING)
        return pdf

    def _arrive(self, pdf, res):
        same = self.view.pdf == pdf and not self.view.isHidden()       # read again with the same pages: they stay where they are
        self.places = res["places"]
        if not same:
            self._items, self.rings = [], []         # the old scene's items go with it
            self.view.load(pdf, res["sizes"])
            self._show(True)
        self.at = self.rv.current()
        self.draw(); self._line()
        if not same:
            mine = self._asked
            QTimer.singleShot(0, lambda: self._first(mine))
        return True

    def _first(self, mine):
        """Laid out at its width: the page fills it, and the finding picked is in view at once."""
        if mine != self._asked or self.view.isHidden():
            return None
        self.view.fit_width()
        return self.move(at_once=True)

    # ------------------------------------------------------------ the boxes
    def color(self, f):
        return AG.COLORS[STATE_COLOR[self.rv.state_of(f)]]

    def _main(self, f):
        got = self.places.get(id(f)) or []
        return next((p for p in got if p["main"]), got[0] if got else None)

    def _rect(self, page, box):
        x0, y0, x1, y1 = self.view.to_scene(page, box)
        return QRectF(x0 - PAD, y0 - PAD, x1 - x0 + 2 * PAD, y1 - y0 + 2 * PAD)

    def _box(self, rect, color, wide, z, fill=None):
        it = QGraphicsRectItem(rect)
        pen = QPen(QColor(color)); pen.setWidthF(wide); pen.setCosmetic(True); it.setPen(pen); it.setZValue(z)
        if fill is not None:
            it.setBrush(QBrush(fill))
        self.view.scene_.addItem(it)
        return it

    def draw(self):
        """Every finding boxed in its state's color."""
        self._take_off(self._items)
        self._items = []
        self._ring()
        if not self.places:
            return 0
        for f in self.rv.report["findings"]:
            p = self._main(f)
            if p is None:
                continue
            todo = self.rv.state_of(f) == "To decide"
            for b in p["boxes"]:
                self._items.append(self._box(self._rect(p["page"], b), self.color(f), 1.5, 2,
                                             QColor(252, 231, 161, 90) if todo else None))
        return len(self._items)

    def _take_off(self, items):
        for it in items:
            if it.scene() is self.view.scene_:
                self.view.scene_.removeItem(it)

    def _ring(self):
        """The finding picked, ringed at each place its fix touches."""
        self._take_off(self.rings)
        self.rings = []
        for p in self.places.get(id(self.at)) or []:
            for b in p["boxes"]:
                self.rings.append(self._box(self._rect(p["page"], b).adjusted(-3, -3, 3, 3), AG.COLORS[RING],
                                            3 if p["main"] else 1.5, 6))

    # ------------------------------------------------------------ the finding picked
    def select(self, f):
        """The finding picked in the list: ringed, and brought into view when it is off screen."""
        moved, self.at = f is not self.at, f
        if self.view.isHidden():
            return None
        self._ring(); self._line()
        return self.move() if moved else None

    def _line(self):
        f = self.at
        if f is None:
            return self.say("")
        p, term = self._main(f), html.escape(f["term"])
        if p is None and f["kind"] == "gone":            # 4.315.0 (BD-E)
            return self.say(f"{term} is no longer in this volume.")
        if p is None:
            where = f"in {html.escape(f['figure'])}" if f.get("figure") else "in a picture, a text box or words split across two pages"
            return self.say(f"{term} is {where}, so it is not marked on the pages.")
        more = sorted({q["page"] + 1 for q in self.places[id(f)] if q is not p} - {p["page"] + 1})
        return self.say(f"{term} is on page {p['page'] + 1} of {len(self.view.sizes)}"
                        + (f"; its fix also changes page {', '.join(map(str, more))}" if more else "") + ".")

    def move(self, at_once=False):
        p = self._main(self.at) if self.at is not None else None
        if p is None:
            return None
        r = self._rect(p["page"], p["boxes"][0])
        for b in p["boxes"][1:]:
            r = r.united(self._rect(p["page"], b))
        v = self.view
        if v.shown().contains(r) and not at_once:
            stop_glide(v)
            return self._fade()
        c = r.center()
        glide_at(v, *v.aim(c.x(), c.y(), r.width() / 2), done=v.draw_visible, at_once=at_once)
        return True

    def _fade(self):
        rings = list(self.rings)
        if not rings or not MO.enabled():
            return 0
        anim = QVariantAnimation(self.view)
        anim.setDuration(WV.FADE); anim.setStartValue(0.0); anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve(QEasingCurve.InOutCubic))

        def step(x):
            for it in rings:
                try:
                    it.setOpacity(x)
                except RuntimeError:                 # drawn again meanwhile
                    pass
        anim.valueChanged.connect(step)
        step(0.0)
        anim.start(QVariantAnimation.DeleteWhenStopped)
        return len(rings)

    def click(self, pt):
        """A click on a box picks its finding, under its own state."""
        hit = []
        for f in (self.rv.report or {}).get("findings", []):
            p = self._main(f)
            for b in p["boxes"] if p else []:
                r = self._rect(p["page"], b)
                if r.contains(pt):
                    hit.append((r.width() * r.height(), f is not self.at, f))
        if not hit:
            return None
        return self.rv.pick(min(hit, key=lambda h: h[:2])[2])
