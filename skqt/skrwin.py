"""Stationkeeper Review's one screen (GR1, open item 162; claude/stationkeeper-graphics-direction-2026-11-25.md,
"Stationkeeper Review: the design"). Left: the pictures, each with its newest version and decision. Middle: the version
strip, the six tools, the picture with its marks, the four decisions. Right: the marks as numbered cards. The bar: Add
pictures..., Add version..., Open..., More, and the main button Save review file. Files dragged onto the window are added
as pictures; a file dragged onto a picture's row is that picture's next version; a .skreview dragged in is opened."""
import os

from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QButtonGroup, QFileDialog, QHBoxLayout, QInputDialog, QLabel, QListWidget, QListWidgetItem,
                               QMainWindow, QMenu, QMessageBox, QPushButton, QSplitter, QToolButton, QVBoxLayout, QWidget)

import skreviewfile as RF
from . import skrstyle as S
from .skrcanvas import ReviewCanvas
from .skrcards import CardsPanel

MAX_COMMANDS = 5                     # house rule 8: at most five commands in a bar (More counts here too)
TOOL_WORDS = (("select", "Select", "Pick a mark; drag your own to move it, drag a corner to resize it"),
              ("box", "Box", "Drag to draw a box"), ("circle", "Circle", "Drag to draw a circle"),
              ("arrow", "Arrow", "Drag from the tail to the point"), ("highlight", "Highlight", "Drag across what to highlight"),
              ("text", "Text", "Drag where the words go, then type them on the card"))
PICTURE_FILTER = "Pictures (*.png *.jpg *.jpeg)"
REVIEW_FILTER = "Review files (*.skreview)"


class ReviewWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.version_text = RF.app_version()
        self.me = RF.my_name()
        self.review = RF.Review()
        self.path = None
        self.dirty = False
        self.pid, self.n = None, None
        self.setAcceptDrops(True)
        root = QWidget(); root.setObjectName("page")
        outer = QVBoxLayout(root); outer.setContentsMargins(12, 10, 12, 10); outer.setSpacing(8)
        outer.addLayout(self._bar())
        split = QSplitter(Qt.Horizontal)
        split.addWidget(self._left())
        split.addWidget(self._middle())
        self.cards = CardsPanel()
        self.show_earlier = self.cards.show_earlier
        split.addWidget(self.cards)
        split.setStretchFactor(0, 0); split.setStretchFactor(1, 1); split.setStretchFactor(2, 0)
        split.setSizes([260, 900, 340])
        outer.addWidget(split, 1)
        self.setCentralWidget(root)
        self._wire()
        self.refresh()

    # ---------------------------------------------------------------- building the screen
    def _bar(self):
        row = QHBoxLayout(); row.setSpacing(8)
        title = QLabel("Review"); title.setProperty("role", "display")
        row.addWidget(title)
        self.file_label = QLabel(""); self.file_label.setProperty("role", "mono")
        row.addWidget(self.file_label)
        row.addStretch(1)
        self.who = QLabel(""); row.addWidget(self.who)
        self.b_add = S.button("Add pictures...", self.choose_pictures, "Add PNG or JPEG pictures to this review")
        self.b_version = S.button("Add version...", self.choose_version, "A newer version of the picture shown (v2, v3...)")
        self.b_open = S.button("Open...", self.choose_open, "Open a review file someone sent you")
        self.b_more = S.button("More", None, "Everything else")
        more = QMenu(self.b_more)
        more.addAction("New review", self.new_review)
        more.addAction("Save as...", self.choose_save_as)
        more.addAction("Change my name...", self.choose_name)
        more.addAction("Undo", self.undo)
        self.b_more.setMenu(more)
        self.b_save = S.button("Save review file", self.save, "Save the pictures, marks and decisions in one file to send", "primary")
        self.bar_commands = [self.b_add, self.b_version, self.b_open, self.b_more, self.b_save]
        for b in self.bar_commands:
            row.addWidget(b)
        return row

    def _left(self):
        box = QWidget(); v = QVBoxLayout(box); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(6)
        lab = QLabel("Pictures"); lab.setProperty("role", "title"); v.addWidget(lab)
        self.pictures = QListWidget()
        self.pictures.setAcceptDrops(True)
        self.pictures.viewport().setAcceptDrops(True)
        self.pictures.viewport().installEventFilter(self)
        self.pictures.setWordWrap(True)
        self.pictures.setSpacing(3)
        v.addWidget(self.pictures, 1)
        self.empty_hint = QLabel("Drag pictures here (PNG or JPEG), or use Add pictures...")
        self.empty_hint.setWordWrap(True)
        v.addWidget(self.empty_hint)
        box.setMinimumWidth(220)
        return box

    def _middle(self):
        box = QWidget(); v = QVBoxLayout(box); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(6)
        self.strip_row = QHBoxLayout(); self.strip_row.setSpacing(6)
        v.addLayout(self.strip_row)
        self.strip_buttons = []
        tools = QHBoxLayout(); tools.setSpacing(4)
        self.tools, self.tool_group = {}, QButtonGroup(self)
        for key, word, tip in TOOL_WORDS:
            b = QToolButton(); b.setText(word); b.setToolTip(tip); b.setCheckable(True)
            b.setToolButtonStyle(Qt.ToolButtonTextOnly)
            self.tool_group.addButton(b)
            b.clicked.connect(lambda _c=False, k=key: self.set_tool(k))
            tools.addWidget(b); self.tools[key] = b
        self.tools["select"].setChecked(True)
        tools.addSpacing(12)
        fit = QToolButton(); fit.setText("Fit"); fit.setToolTip("Show the whole picture"); fit.clicked.connect(lambda: self.canvas.fit_always())
        tools.addWidget(fit)
        tools.addStretch(1)
        self.version_note = QLabel(""); tools.addWidget(self.version_note)
        v.addLayout(tools)
        self.canvas = ReviewCanvas()
        v.addWidget(self.canvas, 1)
        dec = QHBoxLayout(); dec.setSpacing(6)
        dec.addWidget(QLabel("Decision:"))
        self.decision_buttons = {}
        for word in reversed(RF.DECISIONS):                 # Approved as is first, as people read them
            b = QPushButton(word); b.setCheckable(True)
            b.clicked.connect(lambda _c=False, w=word: self.decide(w))
            dec.addWidget(b); self.decision_buttons[word] = b
        dec.addStretch(1)
        self.decided = QLabel(""); self.decided.setWordWrap(True)
        dec.addWidget(self.decided, 2)
        v.addLayout(dec)
        return box

    def _wire(self):
        c = self.canvas
        c.drawn.connect(self.on_drawn)
        c.reshaped.connect(self.on_reshaped)
        c.picked.connect(self.on_picked)
        c.delete_pressed.connect(self.delete_selected)
        c.duplicate_pressed.connect(self.duplicate_selected)
        c.undo_pressed.connect(self.undo)
        self.cards.picked.connect(self.select_mark)
        self.cards.note_changed.connect(self.on_note)
        self.cards.words_changed.connect(self.on_words)
        self.cards.ticked.connect(self.on_tick)
        self.cards.show_earlier_changed.connect(lambda _on: self._ghosts())
        self.pictures.currentRowChanged.connect(self.on_row)
        for keys, fn in (("Ctrl+Z", self.undo), ("Ctrl+D", self.duplicate_selected), ("Ctrl+S", self.save)):
            QShortcut(QKeySequence(keys), self, fn)

    # ---------------------------------------------------------------- what is shown
    def writable(self):
        return self.pid is not None and not self.review.read_only(self.pid, self.n)

    def refresh(self, keep_view=False):
        self.who.setText(f"Marking as {self.me}")
        self.setWindowTitle(f"Stationkeeper Review {self.version_text}" + (f" - {os.path.basename(self.path)}" if self.path else ""))
        self.file_label.setText(os.path.basename(self.path) if self.path else "")
        self._list()
        has = self.pid is not None
        self.empty_hint.setVisible(not self.review.pictures)
        self.b_version.setEnabled(has)
        if not has:
            self.canvas.show_version(None, [], self.me, False)
            self.cards.show_marks([], self.me, False)
            self._strip(); self._enable(False); self.decided.setText(""); self.version_note.setText("")
            return
        v = self.review.version(self.pid, self.n)
        ok = self.writable()
        self.canvas.show_version(self.review.picture_bytes(self.pid, self.n), v["marks"], self.me, ok, keep_view)
        self.cards.show_marks(v["marks"], self.me, ok, self.review.earlier_marks(self.pid, self.n), v["ticks"], self.n - 1,
                              self.canvas.selected)
        self._ghosts()
        self._strip()
        self._enable(ok)
        newest = self.review.newest(self.pid)["n"]
        self.version_note.setText(f"v{self.n} is read only: v{newest} is newer" if not ok else f"v{self.n}")
        mine = next((d["decision"] for d in v["decisions"] if d["by"] == self.me), None)
        for word, b in self.decision_buttons.items():
            b.setChecked(word == mine)
            b.setProperty("kind", "primary" if word == mine else None)
            b.style().unpolish(b); b.style().polish(b)
        self.decided.setText("; ".join(f'{d["by"]}: {d["decision"]}' for d in v["decisions"]) or "No decision yet")

    def _enable(self, ok):
        for k, b in self.tools.items():
            b.setEnabled(ok or k == "select")
        for b in self.decision_buttons.values():
            b.setEnabled(ok)
        if not ok:
            self.set_tool("select")

    def _list(self):
        self.pictures.blockSignals(True)
        self.pictures.clear()
        for p in self.review.pictures:
            v = p["versions"][-1]
            res = self.review.result(p["id"], v["n"]) or "No decision yet"
            it = QListWidgetItem(f'{p["name"]}\nv{v["n"]} · {res}')
            it.setData(Qt.UserRole, p["id"])
            self.pictures.addItem(it)
            if p["id"] == self.pid:
                self.pictures.setCurrentItem(it)
        self.pictures.blockSignals(False)

    def _strip(self):
        while self.strip_row.count():
            w = self.strip_row.takeAt(0).widget()
            if w:
                w.hide(); w.setParent(None); w.deleteLater()
        self.strip_buttons = []
        if self.pid is None:
            return
        for s in self.review.strip(self.pid):
            who = "; ".join(f'{d["by"]} {d["at"]}' for d in s["decisions"]) or f'added by {s["added_by"]} {s["added_at"]}'
            b = QPushButton(f'v{s["n"]}  {s["result"] or "No decision yet"}\n{who}')
            b.setCheckable(True); b.setChecked(s["n"] == self.n)
            if s["n"] == self.n:
                b.setProperty("kind", "primary")
            b.setToolTip(f'Show v{s["n"]}')
            b.clicked.connect(lambda _c=False, n=s["n"]: self.show_picture(self.pid, n))
            self.strip_row.addWidget(b); self.strip_buttons.append(b)
        self.strip_row.addStretch(1)

    def _ghosts(self):
        on = self.show_earlier.isChecked() and self.pid is not None and self.n > 1
        self.canvas.set_ghosts(self.review.earlier_marks(self.pid, self.n) if on else [])

    def show_picture(self, pid, n=None):
        self.pid = pid
        self.n = n or (self.review.newest(pid)["n"] if pid else None)
        self.canvas.selected = None
        self.refresh()

    def on_row(self, row):
        if 0 <= row < len(self.review.pictures):
            self.show_picture(self.review.pictures[row]["id"])

    def set_tool(self, key):
        self.canvas.tool = key
        self.tools[key].setChecked(True)
        self.canvas.setCursor(Qt.ArrowCursor if key == "select" else Qt.CrossCursor)

    def select_mark(self, mid):
        self.canvas.select(mid)
        self.cards.set_current(self.canvas.selected)

    # ---------------------------------------------------------------- changes
    def _change(self, fn, keep_view=True):
        """Every change: an undo point, the change, then the screen again. A refused change says why."""
        self.review.undo_point()
        try:
            out = fn()
        except RF.NotYours as e:
            self.review.undo()
            QMessageBox.information(self, "Stationkeeper Review", f"Only {e} can change that mark. You can duplicate it.")
            return None
        except RF.ReadOnly:
            self.review.undo()
            QMessageBox.information(self, "Stationkeeper Review", "This version is read only: a newer version is above it.")
            return None
        self.dirty = True
        self.refresh(keep_view)
        return out

    def on_drawn(self, kind, geom):
        m = self._change(lambda: self.review.add_mark(self.pid, self.n, kind, geom, self.me))
        if m:
            self.select_mark(m["id"])
            if kind == "text":
                card = next(c for c in self.cards.mark_cards if c.mid == m["id"])
                QTimer.singleShot(0, card.words.setFocus)

    def on_reshaped(self, mid, geom):
        self._change(lambda: self.review.set_geom(self.pid, self.n, mid, geom, self.me))
        self.select_mark(mid)

    def on_picked(self, mid):
        self.cards.set_current(mid)

    def _where(self, mid):
        """(picture, version) holding a mark, or None: a card's last typing can arrive after the screen moved on."""
        for p in self.review.pictures:
            for v in p["versions"]:
                if any(m["id"] == mid for m in v["marks"]):
                    return p["id"], v["n"]
        return None

    def _typed(self, mid, key, text, setter):
        at = self._where(mid)
        if not at or self.review.read_only(*at) or self.review.mark(*at, mid)[key] == text:
            return
        if self.review.mark(*at, mid)["by"] != self.me:
            return
        self._change(lambda: setter(at[0], at[1], mid, text, self.me))

    def on_note(self, mid, text):
        self._typed(mid, "note", text, self.review.set_note)

    def on_words(self, mid, text):
        self._typed(mid, "text", text, self.review.set_text)

    def on_tick(self, mid, state):
        self._change(lambda: self.review.tick(self.pid, self.n, mid, state, self.me))

    def delete_selected(self):
        mid = self.canvas.selected
        if mid and self.writable():
            self._change(lambda: self.review.delete_mark(self.pid, self.n, mid, self.me))

    def duplicate_selected(self):
        mid = self.canvas.selected
        if mid and self.writable():
            m = self._change(lambda: self.review.duplicate_mark(self.pid, self.n, mid, self.me))
            if m:
                self.select_mark(m["id"])

    def decide(self, word):
        self._change(lambda: self.review.decide(self.pid, self.n, self.me, word))

    def undo(self):
        if not self.review.undo():
            return
        self.dirty = True
        ids = [p["id"] for p in self.review.pictures]
        if self.pid not in ids:
            self.pid = ids[-1] if ids else None
        if self.pid:
            have = [v["n"] for v in self.review.picture(self.pid)["versions"]]
            self.n = self.n if self.n in have else have[-1]
        self.refresh(keep_view=True)

    def add_pictures(self, paths):
        """Adds every PNG and JPEG; returns the names of files left out."""
        left = []
        self.review.undo_point()
        first = None
        for p in paths:
            try:
                pic = self.review.add_picture(p, self.me)
                first = first or pic
            except (RF.NotAPicture, OSError):
                left.append(os.path.basename(p))
        if first:
            self.dirty = True
            if self.pid is None:
                self.pid, self.n = first["id"], 1
        else:
            self.review.undo()
        self.refresh()
        if left:
            QMessageBox.information(self, "Stationkeeper Review", "Left out (only PNG and JPEG pictures):\n" + "\n".join(left))
        return left

    def add_version_from(self, path, pid=None):
        pid = pid or self.pid
        if not pid:
            return None
        try:
            v = self._change(lambda: self.review.add_version(pid, path, self.me), keep_view=False)
        except (RF.NotAPicture, OSError):
            self.review.undo()
            QMessageBox.information(self, "Stationkeeper Review", "Only a PNG or JPEG picture can be a version.")
            return None
        if v:
            self.show_picture(pid, v["n"])
        return v

    # ---------------------------------------------------------------- files
    def open_file(self, path):
        try:
            r = RF.load(path)
        except RF.NotAReview:
            QMessageBox.warning(self, "Stationkeeper Review", "That file is not a review file, or it is damaged.")
            return False
        self.review, self.path, self.dirty = r, path, False
        if r.newer:
            QMessageBox.information(self, "Stationkeeper Review", "This file was saved by a newer Stationkeeper Review. "
                                    "It opens with what this version knows; get the newer version to see everything.")
        self.show_picture(r.pictures[0]["id"] if r.pictures else None)
        return True

    def save_to(self, path):
        if not path.lower().endswith(".skreview"):
            path += ".skreview"
        try:
            self.review.save(path)
        except OSError as e:
            QMessageBox.warning(self, "Stationkeeper Review", f"The review file could not be saved there ({type(e).__name__}).")
            return False
        self.path, self.dirty = path, False
        self.refresh(keep_view=True)
        return True

    def save(self):
        return self.save_to(self.path) if self.path else self.choose_save_as()

    def choose_save_as(self):
        start = self.path or (os.path.splitext(self.review.pictures[0]["name"])[0] + " review.skreview" if self.review.pictures else "Review.skreview")
        path, _f = QFileDialog.getSaveFileName(self, "Save review file", start, REVIEW_FILTER)
        return self.save_to(path) if path else False

    def choose_pictures(self):
        paths, _f = QFileDialog.getOpenFileNames(self, "Add pictures", "", PICTURE_FILTER)
        if paths:
            self.add_pictures(paths)

    def choose_version(self):
        path, _f = QFileDialog.getOpenFileName(self, f"Add a version of {self.review.picture(self.pid)['name']}", "", PICTURE_FILTER)
        if path:
            self.add_version_from(path)

    def choose_open(self):
        if not self._may_leave():
            return
        path, _f = QFileDialog.getOpenFileName(self, "Open a review file", "", REVIEW_FILTER)
        if path:
            self.open_file(path)

    def new_review(self):
        if self._may_leave():
            self.review, self.path, self.dirty = RF.Review(), None, False
            self.show_picture(None)

    def choose_name(self):
        name, ok = QInputDialog.getText(self, "Your name", "The name on your marks and decisions:", text=self.me)
        if ok and name.strip():
            self.change_name(name)

    def change_name(self, name):
        RF.set_my_name(name)
        self.me = RF.my_name()
        self.refresh(keep_view=True)

    def _may_leave(self):
        if not self.dirty:
            return True
        a = QMessageBox.question(self, "Stationkeeper Review", "Save the changes to this review first?",
                                 QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel, QMessageBox.Save)
        if a == QMessageBox.Save:
            return bool(self.save())
        return a == QMessageBox.Discard

    def closeEvent(self, e):
        if self._may_leave():
            e.accept()
        else:
            e.ignore()

    # ---------------------------------------------------------------- dropped files
    @staticmethod
    def _paths(mime):
        return [u.toLocalFile() for u in mime.urls() if u.isLocalFile()] if mime.hasUrls() else []

    def dragEnterEvent(self, e):
        if self._paths(e.mimeData()):
            e.acceptProposedAction()

    def dragMoveEvent(self, e):
        if self._paths(e.mimeData()):
            e.acceptProposedAction()

    def dropEvent(self, e):
        paths = self._paths(e.mimeData())
        reviews = [p for p in paths if p.lower().endswith(".skreview")]
        if reviews:
            if self._may_leave():
                self.open_file(reviews[0])
        elif paths:
            self.add_pictures(paths)
        e.acceptProposedAction()

    def eventFilter(self, obj, e):
        """A file dropped on a picture's row is that picture's next version; anywhere else in the list, new pictures."""
        if obj is self.pictures.viewport() and e.type() in (QEvent.DragEnter, QEvent.DragMove, QEvent.Drop):
            paths = self._paths(e.mimeData())
            if not paths:
                return False
            e.acceptProposedAction()
            if e.type() == QEvent.Drop:
                it = self.pictures.itemAt(e.position().toPoint())
                if it and len(paths) == 1 and not paths[0].lower().endswith(".skreview"):
                    self.add_version_from(paths[0], it.data(Qt.UserRole))
                else:
                    self.dropEvent(e)
            return True
        return super().eventFilter(obj, e)
