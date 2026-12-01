"""Authors in Qt (4.99.0; step A1 of the setup-to-the-author-packet direction, UX decision 98): the proposal manager's
page. One row per author with what is out, what is back and what is late, late first, and a line for the whole effort
above. Pick a row for that person's items. It contacts nobody: it shows what the effort's record says.

In A1 the only items are data calls (datacalls.py), so the page's one action is their existing send, Send data
calls..., for the authors picked or for everyone with something open. Read answers... is the Data calls page's own
read, here because that page is set aside (menufocus). A call opens in the Data calls page's own window. The author
packet (A2 to A4) arrives later. Rules only (No AI); nothing leaves the PC."""
import datetime, os

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QFileDialog, QHeaderView, QTableWidget, QTableWidgetItem, QVBoxLayout,
                               QWidget)

import authorsout as AO
import datacalls as DC
import diag
from . import design as D
from .commandbar import CommandBar

COLS = ("Author", "Out", "Back", "Late", "Not sent yet", "Next due", "Sections")
ITEM_COLS = ("Item", "Status", "Due", "For", "What we need")
EMPTY = ("No authors yet", "An author is anyone who leads or writes a section in Setup, or who owns a data call.", "Add a data call...")


def _table(cols, widths):
    """A read-only table. The last column takes the room that is left, as every table in the app does."""
    t = QTableWidget(0, len(cols)); t.setHorizontalHeaderLabels(cols)
    t.verticalHeader().setVisible(False); t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.horizontalHeader().setStretchLastSection(True)
    for c, wd in enumerate(widths):
        t.horizontalHeader().setSectionResizeMode(c, QHeaderView.Interactive)
        t.setColumnWidth(c, wd)
    return t


class AuthorsPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.rows, self.calls = [], []
        v = QVBoxLayout(self)
        v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); v.setSpacing(D.SPACE["s"])
        self.bar = CommandBar()
        self.bar.primary("Send data calls...", lambda: self.send(),
                         "One Word file per person with their open data calls, for the authors picked, or for everyone with "
                         "something open when no row is picked. Nothing is sent by the app: you send the files.")
        self.bar.add("Read answers...", lambda: self.read(), "Returned files: each answer goes back on its data call")
        self.bar.more("Add a data call...", lambda: self.add(), "Ask the author picked for what a section needs")
        v.addWidget(self.bar)
        self.line = D.label("", "label"); v.addWidget(self.line)
        self.table = _table(COLS, (220, 70, 70, 70, 110, 120))
        self.table.itemSelectionChanged.connect(self.fill_items)
        v.addWidget(self.table, 3)
        self.who = D.label("", "muted", wrap=False); v.addWidget(self.who)
        self.items = _table(ITEM_COLS, (130, 120, 110, 280))
        self.items.setSelectionMode(QAbstractItemView.SingleSelection)
        self.items.itemDoubleClicked.connect(lambda _i: self.open_item())
        v.addWidget(self.items, 2)
        self.empty = D.EmptyState(EMPTY[0], EMPTY[1], EMPTY[2], lambda: self.add())
        v.addWidget(self.empty, 1)

    # ------------------------------------------------------------ data
    def rec(self):
        import effortrec as R
        return R.Record(self.host.ws.root) if self.host.ws is not None else None

    def M(self):
        return getattr(self.host.review, "M", None) if getattr(self.host, "review", None) is not None else None

    def refresh(self):
        self.fill()

    def picked(self):
        """The author rows selected, in the table's order."""
        return [self.rows[r] for r in sorted({i.row() for i in self.table.selectedIndexes()}) if r < len(self.rows)]

    def select(self, name):
        for r, row in enumerate(self.rows):
            if AO.key(row["name"]) == AO.key(name):
                self.table.selectRow(r)
                return True
        return False

    def fill(self):
        rec = self.rec()
        keep = [r["name"] for r in self.picked()]
        self.rows = AO.rows(rec, self.M()) if rec is not None else []
        loose = len(AO.unowned(rec)) if rec is not None else 0
        none = not self.rows
        for x in (self.bar, self.line, self.table, self.who, self.items):
            x.setVisible(not none)
        self.empty.setVisible(none)
        self.line.setText(AO.line(self.rows, loose))
        t = D.tokens()
        crit = QColor(t.get("crit", "#B91C1C"))
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.rows))
        for r, row in enumerate(self.rows):
            secs, tip = AO.sections_text(row)
            vals = (row["name"], row["out"] or "", row["back"] or "", row["late"] or "", row["tosend"] or "", row["next"], secs)
            for c, val in enumerate(vals):
                it = QTableWidgetItem(str(val))
                if 1 <= c <= 5:
                    it.setTextAlignment(Qt.AlignCenter)
                if c == 6 and tip:
                    it.setToolTip(tip)
                if row["late"] and c in (0, 3):
                    it.setForeground(crit)
                self.table.setItem(r, c, it)
        self.table.clearSelection()
        self.table.blockSignals(False)
        for n in keep[:1]:
            self.select(n)
        self.fill_items()
        return len(self.rows)

    def fill_items(self):
        sel = self.picked()
        self.calls = [c for row in sel for c in row["calls"]]
        if not sel:
            self.who.setText("Pick an author to see their items.")
        else:
            names = sel[0]["name"] if len(sel) == 1 else f"{len(sel)} authors"
            self.who.setText(f"{names}: {len(self.calls)} item" + ("" if len(self.calls) == 1 else "s") if self.calls
                             else f"{names}: nothing out and nothing back yet.")
        t = D.tokens()
        crit = QColor(t.get("crit", "#B91C1C"))
        self.items.setRowCount(len(self.calls))
        for r, c in enumerate(self.calls):
            late = AO.is_late(c)
            status = {"Draft": "Not sent yet", "Sent": "Out", "Answered": "Back", "Placed": "Back, placed"}.get(c.get("status", "Draft"), "")
            vals = (f"Data call {DC.code_of(c)}", status + (", late" if late else ""), c.get("due", ""),
                    " / ".join(x for x in (c.get("section", ""), c.get("req", "")) if x), c.get("question", ""))
            for k, val in enumerate(vals):
                it = QTableWidgetItem(val)
                if late and k in (1, 2):
                    it.setForeground(crit)
                self.items.setItem(r, k, it)

    # ------------------------------------------------------------ actions
    def _sections(self):
        M = self.M()
        if M is None:
            return []
        import compliance as C
        return [C.outline_label(o) for o in M.outline]

    def add(self, values=None):
        """A new data call, for the author picked. The Data calls page's own window and its own add."""
        rec = self.rec()
        if rec is None:
            return None
        sel = self.picked()
        if values is None:
            from .datacallspage import CallDialog
            d = CallDialog(self, {"owner": sel[0]["name"] if sel else ""}, self.host.people(), self._sections())
            if d.exec() != QDialog.Accepted:
                return None
            values = d.values()
        cid = self.host.datacalls_page.add(values)
        self.fill()
        if cid and values.get("owner"):
            self.select(values["owner"])
        return cid

    def open_item(self, values=None):
        """The item picked, in the Data calls page's own window; a change is kept as that page keeps it."""
        rec = self.rec()
        r = self.items.currentRow()
        if rec is None or not 0 <= r < len(self.calls):
            return False
        c = DC.get(rec, self.calls[r]["id"])
        if c is None:
            return False
        if values is None:
            from .datacallspage import CallDialog
            d = CallDialog(self, c, self.host.people(), self._sections())
            if d.exec() != QDialog.Accepted:
                return False
            values = d.values()
        DC.update(rec, c["id"], **values)
        self.fill()
        return True

    def send(self, folder=None):
        """One Word file per person with their open data calls (datacalls.export_all): the authors picked, or everyone
        with something open. Their calls not sent yet become Out."""
        rec = self.rec()
        if rec is None:
            return []
        sel = self.picked()
        every = DC.owners(rec)
        owners = [o for o in every if AO.key(o) in {AO.key(r["name"]) for r in sel}] if sel else every
        if not owners:
            self.host.status("Nothing is open for " + ", ".join(r["name"] for r in sel) + "." if sel else "No open data call has an owner yet.")
            return []
        if folder is None:
            start = self.host.out_path("data_calls") if self.host.effort_path else os.path.expanduser("~")
            folder = QFileDialog.getExistingDirectory(self, "Folder for the data call files", start)
            if not folder:
                return []
            folder = os.path.join(folder, f"Data calls {datetime.datetime.now():%Y-%m-%d %H%M}")
        from .custqapage import export_info
        out = DC.export_all(folder, rec, effort=self.host.effort_name or "", marking=export_info(self.host, rec).get("marking", ""), owners_=owners)
        diag.activity("data_calls_sent", n=len(out))
        self.host.status(f"{len(out)} Word file(s), one per person, in {folder}. Send each to its author.")
        self.fill()
        return out

    def read(self, paths=None):
        """Returned files, read by the Data calls page's own read."""
        got = self.host.datacalls_page.read(paths)
        self.fill()
        return got
