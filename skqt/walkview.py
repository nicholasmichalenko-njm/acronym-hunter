"""Walk notes (4.103.0, N1 of claude/stationkeeper-note-this-direction.md): the list of the notes kept with Note this,
and the one export. Opened from Settings > Help and support, or Ctrl+Shift+I. A note that holds words from the
documents or lists is marked Held and stays out of the export until it is reworded; the words to take out are shown on
this PC only. The export is plain text, shown in full before it is written. The reports Issues and ideas kept (3.9.0)
are brought in as notes the first time the list opens. 4.105.0: a thread is one row, which says how many places it holds."""
import datetime, os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QFileDialog, QHBoxLayout, QHeaderView,
                               QLineEdit, QPlainTextEdit, QTableWidget, QTableWidgetItem, QVBoxLayout)

import diag
import issuelog as IL
import walknotes as WN
from saydate import day as say_day, moment as say_moment
from . import design as D

COLS = ["No.", "Written", "Kind", "Where", "Status", "Line"]


def status_of(note):
    if note.get("held"):
        return "Held: reword it"
    return ("Exported " + say_day(str(note["exported"]))) if note.get("exported") else "Not exported yet"


class WalkNotes(QDialog):
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        self.setWindowTitle("Walk notes")
        self.setMinimumSize(880, 520)
        v = QVBoxLayout(self)
        self.msg = D.label("", "muted"); v.addWidget(self.msg)
        self.table = QTableWidget(0, len(COLS)); self.table.setHorizontalHeaderLabels(COLS)
        self.table.verticalHeader().setVisible(False); self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers); self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.doubleClicked.connect(lambda _i: self.reword())
        v.addWidget(self.table, 1)
        row = QHBoxLayout(); v.addLayout(row)
        self.export_btn = D.button("Export Walk notes...", "primary", lambda: self.preview())
        self.reword_btn = D.button("Reword...", None, lambda: self.reword())
        self.remove_btn = D.button("Remove", "ghost", lambda: self.remove())
        row.addWidget(self.export_btn); row.addWidget(self.reword_btn); row.addStretch(1); row.addWidget(self.remove_btn)
        self.items = []
        self.load(first=True)

    def guard(self):
        return IL.guard_for(self.host, getattr(self.host, "config_dir", None))

    def load(self, first=False):
        try:
            came = WN.bring_in_reports(self.guard()) if first else 0
            self.items = WN.notes()
        except WN.Blocked as e:
            self.items = []
            self.msg.setText(str(e))
            for b in (self.export_btn, self.reword_btn, self.remove_btn):
                b.setEnabled(False)
            return
        self.table.setRowCount(0)
        for p, n in reversed(self.items):
            s = n.get("stamp") or {}
            r = self.table.rowCount(); self.table.insertRow(r)
            place = " > ".join(x for x in (s.get("page_title") or s.get("page"), s.get("tab")) if x)
            if isinstance(n.get("thread"), dict):   # 4.105.0: a thread is one note with several places
                k = len(WN.places(n))
                place = f"Thread, {k} place" + ("" if k == 1 else "s") + (", open" if n["thread"].get("open") else "") + ": " + place
            for c, val in enumerate((str(n["n"]), say_moment(str(s.get("time", ""))), n.get("kind", ""), place,
                                     status_of(n), n.get("text", ""))):
                it = QTableWidgetItem(val); it.setData(Qt.UserRole, p); self.table.setItem(r, c, it)
            if n.get("held"):
                self.table.item(r, 4).setToolTip("Take these out: " + ", ".join(n["held"]))
        held = sum(1 for _p, n in self.items if n.get("held"))
        self.msg.setText(
            ("No notes yet. With Note this turned on, Ctrl+Shift+F on any page keeps one." if not self.items else
             f"{len(self.items)} note" + ("" if len(self.items) == 1 else "s") + " kept on this PC."
             + (f" {held} held until reworded." if held else ""))
            + (f" {came} came from Issues and ideas." if came else ""))
        self.export_btn.setEnabled(bool(self.items))
        from . import notethread as NTH             # 4.105.0: a thread reworded or removed here shows on the strip at once
        NTH.refresh(self.host)

    def selected(self):
        rows = sorted({i.row() for i in self.table.selectedIndexes()})
        return [self.table.item(r, 0).data(Qt.UserRole) for r in rows]

    def reword(self, text=None, kind=None, run=True):
        """Change the selected note's line. With text given (tests) it is kept at once. Returns the note or the dialog."""
        sel = self.selected()
        note = next((n for p, n in self.items if sel and p == sel[0]), None)
        if note is None:
            return None
        if text is None:
            d = QDialog(self); d.setWindowTitle(f"Reword note {note['n']}"); d.setMinimumWidth(640)
            v = QVBoxLayout(d)
            if note.get("held"):
                v.addWidget(D.label("Take these out (they come from your documents or lists): " + ", ".join(note["held"]), "muted"))
            d.line = QLineEdit(note.get("text", "")); d.line.setMaxLength(WN.MAX_LINE); v.addWidget(d.line)
            row = QHBoxLayout(); v.addLayout(row)
            d.kind = QComboBox(); d.kind.addItem("No kind", "")
            for k in WN.KINDS:
                d.kind.addItem(k, k)
            d.kind.setCurrentIndex(max(0, d.kind.findData(note.get("kind", ""))))
            row.addWidget(d.kind); row.addStretch(1)
            row.addWidget(D.button("Keep", "primary", d.accept)); row.addWidget(D.button("Cancel", None, d.reject))
            d.line.returnPressed.connect(d.accept)
            if not run:
                return d
            if d.exec() != QDialog.Accepted:
                return None
            text, kind = d.line.text(), d.kind.currentData()
        try:
            got = WN.reword(sel[0], text, self.guard(), kind)
        except (ValueError, WN.Blocked, OSError) as e:
            self.msg.setText(str(e) if not isinstance(e, OSError) else "The note could not be kept.")
            return None
        self.load()
        if got.get("held"):
            self.msg.setText(f"Note {got['n']} still holds: " + ", ".join(got["held"]) + ".")
        return got

    def remove(self):
        for p in self.selected():
            try:
                WN.remove(p)
            except (OSError, ValueError, WN.Blocked):
                diag.swallowed()
        self.load()

    def preview(self, run=True):
        """The export, shown in full before it is written. Returns the dialog (run=False) or how many notes went out."""
        import app_gui
        d = QDialog(self); d.setWindowTitle("Walk notes: what will be written"); d.setMinimumSize(820, 560)
        v = QVBoxLayout(d)
        d.note = D.label("", "muted"); v.addWidget(d.note)
        d.text = QPlainTextEdit(); d.text.setReadOnly(True); v.addWidget(d.text, 1)
        d.again = QCheckBox("Include notes already exported"); v.addWidget(d.again)
        row = QHBoxLayout(); v.addLayout(row)
        d.save_btn = D.button("Save as text...", "primary", None); row.addWidget(d.save_btn); row.addStretch(1)
        row.addWidget(D.button("Close", None, d.reject))
        d.paths, d.wrote = [], 0

        def fill():
            try:
                text, d.paths, held = WN.walk_text(self.guard(), app_version=app_gui.APP_VERSION, again=d.again.isChecked())
            except WN.Blocked as e:
                text, d.paths, held = "", [], []
                d.note.setText(str(e))
            d.text.setPlainText(text)
            d.save_btn.setEnabled(bool(d.paths))
            d.note.setText(("This is the whole file. Nothing else is written." if d.paths else "No note to export.")
                           + (f" {len(held)} held back until reworded." if held else ""))

        def save(path=None):
            if path is None:
                name = f"Stationkeeper Walk notes {datetime.date.today().isoformat()}.txt"
                path, _ = QFileDialog.getSaveFileName(d, "Save Walk notes", os.path.join(os.path.expanduser("~"), name), "Text (*.txt)")
                if not path:
                    return 0
            try:
                d.wrote = WN.export(path, self.guard(), app_version=app_gui.APP_VERSION, text=d.text.toPlainText(), paths=d.paths)
            except (ValueError, WN.Blocked, OSError) as e:
                d.note.setText(str(e) if not isinstance(e, OSError) else f"Not saved ({type(e).__name__}).")
                return 0
            self.load()
            self.msg.setText(f"{d.wrote} note" + ("" if d.wrote == 1 else "s") + f" written to {os.path.basename(path)}. "
                             "Give the file to a Capture session.")
            d.accept()
            return d.wrote
        d.fill, d.save = fill, save
        d.again.toggled.connect(lambda _on: fill())
        d.save_btn.clicked.connect(lambda: save())
        fill()
        if not run:
            return d
        d.exec()
        return d.wrote


def open_notes(host, run=True):
    d = WalkNotes(host)
    if run:
        d.exec()
    return d
