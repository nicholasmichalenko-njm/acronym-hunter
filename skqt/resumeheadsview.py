"""Headings (4.369.0, RP-1, open item 301; Nicholas's card of 2026-12-28, "From your blank resume template"): the headings every
resume should have, one Global list for every effort. Read a Template... fills it from a blank template, on this PC; he ticks,
renames, adds and moves them. The template is only read and no copy of it is kept. resumeheads.py keeps the list (No AI)."""
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractItemView, QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout, QListWidget, QListWidgetItem, QVBoxLayout

import diag
import resumeheads as RH
import resumeread as RR
from . import design as D

SAYS = "The ones ticked are the columns, in this order, in every effort. The template itself is not kept."


class HeadingsDialog(QDialog):
    def __init__(self, host, parent=None):
        super().__init__(parent or host)
        self.host, self.old, self.saved = host, RH.load(host.config_dir), False
        self.setWindowTitle("Resume Headings"); self.resize(520, 520)
        v = QVBoxLayout(self); v.setSpacing(D.SPACE["s"])
        v.addWidget(D.label(SAYS, "muted"))
        self.list = QListWidget(); self.list.setAccessibleName("The headings of a resume"); v.addWidget(self.list, 1)
        self.list.setDragDropMode(QAbstractItemView.InternalMove); self.list.setDefaultDropAction(Qt.MoveAction)
        self.list.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed)
        self.says = D.label("", "muted"); v.addWidget(self.says)
        r = QHBoxLayout(); v.addLayout(r)
        self.b_add = D.button("Add a Heading", None, lambda: self.add(), "A heading the template does not show")
        self.b_up = D.button("Move Up", None, lambda: self.move(-1)); self.b_down = D.button("Move Down", None, lambda: self.move(1))
        self.b_read = D.button("Read a Template...", None, lambda: self.read(), "Fill the list from a blank resume template: Word or PDF")
        for b in (self.b_add, self.b_up, self.b_down, self.b_read):
            r.addWidget(b); b.setAutoDefault(False)
        r.addStretch(1)
        bb = QDialogButtonBox(); self.b_save = bb.addButton("Save", QDialogButtonBox.AcceptRole); bb.addButton(QDialogButtonBox.Cancel)
        bb.accepted.connect(self.save); bb.rejected.connect(self.reject); v.addWidget(bb)
        self.list.itemChanged.connect(lambda _i: self._ready()); self.list.currentRowChanged.connect(lambda _r: self._ready())
        self.fill([(h["name"], True) for h in self.old])

    def _item(self, name, on, hid=""):
        it = QListWidgetItem(name); it.setData(Qt.UserRole, hid)
        it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable | Qt.ItemIsEditable | Qt.ItemIsDragEnabled)
        it.setCheckState(Qt.Checked if on else Qt.Unchecked)
        return it

    def fill(self, rows):
        ids = {RR.norm(n): i for n, i in self._ids()}
        self.list.clear()
        for name, on in rows:
            self.list.addItem(self._item(name, on, ids.get(RR.norm(name), "")))
        self._ready()

    def _ids(self):
        """Each heading's name, as first read and as it stands in the list now, with its id: one given another name keeps it."""
        its = [self.list.item(i) for i in range(self.list.count())]
        return [(h["name"], h["id"]) for h in self.old] + [(it.text(), it.data(Qt.UserRole)) for it in its if it.data(Qt.UserRole)]

    def rows(self):
        return [(self.list.item(i).text(), self.list.item(i).checkState() == Qt.Checked) for i in range(self.list.count())]

    def names(self):
        return [n for n, on in self.rows() if on and RR.norm(n)]

    def _ready(self):
        r = self.list.currentRow()
        self.b_save.setEnabled(bool(self.names()))
        self.b_up.setEnabled(r > 0); self.b_down.setEnabled(0 <= r < self.list.count() - 1)

    def add(self, name=None):
        it = self._item(name or "New heading", True)
        self.list.insertItem(self.list.currentRow() + 1 if self.list.currentRow() >= 0 else self.list.count(), it)
        self.list.setCurrentItem(it)
        if name is None:
            self.list.editItem(it)
        self._ready()

    def move(self, by):
        r = self.list.currentRow()
        if 0 <= r + by < self.list.count():
            it = self.list.takeItem(r); self.list.insertItem(r + by, it); self.list.setCurrentRow(r + by)

    def read(self, path=None):
        """The template's headings into the list: those it surely has ticked; ones already in the list and not in it left unticked."""
        if path is None:
            path, _f = QFileDialog.getOpenFileName(self, "Read a Blank Resume Template", "", "Word and PDF (*.docx *.docm *.dotx *.dotm *.pdf)")
        if not path:
            return False
        try:
            got = RR.headings_in(RR.lines(path))
        except RR.CannotRead as e:
            self.says.setText(f"{os.path.basename(path)}: {e}")
            return False
        if not got:
            self.says.setText(f"No headings were found in {os.path.basename(path)}. Add them by hand.")
            return False
        have = {RR.norm(t) for t, _s in got}
        self.fill(got + [(n, False) for n, _on in self.rows() if RR.norm(n) not in have])
        n = sum(1 for _t, s in got if s)
        self.says.setText(f"{n} heading{'s' if n != 1 else ''} ticked from {os.path.basename(path)}. Untick any that is not a heading of a resume.")
        diag.activity("resume_template_read", n=len(got))
        return True

    def save(self):
        if RH.save(self.host.config_dir, RH.with_ids([{"id": i, "name": n} for n, i in self._ids()], self.names())):
            self.saved = True
            return self.accept()
        self.says.setText("The Global list can't be saved right now, so nothing was changed. Try again in a moment.")


def open_headings(host, parent=None, template=None, run=True):
    """The window. template: a file read into it first. Returns it."""
    d = HeadingsDialog(host, parent)
    if template:
        d.read(template)
    if run:
        d.exec()
        if d.saved:
            shared(host)
    return d


def shared(host):
    __import__("skqt.globalview", fromlist=["x"]).share_now(host)
    diag.activity("resume_headings_saved")
