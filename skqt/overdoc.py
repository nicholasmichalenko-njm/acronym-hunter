"""One document of the solicitation with a matrix laid over it (4.370.0, open item 302): the customer's own pages where
there is a PDF of them (the file itself, or the copy Shred shows), else its words in their sections. Each requirement is
marked by whether the matrix has it, with a line of its own kind under it as well as a color: a plain line for Found,
dashes for Look At, a double line for Not Found. Both sheets are used the same way: fill(), paint(), show_one(), picked."""
import os

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QTextBlockFormat, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import QGraphicsItem, QGraphicsScene, QGraphicsView, QTextBrowser

import diag
from . import design as D
from .pagecanvas import Canvas

SCALE, MARGIN, GAP = 2.0, 170.0, 18.0
TONE = {"ok": "ok", "look": "warn", "no": "crit"}
NAME = {"ok": "Found", "look": "Look At", "no": "Not Found"}
PAPER = {"ok": ("#146C36", 46), "look": ("#B45309", 60), "no": ("#B91C1C", 46)}     # on the customer's white page, light and dark


class TextSheet(QTextBrowser):
    """The document's words, laid out by section: when there is no picture of its pages on this PC."""
    picked = Signal(str)

    def __init__(self):
        super().__init__()
        self.setOpenLinks(False)
        self.setAccessibleName("The solicitation, each requirement marked by whether the matrix has it")
        self.anchorClicked.connect(lambda u: self.picked.emit(u.toString()[2:]))
        self.where = {}

    def fill(self, over, passages):
        self.over, self.ps = over, passages

    def paint(self, sel=(), only=""):
        t = D.tokens()
        keep = self.verticalScrollBar().value()
        doc = self.document()
        doc.clear(); doc.setDocumentMargin(28)
        self.where = {}
        c = QTextCursor(doc)
        head, body = QTextBlockFormat(), QTextBlockFormat()
        head.setTopMargin(18); head.setBottomMargin(6); body.setBottomMargin(9)
        body.setLineHeight(140, QTextBlockFormat.ProportionalHeight.value)
        hf, mf = QTextCharFormat(), QTextCharFormat()
        hf.setFontWeight(QFont.Bold); hf.setFontPointSize(12.5); hf.setForeground(QColor(t["text"]))
        mf.setForeground(QColor(t["muted"])); mf.setFontPointSize(9.5)
        last = None
        c.beginEditBlock()
        for p in self.ps:
            if p["section"] != last:
                last = p["section"]
                got, n = self.over.section(p["file"], last)
                c.insertBlock(head)
                title = " ".join(x for x in (last, p["title"] if p["title"] != last else "") if x) or "Before the first section"
                c.insertText(title, hf)
                if n:
                    c.insertText(f"    {got} of {n} found", mf)
            c.insertBlock(body)
            if p["lead"] and p["full"] != p["text"]:
                c.insertText(p["lead"] + " ", mf)
            a = c.position()
            c.insertText(p["text"], self._look(p, sel, only, t))
            self.where[p["id"]] = (a, c.position())
            if p["kind"] == "soft":
                c.insertText("  not counted", mf)
        c.endEditBlock()
        self.verticalScrollBar().setValue(keep)

    def _look(self, p, sel, only, t):
        f = QTextCharFormat()
        f.setFontPointSize(11.5)
        s = self.over.state(p["id"])
        f.setForeground(QColor(t["text"]))
        if not s:
            if sel or only:
                f.setForeground(QColor(t["faint"]))
            return f
        f.setAnchor(True); f.setAnchorHref("p:" + p["id"]); f.setToolTip(NAME[s])
        on = p["id"] in sel
        if (sel and not on) or (only and s != only):      # the rest of the page steps back
            f.setForeground(QColor(t["faint"]))
            return f
        f.setBackground(QColor(t["accent_soft"] if on else t[TONE[s] + "_soft"]))
        f.setUnderlineColor(QColor(t[TONE[s]]))
        f.setUnderlineStyle({"ok": QTextCharFormat.SingleUnderline, "look": QTextCharFormat.DashUnderline, "no": QTextCharFormat.WaveUnderline}[s])
        if on:
            f.setFontWeight(QFont.DemiBold)
        return f

    def ring(self, pid):
        """The one picked, on its own color."""
        if pid in self.where:
            a, b = self.where[pid]
            c = QTextCursor(self.document()); c.setPosition(a); c.setPosition(b, QTextCursor.KeepAnchor)
            f = QTextCharFormat(); f.setFontWeight(QFont.DemiBold); f.setBackground(D.color("accent_soft"))
            c.mergeCharFormat(f)

    def show_one(self, pid):
        if pid not in self.where:
            return False
        c = self.textCursor(); c.setPosition(self.where[pid][0]); self.setTextCursor(c)
        r = self.cursorRect(c)
        self.verticalScrollBar().setValue(self.verticalScrollBar().value() + r.top() - self.viewport().height() // 4)
        return True


class _Mark(QGraphicsItem):
    """A requirement on the page: its lines tinted, and a line under each."""

    def __init__(self, pid, rects, words):
        super().__init__()
        self.pid, self.rects, self.state, self.on, self.dim = pid, rects, "", False, False
        self.box = QRectF()
        for r in rects:
            self.box = self.box.united(r)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(words)

    def boundingRect(self):
        return self.box.adjusted(-3, -3, 3, 5)

    def contains(self, pt):
        return any(r.adjusted(-1, -1, 1, 3).contains(pt) for r in self.rects)

    def paint(self, g, _o, _w=None):
        if not self.state:
            return
        ink, soft = PAPER[self.state]
        col = QColor(ink); fill = QColor(ink)
        fill.setAlpha(10 if self.dim else soft); col.setAlpha(70 if self.dim else 255)
        for r in self.rects:
            g.fillRect(r, fill)
            y = r.bottom() + 1
            if self.state == "no":
                g.setPen(QPen(col, 0.9)); g.drawLine(r.left(), y, r.right(), y); g.drawLine(r.left(), y + 2.2, r.right(), y + 2.2)
            else:
                g.setPen(QPen(col, 1.4, Qt.DashLine if self.state == "look" else Qt.SolidLine)); g.drawLine(r.left(), y, r.right(), y)
            if self.on:
                g.setPen(QPen(QColor(D.LIGHT["accent"]), 1.6)); g.setBrush(Qt.NoBrush); g.drawRect(r.adjusted(-2, -1.5, 2, 3))


class PageSheet(QGraphicsView):
    """The customer's own pages. Only the pages in view are drawn (pagecanvas)."""
    picked = Signal(str)

    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        D.themed(self, lambda t: f"QGraphicsView{{background:{t['page']};border:none}}")
        self.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        self.setAccessibleName("The solicitation's pages, each requirement marked by whether the matrix has it")
        self.view, self.canvas, self.pdf = self, None, ""   # pagecanvas asks its page for these
        self.marks, self.tags, self._press = {}, [], None

    def fill(self, over, passages, pdf="", boxes=None):
        """boxes: {passage id: [(page from 1, left, top, right, bottom)]} (boxes_of)."""
        self.over, self.ps = over, passages
        if pdf != self.pdf:
            self.scene().clear(); self.marks, self.tags = {}, []
            self.pdf = pdf
            self.canvas = Canvas(self, pdf, SCALE, MARGIN, GAP)
            self.canvas.lay_out(self.scene())
        for m in self.marks.values():
            self.scene().removeItem(m)
        self.marks = {}
        for p in passages:
            rs = [QRectF(l + MARGIN, t + self.canvas.tops[n - 1], r - l, b - t) for n, l, t, r, b in (boxes or {}).get(p["id"], ())]
            if rs and p["kind"]:
                m = self.marks[p["id"]] = _Mark(p["id"], rs, "")
                self.scene().addItem(m)
        r = self.scene().itemsBoundingRect()
        self.setSceneRect(r.adjusted(0, -10, MARGIN - 40, 20))
        self.fit()

    def paint(self, sel=(), only=""):
        for pid, m in self.marks.items():
            m.state = self.over.state(pid)
            m.on = pid in sel
            m.dim = (bool(sel) and not m.on) or (bool(only) and m.state != only)
            m.setToolTip(NAME.get(m.state, ""))
            m.setZValue(2 if m.on else 1)
            m.update()
        for x in self.tags:
            self.scene().removeItem(x)
        self.tags, last = [], None
        for p in self.ps:                              # beside the first requirement of each section: how many are found
            if p["id"] in self.marks and p["section"] != last:
                last = p["section"]
                got, n = self.over.section(p["file"], last)
                if n:
                    x = self.scene().addSimpleText(f"{last or 'No section'}\n{got} of {n} found")
                    x.setBrush(D.color("muted")); r = self.marks[p["id"]].box
                    x.setPos(MARGIN + self.canvas.sizes[0][0] + 10, r.top())
                    if self.tags and self.tags[-1].sceneBoundingRect().intersects(x.sceneBoundingRect()):
                        x.setPos(x.x(), self.tags[-1].sceneBoundingRect().bottom() + 3)
                    self.tags.append(x)
        self.canvas.timer.start()

    def ring(self, pid):
        """The one picked, outlined; the rest of the page stays as it is."""
        for k, m in self.marks.items():
            m.on = k == pid
            m.update()

    def fit(self):
        if self.canvas is None or not self.canvas.sizes:
            return
        w = self.sceneRect().width() + 4
        k = max(0.5, min(1.7, self.viewport().width() / w))
        self.resetTransform(); self.scale(k, k)
        self.canvas.timer.start()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.fit()

    def show_one(self, pid):
        m = self.marks.get(pid)
        if m is not None:
            y = m.box.top()
        else:                                          # its words were not found on the page: the page it is on
            p = next((p for p in self.ps if p["id"] == pid), None)
            n = p["at"] if p else 0
            if not n or self.canvas is None or n > len(self.canvas.tops):
                return False
            y = self.canvas.tops[n - 1]
        v = self.verticalScrollBar()
        v.setValue(int(v.value() + self.mapFromScene(0, y).y() - self.viewport().height() * 0.25))
        self.canvas.timer.start()
        return m is not None

    def at(self, pos):
        pt = self.mapToScene(pos)
        for x in self.scene().items(pt):
            if isinstance(x, _Mark) and x.state and x.contains(pt):      # 4.371.0: one with no mark on it is not picked, as in the words
                return x.pid
        return ""

    def mousePressEvent(self, e):
        self._press = e.position().toPoint()
        super().mousePressEvent(e)

    def mouseReleaseEvent(self, e):
        super().mouseReleaseEvent(e)
        p = e.position().toPoint()
        if e.button() == Qt.LeftButton and self._press is not None and (p - self._press).manhattanLength() < 6:
            pid = self.at(p)
            if pid:
                self.picked.emit(pid)


def pdf_of(path, folder):
    """(the PDF to show for a file, whether one can be made here). "" when there is none yet."""
    import ocrpdf
    import office_pdf as OP
    if not path or not os.path.isfile(path):
        return "", False
    if ocrpdf.needs_copy(path):
        c = ocrpdf.copy_path(path, folder) if folder else ""
        return (c, False) if c and os.path.isfile(c) else ("", bool(folder))
    if path.lower().endswith(".pdf"):
        return path, False
    if not OP.kind(path):
        return "", False
    c = OP.copy_path(path, folder) if folder else ""
    return (c, False) if c and os.path.isfile(c) else ("", bool(folder) and OP.available())


def boxes_of(pdf, passages):
    """{passage id: [(page, left, top, right, bottom)]}: where the words of each requirement are on the pages."""
    import pypdfium2 as pdfium
    import pagesent as PS
    rows = [{"id": p["id"], "text": p["text"], "place": p.get("place", ""), "lead_place": "", "page": p["page"], "lead": "", "file": p["file"]} for p in passages]
    placed = PS.place_all(pdf, rows)
    items = [dict(r, place=placed[r["id"]][0], lead_place="") for r in rows if r["id"] in placed]
    out = {}
    pd = pdfium.PdfDocument(pdf)
    try:
        for n, on in sorted(PS.by_page(items).items()):
            try:
                m = PS.place_map(pdf, n, on, pd=pd)
            except Exception:  # noqa: BLE001  one page that cannot be mapped: the others are
                diag.swallowed()
                continue
            for x in m["items"]:
                out.setdefault(x["id"], []).extend((n, *r) for r in x["rects"])
    finally:
        pd.close()
    return out
