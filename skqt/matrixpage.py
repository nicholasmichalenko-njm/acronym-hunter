"""Matrix in Qt (2.61.0): the compliance matrix as the customer will see it. Pick, order and rename its columns
(and add columns of the team's own), choose the rows (requirements, context, in the RFP's order or your structure's,
context in the requirement's cell or on its own rows), see it as it will be, and export it to Excel. Export the
compliance package writes the matrix, the Response Setup, the coverage report and the L/M crosswalk into one dated
folder. The design is kept with the matrix; Save as the team default makes it the starting design for new matrices.
4.55.0 (UX decision 18; Nicholas 2026-11-17 21:19): the matrix leads the page and has the room; Design... opens the
design beside it, with Save as a view... at its foot. Whether it was open is kept for the session only.
4.115.0 (M1 of claude/stationkeeper-effort-menu-direction.md; Nicholas "Agreed", 2026-12-05 00:13 MT): Matrix is one page
with no tabs. A switch over the grid: By section (the matrix as it will be), By requirement (each kept requirement and
criterion, assigned in its Section cell: Assign, once a tab, folded in) and Crosswalk (the crosswalk, once under More). A
count line above the grid is Check folded in: each count is also a filter. The main button is Export to Excel."""
import datetime, os
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QHBoxLayout, QHeaderView, QInputDialog, QLineEdit,
                               QListWidget, QListWidgetItem, QSplitter, QStackedWidget, QTableView, QVBoxLayout, QWidget,
                               QAbstractItemView)
import assignlinks as AL
import diag
import effortfolders as EF
import matrixdesign as MD
from . import design as D, notelinks as NL

PREVIEW_ROWS = 400
BY_REQ = MD.LAYOUTS[1][0]                                             # 4.115.0: the layout of one row per piece
VIEWS = (("outline", "By Section", "One row per item of your outline, Section L and M side by side: the matrix as it will be"),
         (BY_REQ, "By Requirement", "One row per kept requirement and criterion; double-click its Section cell to assign it"),
         ("lm", "Crosswalk", "Each Section L instruction beside the Section M factor that scores it and the work it describes"),
         ("cov", "Coverage", "A matrix laid over the solicitation: what it has and what it misses. By File: every piece by decision, and the text check"))   # 4.363.0 (LU-4)


class MatrixPage(QWidget):
    design_open = False                     # 4.55.0: this session only; the page opens with the design closed

    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.d = MD.default()
        self._loading = False
        v = QVBoxLayout(self)
        v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"])
        v.setSpacing(D.SPACE["m"])
        split = QSplitter(Qt.Horizontal)
        left = QWidget(); lv = QVBoxLayout(left); lv.setContentsMargins(0, 0, 0, 0); lv.setSpacing(D.SPACE["m"])
        # 3.35.0: named matrix views, kept in the template library with versions; each effort picks one
        vc = D.Card("View", "A saved set of columns, headings and rows. Pick one for this effort; change it here and "
                            "save it as a view, or as a new version of the one in use.")
        self.view_box = QComboBox()
        self.view_box.activated.connect(lambda _i: self.use_view(self.view_box.currentData()))
        vc.add(self.view_box)
        self.view_note = D.label("", "muted"); vc.add(self.view_note)
        lv.addWidget(vc)
        cols = D.Card("Columns", "Tick the columns, drag them in order; click one to rename it.")
        self.cols = QListWidget()
        self.cols.setDragDropMode(QAbstractItemView.InternalMove)
        self.cols.itemChanged.connect(lambda _i: self.changed())
        self.cols.model().rowsMoved.connect(lambda *_a: self.changed())
        self.cols.currentItemChanged.connect(self.pick_col)
        cols.add(self.cols)
        row = QHBoxLayout()
        self.heading = QLineEdit(); self.heading.setPlaceholderText("Heading in Excel")
        self.heading.editingFinished.connect(self.rename)
        row.addWidget(self.heading, 1)
        row.addWidget(D.button("Add a column...", None, self.add_column, "A column of the team's own, blank in Excel for them to fill"))
        cols.body.addLayout(row)
        lv.addWidget(cols, 1)
        rows = D.Card("Rows")
        self.layout_box = QComboBox()                                     # 3.35.0: the outline matrix or sentence rows
        for k, lab in MD.LAYOUTS:
            self.layout_box.addItem(lab, k)
        self.layout_box.currentIndexChanged.connect(lambda _i: self.changed())
        rows.add(self.layout_box)
        self.role_keep = QCheckBox("Compliance requirements"); self.role_ctx = QCheckBox("Context")
        self.order = QComboBox(); self.order.addItems(["In the RFP's order", "In your structure's order"])
        self.context = QComboBox(); self.context.addItems(["Supporting context in its requirement's cell", "Supporting context on its own rows"])
        self.empty = QCheckBox("Sections with nothing assigned yet")
        self.cust = QCheckBox("A sheet listing the customer's pieces")
        for w in (self.role_keep, self.role_ctx, self.order, self.context, self.empty, self.cust):
            (w.toggled if isinstance(w, QCheckBox) else w.currentIndexChanged).connect(lambda *_a: self.changed())
            rows.add(w)
        rows.add(D.label("In the cell, each piece of context starts with where it is in the RFP, e.g. (L.4.2, p.3).", "muted"))
        lv.addWidget(rows)
        self.b_saveview = D.button("Save as a view...", None, lambda: self.save_view(),
                                   "Keep this design in the template library under a name")      # 4.55.0: with the design
        lv.addWidget(self.b_saveview)
        from PySide6.QtWidgets import QFrame, QScrollArea                  # 3.35.0: the design scrolls; nothing is squeezed
        self.cols.setMinimumHeight(170)
        lsc = QScrollArea(); lsc.setWidgetResizable(True); lsc.setFrameShape(QFrame.NoFrame)
        lsc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); lsc.setWidget(left); lsc.setMinimumWidth(left.minimumSizeHint().width() + 18)
        split.addWidget(lsc)
        self.design_w = lsc
        prev = self.prev = D.Card("As it will be", actions=())
        sw = QHBoxLayout(); sw.setSpacing(D.SPACE["xs"])                  # 4.69.0: the two layouts, on the page itself
        self.layout_btns = {}
        self.view = ""                                                    # 4.115.0: "lm" or "cov" when Crosswalk or Coverage is showing
        self.only = None                                                  # 4.115.0: By section showing only these sections
        for key, text, tip in VIEWS:
            b = D.button(text, None, None, tip); b.setCheckable(True); b.setProperty("sk_switch", True)
            b.clicked.connect(lambda _c=False, k=key: self.switch(k))
            sw.addWidget(b); self.layout_btns[key] = b
        sw.addStretch(1)
        prev.body.addLayout(sw)
        from PySide6.QtWidgets import QLabel                              # 4.115.0: Check, folded in (each count a filter)
        self.counts = QLabel(); self.counts.setTextFormat(Qt.RichText); self.counts.setTextInteractionFlags(Qt.LinksAccessibleByMouse)
        self.counts.linkActivated.connect(lambda k: self.filter(k))
        prev.add(self.counts)
        self.info = D.label("", "muted")
        prev.add(self.info)
        self.model = QStandardItemModel(self)
        self.table = QTableView(); self.table.setModel(self.model)
        self.table.setWordWrap(True); self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed)   # 4.116.0: the Lead cells only
        self.table.doubleClicked.connect(lambda i: NL.opened(self, i))      # 4.331.0: a note's line opens the note
        self._shown, self._lead_col = [], -1
        from .leadcell import LeadCell
        self.lead_cell = LeadCell(self.table, host, self._lead_label, self.set_lead)
        from .assignview import AssignView                                # 4.115.0: Assign, the By requirement grid
        from .crosswalkpage import CrosswalkPage                          # 4.115.0: the crosswalk, Crosswalk
        from .prove import ProvePage                                      # 4.363.0 (LU-4): Coverage, once beside Shred's page
        self.grid, self.lm, self.cov = AssignView(host), CrosswalkPage(host), ProvePage(host)
        self.grid.layout().setContentsMargins(0, 0, 0, 0); self.lm.layout().setContentsMargins(0, 0, 0, 0)
        self.cov.layout().setContentsMargins(0, 0, 0, 0)
        self.grid.on_done = lambda: (self.show_counts(), self.timer.start())
        self.grids = QStackedWidget()
        for x in (self.table, self.grid, self.lm, self.cov):
            self.grids.addWidget(x)
        prev.add(self.grids)
        __import__("skqt.matrixformat", fromlist=["x"]).add(self, prev)   # 4.305.0 (SF-3): the Formatting group
        split.addWidget(prev)
        split.setSizes([450, 910])
        v.addWidget(split, 1)
        from .commandbar import CommandBar                       # 3.77.0: one bar (Rule 8)
        self.bar = CommandBar()
        self.bar.add("Bring the edited matrix back...", lambda: self.bring_back(),        # 3.73.0
                     "The exported matrix as the team filled it in: their values come back, after you look")
        self.b_design = self.bar.add("Design...", None, "The view, the columns and the rows, beside the matrix")   # 4.55.0
        self.b_design.setCheckable(True)
        from . import matrixliveview as MLV                      # 4.185.0 (ER5): the matrix workbook itself, read live
        self.bar.add(MLV.EXCEL, lambda: MLV.open_book(self.host), "The matrix workbook. Type a requirement's wording in the first "
                     "empty row to add it; what you save there is read within a few seconds")
        self.live_line = MLV.MatrixLine(host)
        self.b_design.toggled.connect(lambda on: self.show_design_panel(on))
        self.bar.primary("Export to Excel...", self.export, "The matrix as an Excel workbook")   # 4.115.0: the direction's words
        from .onebutton import gives_way                        # 4.309.0: Open Shred is the one while nothing is kept
        way = gives_way(self.bar.main, self.grid.none, when=lambda: self.grids.currentWidget() is self.grid)
        self.grids.currentChanged.connect(way.again)
        self._way = way
        self.cov.turned.connect(lambda: self._turned())         # 4.370.0: Coverage's views have a main button of their own
        self.ver_btn = self.bar.more("Save as a new version", lambda: self.save_version(),
                                    "A new version of the view in use, with this design; the old version stays")
        self.type_btn = self.bar.more("Start this effort type with it", lambda: self.type_start(),
                                     "New efforts of this effort type start with the view in use")
        self.bar.more_sep()
        self.bar.more("Merge another copy's matrix...", lambda: self.bring_back(merge=True),
                      "Another copy of this effort's matrix: its values listed beside ours, ours kept unless you take theirs")
        self.bar.more("Bring In a Matrix...", lambda: self.bring_in(),                    # 4.366.0 (OX-1)
                      "A compliance matrix made outside Stationkeeper, in Excel: its sections, owners, status and notes go onto our rows")
        self.bar.more("Lay a Matrix Over the Solicitation...", lambda: self.lay_over(),   # 4.370.0 (item 302)
                      "Which of the customer's requirements a matrix has, on the customer's own pages: ours, or one made outside")
        self.bar.more("Save as the team default", self.team_save, "New matrices start with this design")
        self.bar.more("Use the team default", self.team_use)
        self.bar.export("The compliance package...", self.export_package,
                        "Matrix, Response Setup, coverage report and L/M crosswalk in one dated folder")
        self.bar.export("Cross-Reference Table...", self.export_crossref, "Each customer heading, its title and where we answer it")
        v.insertWidget(0, self.bar)
        v.insertWidget(1, self.live_line)
        self.theirs_line = __import__("skqt.outsidematrixview", fromlist=["x"]).TheirsLine(self)   # 4.366.0 (OX-2)
        v.insertWidget(2, self.theirs_line)
        self.timer = QTimer(self, singleShot=True, interval=250, timeout=self.preview)
        self.b_design.setChecked(MatrixPage.design_open)
        self.design_w.setVisible(MatrixPage.design_open)

    def show_design_panel(self, on=True):
        """Design...: the design opens beside the matrix, or closes; kept for the session."""
        MatrixPage.design_open = bool(on)
        self.design_w.setVisible(bool(on))
        if self.b_design.isChecked() != bool(on):
            self.b_design.blockSignals(True); self.b_design.setChecked(bool(on)); self.b_design.blockSignals(False)
        return bool(on)

    def show_layout(self, key):
        """By section or By requirement (4.69.0): the same choice as Design > Rows, so the export is laid out as shown.
        The other layout starts from its own columns, as it always has. 4.115.0: Crosswalk shows the crosswalk; By
        requirement shows the grid where rows are assigned."""
        if key in ("lm", "cov"):
            self.view = key
            (self.lm if key == "lm" else self.cov).refresh()
        else:
            self.view = ""
            i = self.layout_box.findData(key)
            if i >= 0 and i != self.layout_box.currentIndex():
                self.layout_box.setCurrentIndex(i)
            if key != "outline":
                self.grid.refresh()
        self.mark_layout()
        return self.view or self.d.get("layout")

    def open_on(self, show):
        """go("assignto") and go("linkcheck"), once Matrix's tabs, and go("place"): By Requirement, showing show. "lm" and
        "cov" (4.363.0): go("crosswalk") and go("prove"), on that view."""
        ok = self.host.go("matrix")
        if ok is not False and self.host.review is not None:
            if show in ("lm", "cov"):
                self.switch(show)
            else:
                self.only = None
                self.show_layout(BY_REQ)
                self.grid.show_only(show)
                self.show_counts()
        return ok

    def export_crossref(self, path=None):
        from .matrixplace import export_crossref
        return export_crossref(self, path)

    def switch(self, key):
        """The switch clicked: that view, with every row (a count's filter is put down)."""
        if self.host.review is None:                 # 4.370.0: off a matrix laid over with nothing shredded, to the empty page
            self.view = None
            return self.refresh()
        self.only = None
        self.grid.show_box.blockSignals(True); self.grid.show_box.setCurrentIndex(1); self.grid.show_box.blockSignals(False)
        r = self.show_layout(key)
        if key == "outline":
            self.preview()
        self.show_counts()
        return r

    def mark_layout(self):
        on = self.view or self.d.get("layout", "outline")
        for k, b in self.layout_btns.items():
            b.setChecked(k == on)
        self.grids.setCurrentIndex({"outline": 0, "lm": 2, "cov": 3}.get(on, 1))
        self.info.setVisible(on == "outline")
        self.orange()

    def orange(self):
        """4.370.0: one orange button: Coverage's own while one of its views over the solicitation is shown. Those views need
        the room, so the count line of the matrix gives way."""
        from .onebutton import kind
        over = self.grids.currentWidget() is self.cov and self.cov.view != "file"
        if over:
            kind(self.bar.main, None if self.cov.main() is not None else "primary")
        else:
            self._way.again()
        self.counts.setVisible(bool(self.counts.text()) and not over)
        for w in self.findChildren(QWidget, "cardhead"):
            if w.parentWidget() is self.prev:
                w.setVisible(not over)

    def lay_over(self):
        """More > Lay a Matrix Over the Solicitation...: Coverage, on the solicitation."""
        self.switch("cov")
        self.cov.show_view("doc")
        return self.cov.over.over

    def lay_book(self, book, sheet, roles):
        """A matrix made outside, over the solicitation, from Bring In a Matrix. Nothing needs to be shredded."""
        if self.host.review is not None:
            self.switch("cov")
        self.view = "cov"
        got = self.cov.lay_file(book, sheet, roles)
        self.refresh()
        return got

    def laid(self):
        """A matrix is over the solicitation, checked again for this effort."""
        if self.view != "cov" or self.cov.view == "file":
            return False
        self.cov.over.refresh()
        return self.cov.over.over is not None

    def _turned(self):
        if self.host.review is None and self.cov.view == "file":
            self.view = None                         # nothing by file yet: the empty page and its ways in
            self.refresh()
        else:
            self.orange()

    # ------------------------------------------------------------ 4.115.0: Check, folded in
    def show_counts(self):
        """The count line: what is not assigned, the sections with nothing, and what is assigned but not yet addressed.
        Each count is a link that shows only those rows."""
        M = getattr(self.host.review, "M", None) if self.host.review is not None else None
        if M is None or not M.outline or not AL.pieces(M):
            self.counts.setText("")
            self.counts.setVisible(False)
            return {}
        g = AL.gaps(M)
        n = {"unplaced": len(g["requirements"]) + len(g["criteria"]), "empty": len(g["empty"]), "open": len(g["open"])}
        words = {"unplaced": "not assigned", "empty": "section" + ("" if n["empty"] == 1 else "s") + " with nothing", "open": "not yet addressed"}
        out = len(AL.pieces(M, True))                                        # 4.363.0: left out of the matrix, with a reason
        parts = [(f'<a href="{k}">{n[k]} {words[k]}</a>' if n[k] else f"0 {words[k]}") for k in ("unplaced", "empty", "open")]
        if out:
            parts.append(f'<a href="out">{out} left out</a>')
        by_req = not self.view and self.d.get("layout", "outline") != "outline"   # 4.187.5 (MX3): the filter of the view shown
        if self.only is not None or (by_req and self.grid.show_box.currentData() in ("unplaced", "open", "out")):
            parts.append('<a href="all">Show all</a>')
        self.counts.setText("  ·  ".join(parts))
        self.counts.setVisible(not (self.view == "cov" and self.cov.view != "file"))
        self._g = g
        return n

    def filter(self, key):
        """A count clicked: 'unplaced' and 'open' show those rows By requirement; 'empty' shows those sections By section;
        'all' shows every row again."""
        M = getattr(self.host.review, "M", None) if self.host.review is not None else None
        if M is None:
            return 0
        if key == "empty":
            self.only = set(AL.gaps(M)["empty"])
            self.show_layout("outline")
            self.preview()
        elif key in ("unplaced", "open", "out"):
            self.only = None
            self.show_layout(BY_REQ)
            self.grid.show_only(key)
        else:
            self.only = None
            self.grid.show_only("all")
            self.preview()
        self.show_counts()
        diag.activity("matrix_count_filter")
        return len(self.only) if key == "empty" else len(self.grid.data)

    # ------------------------------------------------------------ the design
    def refresh(self):
        R = self.host.review
        bare = R is None or not (R.M.items or R.M.outline)
        laid = bare and self.laid()                  # 4.370.0: a matrix laid over the solicitation with nothing shredded
        self.setEnabled(True); __import__("skqt.emptyview", fromlist=["x"]).matrix(self, bare and not laid)   # 4.62.0; 4.366.0: or undone to nothing
        if laid:
            self.bar.setVisible(False); self.theirs_line.fill()
            self.mark_layout()
            return
        if R is None:                                # 3.34.1: nothing of the effort open before
            self.model.clear()
            self.info.setText("No matrix yet: read the customer's documents first.")
            self.theirs_line.fill()
            return
        self.d = MD.design_for(R.M, self.host.config_dir, self.effort_type())
        self.live_line.fill(); self.theirs_line.fill()
        self.show_design()
        self.preview()
        if self.view:                                                     # 4.115.0
            (self.lm if self.view == "lm" else self.cov).refresh()
        elif self.d.get("layout") != "outline":
            self.grid.refresh()
        self.show_counts()
        __import__("skqt.matrixformat", fromlist=["x"]).show(self)

    def show_design(self):
        self._loading = True
        self.cols.clear()
        chosen = [c["key"] for c in self.d["columns"]]
        heads = {c["key"]: c["heading"] for c in self.d["columns"]}
        for k in chosen + [k for k in MD.COLUMNS if k not in chosen]:
            it = QListWidgetItem(heads.get(k, MD.heading_of(k)) + ("   (your own)" if k.startswith(MD.CUSTOM) else ""))
            it.setData(Qt.UserRole, k)
            it.setData(Qt.UserRole + 1, heads.get(k, MD.heading_of(k)))
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsDragEnabled)
            it.setCheckState(Qt.Checked if k in chosen else Qt.Unchecked)
            self.cols.addItem(it)
        self.role_keep.setChecked("Keep" in self.d["roles"]); self.role_ctx.setChecked("Context" in self.d["roles"])
        self.order.setCurrentIndex(0 if self.d.get("order", "rfp") == "rfp" else 1)
        self.context.setCurrentIndex(0 if self.d.get("context", "cell") == "cell" else 1)
        self.empty.setChecked(bool(self.d.get("empty_sections", True)))
        self.cust.setChecked(bool(self.d.get("customer_sheet", True)))
        self.layout_box.setCurrentIndex(max(0, self.layout_box.findData(self.d.get("layout", "outline"))))
        outline = self.d.get("layout") == "outline"
        self.order.setEnabled(not outline); self.context.setEnabled(not outline)   # the outline sets both
        self.empty.setText("Outline items with nothing in them yet" if outline else "Sections with nothing assigned yet")
        self.fill_views()
        self.mark_layout()
        self._loading = False

    def read_design(self):
        cols = []
        for i in range(self.cols.count()):
            it = self.cols.item(i)
            if it.checkState() == Qt.Checked:
                cols.append({"key": it.data(Qt.UserRole), "heading": it.data(Qt.UserRole + 1)})
        roles = [r for r, box in (("Keep", self.role_keep), ("Context", self.role_ctx)) if box.isChecked()] or ["Keep"]
        return MD.clean(dict(self.d, columns=cols or MD.default()["columns"], roles=roles,
                             order="rfp" if self.order.currentIndex() == 0 else "structure",
                             context="cell" if self.context.currentIndex() == 0 else "rows",
                             empty_sections=self.empty.isChecked(), customer_sheet=self.cust.isChecked(),
                             layout=self.layout_box.currentData() or "outline"))

    def changed(self):
        if self._loading or self.host.review is None:
            return
        was = self.d.get("layout")
        old = self.d
        self.d = self.read_design()
        MD.set_matrix(self.host.review.M, self.d)
        self.host.changed()
        if self.d.get("layout") != was:                    # 3.35.0: the other layout starts from its own columns
            self.d = __import__("matrixlayouts").other_layout(self.host.review.M, old, self.d["layout"])   # 4.187.5 (MX6): or its own, kept
            MD.set_matrix(self.host.review.M, self.d)
            self.show_design()
        else:
            self.show_view_note()
        self.timer.start()

    def pick_col(self, cur, _prev=None):
        self.heading.setText(cur.data(Qt.UserRole + 1) if cur else "")

    def rename(self):
        it = self.cols.currentItem()
        if it is None or not self.heading.text().strip():
            return
        it.setData(Qt.UserRole + 1, " ".join(self.heading.text().split())[:60])
        k = it.data(Qt.UserRole)
        it.setText(it.data(Qt.UserRole + 1) + ("   (your own)" if k.startswith(MD.CUSTOM) else ""))
        self.changed()

    def add_column(self, name=None):
        if name is None:
            name, ok = QInputDialog.getText(self, "Add a column", "Its heading (blank in Excel for the team to fill):")
            if not ok:
                return None
        name = " ".join((name or "").split())[:40]
        if not name:
            return None
        k = MD.CUSTOM + name
        it = QListWidgetItem(name + "   (your own)")
        it.setData(Qt.UserRole, k); it.setData(Qt.UserRole + 1, name)
        it.setFlags(it.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsDragEnabled)
        it.setCheckState(Qt.Checked)
        self._loading = True
        self.cols.addItem(it)
        self._loading = False
        self.changed()
        return k

    # ------------------------------------------------------------ the preview
    def preview(self):
        R = self.host.review
        if R is None:
            return
        try:
            heads, rows, n = MD.preview(R.M, self.d, ctx=MD.effort_ctx(self.host.ws))
            items, _data = MD.rows(R.M, self.d, ctx=None)
        except Exception:
            diag.swallowed()
            self.info.setText("The matrix could not be built.")
            return
        self.model.clear()
        self.model.setHorizontalHeaderLabels(heads)
        t = D.tokens()
        keys = [c["key"] for c in self.d["columns"]]
        pairs = list(zip(items, rows))
        if self.only is not None:                                         # 4.115.0: the sections with nothing, only
            pairs = [(it, r) for it, r in pairs if it.get("map") in self.only]
        self._shown = [it for it, _r in pairs[:PREVIEW_ROWS]]
        lead = next((i for k in ("lead", "assigned_to") for i, kk in enumerate(keys) if kk == k), -1)   # 4.116.0 (M2)
        if self._lead_col >= 0:
            self.table.setItemDelegateForColumn(self._lead_col, None)
        self._lead_col = lead if self.d.get("layout") == "outline" else -1
        if self._lead_col >= 0:
            self.table.setItemDelegateForColumn(self._lead_col, self.lead_cell)
        for it, r in pairs[:PREVIEW_ROWS]:
            cells = [QStandardItem(str(v)) for v in r]
            for k, c in enumerate(cells):
                c.setEditable(k == self._lead_col and it.get("_kind") == "item" and bool(it.get("map")))
                if c.isEditable():
                    c.setToolTip("Who writes this section (its lead): double-click to set it. Contributors stay as they are.")
            if it.get("_kind") == "item":                     # 3.35.0: the outline matrix: indented by level
                lvl = max(1, it.get("_level", 1))
                for k, c in enumerate(cells):
                    if keys[k] == "item":
                        c.setText("    " * (lvl - 1) + c.text())
                    if lvl == 1 or it.get("_parent"):
                        f = c.font(); f.setBold(True); c.setFont(f)
            if it.get("_kind") == "ctx":
                for c in cells:
                    c.setForeground(QColor(t["muted"]))
            elif it.get("_kind") == "empty":
                for c in cells:
                    c.setForeground(QColor(t["faint"]))
            self.model.appendRow(cells)
        NL.matrix(self)
        hh = self.table.horizontalHeader()
        fm = hh.fontMetrics()
        for i, h in enumerate(heads):
            hh.setSectionResizeMode(i, QHeaderView.Interactive)
            want = int(MD.width_of(self.d["columns"][i]["key"]) * 6.5)
            self.table.setColumnWidth(i, min(420, max(90, want, fm.horizontalAdvance(h) + 28)))
        self.table.resizeRowsToContents()
        if self.d.get("layout") == "outline":
            how = "One row per outline item; a piece in several items is in each of their rows."
        else:
            how = "Context in its requirement's cell." if self.d.get("context") == "cell" else "Context on its own rows."
        self.info.setText(f"{n} rows" + (f" (the first {PREVIEW_ROWS} shown)" if n > PREVIEW_ROWS else "")
                          + f", {len(heads)} columns. " + how)

    # ------------------------------------------------------------ 4.116.0 (M2): the Lead, set per section
    def _lead_label(self, index):
        r = index.row()
        it = self._shown[r] if 0 <= r < len(self._shown) else {}
        return it.get("map", "") if it.get("_kind") == "item" else ""

    def set_lead(self, label, name):
        """The section's lead, set from its row By section. The rows under it show it at once."""
        from .leadcell import set_lead
        R = self.host.review
        if R is None or not set_lead(R.M, label, name):
            return False
        self.host.changed()
        self.preview()
        self.host.status(f"{label}: led by {name}." if name else f"{label}: no lead.")
        return True

    # ------------------------------------------------------------ 3.35.0 matrix views
    def effort_type(self):
        try:
            return ((self.host.ws.get("prod_std", {}) or {}).get("effort_type") or "") if self.host.ws is not None else ""
        except Exception:  # noqa: BLE001
            return ""

    def fill_views(self):
        self.view_box.blockSignals(True)
        self.view_box.clear()
        for name, lay in MD.BUILTIN_VIEWS:
            self.view_box.addItem(f"{name} (built in)", "builtin:" + lay)
        try:
            for iid, name in MD.views(self.host.config_dir):
                self.view_box.addItem(name, iid)
        except Exception:  # noqa: BLE001
            diag.swallowed()
        v = (self.d.get("view") or {}).get("id")
        i = self.view_box.findData(v) if v else -1
        self.view_box.setCurrentIndex(i if i >= 0 else -1)
        self.view_box.blockSignals(False)
        self.show_view_note()

    def show_view_note(self):
        v = self.d.get("view") or {}
        if not v.get("id"):
            self.view_note.setText("This effort's own design (not saved as a view).")
            self.ver_btn.setEnabled(False); self.type_btn.setEnabled(False)
            return
        base = MD.view_design(self.host.config_dir, v["id"])
        same = base is not None and MD._plain(base) == MD._plain(self.d)
        self.view_note.setText(f"From {v.get('name') or 'a saved view'}" + ("." if same else ", changed for this effort."))
        self.ver_btn.setEnabled(not same and base is not None)
        et = self.effort_type()
        self.type_btn.setEnabled(bool(et))
        on = bool(et) and MD.type_view(self.host.config_dir, et) == v["id"]
        self.type_btn.setText("This effort type starts with it" if on else "Start this effort type with it")

    def use_view(self, key):
        R = self.host.review
        if R is None or not key:
            return None
        if str(key).startswith("builtin:"):
            d = MD.default(str(key).split(":", 1)[1])
        else:
            d = MD.view_design(self.host.config_dir, key)
            if d is None:
                self.host.status("That view is no longer in the template library.")
                return None
        self.d = d
        MD.set_matrix(R.M, d)
        self.host.changed()
        self.show_design()
        self.preview()
        diag.activity("matrix_view_used")
        return d

    def save_view(self, name=None):
        if self.host.review is None:
            return None
        if name is None:
            name, ok = QInputDialog.getText(self, "Save as a view", "The view's name:", text=(self.d.get("view") or {}).get("name", ""))
            if not ok:
                return None
        iid, shown, state = MD.save_view(self.host.config_dir, name, self.d)
        if not iid:
            self.host.status("Give the view a name.")
            return None
        self.d = MD.clean(dict(self.d, view={"id": iid, "name": shown}))
        MD.set_matrix(self.host.review.M, self.d)
        self.host.changed()
        self.fill_views()
        diag.activity("matrix_view_saved")
        self.host.toast(f"Saved as the view {shown}" if state != "same" else f"The library already holds this design: {shown}")
        return iid

    def save_version(self, label=None):
        v = self.d.get("view") or {}
        if self.host.review is None or not v.get("id"):
            return None
        if label is None:
            label, ok = QInputDialog.getText(self, "Save as a new version", "A few words on what changed (optional):")
            if not ok:
                return None
        iid, shown, state = MD.save_view_version(self.host.config_dir, v["id"], self.d, label)
        if not iid:
            return None
        self.d = MD.clean(dict(self.d, view={"id": iid, "name": shown}))
        MD.set_matrix(self.host.review.M, self.d)
        self.host.changed()
        self.fill_views()
        diag.activity("matrix_view_version_saved")
        self.host.toast(f"Saved as {shown}")
        return iid

    def type_start(self):
        v = (self.d.get("view") or {}).get("id")
        et = self.effort_type()
        if not v or not et:
            return None
        on = MD.type_view(self.host.config_dir, et) == v
        MD.set_type_view(self.host.config_dir, et, "" if on else v)
        self.show_view_note()
        self.host.toast("New efforts of this type start with the team default" if on else "New efforts of this type start with this view")
        return not on

    # ------------------------------------------------------------ team default and export
    def team_save(self):
        import teampack as TP
        if TP.locked(self.host.config_dir, "design"):              # 2.89.0: the team pack set it
            self.host.status("The Global defaults set the Global matrix design. It changes when new Global defaults come.")
            return None
        p = MD.save_team(self.host.config_dir, self.d)
        diag.activity("matrix_design_team_saved")
        self.host.toast("Saved as the team default design")
        return p

    def team_use(self):
        t = MD.load_team(self.host.config_dir)
        if t is None:
            self.host.toast("No team default saved yet")
            return None
        self.d = t
        MD.set_matrix(self.host.review.M, t)
        self.host.changed()
        self.show_design()
        self.preview()
        self.host.toast("The Global default design is in use")
        return t

    def _effort_name(self):
        return self.host.effort_name or self.host.review.M.name

    def export(self, path=None):
        R = self.host.review
        if R is None:
            return None
        if path is None:
            path, _ = QFileDialog.getSaveFileName(self, "Export the compliance matrix", self.host.out_path("matrix_export", Effort=self._effort_name())
                                                  if self.host.effort_path else os.path.join(os.path.dirname(R.M.path), f"{self._effort_name().replace(' ', '_')}_Compliance_Matrix_{datetime.date.today():%Y-%m-%d}.xlsx"), "Excel (*.xlsx)")
            if not path:
                return None
        try:
            res = MD.export(R.M, path, self.d, self._effort_name(), ctx=__import__("skqt.matrixformat", fromlist=["x"]).ctx(self.host))
        except PermissionError:
            self.host.status("A workbook with that name is open in Excel: close it, then export again.")
            return None
        diag.activity("matrix_exported", n=res["rows"])
        try:                                                     # 3.73.0: each export is a version, kept with the effort
            import matrixversions as MV
            MV.record(R.M, path, self.d, self.host.effort_path or "")
            R.M.pending = True
            self.host.changed()
        except OSError:
            diag.swallowed()
        self.host.toast(f"Matrix exported: {res['rows']} rows")
        return res

    def bring_back(self, path=None, merge=False, accept=None, picks=None):
        """3.73.0: an edited export (or another copy's matrix) brought back after the person looks at every change."""
        from .matrixbackview import bring_back
        return bring_back(self, path, merge, accept, picks)

    def bring_in(self, path=None, accept=None):
        """4.366.0: a matrix made outside the app, onto ours or to start from."""
        from .outsidematrixview import bring_in
        return bring_in(self, path, accept)

    def export_package(self, folder=None):
        """Matrix, Response Setup, coverage report and L/M crosswalk in one dated folder."""
        import compliance as C, crosswalk as X
        R = self.host.review
        if R is None:
            return None
        if folder is None:
            folder = QFileDialog.getExistingDirectory(self, "Folder for the compliance package", (self.host.out_path("compliance_package") if self.host.effort_path else "") or os.path.dirname(R.M.path))
            if not folder:
                return None
        try:
            res = MD.export_together(R.M, folder, self.d, self._effort_name(), ctx=__import__("skqt.matrixformat", fromlist=["x"]).ctx(self.host))
            stem = MD.safe_name(self._effort_name().replace(" ", "_"))
            p = os.path.join(res["folder"], f"{stem}_RFP_Coverage.docx")
            C.write_coverage_docx(R.M, p)
            res["files"].append(p)
            p = os.path.join(res["folder"], f"{stem}_LM_Crosswalk.xlsx")
            X.export(R.M, p, self._effort_name())
            res["files"].append(p)
        except PermissionError:
            self.host.status("A file with the same name is open: close it, then export again.")
            return None
        R.M.pending = True                       # the setup export is recorded with the matrix
        self.host.changed()
        diag.activity("compliance_package_exported", files=len(res["files"]))
        self.host.toast(f"Compliance package exported: {len(res['files'])} files")
        return res
