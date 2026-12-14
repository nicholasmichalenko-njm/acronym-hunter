"""Drag to connect, and pick up then place (4.129.0; step SM4 of claude/stationkeeper-shred-one-menu-direction.md, section 3;
decisions 173 and 174, 2026-11-19 22:34 and 22:36 MT: "Yes. And verify the way to make this process smooth for
connections in the same document and across documents"; "Yes").

- **The handle.** With pieces selected on Shred, a small round handle sits at the right of the last one. Dragging from
  it draws a line that follows the pointer; the requirements it can go with light up; letting go on one connects them
  (Goes with, goeswith.attach). A drag near the page's top or bottom edge scrolls the page. Let go anywhere else and
  nothing changes. The handle keeps the connecting drag apart from the drag that selects words.
- **Pick up, then place,** for a requirement not on screen or in another document: a click on the handle (or Pick up
  and place in Goes with's question) holds the pieces. A bar above the page says "Attaching: ... Click what it goes
  with. Esc to cancel." He scrolls or changes document freely; a click on a requirement connects them, and the bar
  offers Back to where I was.
- **The line stays visible for the piece in hand only:** with a piece selected, a line joins it to its requirement,
  and a requirement selected shows lines to everything that goes with it, in the requirement's colour. When the other
  end is in another document, the menu names it and Go to it jumps there (Back returns).

Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QPainterPath, QPen
from PySide6.QtWidgets import QGraphicsEllipseItem, QGraphicsItem, QGraphicsPathItem, QLabel

import diag
import goeswith as GW
from . import design as D

R_HANDLE = 5.5                   # the handle's radius, in the page's points
EDGE = 28                        # a drag this near the view's top or bottom scrolls the page (pixels)


def _M(page):
    return page.R.M if getattr(page, "R", None) is not None else None


def _on(page):
    return bool(getattr(page, "menu_on", False)) and getattr(page, "R", None) is not None and page.cx is None


def _color(lead):
    return QColor(D.page_color(lead.get("decision", ""), lead.get("lm", "")))


def _drop(page, name):
    x = getattr(page, name, None)
    if x is None:
        return
    try:
        if x.scene() is not None:
            x.scene().removeItem(x)
    except RuntimeError:                     # the page was cleared (a new document): the item is gone already
        pass
    setattr(page, name, None)


def _drop_all(page, name):
    for x in getattr(page, name, None) or []:
        try:
            if x.scene() is not None:
                x.scene().removeItem(x)
        except RuntimeError:
            pass
    setattr(page, name, [])


# ------------------------------------------------------------------ installing
def install(page):
    """Once: the bar above the page for pick up, then place, and the page's selection watched for the place."""
    if getattr(page, "hold_lbl", None) is not None:
        return
    page.hold_lbl = QLabel(""); page.hold_lbl.setWordWrap(True)
    page.hold_lbl.setStyleSheet(f"color:{D.tokens()['accent']};font-weight:600;")
    page.top_bar.addWidget(page.hold_lbl); page.hold_lbl.setVisible(False)
    page.hold_back = D.button("Back to where I was", "ghost", lambda: back(page), "The piece you were on before")
    page.top_bar.addWidget(page.hold_back); page.hold_back.setVisible(False)
    page._goes_hold = None
    page._goes_back = None
    page.view.scene().selectionChanged.connect(lambda: _selected(page))


def off(page):
    """Out of Shred's menu: nothing of this stays on the page."""
    page._goes_hold = None
    _drop(page, "_goes_handle"); _drop(page, "_goes_rubber"); _drop_all(page, "_goes_lines")
    for n in ("hold_lbl", "hold_back"):
        x = getattr(page, n, None)
        if x is not None:
            x.setVisible(False)


# ------------------------------------------------------------------ the lines and the handle (drawn with the menu)
def draw(page):
    """The lines for the piece in hand, and the handle on the selection. Called whenever the menu is drawn again."""
    _drop_all(page, "_goes_lines")
    _drop(page, "_goes_handle")
    if not _on(page):
        return 0
    M = _M(page)
    rows = page.selected()
    boxes = page.view.boxes
    pairs = []
    for it in rows:
        lead = GW.lead_of(M, it)
        if lead is not None:
            pairs.append((it, lead))
        if GW.is_lead(it):
            pairs += [(x, it) for x in GW.with_it(M, it)]
    lines = []
    for sup, lead in pairs:
        a, b = boxes.get(sup.get("id")), boxes.get(lead.get("id"))
        if a is None or b is None:
            continue                                     # the other end is in another document: the menu names it
        lines.append(_line(page, a.sceneBoundingRect(), b.sceneBoundingRect(), _color(lead)))
    page._goes_lines = lines
    if rows and boxes.get(rows[-1]["id"]) is not None:
        r = QRectF(boxes[rows[-1]["id"]].sceneBoundingRect())         # 4.187.4 (SH2): in the margin, past every piece's
        r.setRight(max(b.sceneBoundingRect().right() for b in boxes.values()))       # words, on the line it starts on
        page._goes_handle = Handle(page, r)
        page.view.scene().addItem(page._goes_handle)
    return len(lines)


def _line(page, ra, rb, col):
    """A line from the left of the supporting piece round to the left of its requirement, with a dot at the lead."""
    x = min(ra.left(), rb.left()) - 9
    p = QPainterPath(QPointF(ra.left() - 1, ra.top() + 6))
    p.lineTo(QPointF(x, ra.top() + 6)); p.lineTo(QPointF(x, rb.top() + 6)); p.lineTo(QPointF(rb.left() - 1, rb.top() + 6))
    p.addEllipse(QPointF(rb.left() - 1, rb.top() + 6), 2.2, 2.2)
    item = QGraphicsPathItem(p)
    pen = QPen(col); pen.setWidthF(2.0); pen.setCosmetic(True)
    item.setPen(pen); item.setZValue(6)
    item.setToolTip("Goes with")
    page.view.scene().addItem(item)
    return item


class Handle(QGraphicsEllipseItem):
    """The round handle at the right of the selection: drag it to a requirement, or click it to pick the pieces up."""

    def __init__(self, page, r):
        c = QPointF(r.right() + R_HANDLE + 3, r.top() + R_HANDLE + 1)
        super().__init__(QRectF(c.x() - R_HANDLE, c.y() - R_HANDLE, 2 * R_HANDLE, 2 * R_HANDLE))
        self.page, self.c = page, c
        t = D.tokens()
        self.setBrush(QBrush(QColor(t["accent"]))); pen = QPen(QColor("#FFFFFF")); pen.setWidthF(1.5); pen.setCosmetic(True)
        self.setPen(pen)
        self.setZValue(8)
        self.setCursor(Qt.OpenHandCursor)
        self.setToolTip("Drag to the requirement this goes with. Click to pick it up and place it on a requirement "
                        "that is not on screen")
        self.setAcceptedMouseButtons(Qt.LeftButton)
        self.setFlag(QGraphicsItem.ItemIsSelectable, False)
        self.moved = False

    def mousePressEvent(self, e):
        self.moved = False
        e.accept()

    def mouseMoveEvent(self, e):
        self.moved = True
        drag_to(self.page, self.c, e.scenePos())

    def mouseReleaseEvent(self, e):
        if self.moved:
            QTimer.singleShot(0, lambda p=e.scenePos(): drop(self.page, p))
        else:
            QTimer.singleShot(0, lambda: pick_up(self.page))
        e.accept()


# ------------------------------------------------------------------ drag to connect
def drag_to(page, start, at):
    """While dragging from the handle: the line to the pointer, the leads lit, the page scrolled at its edge."""
    v = page.view
    path = QPainterPath(start); path.lineTo(at)
    r = getattr(page, "_goes_rubber", None)
    if r is None or r.scene() is None:
        r = page._goes_rubber = QGraphicsPathItem()
        pen = QPen(QColor(D.tokens()["accent"])); pen.setWidthF(2.0); pen.setStyle(Qt.DashLine); pen.setCosmetic(True)
        r.setPen(pen); r.setZValue(9)
        v.scene().addItem(r)
        _light(page, True)
    r.setPath(path)
    y = v.mapFromScene(at).y()
    sb = v.verticalScrollBar()
    if y < EDGE:
        sb.setValue(sb.value() - max(6, sb.singleStep()))
    elif y > v.viewport().height() - EDGE:
        sb.setValue(sb.value() + max(6, sb.singleStep()))
    return r


def _light(page, on):
    """The requirements the selection can go with light up while it is dragged."""
    M = _M(page)
    ids = {it["id"] for it in page.selected()}
    for iid, b in page.view.boxes.items():
        if iid in ids:
            continue
        it = page.R.item(iid)
        if GW.is_lead(it):
            b.hover = bool(on)
            b.style()


def drop(page, at):
    """Let go after a drag: on a requirement the pieces go with it; anywhere else nothing changes."""
    _drop(page, "_goes_rubber")
    _light(page, False)
    b = page.view.box_at(page.view.mapFromScene(at))
    lead = page.R.item(b.iid) if b is not None else None
    rows = page.selected()
    if lead is None or not GW.is_lead(lead) or lead in rows:
        page.host.status("Let go on a requirement (L, M or Work Requirement) to connect. Nothing changed."
                         if lead is None or lead in rows else "That piece is not a requirement. Nothing changed.")
        draw(page)
        return 0
    return _connect(page, rows, lead)


def _connect(page, rows, lead):
    n = GW.attach(page.R, rows, lead["id"])
    who = rows[0]["id"] if len(rows) == 1 else f"{len(rows)} pieces"
    diag.activity("shred_goes_dragged", n=n)
    page._goes_ask = None
    page.after(f"{who}: goes with {GW.describe(page.R.M, lead)}" if n else "Nothing changed")
    __import__("skqt.shredmenu", fromlist=["x"]).refresh(page)
    return n


# ------------------------------------------------------------------ pick up, then place
def pick_up(page, rows=None):
    """The pieces are held: the bar says so until a requirement is clicked or Esc."""
    rows = rows if rows is not None else page.selected()
    if not rows or not _on(page):
        return None
    words = " ".join((rows[0].get("text") or "").split())
    words = words[:50].rstrip() + ("..." if len(words) > 50 else "")
    page._goes_hold = {"ids": [it["id"] for it in rows], "file": page.file, "from": rows[-1]["id"]}
    page._goes_ask = None
    page.hold_lbl.setText(f"Attaching: {words}" + (f" (and {len(rows) - 1} more)" if len(rows) > 1 else "")
                          + ". Click what it goes with. Esc to cancel.")
    page.hold_lbl.setVisible(True); page.hold_back.setVisible(False)
    page.host.status("Scroll or change document, then click the requirement it goes with. Esc cancels.")
    diag.activity("shred_goes_picked_up")
    return page._goes_hold


def holding(page):
    return getattr(page, "_goes_hold", None)


def cancel(page):
    """Esc while pieces are held: they are put down. Returns True when it did."""
    if not holding(page):
        return False
    page._goes_hold = None
    page.hold_lbl.setVisible(False)
    page.host.status("Put down. Nothing changed.")
    return True


def place(page, lead):
    """A click while pieces are held: on a requirement they go with it, and Back to where I was is offered."""
    h = holding(page)
    if not h or lead is None:
        return None
    if lead["id"] in h["ids"]:
        return None
    if not GW.is_lead(lead):
        page.host.status("That piece is not a requirement. Click an L, M or Work Requirement, or Esc to cancel.")
        return 0
    rows = [x for x in (page.R.item(i) for i in h["ids"]) if x is not None]
    page._goes_hold = None
    page._goes_back = h["from"]
    page.hold_lbl.setVisible(False)
    n = _connect(page, rows, lead)
    page.hold_back.setVisible(True)
    return n


def _selected(page):
    """The page's selection changed by a click: with pieces held, the click places them."""
    if getattr(page, "_guard", False) or not holding(page) or not _on(page):
        return
    rows = page.selected()
    if len(rows) == 1:
        QTimer.singleShot(0, lambda it=rows[0]: place(page, it))


def jump(page, iid):
    """Go to the other end (in this document or another), with Back to where I was."""
    cur = page.selected()
    page._goes_back = cur[-1]["id"] if cur else None
    page.select(iid)
    page.hold_back.setVisible(page._goes_back is not None)
    return iid


def back(page):
    iid = getattr(page, "_goes_back", None)
    page._goes_back = None
    page.hold_back.setVisible(False)
    if iid:
        page.select(iid)
    return iid
