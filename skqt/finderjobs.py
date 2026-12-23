"""The Acronym Finder's one question and its Changes tab (QF2, 4.146.0; the acronyms direction page, "The Acronym Finder
window, and no More menu"; Nicholas 2026-12-07 07:22 MT: "there needs to be a clearer way to make sure that what I'm
scanning is either a part of the same or not a part of the same").

When the job already read files, Add files... and Paste a picture ask once: the file is another file for this job (read
with the others), a new version of one of the job's files (compared with it; acrversions), or the start of a separate
job (a job of its own, named by that file). The first file of a job asks nothing. After a new version is read, a Changes
tab appears beside the list: New, Gone, Meanings differ, Only in a figure now, Changed in a figure. A Gone row has Take
off the list; nothing is taken off by itself. A double-click opens the term in the list. Every function that would ask
takes the answer (tests): "same", "separate", or ("version", the job's file). Rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QComboBox, QDialog, QDialogButtonBox, QHeaderView,
                               QRadioButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

import acrlists as AL
import acrversions as AV
import diag
from . import design as D
from counted import s as _pl

SAME, VERSION, SEPARATE = "Another file for this job", "A new version of", "The start of a separate job"


class Question(QDialog):
    def __init__(self, parent, new, have):
        super().__init__(parent)
        self.setWindowTitle("Add to this job"); self.setMinimumWidth(520)
        v = QVBoxLayout(self)
        one = len(new) == 1
        v.addWidget(D.label((os.path.basename(new[0]) if one else f"These {len(new)} files") + (" is:" if one else " are:"), None))
        self.group = QButtonGroup(self)
        self.r_same = QRadioButton(SAME + ", read with the others"); v.addWidget(self.r_same)
        self.r_version = QRadioButton(VERSION); v.addWidget(self.r_version)
        self.old = QComboBox()
        for p in have:
            self.old.addItem(os.path.basename(p), p)
        v.addWidget(self.old)
        self.r_sep = QRadioButton(SEPARATE + ", kept apart from this one"); v.addWidget(self.r_sep)
        for r in (self.r_same, self.r_version, self.r_sep):
            self.group.addButton(r)
        for w in (self.r_version, self.old):
            w.setVisible(one)
        same = AV.same_name(have, new[0]) if one else ""
        if same:                                            # the same file name read again: most likely a new version
            self.r_version.setChecked(True); self.old.setCurrentIndex(max(0, self.old.findData(same)))
        else:
            self.r_same.setChecked(True)
        self.r_version.toggled.connect(lambda on: self.old.setEnabled(on)); self.old.setEnabled(self.r_version.isChecked())
        v.addWidget(D.label("A new version is compared with the one before, on a Changes tab beside the list.", "muted"))
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("Read it")
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); v.addWidget(bb)

    def answer(self):
        if self.r_version.isChecked():
            return ("version", self.old.currentData())
        return "separate" if self.r_sep.isChecked() else "same"


def add(tool, more, answer=None):
    """Read more files into the job, asking first when it already read some. Returns the scan's worker, or None."""
    page = tool.page
    s = page.session
    if s is None or not more or page.worker is not None:
        return None
    have = [p for p in ((s.last_scan or {}).get("paths") or []) if os.path.isfile(p)]
    if not have:
        return page.scan(AL.joined(s, more))
    if answer is None:
        d = Question(tool, list(more), have)
        if d.exec() != QDialog.Accepted:
            return None
        answer = d.answer()
    if answer == "separate":
        stem = os.path.splitext(os.path.basename(more[0]))[0]
        name, n = AL.clean(stem) or "Job", 1
        while not AL.create(tool.host.root, name if n == 1 else f"{name} ({n})"):
            n += 1
        tool.open_list(name if n == 1 else f"{name} ({n})")
        diag.activity("acronym_tool_job_separate")
        return page.scan(list(more))
    if isinstance(answer, (tuple, list)) and answer and answer[0] == "version" and len(more) == 1:
        return version(tool, answer[1], more[0])
    return page.scan(AL.joined(s, more))


def version(tool, old, new):
    """The new file read in the old one's place, then compared with it (the Changes tab)."""
    page = tool.page
    s = page.session
    before = AV.snapshot(s, os.path.basename(old))
    have = (s.last_scan or {}).get("paths") or []
    paths = AL.add_files([new if os.path.normcase(p) == os.path.normcase(old) else p for p in have], [new])
    w = page.scan(paths)
    if w is None:
        return None
    tool.pending_version = {"old": os.path.basename(old), "new": os.path.basename(new), "before": before}
    w.finished_ok.connect(tool.version_done)        # a bound method of the window: run on the window's thread, after scan_done
    diag.activity("acronym_tool_new_version")
    return w


def compared(tool, rec):
    s = tool.page.session
    if s is None:
        return None
    listed = {t: d.get("selected_definition") or "" for t, d in s.results.items() if d.get("effort") == "In the list"}
    after = AV.snapshot(s, rec["new"])
    out = {"old": rec["old"], "new": rec["new"], "at": after["at"], "taken_off": [],
           "changes": AV.compare(rec["before"], after, listed)}
    AV.save(tool.host.ws.root, out)
    show(tool)
    tool.host.status(f"{rec['new']} compared with {rec['old']}: {len(out['changes'])} change{_pl(len(out['changes']))} on the Changes tab.")
    return out


def show(tool):
    """The Changes tab, beside the list, only while the job has a comparison."""
    rec = AV.load(tool.host.ws.root)
    tabs = tool.tabs
    if getattr(tool, "changes_tab", None) is not None:
        tabs.removeTab(tabs.indexOf(tool.changes_tab)); tool.changes_tab.deleteLater(); tool.changes_tab = None
    if rec is not None:
        tool.changes_tab = ChangesTab(tool, rec)
        tabs.addTab(tool.changes_tab, f"Changes ({len(rec['changes'])})")
    tabs.tabBar().setVisible(True)      # 4.169.1: always, since the row holds the document's name and Add to an effort (efforttag)
    tool.effort_tag.refresh() if getattr(tool, "effort_tag", None) is not None else None
    return tool.changes_tab


class ChangesTab(QWidget):
    COLS = ["Change", "Term", "What changed", ""]

    def __init__(self, tool, rec):
        super().__init__()
        self.tool, self.rec = tool, rec
        v = QVBoxLayout(self)
        v.addWidget(D.label(f"{rec['new']} compared with {rec['old']}, the version before it.", "muted"))
        t = self.table = QTableWidget(0, len(self.COLS)); t.setHorizontalHeaderLabels(self.COLS)
        t.verticalHeader().setVisible(False); t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.setSelectionBehavior(QAbstractItemView.SelectRows)
        t.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        t.cellDoubleClicked.connect(lambda r, _c: self.open_row(r))
        v.addWidget(t, 1)
        self.fill()

    def fill(self):
        t, rows = self.table, self.rec["changes"]
        t.setRowCount(len(rows))
        off = set(self.rec.get("taken_off") or [])
        for r, c in enumerate(rows):
            for k, val in enumerate((c["kind"], c["term"], c["said"])):
                it = QTableWidgetItem(val); it.setToolTip(val); t.setItem(r, k, it)
            if c["kind"] == AV.AK.GONE:
                if c["term"] in off:
                    t.setItem(r, 3, QTableWidgetItem("Taken off"))
                else:
                    t.setCellWidget(r, 3, D.button("Take off the list", None, lambda _x=False, term=c["term"]: self.take_off(term),
                                                   "This term was in the version before and is nowhere in this one"))

    def take_off(self, term):
        s = self.tool.page.session
        if s is None:
            return False
        s.results.pop(term, None)
        if s.effort is not None and s.effort.remove(term):
            s._save_effort_list(backup=False)
        s.save()
        self.rec.setdefault("taken_off", []).append(term)
        AV.save(self.tool.host.ws.root, self.rec)
        self.tool.page.fill(); self.fill()
        self.tool.host.status(f"{term} taken off the list.")
        return True

    def open_row(self, r):
        it = self.table.item(r, 1)
        if it is None or it.text() not in (self.tool.page.session.results if self.tool.page.session else {}):
            return False
        self.tool.tabs.setCurrentIndex(0)
        return self.tool.page.select(it.text())
