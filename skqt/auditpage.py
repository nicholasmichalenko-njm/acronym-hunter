"""Drafts > Check a Draft (3.17.0; a tab of Drafts since 4.363.0, LU-2): Word, Excel and PowerPoint files checked against every standard that applies to them
(their volume in Production Standards: styles, fonts, tables, captions, the TOC, cross-references, pages, headers and
footers, lists, terms, sheets, slides and graphics), with every finding listed and exported. Read only: each file is
read once into memory; nothing is changed, no copy is made, and a file open on SharePoint is never touched. The list
starts with the newest draft of each volume; Select a Document... adds any other. Make a Fixed Copy (prodfixpage, a
window) shows only while Preview has it on. Rules only (No AI; the optional text-size estimate inside pictures uses the OCR reader
on this PC). Nothing leaves the PC."""
import os
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFileDialog, QHBoxLayout, QHeaderView, QListWidget, QListWidgetItem,
                               QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)
import bgwork
import diag
import effortfolders as EF
import formatlines as FL
import newestdraft as ND
import prodfix as PF
from . import design as D, docpicker
from counted import s as _pl

EXTS = (".docx", ".docm", ".xlsx", ".xlsm", ".pptx", ".pptm")


class AuditPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.results = {}                 # path -> (profile name, Check)
        self._work, self._result, self._progress = None, None, ""
        v = QVBoxLayout(self)
        v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); v.setSpacing(D.SPACE["m"])
        top = D.Card("Files to Check", "The newest draft of each volume, and any file you add. Each is checked against its volume in "
                     "Formatting: every rule that applies to it. Nothing is changed and no copy is made.", key=True,
                     actions=[D.button("Select a Document...", None, lambda: self.add_files(), "Any document on Documents"),
                              D.button("Take Out", "ghost", lambda: self.remove())])
        self.files = QListWidget(); self.files.setSelectionMode(QAbstractItemView.ExtendedSelection); self.files.setMaximumHeight(110)
        top.add(self.files)
        row = QHBoxLayout()
        self.status = D.label("Press Check when the list is right.", "muted"); row.addWidget(self.status, 1)
        self.export_btn = D.button("Export Findings...", None, lambda: self.export(), "Every finding of every file, in one workbook")
        self.run_btn = D.button("Check", "primary", lambda: self.run(), "Check every listed file against its standards")
        self.fix_btn = D.button("Make a Fixed Copy", None, lambda: self.fixed_copy(), "A dated copy of the draft picked, with the fixes you choose; the draft stays as it is")
        self.fix_window = None
        row.addWidget(self.fix_btn); row.addWidget(self.export_btn); row.addWidget(self.run_btn)
        top.body.addLayout(row)
        v.addWidget(top); self.top_card = top
        split = self.split = QSplitter(Qt.Vertical)
        res = D.Card("Results", "One row per file: what each area found. Click a file to see its findings.")
        self.areas = list(PF.AREAS.keys())
        self.table = QTableWidget(0, 3 + len(self.areas))
        self.table.setHorizontalHeaderLabels(["File", "Volume", "Total"] + [PF.AREAS[a] for a in self.areas])
        self.table.verticalHeader().setVisible(False); self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows); self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        for c in range(1, 3 + len(self.areas)):
            self.table.setColumnWidth(c, 64 if c == 2 else 110)
            self.table.horizontalHeaderItem(c).setToolTip(self.table.horizontalHeaderItem(c).text())
        self.table.itemSelectionChanged.connect(self.show_findings)
        self.table.itemSelectionChanged.connect(lambda: self.host.finish_line.soon(False))
        res.add(self.table)
        split.addWidget(res)
        det = D.Card("Findings")
        frow = QHBoxLayout(); frow.addWidget(D.label("Area", "label", wrap=False))
        self.area_f = QComboBox(); self.area_f.addItem("Every area", "")
        for a in self.areas:
            self.area_f.addItem(PF.AREAS[a], a)
        self.area_f.currentIndexChanged.connect(lambda _i: self.show_findings()); frow.addWidget(self.area_f)
        frow.addWidget(D.label("Group by", "label", wrap=False))                       # 3.38.0: findings by production rule
        self.group_f = QComboBox(); self.group_f.addItem("Area", "area"); self.group_f.addItem("Rule", "rule")
        self.group_f.setToolTip("Rule: each production rule (the Rules page) with its findings; checks no rule names come last")
        self.group_f.currentIndexChanged.connect(lambda _i: self.show_findings()); frow.addWidget(self.group_f)
        frow.addStretch(1)
        det.body.addLayout(frow)
        self.found = QTableWidget(0, 5); self.found.setHorizontalHeaderLabels(["Area", "Rule", "What", "Where", "Fix"])
        self.found.verticalHeader().setVisible(False); self.found.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.found.setWordWrap(True)
        self.found.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        for c, w in ((0, 150), (1, 220), (3, 220), (4, 150)):
            self.found.setColumnWidth(c, w)
        det.add(self.found)
        split.addWidget(det); split.setSizes([300, 420])
        v.addWidget(split, 1)
        self.timer = QTimer(self, interval=250, timeout=self.tick)
        self.empty_state()

    # ------------------------------------------------------------------ the files
    def refresh(self):
        if self.host.ws is not None and not self.running():
            self.newer_drafts()
            self.take_carried()
        self.empty_state()

    def take_carried(self):
        """4.338.0 (AD-3, call k): the document he was just working on, listed and picked; nothing is checked."""
        did = docpicker.fresh(self)
        if not did:
            return
        p = next((r.path for r in docpicker.rows_for(self.host, "audit") if r.id == did and r.suggested), "")
        if not p:
            return                                           # 4.363.0 (LU-2): a customer's document does not go along
        self.files.clearSelection(); self.wanted = p
        if p:
            self.add_paths([p])
            i = next((i for i, x in enumerate(self.paths()) if os.path.normcase(x) == os.path.normcase(p)), -1)
            self.files.setCurrentRow(i)

    def newer_drafts(self):
        """4.313.0 (G13): a listed draft gives way to its next draft, and a volume's first draft joins the list. What was
        added or removed by hand is left as it is."""
        ws = self.host.ws
        if getattr(self, "_new_for", None) is not ws:
            if getattr(self, "_new_for", None) is not None and self._new_for.root != ws.root:   # 4.338.0 (AD-3, call k): the effort
                self.files.clear(); self.results = {}; self.wanted = ""; self.fill()            # before keeps its own files
            self._new_for, self._new_seen, self._vols = ws, {}, set()
            if self.files.count():                           # files picked before this effort was opened: only they are checked
                self._vols = {os.path.normcase(p) for p in self.drafts()}
        lib, n = ND.DV._library(ws), 0
        for i in range(self.files.count()):
            it = self.files.item(i)
            p = it.data(Qt.UserRole)
            q = ND.follow(ws, p, self._new_seen, lib)
            if q != p and os.path.normcase(q) not in {os.path.normcase(x) for x in self.paths()}:
                it.setText(os.path.basename(q)); it.setData(Qt.UserRole, q); it.setToolTip(q)
                self.results.pop(p, None); n += 1
        if n:
            self.fill()
        self.add_volumes(quiet=True)
        for p in self.paths():
            ND.follow(ws, p, self._new_seen, lib)

    def fixes_on(self):
        import roleaccess as RA
        return RA.preview_on(self.host.config_dir, "fixcopy")

    def fixed_copy(self, modal=True):
        """Make a Fixed Copy, in a window on the draft picked (4.363.0, LU-2). Off until it is proven: None, and nothing opens."""
        if not self.fixes_on():
            return None
        fx, it = self.host.fixcopy_page, self.files.currentItem()
        p = it.data(Qt.UserRole) if it is not None else self.shown_path()
        if self.fix_window is None:
            from PySide6.QtWidgets import QDialog
            d = self.fix_window = QDialog(self); d.setWindowTitle("Make a Fixed Copy"); d.resize(1180, 800)
            QVBoxLayout(d).addWidget(fx); d.layout().setContentsMargins(0, 0, 0, 0)
        fx._took = docpicker.carried(self.host)              # the draft picked here is the one it opens on
        fx.refresh()
        if p:
            at = next((i for i, x in enumerate(fx.draft_paths()) if os.path.normcase(x) == os.path.normcase(p)), -1)
            fx.files.setCurrentRow(at) if at >= 0 else fx.add_file(p)
        fx.show()
        self.fix_window.show() if not modal or os.environ.get("AH_TEST") else self.fix_window.exec()
        return self.fix_window

    def empty_state(self):
        on = self.fixes_on()
        self.fix_btn.setVisible(on); self.fix_btn.setEnabled(bool(self.files.count())); self.found.setColumnHidden(4, not on)
        self.run_btn.setEnabled(bool(self.files.count()) and not self.running())
        self.export_btn.setEnabled(bool(self.results))
        from .emptyview import blank                       # 4.309.0: no files, the sentence and its button; the lists after an audit
        none = not self.files.count() and not self.results
        blank(self, self.layout(), none, ("No files to check yet", "Each file is checked against its volume's rules. Nothing is changed.",
                                          "Select a Document...", lambda: self.add_files()),
              (self.top_card, self.split))
        self.split.setVisible(bool(self.results))

    def paths(self):
        return [self.files.item(i).data(Qt.UserRole) for i in range(self.files.count())]

    def add_paths(self, paths):
        have = {os.path.normcase(p) for p in self.paths()}
        n = 0
        for p in paths:
            if p.lower().endswith(EXTS) and not os.path.basename(p).startswith("~$") and os.path.normcase(p) not in have:
                it = QListWidgetItem(os.path.basename(p)); it.setData(Qt.UserRole, p); it.setToolTip(p)
                self.files.addItem(it); have.add(os.path.normcase(p)); n += 1
        self.empty_state()
        return n

    def add_volumes(self, quiet=False):
        if not self.host.effort_path:
            if not quiet:
                self.status.setText("Open an effort first, or Select a Document...")
            return 0
        d = EF.folder(self.host.effort_path, "volumes", make=False)   # 4.52.0: looking makes no folder (a program has none)
        if quiet:                                            # 4.313.0 (G13): once each, and never a draft's earlier version
            fresh = getattr(self, "_vols", set())
            paths = [p for p in self.drafts() if os.path.normcase(p) not in fresh]; fresh.update(os.path.normcase(p) for p in paths)
        else:
            paths = [os.path.join(d, f) for f in sorted(os.listdir(d))] if os.path.isdir(d) else []
        n = self.add_paths(paths)
        if not quiet:
            self.status.setText(f"{n} file{_pl(n)} added from the Volumes folder." if n else "No new Word, Excel or PowerPoint files in the Volumes folder.")
        return n

    def drafts(self):
        """The newest draft of each volume, whatever folder it is in (4.363.0, LU-2); in a program, its documents."""
        return [r.path for r in docpicker.newest(self.host, "audit")]

    def add_files(self, paths=None):
        if paths is None and self.host.ws is not None:
            have = {os.path.normcase(p) for p in self.paths()}
            rows = [r for r in docpicker.rows_for(self.host, "audit") if os.path.normcase(r.path) not in have]
            return self.add_paths([r.path for r in docpicker.choose(self, "audit", rows=rows)])
        if paths is None:
            paths, _ = QFileDialog.getOpenFileNames(self, "Files to Check", "", "Word, Excel and PowerPoint (*.docx *.docm *.xlsx *.xlsm *.pptx *.pptm)")
        return self.add_paths(paths or [])

    def remove(self):
        for it in self.files.selectedItems():
            self.results.pop(it.data(Qt.UserRole), None)
            self.files.takeItem(self.files.row(it))
        self.fill()
        self.empty_state()

    # ------------------------------------------------------------------ the audit
    def running(self):
        return self._work is not None and self._work.is_alive()

    def std_for(self, path):
        """The file's standard: the same volume Fix a Copy would use (its deliverable's, the effort type's match, the effort's)."""
        return self.host.fixcopy_page.std_for(path)

    def run(self, wait=False):
        paths = self.paths()
        if not paths or self.running():
            return None
        stds = {}
        for p in paths:
            try:
                stds[p] = self.std_for(p)
            except Exception:  # noqa: BLE001
                diag.swallowed()
        self._result, self._progress = None, ""
        rows = self.customer_rows()                          # 4.299.0 (BD-B): the customer's own format rules
        self._for = (self.host.ws, rows)                      # the effort this audit is for, should another be opened meanwhile
        self.status.setText(f"Checking {len(paths)} file{_pl(len(paths))}...")
        self.run_btn.setEnabled(False)

        def job():
            out = {}
            for k, p in enumerate(paths, 1):
                self._progress = f"Checking {k} of {len(paths)}: {os.path.basename(p)}"
                if p not in stds:
                    continue
                try:
                    out[p] = (stds[p].get("name", ""), PF.check(p, stds[p]))
                except Exception:  # noqa: BLE001
                    diag.swallowed()
                    continue
                try:
                    out[p][1].customer = FL.customer(p, rows, stds[p]) if p.lower().endswith((".docx", ".docm")) else None
                except Exception:  # noqa: BLE001  not checked: the line stays as it was
                    diag.swallowed()
            self._result = out
        self._work = bgwork.start(job, "stationkeeper-audit")
        diag.activity("audit_started", n=len(paths))
        if wait:
            bgwork.wait(self._work)
            return self.tick()
        self.timer.start()
        return None

    def tick(self):
        if self.running():
            self.status.setText(self._progress or "Checking...")
            return None
        self.timer.stop()
        out = self._result or {}
        self._work = None
        self.results.update(out)
        self.note_work(out)
        self.host.finish_line.worked("audit")
        self.fill()
        total = sum(c.count() for _n, c in out.values())
        self.status.setText(f"{len(out)} file{_pl(len(out))} checked: {total} finding{_pl(total)}. Nothing was changed.")
        diag.activity("audit_done", n=len(out), rows=total)
        self.empty_state()
        return out

    def customer_rows(self):
        try:
            return __import__("donefacts").customer_rows(self.host.ws) if self.host.ws is not None else []
        except Exception:  # noqa: BLE001
            diag.swallowed()
            return []

    def shown_path(self):
        """The Word file whose findings show, else the first one listed (Formatting's line is about it)."""
        r, want = self.table.currentRow(), [p for p in self.paths() if p == getattr(self, "wanted", "")]
        mine = [p for p in ([self._rows[r]] if 0 <= r < len(getattr(self, "_rows", [])) else []) + want + self.paths() if p.lower().endswith((".docx", ".docm"))]
        return mine[0] if mine else ""

    def show_file(self, path):
        """4.302.0 (BD-C): the file the board opened, listed and in view."""
        self.add_paths([path])
        self.wanted = next((p for p in self.paths() if os.path.normcase(p) == os.path.normcase(path)), "")
        if self.wanted:
            self.files.setCurrentRow(self.paths().index(self.wanted))
        if self.wanted in getattr(self, "_rows", []):
            self.table.selectRow(self._rows.index(self.wanted))
        else:
            self.table.clearSelection(); self.table.setCurrentItem(None)
        return self.wanted

    def note_work(self, out):
        """4.299.0 (BD-B): what each Word file's Audit found, on Formatting's lines in the effort's work record."""
        ws, rows = getattr(self, "_for", None) or (None, [])
        if ws is None:
            return
        import donefacts as DF
        import workrecord as WR
        rec, me = WR.Record(ws), self.host.finish_line.me()
        for p, (_n, chk) in out.items():
            if p.lower().endswith((".docx", ".docm")):
                try:
                    DF.audited(rec, WR.where(ws, p), chk, getattr(chk, "customer", None), rows, me)
                except Exception:  # noqa: BLE001
                    diag.swallowed()

    def fill(self):
        t = self.table
        t.setRowCount(0)
        self._rows = []
        for p in self.paths():
            if p not in self.results:
                continue
            prof, chk = self.results[p]
            k = t.rowCount(); t.insertRow(k); self._rows.append(p)
            by = chk.by_area()
            unread = bool(chk.error) and not chk.findings
            vals = [os.path.basename(p), prof, "not read" if unread else str(chk.count())] + \
                   ["-" if unread else str(sum(by.get(a, {}).values()) or "") for a in self.areas]
            for c, text in enumerate(vals):
                it = QTableWidgetItem(text); it.setToolTip(chk.error.strip() if chk.error else p)
                if c >= 2 and text not in ("", "0", "-"):
                    it.setForeground(D.color("warn"))
                t.setItem(k, c, it)
        if t.rowCount():
            t.selectRow(0)
        self.show_findings()
        self.host.finish_line.soon(False)

    def show_findings(self):
        r = self.table.currentRow()
        rows = getattr(self, "_rows", [])
        self.found.setRowCount(0)
        if not (0 <= r < len(rows)):
            return 0
        _prof, chk = self.results[rows[r]]
        area = self.area_f.currentData()
        by_rule = getattr(self, "group_f", None) is not None and self.group_f.currentData() == "rule"
        items = [f for f in chk.findings if not (area and f["area"] != area)]
        if by_rule:
            import rulebook as RB
            items.sort(key=lambda f: RB.order_key(PF.rule_label(f["rule"])))
        n, last = 0, None
        for f in items:
            if by_rule:
                lab = PF.rule_label(f["rule"]) or "Checks no rule names"
                if lab != last:
                    last = lab
                    k = self.found.rowCount(); self.found.insertRow(k)
                    import rulebook as RB
                    r = RB.get(self.host.config_dir, lab.split()[-1]) if lab.startswith("Rule ") else None
                    h = QTableWidgetItem(lab + (f"  {r['text']}" if r else ""))
                    fnt = h.font(); fnt.setBold(True); h.setFont(fnt)
                    self.found.setItem(k, 0, h); self.found.setSpan(k, 0, 1, 5)
            k = self.found.rowCount(); self.found.insertRow(k)
            fix = PF.FIX[f["fix"]]["label"] if f["fix"] in PF.FIX else ("Update fields in Word" if f["fix"] == "word_update" else "Review by hand")
            for c, text in enumerate((PF.AREAS.get(f["area"], f["area"]), PF.rule_cell(f), f["what"], f["near"], fix)):
                self.found.setItem(k, c, QTableWidgetItem(str(text)))
            n += 1
        self.found.resizeRowsToContents()
        return n

    def export(self, path=None):
        if not self.results:
            self.status.setText("Press Check first.")
            return ""
        if path is None:
            path, _ = QFileDialog.getSaveFileName(self, "Export the Findings", self.host.out_path("audit"), "Excel (*.xlsx)")
            if not path:
                return ""
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        wb = Workbook()
        ws = wb.active; ws.title = "By file"
        ws.append(["File", "Volume", "Total"] + [PF.AREAS[a] for a in self.areas])
        for p, (prof, chk) in self.results.items():
            by = chk.by_area()
            ws.append([os.path.basename(p), prof, chk.count()] + [sum(by.get(a, {}).values()) for a in self.areas])
        ws2 = wb.create_sheet("Findings")
        on = self.fixes_on()
        ws2.append(["File", "Volume", "Area", "Production rule", "Check", "What", "Where"] + (["Fix"] if on else []))
        for p, (prof, chk) in self.results.items():
            for f in chk.findings:
                ws2.append([os.path.basename(p), prof, PF.AREAS.get(f["area"], f["area"]), PF.rule_label(f["rule"]),
                            f"{f['rule']} {PF.RULE_TEXT.get(f['rule'], '')}", f["what"], f["near"]]
                           + ([PF.FIX[f["fix"]]["label"] if f["fix"] in PF.FIX else
                               ("Update fields in Word" if f["fix"] == "word_update" else "Review by hand")] if on else []))
        for w_ in (ws, ws2):
            for c in w_[1]:
                c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1E3A8A")
            for row in w_.iter_rows(min_row=2):
                for c in row:
                    c.alignment = Alignment(wrap_text=True, vertical="top")
        for col, wd in zip("ABCDEFG", (36, 22, 22, 36, 80, 40, 40)):
            ws2.column_dimensions[col].width = wd
        ws.column_dimensions["A"].width = 36
        wb.save(path)
        diag.activity("audit_exported", n=sum(c.count() for _n, c in self.results.values()))
        self.host.toast("Findings exported")
        return path
