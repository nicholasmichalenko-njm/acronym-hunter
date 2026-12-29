"""A Word file on Decide in its own look (4.288.0, step WP-A of claude/stationkeeper-acronyms-direction.md, "Word files on
Decide in their own look"; his words 2026-12-21 17:38 to 17:42 MT and his card answers WP-Q1 to WP-Q3).

- Word's own pages, as Shred shows them (WP-Q1): the page copy Word makes on this PC (office_pdf, the effort's page
  copies folder) drawn by PDFium, every page in one view that scrolls through the whole document. Pages are drawn as
  they come into view. Each find is boxed where its words are, in today's colors, so the decisions made show while
  scrolling up and down. The finds come from the Word text, as before (wordbox); the copy only places the boxes.
- Click a box, drag to select words (the copy's own words), the card and Edit the find work as on a picture page.
  A box of another passage of the file: a click there moves to it.
- A find the page cannot box is listed above the page; a click opens it in the text view. "Show as text" shows today's
  text view of the place; "Show the pages" comes back.
- A picture inside the file with finds gets a marker on its page; a click opens it in today's picture view.
- Moving on (WP-Q2): the next find is selected; the view glides (eased in and out, about a third of a second) only when
  it is out of view, else its ring fades in. Back (a button, and the mouse's Back button) returns to the find just
  decided. Motion is off when Windows' animation effects are (motion.py).
- No page copy yet (WP-Q3): the text shows at once while Word makes the copy in the background; the view switches to
  the pages at the same find when it is ready. Without Word on this PC, or when Word cannot make it, the text stays and
  says why in one line.
Files are only read. Rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtCore import QEasingCurve, QEvent, QObject, QRectF, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QBrush, QColor, QPen
from PySide6.QtWidgets import (QGraphicsRectItem, QGraphicsSimpleTextItem, QHBoxLayout, QLabel,
                               QSpinBox, QToolButton, QWidget)

import acrdoubt as DB
import acrpages as AG
import diag
from . import acrpdfview as PD
from . import design as D
from . import foundview as FV
from . import motion as MO
from .acrdocview import DocView, stop_glide
from .whereview import parse_loc

FADE = 167                   # ms: the ring of a find already in view
TEST_WORD = False            # a check that stands in its own Word for the copy sets this
WORD_EXT = (".docx", ".docm")
NO_WORD = "Word is not on this PC, so this file shows as its text."
MAKING = "Word is making the pages; the text shows until they are ready."
SHOW_TEXT, SHOW_PAGES = "Show as text", "Show the pages"
BACK_TIP = "Back to the find you just decided (the mouse's Back button too). Undo takes the decision back."


class _Backs(QObject):
    """The mouse's Back button on the text view and the picture: Back."""
    def __init__(self, op):
        super().__init__(op)
        self.op = op

    def eventFilter(self, obj, e):
        if e.type() == QEvent.MouseButtonPress and e.button() == Qt.BackButton:
            back(self.op)
            return True
        return False


# ------------------------------------------------------------------ setting up the page's parts
def install(op):
    """The pages view beside the picture and text views; Back, Go to page, the text/pages switch and the line of finds
    not marked on the page. They show only when they apply (house rule 8: the screen's count holds)."""
    op.pic_view = op.view
    v = op.doc_view = DocView()
    v.on_click = lambda pt: click(op, pt)
    v.on_area = lambda box: drag(op, box)
    v.on_back = lambda: back(op)
    op.stack.addWidget(v)
    op.wp = {"path": None, "pdf": None, "lay": None, "making": set(), "as_text": set(), "force": None}
    op.back_to = None
    v.verticalScrollBar().valueChanged.connect(lambda _v: (op.place_bar(), _follow_later(op)))
    v.horizontalScrollBar().valueChanged.connect(lambda _v: op.place_bar())
    op.list.itemClicked.connect(lambda it: _row_clicked(op, it))
    v.verticalScrollBar().rangeChanged.connect(lambda _a, _b: op.place_bar())
    from . import addsel as AS
    AS.on_picture(v, lambda: op.area_words(), lambda t: op.add_selected(t, op.drag_box),
                  extra=[(__import__("skqt.acrpageview", fromlist=["x"]).MEANING, lambda: op.use_as_meaning(op.area_words())),
                         ("Copy", lambda: PD.copy_words(op)), ("Flag this place...", lambda: op.flag_selected())],
                  excl=__import__("skqt.selexcl", fromlist=["x"]).for_view(op))
    row = op.wp_row = QWidget(); h = QHBoxLayout(row); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(D.SPACE["s"])
    op.wp_unboxed = QLabel(""); op.wp_unboxed.setTextFormat(Qt.RichText); op.wp_unboxed.setWordWrap(True)
    op.wp_unboxed.linkActivated.connect(lambda href: open_unboxed(op, href))
    op.wp_switch = QLabel(""); op.wp_switch.setTextFormat(Qt.RichText)
    op.wp_switch.linkActivated.connect(lambda _h: switch(op))
    op.wp_goto = QSpinBox(); op.wp_goto.setPrefix("Go to page "); op.wp_goto.setMinimum(1); op.wp_goto.setKeyboardTracking(False)
    op.wp_goto.setToolTip("Go to a page of the document")
    op.wp_goto.valueChanged.connect(lambda n: go_to_page(op, n))
    h.addWidget(op.wp_unboxed, 1); h.addWidget(op.wp_goto); h.addWidget(op.wp_switch)
    op.mid.insertWidget(op.mid.indexOf(op.stack), row)
    op.wp_back = QToolButton(); op.wp_back.setText("Back"); op.wp_back.setAutoRaise(True)   # as tall as the line beside it
    op.wp_back.setToolTip(BACK_TIP); op.wp_back.clicked.connect(lambda: back(op))
    op.wp_back.setFocusPolicy(Qt.NoFocus); op.wp_back.setFixedHeight(op.left_lab.sizeHint().height())   # never taller: the page keeps its height
    sp = op.wp_back.sizePolicy(); sp.setRetainSizeWhenHidden(True); sp.setHorizontalPolicy(sp.Policy.Fixed)
    op.wp_back.setSizePolicy(sp)                     # the page never jumps when it shows
    op.hint_row.insertWidget(op.hint_row.indexOf(op.left_lab), op.wp_back)
    op._backs = _Backs(op)
    for w in (op.pic_view.viewport(), op.text.viewport()):
        w.installEventFilter(op._backs)
    PD.install(op)                                   # WP-B (4.300.0): a PDF on the same pages view
    op._wp_follow = QTimer(op, singleShot=True, interval=120, timeout=lambda: follow(op))
    _controls(op)
    return v


def _controls(op):
    pages = op.view is op.doc_view                   # the pages show (a PDF's also while one of them is being read)
    op.wp_goto.setVisible(pages and len(op.doc_view.sizes) > 1)
    op.wp_back.setVisible(op.back_to is not None)
    sw = ""
    if pages:
        sw = "" if PD.on(op) else SHOW_TEXT
    elif op.state == "text" and _word_path(op) and op.wp.get("can_pages"):
        sw = SHOW_PAGES
    op.wp_switch.setText(f"<a href='s'>{sw}</a>" if sw else ""); op.wp_switch.setVisible(bool(sw))
    if not pages:
        op.wp_unboxed.setText("")
    op.wp_row.setVisible(bool(sw) or pages)


# ------------------------------------------------------------------ which places show as pages
def _word_path(op):
    if not op.key:
        return ""
    p = op.page.path_of(parse_loc(op.key)[0]) or ""
    return p if p.lower().endswith(WORD_EXT) and os.path.isfile(p) else ""


def _folder(op):
    from .acrcard import copies_dir
    return copies_dir(op.page) or __import__("wordpages").pc_folder()


def shown_places(op):
    """places, and with Show Not a Term ticked the terms taken out there too (4.317.0); counts use places."""
    got = places(op)
    if op.show_not:
        for k, ts in __import__("acrgone").by_place(op.session).items():
            got[k] = sorted(set(got.get(k, [])) | set(ts))
    return got


def places(op):
    """{place: [terms found there]} for every place, in one pass over the terms (a long file has hundreds of places)."""
    out = {}
    for t, d in op.session.results.items():
        if AG._real(t, d):
            for x in d.get("locations") or []:
                got = out.setdefault(AG.place_of(x), [])
                if t not in got:
                    got.append(t)
    return {k: sorted(v) for k, v in out.items()}


def terms_at(op, key, at=None):
    return list((at if at is not None else places(op)).get(key) or [])


def doc_keys(op, path):
    """Every place of the file with finds, in order (passages, headers, pictures)."""
    name = os.path.basename(path)
    return [p["key"] for p in op.pages() if p["name"] == name]


def _unmark(op, gone=False):
    """The boxes, rings, tags and grips drawn on the pages leave them (gone: the scene was cleared, they died with it)."""
    sc = op.doc_view.scene_
    for name in ("_drawn", "_tags", "_wp_others", "_grips"):
        for it in getattr(op, name, None) or []:
            try:
                if not gone and it.scene() is sc:
                    sc.removeItem(it)
            except RuntimeError:                     # already deleted with its scene
                pass
        setattr(op, name, [])


def leaving(op):
    """A place is about to be shown (op.go): the picture view is the boxed one until the pages are; the controls that
    apply to the pages hide."""
    if op.view is op.doc_view:
        _unmark(op)
    op.view = op.pic_view
    for v in (op.doc_view, op.pic_view, op.text):    # CC-A: each of the three can be gliding clear of the card
        stop_glide(v)
    op.wp_unboxed.setText("")
    op.wp_row.setVisible(False); op.wp_goto.setVisible(False)
    op.wp_back.setVisible(op.back_to is not None)


def text(op, path):
    """Today's text view of the place, with its line (why it is not on its pages) and the switch to the pages."""
    line = op.where.text()
    got = op.show_text(path)
    op.where.setText(line)
    _controls(op)
    return got


def show(op, path):
    """Show the place op.key of a Word file on its pages. Returns True when shown (or being laid out), None when the
    text view should show it (its line then says why when it is not the person's own choice)."""
    import wordplace as WP
    import wordpages as WPG
    op.view = op.pic_view
    op.wp["can_pages"] = False
    if not path.lower().endswith(WORD_EXT) or not WP.SPAN.search(op.key or ""):
        return None
    folder = _folder(op)
    pdf = _copy(op, path, folder)
    op.wp["can_pages"] = bool(pdf)
    forced, op.wp["force"] = op.wp.get("force"), None
    if forced == op.key or path in op.wp["as_text"]:
        return None
    if not pdf:
        _say(op, _make_copy(op, path, folder))
        return None
    lay = op.wp.get("lay")
    if op.wp.get("path") == path and op.wp.get("pdf") == pdf and lay is not None and lay.get("stamp") == _stamp(pdf):
        if _arrive(op):
            return True
        _say(op, NONE_BOXED)
        return None                                  # op.go shows the text, keeping this line
    op.state = "reading"
    op.show_empty("Drawing the document's pages...")
    keys, at = doc_keys(op, path), places(op)
    wants = {k: terms_at(op, k, at) for k in keys if WP.SPAN.search(k)}
    from .progress import JobWorker
    import wordbox as WB
    w = JobWorker(lambda _p, _s: FV.one_at_a_time(WB.layout)(path, pdf, wants))

    def done(res, want=op.key):
        try:
            if op.key != want or op.state != "reading":
                return None
        except RuntimeError:                         # the page was closed meanwhile
            return None
        if not isinstance(res, dict):
            op.wp["as_text"].add(path)
            text(op, path)
            return _say(op, f"The pages could not be drawn ({type(res).__name__}), so this file shows as its text.")
        res["stamp"], res["wants"] = _stamp(pdf), wants
        op.wp.update(path=path, pdf=pdf, lay=res)
        op.doc_view.load(pdf, res["sizes"])
        _unmark(op, gone=True)                       # the old scene's items went with it
        if _arrive(op, first=True):
            return True
        text(op, path); _say(op, NONE_BOXED)
        from . import acrmove as MV
        return MV.loaded(op)
    w.done.connect(done)
    FV._ALIVE.append(w); w.finished.connect(lambda w=w: FV._ALIVE.remove(w) if w in FV._ALIVE else None)
    diag.activity("acronym_word_pages")
    w.start()
    return True


def _copy(op, path, folder):
    """The file's page copy, looked up once per version of the file (copy_of reads the whole file for its
    fingerprint); a copy not there yet is looked for again each time."""
    import wordpages as WPG
    st = _stamp(path)
    got = op.wp.setdefault("copies", {}).get(path)
    if got and got[0] == st and os.path.exists(got[1]):
        return got[1]
    pdf = WPG.copy_of(path, folder)
    if pdf:
        op.wp["copies"][path] = (st, pdf)
    return pdf


def _stamp(pdf):
    try:
        st = os.stat(pdf)
        return (st.st_mtime, st.st_size)
    except OSError:
        return None


def _refit(op):
    """The view's width settled after the first draw: fit again keeping the line at the top, and a find selected that
    the new scale put out of view comes back into view at once (a glide begun at the old scale ends elsewhere)."""
    v = op.doc_view
    if not v.fitted or op.view is not v:
        return None
    before, y = v.transform().m11(), v.shown().top()
    v.fit_width()
    if abs(v.transform().m11() - before) <= 1e-4:
        return False
    sb = v.verticalScrollBar()
    sb.setValue(int(sb.value() + (y - v.shown().top()) * v.transform().m11()))
    if op.sel and op.sel[0] < len(op.items):
        b, r = op.items[op.sel[0]]["box"], v.shown()
        if not r.contains(QRectF(b[0], b[1], b[2] - b[0], b[3] - b[1])):
            stop_glide(v)
            sb.setValue(int(sb.value() + ((b[1] + b[3]) / 2 - (r.top() + r.height() / 3)) * v.transform().m11()))
        __import__("skqt.cardclear", fromlist=["x"]).clear(op)      # CC-A: under the card at the new scale
    v.draw_visible()
    return True


def _none_boxed(op):
    """True when the place has terms still to decide and none of them is marked on its page (WP-A 4: then the
    passage shows as its text, so the move stops there and nothing is passed unseen)."""
    s = op.session
    marks, SH = __import__("acrlater").marks(s), __import__("acrskiphere")
    todo = {t for t in terms_at(op, op.key) if DB.open_at(s, op.key, t)
            and t not in marks and not SH.has(s, op.key, t)}
    return bool(todo) and not (todo & {x.get("term") for x in op.items})


NONE_BOXED = "Its finds are not marked on the page, so this passage shows as its text."


def _arrive(op, first=False):
    """The pages are ready: op.key's finds are the ones to select; the view shows them. Returns None when the place
    shows as its text instead (none of its finds to decide is marked on the page)."""
    op.items = items_for(op, op.key)
    if _none_boxed(op):
        op.items = []
        return None
    op.view = op.doc_view
    op.state = "pages"
    op.lines = []
    op.stack.setCurrentWidget(op.doc_view)
    if first:
        op.doc_view.fit_width()
        QTimer.singleShot(0, lambda: _refit(op))
    draw(op)
    pg = next((x["page"] for x in op.items if "page" in x), None)
    op.where.setText(op.key + (f"   page {pg + 1} of {len(op.doc_view.sizes)}" if pg is not None else ""))
    op.wp_goto.blockSignals(True); op.wp_goto.setMaximum(max(1, len(op.doc_view.sizes)))
    op.wp_goto.setValue((pg or 0) + 1); op.wp_goto.blockSignals(False)
    op.left_lab.setText(f"{op.left_here()} to decide on this page")
    _controls(op)
    from . import acrmove as MV
    MV.loaded(op)
    return True


def _ensure(op, keys, at=None):
    """Lay out again the places whose terms changed (a term added or fixed since the pages were drawn)."""
    lay, path, pdf = op.wp.get("lay"), op.wp.get("path"), op.wp.get("pdf")
    if lay is None:
        return
    todo, at = {}, at if at is not None else places(op)
    for k in keys:
        now = terms_at(op, k, at)
        if lay["wants"].get(k) != now:
            todo[k] = now
    if not todo:
        return
    import wordbox as WB
    try:
        got = FV.one_at_a_time(WB.layout)(path, pdf, todo, pics=False)
    except Exception:  # noqa: BLE001  the boxes drawn before stay
        diag.swallowed()
        return
    lay["finds"].update(got["finds"]); lay["wants"].update(todo)


def _finds(op, key, here):
    """The finds of a place that are boxed, each with its box on its page: the one he drew again (4.316.0), else its words'."""
    out = [dict(f, box=f["boxes"][0]) for f in op.wp["lay"]["finds"].get(key) or [] if f["term"] in here and f.get("boxes")]
    if PD.on(op):
        return out                                       # a PDF's boxes were moved as they were laid out
    from acrfixbox import redrawn
    return [f for pg in sorted({f["page"] for f in out})
            for f in redrawn([f for f in out if f["page"] == pg], op.session.ws, key, pg)]


def items_for(op, key):
    """The finds of one place as boxes on the pages: [{term, box (scene), conf None, line, page}] in reading order."""
    if PD.on(op):
        return PD.items(op)
    import wordplace as WP
    lay = op.wp.get("lay")
    if lay is None or not WP.SPAN.search(key or ""):
        return []
    at = shown_places(op)
    _ensure(op, [key], at)
    here = set(terms_at(op, key, at))
    out = []
    for f in _finds(op, key, here):
        b = op.doc_view.to_scene(f["page"], f["box"])
        out.append({"term": f["term"], "box": b, "conf": None, "line": f["term"], "page": f["page"]})
    items = AG.resolve(out, op.session.results, op.gone_here())
    items.sort(key=lambda x: (round(x["box"][1] / 12), x["box"][0]))
    return items


# ------------------------------------------------------------------ drawing
def draw(op):
    """The finds of the place shown (op.draw_boxes) and every other find of the file, in its state's color."""
    op.draw_boxes()
    sc = op.doc_view.scene_
    for it in getattr(op, "_wp_others", []):
        if it.scene() is sc:
            sc.removeItem(it)
    op._wp_others, op._wp_hits, op._wp_todo, op._wp_left = [], [], [], []
    lay = op.wp.get("lay") or {}
    keys, at = doc_keys(op, op.wp.get("path") or ""), places(op)
    pdf, shown = PD.on(op), shown_places(op)
    if not pdf:
        _ensure(op, [k for k in keys if k in lay.get("wants", {})], shown)
    s, res = op.session, op.session.results
    marks, SH = __import__("acrlater").marks(s), __import__("acrskiphere")
    for k in keys:
        if k == op.key:
            continue
        here, live = set(shown.get(k) or []), set(at.get(k) or [])
        for f in _finds(op, k, here):
            st = AG.shown_state(res.get(f["term"]) or {})       # as acrpageview.kind: the colors of today
            st = "not" if f["term"] not in live else "list" if st == "tied" else st
            st = "decide" if st == "list" and DB.held(s, k, f["term"]) else st      # 4.348.0 (HP-A)
            if st == "decide" and SH.has(s, k, f["term"]):
                st = "skipped"
            elif st == "decide" and f["term"] in marks:
                st = "later"
            elif st == "decide" and f.get("conf") is not None and f["conf"] < PD.cutoff():
                st = "doubt"
            if st == "not" and not op.show_not:
                continue
            b = op.doc_view.to_scene(f["page"], f["box"])
            it = QGraphicsRectItem(QRectF(b[0] - 3, b[1] - 3, b[2] - b[0] + 6, b[3] - b[1] + 6))
            pen = QPen(QColor(AG.COLORS.get(st, "#9CA3AF"))); pen.setWidthF(1.5); pen.setCosmetic(True)
            if st == "not":
                pen.setStyle(Qt.DashLine)
            it.setPen(pen)
            if st == "decide":
                it.setBrush(QBrush(QColor(252, 231, 161, 90)))
            it.setZValue(2); sc.addItem(it); op._wp_others.append(it); op._wp_hits.append((b, k, f["term"]))
            if st in ("decide", "doubt"):
                op._wp_left.append((f["page"], f["term"]))
                op._wp_todo.append(b)                # CC-A: the Quick Bar keeps off these too
    if pdf:
        PD.not_read(op, keys, at)
    else:
        _pictures(op, keys, at)
        _unboxed(op, keys, at)
    return len(op._wp_others)


def trim_tags(op):
    """A typed page stays readable: the type tag only on the find selected (op.draw_boxes tags every find)."""
    sc = op.doc_view.scene_
    from .findgrip import box_of                     # 4.316.0: a box resized or drawn again has its tag on it
    keep = {(round(b[0] - 3), round(b[1] - 3)) for b in (box_of(op, op.items[i]) for i in op.sel if 0 <= i < len(op.items))}
    for t in list(getattr(op, "_tags", [])):
        if (round(t.pos().x()), round(t.pos().y())) not in keep:
            if t.scene() is sc:
                sc.removeItem(t)
            op._tags.remove(t)


def _pictures(op, keys, at):
    """A marker on each picture of the file that has finds: a click opens it in the picture view."""
    import pictures as PIC
    lay, sc = op.wp.get("lay") or {}, op.doc_view.scene_
    imgs = lay.get("images") or []
    try:
        labels = [lbl for lbl, _ld in FV.sources(op.wp["path"])]
    except Exception:  # noqa: BLE001  no markers
        diag.swallowed()
        return 0
    body = [i for i, lbl in enumerate(labels) if "(Body," in lbl]
    if not imgs or len(body) != len(imgs):
        return 0                                     # the pictures cannot be told apart: no markers (they stay in the list)
    n = 0
    for k in keys:
        idx = PIC.match_source(labels, k)
        if idx is None or idx not in body:
            continue
        pg, box = imgs[body.index(idx)]
        b = op.doc_view.to_scene(pg, box)
        left = sum(1 for t in terms_at(op, k, at) if DB.open_at(op.session, k, t))
        it = QGraphicsRectItem(QRectF(b[0], b[1], b[2] - b[0], b[3] - b[1]))
        pen = QPen(QColor(AG.COLORS["decide"] if left else AG.COLORS["list"])); pen.setWidthF(2); pen.setCosmetic(True)
        pen.setStyle(Qt.DashLine); it.setPen(pen); it.setZValue(2)
        tag = QGraphicsSimpleTextItem(f"Picture: {left} to decide. Click to open it." if left else "Picture: decided. Click to open it.")
        tag.setBrush(QBrush(QColor("#111111"))); f = tag.font(); f.setPointSizeF(16); tag.setFont(f)
        bg = QGraphicsRectItem(tag.boundingRect().adjusted(-6, -3, 6, 3)); bg.setBrush(QBrush(QColor(252, 231, 161) if left
                                                                                         else QColor(217, 242, 225)))
        bg.setPen(QPen(Qt.NoPen)); bg.setPos(b[0] + 8, b[1] + 8); tag.setPos(b[0] + 8, b[1] + 8)
        for x, z in ((bg, 7), (tag, 8)):
            x.setZValue(z); sc.addItem(x); op._wp_others.append(x)
        sc.addItem(it); op._wp_others.append(it)
        op._wp_hits.append(((b[0], b[1], b[2], b[3]), k, None))
        n += 1
    return n


def _unboxed(op, keys, at):
    """The finds still to decide in this file that are not marked on its pages, named above the page."""
    import wordplace as WP
    lay, s, out = op.wp.get("lay") or {}, op.session, []
    marks, SH, PIC = __import__("acrlater").marks(s), __import__("acrskiphere"), __import__("pictures")
    labels = [lbl for lbl, _l in FV.sources(op.wp["path"])] if op.wp.get("path") else []
    for k in keys:
        if PIC.match_source(labels, k) is not None:
            continue                                     # a picture: its marker, or the list beside the page
        fs = (lay.get("finds") or {}).get(k) if WP.SPAN.search(k) else None
        for t in terms_at(op, k, at):
            if not DB.open_at(s, k, t) or t in marks or SH.has(s, k, t):
                continue
            n = (sum(1 for f in fs if f["term"] == t and not f.get("boxes")) + (0 if any(f["term"] == t for f in fs) else 1)) \
                if fs is not None else 1
            if n:
                out.append((k, t, n))
    import html
    if not out:
        op.wp_unboxed.setText("")
        return 0
    from urllib.parse import quote
    links = ", ".join(f"<a href='u:{quote(k, safe='')}|{quote(t, safe='')}'>{html.escape(t)}</a>" + (f" ({n})" if n > 1 else "")
                      for k, t, n in out[:12])
    op.wp_unboxed.setText(f"Not marked on the page: {links}{' and more' if len(out) > 12 else ''}. Click one to see it as text.")
    return len(out)


def fade(op):
    """The ring of the find selected fades in (a find already in view: nothing scrolls)."""
    if not MO.enabled():
        return 0
    rings = [it for it in getattr(op, "_drawn", []) if it.zValue() == 6]
    if not rings:
        return 0
    anim = QVariantAnimation(op.doc_view)
    anim.setDuration(FADE); anim.setStartValue(0.0); anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve(QEasingCurve.InOutCubic))

    def step(f):
        for it in rings:
            try:
                it.setOpacity(f)
            except RuntimeError:
                pass
    anim.valueChanged.connect(step)
    step(0.0)
    anim.start(QVariantAnimation.DeleteWhenStopped)
    return len(rings)


def into_view(op, i):
    """The find selected in view: an eased glide when it is out of view (WP-Q2) or under the Decision Card (CC-A), else
    its ring fades in."""
    from . import cardclear as CC
    v = op.doc_view
    b = op.items[i]["box"]
    r = v.shown()
    if r.adjusted(10, 10, -10, -10).contains(QRectF(b[0], b[1], b[2] - b[0], b[3] - b[1])):
        if not CC.go_to(op, i, v.horizontalScrollBar().value(), v.verticalScrollBar().value()):
            fade(op)
    else:
        at = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, (b[2] - b[0]) / 2)
        if not CC.go_to(op, i, *v.aim(*at)):
            CC.moved_on(op, v, v.aim(*at)[0])
            v.glide_to(*at)
    op.place_bar()
    return True


def left_on_page(op, here):
    """4.372.0 (D95): the terms marked to decide on the page of the file in view. here: those of the passage picked, {term};
    the line counted that passage alone, while the page showed the marks of every passage on it."""
    pg = op.wp_goto.value() - 1
    return {x["term"] for x in op.items if x.get("term") in here and x.get("page") == pg} | {t for p, t in getattr(op, "_wp_left", []) if p == pg}


def follow(op):
    """Call (c): the list beside the page marks the place in view while scrolling; Go to page follows."""
    if op.state != "pages":
        return None
    r = op.doc_view.shown()
    op.wp_goto.blockSignals(True); op.wp_goto.setValue(op.doc_view.page_at(r.top() + r.height() / 3) + 1)
    op.wp_goto.blockSignals(False)
    op.left_lab.setText(f"{op.left_here()} to decide on this page")
    if any(r.contains((x["box"][0] + x["box"][2]) / 2, (x["box"][1] + x["box"][3]) / 2) for x in op.items):
        want = op.key
    else:
        seen = [k for b, k, t in getattr(op, "_wp_hits", []) if t and r.contains((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)]
        want = seen[0] if seen else None
    if want is None:
        return None
    for j in range(op.list.count()):
        if op.list.item(j).data(Qt.UserRole) == want:
            op.list.blockSignals(True); op.list.setCurrentRow(j); op.list.blockSignals(False)
            break
    return want


def _row_clicked(op, item):
    """A click on the row the scroll marked (follow): that place opens, as a row picked does (its row was already the
    current one, so the list's own change signal does not come)."""
    if op.state == "pages" and item is not None and item.data(Qt.UserRole) != op.key:
        return op._picked(item)
    return None


def _follow_later(op):
    t = getattr(op, "_wp_follow", None)
    if t is not None:
        t.start()


# ------------------------------------------------------------------ clicks, drags and moves
def click(op, pt):
    """A click on the pages: a find of the place shown (as a picture), or one of another place or a picture's marker."""
    if any(x["box"][0] - 3 <= pt.x() <= x["box"][2] + 3 and x["box"][1] - 3 <= pt.y() <= x["box"][3] + 3
           for i, x in enumerate(op.items) if op.visible(i)):
        return op.clicked(pt)
    for b, k, t in getattr(op, "_wp_hits", []):
        if b[0] - 3 <= pt.x() <= b[2] + 3 and b[1] - 3 <= pt.y() <= b[3] + 3:
            return to_place(op, k, t, (b[0], b[1]))
    return op.clicked(pt)


def to_place(op, key, term=None, at=None):
    """Another place of the file: shown, its find at that spot (or its first find of the term) selected."""
    from . import acrmove as MV

    def pick():
        idx = [i for i, x in enumerate(op.items) if x.get("term") == term and op.visible(i)]
        if at is not None:
            idx.sort(key=lambda i: abs(op.items[i]["box"][0] - at[0]) + abs(op.items[i]["box"][1] - at[1]))
        if idx:
            op.select(idx[:1]); op.into_view(idx[0])
    op.after_load = pick if term else None
    op.go(key)
    if op.state != "reading":
        MV.loaded(op)
    return key


def drag(op, box):
    """A box dragged on the pages: the copy's words inside it are what the box holds (for a term the scan never
    found), then as on a picture."""
    if PD.on(op):
        return PD.drag(op, box)
    if __import__("skqt.redrawbox", fromlist=["x"]).off_page(op, box):
        return op.bar
    op.lines = _words_in(op, box)
    return op.dragged(box)


def _words_in(op, box):
    import wordbox as WB
    v, out = op.doc_view, []
    first, last = v.page_at(box[1]), v.page_at(box[3])
    for pg in range(first, last + 1):
        try:
            got = FV.one_at_a_time(WB.page_words)(v.pdf, pg)
        except Exception:  # noqa: BLE001  nothing to read there
            diag.swallowed()
            continue
        out += [(v.to_scene(pg, b), t, 100.0) for b, t in got]
    return out


def back(op):
    """Back to the find just decided (its place shown, it selected); Undo is what takes the decision back."""
    from . import acrmove as MV
    got = op.back_to
    if not got:
        return None
    key, at, term, nth = (tuple(got) + (None, 0))[:4]

    def pick():
        same = sorted((i for i, x in enumerate(op.items) if term is not None and x.get("term") == term),
                      key=lambda i: MV.order_of(op.items[i]))
        idx = same[nth:nth + 1] if nth < len(same) else [i for i, x in enumerate(op.items) if MV.order_of(x) == at]
        if idx and op.visible(idx[0]):
            op.select(idx[:1]); op.into_view(idx[0])
        elif idx:                                    # Not a term (hidden): its place in view, and how to take it back
            op.select([])
            if op.state == "pages":
                b = op.items[idx[0]]["box"]
                op.doc_view.glide_to((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
            MV._say(op, f"{op.items[idx[0]]['term']} is Not a term here (Show Not a term draws it). Undo takes it back.")
    op.after_load = pick
    if op.key != key:
        op.go(key)
        if op.state != "reading":
            MV.loaded(op)
    else:
        MV.loaded(op)
    diag.activity("acronym_back")
    return key


def go_to_page(op, n):
    if op.state != "pages" or not op.doc_view.tops:
        return None
    v = op.doc_view
    pg = max(0, min(len(v.tops) - 1, n - 1))
    v.glide_to(v.scene_.sceneRect().width() / 2, v.tops[pg] + v.shown().height() / 3)
    return pg


def switch(op):
    """Show as text / Show the pages, for this file until it is changed back."""
    path = _word_path(op)
    if not path:
        return None
    sel = [(op.items[i].get("term"), i) for i in op.sel if 0 <= i < len(op.items)]
    term = sel[0][0] if sel else None
    if op.state == "pages":
        op.wp["as_text"].add(path)
    else:
        op.wp["as_text"].discard(path)
    return to_place(op, op.key, term)


def open_unboxed(op, href):
    """A find not marked on the page: its place in the text view, the find selected."""
    if not href.startswith("u:"):
        return None
    from urllib.parse import unquote
    key, term = (unquote(x) for x in href[2:].split("|", 1))
    op.wp["force"] = key
    return to_place(op, key, term)


# ------------------------------------------------------------------ no page copy yet (WP-Q3)
def _say(op, line):
    if line:
        op.where.setText(f"{op.key}   {line}")
    return line


def _make_copy(op, path, folder, then=None):
    """Word makes the file's page copy in the background; when it is ready and the file is still shown as text, the
    view switches to the pages at the same find. Returns the line to show. then (4.311.0, First use's pages): called when
    this copy is done, whoever asked for it first (one Word at a time for a file)."""
    import office_pdf as OP
    import wordpages as WPG
    if path in WPG.FAILED:
        return f"Word could not make the pages ({WPG.FAILED[path]}), so this file shows as its text."
    if not OP.available() or (os.environ.get("AH_TEST") and not TEST_WORD):
        return NO_WORD                               # checks never start the real Word (one would outlive the check)
    if then is not None:
        op.wp.setdefault("then", {}).setdefault(path, []).append(then)
    if path in op.wp["making"]:
        return MAKING
    op.wp["making"].add(path)
    from .progress import JobWorker
    w = JobWorker(lambda _p, _s: WPG.make_copies([path], folder, stop=lambda: w.stop_asked))
    w.stop_asked = False                             # Stationkeeper closing (mainwin.finish_background): Word stops at once

    def done(_res):
        try:
            op.wp["making"].discard(path)
            if op.state == "text" and _word_path(op) == path and path not in op.wp["as_text"]:
                sel = [op.items[i].get("term") for i in op.sel if 0 <= i < len(op.items)]
                to_place(op, op.key, sel[0] if sel else None)
            elif op.state == "text" and _word_path(op) == path and path in WPG.FAILED:
                _say(op, f"Word could not make the pages ({WPG.FAILED[path]}), so this file shows as its text.")
        except RuntimeError:                         # closed meanwhile
            pass
        for fn in op.wp.get("then", {}).pop(path, []):
            try:
                fn()
            except RuntimeError:
                pass
    w.done.connect(done)
    FV._ALIVE.append(w); w.finished.connect(lambda w=w: FV._ALIVE.remove(w) if w in FV._ALIVE else None)
    diag.activity("acronym_word_copy")
    w.start()
    return MAKING
