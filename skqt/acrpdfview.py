"""A PDF on Decide in the same scrolling pages as a Word file (4.300.0, step WP-B of claude/stationkeeper-acronyms-
direction.md, "Word files on Decide in their own look", call (a): "a customer PDF and a Word file behave alike"; his words
2026-12-22 17:40 MT: "I def want PDF scrolling like word especially for acronyms and first use").

- Every page of the PDF is in one view (acrdocview); drawing, clicks, the glide, Back, Go to page and the list that
  follows the scroll are acrwordview's. A picture file, and a picture inside a Word file, stay one picture.
- The finds are found as before (acrpageread): the page's typed text, else the scan's readings, with the reader's doubt.
  The page shown is read first; the pages near the view are read as they come into view, one at a time, off the window's
  thread, and their finds are boxed in today's colors. A page with no kept readings is never read just by scrolling past:
  it says so, and a click reads it.
- One scene unit is one pixel of the picture the page is read at, so a page's boxes, the boxes kept with the effort and
  the training crops are the same numbers as before, less where the page starts in the view (to_px).
- A box dragged on another page makes that page the place, so a term added there is listed at the page it is on.
The customer's file is only read, and never held open. Rules and the trained readers only (No AI); nothing leaves the PC."""
import os
import weakref

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QPen
from PySide6.QtWidgets import QApplication, QGraphicsRectItem, QGraphicsSimpleTextItem

import acrpages as AG
import diag
from . import foundview as FV

PICS = 12                    # page pictures kept in memory (each about 26 MB); the finds of the others stay boxed
SETTLED = 200                # ms after the last scroll before the pages in view are read
NOT_READ = "Not read yet. Click to read it."
READING = "Reading the page..."


def _wv():
    from . import acrwordview
    return acrwordview


def _pv():
    from . import acrpageview
    return acrpageview


def cutoff():
    import app_gui as A
    return A.ocr_cutoff()


def dots():
    """Pixels a point of the picture a PDF page is read at (pictures.list_sources)."""
    import app_gui as A
    return int(A.OCR_CFG["pdf_scan_dpi"]) / 72.0


# ------------------------------------------------------------------ what is shown
def on(op):
    """The pages view shows a PDF."""
    return op.view is getattr(op, "doc_view", None) and bool((op.wp.get("lay") or {}).get("pdf"))


def pictured(op):
    """The place shown is a picture, or a PDF's page: its finds have boxes on a picture the reader can read."""
    st = getattr(op, "state", "")
    return st == "picture" or (st == "pages" and on(op))


def big(op):
    """A PDF page has more scene units a point than a Word file's: what is drawn around a find is as much larger."""
    return op.doc_view.s / 2.0 if on(op) else 1.0


def page_of(op, key):
    """The page (from 0) a place of the PDF shown is on, or None."""
    import pictures as PIC
    lay = op.wp["lay"]
    if key not in lay["at"]:
        lay["at"][key] = PIC.match_source([lbl for lbl, _ld in FV.sources(op.wp["path"])], key)
    return lay["at"][key]


def _top(op):
    pg = page_of(op, op.key) if on(op) else None
    return op.doc_view.tops[pg] if pg is not None else 0.0


def _down(box, by):
    return (box[0], box[1] + by, box[2], box[3] + by)


def to_px(op, box):
    """A box of the view as pixels of the page's own picture (a picture: the same box)."""
    return _down(box, -_top(op)) if on(op) else box


def picture(op):
    """The picture the finds shown are boxed on (a QImage), or None."""
    if on(op):
        got = _pv()._PICS.get(op.key) if op.state == "pages" else None
        return got[0] if got else None
    pix = getattr(op.view, "pix", None)
    return pix.pixmap().toImage() if op.state == "picture" and pix is not None else None


def lines_px(op):
    """The readings of the page shown, in its picture's pixels."""
    if on(op):
        got = _pv()._PICS.get(op.key)
        return list(got[1]) if got else []
    return op.lines


def keep(op, key, res):
    """A page read, kept for this session; the oldest go first, never the page shown."""
    pics = _pv()._PICS
    pics.pop(key, None)
    pics[key] = res
    for k in [k for k in pics if k not in (key, op.key)][:max(0, len(pics) - PICS)]:
        pics.pop(k)


# ------------------------------------------------------------------ showing a place
def install(op):
    op._pd_job = None
    op._pd_later = QTimer(op, singleShot=True, interval=SETTLED, timeout=lambda: near(op))
    op.doc_view.verticalScrollBar().valueChanged.connect(lambda _v: later(op))
    op.doc_view.seen.connect(lambda: later(op))
    op.grip.watch(op.doc_view)                       # RB-A: a find's box resized here too


def later(op):
    if on(op):
        op._pd_later.start()


def _job(fn, done):
    from .progress import JobWorker
    w = JobWorker(lambda _p, _s: fn())
    w.done.connect(done)
    FV._ALIVE.append(w); w.finished.connect(lambda w=w: FV._ALIVE.remove(w) if w in FV._ALIVE else None)
    w.start()
    return w


def _sizes(path):
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(path)
    try:
        return [tuple(doc.get_page_size(i)) for i in range(len(doc))]
    finally:
        doc.close()


def _laid(op, path):
    """The pages in the view are this file's, as it is now, for this scan. Another version of the file: what was read of
    the one before is forgotten."""
    lay = op.wp.get("lay")
    if not (lay and lay.get("pdf") and op.wp.get("path") == path):
        return False
    if lay["stamp"] != _wv()._stamp(path):
        for k in [k for k in _pv()._PICS if k.startswith(os.path.basename(path) + " (")]:
            _pv()._PICS.pop(k)
        FV._SOURCES.pop(path, None)
        return False
    return lay["scan"]() is op.session


def show(op, path, loader, pg):
    """Show the place op.key, page pg of a PDF."""
    op.wp["can_pages"], op.wp["force"] = False, None
    if _laid(op, path):
        return _open(op, path, loader, pg)
    op.state = "reading"
    op.show_empty("Drawing the document's pages...")
    stamp = _wv()._stamp(path)

    def done(res, want=op.key):
        try:
            if op.key != want or op.state != "reading" or op.view is op.doc_view:
                return None
            if not isinstance(res, list) or pg >= len(res):
                return _failed(op, res)
            op.wp.update(path=path, pdf=path, lay={"pdf": True, "scan": weakref.ref(op.session), "stamp": stamp, "sizes": res, "finds": {}, "wants": {},
                                                  "at": {}, "words": {}, "unread": set()})
            op.doc_view.load(path, res, s=dots(), hold=False)
            _wv()._unmark(op, gone=True)             # the old scene's items went with it
            return _open(op, path, loader, pg, first=True)
        except RuntimeError:                         # the page was closed meanwhile
            return None
    return _job(lambda: FV.one_at_a_time(_sizes)(path), done)


def _failed(op, res):
    _wv()._unmark(op)
    op.state, op.after_load = "none", None           # nothing waits for a page that did not come
    op.view = op.pic_view
    op.show_empty(f"The page could not be read ({type(res).__name__}).")
    _wv()._controls(op)
    return None


def _open(op, path, loader, pg, first=False):
    WV, PV = _wv(), _pv()
    v, key = op.doc_view, op.key
    WV._unmark(op)                                   # what a page left behind while it was still being read
    op.view = v
    op.stack.setCurrentWidget(v)
    if first:
        v.fit_width()
        v.verticalScrollBar().setValue(int(v.verticalScrollBar().value() + (v.tops[pg] - v.shown().top()) * v.transform().m11()))
        QTimer.singleShot(0, lambda: WV._refit(op))
    lay, terms = op.wp["lay"], op.terms_here()
    if key in PV._PICS and set(terms) <= set(lay["wants"].get(key, terms)):
        lay["wants"].setdefault(key, terms)
        return _arrive(op, pg)
    op.state = "reading"                             # the pages show meanwhile, with the finds known so far
    v.draw_visible(also=pg)
    WV.draw(op)
    op.where.setText(f"{key}   {READING}")
    WV._controls(op)
    diag.activity("acronym_page_read")

    def done(res):
        try:
            if isinstance(res, tuple):
                keep(op, key, res); lay["wants"][key] = terms; lay["unread"].discard(key)
            if op.key != key or op.state != "reading" or op.wp.get("lay") is not lay:
                return None
            return _arrive(op, pg) if isinstance(res, tuple) else _failed(op, res)
        except RuntimeError:                         # closed meanwhile
            return None
    return _job(lambda: PV.read_page(path, loader, key, terms), done)


def _arrive(op, pg):
    WV, v = _wv(), op.doc_view
    got = _pv()._PICS[op.key]
    op.gray = __import__("inkbox").gray_of(got[0]) if got[1] else None       # 4.138.2: boxes on the find's own ink
    op.state = "pages"
    op.lines = [(_down(b, v.tops[pg]), t, c) for b, t, c in got[1]]
    op.items = items(op)
    WV.draw(op)
    op.where.setText(f"{op.key}   page {pg + 1} of {len(v.sizes)}" + (f"   {got[3]}" if got[3] else ""))
    op.left_lab.setText(f"{op.left_here()} to decide on this page")
    op.wp_goto.blockSignals(True); op.wp_goto.setMaximum(max(1, len(v.sizes)))
    op.wp_goto.setValue(pg + 1); op.wp_goto.blockSignals(False)
    WV._controls(op)
    key = op.key
    from . import acrmove as MV
    MV.loaded(op)
    if op.key == key and op.state == "pages" and not op.sel and op.new_area is None and pg not in v.in_view():
        WV.go_to_page(op, pg + 1)                    # nothing selected there: its page comes into view
    later(op)
    return op.items


# ------------------------------------------------------------------ the finds
def _found(op, key, typed, lines, gray, here):
    """A page's finds in its picture's pixels: its typed text, the readings, and the boxes kept with the effort."""
    finds = [x for x in typed if x.get("term") in here] + AG.line_finds(lines, here, gray)
    return AG.with_drawn(finds, op.session.ws, key, here)


def _lay_out(op, key, finds):
    """A page's finds as acrwordview.draw takes them (points on the page)."""
    s, pg = op.doc_view.s, page_of(op, key)
    op.wp["lay"]["finds"][key] = [{"term": x["term"], "page": pg, "boxes": [tuple(c / s for c in x["box"])], "conf": x.get("conf")}
                                  for x in finds]


def items(op):
    """The finds of the page shown, as boxes in the view, in reading order."""
    got, pg = _pv()._PICS.get(op.key), page_of(op, op.key)
    if got is None or pg is None:
        return []
    finds = _found(op, op.key, got[2], got[1], getattr(op, "gray", None), op.terms_here())
    _lay_out(op, op.key, finds)
    top = op.doc_view.tops[pg]
    out = AG.resolve([dict(x, box=_down(x["box"], top), page=pg) for x in finds], op.session.results, op.gone_here())
    out.sort(key=lambda x: (round(x["box"][1] / 12), x["box"][0]))
    return out


def near(op):
    """The next page near the view whose finds are not known yet is read (not by the picture reader: only its typed text
    and the scan's kept readings), then the next one, until every page in view has its boxes."""
    if not on(op) or op.state != "pages" or op._pd_job is not None or op.session is None or not op.doc_view.isVisible():
        return None                                  # out of sight: nothing is read ahead (seen starts it again)
    WV, v, lay = _wv(), op.doc_view, op.wp["lay"]
    path, at = op.wp["path"], WV.shown_places(op)
    pages = v.in_view(400)
    mid = v.shown().center().y()
    todo = []
    for k in WV.doc_keys(op, path):
        pg = page_of(op, k)
        if k != op.key and pg in pages and k not in lay["unread"] and not set(at.get(k) or []) <= set(lay["wants"].get(k) or []):
            todo.append((abs(v.page_rect(pg).center().y() - mid), k, pg))
    if not todo:
        return None
    _far, key, pg = min(todo)
    terms = list(at[key])
    loader, PV = FV.sources(path)[pg][1], _pv()

    def read():
        got = PV.read_page(path, loader, key, terms, ocr=False)
        return got and (got, __import__("inkbox").gray_of(got[0]) if got[1] else None)

    def done(res):
        op._pd_job = None
        try:
            if op.wp.get("lay") is not lay or op.session is None:
                return None
            if isinstance(res, tuple):
                got, gray = res
                keep(op, key, got); lay["wants"][key] = terms
                _lay_out(op, key, _found(op, key, got[2], got[1], gray, terms))
            else:
                lay["unread"].add(key)
            if on(op) and op.key != key:
                WV.draw(op); WV._follow_later(op)
            later(op)
        except RuntimeError:                         # closed meanwhile
            return None
    op._pd_job = _job(read, done)
    return key


def not_read(op, keys, at):
    """A line at the top of each page the picture reader has not read: a click reads it."""
    lay, sc = op.wp["lay"], op.doc_view.scene_
    k_ = big(op)
    n = 0
    for key in keys:
        pg = page_of(op, key)
        if key not in lay["unread"] or key == op.key or pg is None or not at.get(key):
            continue
        r = op.doc_view.page_rect(pg)
        tag = QGraphicsSimpleTextItem(NOT_READ); tag.setBrush(QBrush(QColor("#111111")))
        f = tag.font(); f.setPointSizeF(16 * k_); tag.setFont(f)
        b = tag.boundingRect().translated(r.left() + 16 * k_, r.top() + 12 * k_)
        tag.setPos(b.topLeft())
        bg = QGraphicsRectItem(b.adjusted(-6 * k_, -3 * k_, 6 * k_, 3 * k_))
        bg.setBrush(QBrush(QColor(252, 231, 161))); bg.setPen(QPen(Qt.NoPen))
        for x, z in ((bg, 7), (tag, 8)):
            x.setZValue(z); sc.addItem(x); op._wp_others.append(x)
        b = bg.rect()
        op._wp_hits.append(((b.left(), b.top(), b.right(), b.bottom()), key, None))
        n += 1
    return n


# ------------------------------------------------------------------ a box dragged
def _words(op, pg):
    """The typed words of a page with their boxes in the view, as readings."""
    lay, v = op.wp["lay"], op.doc_view
    if pg not in lay["words"]:
        import wordbox as WB
        try:
            lay["words"][pg] = FV.one_at_a_time(WB.words_on)(op.wp["path"], pg)
        except Exception:  # noqa: BLE001  nothing to read there
            diag.swallowed()
            return []
    return [(v.to_scene(pg, b), t, 100.0) for b, t in lay["words"][pg]]


def _place_on(op, pg):
    """The place that is page pg: the one with finds, else the page's own name."""
    return next((k for k in _wv().doc_keys(op, op.wp["path"]) if page_of(op, k) == pg), None) or FV.sources(op.wp["path"])[pg][0]


def drag(op, box):
    """A box dragged on a PDF's pages: the page's own words inside it, else its readings."""
    if op.state != "pages":
        return None                                  # its page is still being read
    if __import__("skqt.redrawbox", fromlist=["x"]).off_page(op, box):
        return op.bar
    v = op.doc_view
    pg = v.page_at((box[1] + box[3]) / 2)
    r = v.page_rect(pg)
    b = QRectF(box[0], box[1], box[2] - box[0], box[3] - box[1]).intersected(r)
    if b.width() < 2 or b.height() < 2:
        return None                                  # between two pages, or beside a narrow one
    box = (b.left(), b.top(), b.right(), b.bottom())
    words = _words(op, pg)
    if pg != page_of(op, op.key):
        from . import decidecard as DD
        was, op.lines, op.drag_box = op.lines, words, box
        if DD.take_selection(op, op.area_words()) or op.keeps_card():      # words for the card that is open: it stays
            op.draw_boxes()
            return op.bar
        op.lines, op.drag_box = was, None
        from . import acrmove as MV
        op.after_load = lambda: drag(op, box)
        op.go(_place_on(op, pg))
        if op.state != "reading":
            MV.loaded(op)
        return None
    if words:
        op.lines = words
    else:                                            # the readings again, after a drag on another page
        op.lines = [(_down(x, r.top()), t, c) for x, t, c in lines_px(op)]
    return op.dragged(box)


def copy_words(op):
    QApplication.clipboard().setText(" ".join(op.area_words().split()))
