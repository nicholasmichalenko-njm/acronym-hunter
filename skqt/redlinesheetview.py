"""An Excel file's sheets on Redlining (4.354.0, RL-A, open item 275): shown as their cells, with the redlines on them. Words
are selected inside a text cell as on a page; a cell that holds a number or a formula is redlined whole.

SheetView has the same signals and functions as redlineview.PageView (picked, touched, let_go, key; show_work, redraw,
light, select, rect_of); its spans are [((sheet, cell), start, end)]."""
from PySide6.QtCore import QAbstractTableModel, QEvent, QModelIndex, QPointF, QRect, QRectF, Qt, Signal, QSize
from PySide6.QtGui import QColor, QFont, QMouseEvent, QPalette, QTextCursor, QTextDocument, QFontMetricsF
from PySide6.QtWidgets import QAbstractItemView, QFrame, QStyledItemDelegate, QTabBar, QTableView, QTextEdit, QVBoxLayout, QWidget

import redlinesheet as RS
from counted import s as _pl
from openpyxl.utils import get_column_letter
from . import design as D, redlineink as INK
from .redlineview import KEYS
from .titlecase import keep

WIDEST = 420
_LINE = QColor("#D5DAE0")


def _font():
    f = QFont(); f.setFamilies(["Calibri", "Carlito", "Segoe UI", "sans-serif"]); f.setPointSizeF(11)
    return f


class _Model(QAbstractTableModel):
    def __init__(self, grid, parent=None):
        super().__init__(parent)
        self.grid = grid
        self.wide = max((len(r) for r in grid["rows"]), default=0)

    def rowCount(self, p=QModelIndex()):
        return 0 if p.isValid() else len(self.grid["rows"])

    def columnCount(self, p=QModelIndex()):
        return 0 if p.isValid() else self.wide

    def cell(self, i):
        return self.grid["rows"][i.row()][i.column()]

    def data(self, i, role=Qt.DisplayRole):
        if role == Qt.DisplayRole:
            return self.cell(i)["text"]
        if role == Qt.ToolTipRole and self.cell(i)["formula"]:
            return self.cell(i)["formula"]
        return None

    def headerData(self, k, way, role=Qt.DisplayRole):
        return (get_column_letter(k + 1) if way == Qt.Horizontal else str(k + 1)) if role == Qt.DisplayRole else None


class _Drawn(QStyledItemDelegate):
    def __init__(self, view):
        super().__init__(view)
        self.view = view
        self._fm = QFontMetricsF(_font())
        self._one = 0                                             # the height of a cell with one line

    def doc(self, i, wide):
        c = i.model().cell(i)
        d = QTextDocument(); d.setDefaultFont(_font()); d.setDocumentMargin(5); d.setTextWidth(max(20, wide))
        INK.write(QTextCursor(d), self.view.line(c), self.view.color, self.view.lit)
        return d

    def paint(self, p, opt, i):
        p.save(); p.setClipRect(opt.rect); p.fillRect(opt.rect, QColor(INK.PAPER)); p.translate(opt.rect.topLeft())
        self.doc(i, opt.rect.width()).drawContents(p, QRectF(0, 0, opt.rect.width(), opt.rect.height()))
        p.restore()

    def sizeHint(self, opt, i):
        c, w = i.model().cell(i), self.view.table.columnWidth(i.column())
        if self.view.marks_at(c["ref"]):
            return self.doc(i, w).size().toSize()
        if not c["text"]:
            return super().sizeHint(opt, i)
        if "\n" not in c["text"] and self._fm.horizontalAdvance(c["text"]) < w - 14:      # most cells: no need to lay them out
            self._one = self._one or self.doc(i, 10000).size().toSize().height()
            return QSize(w, self._one)
        return self.doc(i, w).size().toSize()


class _Cell(QTextEdit):
    """The words of the cell clicked, to select in."""
    def __init__(self, view):
        super().__init__(view.table.viewport())
        self.view, self.line, self.ref = view, None, ""
        self.setReadOnly(True); self.setFrameShape(QFrame.NoFrame)
        self.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded); self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setObjectName("redlineCell")
        self.setStyleSheet(f"QTextEdit#redlineCell{{background:{INK.PAPER};color:{INK.INK};border:2px solid #2E7BE0;"
                           f"selection-background-color:{INK.LIT};selection-color:{INK.INK}}}")
        self.hide()

    def put(self, i):
        c = i.model().cell(i)
        self.ref, self.line = c["ref"], self.view.line(c)
        d = QTextDocument(self); d.setUndoRedoEnabled(False); d.setDefaultFont(_font()); d.setDocumentMargin(3)
        INK.write(QTextCursor(d), self.line, self.view.color, self.view.lit)
        self.setDocument(d)
        r = self.view.table.visualRect(i)
        r.setHeight(max(r.height(), 26))
        self.setGeometry(r); self.show(); self.raise_()

    def keyPressEvent(self, e):
        k = KEYS.get(e.key())
        if k and not e.modifiers() & (Qt.ControlModifier | Qt.AltModifier):
            self.view.key.emit(k)
        else:
            super().keyPressEvent(e)

    def keyReleaseEvent(self, e):
        super().keyReleaseEvent(e)
        if e.key() == Qt.Key_Shift and self.textCursor().hasSelection():
            self.view.offer()

    def mousePressEvent(self, e):
        self.view.let_go.emit()
        super().mousePressEvent(e)

    def mouseReleaseEvent(self, e):
        super().mouseReleaseEvent(e)
        if e.button() == Qt.LeftButton:
            self.view.offer()


class SheetView(QWidget):
    picked = Signal(object, QRect, object)
    touched = Signal(str)
    let_go = Signal()
    key = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["s"])
        self.table = QTableView(); self.table.setObjectName("redlineSheet")
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers); self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.setWordWrap(True); self.table.setAccessibleName("The sheet's cells. Select words in a cell to redline them.")
        self.table.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel); self.table.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        pal = self.table.palette(); pal.setColor(QPalette.Base, QColor(INK.PAPER)); self.table.setPalette(pal)
        self.table.setStyleSheet(f"QTableView#redlineSheet{{background:{INK.PAPER};gridline-color:{_LINE.name()}}}")
        self.table.setItemDelegate(_Drawn(self))
        v.addWidget(self.table, 1)
        self.more = D.label("", "muted"); v.addWidget(self.more); self.more.hide()
        self.tabs = QTabBar(); self.tabs.setObjectName("sectionbar"); self.tabs.setExpanding(False); self.tabs.setUsesScrollButtons(True); keep(self.tabs)
        self.tabs.currentChanged.connect(self._sheet); v.addWidget(self.tabs)
        self.cell_view = _Cell(self)
        self.table.viewport().installEventFilter(self); self.table.installEventFilter(self)
        for bar in (self.table.verticalScrollBar(), self.table.horizontalScrollBar()):
            bar.valueChanged.connect(lambda _v: self.close_cell())
        self.work, self.color, self.lit, self.name, self._by, self._shown, self._press = None, "FF0000", "", "", {}, {}, False

    # -------------------------------------------------------------- drawing
    def show_work(self, work, color="FF0000"):
        self.work, self.color, self.lit, self.name, self._grids = work, color, "", "", {}
        self._index()
        self.tabs.blockSignals(True)
        while self.tabs.count():
            self.tabs.removeTab(0)
        for i, s in enumerate(work.doc.sheets):
            self.tabs.addTab(s["name"].replace("&", "&&"))
            self.tabs.setTabToolTip(i, "This sheet is hidden in Excel" if s["hidden"] else "")
        first = next((i for i, s in enumerate(work.doc.sheets) if not s["hidden"]), 0)
        self.tabs.setCurrentIndex(first)
        self.tabs.blockSignals(False)
        self._sheet(first)

    def _index(self):
        self._by = {}
        for m in self.work.marks:
            self._by.setdefault((m["sheet"], m["cell"]), []).append(m)

    def marks_at(self, ref):
        return self._by.get((self.name, ref), [])

    def line(self, c):
        return INK.Line(c["text"], self.marks_at(c["ref"]))

    def _sheet(self, i):
        self.close_cell(); self.let_go.emit()
        if self.work is None or not 0 <= i < len(self.work.doc.sheets):
            return
        g = self._grids.get(i) or self._grids.setdefault(i, self.work.doc.grid(i))
        self.name = g["name"]
        self.model = _Model(g, self)
        self.table.clearSpans(); self.table.setModel(self.model)
        for c in range(self.model.wide):
            w = g["widths"].get(c + 1)
            if w == 0:
                self.table.setColumnHidden(c, True)
                continue
            self.table.setColumnHidden(c, False)
            self.table.setColumnWidth(c, int(min(WIDEST, max(40, (w or 11) * 7.5 + 8))))
        for r1, c1, r2, c2 in g["merged"]:
            if r1 <= self.model.rowCount() and c1 <= self.model.wide:
                self.table.setSpan(r1 - 1, c1 - 1, min(r2, self.model.rowCount()) - r1 + 1, min(c2, self.model.wide) - c1 + 1)
        self.table.resizeRowsToContents()
        self.more.setVisible(bool(g["more"]))
        self.more.setText(f"{g['more']:,} more row{_pl(g['more'])} below are not shown here. They stay in the file as they are." if g["more"] else "")

    def redraw(self, light=None):
        old = {k: [(m["id"], m["new"], m["s"], m["e"]) for m in ms] for k, ms in self._by.items()}
        if light is not None:
            self.lit = light
        self._index()
        new = {k: [(m["id"], m["new"], m["s"], m["e"]) for m in ms] for k, ms in self._by.items()}
        change = [k for k in set(old) | set(new) if old.get(k) != new.get(k)]
        for _s, ref in (k for k in change if k[0] == self.name):
            r = RS.spot(ref)[0] - 1
            if r < self.model.rowCount():
                self.table.resizeRowToContents(r)
        self.close_cell()
        self.table.viewport().update()
        return len(change)

    # -------------------------------------------------------------- selecting
    def _at(self, ref):
        r, c = RS.spot(ref)
        return self.model.index(r - 1, c - 1)

    def close_cell(self):
        self.cell_view.hide()

    def eventFilter(self, o, e):
        t = e.type()
        if o is self.table and t == QEvent.KeyPress and self.work is not None:
            k = KEYS.get(e.key())
            if k:
                self.key.emit(k)
                return True
            if e.key() in (Qt.Key_Return, Qt.Key_Enter) and self.table.currentIndex().isValid():
                self.open_cell(self.table.currentIndex())
                return True
        if o is self.table.viewport() and self.work is not None and t in (QEvent.MouseButtonPress, QEvent.MouseMove, QEvent.MouseButtonRelease):
            if t == QEvent.MouseButtonPress and e.button() == Qt.LeftButton:
                self.let_go.emit(); self.close_cell()
                i = self.table.indexAt(e.position().toPoint())
                if not i.isValid():
                    return False
                self.table.setCurrentIndex(i)
                if self.open_cell(i):
                    self._press = True
                    self._pass(e)
                return True
            if self._press:                                  # one press and drag selects, though the cell opened under it
                self._pass(e)
                if t == QEvent.MouseButtonRelease:
                    self._press = False
                return True
        return super().eventFilter(o, e)

    def _pass(self, e):
        vp = self.cell_view.viewport()
        at = QPointF(vp.mapFrom(self.table.viewport(), e.position().toPoint()))
        ev = QMouseEvent(e.type(), at, e.globalPosition(), e.button(), e.buttons(), e.modifiers())
        {QEvent.MouseButtonPress: self.cell_view.mousePressEvent, QEvent.MouseMove: self.cell_view.mouseMoveEvent,
         QEvent.MouseButtonRelease: self.cell_view.mouseReleaseEvent}[e.type()](ev)

    def open_cell(self, i):
        """The cell's words to select in, or the bar at once for a cell that is redlined whole. True when it is words."""
        c = self.model.cell(i)
        takes = self.work.takes((self.name, c["ref"]))
        here = self.marks_at(c["ref"])
        if takes == RS.ALL:
            self.cell_view.put(i); self.cell_view.setFocus()
            return True
        if here:
            self.touched.emit(here[0]["id"])
            if any(m["kind"] != "Comment" for m in here):
                return False
        self.picked.emit([((self.name, c["ref"]), 0, len(c["text"]))], self._rect(i), takes)
        return False

    def _rect(self, i):
        r = self.table.visualRect(i)
        return QRect(self.table.viewport().mapTo(self, r.topLeft()), r.size())

    def offer(self):
        cv = self.cell_view
        if cv.line is None or not cv.isVisibleTo(self):
            return
        cur, ln, where = cv.textCursor(), cv.line, (self.name, cv.ref)
        rect = QRect(cv.viewport().mapTo(self, cv.cursorRect().topLeft()), cv.cursorRect().size())
        # a cell with line breaks is several blocks in Qt, each break one place, as it is one letter
        s, e = ln.source(cur.selectionStart()), ln.source(cur.selectionEnd())
        if cur.hasSelection() and e > s:
            self.picked.emit([(where, s, e)], rect, RS.ALL)
            return
        mid = ln.mark_at(cur.position())
        if mid:
            self.let_go.emit(); self.touched.emit(mid)
            return
        at = INK.snap(ln.text, s)
        self.picked.emit([(where, at, at)], rect, ("Insert",))

    def select(self, spans):
        (sheet, ref), s, e = spans[0]
        self.go_sheet(sheet)
        i = self._at(ref)
        self.table.scrollTo(i)
        if not self.open_cell(i):
            return
        cv = self.cell_view
        cur = cv.textCursor(); cur.setPosition(cv.line.shown(s)); cur.setPosition(cv.line.shown(max(e - 1, 0)) + (1 if e else 0), QTextCursor.KeepAnchor)
        cv.setTextCursor(cur)
        self.offer()

    def clear_selection(self):
        self.close_cell()

    def go_sheet(self, name):
        k = next((i for i, s in enumerate(self.work.doc.sheets) if s["name"] == name), None)
        if k is not None and name != self.name:
            self.tabs.setCurrentIndex(k)

    def light(self, mid):
        m = next((m for m in self.work.marks if m["id"] == mid), None)
        if m is not None:
            self.go_sheet(m["sheet"])
        self.redraw(mid if m is not None else "")
        if m is not None:
            self.table.scrollTo(self._at(m["cell"])); self.table.setCurrentIndex(self._at(m["cell"]))
        return m is not None

    def rect_of(self, mid):
        m = next((m for m in self.work.marks if m["id"] == mid), None)
        return self._rect(self._at(m["cell"])) if m is not None and m["sheet"] == self.name else QRect()
