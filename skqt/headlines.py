"""Heading lines on the Shred page, and the headings the app suggests (4.90.0; step S7 of claude/stationkeeper-shred-
structure-and-customer-facts-direction-2026-11-24.md, "Suggestions at intake"; open item 47 i).

The reader keeps a document's heading lines apart from its pieces, so H could not mark them. Each heading line is now
a box of its own on the page. In Shred's three passes (Submission Formatting Requirements, Compliance, Deliverables):
- a click on a heading line asks on the bar, as H does for a piece: the number and title read from the line, its level,
  Mark it (Enter) and Cancel (Esc). A marked line shows its label and Take the heading off;
- a line the app suggests as a customer heading (it carries a printed number, or it is one of the PDF's bookmarks) is
  drawn faint and dashed; a piece that is itself a heading line gets the same faint outline. Nothing is kept for a
  suggestion, and none adds to our outline;
- Accept the N suggested, in the Customer Doc Structure pane, marks them all in one Undo step.
Outside the passes a heading line is the thin outline it was. custstruct holds the rules. Rules only (No AI); nothing
leaves the PC."""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QPainterPath, QPen
from PySide6.QtWidgets import QComboBox, QGraphicsPathItem, QLabel, QLineEdit

import custstruct as CS
import diag
from . import design as D

PLAIN, SUGGESTED, MARKED = "#475569", "#2563EB", "#0F766E"


def M_of(page):
    return page.R.M if getattr(page, "R", None) is not None else None


def pass_on(page):
    return getattr(page, "focus", None) in ("comp", "deliv", "subm") and page.cx is None


class HeadBox(QGraphicsPathItem):
    """One heading line of the customer's document. Not a piece: it is never part of the selection."""
    def __init__(self, page, at, text, rects):
        path = QPainterPath()
        for l, t, r, b in rects:
            path.addRect(QRectF(l - 1, t - 1, r - l + 2, b - t + 2))
        super().__init__(path)
        self.page, self.at, self.text = page, at, " ".join((text or "").split())
        self.state, self.picked = "", False
        self.setAcceptHoverEvents(True)
        self.setZValue(1)
        self.style()

    def key(self):
        return CS.line_key(self.page.file, self.at)

    def style(self, state=None, picked=None):
        self.state = self.state if state is None else state
        self.picked = self.picked if picked is None else picked
        on = pass_on(self.page)
        col = QColor(MARKED if self.state == "mark" else SUGGESTED if (self.state == "sug" and on) else PLAIN)
        pen = QPen(col); pen.setCosmetic(True)
        pen.setWidthF(2.0 if self.picked else 1.4 if self.state == "mark" else 1.0 if (self.state == "sug" and on) else 0.6)
        if self.state == "sug" and on and not self.picked:
            pen.setStyle(Qt.DashLine)
        self.setPen(pen)
        fill = QColor(col); fill.setAlpha(60 if self.picked else 30 if self.state == "mark" else 0)
        self.setBrush(QBrush(fill))
        self.setCursor(Qt.PointingHandCursor if on else Qt.ArrowCursor)
        tip = {"mark": "A customer heading. Click to take it off", "sug": "Suggested as a customer heading. Click, then Enter"}
        self.setToolTip((tip.get(self.state) or "A heading line. Click to mark it as a customer heading") if on else "")

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and pass_on(self.page):
            e.accept()
            pick(self.page, self.at)
        else:
            e.ignore()


# ------------------------------------------------------------------ drawing (called by the page for each page drawn)
def reset(page):
    """Before the page's boxes are built again: the heading lines drawn before are taken away."""
    sc = page.view.scene()
    for x in list(getattr(page, "head_boxes", {}).values()) + list(getattr(page, "_head_marks", [])):
        try:
            if x.scene() is sc:
                sc.removeItem(x)
        except RuntimeError:                     # the scene was cleared: it is gone already
            pass
    page.head_boxes, page._head_pick, page._head_marks = {}, None, []


def alive(page):
    """The heading boxes still on the page. The page clears its scene when another document opens; boxes that went
    with it are forgotten here, so nothing ever touches one that is gone."""
    boxes = getattr(page, "head_boxes", None)
    if not boxes:
        return {}
    try:
        if next(iter(boxes.values())).scene() is page.view.scene():
            return boxes
    except RuntimeError:
        pass
    page.head_boxes, page._head_pick, page._head_marks = {}, None, []
    return page.head_boxes


def draw(page, sc, page_no, m, y0, margin):
    """The heading lines of one page as boxes (in place of the plain outlines)."""
    if not hasattr(page, "head_boxes"):
        reset(page)
    for ln in m.get("head_lines") or ():
        at = f"{page_no}:{ln['a']}-{ln['b']}"
        box = HeadBox(page, at, ln["text"], [(l + margin, t + y0, r + margin, b + y0) for l, t, r, b in ln["rects"]])
        sc.addItem(box)
        page.head_boxes[at] = box


def toc_of(pdf):
    """The PDF's bookmarks as [(depth, title)]; none when it has none or cannot be read."""
    try:
        d = __import__("pypdfium2").PdfDocument(pdf)
        try:
            return [(b.level, b.get_title()) for b in d.get_toc()]
        finally:
            d.close()
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return []


def lines_of(page):
    """The document's heading lines in its order: the boxes drawn, and the pieces that are themselves a heading line
    (the reader made a piece of a line it also took for a heading)."""
    import pagesent as PS
    out = [{"text": b.text, "at": at, "id": ""} for at, b in alive(page).items()]
    try:
        doc = PS.doc_of(page.pdf) if page.pdf else {"pages": [], "paras": []}
        heads = set()
        for para in doc.get("paras") or ():
            if para["kind"] == "heading":
                for pi, li in para["lines"]:
                    ln = doc["pages"][pi]["lines"][li]
                    heads.add((pi + 1, ln["a"]))
        for it in page.R.rows_of(page.file):
            sp = PS.parse_place(it.get("place"))
            if len(sp) == 1 and (sp[0][0], sp[0][1]) in heads:
                out.append({"text": it.get("text", ""), "at": PS.place_text(sp), "id": it["id"]})
    except Exception:  # noqa: BLE001
        diag.swallowed()
    out.sort(key=lambda x: CS._pos(x["at"]) or (0, 0))
    return out


def suggestions(page):
    """What the app suggests for the open document (worked out again each time; nothing is kept)."""
    M = M_of(page)
    if M is None or not page.file or page.cx is not None or not getattr(page, "pdf", "") or getattr(page, "sheet", None):
        return []                                           # not in a library document, nor in Sheet view
    key = (page.file, page.pdf)
    if getattr(page, "_head_toc", (None, None))[0] != key:
        page._head_toc = (key, toc_of(page.pdf))
    return CS.suggest(M, page.file, lines_of(page), page._head_toc[1])


def restyle(page):
    """After a mark, Undo, or a change of pass: each heading line as it now stands, and the faint outline on the
    pieces that are suggested. Returns how many headings are suggested."""
    if not hasattr(page, "head_boxes"):
        return 0
    alive(page)
    M = M_of(page)
    sc = page.view.scene()
    for x in getattr(page, "_head_marks", []):
        try:
            if x.scene() is sc:
                sc.removeItem(x)
        except RuntimeError:
            pass
    page._head_marks = []
    if M is None:
        return 0
    if CS.reanchor(M):
        M.pending = True
    sugs = suggestions(page) if pass_on(page) else []
    sug_at = {s["at"] for s in sugs if not s["id"]}
    hs = CS.heads(M)
    pick_at = (getattr(page, "_head_pick", None) or {}).get("at")
    for at, b in page.head_boxes.items():
        b.style("mark" if b.key() in hs else "sug" if at in sug_at else "", at == pick_at)
    pen = QPen(QColor(SUGGESTED)); pen.setCosmetic(True); pen.setWidthF(1.0); pen.setStyle(Qt.DashLine)
    for s in sugs:
        box = page.view.boxes.get(s["id"]) if s["id"] else None
        try:
            if box is not None:
                r = sc.addRect(box.sceneBoundingRect().adjusted(-3, -3, 3, 3), pen)
                r.setZValue(-1); r.setAcceptedMouseButtons(Qt.NoButton)
                page._head_marks.append(r)
        except RuntimeError:                     # the piece's box went with a cleared page
            pass
    return len(sugs)


def opened(page):
    """A document drawn in a pass: say once how many headings are suggested."""
    n = restyle(page)
    seen = getattr(page, "_head_said", None)
    if n and pass_on(page) and seen != page.file:
        page._head_said = page.file
        menu = __import__("skqt.shredmenu", fromlist=["x"]).active(page)      # 4.112.0: the pane is gone from the one menu
        page.host.status(f"{n} heading{'s' if n != 1 else ''} suggested in this document (the dashed boxes). Click one and press Enter"
                         + ("." if menu else ", or open Customer Doc Structure to accept them all."))
    return n


# ------------------------------------------------------------------ a heading line picked: the bar asks
def picked(page):
    p = getattr(page, "_head_pick", None)
    return p if p and p.get("at") in alive(page) and pass_on(page) else None


def clear(page):
    p, page._head_pick = getattr(page, "_head_pick", None), None
    b = alive(page).get((p or {}).get("at"))
    if b is not None:
        b.style(picked=False)
    return p


def pick(page, at):
    """A click on a heading line: the selection is put down and the bar asks about the line."""
    b = alive(page).get(at)
    if b is None or not pass_on(page) or M_of(page) is None:
        return None
    clear(page)
    page.view.scene().clearSelection()
    page._cust_ask = None
    page._head_pick = {"at": at}
    b.style(picked=True)
    page.view.ensureVisible(b, 40, 140)
    __import__("skqt.shredselbar", fromlist=["x"]).refresh(page)
    return at


def pick_top(page):
    """Where the picked line's top is in the viewport (the bar sits level with it), or None."""
    p = picked(page)
    if not p:
        return None
    return page.view.mapFromScene(page.head_boxes[p["at"]].sceneBoundingRect()).boundingRect().top()


def escape(page):
    """Esc while a heading line is picked: put it down. Returns True when it did."""
    if picked(page) is None:
        return False
    cancel(page)
    return True


def fill_bar(page, f):
    """The bar for a picked heading line: the ask, or its label and Take the heading off."""
    M = M_of(page)
    p = picked(page)
    b = page.head_boxes[p["at"]]
    col = f.col
    f.head_edit = f.head_level = f.head_ok = f.head_off = f.under = None
    h = CS.heads(M).get(b.key())
    if h is not None:
        f.under = QLabel("Customer heading: " + CS.label(h)); f.under.setWordWrap(True)
        col.addWidget(f.under)
        f.head_off = D.button("Take the heading off", "ghost", lambda: take_off(page), "It is no section or heading of the customer's document")
        col.addWidget(f.head_off)
        return f
    num, title, level = CS.propose({"text": b.text})
    for s in suggestions(page):
        if not s["id"] and s["at"] == b.at:
            num, title, level = s["num"], s["title"], s["level"]
    col.addWidget(QLabel("Customer heading:"))
    f.head_edit = QLineEdit(f"{num}: {title}" if num else title)
    f.head_edit.setToolTip("The number and title as printed in the customer's document. Change it if the app read it wrong")
    f.head_edit.returnPressed.connect(lambda: take(page))
    col.addWidget(f.head_edit)
    f.head_level = QComboBox()
    for lv, nm in CS.LEVELS:
        f.head_level.addItem(nm, lv)
    f.head_level.setCurrentIndex(max(0, f.head_level.findData(level)))
    col.addWidget(f.head_level)
    f.head_ok = D.button("Mark it  Enter", "primary", lambda: take(page), "A section or heading of the customer's document. It is not added to our outline")
    col.addWidget(f.head_ok)
    col.addWidget(D.button("Cancel  Esc", "ghost", lambda: cancel(page)))
    f.head_edit.setFocus(); f.head_edit.selectAll()
    return f


def _after(page, msg):
    CP = __import__("skqt.comppass", fromlist=["x"])
    __import__("skqt.custtree", fromlist=["x"]).refresh(page, sync=True)
    restyle(page)
    CP.done(page, msg)
    page.view.setFocus()


def take(page):
    """Enter, or Mark it: the heading line as shown on the bar (edited or not)."""
    M = M_of(page)
    p = picked(page)
    f = getattr(page, "sel_bar", None)
    if M is None or not p or f is None or getattr(f, "head_edit", None) is None:
        return None
    num, title = CS.parse(f.head_edit.text())
    level = f.head_level.currentData() or 2
    before = CS.refs(M, page.file)
    with page.R.group():
        page.R.snap("Customer heading")
        key = CS.mark_line(M, page.file, p["at"], num, title, level)
    if not key:
        page.host.status("A heading needs a number or a title.")
        return None
    clear(page)
    n = CS.changed(before, CS.refs(M, page.file))
    _after(page, f"Customer heading: {CS.label(CS.heads(M)[key])}. " + (f"{n} piece{'s' if n != 1 else ''} under it now say so." if n else "No piece's reference changed."))
    return key


def cancel(page):
    clear(page)
    __import__("skqt.shredselbar", fromlist=["x"]).refresh(page)
    page.view.setFocus()


def take_off(page):
    M = M_of(page)
    p = picked(page)
    key = CS.line_key(page.file, p["at"]) if p else ""
    if M is None or key not in CS.heads(M):
        return False
    lab = CS.label(CS.heads(M)[key])
    with page.R.group():
        page.R.snap("Take the heading off")
        CS.take_off(M, key)
    clear(page)
    _after(page, f"{lab}: no longer a customer heading.")
    return True


def show(page, key):
    """From the tree: go to a marked heading line on the page."""
    M = M_of(page)
    h = CS.heads(M).get(key) if M is not None else None
    if h is None:
        return None
    if h.get("file") and h["file"] != page.file:
        page.open_file(h["file"])
    return pick(page, h.get("at", ""))


def accept_all(page):
    """Accept the N suggested (the Customer Doc Structure pane): every suggestion marked, one Undo step."""
    M = M_of(page)
    sugs = suggestions(page) if pass_on(page) else []
    if M is None or not sugs:
        page.host.status("No heading is suggested in this document.")
        return 0
    before = CS.refs(M, page.file)
    with page.R.group():
        page.R.snap("Accept the suggested headings")
        n = CS.accept(M, page.file, sugs)
    k = CS.changed(before, CS.refs(M, page.file))
    clear(page)
    _after(page, f"{n} suggested heading{'s' if n != 1 else ''} marked. References changed: {k} item{'s' if k != 1 else ''}. Ctrl+Z undoes it.")
    return n
