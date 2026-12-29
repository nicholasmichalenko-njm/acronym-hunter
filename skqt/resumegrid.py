"""The table of the Resumes tab (4.369.0, RP-1, open item 301; the approved sketch of 2026-12-28): one row for each person, one
column for each heading of the blank template. A cell shows the first lines of what stands under the heading and, below it, in
words and color, where it stands: OK, Needs a Change with its note, Not Needed, Not looked at yet, Heading missing. Rows are as
tall as their words. Plain Qt; rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import QEvent, QPointF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QTextLayout, QTextOption
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QStyle, QStyledItemDelegate, QTableWidget, QTableWidgetItem

import resumecheck as RC
import resumeread as RR
from . import design as D

BODY, STATUS, TONE = Qt.UserRole + 1, Qt.UserRole + 2, Qt.UserRole + 3
LINES, PAD, SIDE, PERSON, NARROW = 4, 8, 5, 190, 190              # lines of a resume's words shown; the panel below shows them all


def fit(text, font, width, most):
    """The lines a text takes at this width, at most this many; the last ends in ... when there is more."""
    if not text:
        return []
    m, out = QFontMetricsF(font), []
    opt = QTextOption(); opt.setWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
    text = " \u2028".join(x.replace("\t", "  ") for x in text.split("\n"))
    lay = QTextLayout(text, font); lay.setTextOption(opt); lay.beginLayout()
    while True:
        ln = lay.createLine()
        if not ln.isValid():
            break
        ln.setLineWidth(max(20, width))
        if len(out) == most:
            at = ln.textStart()
            if text[at - 1] != "\u2028":                       # cut in the middle of a line, not at the end of one
                out[-1] = m.elidedText(out[-1] + " " + text[at:at + 40], Qt.ElideRight, width)
            out[-1] = out[-1] if out[-1].endswith("\u2026") else m.elidedText(out[-1], Qt.ElideRight, width - m.horizontalAdvance("\u2026")).rstrip("\u2026 ") + "\u2026"
            break
        out.append(text[ln.textStart():ln.textStart() + ln.textLength()].replace("\u2028", "").rstrip())
    lay.endLayout()
    return out


def status(c):
    """(the line under a cell's words, its color)"""
    st = RC.state(c)
    if st == RC.UNREAD:
        return RC.SAYS[RC.UNREAD], "muted"
    if st == RC.CHANGE:
        return RC.WORDS[st] + (f": {c['note']}" if c["note"] else ""), "warn"
    if st in (RC.OK, RC.NOT):
        return RC.WORDS[st], "ok" if st == RC.OK else "muted"
    if c["st"] == RR.TEXT:
        return f"Changed since it was marked {RC.WORDS[c['was']]}" if c["was"] else RC.OPEN, "warn" if c["was"] else "muted"
    return "", ""


class Cell(QStyledItemDelegate):
    def parts(self, i, wide):
        """[(lines, font, color name)] from top to bottom."""
        f = QFont(self.parent().font()); b = QFont(f); b.setBold(True)
        body, st, tone = i.data(BODY) or "", i.data(STATUS) or "", i.data(TONE) or ""
        gone = body in (RC.SAYS[RR.MISSING], RC.SAYS[RR.EMPTY]) and tone != "text"
        quiet = gone and tone in ("ok", "muted", "warn")            # answered: the red is over
        first = (fit(body, b if gone or i.column() == 0 else f, wide, 2 if i.column() == 0 else LINES), b if gone or i.column() == 0 else f, "text" if quiet or not gone else "crit")
        return [p for p in (first, (fit(st, f, wide, 3), f, tone if tone in D.tokens() else "muted")) if p[0]]

    def sizeHint(self, _opt, i):
        w = self.parent().columnWidth(i.column())
        tall = sum(len(ls) * QFontMetricsF(f).lineSpacing() + 3 for ls, f, _c in self.parts(i, w - 2 * SIDE))
        return QSize(w, int(tall + 2 * PAD))

    def paint(self, p, opt, i):
        t, r = D.tokens(), opt.rect
        on = bool(opt.state & QStyle.State_Selected)
        p.save(); p.setClipRect(r)
        p.fillRect(r, QColor(t["accent_soft"] if on else t["surface"]))
        y = r.top() + PAD
        for ls, f, c in self.parts(i, r.width() - 2 * SIDE):
            m = QFontMetricsF(f); p.setFont(f); p.setPen(QColor(t[c]))
            for ln in ls:
                p.drawText(QPointF(r.left() + SIDE, y + m.ascent()), ln); y += m.lineSpacing()
            y += 3
        if on:
            p.setPen(QColor(t["accent"])); p.drawRect(r.adjusted(0, 0, -1, -1))
        p.restore()


class Head(QHeaderView):
    """Each heading and, under it in lighter words, what the RFP asks for there (4.369.0, RP-2): at most three lines; the panel has all."""

    def __init__(self, grid):
        super().__init__(Qt.Horizontal, grid)
        self.setSectionsClickable(True)

    def parts(self, c, wide):
        g = self.parent(); b = QFont(g.font()); b.setBold(True)
        name = g.heads[c - 1] if 1 <= c <= len(g.heads) else None
        ask = "; ".join(g.asked.get(name["id"], ())) if name else ""
        return [(fit(name["name"] if name else "Person", b, wide, 2), b, "text"), (fit("RFP: " + ask if ask else "", g.font(), wide, 3), g.font(), "muted")]

    def tall(self):
        return int(max(sum(len(ls) * QFontMetricsF(f).lineSpacing() for ls, f, _c in self.parts(c, self.sectionSize(c) - 2 * SIDE)) for c in range(self.count())) + 2 * PAD) if self.count() else 0

    def paintSection(self, p, r, c):
        t = D.tokens(); p.save(); p.setClipRect(r)
        p.fillRect(r, QColor(t["surface2"])); p.setPen(QColor(t["border"])); p.drawLine(r.bottomLeft(), r.bottomRight()); p.drawLine(r.topRight(), r.bottomRight())
        y = r.top() + PAD
        for ls, f, tone in self.parts(c, r.width() - 2 * SIDE):
            m = QFontMetricsF(f); p.setFont(f); p.setPen(QColor(t[tone]))
            for ln in ls:
                p.drawText(QPointF(r.left() + SIDE, y + m.ascent()), ln); y += m.lineSpacing()
        p.restore()


class Grid(QTableWidget):
    picked = Signal(str, str)                              # a document and a heading ("" on the person)

    def __init__(self):
        super().__init__(0, 1)
        self.setItemDelegate(Cell(self)); self.setAccessibleName("Resumes: a row for each person, a column for each heading")
        self.setProperty("sk_rows_fixed", True)            # its rows are as tall as their words
        self.verticalHeader().setVisible(False); self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setSelectionMode(QAbstractItemView.SingleSelection); self.setSelectionBehavior(QAbstractItemView.SelectItems)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel); self.setTabKeyNavigation(False)
        self.docs, self.heads, self.asked, self._laid = [], [], {}, None
        self.setHorizontalHeader(Head(self))
        hh = self.horizontalHeader(); hh.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter); hh.setHighlightSections(False)
        self._soon = QTimer(self); self._soon.setSingleShot(True); self._soon.setInterval(0); self._soon.timeout.connect(self._tall)
        hh.sectionResized.connect(lambda *_a: self._soon.start())
        self.currentCellChanged.connect(lambda r, c, *_a: self.picked.emit(*self.at(r, c)))
        D.themed(self, lambda t: f"QTableWidget{{gridline-color:{t['border']}}}")

    def viewportEvent(self, e):
        return True if e.type() == QEvent.ToolTip else super().viewportEvent(e)      # the panel below has all of it: no wall of words on hover

    def at(self, r, c):
        return (self.docs[r] if 0 <= r < len(self.docs) else "", self.heads[c - 1]["id"] if 1 <= c <= len(self.heads) else "")

    def show_rows(self, files, heads, under, asked=None):
        """under(file) -> (the line under the person, its color)."""
        now = self.at(self.currentRow(), self.currentColumn())
        self.blockSignals(True)
        self.asked = asked or {}
        self.heads, self.docs = list(heads), [f["doc"] for f in files]
        self.setColumnCount(len(heads) + 1); self.setRowCount(len(files))
        self.setHorizontalHeaderLabels(["Person"] + [h["name"] + ("\nRFP: " + "; ".join(self.asked[h["id"]]) if self.asked.get(h["id"]) else "") for h in heads])
        for c, h in enumerate(heads, 1):
            self.horizontalHeaderItem(c).setToolTip(self.horizontalHeaderItem(c).text())
        for r, f in enumerate(files):
            a, b = RC.who(f)
            line, tone = under(f)
            self._put(r, 0, a, "\n".join(x for x in (b, line) if x), tone)
            for c, h in enumerate(heads, 1):
                x = RC.cell(f, h)
                st, tone = status(x)
                body = x["text"] if x["st"] == RR.TEXT else RC.SAYS[x["st"]] if x["st"] != RC.UNREAD else ""
                if x["maybe"] and not x["mark"]:
                    st = f"Renamed? {x['maybe']}"
                    tone = "accent"
                self._put(r, c, body, st, tone)
        self.blockSignals(False)
        self.lay_out()
        if now[0] in self.docs:
            self.go(*now)

    def _put(self, r, c, body, st, tone):
        it = QTableWidgetItem("\n".join(x for x in (body, st) if x))
        it.setData(BODY, body); it.setData(STATUS, st); it.setData(TONE, tone)
        it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
        self.setItem(r, c, it)

    def go(self, doc, hid):
        if doc in self.docs:
            c = next((n for n, h in enumerate(self.heads, 1) if h["id"] == hid), 0)
            self.setCurrentCell(self.docs.index(doc), c); self.scrollToItem(self.item(self.currentRow(), c))

    def lay_out(self):
        """The person's column, and the rest shared evenly; wider than the window, the table scrolls. A width set by hand stays
        until the headings or the window's width change."""
        wide, n = self.viewport().width(), len(self.heads)
        if n and self._laid != (wide, [h["id"] for h in self.heads]):
            self._laid = (wide, [h["id"] for h in self.heads])
            hh = self.horizontalHeader(); hh.setSectionResizeMode(QHeaderView.Interactive); hh.setStretchLastSection(True)
            self.setColumnWidth(0, PERSON)
            for c in range(1, n + 1):
                self.setColumnWidth(c, max(NARROW, (wide - PERSON) // n))
        self._tall()

    def _tall(self):
        hh = self.horizontalHeader()
        if hh.tall() and hh.height() != hh.tall():
            hh.setFixedHeight(hh.tall())
        self.resizeRowsToContents()

    def resizeEvent(self, e):
        super().resizeEvent(e); self.lay_out()
