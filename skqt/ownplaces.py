"""Where the app saves its files in an effort that keeps his own folders (4.376.0, SF-1; decision 214: in a folder with its
own layout nothing is made but the app's data, and it "asks once where a kind of file it saves goes").

once(host, kind)   before a file of that kind is saved: asks the first time, keeps the answer (effortfolders.own_places)
Places(host)       Effort Settings > Where Files Go...: the answers, to change
An effort with the default folders is never asked. Closing the question keeps the effort's folder."""
import os

from PySide6.QtCore import QThread
from PySide6.QtWidgets import QApplication, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QInputDialog, QVBoxLayout

import diag
import docfolders as F
import effortfolders as EF
from . import design as D

KINDS = (("setup", "Response Setup Files"), ("exports", "Exports"), ("redlines", "Redline Copies"), ("copies", "Our Copies of Customer Files"))
HOME = "The Effort's Folder"
ON = not os.environ.get("AH_TEST")                          # a test run is never held by a question (its own test turns it on)


def folders(host):
    class At:                                                # docfolders reads the folders of the effort at this place
        effort_root, all = EF.root(host.effort_path), []
    return [""] + F.places(At)


def ask(host, kind, places):
    """The folder picked or typed; None when the question is closed."""
    shown = [HOME] + places[1:]
    got, ok = QInputDialog.getItem(host, "Where Files Go", f"Folder for {dict(KINDS)[kind]} in {host.effort_name}. Pick one, or type a new name.\n"
                                   "This is asked once. Effort Settings changes it.", shown, 0, True)
    return ("" if got.strip() == HOME else got) if ok else None


def keep(host, kind, place):
    """Remember the folder, made when it is a new one."""
    place = "/".join(x for x in (F.clean(p) for p in (place or "").replace("\\", "/").split("/")) if x)
    if place:
        try:
            os.makedirs(os.path.join(EF.root(host.effort_path), *place.split("/")), exist_ok=True)
        except OSError:
            diag.swallowed(); place = ""
    EF.set_own_place(host.effort_path, kind, place)
    return place


def once(host, kind):
    path = getattr(host, "effort_path", "")
    if QThread.currentThread() is not QApplication.instance().thread():       # a job beside the window never asks
        return
    if not ON or kind not in dict(KINDS) or getattr(host, "ws", None) is None or not EF.own_layout(path) or kind in EF.own_places(path):
        return
    keep(host, kind, ask(host, kind, folders(host)) or "")


class Places(QDialog):
    def __init__(self, host):
        super().__init__(host)
        self.host, self.boxes = host, {}
        self.setWindowTitle("Where Files Go"); self.setMinimumWidth(480)
        v = QVBoxLayout(self); v.addWidget(D.label("The folder each kind of file the app saves goes to. Files saved before stay where they are.", "muted"))
        form = QFormLayout(); v.addLayout(form)
        now, places = EF.own_places(host.effort_path), folders(host)
        self.now = now
        for k, name in KINDS:
            b = self.boxes[k] = QComboBox(); b.setAccessibleName(name)
            for p in places + [x for x in (now.get(k, ""),) if x not in places]:      # a folder moved away is still the answer
                b.addItem(p.replace("/", " / ") or HOME, p)
            b.setCurrentIndex(b.findData(now.get(k, "")))
            form.addRow(name, b)
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel); bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        v.addWidget(bb)

    def accept(self):
        for k, b in self.boxes.items():
            if self.now.get(k) != b.currentData():
                keep(self.host, k, b.currentData())
        super().accept()
