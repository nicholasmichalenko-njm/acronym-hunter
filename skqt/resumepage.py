"""Resumes, a tab of Drafts (4.369.0, RP-1 of claude/stationkeeper-tool-gaps-direction.md, "Resumes and past performance check",
open item 301; Nicholas's cards of 2026-12-28: "Its own tab under Drafts", "The app shows it, you decide"). It lists the effort's
resumes, reads them when he presses Read the Files, and shows what stands under each heading of his blank template. He marks each
cell OK, Needs a Change or Not Needed. It never says whether a resume is good enough, and no file is changed.

resumeread.py reads, resumeheads.py holds the headings (Global), resumecheck.py holds the effort's resumes and answers."""
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QInputDialog, QLineEdit, QMenu, QPlainTextEdit, QSplitter, QVBoxLayout, QWidget

import diag
import draftvols as DV
import resumeasks as RA
import resumecheck as RC
import resumeheads as RH
import resumeread as RR
from . import design as D, docpicker, offthread
from .adaptive import FlowLayout, ShownStack
from .commandbar import CommandBar
from .resumegrid import Grid

TOOL = "resumes"


class CellPanel(QWidget):
    """The whole text of the cell picked, and his answer on it."""

    def __init__(self, page):
        super().__init__()
        self.page = page
        v = QVBoxLayout(self); v.setContentsMargins(0, D.SPACE["s"], 0, 0); v.setSpacing(D.SPACE["s"])
        self.head = D.label("", "h3"); self.head.setTextFormat(Qt.PlainText); self.head.setProperty("sk_case", "keep"); v.addWidget(self.head)
        self.asks = D.label("", "muted"); self.asks.setTextFormat(Qt.PlainText); v.addWidget(self.asks)
        self.text = QPlainTextEdit(); self.text.setReadOnly(True); self.text.setMinimumHeight(64); v.addWidget(self.text, 1)
        self.text.setAccessibleName("What the resume says under this heading"); self.text.setTabChangesFocus(True)
        self.maybe = D.label("", None); self.maybe.setTextFormat(Qt.PlainText)
        self.b_same = D.button("Same Heading", None, lambda: page.accept(), "In this resume only: read what stands under it")
        self.b_not = D.button("Not the Same", "ghost", lambda: page.accept(""), "Forget it: this resume does not have the heading")
        m = QHBoxLayout(); m.addWidget(self.maybe, 1); m.addWidget(self.b_same); m.addWidget(self.b_not); v.addLayout(m)
        f = QWidget(); r = FlowLayout(f, D.SPACE["s"]); v.addWidget(f)
        self.b_ok = D.button("OK", None, lambda: page.mark(RC.OK))
        self.b_change = D.button("Needs a Change", None, lambda: page.mark(RC.CHANGE))
        self.b_none = D.button("Not Needed", None, lambda: page.mark(RC.NOT), "This person does not need it")
        for b, st in ((self.b_ok, "ok"), (self.b_change, "warn"), (self.b_none, "muted")):
            b.setCheckable(True)
            D.themed(b, lambda t, st=st: f"QPushButton:checked{{border:2px solid {t[st]};color:{t[st]};font-weight:600}}")
        self.note = QLineEdit(); self.note.setPlaceholderText("What needs to change"); self.note.setAccessibleName("What needs to change")
        self.note.setMinimumWidth(280); self.note.returnPressed.connect(lambda: page.mark(RC.CHANGE, keep=True))
        for w in (self.b_ok, self.b_none, self.b_change, self.note):
            r.addWidget(w)

    def _room(self):
        """Tall enough for every line the answers wrap to (a small window at Size 150%)."""
        tall = self.layout().totalMinimumHeightForWidth(self.width())
        if tall != self.minimumHeight():
            self.setMinimumHeight(tall)

    def resizeEvent(self, e):
        super().resizeEvent(e); self._room()

    def show_cell(self, f, head, asks=()):
        on = f is not None and head is not None
        c = RC.cell(f, head) if on else None
        read = on and c["st"] != RC.UNREAD
        a, b = RC.who(f) if f is not None else ("", "")
        self.head.setText(f"{a}{', ' + b if b else ''}: {head['name']}" if on else a or "Pick a cell to see all of its words")
        self.asks.setText("The RFP asks for: " + "; ".join(asks)); self.asks.setVisible(bool(on and asks))
        self.text.setVisible(on or bool(f and f["error"]))
        self.text.setPlainText((c["text"] or (c["maybe"] and c["under"]) or RC.SAYS.get(c["st"], "")) if on else (f or {}).get("error", ""))
        named = f["renamed"].get(head["id"], "") if on else ""
        ask = bool(on and c["maybe"])
        self.maybe.setText(f"This resume has \u201c{c['maybe']}\u201d. Its words are shown above. Is it {head['name']}?" if ask
                           else f"Called \u201c{named}\u201d in this resume." if named else "")
        self.maybe.setVisible(ask or bool(named)); self.b_same.setVisible(ask); self.b_not.setVisible(bool(named))
        mk = c["mark"] if on else ""
        for x, st in ((self.b_ok, RC.OK), (self.b_change, RC.CHANGE), (self.b_none, RC.NOT)):
            x.setVisible(on); x.setChecked(mk == st); x.setEnabled(bool(read) and (st != RC.OK or c["st"] == RR.TEXT))
        self.b_ok.setToolTip("" if not read or c["st"] == RR.TEXT else "There are no words under this heading to call OK")
        self.note.setVisible(on); self.note.setEnabled(bool(read)); self.note.setText(c["note"] if on else "")
        self._room()


class ResumePage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host, self.store, self.heads, self.lib, self.opened, self._was = host, None, [], None, "", ("", "")
        self.extra_files, self.asked = [], {}
        v = QVBoxLayout(self); v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); v.setSpacing(D.SPACE["m"])
        self.stack = ShownStack(); v.addWidget(self.stack, 1)
        self.no_heads = D.EmptyState("Which headings should a resume have?", "Pick your blank resume template. Its headings become the columns here.",
                                     "Read a Template...", lambda: self.read_template(), ("Type Them Instead", lambda: self.headings()))
        self.no_files = D.EmptyState("No resumes yet", "Pick them from Documents. Nothing is read until you say so.", "Add Resumes...", lambda: self.add(),
                                     ("Headings...", lambda: self.headings(), "The headings every resume should have"))
        self.held = D.EmptyState("The resumes can't be read right now", "Another program is holding this effort's file. Nothing is lost.", "Try Again", lambda: self.refresh())
        self.work = QWidget(); w = QVBoxLayout(self.work); w.setContentsMargins(0, 0, 0, 0); w.setSpacing(D.SPACE["s"])
        self.bar = CommandBar(); w.addWidget(self.bar)
        self.bar.add("Add Resumes...", lambda: self.add(), "Pick them from Documents")
        self.bar.add("Headings...", lambda: self.headings(), "The headings every resume should have: one Global list")
        self.bar.add("What the RFP Asks For...", lambda: self.ask_for(), "The items and minimums in the customer documents, for you to confirm")
        self.bar.export("Resumes to Excel...", lambda: self.export(), "Every cell with your answer and note")
        self.b_read = self.bar.primary("Read the Files", lambda: self.read(), "Read the newest version of each resume. Nothing in them is changed")
        self.split = QSplitter(Qt.Vertical); self.split.setChildrenCollapsible(False); w.addWidget(self.split, 1)
        self.grid, self.panel = Grid(), CellPanel(self)
        self.split.addWidget(self.grid); self.split.addWidget(self.panel); self.split.setStretchFactor(0, 3); self.split.setStretchFactor(1, 1)
        self.grid.setMinimumHeight(160); self.split.setSizes([460, 230])
        self.grid.picked.connect(lambda *_a: self._moved()); self.grid.setContextMenuPolicy(Qt.CustomContextMenu)
        self.grid.customContextMenuRequested.connect(self._menu); self.grid.cellDoubleClicked.connect(lambda _r, c: self.open() if c == 0 else None)
        self.line = D.label("", "muted"); w.addWidget(self.line)
        self.also = D.label("", "muted"); self.also.setTextFormat(Qt.PlainText); w.addWidget(self.also)
        for x in (self.no_heads, self.no_files, self.held, self.work):
            self.stack.addWidget(x)

    # ------------------------------------------------------------ what is shown
    def refresh(self):
        ws = getattr(self.host, "ws", None)
        self.heads, self.lib = RH.load(self.host.config_dir), DV._library(ws)
        self.store = RC.Store(ws) if ws is not None else None
        self._draw()

    def _draw(self):
        files = self.store.files if self.store is not None else []
        self.stack.setCurrentWidget(self.held if self.store is not None and self.store.held else self.no_heads if not self.heads else self.no_files if not files else self.work)
        self.asked = {h["id"]: RA.of(self.store.asks, h["id"], self.heads) for h in self.heads} if self.store is not None else {}
        self.grid.show_rows(files, self.heads, self._under, self.asked)
        if files and self.heads and self.grid.currentRow() < 0:
            self.grid.setCurrentCell(0, 1)
        self._show()
        also = RA.of(self.store.asks, "", self.heads) if self.store is not None else []
        self.also.setText("The RFP also asks for, with no heading here: " + "; ".join(also) + "."); self.also.setVisible(bool(also))
        says = RC.says(RC.counts(files, self.heads))
        old = sum(1 for f in files if f["read"] and self._newer(f))
        self.line.setText(says + (f" {old} resume{'s have' if old != 1 else ' has'} a newer version. Press Read the Files." if old else ""))

    def _version(self, f):
        """(the document's newest version, its file) or (None, "")"""
        d = self.lib.doc(f["doc"]) if self.lib is not None else None
        v = self.lib.latest(d) if d and d.get("versions") else None
        return v, (self.lib.path_of(v) or "") if v else ""

    def _newer(self, f):
        v, _p = self._version(f)
        return bool(v) and v["id"] != (f["read"] or {}).get("version")

    def _under(self, f):
        if f["error"]:
            return f["error"], "crit"
        if f["read"] is None:
            return "", ""
        return ("Newer version not read yet", "warn") if self._newer(f) else (f["read"].get("label", ""), "muted")

    def now(self):
        """(the file, the heading) of the cell picked; either may be None."""
        doc, hid = self.grid.at(self.grid.currentRow(), self.grid.currentColumn())
        return (self.store.of(doc) if self.store is not None and doc else None), next((h for h in self.heads if h["id"] == hid), None)

    def _show(self):
        f, h = self.now()
        self._was = (f["doc"], h["id"]) if f is not None and h is not None else ("", "")
        self.panel.show_cell(f, h, self.asked.get(h["id"], ()) if h is not None else ())

    def _left(self):
        """A note typed on a cell and left without a button is kept, as Needs a Change; 4.371.0: on one already OK or Not
        Needed the answer stays and the note is kept with it. True when there was one."""
        n = self.panel.note
        if not (n.isModified() and n.text().strip() and self._was[0] and self.store is not None):
            return False
        n.setModified(False)
        store, (doc, hid) = self._fresh(), self._was
        f, h = store.of(doc), next((h for h in self.heads if h["id"] == hid), None)
        was = RC.cell(f, h)["mark"] if f is not None and h is not None else ""
        ok = store.mark(doc, hid, was if was in (RC.OK, RC.NOT) else RC.CHANGE, n.text(), self._me())
        self._kept()
        return ok

    def _moved(self):
        if self._left():
            self._draw()
        else:
            self._show()

    def hideEvent(self, e):
        super().hideEvent(e)
        if getattr(self.host, "ws", None) is not None and self.store is not None and self.store.path == self.host.ws.p(RC.FILE):
            self._left()

    @staticmethod
    def _me():
        from .modes import settings
        return ((settings() or {}).get("my_name") or "").strip()

    # ------------------------------------------------------------ the resumes listed
    def _fresh(self):
        """Another PC may have changed the effort's file since this page opened: changes go on top of what is there now."""
        self.store = RC.Store(self.host.ws)
        return self.store

    def _kept(self, ok=None):
        if not (self.store.saved if ok is None else ok):
            self.host.toast("That could not be saved. The effort's folder can't be written right now; try again in a moment.")
            return False
        return True

    def rows(self):
        have = {f["doc"] for f in self.store.files} if self.store is not None else set()
        return [r for r in docpicker.rows_for(self.host, TOOL) if r.id and r.id not in have]

    def add(self, ids=None):
        self._left()                                       # 4.371.0: the page is drawn again below, and a typed note went with it
        if ids is None:
            d = docpicker.window(self, TOOL, self.rows(), True, "Add", "Tick each resume. One file for each person.")
            ok = d.exec() == d.DialogCode.Accepted
            if d.adding:
                docpicker.add_from_pc(self, TOOL, then=lambda got: self.add(got))
                return []
            ids = [r.id for r in d.picked()] if ok else []
        if not ids:
            return []
        lib = self.lib = DV._library(self.host.ws)
        store, made = self._fresh(), []
        for i in ids:
            d = lib.doc(i) if lib is not None else None
            if d is not None and store.of(i) is None:
                store.add(i, d["name"]); made.append(i)
        self._draw()
        if made and self._kept():
            self.host.status(f"{len(made)} resume{'s' if len(made) != 1 else ''} added. Press Read the Files to read {'them' if len(made) != 1 else 'it'}.")
            diag.activity("resumes_added", n=len(made))
        return made

    def take_out(self, doc=None):
        self._left()
        f = self.now()[0] if doc is None else self.store.of(doc)
        if f is None:
            return
        self._fresh().take_out(f["doc"]); self._kept(); self._draw()

    def person(self, name=None):
        self._left()
        f = self.now()[0]
        if f is None:
            return
        if name is None:
            name, ok = QInputDialog.getText(self, "Who Is This Resume For?", "The person or the role, as you want to see it:", text=", ".join(x for x in RC.who(f) if x))
            if not ok:
                return
        f = self._fresh().of(f["doc"])
        if f is not None:
            f["who"] = " ".join(name.split()); self.store.save(); self._kept()
        self._draw()

    def open(self):
        from .dochub import open_path
        f = self.now()[0]
        return open_path(self, self._version(f)[1]) if f is not None else ""

    def menu(self):
        m, f = QMenu(self), self.now()[0]
        if f is not None:
            m.addAction("Open the File", self.open)
            m.addAction("Change the Name Shown...", self.person)
            m.addSeparator()
            m.addAction("Take Out of This List...", self.ask_out)
        return m

    def ask_out(self):
        from PySide6.QtWidgets import QMessageBox
        f = self.now()[0]
        if f is not None and QMessageBox.question(self, "Take Out of This List", f"Take {RC.who(f)[0]} out? Your answers on this resume go with it. The file stays on Documents.") == QMessageBox.Yes:
            self.take_out(f["doc"])

    def _menu(self, at):
        ix = self.grid.indexAt(at)
        if ix.isValid():
            self.grid.setCurrentCell(ix.row(), ix.column())
            self.menu().exec(self.grid.viewport().mapToGlobal(at))

    # ------------------------------------------------------------ the headings
    def read_template(self, path=None):
        if path is None:
            path, _f = QFileDialog.getOpenFileName(self, "Read a Blank Resume Template", "", "Word and PDF (*.docx *.docm *.dotx *.dotm *.pdf)")
        return self.headings(path) if path else None

    def headings(self, template=None):
        from .resumeheadsview import open_headings
        self._left()
        d = open_headings(self.host, self, template)
        if d.saved:
            self.refresh()
        return d

    # ------------------------------------------------------------ what the solicitation asks for (RP-2)
    def ask_for(self):
        from .resumeasksview import open_asks
        self._left(); self._fresh()
        return open_asks(self)

    def keep_asks(self, asks):
        store = self._fresh()
        store.asks = asks
        store.save(); self._kept(); self._draw()

    # ------------------------------------------------------------ reading
    def read(self, docs=None):
        """The newest version of each resume (or of these), read off the window's thread. Returns how many were read."""
        if self.store is None or not self.heads:
            return 0
        self._left()
        self.lib = DV._library(self.host.ws)
        jobs, heads = [], list(self.heads)
        for f in self.store.files:
            if docs is None or f["doc"] in docs:
                jobs.append((f["doc"], *self._version(f), dict(f["renamed"])))

        def work():
            out = {}
            for doc, v, path, renamed in jobs:
                try:
                    if not path:
                        raise RR.CannotRead("It is not on Documents any more.")
                    out[doc] = (v, RR.cells(RR.lines(path), heads, renamed), "")
                except RR.CannotRead as e:
                    out[doc] = (v, None, str(e))
                except Exception:  # noqa: BLE001  one file never stops the others
                    diag.swallowed()
                    out[doc] = (v, None, "It could not be read. Open it in Word, save it and read it again.")
            return out
        got = offthread.run(self.host, "Reading the Resumes", f"{len(jobs)} file{'s' if len(jobs) != 1 else ''}. Nothing in them is changed.", work)
        store, n = self._fresh(), 0
        for doc, (v, res, why) in got.items():
            f = store.of(doc)
            if f is None:
                continue
            if res is not None:
                RC.take(f, res, heads, v["id"], v.get("label", "")); n += 1
            else:
                RC.failed(f, why, (v or {}).get("id", ""), (v or {}).get("label", ""))
        store.save(); self._draw()
        bad = len(got) - n
        if self._kept() and docs is None:
            self.host.toast(f"{n} resume{'s' if n != 1 else ''} read." + (f" {bad} could not be read; the reason is under the name." if bad else ""))
        diag.activity("resumes_read", n=n)
        return n

    # ------------------------------------------------------------ his answers
    def mark(self, st, keep=False):
        """His answer on the cell picked; the same one again takes it back (keep: Enter in the note only saves it)."""
        f, h = self.now()
        if f is None or h is None:
            return False
        note = self.panel.note.text()
        was = RC.cell(f, h)
        if was["mark"] == st and not keep and (st != RC.CHANGE or note.strip() == was["note"]):
            st = ""
        self.panel.note.setModified(False)
        ok = self._fresh().mark(f["doc"], h["id"], st, note if st == RC.CHANGE else "", self._me())
        self._kept()
        self._draw()
        if ok and st:
            self.next()
        return ok

    def next(self):
        """On to the next cell with no answer, across and then down, and round again."""
        r, c, cols = self.grid.currentRow(), self.grid.currentColumn(), len(self.heads)
        n = len(self.store.files) * cols
        at = r * cols + c - 1
        for k in range(1, n):
            i = (at + k) % n
            f, h = self.store.files[i // cols], self.heads[i % cols]
            if RC.state(RC.cell(f, h)) in ("open", "missing"):
                self.grid.go(f["doc"], h["id"])
                return True
        return False

    def accept(self, words=None):
        """Renamed? is the same heading in this file ("" forgets it): the file is read again with it."""
        self._left()
        f, h = self.now()
        if f is None or h is None:
            return
        words = RC.cell(f, h)["maybe"] if words is None else words
        if self._fresh().of(f["doc"]) is None:              # taken out on another PC
            return self._draw()
        self.store.accept(f["doc"], h["id"], words)
        if self._kept():
            self.read({f["doc"]})

    # ------------------------------------------------------------ Excel
    def export(self, path=None):
        if path is None:
            path, _f = QFileDialog.getSaveFileName(self, "Resumes to Excel", self.host.out_path("resumes"), "Excel (*.xlsx)")
        if not path:
            return ""
        self._left()
        try:
            RC.export(path, self.store.files, self.heads, self.store.asks)
        except OSError:
            self.host.toast("The list could not be saved there. If it is open in Excel, close it and try again.")
            return ""
        self.host.toast(f"Saved {os.path.basename(path)}")
        diag.activity("resumes_exported", n=len(self.store.files))
        return path
