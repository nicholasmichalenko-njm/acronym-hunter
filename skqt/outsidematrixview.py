"""Matrix > Bring In a Matrix... (4.366.0, open item 293): a compliance matrix made outside the app, in one window. Top to
bottom: their columns and what each was read as; their sections and status words that we do not have, each asked once;
what will happen, in groups; and one button with the number of rows ticked. The line on Matrix opens the same groups
when a customer document is shredded after their matrix started ours. outsidematrix, outsideplan and outsidelater hold
the rules."""
import os

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, QTimer
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFrame, QHBoxLayout,
                               QHeaderView, QMessageBox, QPushButton, QTableView, QTableWidget, QTableWidgetItem, QVBoxLayout)

import assignlinks as AL
import diag
import outsidelater as OL
import outsidematrix as OM
import outsideplan as OP
from counted import s as _pl
from . import design as D

TITLE = "Bring In a Matrix"
OVER = 2                                                # the window closed to lay the matrix over the solicitation
HEADS = {"match": ("", "Row", "Theirs", "The RFP's Words", "What Happens"), "differ": ("", "Row", "Theirs", "The RFP's Words", "What Happens"),
         "clash": ("Take Theirs", "Row", "Requirement", "Ours", "Theirs"), "new": ("", "Row", "Theirs", "Their Reference", "Why"),
         "twice": ("Take the Later", "Rows", "Requirement", "The First Copy", "The Later Copy")}


class Lines(QAbstractTableModel):
    """The group shown. Each line: {"cells": four texts, "on", "can", "set": what a tick does}. Only what is on the
    screen is drawn, so 25,000 rows open at once."""

    def __init__(self, parent, changed):
        super().__init__(parent)
        self.lines, self.heads, self.changed = [], HEADS["match"], changed

    def fill(self, group, lines, heads=None):
        self.beginResetModel()
        self.lines, self.heads = lines, heads or HEADS[group]
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.lines)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else 5

    def headerData(self, k, way, role=Qt.DisplayRole):
        return self.heads[k] if way == Qt.Horizontal and role == Qt.DisplayRole else None

    def data(self, i, role=Qt.DisplayRole):
        x = self.lines[i.row()]
        if i.column() == 0:
            if role == Qt.CheckStateRole and x["can"]:
                return Qt.Checked if x["on"] else Qt.Unchecked
            if role == Qt.AccessibleTextRole:
                return f"Row {x['cells'][0]}, {'ticked' if x['on'] else 'not ticked'}" if x["can"] else f"Row {x['cells'][0]}, nothing to tick"
        elif role in (Qt.DisplayRole, Qt.ToolTipRole):
            return x["cells"][i.column() - 1]
        elif role == Qt.TextAlignmentRole:
            return int(Qt.AlignLeft | Qt.AlignTop)
        return None

    def flags(self, i):
        f = Qt.ItemIsEnabled | Qt.ItemIsSelectable
        return f | Qt.ItemIsUserCheckable if i.column() == 0 and self.lines[i.row()]["can"] else f

    def setData(self, i, value, role=Qt.EditRole):
        if role != Qt.CheckStateRole or not self.lines[i.row()]["can"]:
            return False
        self.tick([i.row()], Qt.CheckState(value) == Qt.Checked)
        return True

    def tick(self, rows, on):
        for r in rows:
            x = self.lines[r]
            if x["can"] and x["on"] != on:
                x["on"] = on
                x["set"](on)
        if self.lines:
            self.dataChanged.emit(self.index(0, 0), self.index(len(self.lines) - 1, 0))
        self.changed()


class Grid(QTableView):
    """Space ticks or clears every row selected."""

    def keyPressEvent(self, e):
        rows = [i.row() for i in self.selectionModel().selectedRows()]
        if e.key() == Qt.Key_Space and rows:
            lines = self.model().lines
            can = [r for r in rows if lines[r]["can"]]
            self.model().tick(can, not all(lines[r]["on"] for r in can))
            return
        super().keyPressEvent(e)


class OutsideMatrix(QDialog):
    """book: outsidematrix.read's; None for the rows already here (a document shredded after they came in)."""

    def __init__(self, page, M, book=None):
        super().__init__(page)
        self.page, self.host, self.M, self.book = page, page.host, M, book
        self.group, self.roles, self.skipped = "", {}, 0
        self.setWindowTitle(f"{TITLE}: {book['file']}" if book else "Rows From Their Matrix")
        room = self.screen().availableGeometry()
        self.resize(min(1200, room.width() - 40), min(820, room.height() - 60))
        v = QVBoxLayout(self)
        if book:
            self._columns(v)
            self._asked(v)
        self._groups(v)
        self.note = D.label("", "muted"); v.addWidget(self.note)
        bb = QDialogButtonBox()
        self.b_ok = bb.addButton("", QDialogButtonBox.AcceptRole)
        self.b_ok.setProperty("kind", "primary")
        bb.addButton(QDialogButtonBox.Cancel)
        if book:                                         # 4.370.0 (item 302): only looked at, nothing brought in
            self.b_over = bb.addButton("Only Lay It Over the Solicitation", QDialogButtonBox.ActionRole)
            self.b_over.setToolTip("Which of the customer's requirements it has. Nothing is brought in and nothing changes")
            self.b_over.clicked.connect(lambda _c=False: self.done(OVER))
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        v.addWidget(bb)
        self.later = QTimer(self, singleShot=True, interval=120, timeout=self.count)
        if book:
            self.use_sheet(book["best"])
        else:
            self.plan = OL.Later(M)
            self.shown()

    # ------------------------------------------------------------ 1. their columns
    def _columns(self, v):
        h = QHBoxLayout(); v.addLayout(h)
        h.addWidget(D.SectionTitle("Columns")); h.addStretch(1)
        self.sheet_box = QComboBox(); self.sheet_box.setAccessibleName("Sheet")
        self.sheet_box.addItems([s["name"] for s in self.book["sheets"]])
        self.sheet_box.setCurrentIndex(self.book["best"])
        self.sheet_box.currentIndexChanged.connect(self.use_sheet)
        self.sheet_box.setToolTip("The sheets that read like a matrix")
        self.sheet_box.setVisible(len(self.book["sheets"]) > 1)
        h.addWidget(self.sheet_box)
        self.cols = QTableWidget(2, 0)
        self.cols.setVerticalHeaderLabels(["Read as", "First row"])
        self.cols.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.cols.setSelectionMode(QAbstractItemView.NoSelection)
        self.cols.setAccessibleName("Their columns and what each was read as")
        self.cols.setFixedHeight(130)
        v.addWidget(self.cols)

    def use_sheet(self, k):
        self.sheet = self.book["sheets"][k]
        self.roles = OM.roles_for(self.sheet, self.host.config_dir)
        self.boxes = {}
        t = self.cols
        t.clearContents(); t.setColumnCount(len(self.sheet["heads"]))
        t.setHorizontalHeaderLabels(list(self.sheet["heads"].values()))
        for x, (c, h) in enumerate(self.sheet["heads"].items()):
            cb = QComboBox(); cb.setAccessibleName(f"What {h} is")
            for role, name in OM.ROLES:
                cb.addItem(name, role)
            cb.setCurrentIndex(cb.findData(self.roles.get(c, "")))
            cb.activated.connect(lambda _i, c=c: self.set_role(c, self.boxes[c].currentData()))
            self.boxes[c] = cb
            t.setCellWidget(0, x, cb)
            first = next((r[c] for _n, r in self.sheet["rows"] if r.get(c)), "")
            it = QTableWidgetItem(" ".join(first.split())[:200]); it.setToolTip(first)
            t.setItem(1, x, it)
            t.setColumnWidth(x, max(150, min(260, t.fontMetrics().horizontalAdvance(h) + 30)))
        t.setRowHeight(0, 38)
        self.read()

    def set_role(self, col, role):
        """A heading is something else: another column that was it is not used any more."""
        self.roles = OM.set_role(self.roles, col, role)
        for c, cb in self.boxes.items():
            cb.setCurrentIndex(cb.findData(self.roles[c]))
        self.read()

    def read(self):
        """The rows under these columns, matched. What was picked for a section or a status word is kept."""
        was = getattr(self, "plan", None)
        rows, self.skipped = OM.rows(self.sheet, self.roles)
        self.plan = OP.Plan(self.M, rows, self.book["file"])
        if was is not None:
            old = {("s", a["key"]): a["pick"] for a in was.sections} | {("w", a["word"]): a["pick"] for a in was.statuses}
            for a in self.plan.sections:
                a["pick"] = old.get(("s", a["key"]), a["pick"])
            for a in self.plan.statuses:
                a["pick"] = old.get(("w", a["word"]), a["pick"])
        self.fill_asked()
        self.shown()

    # ------------------------------------------------------------ 2. what we do not have, asked once
    def _asked(self, v):
        self.ask_title = D.SectionTitle("Not in ours yet"); v.addWidget(self.ask_title)
        self.ask = QTableWidget(0, 3)
        self.ask.setHorizontalHeaderLabels(["Theirs", "Rows", "Goes To"])
        self.ask.verticalHeader().setVisible(False)
        self.ask.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.ask.setSelectionMode(QAbstractItemView.NoSelection)
        self.ask.setAccessibleName("Their sections and status words that we do not have")
        self.ask.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.ask.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        v.addWidget(self.ask)

    def fill_asked(self):
        secs = QStandardItemModel(self)                  # one list of sections for every chooser: an outline can be long
        labs = [r[0] for r in OP._Outline(self.M).rows]
        for text, data in [("Leave Unassigned", ""), ("Add Theirs", OP.ADD)] + [(x, x) for x in labs]:
            it = QStandardItem(text); it.setData(data, Qt.UserRole); secs.appendRow(it)
        todo = [("Section " + a["shown"], a, secs) for a in self.plan.sections] + [(f"Status {a['word']}", a, None) for a in self.plan.statuses]
        t = self.ask
        t.setRowCount(0); t.setRowCount(len(todo))
        self.picks = []
        for r, (name, a, model) in enumerate(todo):
            t.setItem(r, 0, QTableWidgetItem(name))
            t.setItem(r, 1, QTableWidgetItem(str(a["n"])))
            cb = QComboBox(); cb.setAccessibleName(f"Where {name} goes")
            if model is not None:
                cb.setModel(model)
            else:
                for mark, words in AL.MARKS:
                    cb.addItem("Not Started" if not mark else words, mark)
            cb.setCurrentIndex(max(0, cb.findData(a["pick"])))
            cb.currentIndexChanged.connect(lambda _i, a=a, cb=cb: (a.update(pick=cb.currentData()), self.later.start()))
            t.setCellWidget(r, 2, cb)
            t.setRowHeight(r, 38)
            self.picks.append((a, cb))
        for w in (t, self.ask_title):
            w.setVisible(bool(todo))
        t.setFixedHeight(min(len(todo), 4) * 38 + t.horizontalHeader().sizeHint().height() + 6)

    # ------------------------------------------------------------ 3. what will happen
    def _groups(self, v):
        v.addWidget(D.SectionTitle("What will happen"))
        h = QHBoxLayout(); h.setSpacing(D.SPACE["xs"]); v.addLayout(h)
        self.tabs = {}
        for g, name in OP.GROUPS:
            b = D.button(name, None, None); b.setCheckable(True); b.setProperty("sk_switch", True)
            b.clicked.connect(lambda _c=False, g=g: self.show_group(g))
            h.addWidget(b); self.tabs[g] = b
        h.addStretch(1)
        self.b_keep = D.button("Keep These Rows", None, lambda: self.settle(True), "The rows selected stay as ours. The mark From their matrix goes")
        self.b_out = D.button("Take Them Out", None, lambda: self.settle(False), "The rows selected leave the matrix")
        self.b_all = D.button("Tick All", None, self.tick_all, "Tick or clear every row of this group")
        for b in (self.b_keep, self.b_out, self.b_all):
            h.addWidget(b)
        self.lines = Lines(self, lambda: self.later.start())
        self.grid = Grid(); self.grid.setModel(self.lines)
        self.grid.setAccessibleName("What will happen to each row. Space ticks the rows selected")
        self.grid.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.grid.setWordWrap(True); self.grid.setAlternatingRowColors(True)
        self.grid.verticalHeader().setVisible(False)
        self.grid.verticalHeader().setSectionResizeMode(QHeaderView.Fixed)
        self.grid.verticalHeader().setDefaultSectionSize(self.grid.fontMetrics().lineSpacing() * 3 + 4)
        head = self.grid.horizontalHeader()
        for c in (2, 3, 4):
            head.setSectionResizeMode(c, QHeaderView.Stretch)
        self.grid.setColumnWidth(0, 110); self.grid.setColumnWidth(1, 70)
        v.addWidget(self.grid, 1)

    def shown(self):
        """The groups of the plan as it is, the first with something in it on top."""
        self.n = self.counts()
        first = next((g for g, _n in OP.GROUPS if self.n[g]), "new" if self.plan.starting else "match")
        self.show_group(self.group if self.group and self.n.get(self.group) else first)
        self.count()

    def counts(self):
        got = {g: len(rows) for g, rows in self.plan.groups().items()}
        got["clash"], got["twice"] = len(self.plan.clashes()), len(self.plan.twice())
        return got

    def show_group(self, g):
        self.group = g
        heads = None
        if self.book is None and g == "clash":
            heads = ("Take the Piece's", "Row", "Requirement", "On Their Row", "On the Piece")
        if self.plan.starting and g == "new":
            heads = HEADS["new"][:4] + ("What Comes In",)
        self.lines.fill(g, getattr(self, "_" + g)(), heads)
        self.mark()

    def mark(self):
        P, n = self.plan, self.n
        for g, name in OP.GROUPS:
            b = self.tabs[g]
            name = name if g != "new" else "Their Rows" if P.starting else "Not in the Documents Shredded" if self.book is None else name
            b.setText(f"{name} ({n[g]:,})")
            b.setChecked(g == self.group)
            b.setVisible(bool(n[g]) or g == self.group or (g in ("match", "differ", "new") and not P.starting))
        for b in (self.b_keep, self.b_out):
            b.setVisible(self.book is None and self.group == "new" and bool(n["new"]))
        self.b_all.setVisible(any(x["can"] for x in self.lines.lines))

    def count(self):
        """After a tick or a pick: the button's number, and the clashes of the rows now ticked."""
        self.n = self.counts()
        if self.group == "clash":
            self.lines.fill("clash", self._clash(), self.lines.heads)
        self.mark()
        k = self.plan.count()
        has = self.book is None or "requirement" in self.roles.values()
        self.b_ok.setText(f"{'Bring In' if self.book else 'Match'} {k:,} Row{_pl(k)}")
        self.b_ok.setEnabled(bool(k) and has)
        if self.book:
            self.b_over.setEnabled(has and bool(self.plan.rows))
        self.note.setText("Say which column holds the requirement's words." if not has else
                          f"{self.skipped:,} row{_pl(self.skipped)} with no wording {_pl(self.skipped, 'are', 'is')} not used." if self.skipped else "")
        return k

    def _piece(self, r):
        it = self.plan.by.get(r["id"]) or {}
        return "  ".join(x for x in (AL.ref_of(it), " ".join(it.get("text", "").split())) if x)

    def _brings(self, r):
        """What the row brings, in words."""
        if self.book is None:
            return r["why"] or "Takes the customer's words, page and place"
        got = [f"{OP.WORDS.get(f, f[4:])}: {t}" for f, (_v, t) in self.plan._theirs(r).items()]
        return "\n".join(x for x in (r["why"], "; ".join(got)) if x)

    def _line(self, r, cells):
        return {"cells": cells, "on": r["on"], "can": not r["lock"] and (self.book is not None or bool(r["id"])), "set": lambda on: r.update(on=on)}

    def _match(self):
        return [self._line(r, (str(r["n"]), r["text"], self._piece(r), self._brings(r))) for r in self.plan.groups()["match"]]

    def _differ(self):
        return [self._line(r, (str(r["n"]), r["text"], self._piece(r), self._brings(r))) for r in self.plan.groups()["differ"]]

    def _new(self):
        return [self._line(r, (str(r["n"]), r["text"], r.get("ref", ""), self._brings(r) if self.book else r["why"])) for r in self.plan.groups()["new"]]

    def _clash(self):
        return [{"cells": (str(c["n"]), c["row"]["text"], f"{c['name']}: {c['ours']}", f"{c['name']}: {c['theirs']}"), "on": c["take"], "can": True,
                 "set": lambda on, c=c: self.plan.take(c, on)} for c in self.plan.clashes()]

    def _twice(self):
        def say(f, v):
            return "; ".join(", ".join(x for x in p if x) for p in v) if f == "section" else v
        out = []
        for t in self.plan.twice():
            ns, text = ", ".join(str(n) for n in t["n"]), t["row"]["text"]
            if not t["fields"]:
                out.append({"cells": (ns, text, "Nothing to pick", "Comes in once"), "on": False, "can": False, "set": None})
            for x in t["fields"]:
                name = OP.WORDS.get(x["field"], x["field"][4:])
                for k, v in enumerate(x["values"][1:], 1):
                    out.append({"cells": (ns, text, f"{name}: {say(x['field'], x['values'][0])}", f"{name}: {say(x['field'], v)}"),
                                "on": x["pick"] == k, "can": True, "set": lambda on, x=x, k=k: self._pick(x, k, on)})
        return out

    def _pick(self, x, k, on):
        x["pick"] = k if on else 0
        if len(x["values"]) > 2:                         # three copies: only one can be taken
            QTimer.singleShot(0, lambda: self.show_group("twice"))

    def tick_all(self):
        can = [k for k, x in enumerate(self.lines.lines) if x["can"]]
        self.lines.tick(can, not all(self.lines.lines[k]["on"] for k in can))

    # ------------------------------------------------------------ 4. done
    def settle(self, keep, ids=None):
        """Rows not in the documents shredded: kept as ours, or taken out. One Undo step."""
        if ids is None:
            ids = [self.lines.lines[i.row()]["cells"][0] for i in self.grid.selectionModel().selectedRows()]
        if not ids:
            self.note.setText("Select the rows first.")
            return 0
        R = self.host.review
        R.snap("keep rows from their matrix" if keep else "take out rows from their matrix")
        n = OP.keep(self.M, ids) if keep else OP.take_out(self.M, ids)
        R.changed()
        done(self.page)
        self.plan = OL.Later(self.M)
        self.shown()
        self.note.setText(f"{n} row{_pl(n)} {'kept' if keep else 'taken out'}. Ctrl+Z on Matrix puts {_pl(n, 'them', 'it')} back.")
        return n

    def apply(self):
        P, host = self.plan, self.host
        if self.book is None:
            n = P.apply(host.review, used=named(host, P.by))
            done(self.page)
            host.toast(f"{n['rows']} row{_pl(n['rows'])} now {_pl(n['rows'], 'have', 'has')} the customer's words, page and place")
            diag.activity("outside_matrix_matched", n=n["rows"])
            return n
        OM.remember(host.config_dir, self.sheet, self.roles)
        if host.review is None:
            P.M = self.M = start(host)
        n = P.apply(host.review, self.book["path"], host.effort_path or "")
        done(self.page)
        extra = [f"{n['sections']} section{_pl(n['sections'])} added"] if n["sections"] else []
        host.toast(f"{n['rows']} row{_pl(n['rows'])} brought in from {self.book['file']}" + "".join(f", {x}" for x in extra)
                   + ("" if n["kept"] or not host.effort_path else ". Their file could not be copied into the effort"))
        if n["kept"]:                                    # 4.370.0: what of the solicitation it has, one press away
            host.toaster.show_text(host.toaster.said, link="Lay It Over the Solicitation", on_link=lambda: over(self.page, self.book, self.sheet, self.roles))
        diag.activity("outside_matrix_brought_in", n=n["rows"], added=n["added"])
        return n


# ------------------------------------------------------------------ around the window
def done(page):
    host = page.host
    host.changed()
    try:
        host.assign_page.fill_tree()
    except Exception:  # noqa: BLE001  the page is made again when it is opened
        diag.swallowed()
    page.refresh()


def start(host):
    """A new matrix for an effort that has none, as Setup starts one. Returns it."""
    import setupmake as SM
    path = host.out_path("compliance_matrix")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    stem, ext = os.path.splitext(path)
    k = 2
    while os.path.exists(path):
        path = f"{stem} ({k}){ext}"; k += 1
    host.set_matrix(SM.start(path, host.effort_name or "Effort", ""), new=True)
    return host.review.M


def named(host, ids):
    """The ids of pieces that a capture, a question or a contact names: those pieces keep their ids."""
    if host.ws is None:
        return set()
    import effortrec as RR
    out, todo = set(), [RR.Record(host.ws.root).data]
    while todo:
        x = todo.pop()
        if isinstance(x, dict):
            todo += list(x.values()) + list(x)
        elif isinstance(x, (list, tuple)):
            todo += list(x)
        elif isinstance(x, str) and x in ids:
            out.add(x)
    return out


def _say(page, text):
    page.host.status(text)
    QMessageBox.information(page, TITLE, text)


def bring_in(page, path=None, accept=None):
    """Bring In a Matrix...: the file, the window, the rows. accept (tests): True or False in place of the window."""
    host = page.host
    if host.ws is None or not host.effort_path:
        host.status("Pick an effort first.")
        return None
    if path is None:
        path, _ = QFileDialog.getOpenFileName(page, "A matrix made outside Stationkeeper", "", "Excel (*.xlsx *.xlsm)")
        if not path:
            return None
    R = host.review
    if R is not None and os.path.normcase(os.path.abspath(path)) == os.path.normcase(os.path.abspath(R.M.path)):
        _say(page, "That is this effort's own matrix workbook. What you save in it comes in by itself.")
        return None
    if R is not None and OM.exported_from(path) in (host.effort_name, R.M.name, page._effort_name()):
        return page.bring_back(path)                     # exported from here: Bring the edited matrix back
    from . import offthread
    try:
        book = offthread.run(host, "Reading their matrix", os.path.basename(path), lambda: OM.read(path))
    except ValueError as e:
        _say(page, str(e))
        return None
    return _open(page, book, accept)


def _open(page, book, accept=None):
    import compliance as C
    R = page.host.review
    dlg = page.outside_dialog = OutsideMatrix(page, R.M if R is not None else C.Matrix("", ""), book)
    got = dlg.exec() if accept is None else accept
    if got == OVER and accept is not True:
        return over(page, book, dlg.sheet, dlg.roles)
    return dlg.apply() if got else None


def over(page, book, sheet, roles):
    """4.370.0 (item 302): the matrix laid over the solicitation, on Matrix > Coverage."""
    page.host.go("matrix")
    return page.lay_book(book, sheet, roles)


def outside_file(page, path, accept=None):
    """A workbook Bring the edited matrix back... could not read as ours: a matrix made outside opens here. Returns False
    when it is not one (an outline goes to Setup)."""
    from . import offthread
    try:
        book = offthread.run(page.host, "Reading their matrix", os.path.basename(path), lambda: OM.read(path))
    except ValueError:
        return False
    if not OM.like_matrix(book["sheets"][book["best"]]):
        return False
    _open(page, book, accept)
    return True


def look(page, accept=None):
    """The line's Look at Them: the same groups, for the rows already here."""
    if page.host.review is None or not OP.theirs(page.host.review.M):
        return None
    dlg = page.outside_dialog = OutsideMatrix(page, page.host.review.M)
    if accept is None:
        return dlg.apply() if dlg.exec() == QDialog.Accepted else None
    return dlg.apply() if accept else None


class TheirsLine(QFrame):
    """On Matrix: how many rows from their matrix are in the documents shredded since. Hidden when there is nothing to say."""

    def __init__(self, page):
        super().__init__()
        self.page, self._was = page, None
        t = D.tokens()
        self.setStyleSheet(f"QPushButton#bookLink{{border:none;background:transparent;color:{t['accent']};text-align:left;padding:2px 0}}")
        h = QHBoxLayout(self); h.setContentsMargins(0, 0, 0, 0)
        self.b = QPushButton(""); self.b.setObjectName("bookLink")
        self.b.setToolTip("Opens those rows beside the customer's words. A row that is found takes the customer's words, page and place, and keeps its "
                          "section, owner, status and notes")
        self.b.clicked.connect(lambda _c=False: look(self.page))
        h.addWidget(self.b); h.addStretch(1)
        self.setVisible(False)

    def fill(self):
        R = self.page.host.review
        M = R.M if R is not None else None
        got = None
        if M is not None and OP.theirs(M):
            now = (id(M), len(M.items), tuple(OP.theirs(M)), hash(tuple((it.get("key"), it.get("decision")) for it in M.items)))
            if self._was is None or self._was[0] != now:     # matched again only when the pieces changed
                self._was = (now, OL.found(M))
            got = self._was[1]
        if got:
            n, k = got["rows"], got["found"]
            self.b.setText(f"{k:,} of {n:,} row{_pl(n)} from their matrix {_pl(k, 'are', 'is')} in the documents shredded. Look at Them" if k else
                           f"{n:,} row{_pl(n)} from their matrix {_pl(n, 'are', 'is')} not in the documents shredded. Look at Them")
        self.setVisible(bool(got))
        return got
