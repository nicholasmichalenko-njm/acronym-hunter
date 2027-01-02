"""The list inside Add Documents (4.376.0; out of adddocs): the lines of the folders the files came in, the boxes that check
files, Add Files... and Add a Folder..., and the answers kept while the list is made again. Nicholas 2026-12-30: "I want to
be able to select one or multiple to assign the folder and type. Might be good with checkboxes on the lefthand side."
AddDialog and Start an Effort (startfiles) use it. Nothing here copies or changes a file."""
import contextlib
import os

from PySide6.QtCore import QMetaObject, QRect, Qt
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QDialog, QLabel, QSizePolicy, QTableWidgetItem

import docintake as DI

from .flow import FlowLayout

FILE, ASK = 0, 3                                             # the columns of a file's name and box, and of its Details
WIDE = (250, 170, 210, 330, 84)                              # each column's width
LEAST = (140, 120, 120, 240, 84)                             # and what it keeps in a window with little room


def shared(owner, items):
    """One list of (words, key) for every row's box: filled once, and what is added to it is offered in every row."""
    return fill(QStandardItemModel(owner), items)


def fill(m, items):
    m.clear()
    for words, key in items:
        it = QStandardItem(words); it.setData(key, Qt.UserRole); m.appendRow(it)
    return m


class Row(dict):
    """A row's boxes and marks. A box that only some types ask for (LATER) is made the first time it is needed: with 200
    files, making all of them held the window for seconds."""
    LATER = ("stage", "num", "ret", "deliv", "vol", "what", "says")     # as they stand in Details; "what" is always there

    def __init__(self, make, **marks):
        super().__init__(marks)
        self.make = make

    def __missing__(self, k):
        if k not in self.LATER:
            raise KeyError(k)
        self.make(k)
        return self[k]

    def place(self, k):
        """Put a box just made where it belongs in Details, hidden."""
        self["ask"].insertWidget(sum(1 for x in self.LATER[:self.LATER.index(k)] if x in self and self["ask"].indexOf(self[x]) >= 0), self[k])
        self[k].hide()

    def show(self, k, on):
        if on or k in self:
            self[k].setVisible(on)


class Details(FlowLayout):
    """A row's boxes in Details: what has no room goes on a second line (4.377.0: at Size 150% they came over each other).
    The boxes that can be wide share what a line has left."""
    SIDE = 4

    def __init__(self, parent):
        super().__init__(parent, spacing=6)

    def setGeometry(self, rect):
        inner = rect.adjusted(self.SIDE, 0, -self.SIDE, 0)
        top = (rect.height() - self.heightForWidth(inner.width())) // 2
        super().setGeometry(inner.adjusted(0, max(0, min(2, top)), 0, 0))

    def tall(self, width, one):
        """The height of a row this wide: one line's when the boxes fit in it (less the line under the row), else what they need."""
        need = self.heightForWidth(width - 2 * self.SIDE)
        return one if need < one else need + 4

    def _level(self, row, rect, tall):
        super()._level(row, rect, tall)
        wide = [it for it in row if it.widget().sizePolicy().horizontalPolicy() == QSizePolicy.Expanding]
        spare = rect.right() - row[-1].geometry().right() if row else 0
        for it in row:
            g = it.geometry()
            if g.height() < tall and not isinstance(it.widget(), QLabel):      # the number, level with the choosers (words are already)
                g.translate(0, (tall - g.height()) // 2); it.setGeometry(g)
            if it in wide and spare > 0:
                more = min(spare // len(wide), it.widget().maximumWidth() - g.width())
                wide.remove(it); spare -= more
                it.setGeometry(QRect(g.x(), g.y(), g.width() + more, g.height()))
                for other in row[row.index(it) + 1:]:
                    other.setGeometry(other.geometry().translated(more, 0))


class Lines:
    """What AddDialog's table does with folders and boxes."""

    def share(self):
        """In a narrow window File, Type and Folder give Details the room its boxes need, and take it back in a wider one. A
        column the person dragged stays as it is while the room does not change."""
        if self.program:
            return
        short = max(0, LEAST[ASK] + sum(WIDE) - WIDE[ASK] - self.table.viewport().width())
        if short == self.short:
            return
        self.short = short
        can = sum(WIDE) - sum(LEAST) - (WIDE[ASK] - LEAST[ASK])
        for c in (0, 1, 2):
            self.table.setColumnWidth(c, WIDE[c] - (WIDE[c] - LEAST[c]) * min(short, can) // can)
        QMetaObject.invokeMethod(self.table.horizontalHeader(), "resizeSections", Qt.DirectConnection)     # Details takes what is left now, not later

    def details_resized(self, c):
        """The Details column is wider or narrower (the window was). Worked out when the table has finished laying itself out:
        widths set in the middle of it left the columns too wide or too narrow after a jump in size (4.378.0, D114)."""
        if c == ASK:
            self.fit(); self.settle_widths.start()

    def showEvent(self, e):                                  # only now are the boxes as wide as they will be
        super().showEvent(e)
        self.share(); self.fit()

    def fit(self, rows=None):
        """Each row as tall as its Details needs in the column as it is now."""
        width = self.table.columnWidth(ASK) - self.table.showGrid()          # the line between columns takes one of them (4.383.0)
        one = self.table.verticalHeader().defaultSectionSize()
        for r in range(len(self.rows)) if rows is None else rows:
            tall = one if self.table.isColumnHidden(ASK) else self.rows[r]["ask"].tall(width, one)
            if self.table.rowHeight(self.at[r]) != tall:
                self.table.setRowHeight(self.at[r], tall)

    @staticmethod
    def words(folder):
        return folder.replace("/", " / ")

    # ------------------------------------------------------------ folders and checks (4.376.0)
    def _kept_place(self, e, first):
        """The folder a file keeps: the one it was picked with, inside the folder the add starts in. "keep" is Start an
        Effort's answer. None: it has none, or a program's file (those go to Program Documents)."""
        if e.get("keep") is not None:
            return e["keep"]
        rel = (e.get("folder") or "").strip("/")
        if self.program or not rel or DI.in_effort(self.lib, e["path"]):
            return None
        return "/".join(x for x in (first, rel) if x)

    def _lines(self):
        """Each file's line, with a line for a folder above its first file."""
        at, heads = [], {}
        now = None if any((e.get("folder") or "").strip("/") for e in self.plan) else ""      # no folder at all: no lines
        for r, e in enumerate(self.plan):
            f = (e.get("folder") or "").strip("/")
            if f != now:
                heads[len(at) + len(heads)] = []
                now = f
            if heads:
                heads[max(heads)].append(r)
            at.append(r + len(heads))
        return at, heads

    def _show_heads(self):
        for line, rows in self.heads.items():
            f = (self.plan[rows[0]].get("folder") or "").strip("/")
            it = QTableWidgetItem(self.words(f) if f else "Files Added on Their Own")
            it.setFlags((it.flags() & ~Qt.ItemIsEditable) | Qt.ItemIsUserCheckable); it.setCheckState(Qt.Unchecked)
            font = it.font(); font.setBold(True); it.setFont(font)
            it.setToolTip("Check the files in this folder")
            self.table.setItem(line, FILE, it)
            self.table.setSpan(line, FILE, 1, self.table.columnCount())

    @contextlib.contextmanager
    def at_once(self):
        """Several rows changed together: the lines over and under the list are worked out once, at the end."""
        self.held += 1
        try:
            yield
        finally:
            self.held -= 1
            if not self.held:
                self.fit(); self.show_top()

    def left(self):
        """The files still in the list."""
        return [r for r, w in enumerate(self.rows) if not w["out"]]

    def checked(self):
        return [r for r in self.left() if self.table.item(self.at[r], FILE).checkState() == Qt.Checked]

    def check_rows(self, rows, on=True):
        was = self.table.blockSignals(True)
        for r in rows:
            it = self.table.item(self.at[r], FILE)
            if it.flags() & Qt.ItemIsUserCheckable:
                it.setCheckState(Qt.Checked if on else Qt.Unchecked)
        self.table.blockSignals(was)
        if not self.held:
            self.show_checks()

    def _checked(self, it):
        if it.column() != FILE:
            return
        if it.row() in self.heads:
            self.check_rows([r for r in self.heads[it.row()] if not self.rows[r]["out"]], it.checkState() == Qt.Checked)
        else:
            self.show_checks()

    def show_checks(self):
        """The folders' boxes, the box above the list and its words follow the files' boxes."""
        on, left = set(self.checked()), self.left()

        def state(rows):
            n = sum(1 for r in rows if r in on)
            return Qt.Unchecked if not n else Qt.Checked if n == len(rows) else Qt.PartiallyChecked
        self.table.blockSignals(True)
        for line, rows in self.heads.items():
            rows = [r for r in rows if not self.rows[r]["out"]]
            self.table.item(line, FILE).setCheckState(state(rows))
            self.table.setRowHidden(line, not rows)
        self.table.blockSignals(False)
        self.check_all.setCheckState(state(left))
        self.all_lbl.setText("Set All Files To" if not on else f"Set {len(on)} Checked File" + ("" if len(on) == 1 else "s") + " To")
        self.changed.emit()

    def bring(self, files=False, got=None):
        """Add Files... and Add a Folder...: read with the ones here, and the window opens again with the answers kept."""
        import startplace as SP
        from . import docfolderpick as DFP
        paths = got if got is not None else DFP.ask_files(self) if files else DFP.ask(self)
        found = SP.gather(paths)
        had = {os.path.normcase(e["path"]) for e in self.plan}
        found["files"] = [f for f in found["files"] if os.path.normcase(f[0]) not in had]
        if not found["files"]:
            if paths:
                self.problem.setText("There is nothing new to add there."); self.problem.show()
            return False
        self.more = found
        self.done(QDialog.Rejected)
        return True

    def answers(self):
        """{file: what its row says}, for the same files in a table made again."""
        out, on = {}, set(self.checked())
        for r, w in enumerate(self.rows):
            out[self.plan[r]["path"]] = {
                "out": w["out"], "on": r in on, "what": w["what"].currentData(), "typ": w["typ"].value(), "typ_by": w["typ"].by_hand,
                "fol": w["fol"].value(), "fol_by": w["fol_by"] or w["fol"].by_hand and self.kept[r] is None, "stage": w["stage"].value() if "stage" in w else None,
                "num": w["num"].value() if "num" in w else None, "ret": w["ret"].value() if "ret" in w else None, "deliv": w["deliv"].currentData() if "deliv" in w else None,
                "vol": w["vol"].currentData() if "vol" in w else None}
        return out

    def restore(self, answers, folders=True):
        """Put rows back as answers() had them. folders False: only the types and details (the folders are others now)."""
        with self.at_once():
            for r, e in enumerate(self.plan):
                a, w = (answers or {}).get(e["path"]), self.rows[r]
                if not a:
                    continue
                for i in range(w["what"].count()):
                    if a["what"] and tuple(w["what"].itemData(i)) == tuple(a["what"]):
                        w["what"].setCurrentIndex(i)
                if self.kind(r) == "new" and (a["typ_by"] or a["typ"]):
                    w["typ"].set_to(a["typ"]); w["typ"].by_hand = a["typ_by"]
                if folders and a["fol_by"] and w["here"] is None and w["fol"].set_to(a["fol"]):
                    w["fol"].by_hand = w["fol_by"] = True
                if a.get("ret"):
                    w["ret"].set_to(a["ret"])
                self.show_row(r)
                if a["stage"] is not None:
                    w["stage"].set_to(a["stage"]); self._show_num(r, a["num"])
                for k in ("deliv", "vol"):
                    if a[k] is not None and w[k].findData(a[k]) < 0 and k == "vol":
                        w[k].insertItem(w[k].count() - 1, a[k], a[k])
                    if a[k] is not None and w[k].findData(a[k]) >= 0:
                        w[k].setCurrentIndex(w[k].findData(a[k]))
                if a["out"]:
                    self.take_out(r)
                elif a["on"]:
                    self.check_rows([r])
        self.show_all()
