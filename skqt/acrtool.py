"""Acronym Finder (3.50.0): the acronym scan as a tool in its own window, for the quick jobs that need no effort.

Scan files or a folder (customer documents, your own drafts or submittals, pictures, PDFs); every acronym, abbreviation,
unit and symbol is listed with its meaning and where it was found: the picture or page it is on, every find boxed, or
the passage it is in (foundview). Choose a meaning, type one, mark not a term. Export the list (Word, Excel or CSV):
each term and its meaning, ready to paste into a volume. Check first use in your own Word files: where each acronym
first appears, and whether it is spelled out there.

The window keeps its own list on this PC (<config>\\acronym_tool), apart from every effort; it reopens with the last
scan. Open it from Quick tools, or start the program with --acronyms for this window alone. QF1 (4.145.0): each list is
a job named by its first file; no More menu: Add files..., Paste a picture, Scan again and Customer's lists... on
the left, Check first use... and Export the list... on the right; Add to an effort is on the tab row (EF1, skqt/efforttag.py). Rules and the trained readers only (No AI); nothing leaves the PC."""
import csv
import os

from PySide6.QtWidgets import (QComboBox, QDialog, QFileDialog, QHBoxLayout, QHeaderView, QLabel, QMainWindow, QTableWidget, QTableWidgetItem,
                               QTabWidget, QVBoxLayout, QWidget)

import acrsay as SAY
import diag
from . import design as D

FOLDER = "acronym_tool"
LIST_NAME = "Acronym_Finder_List.xlsx"
_OPEN = []                      # the open tool windows (kept while open)


class ToolHost:
    """What the acronym page needs from a main window, for the tool's own list."""
    def __init__(self, win, config_dir, name=None, root=None):
        import acrlists as AL
        self.win, self.config_dir = win, config_dir
        self.root = root or os.path.join(config_dir, FOLDER)       # root (4.313.0): a check that is not kept has its own
        self.efforts = {}
        self.use(name or AL.last(self.root))

    def use(self, name):
        """3.51.0: open one of the named lists (its own folder: files, results, choices and list)."""
        import acrlists as AL
        import workspace as W
        self.name = name if name in AL.names(self.root) else AL.FIRST
        where = AL.folder(self.root, self.name)
        self.ws = W.Workspace(where, "Acronym Finder" if self.name == AL.FIRST else f"Acronym Finder: {self.name}")
        self.effort_path = os.path.join(where, LIST_NAME)
        AL.remember(self.root, self.name)

    def status(self, text):
        self.win.statusBar().showMessage(str(text), 12000)

    def toast(self, text):
        self.status(text)

    def out_path(self, name):
        base = os.path.join(os.path.expanduser("~"), "Documents")
        return os.path.join(base if os.path.isdir(base) else os.path.expanduser("~"), f"{name}.csv")


def list_rows(session, terms=None):
    """[(term, meaning)] for the list to export: every term found that is not excluded, not rejected, not a plural or
    form (tied to its term) and not on the omit list; sorted as the list shows them. 4.56.0: a term marked Later stays out
    until it is decided."""
    later = __import__("acrlater").marks(session)
    out = []
    for t, d in session.results.items():
        if terms is not None and t not in terms:
            continue
        if d.get("excluded") or d.get("known") or d.get("plural_of") or d.get("form_of") or d.get("gone") or d.get("file_error"):
            continue
        if (d.get("effort") or "") == "Not a term" or t.startswith("[") or t in later:
            continue
        meaning = d.get("selected_definition") or ""
        if meaning == "Keep All Possibilities":
            meaning = "; ".join(x for x in d.get("definitions", []) if x)
        out.append((t, meaning))
    return sorted(out, key=lambda r: r[0].casefold())


def export_list(rows, path):
    """Writes the list: .docx (a two-column table), .xlsx or .csv. Returns the number of rows."""
    low = path.lower()
    if low.endswith(".docx"):
        import volcheck as V
        V.write_docx(rows, path)
    elif low.endswith(".xlsx"):
        import openpyxl
        from openpyxl.styles import Font
        wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Acronyms"
        ws.append(["Acronym", "Meaning"])
        for c in ws[1]:
            c.font = Font(bold=True)
        for r in rows:
            ws.append(list(r))
        ws.column_dimensions["A"].width = 18; ws.column_dimensions["B"].width = 70
        wb.save(path)
    else:
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f); w.writerow(["Acronym", "Meaning"]); w.writerows(rows)
    return len(rows)


class AcronymToolWindow(QMainWindow):
    HOST = ToolHost

    def __init__(self, config_dir):
        super().__init__()
        self.setWindowTitle("Acronym Finder - Stationkeeper")
        self.resize(1440, 900)
        self.host = self.HOST(self, config_dir)
        from .acronympage import AcronymPage
        root = QWidget(); v = QVBoxLayout(root); v.setContentsMargins(D.SPACE["m"], D.SPACE["m"], D.SPACE["m"], D.SPACE["m"])
        # QF1 (4.145.0; Nicholas 2026-12-07 07:22 MT: "I also just don't want a 'More' menu"): the title row names the
        # job; under it, what goes in on the left and what comes out on the right. Seven commands, none hidden
        top = QHBoxLayout(); v.addLayout(top)
        self.head = D.label("Acronym Finder", "title", wrap=False); top.addWidget(self.head)
        top.addSpacing(D.SPACE["l"])
        self.job_word = D.label("Job", "label"); top.addWidget(self.job_word)
        self.pick = QComboBox(); self.pick.setMinimumWidth(260)
        self.pick.setToolTip("Each job is named by the first file it read. Save a job to an effort and it leaves this list")
        self.pick.activated.connect(lambda i: self.picked_job(i))
        top.addWidget(self.pick)
        top.addStretch(1)
        from .commandbar import CommandBar
        row = QHBoxLayout(); v.addLayout(row)
        self.inbar = CommandBar(self); row.addWidget(self.inbar)
        self.b_add = self.inbar.add("Add files...", lambda: self.add_files(), "Read more files into this job, with the files already read")
        self.b_paste = self.inbar.add("Paste a picture", lambda: self.paste(), "A screenshot or a copied figure "
                                      "(Ctrl+V): read into this job, with the files already read")
        self.b_again = self.inbar.add("Scan again", lambda: self.page.scan_again(), "Read this job's files again: new choices, "
                                      "rules and meanings apply")
        self.b_cust = self.inbar.add("Customer's lists...", lambda: self.page.client_lists(), "The customer's own "
                                     "acronym lists: their terms are found and their meanings come first")
        from .acrcommentsbox import box as comments_box    # 4.215.0 (CM1): one setting with the effort's Decide
        self.comments_box = comments_box(lambda: self.page, lambda: self.page.scan_again())
        row.addWidget(self.comments_box)
        row.addStretch(1)
        self.outbar = CommandBar(self); row.addWidget(self.outbar)
        self.b_first = self.outbar.add("Check first use...", lambda: self.first_use(), "Your own Word files, in order: where "
                                       "each acronym first appears and whether it is spelled out there. In an effort: Acronyms > Our drafts > "
                                       "First use..., each answer kept for the next draft")
        self.b_export = self.outbar.primary("Export the list...", lambda: self.export(), "Each term and its meaning: Word "
                                            "(a two-column table), Excel or CSV")
        self.page = AcronymPage(self.host)
        self.page.tool_mode()
        self.page.bar.setVisible(False)                     # QF1: the window's two bars hold every command; no More
        from .acrlayout import DBDIFF                       # QF5: in the Finder the database line is a Show choice
        self.page.show_box.insertItem(self.page.show_box.count() - 1, f"Show: {DBDIFF}", DBDIFF)
        self.tabs = QTabWidget(); self.tabs.setDocumentMode(True)     # QF2: Changes appears beside the list after a new version
        self.tabs.addTab(self.page, "The list"); self.changes_tab = None
        __import__("skqt.efforttag", fromlist=["x"]).install(self)      # 4.168.2 (EF1): Not in an effort, Add to an effort
        v.addWidget(self.tabs, 1)
        self.page.finder_add = lambda got: self.add_files(got)      # Ctrl+V asks the same question
        self.page.after_scan = self.fill_lists                      # 4.169.1: Job and the tab row name the file once it is read
        self.setCentralWidget(root)
        self.page.load()
        self.fill_lists()
        from . import finderjobs as FJ
        FJ.show(self)
        diag.activity("acronym_tool_opened")

    # ---- jobs (3.51.0 named lists; QF1 4.145.0: each named by its first file)
    REMOVE = "Remove this job..."

    def fill_lists(self):
        import acrlists as AL
        self.pick.blockSignals(True)
        self.pick.clear()
        for n in AL.names(self.host.root):
            self.pick.addItem(AL.job_label(self.host.root, n), n)
        self.pick.insertSeparator(self.pick.count())
        self.pick.addItem(self.REMOVE, None)
        self.pick.setCurrentIndex(max(0, self.pick.findData(self.host.name)))
        self.pick.blockSignals(False)
        self.setWindowTitle(f"Acronym Finder: {self.job()} - Stationkeeper")
        self.effort_tag.refresh()                          # 4.169.1: the tab row names the job's file

    def job(self):
        import acrlists as AL
        return AL.job_label(self.host.root, self.host.name)

    def picked_job(self, i):
        name = self.pick.itemData(i)
        if self.pick.itemText(i) == self.REMOVE:
            self.remove_job()
        elif name:
            self.open_list(name)
        self.fill_lists()

    def open_list(self, name):
        if self.page.worker is not None:
            self.host.status("Wait for the scan to finish, or stop it, then open another job.")
            self.fill_lists()
            return False
        if self.page.session is not None:
            self.page.session.save()
        self.host.use(name)
        self.page.load()
        self.fill_lists()
        __import__("skqt.finderjobs", fromlist=["x"]).show(self)
        self.host.status(f"Opened {self.job()}.")
        return True

    def make_list(self, name):
        """Another job beside this one (its own files, results and choices); opened. Returns its folder name or ''."""
        import acrlists as AL
        n = AL.create(self.host.root, name)
        if not n:
            self.host.status("That name is empty or already used.")
            return ""
        self.open_list(n)
        return n

    def remove_job(self, sure=None):
        """Remove this job: its finds and decisions leave this PC (the files it read are untouched). sure (tests)."""
        import acrlists as AL
        if self.page.worker is not None:
            self.host.status("Wait for the scan to finish, or stop it, then remove the job.")
            return False
        job = self.job()
        if sure is None:
            from PySide6.QtWidgets import QMessageBox
            sure = QMessageBox.question(self, "Remove this job", f"Remove {job}? Its finds and decisions leave this PC. "
                                        "The files it read are untouched.") == QMessageBox.Yes
        if not sure:
            return False
        name = self.host.name
        if name == AL.FIRST:
            self.clear_job()
        else:
            self.page.session = None
            AL.remove(self.host.root, name)
            self.host.use(AL.last(self.host.root))
            self.page.load()
        self.fill_lists()
        __import__("skqt.finderjobs", fromlist=["x"]).show(self)
        self.host.status(f"{job} removed.")
        diag.activity("acronym_tool_job_removed")
        return True

    def add_files(self, more=None, answer=None):
        """Read more files into this job; when it already read some, QF2's one question first (answer: tests)."""
        import app_gui as A
        from . import finderjobs as FJ
        if more is None:
            exts = " ".join("*" + e for e in sorted(A.SUPPORTED_EXTS))
            more, _ = QFileDialog.getOpenFileNames(self, "Add files to this job", "", f"Documents and pictures ({exts})")
            if not more:
                return None
        return FJ.add(self, list(more), answer)

    def version_done(self, _rec=None):
        """QF2: after a new version was read, compare it with the one before (finderjobs.version). On the window's
        thread: a slot with no receiver ran on the scan's own thread, where Windows never showed the Changes tab."""
        rec, self.pending_version = getattr(self, "pending_version", None), None
        return __import__("skqt.finderjobs", fromlist=["x"]).compared(self, rec) if rec else None

    def paste(self, answer=None, image=None, mime=None):
        """Paste a picture (Ctrl+V too): the same question as Add files..."""
        from .acrextras import clipboard_pictures
        got = clipboard_pictures(self.page, mime=mime, image=image)
        if not got:
            self.host.status("Nothing to paste: copy a picture or take a screenshot first.")
            return None
        diag.activity("acronym_picture_pasted", n=len(got))
        return self.add_files(got, answer)

    def closeEvent(self, e):
        if self in _OPEN:
            _OPEN.remove(self)
        super().closeEvent(e)

    # ---- the list
    def export(self, path=None):
        s = self.page.session
        rows = list_rows(s) if s is not None else []
        if not rows:
            self.host.status("Nothing to export yet: scan files first.")
            return None
        if path is None:
            path, _ = QFileDialog.getSaveFileName(self, "Export the acronym list", self.host.out_path("Acronym_List")[:-4] + ".docx",
                                                  "Word table (*.docx);;Excel (*.xlsx);;CSV (*.csv)")
            if not path:
                return None
        try:
            n = export_list([(t, SAY.definition(m)) for t, m in rows], path)    # 4.46.0: placeholders in the page's words
        except PermissionError:
            self.host.status("That file is open. Close it, then export again.")
            return None
        diag.activity("acronym_tool_exported", n=n)
        self.host.status(f"{n} terms exported to {path}")
        return path

    def move_to_effort(self, answer=None):
        """QF1: Save to an effort, now Add to an effort on the tab row (EF1) (4.95.0 (UX decision 114): the documents, the finds and the decisions of this list into an effort, whose
        Acronyms page then opens on them. answer (tests): see acrtoeffort.ask_move. Returns the effort's name, or None."""
        from .acrtoeffort import ask_move
        return ask_move(self, answer)

    def clear_job(self):
        __import__("acrversions").clear(self.host.ws.root)
        s = self.page.session
        if s is None:
            return False
        s.results, s.manual_items, s.scanned_paths, s.last_scan = {}, {}, {}, None
        s.save()
        if s.effort is not None:
            for t in list(s.effort.rows):
                s.effort.remove(t)
            s._save_effort_list(backup=False)
        self.page.fill()
        return True

    # ---- first use in your own Word files
    def first_use(self, paths=None, run=True):
        """Scans your Word files in order and shows first use for each acronym. Returns the report (or None)."""
        s = self.page.session
        if s is None:
            return None
        if paths is None:
            paths, _ = QFileDialog.getOpenFileNames(self, "Check first use: your Word files (in submission order)", "", "Word (*.docx)")
            if not paths:
                return None
        self.host.status("Reading your files for first use...")
        try:
            report = s.qa_check(paths, lambda m: None)
        except Exception as e:  # noqa: BLE001
            diag.swallowed()
            self.host.status(f"First use could not be checked ({type(e).__name__}).")
            return None
        if report is None:
            self.host.status("First use needs Word files (.docx) with different names.")
            return None
        report["tables"] = table_checks(s, paths)          # 3.88.0: each volume's own Acronyms table against the list
        self.page.fill()
        if run:
            FirstUseDialog(self, report).exec()
        return report


def table_checks(session, paths):
    """3.88.0 (decision 7): each volume's own Acronyms table against what its text uses: listed but not used, used but
    not listed (from the effort's list)."""
    import acrdrafts as AD
    listed = [t for t, d in session.results.items() if d.get("effort") == "In the list"]
    out = []
    for p in paths:
        try:
            r = AD.table_check(p, listed)
        except Exception:  # noqa: BLE001  a file that cannot be read is left out of this tab
            diag.swallowed()
            continue
        for t in r["listed_not_used"]:
            out.append({"volume": os.path.basename(p), "term": t, "state": "In its Acronyms table, not used in its text"})
        for t in r["used_not_listed"]:
            out.append({"volume": os.path.basename(p), "term": t, "state": "Used in its text, not in its Acronyms table"})
        if not r["table"]:
            out.append({"volume": os.path.basename(p), "term": "", "state": "No Acronyms table found in this file"})
    return out


class FirstUseDialog(QDialog):
    COLS = (("check", "Check"), ("volume", "File"), ("term", "Acronym"), ("state", "Result"), ("loc", "First use in text"),
            ("written", "Written as"), ("in_figures", "In figures or tables"), ("also_defined", "Also defined at"))

    def __init__(self, parent, report):
        super().__init__(parent)
        import volcheck as V
        self.report = report
        self.setWindowTitle("First use"); self.resize(1200, 700)
        v = QVBoxLayout(self)
        s = report.get("summary", {})
        c = s.get("checks", {})
        v.addWidget(D.label(f"{c.get(V.BAD, 0)} to fix, {c.get(V.WARN, 0)} to check, {c.get(V.OK, 0)} OK. First use "
                            f"{V.RULE_SHORT.get(s.get('rule'), s.get('rule', ''))}. Order: " + "  >  ".join(report.get("volumes", [])), "muted"))
        tabs = QTabWidget(); v.addWidget(tabs, 1)
        rows = report.get("first_use", [])
        t = QTableWidget(len(rows), len(self.COLS)); t.setHorizontalHeaderLabels([h for _k, h in self.COLS])
        t.verticalHeader().setVisible(False); t.setEditTriggers(QTableWidget.NoEditTriggers)
        t.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        for r, row in enumerate(rows):
            for c_, (k, _h) in enumerate(self.COLS):
                val = V.CHECK_MARKS.get(row.get("level"), "") if k == "check" else str(row.get(k) or "")
                it = QTableWidgetItem(val); it.setToolTip(val)
                if k == "check":
                    it.setForeground(D.color({V.BAD: "crit", V.WARN: "warn", V.OK: "ok"}.get(row.get("level"), "muted")))
                t.setItem(r, c_, it)
        tabs.addTab(t, f"First use ({len(rows)})")
        miss = report.get("missing", [])
        mt = QTableWidget(len(miss), 3); mt.setHorizontalHeaderLabels(["Term", "Files", "First found at"])
        mt.verticalHeader().setVisible(False); mt.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        for r, row in enumerate(miss):
            for c_, k in enumerate(("term", "volumes", "loc")):
                mt.setItem(r, c_, QTableWidgetItem(str(row.get(k) or "")))
        tabs.addTab(mt, f"Not in the list ({len(miss)})")
        tb = report.get("tables", [])                          # 3.88.0
        tt = QTableWidget(len(tb), 3); tt.setHorizontalHeaderLabels(["File", "Acronym", "Its Acronyms table"])
        tt.verticalHeader().setVisible(False); tt.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        for r, row in enumerate(tb):
            for c_, k in enumerate(("volume", "term", "state")):
                tt.setItem(r, c_, QTableWidgetItem(str(row.get(k) or "")))
        tabs.addTab(tt, f"Each volume's Acronyms table ({len(tb)})")
        self.tables_tab = tt
        self.table = t
        br = QHBoxLayout(); v.addLayout(br)
        br.addWidget(QLabel("")); br.addStretch(1)
        br.addWidget(D.button("Export the report...", None, lambda: self.export()))
        br.addWidget(D.button("Close", "ghost", self.accept))

    def export(self, path=None):
        import volcheck as V
        if path is None:
            path, _ = QFileDialog.getSaveFileName(self, "First use report", os.path.join(os.path.expanduser("~"), "First_Use.xlsx"), "Excel (*.xlsx)")
            if not path:
                return None
        V.write_excel(self.report, path, "Acronym Finder")
        return path


def open_tool(config_dir):
    """Opens the Acronym Finder window (or brings the open one forward). Returns it."""
    for w in _OPEN:
        w.show(); w.raise_(); w.activateWindow()
        return w
    w = AcronymToolWindow(config_dir)
    _OPEN.append(w)
    w.show()
    return w
