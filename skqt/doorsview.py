"""The doors in the window (4.52.0; decisions 7, 80, 8, 9): Acronyms, Shred to setup and Check a document, from the Overview's
landing (nothing open), its compact row (something open) and Ctrl+K. A door and where the work goes are asked in one small
window, every time: the doors that take the files, then the 4.51.0 where-question (the open effort or program first and
picked; 4.157.0, QT1: with nothing open the home open last comes first, and with one open nothing is asked about where:
the work goes to it). run() opens the home picked (homeask.settle) and hands the files on:
- 4.313.0 (UF-2, G14): Acronyms with nothing open asks for no home: the finds open in a window of their own (loosecheck).
- Acronyms: the Acronyms page scans them in that home (toolshome.hand, the use "acronyms", shared with Quick tools).
- Shred to setup: Documents adds them as the customer's documents (its own reading, the table to check them and Add);
  once added, the window goes to Shred, where each is extracted for the shred. Efforts only.
- Check a document: Audit against the standards (toolshome.hand, the use "audit"); changes nothing.
Every function that would ask takes the answer (tests). Rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFileDialog, QListWidget, QListWidgetItem, QVBoxLayout

import diag
import doors as DR
import homes as HM
from . import design as D

REFUSE_SHRED = "Shred to setup works in an effort. Pick an effort, or a new one."
NO_EFFORT = "No effort is needed: the finds open straight away, and nothing is kept unless you add it at the end."
CANNOT_READ = "Stationkeeper does not read that kind of file."


def kind_now(host):
    """The kind of home open now: "none", "effort" or "program"."""
    return DR.home_kind(host.efforts, host.ws is not None, getattr(host, "effort_name", ""))


def _is_program_pick(host, picked):
    import programs as PG
    if not picked:
        return False
    return picked[0] == HM.NEW_PROGRAM or (picked[0] == HM.HOME and PG.is_program(host.efforts, picked[1]))


def run(host, door, paths, picked, choices=None):
    """Open the home picked and hand the files to the door. choices (tests): Documents' table answers for Shred to setup.
    Returns the name of the home the work went to, or None (the status line says why)."""
    from .homeask import settle
    from . import toolshome as TH
    paths = [p for p in (paths or []) if p]
    if door not in DR.KEYS or not paths:
        return None
    if not DR.takes(door, paths):
        host.status(CANNOT_READ)
        return None
    if door == "shred" and _is_program_pick(host, picked):
        host.status(REFUSE_SHRED)
        return None
    if door == "acronyms" and picked is None and host.ws is None:   # 4.313.0 (G14): the finds, with no effort asked for
        from .loosecheck import open_on
        diag.activity("door_used", n=DR.KEYS.index(door))
        host.loose_check = open_on(paths, host.config_dir)
        return None
    name = settle(host, picked)
    if not name:
        return None
    diag.activity("door_used", n=DR.KEYS.index(door))
    if door == "acronyms":
        TH.hand(host, "acronyms", paths)
    elif door == "check":
        TH.hand(host, "audit", paths)
    else:
        shred(host, name, paths, choices)
    return name


def shred(host, name, paths, choices=None):
    """Add the files to the effort's Documents as the customer's documents; once added, go to Shred. Returns Documents'
    worker (or what its add gave)."""
    lp = host.library_page
    stems = {os.path.splitext(os.path.basename(p))[0].casefold() for p in paths}

    def then(made):
        dups = [os.path.basename(e["path"]) for e in (getattr(lp, "_plan", None) or []) if e.get("dup")]
        if dups and not made:                           # 4.132.0: the same-document notice (open item 52 m)
            host.toast(f"{name} already has {dups[0]}" + (f" and {len(dups) - 1} more" if len(dups) > 1 else "")
                       + ": nothing was added again. Shred opens on it.")
        files = [os.path.splitext(os.path.basename(str((v or {}).get("file") or (d or {}).get("name") or "")))[0].casefold()
                 for d, v in (made or [])]
        if host.ws is not None and host.effort_name == name and made:    # 4.235.0 (NR2): picked for Shred, so on its list
            __import__("toollists").add(host.ws, "shred", [d["id"] for d, _v in made if d])
        if host.ws is not None and host.effort_name == name and (not made or any(any(f.startswith(s) for s in stems) for f in files)):
            host.go("assign")
    host.go("library")
    lp.then = then
    got = lp.add(paths, category="customer", choices=choices)
    if got is None:
        lp.then = None
    return got


class DoorDialog(QDialog):
    """One step: the files, the door, and where the work goes."""

    def __init__(self, parent, host, paths, door=None):
        super().__init__(parent)
        from .homeask import WhereBox
        self.host, self.paths = host, list(paths or [])
        self.setWindowTitle("What do you want to do?"); self.setMinimumWidth(520)
        v = QVBoxLayout(self)
        names = ", ".join(os.path.basename(p) for p in self.paths[:3]) + (f" and {len(self.paths) - 3} more" if len(self.paths) > 3 else "")
        v.addWidget(D.label(names, "label"))
        self.list = QListWidget(); self.list.setMaximumHeight(110); v.addWidget(self.list)
        for k in DR.doors_for(kind_now(host), self.paths):
            it = QListWidgetItem(f"{DR.NAMES[k]}: {DR.WHAT[k]}"); it.setData(Qt.UserRole, k)
            self.list.addItem(it)
        self.where = WhereBox(host.efforts, host.effort_name if host.ws is not None else "", self.paths, host=host)
        v.addWidget(self.where)
        # 4.157.0 (QT1): with an effort or a program open nothing is asked about where: the file goes to it
        self.goes = D.label(f"It goes to {host.effort_name}, open now." if host.ws is not None else "", "muted")
        v.addWidget(self.goes)
        self.where.setVisible(host.ws is None); self.goes.setVisible(host.ws is not None)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel); bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        self.ok_btn = bb.button(QDialogButtonBox.Ok)
        v.addWidget(bb)
        self.where.on_change = self.settle_ok
        self.list.currentItemChanged.connect(lambda *_a: self.door_changed())
        self.list.itemDoubleClicked.connect(lambda _i: self.accept() if self.ok_btn.isEnabled() else None)
        keys = [self.list.item(i).data(Qt.UserRole) for i in range(self.list.count())]
        if keys:
            self.list.setCurrentRow(keys.index(door) if door in keys else 0)
        self.handed = False
        self.door_changed()

    def door_changed(self):
        d = self.picked()
        if d is not None:
            self.where.fill(programs=DR.wants_programs(d))
        loose = self.loose()                                 # 4.313.0 (G14)
        self.where.setVisible(self.host.ws is None and not loose)
        self.goes.setVisible(self.host.ws is not None or loose)
        if loose:
            self.goes.setText(NO_EFFORT)
        return self.settle_ok()

    def settle_ok(self):
        ok = self.picked() is not None and (self.loose() or self.where.ok())
        self.ok_btn.setEnabled(ok)
        return ok

    def loose(self):
        """Acronyms with nothing open: no effort is asked for."""
        return self.host.ws is None and self.picked() == "acronyms"

    def picked(self):
        it = self.list.currentItem()
        return it.data(Qt.UserRole) if it is not None else None


def ask(host, paths, door=None, answer=None):
    """Ask which door and where (one step), then run it. answer (tests): (door, picked) instead of asking. Returns the
    home the work went to, or None."""
    paths = [p for p in (paths or []) if p]
    if not paths:
        return None
    if answer is None and door is None and host.ws is None:         # 4.376.0 (SF-1; his card 2026-12-30, "Straight to the
        from .startfiles import start                                # Start an Effort window"): no question about a tool
        return start(host, paths)
    if answer is None and door == "acronyms" and host.ws is None:   # 4.313.0 (G14): the Acronyms card: nothing left to ask
        answer = (door, None)
    if answer is None:
        if not DR.doors_for(kind_now(host), paths):
            host.status(CANNOT_READ)
            return None
        d = DoorDialog(host, host, paths, door)
        if d.exec() != QDialog.Accepted:
            return None
        answer = (d.picked(), None if d.loose() else d.where.picked())
    return run(host, answer[0], paths, answer[1])


def file_filter(door=None):
    import app_gui as A
    exts = sorted(DR.exts(door)) if door else sorted(A.SUPPORTED_EXTS)
    label = DR.NAMES.get(door, "Documents and pictures")
    return f"{label} ({' '.join('*' + e for e in exts)})"


def choose(host, door=None, paths=None, answer=None):
    """A file dialog filtered to what the door reads (every file Stationkeeper reads when door is None), then ask.
    paths, answer (tests): the files chosen and the answer to the door's question."""
    if paths is None:
        paths, _ = QFileDialog.getOpenFileNames(host, "Choose a document", "", file_filter(door))
    if not paths:
        return None
    return ask(host, paths, door, answer)
