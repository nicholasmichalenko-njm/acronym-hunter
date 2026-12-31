"""The document's page on Redlining (4.354.0, RL-A, open item 275): the Word copy's words, tables and pictures as text that
flows, with the redlines on it. Words are selected, never typed over: the page is read only.

PageView(QTextEdit)
  show_work(work, color)     draws the document
  redraw()                   draws again only the paragraphs whose redlines changed
  light(id)                  shows one redline
  picked                     Signal(spans, rect, kinds): words were selected ([(paragraph, start, end)]), or a place between
                             two words was clicked; kinds is what the place takes
  touched                    Signal(id): a redline was clicked
  let_go                     Signal(): nothing is selected any more
  key                        Signal(str): 1 to 4, or Esc"""
import posixpath

from lxml import etree
from PySide6.QtCore import QRect, QSize, Qt, QUrl, Signal
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QTextCursor, QTextDocument, QTextImageFormat, QTextLength, QTextTableFormat, QTextBlockFormat, QTextFrameFormat
from PySide6.QtWidgets import QFrame, QTextEdit

import redlinedoc as RD
from . import redlineink as INK

WIDE = 820                                       # the paper's width at most
SIZES = {1: 15, 2: 13.5, 3: 12.5}
ALL = ("Strike", "Replace", "Insert", "Comment")
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
KEYS = {Qt.Key_1: "1", Qt.Key_2: "2", Qt.Key_3: "3", Qt.Key_4: "4", Qt.Key_Escape: "Esc"}


def fonts():
    f = QFont(); f.setFamilies(["Times New Roman", "Tinos", "Liberation Serif", "serif"]); f.setPointSizeF(12)
    return f


class PageView(QTextEdit):
    picked = Signal(object, QRect, object)
    touched = Signal(str)
    let_go = Signal()
    key = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("redlinePage"); self.setReadOnly(True); self.setFrameShape(QFrame.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)      # 4.359.0: one that came later cut the paper's right edge
        self.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
        self.setAccessibleName("The document's page. Select words to redline them.")
        self.setStyleSheet(f"QTextEdit#redlinePage{{background:{INK.PAPER};color:{INK.INK};border:none;"
                           f"selection-background-color:{INK.LIT};selection-color:{INK.INK}}}")
        self.work, self.color, self.lit = None, "FF0000", ""
        self.lines, self.block_of, self.n_of, self._drawn, self._pics = {}, {}, {}, {}, {}

    def changeEvent(self, e):
        super().changeEvent(e)
        if getattr(self, "_doc", None) is not None and self._doc.defaultFont() != fonts():      # 4.378.0 (D80): a change of light
            self._doc.setDefaultFont(fonts())                                                    # or dark gives a page the app's font

    # -------------------------------------------------------------- drawing
    def show_work(self, work, color="FF0000"):
        self.work, self.color, self.lit = work, color, ""
        self.lines, self.block_of, self.n_of, self._drawn, self._pics = {}, {}, {}, {}, {}
        doc = QTextDocument(self); doc.setUndoRedoEnabled(False); doc.setDefaultFont(fonts()); doc.setDocumentMargin(44)
        by = self._by()
        cur = QTextCursor(doc); cur.beginEditBlock()
        blocks, i, first = work.doc.blocks, 0, True
        while i < len(blocks):
            b = blocks[i]
            if b["kind"] == "cell":
                j = i
                while j < len(blocks) and blocks[j]["kind"] == "cell" and blocks[j]["table"] == b["table"]:
                    j += 1
                self._table(cur, blocks[i:j], by, doc)
                i, first = j, True                       # the empty block after a table takes the next paragraph
                continue
            if not first:
                cur.insertBlock()
            first = False
            cur.setBlockFormat(self._format(b))
            self._line(cur, b, by, doc)
            i += 1
        cur.endEditBlock()
        self._doc = doc
        self.setDocument(doc)
        self.n_of = {k: n for n, k in self.block_of.items()}
        self._margins()

    def _by(self):
        by = {}
        for m in self.work.marks:
            by.setdefault(m["para"], []).append(m)
        return by

    @staticmethod
    def _format(b):
        f = QTextBlockFormat(); f.setLineHeight(135, QTextBlockFormat.ProportionalHeight.value)
        f.setTopMargin(12 if b["kind"] == "heading" else 0); f.setBottomMargin(2 if b["kind"] == "cell" else 10)
        if b["kind"] == "box":
            f.setLeftMargin(24)
        return f

    def _line(self, cur, b, by, doc):
        n = b["n"]
        self.block_of[n] = cur.block().blockNumber()
        mine = by.get(n, [])
        self._drawn[n] = self._key(mine)
        ln = self.lines[n] = INK.Line(b["text"], mine, b["label"])
        INK.write(cur, ln, self.color, self.lit, INK.bold(SIZES.get(b["level"], 12)) if b["kind"] == "heading" else None,
                  lambda at, n=n: self._picture(n, at, doc))

    def _table(self, cur, cells, by, doc):
        top = min(c["row"] for c in cells)
        rows, cols = max(c["row"] for c in cells) - top + 1, max(c["col"] for c in cells) + 1
        f = QTextTableFormat(); f.setBorder(1); f.setBorderBrush(QColor("#9AA3AF")); f.setBorderCollapse(True)
        f.setBorderStyle(QTextFrameFormat.BorderStyle_Solid)
        f.setCellPadding(5); f.setCellSpacing(0); f.setWidth(QTextLength(QTextLength.PercentageLength, 100)); f.setBottomMargin(10)
        t = cur.insertTable(rows, cols, f)
        spots = {}
        for c in cells:
            spots.setdefault((c["row"] - top, c["col"]), []).append(c)
        for (r, k), bs in spots.items():
            cc = t.cellAt(r, k).firstCursorPosition()
            for x, b in enumerate(bs):
                if x:
                    cc.insertBlock()
                cc.setBlockFormat(self._format(b))
                self._line(cc, b, by, doc)
                self.block_of[b["n"]] = (t, r, k, x)
        for b in cells:                                    # numbered once every cell is in place
            t_, r, k, x = self.block_of[b["n"]]
            bl = t_.cellAt(r, k).firstCursorPosition().block()
            for _ in range(x):
                bl = bl.next()
            self.block_of[b["n"]] = bl.blockNumber()
        cur.movePosition(QTextCursor.End)

    @staticmethod
    def _key(marks):
        return tuple((m["id"], m["kind"], m["s"], m["e"], m["new"], m.get("tint")) for m in marks)

    def redraw(self, light=None):
        """The paragraphs whose redlines changed, and the one lit before and now."""
        by, old = self._by(), self.lit
        if light is not None:
            self.lit = light
        change = {n for n in set(by) | {n for n, k in self._drawn.items() if k} if self._drawn.get(n) != self._key(by.get(n, []))}
        if old != self.lit:
            change |= {n for n, ln in self.lines.items() if (old and old in ln.spots) or (self.lit and self.lit in ln.spots)}
        for n in sorted(change):
            bl = self.document().findBlockByNumber(self.block_of[n])
            cur = QTextCursor(bl)
            cur.beginEditBlock()
            cur.setPosition(bl.position()); cur.setPosition(bl.position() + bl.length() - 1, QTextCursor.KeepAnchor)
            cur.removeSelectedText()
            self._line(cur, self.work.doc.blocks[n], by, self.document())
            cur.endEditBlock()
        return len(change)

    def _picture(self, n, at, doc):
        """A picture as itself when Qt can draw it, else a box saying what it is. It is one letter, as in the text."""
        f = QTextImageFormat()
        name = f"redline://{n}/{at}"
        if name not in self._pics:
            im, wide = self._image(n, at)
            doc.addResource(QTextDocument.ImageResource, QUrl(name), im)
            self._pics[name] = wide or im.width()
        f.setName(name); f.setWidth(min(self._pics[name], WIDE - 120))
        return f

    def _image(self, n, at):
        d = self.work.doc
        el = next((el for el, _r, a, _b, _t in d.paras[n].atoms() if a == at), None)
        says = "Equation" if el is not None and "math" in etree.QName(el).namespace else "Picture"
        wide = 0
        if el is not None:
            ext = next(el.iter(WP + "extent"), None)
            wide = int(ext.get("cx") or 0) / 9525 if ext is not None else 0
            blip = next(el.iter(A + "blip"), None)
            data = self._part(blip.get(R + "embed")) if blip is not None else None
            im = QImage.fromData(data) if data else QImage()
            if not im.isNull():
                return im, wide
        im = QImage(QSize(int(min(wide or 160, 400)), 60), QImage.Format_RGB32); im.fill(QColor("#EEF1F5"))
        p = QPainter(im); p.setPen(QColor("#4E5D71")); p.drawRect(0, 0, im.width() - 1, im.height() - 1)
        p.drawText(im.rect(), Qt.AlignCenter, says); p.end()
        return im, 0

    def _part(self, rid):
        d = self.work.doc
        if not hasattr(self, "_rels") or self._rels[0] is not d:
            raw = d.data.get("word/_rels/document.xml.rels")
            self._rels = (d, {x.get("Id"): x.get("Target") for x in etree.fromstring(raw)} if raw else {})
        t = self._rels[1].get(rid or "")
        return d.data.get(t.lstrip("/") if t.startswith("/") else posixpath.normpath("word/" + t)) if t else None

    # -------------------------------------------------------------- the paper's margins
    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._margins()

    def _margins(self):
        side = max(0, (self.width() - WIDE) // 2)
        if self.viewportMargins().left() != side:
            self.setViewportMargins(side, 0, side, 0)
        if self.work is not None and self.document().textWidth() > self.viewport().width():
            self.document().setTextWidth(self.viewport().width())      # 4.359.0: else a bar along the bottom, to scroll a few letters

    # -------------------------------------------------------------- selecting
    def spans(self):
        """[(paragraph, start, end)] of what is selected, in the customer's letters."""
        cur = self.textCursor()
        if cur.hasComplexSelection():                      # whole cells: each one's words
            r, rs, c, cs = cur.selectedTableCells()
            t, out = cur.currentTable(), []
            for i in range(r, r + rs):
                for j in range(c, c + cs):
                    bl, end = t.cellAt(i, j).firstCursorPosition().block(), t.cellAt(i, j).lastCursorPosition().position()
                    while bl.isValid() and bl.position() <= end:
                        n = self.n_of.get(bl.blockNumber())
                        if n is not None and self.lines[n].text:
                            out.append((n, 0, len(self.lines[n].text)))
                        bl = bl.next()
            return out
        a, b = cur.selectionStart(), cur.selectionEnd()
        bl, out = self.document().findBlock(a), []
        while bl.isValid() and bl.position() <= b:
            n = self.n_of.get(bl.blockNumber())
            if n is not None:
                ln = self.lines[n]
                s, e = ln.source(max(0, a - bl.position())), ln.source(min(b - bl.position(), bl.length() - 1))
                if e > s:
                    out.append((n, s, e))
            bl = bl.next()
        return out

    def select(self, spans):
        """Selects words by their letters (the keyboard's way in, and the tests')."""
        (n, s, _e), (n2, _s, e2) = spans[0], spans[-1]
        at = lambda n, x: self.document().findBlockByNumber(self.block_of[n]).position() + self.lines[n].shown(x)   # noqa: E731
        cur = self.textCursor()
        cur.setPosition(at(n, s)); cur.setPosition(at(n2, max(e2 - 1, 0)) + (1 if e2 else 0), QTextCursor.KeepAnchor)
        self.setTextCursor(cur); self.ensureCursorVisible()
        self.offer()

    def offer(self):
        """Says what is selected, or the place clicked between two words."""
        cur = self.textCursor()
        spans = self.spans() if cur.hasSelection() else []
        if spans:
            c = QTextCursor(cur); c.setPosition(cur.selectionStart()); r = self.cursorRect(c)
            c.setPosition(cur.selectionEnd()); r = r.united(self.cursorRect(c))
            pic = any(RD.OBJ in self.lines[n].text[s:e] for n, s, e in spans)
            self.picked.emit(spans, self._mine(r), ("Insert", "Comment") if pic else ALL)
            return
        if cur.hasSelection():
            self.let_go.emit()
            return
        n = self.n_of.get(cur.block().blockNumber())
        if n is None:
            self.let_go.emit()
            return
        ln = self.lines[n]
        mid = ln.mark_at(cur.positionInBlock()) if cur.positionInBlock() else ""
        if mid:
            self.let_go.emit(); self.touched.emit(mid)
            return
        at = INK.snap(ln.text, ln.source(cur.positionInBlock()))
        self.picked.emit([(n, at, at)], self._mine(self.cursorRect()), ("Insert",))

    def _mine(self, r):
        return QRect(self.viewport().mapTo(self, r.topLeft()), r.size())

    def mouseReleaseEvent(self, e):
        super().mouseReleaseEvent(e)
        if e.button() == Qt.LeftButton and self.work is not None:
            self.offer()

    def mousePressEvent(self, e):
        self.let_go.emit()
        super().mousePressEvent(e)

    def keyPressEvent(self, e):
        k = KEYS.get(e.key())
        if k and not e.modifiers() & (Qt.ControlModifier | Qt.AltModifier):
            self.key.emit(k)
            return
        super().keyPressEvent(e)

    def keyReleaseEvent(self, e):
        super().keyReleaseEvent(e)
        if e.key() == Qt.Key_Shift and self.textCursor().hasSelection():
            self.offer()

    def clear_selection(self):
        c = self.textCursor(); c.clearSelection(); self.setTextCursor(c)

    def light(self, mid):
        """Shows one redline on the page, scrolled to."""
        n = next((n for n, ln in self.lines.items() if mid in ln.spots), None)
        self.redraw(mid if n is not None else "")
        if n is not None:
            bl = self.document().findBlockByNumber(self.block_of[n])
            a, _b = (self.lines[n].spans(mid) or [(0, 0)])[0]
            c = QTextCursor(bl); c.setPosition(bl.position() + a)
            self.setTextCursor(c); self.ensureCursorVisible()
        return n is not None

    def rect_of(self, mid):
        n = next((n for n, ln in self.lines.items() if mid in ln.spots), None)
        if n is None:
            return QRect()
        bl = self.document().findBlockByNumber(self.block_of[n])
        c = QTextCursor(bl); c.setPosition(bl.position() + (self.lines[n].spans(mid) or [(0, 0)])[0][0])
        return self._mine(self.cursorRect(c))
