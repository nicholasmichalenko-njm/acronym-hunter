"""Graphics Review takes its pictures from Documents (4.338.0; step AD-3 of claude/stationkeeper-documents-hub-direction.md,
call l: "In Graphics Review the list offers the pictures on Documents and the pictures inside a document; uploading from
the PC stays").

The plus opens Select a Document: the pictures first, then the Word and PowerPoint files that can hold some. A picture comes
in as it is. For a document a second window shows the pictures inside it, each with a box. Add a File From This PC... is the
upload there was. The document is only read, and no words are read from its pictures.

install(win, host)                       the review window's plus asks this first
take(win, host, rows, inside=None)       bring the rows in. inside (tests): which of a document's pictures
Plain Qt; rules only (No AI); nothing leaves the PC."""
import os
import re
import shutil
import tempfile

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QListWidget, QListWidgetItem, QVBoxLayout

import diag
import docchoice as DC
from . import design as D, docpicker as DP

LINE = "Tick pictures, or documents that have pictures inside. You then pick which of a document's pictures to review."


class Inside(QDialog):
    """The pictures inside one document, each with a box."""

    def __init__(self, parent, name, found):
        super().__init__(parent)
        self.setWindowTitle(f"Pictures in {name}"); self.setMinimumSize(560, 420)
        self.found = found
        v = QVBoxLayout(self)
        v.addWidget(D.label("Tick the pictures to review.", "muted"))
        self.list = QListWidget(); self.list.setIconSize(QSize(120, 80)); v.addWidget(self.list, 1)
        for f in found:
            pm = QPixmap(); pm.loadFromData(f["data"])
            it = QListWidgetItem(QIcon(pm.scaled(120, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation)) if not pm.isNull() else QIcon(), f["label"])
            it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable); it.setCheckState(Qt.Unchecked)
            self.list.addItem(it)
        bb = QDialogButtonBox()
        self.go = bb.addButton("Add", QDialogButtonBox.AcceptRole); bb.addButton(QDialogButtonBox.Cancel)
        self.go.setEnabled(False)
        self.list.itemChanged.connect(lambda _i: self.go.setEnabled(bool(self.picked())))
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); v.addWidget(bb)

    def picked(self):
        return [f for i, f in enumerate(self.found) if self.list.item(i).checkState() == Qt.Checked]


def _ask_inside(win, name, found):
    dlg = Inside(win, name, found)
    return dlg.picked() if dlg.exec() == QDialog.Accepted else []


def take(win, host, rows, inside=None):
    """Bring the rows in. Returns how many pictures came in."""
    import draftfigs
    n0, none = len(win.st["pics"]), []
    hold = tempfile.mkdtemp(prefix="sk_pics_")               # a document's pictures, only until the review has its own copies
    try:
        paths = []
        for r in rows:
            if r.path.lower().endswith(DC.PICTURES):
                paths.append(r.path); continue
            try:
                found = draftfigs.pictures(r.path)
            except Exception:  # noqa: BLE001  a file that cannot be opened holds no pictures to show
                diag.swallowed(); found = []
            if not found:
                none.append(r.name); continue
            for i, f in enumerate(inside(found) if inside else _ask_inside(win, r.name, found)):
                sub = os.path.join(hold, str(len(paths)) + "_" + str(i)); os.makedirs(sub)
                p = os.path.join(sub, re.sub(r'[\\/:*?"<>|]+', " ", f"{r.name}, {f['label']}")[:120].strip() + f["ext"])
                with open(p, "wb") as o:
                    o.write(f["data"])
                paths.append(p)
        if paths:
            win.upload(paths)
    finally:
        shutil.rmtree(hold, ignore_errors=True)
    if none:
        host.status("No pictures were found in " + ", ".join(none) + ".")
    diag.activity("graphics_review_from_documents", n=len(win.st["pics"]) - n0)
    return len(win.st["pics"]) - n0


def install(win, host):
    def pick():
        rows = DC.rows(host.ws, "graphics")
        if not rows:
            return False                                     # nothing on Documents to offer: the upload from the PC opens
        page = host.graphicsreview_page
        dlg = DP.Window(page, [("Pictures on Documents", [r for r in rows if r.suggested]),
                               ("Documents that can have pictures inside", [r for r in rows if not r.suggested])],
                        DP.carried(host), True, "Add", LINE)
        ok = dlg.exec() == QDialog.Accepted
        if dlg.adding:
            return False
        if ok:
            take(win, host, dlg.picked())
        return True
    win.picker = pick
