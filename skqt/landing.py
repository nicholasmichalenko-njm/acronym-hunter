"""The Overview's landing and the doors' row (4.52.0; decisions 7, 80, 8). With nothing open the Overview shows a place to
drop a document, the three doors as cards of one size (Acronyms, Shred to setup, Check a document) and one quiet row
(Efforts and Programs once an effort or a program exists; 4.158.0: All tools went with Quick tools); nothing else. 4.294.0 (PB-A; his card "Menu top and empty Overview"):
Start an effort and Start a program, of equal weight, stand over the drop box. With something open
the doors stay as one compact row under the board (DoorRow): a small place to drop a document and the doors of that
kind of home.
A drop or a door asks which door and where in one step (doorsview). Rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

import doors as DR
from . import design as D
from .adaptive import FlowLayout
from .navrail import ClickFrame
from .toolshome import DropZone


def _files(e):
    return [os.path.normpath(u.toLocalFile()) for u in e.mimeData().urls() if u.isLocalFile() and os.path.isfile(u.toLocalFile())]


def _views():
    from . import doorsview
    return doorsview


class DoorCard(ClickFrame):
    """A door: its name and its one line. A click chooses a file for it; a file dropped on it goes through it."""

    def __init__(self, host, door):
        super().__init__("doorCard")
        self.host, self.door = host, door
        self.setAcceptDrops(True); self.setFocusPolicy(Qt.StrongFocus)
        self.setFixedWidth(300); self.setMinimumHeight(110)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Preferred)
        D.themed(self, lambda t: f"QFrame#doorCard{{background:{t['surface']};border:1px solid {t['border']};border-radius:10px;}}"
                                 f"QFrame#doorCard:hover, QFrame#doorCard:focus{{border-color:{t['accent']};}}"
                                 "QFrame#doorCard QLabel{background:transparent;}")
        v = QVBoxLayout(self); v.setContentsMargins(D.SPACE["m"], D.SPACE["m"], D.SPACE["m"], D.SPACE["m"]); v.setSpacing(6)
        self.name = D.label(DR.NAMES[door], "title", wrap=False); v.addWidget(self.name)
        self.what = D.label(DR.WHAT[door], "muted"); v.addWidget(self.what)
        v.addStretch(1)
        for x in (self.name, self.what):
            x.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setToolTip("Click to choose a file, or drop one here")
        self.clicked.connect(lambda: _views().choose(self.host, self.door))

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.click()
            e.accept()
            return
        super().keyPressEvent(e)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        files = _files(e)
        if files:
            _views().ask(self.host, files, self.door)


class Landing(QWidget):
    """What the Overview shows with nothing open."""

    def __init__(self, host):
        super().__init__()
        self.host = host
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["l"])
        starts = QHBoxLayout(); starts.setSpacing(D.SPACE["s"]); v.addLayout(starts)
        self.start_effort = D.button("Start an effort", None, lambda: host.efforts_page.add_effort(),
                                     "An effort holds a proposal's work: the customer's documents, the shred, the matrix and the drafts")
        self.start_program = D.button("Start a program", None, lambda: __import__("skqt.programsview", fromlist=["x"]).new_program(host),
                                      "A program holds a program's documents, their acronyms and their checks; a name is enough")
        for b in (self.start_effort, self.start_program):
            b.setMinimumHeight(36); starts.addWidget(b)
        starts.addStretch(1)
        self.drop = DropZone(lambda paths: _views().ask(host, paths), 
                             "Drop files or a folder here to start an effort with them.", folders=True)
        self.drop.setMinimumHeight(150)
        v.addWidget(self.drop)
        row = QHBoxLayout(); v.addLayout(row)
        self.choose_btn = D.button("Choose Files...", "primary", lambda: _views().choose(host), "Start an effort with files")
        self.folder_btn = D.button("Choose a Folder...", None, lambda: __import__("skqt.startfiles", fromlist=["x"]).choose_folder(host),
                                   "Start an effort with everything in a folder and in the folders inside it")
        row.addWidget(self.choose_btn); row.addWidget(self.folder_btn); row.addStretch(1)
        self.cards_w = QWidget(); self.flow = FlowLayout(self.cards_w, D.SPACE["m"])
        self.cards = {}
        for k in DR.for_home("none"):
            c = DoorCard(host, k)
            self.cards[k] = c
            self.flow.addWidget(c)
        v.addWidget(self.cards_w)
        quiet = QHBoxLayout(); quiet.setSpacing(D.SPACE["s"]); v.addLayout(quiet)
        # 4.330.0: the tools that work on a file with nothing open, once the top bar's Tools menu
        self.efforts_btn = D.button("Efforts and Programs", "ghost", lambda: host.go("efforts"), "Every effort and program on this PC")
        quiet.addWidget(self.efforts_btn)
        self.loose_btns = __import__("skqt.loosetools", fromlist=["x"]).buttons(host)
        for b in self.loose_btns:
            quiet.addWidget(b)
        quiet.addStretch(1)
        v.addStretch(1)

    def refresh(self):
        import programs as PG
        reg = self.host.efforts
        self.efforts_btn.setVisible(bool(PG.effort_names(reg) or PG.names(reg)))
        return list(self.cards)


class DoorRow(QFrame):
    """The doors as one compact row, under the board (an effort) or the program's name (a program)."""

    def __init__(self, host, kind="effort"):
        super().__init__()
        self.host, self.kind = host, kind
        self.setAcceptDrops(True); self.setObjectName("doorRow")
        h = QHBoxLayout(self); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(D.SPACE["s"])
        self.drop = QLabel("Drop a document"); self.drop.setObjectName("doorDrop"); self.drop.setAlignment(Qt.AlignCenter)
        self.drop.setMinimumWidth(150)
        self.drop.setStyleSheet("QLabel#doorDrop{border:1px dashed palette(mid);border-radius:6px;padding:5px 10px;}")
        self.drop.setToolTip("Drop a file here, or use a door")
        h.addWidget(self.drop)
        self.btn_box = QHBoxLayout(); self.btn_box.setSpacing(D.SPACE["s"]); h.addLayout(self.btn_box)
        h.addStretch(1)
        self.btns = {}
        self.set_kind(kind)

    def set_kind(self, kind):
        self.kind = kind
        for b in self.btns.values():
            b.setParent(None); b.deleteLater()
        self.btns = {}
        for k in DR.for_home(kind):
            b = D.button(DR.NAMES[k], None, lambda _c=False, k_=k: _views().choose(self.host, k_), DR.WHAT[k])
            self.btn_box.addWidget(b); self.btns[k] = b
        return list(self.btns)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        files = _files(e)
        if files:
            _views().ask(self.host, files)
