"""Bring in styles from a document (3.94.0; 4.98.0, step FS2 of the Formatting direction: UX decisions 90, 91, 117).
Only the styles of a Word file or template; the file is only read. The window first offers the Word files already in
the open effort's Documents, then Another file.... The styles are in three groups: used in the document (ticked),
custom and not used, Word's built-in and not used (closed). A style you have with other values differs: it is not
ticked, yours is shown beside the file's, and its row answers Keep mine, Take the file's as a new version or Keep
both; one box answers every one. The styles that only follow a changed style sit under it and change with it.
Nothing of yours changes unless a row says so. A set owns its styles (4.30.2): one box sets the set for the whole
import and a row can be given another. Quick Parts, page setups and the rest come in on their own pages.
The judging is stylepull.py. Rules only (No AI)."""
import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (QComboBox, QDialog, QFileDialog, QHBoxLayout, QHeaderView, QListWidget, QListWidgetItem,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

import diag
import stylehistory as SH
import stylelib as SL
import stylepull as SP
from . import design as D
from .stylespage import dot, preview
from counted import s as _pl

ALL_FIRST = "Answer every one that differs..."


class StyleImport(QDialog):
    def __init__(self, page, path, rows):
        super().__init__(page)
        self.page, self.path, self.rows = page, path, rows
        self.setWindowTitle("Bring in styles"); self.resize(1240, 760)
        self.open = {"used": True, "custom": True, "builtin": False}     # 91: Word's own, not used, starts closed
        self.open_followers = set()
        v = QVBoxLayout(self)
        v.addWidget(D.label(f"<b>Bring in styles from {os.path.basename(path)}</b>", None))
        self.top = D.label("", "muted"); self.top.setObjectName("pullSummary"); v.addWidget(self.top)
        fr = QHBoxLayout(); fr.setSpacing(D.SPACE["s"])
        # 4.30.1 (Nicholas 2026-11-13 14:30): one set for the whole import, so a style you already have is not missed
        fr.addWidget(D.label("Put every ticked style in the set", "muted", wrap=False))
        self.set_all = QComboBox(); self.set_all.addItem("No set", None)
        for k in SL.sets(page.lib):
            self.set_all.addItem(dot(k.get("color") or "#64748B"), k["name"], k["id"])
        self.set_all.addItem("New set...", "__new__")
        self.set_all.setCurrentIndex(max(0, self.set_all.findData(page.sid)) if page.sid else 0)
        for r in rows:
            r["set"] = page.sid or None
        self.set_all.activated.connect(lambda _i: self.pick_set(self.set_all.currentData()))
        fr.addWidget(self.set_all)
        fr.addStretch(1)
        self.all_choice = QComboBox(); self.all_choice.setObjectName("answerAll")       # 90: one way to answer all
        self.all_choice.addItem(ALL_FIRST, "")
        for k, word in SP.CHOICES:
            self.all_choice.addItem(word, k)
        self.all_choice.setToolTip(SP.CHOICE_SAYS)
        self.all_choice.activated.connect(lambda _i: self.answer_all(self.all_choice.currentData()))
        fr.addWidget(self.all_choice)
        v.addLayout(fr)
        self.mode_row = QWidget(); mr = QHBoxLayout(self.mode_row); mr.setContentsMargins(0, 0, 0, 0); mr.setSpacing(D.SPACE["s"])
        mr.addWidget(D.label("Where you take the file's, take", None, wrap=False))   # 4.35.1 (ST17, ST25): the two ways, under Take the file's
        self.mode = QComboBox()
        for k, word in SH.MODES:
            self.mode.addItem(word, k)
        self.mode_say = D.label(SH.MODE_SAYS[SH.MERGE], "muted")
        self.mode.currentIndexChanged.connect(lambda _i: (self.mode_say.setText(SH.MODE_SAYS[self.mode.currentData()]), self.fill()))
        mr.addWidget(self.mode); mr.addWidget(self.mode_say, 1)
        v.addWidget(self.mode_row)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Style", "What happens", "Yours", "In this file", "Into the set"])
        self.table.verticalHeader().setVisible(False); self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(2, QHeaderView.Stretch); hh.setSectionResizeMode(3, QHeaderView.Stretch)
        self.table.setColumnWidth(0, 240); self.table.setColumnWidth(1, 300); self.table.setColumnWidth(4, 200)
        self.table.itemChanged.connect(lambda it: self.ticked(it))
        self.table.cellDoubleClicked.connect(lambda row, _c: self.double(row))
        v.addWidget(self.table, 1)
        v.addWidget(D.label("Nothing changes until Bring in. A style of yours changes only where its row says Take the file's; "
                            "the earlier versions are kept.", "muted"))
        foot = QHBoxLayout()
        self.n_lab = D.label("", "muted", wrap=False); foot.addWidget(self.n_lab, 1)
        foot.addWidget(D.button("Cancel", None, self.reject))
        self.b_go = D.button("Bring in", "primary", lambda: self.go())
        foot.addWidget(self.b_go)
        v.addLayout(foot)
        self.lines, self.shown = [], []
        self.fill()

    # ------------------------------------------------------------------ the table
    def _lines(self):
        """The table's lines: a group's heading, then its styles (a follower under its changed style, when opened)."""
        out = []
        for key, word in SP.GROUPS:
            mine = [r for r in self.rows if r["group"] == key and not r.get("follows")]
            if not mine:
                continue
            out.append(("group", key))
            if not self.open[key]:
                continue
            for r in mine:
                out.append(("style", r))
                if r["name"] in self.open_followers:
                    by = {x["name"]: x for x in self.rows}
                    out += [("follower", by[n]) for n in r.get("followers") or [] if n in by]
        return out

    def group_words(self, key):
        mine = [r for r in self.rows if r["group"] == key]
        d = sum(1 for r in mine if r.get("differs") and not r.get("follows"))
        n = len(mine)
        return (f"{dict(SP.GROUPS)[key]}: {n} style{'s' if n != 1 else ''}" + (f", {d} differ{'s' if d == 1 else ''} from yours" if d else "")
                + ("" if self.open[key] else "   (closed: double-click to open)"))

    def fill(self):
        lib = self.page.lib
        self.lines = self._lines()
        self.shown = [x for kind, x in self.lines if kind != "group"]
        any_differs = any(r.get("differs") for r in self.rows)
        self.all_choice.setVisible(any_differs); self.mode_row.setVisible(any_differs)
        self.top.setText(SP.summary(self.rows) + " Only styles are shown here; the file is only read.")
        self.table.blockSignals(True)
        self.table.clearSpans(); self.table.setRowCount(0); self.table.setRowCount(len(self.lines))
        sets = SL.sets(lib)
        t = D.tokens()
        for i, (kind, r) in enumerate(self.lines):
            if kind == "group":
                mine = [x for x in self.rows if x["group"] == r and not x.get("differs")]
                it = QTableWidgetItem(self.group_words(r))
                it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable)
                on = [x["keep"] for x in mine]
                it.setCheckState(Qt.Checked if on and all(on) else (Qt.PartiallyChecked if any(on) else Qt.Unchecked))
                it.setData(Qt.UserRole, r)
                f = it.font(); f.setBold(True); it.setFont(f)
                it.setToolTip("Tick or untick every style of this group that does not differ from yours. Double-click to open or close the group.")
                self.table.setItem(i, 0, it); self.table.setSpan(i, 0, 1, 5); self.table.setRowHeight(i, 30)
                continue
            follower = kind == "follower"
            it = QTableWidgetItem(("      " if follower else "") + f"{r['name']}\n" + ("      " if follower else "")
                                  + f"{'Character' if r['type'] == 'character' else 'Paragraph'} style")
            if follower or r.get("differs"):
                it.setFlags(Qt.ItemIsEnabled)                 # its answer says what happens, not a tick
            else:
                it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable)
                it.setCheckState(Qt.Checked if r["keep"] else Qt.Unchecked)
            self.table.setItem(i, 0, it)
            said = "; ".join(f"{w}: {a} to {b}" for w, a, b in SH.plan(lib, r, self.mode.currentData()))
            r["plan"] = said
            if r.get("differs") and not follower:
                cw = QWidget(); cl = QVBoxLayout(cw); cl.setContentsMargins(4, 2, 4, 2); cl.setSpacing(2)
                fl = D.label(r["words"] + (" " + said + "." if said else ""), "warn"); fl.setObjectName("clashFlag"); fl.setWordWrap(True)
                cl.addWidget(fl)
                ch = QComboBox(); ch.setObjectName("clashChoice")
                for key, word in SP.CHOICES:
                    ch.addItem(word, key)
                ch.setCurrentIndex(max(0, ch.findData(r.get("choice") or "mine")))
                ch.setToolTip(SP.CHOICE_SAYS)
                ch.currentIndexChanged.connect(lambda _i, r=r, ch=ch: self.answer(r, ch.currentData()))
                cl.addWidget(ch)
                if r.get("followers"):
                    opened = r["name"] in self.open_followers
                    b = D.button(("Hide" if opened else "Show") + f" the {len(r['followers'])} that follow it", "ghost",
                                 lambda r=r: self.toggle_followers(r["name"]))
                    b.setObjectName("followersButton"); cl.addWidget(b)
                self.table.setCellWidget(i, 1, cw)
            else:
                self.table.setItem(i, 1, QTableWidgetItem(r["words"] + (". " + said if said and follower else "")))
            shown_mine = r.get("clash") or r.get("mine")
            mine = lib.values(shown_mine) if shown_mine else None
            if mine:
                self.table.setCellWidget(i, 2, preview(mine, name=r["name"]))
            else:
                self.table.setItem(i, 2, QTableWidgetItem("No style by this name"))
            self.table.setCellWidget(i, 3, preview(r["values"], name=r["name"]))
            if not follower:
                cb = QComboBox(); cb.addItem("No set", None)
                for k in sets:
                    cb.addItem(dot(k.get("color") or "#64748B"), k["name"], k["id"])
                if r.get("set"):
                    cb.setCurrentIndex(max(0, cb.findData(r["set"])))
                cb.currentIndexChanged.connect(lambda _i, r=r, cb=cb: self.row_set(r, cb.currentData()))
                self.table.setCellWidget(i, 4, cb)
            if follower:
                for c in (0, 1):
                    self.table.item(i, c).setForeground(QBrush(QColor(t["muted"])))
            self.table.setRowHeight(i, (124 if r.get("followers") else 96) if (r.get("differs") and not follower) else 58)
        self.table.blockSignals(False)
        self.count()

    def double(self, row):
        if 0 <= row < len(self.lines) and self.lines[row][0] == "group":
            self.open_group(self.lines[row][1])

    def open_group(self, key, on=None):
        """A group opened or closed (its heading, double-clicked). Returns whether it is open."""
        self.open[key] = (not self.open[key]) if on is None else bool(on)
        self.fill()
        return self.open[key]

    def toggle_followers(self, name, on=None):
        on = (name not in self.open_followers) if on is None else bool(on)
        (self.open_followers.add if on else self.open_followers.discard)(name)
        self.fill()
        return on

    # ------------------------------------------------------------------ sets, ticks and answers
    def pick_set(self, sid, name=None):
        """The set for the whole import: every style's row takes it (a row can still be given another). New set...
        asks its name (name: tests). Returns the set's id, or None for No set."""
        if sid == "__new__":
            if name is None:
                from PySide6.QtWidgets import QInputDialog
                name, ok = QInputDialog.getText(self, "New set", "The set's name (what these styles are for):")
                if not ok:
                    name = ""
            k = SL.new_set(self.page.lib, name) if (name or "").strip() else None
            sid = k["id"] if k else None
            if k:
                self.set_all.insertItem(self.set_all.count() - 1, dot(k.get("color") or "#64748B"), k["name"], k["id"])
            self.set_all.setCurrentIndex(max(0, self.set_all.findData(sid)))
        for r in self.rows:
            r["set"] = sid
        SP.retarget(self.page.lib, self.rows, sid)
        self.fill()
        return sid

    def row_set(self, r, sid):
        """One row given another set: it is judged against that set."""
        r["set"] = sid
        before = {r["name"]: r.get("choice")} if r.get("differs") else {}
        __import__("styleown").retarget(self.page.lib, [r], sid)
        r["differs"] = bool(r.get("clash")) or r["state"] == "variant"
        r["choice"] = (before.get(r["name"]) or "mine") if r["differs"] else ""
        if r["differs"]:
            r["keep"] = r["choice"] != "mine"
        r["words"] = SP.words(self.page.lib, r, sid)
        self.fill()

    def tick_all(self, on, group=None):
        """Every style that does not differ ticked, or none: of one group, or of the groups that are open."""
        for r in self.rows:
            if not r.get("differs") and ((group is None and self.open[r["group"]]) or r["group"] == group):
                r["keep"] = bool(on)
        if on:
            for r in [x for x in self.rows if x["keep"] and not x.get("differs")]:
                SP.tick(self.rows, r, True)
        self.fill()
        return bool(on)

    def ticked(self, it):
        if it.column() != 0 or not (0 <= it.row() < len(self.lines)):
            return
        kind, r = self.lines[it.row()]
        if kind == "group":
            self.tick_all(it.checkState() != Qt.Unchecked, r)
        elif kind == "style" and not r.get("differs"):
            came = SP.tick(self.rows, r, it.checkState() == Qt.Checked)
            if came:
                self.page.host.status(f"{', '.join(came)} ticked too: {r['name']} is based on it.")
                self.fill()
            else:
                self.count()

    def answer(self, r, choice):
        """One style that differs answered on its row."""
        if SP.answer(self.page.lib, self.rows, r, choice, r.get("set")):
            self.count()
        return r.get("choice")

    def answer_all(self, choice):
        """Every style that differs given one answer (the box at the top)."""
        if not choice:
            return 0
        n = SP.answer_all(self.page.lib, self.rows, choice)
        self.all_choice.setCurrentIndex(0)
        self.fill()
        self.page.host.status(f"{n} style{'s' if n != 1 else ''} that differ{'s' if n == 1 else ''}: {dict(SP.CHOICES)[choice]}.")
        return n

    def count(self):
        t = SP.tally(self.rows)
        n = t["in"] + t["have"] + t["take"] + t["both"]
        in_set = sum(1 for r in self.rows if r["keep"] and r.get("set"))
        bits = [f"{t['in']} new come in"]
        if t["have"]:
            bits.append(f"{t['have']} you already have" + ("" if in_set else " (no set picked: nothing changes for those)"))
        if t["take"]:
            bits.append(f"{t['take']} of yours take the file's" + (f", and {t['follow']} that follow" if t["follow"] else ""))
        if t["both"]:
            bits.append(f"{t['both']} come in beside yours")
        if t["mine"]:
            bits.append(f"{t['mine']} differ and stay yours")
        self.n_lab.setText(", ".join(bits) + (f". {in_set} go into a set." if in_set else ". No set picked."))
        self.b_go.setText(f"Bring in {n} style{_pl(n)}")
        self.b_go.setEnabled(n > 0)
        return n

    def go(self):
        lib = self.page.lib
        if self.count() < 1:
            return None
        c = SP.bring(lib, self.rows, self.path, set_of={r["name"]: r.get("set") for r in self.rows if r.get("set")},
                     mode=self.mode.currentData())
        diag.activity("styles_brought_in", added=c["new"], items=c["variant"])
        n_set = sum(1 for r in self.rows if r["keep"] and r.get("set"))
        self.page.host.toast(f"{c['new']} new style{_pl(c['new'])}"
                             + (f", {c['variant']} of yours took the file's ({dict(SH.MODES)[self.mode.currentData()].lower()})" if c["variant"] else "")
                             + (f", {c['both']} kept beside yours under a numbered name" if c.get("both") else "")
                             + (f", {c['mine']} that differ left as yours" if c.get("mine") else "")
                             + (f", {c['same']} you had already" if c["same"] else "") + (f"; {n_set} in their set" if n_set else ""))
        self.result_counts = c
        self.page.fill_sets(); self.page.fill_rows()
        self.accept()
        return c


class StyleSource(QDialog):
    """Which file to read (4.98.0, FS2): the Word files already in the open effort's Documents, by purpose, then
    Another file.... path is the file picked, or "" for Another file..."""

    def __init__(self, page, files):
        super().__init__(page)
        self.setWindowTitle("Bring in styles"); self.setMinimumWidth(620); self.resize(620, 460)
        self.path = None
        v = QVBoxLayout(self)
        v.addWidget(D.label("<b>Which document has the styles?</b>", None))
        v.addWidget(D.label("The Word files in this effort's Documents. The file is only read.", "muted"))
        self.list = QListWidget(); v.addWidget(self.list, 1)
        last = None
        for purpose, name, path in files:
            if purpose != last:
                h = QListWidgetItem(purpose); h.setFlags(Qt.NoItemFlags)
                f = h.font(); f.setBold(True); h.setFont(f); self.list.addItem(h); last = purpose
            it = QListWidgetItem("    " + name + ("" if os.path.basename(path) == name else f"    ({os.path.basename(path)})"))
            it.setData(Qt.UserRole, path); it.setToolTip(path); self.list.addItem(it)
            if self.list.currentItem() is None:
                self.list.setCurrentItem(it)
        self.list.itemDoubleClicked.connect(lambda _it: self.take())
        foot = QHBoxLayout()
        foot.addWidget(D.button("Another file...", None, lambda: self.other()))
        foot.addStretch(1)
        foot.addWidget(D.button("Cancel", None, self.reject))
        b = D.button("Read its styles", "primary", lambda: self.take()); b.setDefault(True); foot.addWidget(b)
        v.addLayout(foot)

    def take(self):
        it = self.list.currentItem()
        p = it.data(Qt.UserRole) if it is not None else None
        if p:
            self.path = p
            self.accept()
        return p

    def other(self):
        self.path = ""
        self.accept()


def effort_files(page):
    """The Word files in the open effort's Documents ([] with no effort, or none there)."""
    try:
        from .delivact import lib_of
        return SP.effort_files(lib_of(page.host))
    except Exception:  # noqa: BLE001  Documents that cannot be read: the file window is the way in
        diag.swallowed()
        return []


def source(page, pick=None):
    """The file to read: from the effort's Documents when it holds Word files, else a file window. pick (tests): a
    path to take, or "" for Another file.... Returns (path or None, the source window when one was made)."""
    files = effort_files(page)
    dlg = None
    if files:
        dlg = StyleSource(page, files)
        page.source_dialog = dlg
        if pick is None:
            if not dlg.exec():
                return None, dlg
        elif pick:
            dlg.path = pick
        else:
            dlg.path = ""
        if dlg.path:
            return dlg.path, dlg
    path, _f = QFileDialog.getOpenFileName(page, "Bring in styles: a Word document or template", "",
                                           "Word files and templates (*.docx *.dotx *.docm *.dotm)")
    return (path or None), dlg


def bring_in(page, path=None, run=True, pick=None):
    if path is None:
        path, _dlg = source(page, pick)
        if not path:
            return None
    try:
        rows = SP.judge(page.lib, SP.read(path), page.sid)
    except Exception as e:  # noqa: BLE001  a file Word cannot open either
        diag.swallowed()
        page.host.status(f"The styles in that file could not be read ({type(e).__name__}).")
        return None
    if not rows:
        page.host.status("That file holds no paragraph or character styles.")
        return None
    dlg = StyleImport(page, path, rows)
    page.import_dialog = dlg
    if run:
        dlg.exec()
    return dlg
