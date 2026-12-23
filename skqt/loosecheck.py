"""An acronym check on a file with no effort open (4.313.0; UF-2, G14; his card of 2026-12-22 22:22 MT, "Yes, keep nothing
unless I ask": "Choose a File, Acronyms opens the finds straight away. At the end it offers to add the file and your
decisions to an effort, or let them go."). With nothing open, Acronyms on the Overview opens this window on the file, with
no effort, name or folder asked first. It is the Acronym Finder's window without its kept jobs: its finds and decisions sit
in a folder of its own that goes when the window closes. Add to an effort or program carries the file, the finds and the
decisions there (acrtoeffort), and closing the window asks which, once there is something to keep.

open_on(paths, config_dir) -> the window, reading them.   Plain Qt; rules only (No AI); nothing leaves the PC."""
import os
import shutil
import tempfile
import time

from PySide6.QtWidgets import QApplication, QMessageBox

import diag
from .acrtool import AcronymToolWindow, ToolHost

PRE = "sk_check_"
KEPT = "Nothing is kept unless you add it"
STALE = 24 * 3600                                        # seconds: a folder left by a program that stopped is older than this
_OPEN = []


def _sweep():
    """Folders a stopped program left behind (never one a window may still use)."""
    base = tempfile.gettempdir()
    for n in os.listdir(base) if os.path.isdir(base) else []:
        p = os.path.join(base, n)
        try:
            if n.startswith(PRE) and time.time() - os.path.getmtime(p) > STALE and p not in [w.host.root for w in _OPEN]:
                shutil.rmtree(p, ignore_errors=True)
        except OSError:
            continue


class LooseHost(ToolHost):
    def __init__(self, win, config_dir):
        super().__init__(win, config_dir, root=tempfile.mkdtemp(prefix=PRE))


class LooseWindow(AcronymToolWindow):
    HOST = LooseHost

    def __init__(self, config_dir):
        super().__init__(config_dir)
        self.head.setText("Acronym check"); self.job_word.setVisible(False); self.pick.setVisible(False)
        self.effort_tag.said.setText(KEPT)
        self.b_add.setToolTip("Read more files into this check, with the files already read")
        self.done = False
        QApplication.instance().aboutToQuit.connect(self.forget)

    def fill_lists(self):
        super().fill_lists()
        self.setWindowTitle(f"Acronym check: {self.job()} - Stationkeeper")

    def holds(self):
        """Something was read, so there is something to keep or let go."""
        s = self.page.session
        return bool(s is not None and s.results)

    def move_to_effort(self, answer=None):
        return self.added(super().move_to_effort(answer))

    def added(self, name):
        """The check is in an effort or a program now: this window has nothing left to hold."""
        if name:
            self.done = True
            self.close()
        return name

    def ask_end(self):
        """What happens to the check: "add", "go" or "" (stay)."""
        b = QMessageBox(self); b.setWindowTitle("Keep this check?")
        b.setText(f"Add {self.job()} to an effort or program, with its finds and your decisions, or let them go?")
        add = b.addButton("Add to an effort or program...", QMessageBox.AcceptRole)
        go = b.addButton("Let them go", QMessageBox.DestructiveRole)
        stay = b.addButton("Go back", QMessageBox.RejectRole)
        b.setDefaultButton(add); b.setEscapeButton(stay)
        b.exec()
        return {add: "add", go: "go"}.get(b.clickedButton(), "")

    def closeEvent(self, e):
        if not self.done:
            if self.page.worker is not None:
                self.host.status("Wait for the scan to finish, or stop it, then close the check.")
                e.ignore()
                return
            what = self.ask_end() if self.holds() else "go"
            if what != "go":
                e.ignore()
                if what == "add":
                    self.move_to_effort()
                return
            diag.activity("loose_check_let_go")
        if self in _OPEN:
            _OPEN.remove(self)
        self.forget()
        super().closeEvent(e)

    def forget(self):
        """The finds, the decisions and the readings go; the files that were read are untouched."""
        self.page.session = None
        shutil.rmtree(self.host.root, ignore_errors=True)


def open_on(paths, config_dir):
    _sweep()
    w = LooseWindow(config_dir)
    _OPEN.append(w)
    w.show(); w.raise_(); w.activateWindow()
    diag.activity("loose_check_opened", n=len(paths))
    w.page.scan(list(paths))
    return w
