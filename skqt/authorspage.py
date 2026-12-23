"""Authors in Qt (4.99.0; step A1 of the setup-to-the-author-packet direction, UX decision 98): the proposal manager's
page. One row per author with what is out, what is back and what is late, late first, and a line for the whole effort
above. Pick a row for that person's items. It contacts nobody: it shows what the effort's record says.

4.100.0 (A2; decisions 94, 101): the page's one send is Send author packets..., one Word file per author
(authorpacket.py) with their assignment, their tasks (storyboards, then data calls) and what they need to know, for
the authors picked or for everyone it should go to now. A packet carries the data calls in the box the Data calls page
reads, so Read answers... takes a returned packet. A call opens in the Data calls page's own window.

4.101.0 (A3; decisions 93, 94): Read answers... reads a returned packet in one go (authorback.py): the data call
answers and the storyboard boxes, each by its code; reading a file twice changes nothing. A storyboard that went out
is on its lead's row, Out until it is ready, then Back, and Late past its section's date; it is in the items with the
data calls, and opens to show what it holds.

4.102.0 (A4; decision 97, open item 63 k): the page has two tabs, Authors and Question log (questionlog.py: what
authors asked in their packets, and the answers that ride out with the next one). The window a returned storyboard
opens in has Ask for it again..., which sets it back so the next packet asks for it. Rules only (No AI); nothing
leaves the PC.

4.117.0 (M3 of claude/stationkeeper-effort-menu-direction.md; Nicholas "Agreed", 2026-12-05 00:13 MT): Authors is a tab
of the Overview, not a menu entry. The two tabs inside it are a switch at its top, Authors | Questions, the side that
is on shown filled (switch()); the Overview's at-a-glance carries the whole-effort line and opens it.

4.319.0 (AU-1 of the same page, open item 251; his words 2026-12-23, "add a data call is not waht i was expecting in the
authors tab", and his card pick, "Add people first"): the tab starts with people. Add people... puts names on the
effort's own list (people.add_names); everyone on it has a row, No Section Yet until they lead or write one, with a
button to Matrix, the one place a lead is set. Add a data call... is under More only while the pages set aside show."""
import datetime, os

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QFileDialog, QHBoxLayout, QHeaderView, QInputDialog,
                               QPlainTextEdit, QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

import authorback as AB
import authorpacket as AP
import authorsout as AO
import datacalls as DC
import diag
from . import design as D
from .commandbar import CommandBar
from counted import s as _pl
from saydate import day as say_day

COLS = ("Author", "Out", "Back", "Late", "Not sent yet", "Next due", "Sections")
ITEM_COLS = ("Item", "Status", "Due", "For", "What we need")
EMPTY = ("No authors yet", "Add the people on this effort, then give each a section in Matrix.", "Add people...")


SB_NEED = "The storyboard: key message, approach, features with benefit and proof, a graphic idea"


def _things(row):
    """One author's items in the order to chase them: late, out, not sent yet, back; a storyboard before a data call."""
    def rank(x):
        if "code" in x:
            return (0 if x["late"] else 3 if x["back"] else 1, 0)
        return (0 if AO.is_late(x) else AO.ORDER.get(x.get("status", "Draft"), 2), 1)
    return sorted(list(row.get("sbs", [])) + list(row["calls"]), key=rank)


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
        outer = QVBoxLayout(self)
        outer.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); outer.setSpacing(D.SPACE["s"])
        sw = QHBoxLayout(); sw.setSpacing(D.SPACE["xs"]); self.sw = {}         # 4.117.0 (M3): Authors | Questions, a switch
        for i, (text, tip) in enumerate((("Authors", "Who has what out, what is back and what is late"),
                                         ("Questions", "What authors asked in their packets, and your answers. For a question to the customer, use the Q&A log."))):
            b = D.button(text, None, None, tip); b.setCheckable(True); b.setProperty("sk_switch", True)
            b.clicked.connect(lambda _c=False, k=i: self.switch(k)); sw.addWidget(b); self.sw[i] = b
        sw.addStretch(1)
        self.sw_row = QWidget(); self.sw_row.setLayout(sw); sw.setContentsMargins(0, 0, 0, 0); outer.addWidget(self.sw_row)
        self.tabs = QTabWidget(); outer.addWidget(self.tabs, 1)     # 4.102.0: Authors, Question log
        self.tabs.tabBar().hide(); self.tabs.currentChanged.connect(lambda i: self.mark_switch(i))
        first = QWidget()
        v = QVBoxLayout(first)
        v.setContentsMargins(0, D.SPACE["s"], 0, 0); v.setSpacing(D.SPACE["s"])
        self.bar = CommandBar()
        self.bar.primary("Send author packets...", lambda: self.send(),
                         "One Word file per author: their assignment, their tasks and what they "
                         "need to know. For the authors picked, or for everyone with something owed or changed when no row is "
                         "picked. Nothing is sent by the app: you send the files.")
        self.bar.add("Read answers...", lambda: self.read(), "Returned files, read in one go: each answer goes back to what was asked, "
                     "each storyboard box to its section's storyboard, and each question into the Question log. "
                     "Reading a file twice changes nothing.")
        self.bar.more("Add people...", lambda: self.add_people(), "Put names on this effort's people. Each has a row here, and "
                      "every list of names offers them.")
        self.a_call = self.bar.more("Add a data call...", lambda: self.add(), "Ask the author picked for what a section needs")
        v.addWidget(self.bar)
        self.line = D.label("", "label"); v.addWidget(self.line)
        self.table = D.head_like(_table(COLS, (220, 70, 70, 70, 110, 120)), range(1, 6), Qt.AlignCenter)
        self.table.itemSelectionChanged.connect(self.fill_items)
        v.addWidget(self.table, 3)
        self.who = D.label("", "muted", wrap=False)
        self.b_matrix = D.button("Give a section in Matrix", None, lambda: self.to_matrix(),        # 4.319.0
                                 "Opens Matrix, By section, where each section's lead is set in its Lead column")
        wr = QHBoxLayout(); wr.setContentsMargins(0, 0, 0, 0); wr.setSpacing(D.SPACE["m"])
        wr.addWidget(self.who); wr.addWidget(self.b_matrix); wr.addStretch(1); v.addLayout(wr)
        self.sent = D.label("", "muted", wrap=False); v.addWidget(self.sent); self.sent.hide()
        self.items = _table(ITEM_COLS, (130, 120, 110, 280))
        self.items.setSelectionMode(QAbstractItemView.SingleSelection)
        self.items.itemDoubleClicked.connect(lambda _i: self.open_item())
        v.addWidget(self.items, 2)
        from .questionlog import QuestionLog
        self.qlog = QuestionLog(self)
        self.tabs.addTab(first, "Authors"); self.tabs.addTab(self.qlog, "Question log")
        self.tabs.setTabToolTip(1, "What authors asked in their packets, and your answers. For a question to the customer, use the Q&A log.")
        self.empty = D.EmptyState(EMPTY[0], EMPTY[1], EMPTY[2], lambda: self.add_people())
        outer.addWidget(self.empty, 1)
        self.mark_switch(0)

    def switch(self, i):
        """4.117.0: Authors (0) or Questions (1)."""
        self.tabs.setCurrentIndex(i)
        self.mark_switch(i)
        return i

    def mark_switch(self, i):
        for k, b in self.sw.items():
            b.setChecked(k == i)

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
        self.rows = AO.rows(rec, self.M(), people=self.host.people()) if rec is not None else []
        import menufocus as MF
        from . import modes
        self.a_call.setVisible("datacalls" not in MF.hidden(modes.settings()))      # 4.319.0: set aside with its page
        loose = len(AO.unowned(rec)) if rec is not None else 0
        nq = self.qlog.fill()                                    # 4.102.0: the Question log, and how many wait on him
        import authorq as AQ
        still = AQ.counts(rec)["Open"] if rec is not None else 0
        self.tabs.setTabText(1, f"Question log ({still})" if still else "Question log")
        self.sw[1].setText(f"Questions ({still})" if still else "Questions")
        none = not self.rows and not nq
        self.tabs.setVisible(not none); self.sw_row.setVisible(not none)
        if none:
            self.sent.hide()
            self.tabs.setCurrentIndex(0)
        self.empty.setVisible(none)
        self.line.setText(AO.line(self.rows, loose))
        t = D.tokens()
        crit, muted = QColor(t.get("crit", "#B91C1C")), QColor(t["muted"])
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.rows))
        for r, row in enumerate(self.rows):
            secs, tip = AO.sections_text(row)
            vals = (row["name"], row["out"] or "", row["back"] or "", row["late"] or "", row["tosend"] or "", say_day(row["next"]), secs)
            for c, val in enumerate(vals):
                it = QTableWidgetItem(str(val))
                if 1 <= c <= 5:
                    it.setTextAlignment(Qt.AlignCenter)
                if c == 6 and tip:
                    it.setToolTip(tip)
                if row["late"] and c in (0, 3):
                    it.setForeground(crit)
                if c == 6 and not AO.has_section(row):
                    it.setForeground(muted)
                self.table.setItem(r, c, it)
        self.table.clearSelection()
        self.table.blockSignals(False)
        for n in keep[:1]:
            self.select(n)
        self.fill_items()
        return len(self.rows)

    def fill_items(self):
        sel = self.picked()
        self.calls = [x for row in sel for x in _things(row)]
        if not sel:
            self.who.setText("Pick an author to see their items.")
        else:
            names = sel[0]["name"] if len(sel) == 1 else f"{len(sel)} authors"
            self.who.setText(f"{names}: {len(self.calls)} item" + ("" if len(self.calls) == 1 else "s") if self.calls
                             else f"{names}: no section yet." if not any(AO.has_section(r) for r in sel)
                             else f"{names}: nothing out and nothing back yet.")
        self.b_matrix.setVisible(any(not AO.has_section(r) for r in (sel or self.rows)))
        sent = AP.last_text(self.rec(), sel[0]["name"]) if len(sel) == 1 else ""       # 4.100.0: when their packet last went
        self.sent.setText(sent + "." if sent else ""); self.sent.setVisible(bool(sent))
        t = D.tokens()
        crit = QColor(t.get("crit", "#B91C1C"))
        self.items.setRowCount(len(self.calls))
        for r, c in enumerate(self.calls):
            late = c["late"] if "code" in c else AO.is_late(c)
            if "code" in c:                                      # 4.101.0: a storyboard that went out in a packet
                status = ("Back, approved" if c["status"] == "Approved" else "Back") if c["back"] else \
                         "Out, begun" if c["status"] == "Drafting" else "Out"
                vals = (f"Storyboard {c['code']}", status + (", late" if late else ""), say_day(c["due"]), c["label"], SB_NEED)
            else:
                status = {"Draft": "Not sent yet", "Sent": "Out", "Answered": "Back", "Placed": "Back, placed"}.get(c.get("status", "Draft"), "")
                vals = (f"Data call {DC.code_of(c)}", status + (", late" if late else ""), say_day(c.get("due", "")),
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

    def add_people(self, answer=None):
        """4.319.0: names typed onto the effort's people (people.add_names, the one list every picker offers); the first one
        added is picked. Returns the names. answer (tests): the text typed."""
        from .people import add_names
        got = add_names(self.host, "Add people", parent=self, answer=answer)
        if got:
            self.switch(0)
            self.fill()
            self.table.clearSelection()
            self.select(got[0])
        return got

    def to_matrix(self):
        """4.319.0: Matrix By section, where a section's lead is set; the status line says how, for the person picked."""
        who = [r["name"] for r in self.picked() if not AO.has_section(r)]
        if self.host.go("matrix") is False or self.host.review is None:
            return False                                         # Matrix's own empty page says what it needs
        mp = self.host.matrix_page
        mp.switch("outline")
        if mp._lead_col >= 0:
            self.host.status("Double-click a section's Lead and pick " + (f"{who[0]}." if len(who) == 1 else "who writes it."))
        return True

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
        if "code" in self.calls[r]:
            return self.show_storyboard(self.calls[r], show=values is None)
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

    def send(self, folder=None, everyone=False):
        """One author packet per author (authorpacket.send_all): the authors picked, or everyone a packet should go to
        now (something owed, never sent one, or their last one has changed). Their data calls not sent yet become Out."""
        rec = self.rec()
        if rec is None:
            return []
        sel = [] if everyone else self.picked()
        M = self.M()
        ppl = AP.people(rec, M)
        want = {AO.key(r["name"]) for r in sel}
        names = [n for n in ppl if (not sel or AO.key(n) in want) and AP.wanted(rec, M, n, ppl[n])]
        if not names:
            self.host.status("Nothing is owed by " + ", ".join(r["name"] for r in sel) + ", and nothing changed since their last packet."
                             if sel else "Nobody is owed a packet: no section has a lead or a writer yet.")
            return []
        if folder is None:
            start = self.host.out_path("kickoff_packets") if self.host.effort_path else os.path.expanduser("~")
            folder = QFileDialog.getExistingDirectory(self, "Folder for the author packets", start)
            if not folder:
                return []
            folder = os.path.join(folder, f"Author packets {datetime.datetime.now():%Y-%m-%d %H%M}")
        from .kickoffview import marking_of
        from .sharedfacts import effort_list
        try:
            out = AP.send_all(folder, rec, M, effort=self.host.effort_name or "", marking=marking_of(self.host), names=names,
                              effort_list=effort_list(self.host))
        except PermissionError:
            self.host.status("A packet with that name is open in Word. Close it, then send again.")
            return []
        diag.activity("author_packets_sent", n=len(out))
        self.host.status(f"{len(out)} author packet{_pl(len(out))}, one Word file per author, in {folder}. Send each to its author.")
        self.fill()
        return out

    def show_storyboard(self, x, show=True):
        """What a storyboard holds, to read (it is filled in by its author, in the packet). Returns the text."""
        import storyboard as SB
        sb = SB.get(self.rec(), x["label"])
        cur = AB.held(self.rec(), x["label"])
        text = "\n\n".join(f"{lab}\n{cur[k] or '(nothing yet)'}" for k, lab, _p in AP.BOXES)
        text += f"\n\nStatus: {sb['status']}" + (f". Last changed by {sb['by']}, {say_day(sb['at'])}." if sb.get("by") else ".")
        if show:
            d = QDialog(self); d.setWindowTitle(f"Storyboard {x['code']}: {x['label']}"); d.resize(640, 520)
            lay = QVBoxLayout(d)
            box = QPlainTextEdit(text); box.setReadOnly(True); lay.addWidget(box)
            row = QHBoxLayout()
            if sb["status"] == "Ready for review":               # 4.102.0 (63 k): the one way to ask for it again
                row.addWidget(D.button("Ask for it again...", "ghost", lambda: (self.ask_again(x), d.accept()),
                                       "Set it back to drafting: the lead's next packet asks for it again, with your note"))
            row.addStretch(1); row.addWidget(D.button("Close", "primary", d.accept))
            lay.addLayout(row)
            d.exec()
        return text

    def ask_again(self, x, note=None):
        """Ask for a returned storyboard again: it is owed once more, and the next packet says why (authorback.ask_again)."""
        rec = self.rec()
        if rec is None:
            return False
        if note is None:
            note, ok = QInputDialog.getText(self, f"Ask for storyboard {x['code']} again", "What should change? It leads the author's next packet.")
            if not ok:
                return False
        if not AB.ask_again(rec, x["label"], note):
            self.host.status(f"Storyboard {x['code']} is not back yet, or is approved: nothing was changed.")
            return False
        diag.activity("storyboard_asked_again")
        self.host.status(f"Storyboard {x['code']} is asked for again. Send author packets... sends it to its lead.")
        self.fill()
        return True

    def read(self, paths=None):
        """Returned files, read in one go: data call answers and storyboard boxes (authorback.read_files)."""
        rec = self.rec()
        if rec is None:
            return None
        if paths is None:
            paths, _ = QFileDialog.getOpenFileNames(self, "Returned files", os.path.expanduser("~"), "Word (*.docx)")
            if not paths:
                return None
        got = AB.read_files(rec, self.M(), paths)
        diag.activity("author_files_read", n=got["answered"] + got["storyboards"] + got["questions"])
        self.host.status(AB.said(got))
        self.fill()
        return got
