"""A correction session on the Training library page (TL2, 4.273.0; his card 3 of 2026-12-21 09:05 MT, "Both, unsure
lines first"). Start a session asks for its sources once: files dropped in or chosen (asked their sensitivity once for
the drop) and/or one or several efforts on this PC. Both readers read the pictures (trainsession); the lines come least
sure first, one at a time, each with its picture and the reading, and Confirm (the main button), Fix the text, Not text
and Skip. Stop for now goes back to the list and keeps the session; Pick up the session comes back to the next line.
One editor at a time: the session takes the page while it runs. Rules only; nothing leaves the PC."""
import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout,
                               QLabel, QLineEdit, QVBoxLayout, QWidget)

import diag
import trainlib as TL
import trainsession as TS
from . import design as D
from .commandbar import CommandBar
from counted import s as _pl


class SessionView(QWidget):
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.host = page.host
        self.s = None
        self.line = None
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["m"])
        top = QHBoxLayout(); v.addLayout(top)
        self.p_left = D.Pill("", "accent"); top.addWidget(self.p_left)
        self.p_sure = D.Pill("", "muted"); top.addWidget(self.p_sure)
        top.addStretch(1)
        self.where = D.label("", "muted"); v.addWidget(self.where)
        self.pic = QLabel(); self.pic.setAlignment(Qt.AlignCenter); self.pic.setMinimumHeight(120)
        self.pic.setStyleSheet("background:white;border-radius:6px;padding:8px;")
        v.addWidget(self.pic, 1)
        self.said = D.label("", None); v.addWidget(self.said)
        self.edit = QLineEdit(); self.edit.setPlaceholderText("The text the picture shows")
        self.edit.textChanged.connect(lambda _t: self._buttons())
        self.edit.returnPressed.connect(lambda: self.fix() if self._changed() else self.confirm())
        v.addWidget(self.edit)
        self.bar = CommandBar(); v.addWidget(self.bar)
        self.b_fix = self.bar.add("Fix the text", lambda: self.fix(), "Save the text as you typed it")
        self.bar.add("Not text", lambda: self.not_text(), "The picture holds no letters (a line, a mark, a shape)")
        self.bar.add("Skip", lambda: self.skip(), "Come back to this line at the end")
        self.bar.add("Stop for now", lambda: self.stop(), "Back to the library; the session waits for you")
        self.bar.more("End the session", lambda: self.end(), "Drop the lines not answered yet; the answers stay")
        self.b_ok = self.bar.primary("Confirm", lambda: self.confirm(), "The reading is right")

    # ------------------------------------------------------------ starting
    def _session(self):
        if self.s is None:
            self.s = TS.Session(self.page._dirs()[1])
            self.s.load()
        return self.s

    def resumable(self):
        s = self._session()
        return bool(s.lines) and s.next() is not None

    def begin(self, files=None, efforts=None, level=None):
        """Start a session (or pick up the one kept). files/efforts/level (tests): the sources, asked otherwise.
        efforts: names of efforts on this PC. Returns how many lines the session has, or None."""
        if not TL.ok():
            self.host.status("SCIF-ready: Stationkeeper keeps no training data.")
            return None
        s = self._session()
        if files is None and efforts is None and self.resumable():
            self.page.stack.setCurrentWidget(self)
            self.show_next()
            return len(s.lines)
        if self.resumable() and getattr(self, "ask_drop", True):
            from PySide6.QtWidgets import QMessageBox
            if QMessageBox.question(self, "Start a new session", f"The session you stopped has {s.left()} line{_pl(s.left())} not "
                                    "answered. Start a new one and drop them? The answers you gave stay.",
                                    QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel) != QMessageBox.Yes:
                return None
        srcs, _left = TL.sources(self.host.efforts, self.page._dirs()[1])
        allowed = [(n, r) for n, r in srcs if n != TL.LOOSE]
        if files is None and efforts is None:
            got = self._ask(allowed)
            if got is None:
                return None
            files, efforts, level = got
        elif files and level is None:
            level = self._ask_level()
            if level is None:
                return None
        chosen = [(n, r) for n, r in allowed if n in (efforts or [])]
        if not files and not chosen:
            self.host.status("Pick an effort or add files for the session.")
            return None
        import sensitivity as S
        if files and not S.training_ok(-1 if level is None else level):
            self.host.status("Pictures are kept only when their sensitivity is set and at most CUI. Nothing was read.")
            return None
        self.host.task.start("Reading the pictures")

        def step(frac, _what):
            self.host.task.step(frac)
            QApplication.processEvents()
        try:
            n = s.start(files or [], -1 if level is None else level, chosen, step=step,
                        read=getattr(self, "read_fn", None), second=getattr(self, "second_fn", None))
        finally:
            self.host.task.end()
        diag.activity("training_session_started", n=n)
        if s.left_out:
            self.host.status("Left out, marked above CUI: " + ", ".join(s.left_out[:4]))
        if not n:
            self.host.status("The readers found no lines in those pictures.")
            self.page.refresh()
            return 0
        self.page.stack.setCurrentWidget(self)
        self.show_next()
        return n

    def _ask_level(self):
        import sensitivity as S
        dlg = QDialog(self); dlg.setWindowTitle("How sensitive are these files?")
        v = QVBoxLayout(dlg)
        v.addWidget(D.label("Their line pictures stay on this PC, in the Training library. Only General business, "
                            "Proprietary and CUI files are read.", "muted"))
        box = QComboBox(); box.addItem("Choose..."); box.addItems(S.LEVELS[:S.TRAINING_MAX + 1]); v.addWidget(box)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel); v.addWidget(bb)
        bb.accepted.connect(dlg.accept); bb.rejected.connect(dlg.reject)
        if dlg.exec() != QDialog.Accepted or box.currentIndex() == 0:
            return None
        return box.currentIndex() - 1

    def _ask(self, allowed):
        import sensitivity as S
        dlg = QDialog(self); dlg.setWindowTitle("Start a session"); dlg.setMinimumWidth(520)
        v = QVBoxLayout(dlg)
        v.addWidget(D.label("The lines the readers are least sure of come first. Pick efforts, add files, or both.", "muted"))
        boxes = []
        for n, _r in allowed:
            cb = QCheckBox(n); v.addWidget(cb); boxes.append(cb)
        if not allowed:
            v.addWidget(D.label("No effort on this PC may give training data (its sensitivity set and at most CUI).", "muted"))
        files = []
        row = QHBoxLayout(); v.addLayout(row)
        flbl = D.label("No files added.", "muted"); row.addWidget(flbl, 1)

        def add():
            got, _ = QFileDialog.getOpenFileNames(dlg, "Pictures or documents", "",
                                                  "Pictures and documents (" + " ".join("*" + e for e in TS.TAKES) + ")")
            files.extend(p for p in got if p not in files)
            flbl.setText(f"{len(files)} file{_pl(len(files))} added." if files else "No files added.")
            lvl.setVisible(bool(files))
        row.addWidget(D.button("Add files...", None, add))
        lvl = QComboBox(); lvl.addItem("How sensitive are the files? Choose..."); lvl.addItems(S.LEVELS[:S.TRAINING_MAX + 1])
        lvl.setVisible(False); v.addWidget(lvl)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel); v.addWidget(bb)
        bb.button(QDialogButtonBox.Ok).setText("Start")
        bb.accepted.connect(dlg.accept); bb.rejected.connect(dlg.reject)
        if dlg.exec() != QDialog.Accepted:
            return None
        if files and lvl.currentIndex() == 0:
            self.host.status("Say how sensitive the files are; nothing was read.")
            return None
        return files, [cb.text() for cb in boxes if cb.isChecked()], (lvl.currentIndex() - 1 if files else None)

    # ------------------------------------------------------------ one line at a time
    def show_next(self):
        s = self._session()
        self.line = s.next()
        if self.line is None:
            n = s.done()
            s.end()
            self.page.stack.setCurrentWidget(self.page.list_view)
            self.page.refresh()
            self.host.toast(f"Session done: {n} line{_pl(n)} saved")
            return None
        x = self.line
        self.p_left.setText(f"{s.left()} line{_pl(s.left())} left")
        self.p_sure.setText("The readers disagree" if x["other"] and x["other"] != x["read"] else
                            ("Only the second reader found this" if x["other"] else f"Sure: {round(100 * x['score'])}%"))
        self.p_sure.set_tone("warn" if x["other"] else "muted")
        self.where.setText(("Not in an effort" if x["root"] == s.folder else _effort_of(self.host, x["root"])) + "  ·  " + x["where"])
        pm = QPixmap(s.picture(x))
        if not pm.isNull():
            pm = pm.scaled(min(900, max(pm.width(), 300)), 140, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.pic.setPixmap(pm)
        self.said.setText(f"Read: {x['read']}" + (f"     Second reader: {x['other']}" if x["other"] and x["other"] != x["read"] else ""))
        self.edit.setText(x["read"]); self.edit.setFocus(); self.edit.selectAll()
        self._buttons()
        return x

    def _changed(self):
        return self.line is not None and " ".join(self.edit.text().split()) != self.line["read"]

    def _buttons(self):
        ch = self._changed()
        self.b_fix.setEnabled(ch and bool(self.edit.text().strip()))
        self.b_ok.setEnabled(not ch)

    def _answer(self, how, text=""):
        if self.line is None:
            return None
        got = self._session().answer(self.line["key"], how, text)
        if got is None:
            self.host.status("That line could not be saved.")
            return None
        diag.activity("training_session_answer")
        self.show_next()
        return got

    def confirm(self):
        return self._answer("confirmed")

    def fix(self, text=None):
        if text is not None:
            self.edit.setText(text)
        return self._answer("fixed", self.edit.text())

    def not_text(self):
        return self._answer("not text")

    def skip(self):
        return self._answer("skipped")

    def stop(self):
        self.page.stack.setCurrentWidget(self.page.list_view)
        self.page.refresh()

    def end(self):
        self._session().end()
        self.line = None
        self.stop()


def _effort_of(host, root):
    import workspace as W
    reg = host.efforts
    for n in (reg.names() if reg is not None else []):
        p = (reg.get(n) or {}).get("path")
        if p and os.path.normcase(W.data_dir_for(p)) == os.path.normcase(root):
            return n
    return "An effort"
