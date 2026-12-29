"""Matrix > Coverage, laid over the solicitation (4.370.0, open item 302; claude/stationkeeper-matrix-direction.md, "The
matrix laid over the solicitation"). On the Solicitation: the customer's own pages, each requirement marked Found, Look At
or Not Found, with the rows that cover the one picked beside it. Matrix Rows: their rows, the ones that match nothing
first, and every place each came from. New Version (skqt/overnewview): their matrix with the missing ones added.
Looking changes nothing; a person's answers are kept with the effort (overanswers). matrixover holds the rules."""
import html
import os

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, Signal
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFrame, QHBoxLayout, QHeaderView,
                               QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QScrollArea, QSplitter, QStackedWidget,
                               QTableView, QVBoxLayout, QWidget)

import diag
import matrixover as MO
import outsidematrix as OM
import overanswers as OA
import overrows as OR
from counted import s as _pl
from . import design as D, offthread, outsidematrixview as OV
from .overdoc import NAME, TONE, PageSheet, TextSheet, boxes_of, pdf_of

OWN, PICK, COLS = "own", "pick", "cols"


def marked(text, spans, tone="warn"):
    """The text as HTML, the words that differ in bold with a line under them."""
    t = D.tokens()
    out, at = [], 0
    for a, b in spans:
        if a < at:
            continue
        out.append(html.escape(text[at:a]) + f"<span style='color:{t[tone]};font-weight:700;text-decoration:underline'>{html.escape(text[a:b])}</span>")
        at = b
    return "".join(out) + html.escape(text[at:])


class Columns(QDialog):
    """What each column of the matrix picked is, as Bring In a Matrix asks it. Only the wording is needed."""
    _columns, use_sheet, set_role = OV.OutsideMatrix._columns, OV.OutsideMatrix.use_sheet, OV.OutsideMatrix.set_role

    def __init__(self, parent, host, book, sheet=None, roles=None):
        super().__init__(parent)
        self.host, self.book = host, book
        self.setWindowTitle(f"Lay a Matrix Over the Solicitation: {book['file']}")
        self.resize(min(1000, self.screen().availableGeometry().width() - 40), 300)
        v = QVBoxLayout(self)
        self._columns(v)
        self.note = D.label("", "muted"); v.addWidget(self.note); v.addStretch(1)
        bb = QDialogButtonBox()
        self.b_ok = bb.addButton("Lay It Over the Solicitation", QDialogButtonBox.AcceptRole); self.b_ok.setProperty("kind", "primary")
        bb.addButton(QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        v.addWidget(bb)
        k = book["sheets"].index(sheet) if sheet in book["sheets"] else book["best"]
        if self.sheet_box.currentIndex() != k:
            self.sheet_box.setCurrentIndex(k)
        else:
            self.use_sheet(k)

    def read(self):
        self.rows, skipped = OM.rows(self.sheet, self.roles)
        n, has = len(self.rows), "requirement" in self.roles.values()
        self.b_ok.setEnabled(has and bool(n))
        self.note.setText("Say which column holds the requirement's words." if not has else f"{n:,} row{_pl(n)}." +
                          (f" {skipped:,} with no wording {_pl(skipped, 'are', 'is')} not used." if skipped else ""))


class RowLines(QAbstractTableModel):
    """The matrix's rows. Only what is on the screen is drawn."""
    HEADS = ("Row", "Requirement in the Matrix", "Came From", "Owner")

    def __init__(self, parent):
        super().__init__(parent)
        self.lines = []

    def fill(self, lines):
        self.beginResetModel(); self.lines = lines; self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.lines)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else 4

    def headerData(self, k, way, role=Qt.DisplayRole):
        return self.HEADS[k] if way == Qt.Horizontal and role == Qt.DisplayRole else None

    def data(self, i, role=Qt.DisplayRole):
        x = self.lines[i.row()]
        if role in (Qt.DisplayRole, Qt.ToolTipRole):
            return x["cells"][i.column()]
        if role == Qt.TextAlignmentRole:
            return int(Qt.AlignLeft | Qt.AlignTop)
        if role == Qt.ForegroundRole and i.column() == 2 and x["loose"]:
            return D.color("crit")
        return None


class OverPage(QWidget):
    """The three views. The page around it (skqt/prove) holds the switch; opened tells it that something was laid."""
    opened = Signal()

    def __init__(self, host):
        super().__init__()
        self.host = host
        self.over, self.sol, self.answers = None, None, None
        self.src = {"kind": OWN}
        self.view = "doc"
        self.sel, self.sel_row, self.only, self.linking = "", None, "", False
        self.file, self._was, self._boxes, self._copying = "", None, {}, {}
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["s"])
        top = QHBoxLayout(); top.setSpacing(D.SPACE["s"]); v.addLayout(top)
        self.matrices = QComboBox(); self.matrices.setAccessibleName("The matrix laid over the solicitation")
        self.matrices.setToolTip("The matrix laid over the solicitation")
        self.docs = QComboBox(); self.docs.setAccessibleName("The document shown")
        self.docs.setToolTip("The document shown. Every document is checked together")
        for cb in (self.matrices, self.docs):
            cb.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon); cb.setMinimumContentsLength(14)
            top.addWidget(cb, 1)
        self.matrices.activated.connect(lambda _i: self.pick_matrix(self.matrices.currentData()))
        self.docs.activated.connect(lambda _i: self.open_file(self.docs.currentData()))
        self.none = D.EmptyState("Nothing to lay Over yet", "Pick the matrix to check against the solicitation.", "Pick a Matrix...",
                                 lambda: self.pick_matrix(PICK))
        v.addWidget(self.none, 1)
        self.stack = QStackedWidget(); v.addWidget(self.stack, 1)
        self._doc(); self._rows()
        from .overnewview import NewView
        self.new = NewView(self); self.stack.addWidget(self.new)
        self.show_view("doc")

    # ------------------------------------------------------------ the views
    def _doc(self):
        w = QWidget(); v = QVBoxLayout(w); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["s"])
        h = QHBoxLayout(); h.setSpacing(D.SPACE["s"]); v.addLayout(h)
        self.chips = {}
        for s in ("ok", "look", "no"):
            b = D.button("", None, None, f"Show only the ones that are {NAME[s]}"); b.setCheckable(True); b.setObjectName("overCount")
            D.themed(b, lambda t, s=s: f"QPushButton#overCount{{border:1px solid {t['border_strong']};border-bottom:3px {({'ok': 'solid', 'look': 'dashed', 'no': 'double'})[s]} {t[TONE[s]]};"
                                       f"background:{t['surface']};color:{t['text']};padding:4px 10px}}QPushButton#overCount:checked{{background:{t[TONE[s] + '_soft']}}}"
                                       f"QPushButton#overCount:focus{{border:2px solid {t['accent']}}}")
            b.clicked.connect(lambda _c=False, s=s: self.show_only(s))
            h.addWidget(b); self.chips[s] = b
        self.note = D.label("", "muted"); h.addWidget(self.note, 1)
        self.b_next = D.button("Next to Look At", None, lambda: self.next(), "The next requirement that is not found or needs a look")
        h.addWidget(self.b_next)
        split = QSplitter(Qt.Horizontal); v.addWidget(split, 1)
        self.sheets = QStackedWidget(); split.addWidget(self.sheets)
        self.text, self.pages = TextSheet(), PageSheet()
        for x in (self.text, self.pages):
            self.sheets.addWidget(x); x.picked.connect(self.pick)
        self.side = QScrollArea(); self.side.setWidgetResizable(True); self.side.setMinimumWidth(270)
        self.side.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        split.addWidget(self.side); split.setStretchFactor(0, 1); split.setSizes([760, 340]); split.setChildrenCollapsible(False)
        self.stack.addWidget(w)

    def _rows(self):
        w = QWidget(); v = QVBoxLayout(w); v.setContentsMargins(0, 0, 0, 0)
        self.rows_note = D.label("", "muted"); v.addWidget(self.rows_note)
        self.lines = RowLines(self)
        self.grid = QTableView(); self.grid.setModel(self.lines)
        self.grid.setAccessibleName("The matrix's rows and where each came from. Enter shows the row's places")
        self.grid.setSelectionBehavior(QAbstractItemView.SelectRows); self.grid.setSelectionMode(QAbstractItemView.SingleSelection)
        self.grid.setWordWrap(True); self.grid.setAlternatingRowColors(True); self.grid.verticalHeader().setVisible(False)
        self.grid.verticalHeader().setSectionResizeMode(QHeaderView.Fixed)
        self.grid.verticalHeader().setDefaultSectionSize(self.grid.fontMetrics().lineSpacing() * 3 + 6)
        h = self.grid.horizontalHeader(); h.setSectionResizeMode(1, QHeaderView.Stretch)
        for c, n in ((0, 70), (2, 230), (3, 130)):
            self.grid.setColumnWidth(c, n)
        self.grid.clicked.connect(lambda i: self.pick_row(self.lines.lines[i.row()]["n"]))
        self.grid.activated.connect(lambda i: self.pick_row(self.lines.lines[i.row()]["n"]))
        v.addWidget(self.grid, 1)
        self.stack.addWidget(w)

    def show_view(self, view):
        self.view = view
        on = self.over is not None and bool(self.over.passages)
        self.none.setVisible(not on); self.stack.setVisible(on)
        self.docs.setVisible(view == "doc" and on); self.matrices.setVisible(on)
        self.stack.setCurrentIndex(("doc", "rows", "new").index(view))
        self.orange()
        if on:
            {"doc": self.draw, "rows": self.fill_rows, "new": self.new.fill}[view]()

    def orange(self):
        """4.372.0 (D96): with nothing left to look at, Next is plain, and the page around it is told as it changes."""
        from .onebutton import kind
        now = "primary" if self.main() is self.b_next else None
        if (self.b_next.property("kind") or None) != now:
            kind(self.b_next, now)
            self.opened.emit()

    def main(self):
        """The page's one orange button, in the view shown."""
        return None if self.over is None else (self.b_next if self.over.todo() else None) if self.view == "doc" else self.new.b_make if self.view == "new" else None

    # ------------------------------------------------------------ laying it over
    def _sig(self):
        """The effort, the customer documents read (4.371.0: a new version, one no longer in force) and the matrix's pieces."""
        R = self.host.review
        def stamp(p):
            try:
                s = os.stat(p)
                return p, s.st_size, int(s.st_mtime)
            except (OSError, TypeError):
                return p, 0, 0
        at = (getattr(self.host, "effort_path", ""), tuple(stamp(p) for _n, ps in OR.documents(getattr(self.host, "ws", None)) for p in ps))
        if R is None:
            return at
        import setupdoc as SD
        return at + (id(R.M), hash(tuple((it["id"], it.get("key"), it.get("decision")) for it in R.M.items)), tuple(SD.setup_of(R.M).get("superseded") or ()))

    def refresh(self):
        """Opened, or the effort changed: laid again when the pieces or the effort are not the same as before."""
        if self.over is not None and self._was == self._sig():
            self.show_view(self.view)
            return
        if self._was is not None and self._was[0] != getattr(self.host, "effort_path", ""):
            self.src, self.over, self._boxes = {"kind": OWN}, None, {}
        self.lay()

    def lay(self, src=None):
        """src: {"kind": "own"} or {"kind": "file", "path", "book", "sheet", "roles"}. Nothing is changed by it."""
        host, M = self.host, self.host.review.M if self.host.review is not None else None
        src = src or self.src
        self.answers = OA.Answers(host.ws)
        rows = OR.own(M) if src["kind"] == OWN and M is not None else OM.rows(src["sheet"], src["roles"])[0] if src["kind"] != OWN else []
        self.src, self._was = src, self._sig()
        # 4.371.0: a copy that failed is tried once more each time the matrix is laid; one still being made is left to finish
        self._copying = {p: w for p, w in self._copying.items() if w.isRunning()}
        self.sel, self.sel_row, self.only, self.linking = "", None, "", False
        if not rows:
            self.over = self.sol = None
            self.fill_choosers(); self.show_view(self.view)
            return None
        items = M                                      # read by the worker; the window is covered, so nothing changes it meanwhile

        def work():
            sol = OR.solicitation(host.ws, items)
            return sol, MO.Over(sol.passages, rows, self.answers)
        self.sol, self.over = offthread.run(host, "Laying the matrix over the solicitation", self.name(), work)
        diag.activity("matrix_over_laid", rows=len(rows), n=len(self.over.passages))
        self.fill_choosers()
        if self.file not in self.sol.files:
            self.file = self.sol.files[0] if self.sol.files else ""
        self._open = None
        self.show_view(self.view)
        self.opened.emit()
        return self.over.counts()

    def name(self):
        return "This Effort's Matrix" if self.src["kind"] == OWN else self.src["book"]["file"]

    def lay_file(self, book, sheet, roles):
        """A matrix made outside, its columns settled."""
        OM.remember(self.host.config_dir, sheet, roles)
        return self.lay({"kind": "file", "path": book["path"], "book": book, "sheet": sheet, "roles": roles})

    def fill_choosers(self):
        cb = self.matrices
        cb.blockSignals(True); cb.clear()
        if self.host.review is not None:
            cb.addItem("This Effort's Matrix", OWN)
        paths = [p for _n, p in OR.books(self.host.effort_path)]
        if self.src["kind"] != OWN and self.src["path"] not in paths:
            paths.insert(0, self.src["path"])
        for p in paths:
            cb.addItem(os.path.basename(p), p)
        cb.addItem("Pick a File...", PICK)
        if self.src["kind"] != OWN:
            cb.addItem("What Its Columns Are...", COLS)
        cb.setCurrentIndex(max(0, cb.findData(OWN if self.src["kind"] == OWN else self.src["path"])))
        cb.blockSignals(False)
        self.docs.blockSignals(True); self.docs.clear()
        for f in (self.sol.files if self.sol else []):
            self.docs.addItem(f, f)
        self.docs.blockSignals(False)

    def pick_matrix(self, what, accept=None):
        """The chooser: this effort's, one brought in before, a file, or the columns again. accept (tests): in place of the window."""
        if what == OWN:
            return self.lay({"kind": OWN})
        path, src = what, self.src
        if what == PICK:
            path, _f = QFileDialog.getOpenFileName(self, "The matrix to lay over the solicitation", "", OM.FILES)
        elif what == COLS:
            path = src["path"]
        if not path:
            self.fill_choosers()
            return None
        try:
            book = src["book"] if what == COLS else offthread.run(self.host, "Reading the matrix", os.path.basename(path), lambda: OM.read(path))
        except ValueError as e:
            self.host.status(str(e))
            QMessageBox.information(self, "Lay a Matrix Over the Solicitation", str(e))
            self.fill_choosers()
            return None
        dlg = self.dialog = Columns(self, self.host, book, src.get("sheet") if what == COLS else None)
        ok = dlg.b_ok.isEnabled() and accept if accept is not None else dlg.exec() == QDialog.Accepted
        if not ok:
            self.fill_choosers()
            return None
        return self.lay_file(book, dlg.sheet, dlg.roles)

    # ------------------------------------------------------------ on the solicitation
    def open_file(self, f):
        """The document shown: its pages when there is a PDF of them, else its words."""
        self.file = f or ""
        i = self.docs.findData(self.file)
        if i >= 0 and i != self.docs.currentIndex():
            self.docs.blockSignals(True); self.docs.setCurrentIndex(i); self.docs.blockSignals(False)
        ps = [p for p in self.sol.passages if p["file"] == self.file and not p["old"]]
        folder = self.host.ws.p("page copies") if self.host.ws is not None else ""
        path = self.sol.paths.get(self.file, "")
        pdf, can = pdf_of(path, folder)
        if pdf and pdf not in self._boxes:
            try:
                self._boxes[pdf] = offthread.run(self.host, "Opening the document", self.file, lambda: boxes_of(pdf, ps))
            except Exception:  # noqa: BLE001  a PDF that cannot be drawn: its words are shown
                diag.swallowed()
                self._boxes[pdf] = {}
        if can:
            self._copy(path, folder)
        shown = bool(pdf and self._boxes.get(pdf))
        self.sheet = self.pages if shown else self.text
        if shown:
            self.pages.fill(self.over, ps, pdf, self._boxes[pdf])
        else:
            self.text.fill(self.over, ps)
        self.sheets.setCurrentWidget(self.sheet)
        self._open = self.file

    def _copy(self, path, folder):
        """The PDF copy Shred would make, made behind the page; the pages come up when it is done."""
        if path in self._copying:
            return
        from .assign import CopyWorker
        w = self._copying[path] = CopyWorker([path], folder)
        self.host.assign_page.workers.append(w)        # ended with the others when Stationkeeper closes
        w.done.connect(self._copied)
        w.start()

    def _copied(self, _res):
        if self.over is not None and self.view == "doc" and self.isVisible():
            self.open_file(self.file); self.draw()

    def draw(self):
        """The marks, the counts and the panel, as they are now."""
        if getattr(self, "_open", None) != self.file:
            self.open_file(self.file)
        c = self.over.counts()
        for s, b in self.chips.items():
            b.setText(f"{c[s]:,} {NAME[s]}"); b.setChecked(self.only == s)
        for i in range(self.docs.count()):
            f = self.docs.itemData(i); n = self.over.counts(f)
            self.docs.setItemText(i, f"{f} ({n['ok']} of {n['all']} found)")
        failed = [f for f, _w in self.sol.failed]
        self.note.setText(f"Not read: {', '.join(failed)}" if failed else "")
        self.note.setToolTip("\n".join(f"{f}: {w}" for f, w in self.sol.failed))
        self.b_next.setEnabled(bool(self.over.todo()))
        self.orange()
        sel = set()
        if self.sel_row is not None:                   # nowhere on the page: all of it steps back
            sel = {p["id"] for p in self.over.places(self.sel_row)} or {""}
        self.sheet.paint(sel, self.only)
        if self.sel:
            self.sheet.ring(self.sel)
        self.panel()

    def pick(self, pid):
        """A requirement clicked: the rows that cover it, in the panel."""
        self.sel, self.sel_row, self.linking, self.only = pid, None, False, ""
        self.draw()

    def pick_row(self, n):
        """A row: every place it came from, the rest of the page stepped back."""
        self.sel, self.sel_row, self.linking, self.only = "", n, False, ""
        ps = self.over.places(n)
        if ps and self.file not in {p["file"] for p in ps}:
            self.file = ps[0]["file"]
        self.view = "doc"
        self.opened.emit()                             # the switch follows
        self.show_view("doc")
        here = [p for p in ps if p["file"] == self.file]
        if here:
            self.sheet.show_one(here[0]["id"])

    def show_only(self, s):
        self.only = "" if self.only == s else s
        self.sel, self.sel_row, self.linking = "", None, False
        self.draw()
        first = next((p for p in self.over.counted(self.file) if self.over.state(p["id"]) == s), None) if self.only else None
        if first:
            self.sheet.show_one(first["id"])

    def go_to(self, pid):
        p = self.over.by[pid]
        if p["file"] != self.file:
            self.file = p["file"]
        self.pick(pid)
        self.sheet.show_one(pid)

    def next(self):
        p = self.over.next(self.sel)
        if p is None:
            self.sel = ""
            self.draw()
            return None
        self.go_to(p["id"])
        return p["id"]

    # ------------------------------------------------------------ the panel
    def panel(self):
        w = QFrame(); v = QVBoxLayout(w); v.setSpacing(D.SPACE["s"]); v.setContentsMargins(D.SPACE["l"], D.SPACE["m"], D.SPACE["l"], D.SPACE["m"])
        self.acts = {}
        (self._which if self.linking else self._a_row if self.sel_row is not None else self._one if self.sel else self._all)(v)
        v.addStretch(1)
        self.side.setWidget(w)

    def _say(self, v, text, role=None, rich=False):
        x = D.label("", role); x.setTextFormat(Qt.RichText if rich else Qt.PlainText); x.setText(text)
        x.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.LinksAccessibleByMouse | Qt.LinksAccessibleByKeyboard)
        x.linkActivated.connect(self._link)
        v.addWidget(x)
        return x

    def _link(self, href):
        k, x = href.split(":", 1)
        if k == "row":
            self.pick_row(next(r["n"] for r in self.over.rows if str(r["n"]) == x))
        elif k == "p":
            self.go_to(x)
        elif k in ("yes", "no"):
            self.say(k, [next(r for r in self.over.rows if str(r["n"]) == x)])

    def _head(self, v, text, tone=None):
        x = D.label(text, "title")
        if tone:
            D.themed(x, lambda t: f"color:{t[tone]}")
        v.addWidget(x)

    def _acts(self, v, *acts):
        from .adaptive import FlowLayout
        w = QWidget(); f = FlowLayout(w, D.SPACE["s"])
        for text, fn, tip in acts:
            self.acts[text] = D.button(text, None, fn, tip); f.addWidget(self.acts[text])
        v.addWidget(w)

    def _all(self, v):
        c = self.over.counts()
        self._head(v, f"{c['ok']:,} of {c['all']:,} requirements found")
        self._say(v, "Click a marked passage to see the matrix row that covers it. Click a row to see every place it came from.")
        for s, words in (("ok", "The matrix has it, even if the words were adjusted."), ("look", "Close, but a number, a “shall” or part of it is different."),
                         ("no", "No row has it.")):
            t = D.tokens()
            self._say(v, f"<b style='color:{t[TONE[s]]}'>{NAME[s]}</b>. {words}", rich=True)
        self._say(v, "Plain text is background. “Should” and “may” lines are marked but not counted.", "muted")

    def _place(self, p):
        return ", ".join(str(x) for x in (p["section"] or p["file"], f"page {p['at']}" if p["at"] else "") if x)

    def _row(self, v, k, per=()):
        r = k["row"]
        n = len(self.over.places(r["n"]))
        links = [f"<a href='row:{html.escape(str(r['n']))}'>" + (f"See all {n} places" if n > 1 else "Show where it came from") + "</a>"]
        links += [f"<a href='{a}:{html.escape(str(r['n']))}'>{words}</a>" for a, words in per]
        who = ", ".join(str(x) for x in (f"Row {r['n']}", r.get("owner", "")) if x)
        self._say(v, f"{marked(r['text'], k['row_marks'])}<br><span style='color:{D.tokens()['muted']}'>{html.escape(who)}</span><br>" + " &nbsp; ".join(links), rich=True)

    def _one(self, v):
        p, s, ks = self.over.by[self.sel], self.over.state(self.sel), self.over.links(self.sel)
        many = len(ks) > 1
        if s == "look":
            for why in dict.fromkeys(k["why"] for k in ks):
                self._head(v, why or "Look at this one.", "warn")
        else:
            self._head(v, {"ok": "Found", "no": "Not found in the matrix"}.get(s, "Background"), TONE.get(s))
        self._say(v, self._place(p), "muted")
        self._say(v, marked(p["full"], ks[0]["marks"] if s == "look" else ()), rich=True)
        if p["kind"] == "soft":
            self._say(v, "It says should or may, so it is not counted.", "muted")
        if p["decision"] == "Drop":
            self._say(v, "Ignored in Shred.", "muted")
        if self.sheet is self.pages and self.sel not in self.pages.marks:
            self._say(v, "Its words were not found on the page, so it is not marked there.", "muted")
        if ks:
            v.addWidget(D.SectionTitle("In the matrix"))
        for k in ks:
            self._row(v, k, () if not many else (("yes", "This one covers it"),) if s == "look" else (("no", "This one doesn't cover it"),))
        if any(k["said"] for k in ks):
            self._say(v, "You said it covers this.", "muted")
        rows = [k["row"] for k in ks]
        if s == "ok" and not many:
            self._acts(v, ("This Row Doesn't Cover It", lambda: self.say("no", rows), "It becomes Not Found"))
        elif s == "look":
            self._acts(v, *([] if many else [("It's Covered", lambda: self.say("yes", rows), "It becomes Found, here and in the next version of either")]),
                       ("Not Covered", lambda: self.say("no", rows), "It becomes Not Found"))
        elif s == "no":
            on = self.over.added(self.sel)
            self._acts(v, ("Take Out of the New Version" if on else "Add to the New Version", self.toggle_add,
                           "" if on else "It will be a new row, marked New, where it belongs"),
                       ("A Row Covers It...", self.ask_row, "Pick the row that covers it"))
            if on:
                self._say(v, "It will be a new row in the new version.", "muted")

    def _a_row(self, v):
        r, ps = self.over.row[self.sel_row], self.over.places(self.sel_row)
        self._head(v, f"Matrix row {r['n']}")
        self._say(v, r["text"])
        self._say(v, ", ".join(x for x in (r.get("ref", ""), r.get("owner", "")) if x), "muted")
        if ps:
            v.addWidget(D.SectionTitle(f"Came from {len(ps)} place{_pl(len(ps))}"))
        for p in ps:
            s = self.over.state(p["id"])
            at = ", ".join(x for x in (self._place(p), p["file"] if len(self.sol.files) > 1 else "", NAME.get(s, "Background")) if x)
            self._say(v, f"<a href='p:{html.escape(p['id'])}'>{html.escape(p['text'])}</a><br><span style='color:{D.tokens()['muted']}'>{html.escape(at)}</span>", rich=True)
        if not ps:
            old = self.over.old_places(self.sel_row)
            v.addWidget(D.SectionTitle("Not in the solicitation"))
            self._say(v, f"Only in a version that was replaced: {old[0]['file']}, {self._place(old[0])}." if old else
                      "No passage carries these words. It may be from an earlier version, another document, or written by your team.")
        self._acts(v, ("Show Everything", self.clear, "The whole page again"))

    def clear(self):
        self.sel, self.sel_row, self.linking = "", None, False
        self.draw()

    # ------------------------------------------------------------ answers
    def _again(self):
        self.over.resolve()

    def say(self, a, rows):
        """It's Covered, Not Covered, or the row picked: kept with the effort, and on to the next one."""
        p, was = self.over.by[self.sel], self.over.state(self.sel)
        try:
            self.answers.say(p["full"], [r["text"] for r in rows], a)
        except OSError:
            diag.swallowed()
            self.host.status("The answer could not be kept: the effort's folder cannot be written to right now.")
            return None
        diag.activity("matrix_over_answered")
        self.linking = False
        self._again()
        if a == "yes" and was != "ok":
            return self.next()
        self.draw()
        return self.sel

    def toggle_add(self):
        p, on = self.over.by[self.sel], not self.over.added(self.sel)
        try:
            self.answers.add(p["full"], on)
        except OSError:
            diag.swallowed()
            self.host.status("It could not be kept: the effort's folder cannot be written to right now.")
            return None
        self._again()
        if on:
            return self.next()
        self.draw()
        return self.sel

    def ask_row(self):
        self.linking = True
        self.panel()

    def _which(self, v):
        """Every row, the nearest first, with a box to find one."""
        p = self.over.by[self.sel]
        self._head(v, "Which row covers it?")
        self._say(v, p["full"])
        self.find = QLineEdit(); self.find.setPlaceholderText("Find a row"); self.find.setAccessibleName("Find a row"); self.find.setClearButtonEnabled(True)
        v.addWidget(self.find)
        self.which = QListWidget(); self.which.setWordWrap(True); self.which.setAccessibleName("The matrix's rows"); self.which.setMinimumHeight(260)
        self.which.setAlternatingRowColors(True)
        near = self.over.near(self.sel); by = set(near)
        for n in near + [r["n"] for r in self.over.rows if r["n"] not in by]:
            it = QListWidgetItem(f"Row {n}. {self.over.row[n]['text']}"); it.setData(Qt.UserRole, n); self.which.addItem(it)
        self.find.textChanged.connect(lambda t: [self.which.item(i).setHidden(t.casefold() not in self.which.item(i).text().casefold()) for i in range(self.which.count())])
        self.which.itemActivated.connect(lambda _i: self.use_row())
        v.addWidget(self.which, 1)
        self._acts(v, ("This Row Covers It", self.use_row, ""), ("Cancel", self.not_now, ""))

    def not_now(self):
        self.linking = False
        self.panel()

    def use_row(self):
        it = self.which.currentItem()
        if it is None or it.isHidden():
            self.host.status("Pick the row first.")
            return None
        return self.say("yes", [self.over.row[it.data(Qt.UserRole)]])

    # ------------------------------------------------------------ matrix rows
    def fill_rows(self):
        loose = set(self.over.loose())
        out = []
        came = self.over.came()
        for r in sorted(self.over.rows, key=lambda r: r["n"] not in loose):
            ps = came.get(r["n"], [])
            if r["n"] in loose:
                old = self.over.old_places(r["n"])
                said = f"Only in a version that was replaced: {old[0]['file']}" if old else "Not in the solicitation"
            else:
                said = ", ".join(dict.fromkeys(p["section"] or p["file"] for p in ps)) + (f" ({len(ps)} passages)" if len(ps) > 1 else "")
            out.append({"n": r["n"], "loose": r["n"] in loose, "cells": (str(r["n"]), r["text"], said, r.get("owner", ""))})
        self.lines.fill(out)
        n = len(loose)
        self.rows_note.setText(f"{n:,} of {len(out):,} row{_pl(len(out))} {_pl(n, 'are', 'is')} not in the solicitation. Click a row to see every place it came from."
                               if n else f"Every one of the {len(out):,} rows is in the solicitation. Click a row to see every place it came from.")
        return out
