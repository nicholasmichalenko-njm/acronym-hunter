"""The Training Library, opened from Settings (TL1, 4.272.0; reader training direction, "Training library in Stationkeeper", his card
answers of 2026-12-21 09:00 to 09:11 MT). One job: see and tidy the picture lines that will teach the reader, from every
effort on this PC and from none. The top line: lines in the library, lines waiting to be taught, the lines the reader
in use was taught from and its last score. The list: the line's picture, what was read, the right text, where it came
from, its kind, its date and whether it is taught yet. Act on the row: Fix the text, Remove. One main button, Start a
session (TL2, skqt/trainsessview); More: Add pictures..., Send to the trainer... (TL3). For Production and the proposal
manager (roleaccess); the SCIF build leaves this page out (scifbuild.LEFT_OUT). Rules only; nothing leaves the PC."""
import os

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QHBoxLayout, QHeaderView, QInputDialog, QMenu, QMessageBox,
                               QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

import diag
import trainlib as TL
from . import design as D
from .commandbar import CommandBar
from counted import s as _pl
from saydate import day as say_day

COLS = ("Picture", "Read", "Right text", "From", "Kind", "Date", "Taught yet")


class TrainingLibraryPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.lines = []
        self.left_out = []
        self.setAcceptDrops(True)
        v = QVBoxLayout(self)
        v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"])
        v.setSpacing(D.SPACE["m"])
        self.stack = QStackedWidget(); v.addWidget(self.stack, 1)
        self.list_view = QWidget(); lv = QVBoxLayout(self.list_view); lv.setContentsMargins(0, 0, 0, 0)
        lv.setSpacing(D.SPACE["m"])
        top = QHBoxLayout(); lv.addLayout(top)
        self.p_lines = D.Pill("0 lines", "accent")
        self.p_wait = D.Pill("0 waiting to be taught", "muted")
        self.p_reader = D.Pill("Reader: Google's English", "muted")
        self.p_score = D.Pill("Last score: not measured here", "muted")
        for p in (self.p_lines, self.p_wait, self.p_reader, self.p_score):
            top.addWidget(p)
        top.addStretch(1)
        self.bar = CommandBar(); lv.addWidget(self.bar)
        self.b_fix = self.bar.add("Fix the text...", lambda: self.fix(), "Type the right text of the line picked")
        self.b_remove = self.bar.add("Remove", lambda: self.remove(), "Take the line picked out of the library")
        self.bar.more("Add pictures...", lambda: self.add_pictures(), "Pictures or PDFs not in an effort, read in a session")
        self.bar.more("Send to the trainer...", lambda: self.send(), "One file for the person who trains the reader")
        self.bar.primary("Start a session", lambda: self.start_session(),
                         "Correct the lines the reader is least sure of, from files or efforts")
        self.table = QTableWidget(0, len(COLS)); self.table.setHorizontalHeaderLabels(COLS)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setIconSize(QSize(220, 40))
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Fixed); self.table.setColumnWidth(0, 230)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._menu)
        self.table.itemSelectionChanged.connect(self._sel)
        self.table.doubleClicked.connect(lambda _i: self.fix())
        lv.addWidget(self.table, 1)
        self.empty = D.EmptyState("No lines yet", "Lines come from the fixes made on the Acronyms page of your efforts, "
                                  "and from sessions. Start a session to correct what the reader is least sure of.",
                                  "Start a session", lambda: self.start_session())
        lv.addWidget(self.empty, 1)
        from .onebutton import gives_way
        gives_way(self.bar.main, self.empty, hide=True)
        self.note = D.label("", "muted"); lv.addWidget(self.note)
        self.stack.addWidget(self.list_view)
        from .trainsessview import SessionView
        self.session = SessionView(self); self.stack.addWidget(self.session)

    # ------------------------------------------------------------ reading
    def _dirs(self):
        import app_gui as A
        return A.CONFIG_DIR, getattr(A, "DATA_DIR", A.BASE_DIR)

    def refresh(self):
        if self.stack.currentWidget() is self.session:
            self.session.show_next()
            return
        if not TL.ok():
            self.lines = []
            self._fill()
            self.note.setText("SCIF-ready: Stationkeeper keeps no training data.")
            return
        cfg, data = self._dirs()
        srcs, self.left_out = TL.sources(self.host.efforts, data)
        self.lines = TL.rows(srcs, TL.sent_ids(cfg), TL.trainer_ids(data))
        self._fill()
        c = TL.counts(self.lines)
        self.p_lines.setText(f"{c['lines']} line{_pl(c['lines'])} in the library")
        self.p_wait.setText(f"{c['waiting']} waiting to be taught"); self.p_wait.set_tone("warn" if c["waiting"] else "muted")
        st = TL.reader_state(cfg, data)
        self.p_reader.setText(f"Reader in use: taught from {st['lines']} line{_pl(st['lines'])}" if st["lines"] else
                              (f"Reader in use: shared version {st['version']}" if st["version"] else "Reader in use: Google's English"))
        self.p_score.setText(f"Last score: {st['score']:g}% of words right" if st["score"] is not None else
                             "Last score: measured where the reader is taught")
        self.note.setText(("Left out (sensitivity not set or above CUI): " + ", ".join(self.left_out[:6])
                           + (" ..." if len(self.left_out) > 6 else "")) if self.left_out else "")
        if self.session.resumable():
            self.bar.main.setText("Pick up the session")
        else:
            self.bar.main.setText("Start a session")

    def _fill(self):
        self.table.setRowCount(0)
        for r in self.lines:
            k = self.table.rowCount(); self.table.insertRow(k)
            it = QTableWidgetItem("")
            pm = QPixmap(r["crop"])
            if not pm.isNull():
                it.setIcon(QIcon(pm.scaled(220, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation)))
            it.setData(Qt.UserRole, r["id"])
            self.table.setItem(k, 0, it)
            for c, x in enumerate((r["read"], r["right"], r["from"], TL.KIND_WORDS.get(r["kind"], r["kind"]),
                                   say_day(r["when"]), r["taught"]), start=1):
                self.table.setItem(k, c, QTableWidgetItem(x))
            self.table.setRowHeight(k, 46)
        has = bool(self.lines)
        self.table.setVisible(has); self.empty.setVisible(not has)
        self._sel()

    def _sel(self):
        on = self.current() is not None
        self.b_fix.setEnabled(on); self.b_remove.setEnabled(on)

    def current(self):
        k = self.table.currentRow()
        if k < 0 or not self.table.selectedItems():
            return None
        sid = self.table.item(k, 0).data(Qt.UserRole)
        return next((r for r in self.lines if r["id"] == sid), None)

    def select(self, sid):
        for k in range(self.table.rowCount()):
            if self.table.item(k, 0).data(Qt.UserRole) == sid:
                self.table.selectRow(k)
                return True
        return False

    def _menu(self, pos):
        if self.current() is None:
            return
        m = QMenu(self)
        m.addAction("Fix the text...", lambda: self.fix())
        m.addAction("Remove", lambda: self.remove())
        m.exec(self.table.viewport().mapToGlobal(pos))

    # ------------------------------------------------------------ acting on the row
    def fix(self, text=None):
        r = self.current()
        if r is None:
            return None
        if text is None:
            text, ok = QInputDialog.getText(self, "Fix the text", "The right text of this line:", text=r["right"] or r["read"])
            if not ok:
                return None
        got = TL.fix(r, text)
        if got is None:
            self.host.status("Type the text the picture shows.")
            return None
        diag.activity("training_line_fixed")
        self.refresh(); self.select(r["id"])
        self.host.toast("Line fixed")
        return got

    def remove(self, ask=True):
        r = self.current()
        if r is None:
            return False
        if ask and QMessageBox.question(self, "Remove the line", "Take this line out of the library? Its picture is "
                                        "deleted from " + ("this PC's Training library." if r["from"] == TL.LOOSE else
                                                           f"the effort {r['from']}."),
                                        QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel) != QMessageBox.Yes:
            return False
        ok = TL.remove(r)
        diag.activity("training_line_removed")
        self.refresh()
        if ok:
            self.host.toast("Line removed")
        return ok

    # ------------------------------------------------------------ sessions and sending
    def start_session(self, files=None, efforts=None, level=None):
        return self.session.begin(files, efforts, level)

    def add_pictures(self, files=None, level=None):
        if files is None:
            from PySide6.QtWidgets import QFileDialog
            import trainsession as TS
            files, _ = QFileDialog.getOpenFileNames(self, "Pictures or PDFs to read in a session", "",
                                                    "Pictures and documents (" + " ".join("*" + e for e in TS.TAKES) + ")")
            if not files:
                return None
        return self.session.begin(list(files), [], level)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        import trainsession as TS
        files = [u.toLocalFile() for u in e.mimeData().urls()
                 if os.path.splitext(u.toLocalFile())[1].lower() in TS.TAKES]
        if files:
            self.add_pictures(files)

    def send(self, out=None, areas=None, everything=False, text=False, acknowledged=None):
        """TL3: the training data file, made here (what Send training data... in Settings made)."""
        from . import trainsend
        return trainsend.send(self, out, areas, everything, text, acknowledged)
