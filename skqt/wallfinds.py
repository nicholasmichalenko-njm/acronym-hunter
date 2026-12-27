"""Facts and Numbers' two groups past the wall itself (4.362.0, open item 294; claude/stationkeeper-little-used-features-
direction.md, "Facts and Numbers, every place a fact is stated").

Volumes Disagree (FE-1, factpairs): one row a pair, what is counted and each volume's number and sentence side by side. Use
This on a side puts that number on the wall; the other volume's sentence is then a place that disagrees. Both Right takes
the pair off until a number changes. In Your Other Files (FE-2, factfiles): one row a file that still has an old name or
value; opening the row shows the file on Documents.

The drafts' own text is checked at once. Our other files and the pictures are read on a worker thread, with a count and
Stop; what was read before a Stop is kept. An effort that closes meanwhile keeps nothing of it.
Plain Qt; rules only (No AI); nothing leaves the PC."""
import copy
import gc
import re
import types

from PySide6.QtCore import QObject, QThread, QTimer, Qt, Signal, Slot
from PySide6.QtWidgets import QAbstractItemView, QFrame, QGridLayout, QHBoxLayout, QHeaderView, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

import diag
import factfiles as FF
import factpairs as FP
import picreadings
from counted import s as _pl
from . import design as D
from . import progress as PR
from .closing import Reads

SHOWN = 20                                               # pairs drawn at a time; answering one brings the next
_AT = re.compile(r"\((\d+) of \d+\)$")
NOTHING = {"files": [], "pics": {}, "pictures": 0, "unread": [], "stopped": False}


class _Read(Reads, QThread):
    """Our other files and the drafts' pictures, read on their own thread; the finds are worked out there too."""
    said = Signal(str)
    reads = True

    def __init__(self, files, drafts, data):
        super().__init__()
        self.files, self.drafts, self.stop_asked, self.res = files, drafts, False, None
        self.rec = types.SimpleNamespace(data=copy.deepcopy(data))      # the facts as they are now, never the effort's own

    def run(self):
        try:
            done, got = self.reading(self.work)
            self.res = got if done else None
        except Exception as ex:  # noqa: BLE001  said on the page, by the window's thread
            self.res = ex

    def work(self):
        got = FF.read(self.files, self.drafts, self.said.emit, lambda: self.stop_asked)
        got["rows"], got["look"] = FF.found(self.rec, got)
        return got


class Finds(QObject):
    """The two groups on the page (page: skqt/wallpage.WallPage) and the reading."""

    def __init__(self, page):
        super().__init__(page)
        self.page, self.host = page, page.host
        self.pairs, self.more, self.worker, self._next, self.root = [], None, None, None, ""
        self.panel = PR.TaskPanel(self.stop, self.host)
        self.panel.stop_btn.setToolTip("Stop reading. What was read so far is kept")
        self.pairs_box, v = self._box("Volumes Disagree", "Two volumes give different numbers for the same thing. Use This puts a number on the "
                                      "wall, and the other place is listed above. Both Right takes the pair off.")
        self.pair_rows = QVBoxLayout(); self.pair_rows.setSpacing(D.SPACE["s"]); v.addLayout(self.pair_rows)
        self.pairs_more = D.label("", "muted"); v.addWidget(self.pairs_more)
        self.files_box, v = self._box("In Your Other Files", "Our other files on Documents that still have an old name or value. "
                                      "Double-click one to see it on Documents.")
        t = self.files = QTableWidget(0, 5); t.setHorizontalHeaderLabels(["File", "Old name or value", "Now", "Places", "Where"])
        t.verticalHeader().setVisible(False); t.setSelectionBehavior(QAbstractItemView.SelectRows); t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.setWordWrap(True); t.setMinimumHeight(160)
        D.head_like(t, (3,), Qt.AlignCenter)
        for c, wide in enumerate((220, 170, 170, 70)):
            t.setColumnWidth(c, wide)
        t.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        t.cellDoubleClicked.connect(lambda r, _c: self.open_row(r))
        v.addWidget(t)

    @staticmethod
    def _box(title, line):
        w = QWidget(); v = QVBoxLayout(w); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["xs"])
        v.addWidget(D.label(title, "label")); v.addWidget(D.label(line, "muted"))
        w.setVisible(False)
        return w, v

    # ------------------------------------------------------------ the groups
    def clear(self):
        self.pairs, self.more = [], None
        self.show_groups()

    def rows(self):
        return (self.more or {}).get("rows") or []

    def look(self):
        return (self.more or {}).get("look") or []

    def show_groups(self):
        while self.pair_rows.count():
            w = self.pair_rows.takeAt(0).widget()
            w.setParent(None); w.deleteLater()
        for p in self.pairs[:SHOWN]:
            self.pair_rows.addWidget(self._pair(p))
        rest = len(self.pairs) - SHOWN
        self.pairs_more.setText(f"{rest} more pair{_pl(rest)}, shown as these are answered." if rest > 0 else "")
        self.pairs_more.setVisible(rest > 0)
        self.pairs_box.setVisible(bool(self.pairs))
        t = self.files; t.setRowCount(0)
        for f in self.rows():
            k = t.rowCount(); t.insertRow(k)
            for c, text in enumerate((f["name"], f["old"], f["now"], str(f["places"]), f["first"])):
                it = QTableWidgetItem(text)
                if c == 1:
                    it.setForeground(D.color("crit"))
                if c == 3:
                    it.setTextAlignment(Qt.AlignCenter)
                t.setItem(k, c, it)
        t.resizeRowsToContents()
        self.files_box.setVisible(bool(self.rows()))

    def _pair(self, p):
        box = QFrame(); box.setProperty("card", True)
        g = QGridLayout(box); g.setContentsMargins(D.SPACE["m"], D.SPACE["s"], D.SPACE["m"], D.SPACE["s"]); g.setHorizontalSpacing(D.SPACE["l"])
        name = p["words"][:1].upper() + p["words"][1:]
        g.addWidget(D.label(name, "title"), 0, 0)
        both = D.button("Both Right", "ghost", lambda: self.both(p), "Each number is right where it stands. Asked again if either changes")
        both.setAccessibleName(f"Both Right: {name}")
        g.addWidget(both, 0, 1, Qt.AlignRight)
        for i, s in enumerate(p["sides"]):
            where = ", ".join(s["volumes"]) + (f", {s['section']}" if s["section"] and len(s["volumes"]) == 1 else "")
            head = QHBoxLayout(); head.setSpacing(D.SPACE["s"])
            head.addWidget(D.label(s["n"], "title", wrap=False)); head.addWidget(D.label(where, "muted"), 1)
            b = D.button("Use This", None, lambda i=i: self.use(p, i), f"Put {s['n']} on the wall. The other place is then listed as one that disagrees")
            b.setAccessibleName(f"Use This: {s['n']} {p['words']}, from {where}")
            head.addWidget(b)
            g.addLayout(head, 1, i)
            line = D.label(s["sentence"]); line.setTextFormat(Qt.PlainText); line.setTextInteractionFlags(Qt.TextSelectableByMouse)
            line.setAlignment(Qt.AlignTop | Qt.AlignLeft); g.addWidget(line, 2, i)
            g.setColumnStretch(i, 1)
        return box

    def use(self, p, i):
        r = self.page.rec()
        tid = FP.use(r, p, i) if r is not None else ""
        if tid:
            diag.activity("fact_pair_used")
            self.host.changed()
            self.page.refresh()
            QTimer.singleShot(0, self.page.again)        # after the button that was pressed is done with
        return tid

    def both(self, p):
        r = self.page.rec()
        if r is not None and FP.both_right(r, p):
            diag.activity("fact_pair_both_right")
            QTimer.singleShot(0, self.page.again)

    def drop_rows(self, ks):
        """Right as Written on whole files: their keys, and off the table."""
        rows = self.rows()
        gone = [rows[k] for k in sorted(ks) if 0 <= k < len(rows)]
        if gone:
            self.more["rows"] = [f for f in rows if f not in gone]
        return {k for f in gone for k in f["keys"]}

    def open_row(self, k):
        rows = self.rows()
        return self.open_doc(rows[k]["doc"]) if 0 <= k < len(rows) else False

    def open_doc(self, doc):
        """The file's row on Documents, whatever its list was narrowed to."""
        if self.host.go("library") is False:
            return False
        page = self.host.library_page
        if not page.select(doc):
            page.search.clear()
            __import__("skqt.docfocus", fromlist=["x"]).set_side(page, "all")
            if not page.select(doc):
                return False
        diag.activity("fact_file_opened")
        return True

    # ------------------------------------------------------------ the reading
    def busy(self):
        return self.worker is not None or self._next is not None

    def start(self, drafts):
        """Our other files and the drafts' pictures, read in the background. False when there are none."""
        ws, r = self.host.ws, self.page.rec()
        if ws is None or r is None:
            return False
        if self.worker is not None:                      # checked again meanwhile: the reading under way ends, and this one follows
            self.worker.stop_asked = True
        files = FF.ours(ws, drafts)
        if not FF.wanted(files, drafts):
            self.root, self._next = "", None              # nothing to read now: what an earlier reading brings is not kept
            if self.panel.state == "running":
                self.panel.stopped("Stopped")
            self.panel.dismiss()
            self.more = dict(NOTHING, rows=[], look=[])
            return False
        self.root = ws.root
        self._next = (files, drafts, {k: r.data.get(k) or [] for k in ("truths", "truth_ignored")})
        self.panel.start("Reading our other files and pictures", "Waiting for the reading under way to end" if self._others() else "")
        self._go()
        return True

    def _others(self):
        """Whether another reading uses the picture reader now: this one waits for it."""
        h = self.host
        return getattr(getattr(h, "acronym_page", None), "worker", None) is not None or getattr(getattr(h, "draft_reader", None), "worker", None) is not None

    @Slot()
    def _go(self):
        if self._next is None:
            return
        if self.worker is not None or self._others():
            QTimer.singleShot(500, self._go)
            return
        import app_gui as A
        import bgwork
        from .draftreader import _Alive
        (files, drafts, data), self._next = self._next, None
        if not picreadings.active():                     # the pictures' words are kept with the effort (as acrsession does)
            picreadings.use(self.root)
        A.CANCEL.clear()                                  # a Stop pressed on an earlier read is not meant for this one
        w = self.worker = _Read(files, drafts, data)
        w.root = self.root
        self.total, self.at, self.seen = FF.wanted(files, drafts), 0, 0
        self.first = self.total - len(files)              # the drafts with pictures, read first
        w.said.connect(self._said)
        w.finished.connect(self._done)                    # bound methods of a QObject: they run on the window's thread
        gc.collect(); gc.disable()                        # as bgwork: no cycle collection on a worker thread (window objects)
        bgwork._live.append(_Alive(w))
        diag.activity("fact_files_read")
        w.start()

    @Slot(str)
    def _said(self, text):
        if self.worker is not None and self._next is None:
            m = _AT.search(text)
            if m:                                        # a file: "Org chart (2 of 5)"; the drafts' pictures came before
                self.at = self.first + int(m.group(1)) - 1
            elif text.startswith("Pictures in "):
                self.seen += 1; self.at = min(self.first, self.seen) - 1
            self.panel.step(min(0.98, self.at / max(1, self.total)), text)

    def stop(self):
        if self._next is None and self.worker is not None:
            self.worker.stop_asked = True
        elif self._next is not None:                     # it had not begun
            self._next = None; self.root = self.root if self.worker is None else ""
            self._keep(dict(NOTHING, stopped=True, rows=[], look=[]))

    def drop(self):
        """The effort closes: the reading under way ends and nothing of it is kept."""
        self._next = None
        self.root = ""
        if self.worker is not None:
            self.worker.stop_asked = True
        if self.panel.state == "running":
            self.panel.stopped("Stopped")
        self.panel.dismiss()
        self.clear()

    @Slot()
    def _done(self):
        w = self.worker
        if w is None or w.isRunning():
            return
        self.worker = PR.let_go(w)
        __import__("bgwork").settle()
        ws = self.host.ws
        if ws is None or ws.root != w.root or self.root != w.root or self._next is not None:
            return                                       # the effort closed, another one is open, or a newer check waits its turn
        got = w.res
        if isinstance(got, Exception) or got is None:
            diag.activity("fact_files_failed")
            self.panel.failed("Our other files could not be read", type(got).__name__ if got is not None else "",
                              "The drafts were checked. Press Check the drafts to try the other files again.")
            self.page.again()
            return
        self._keep(got)

    def _keep(self, got):
        self.more = got
        if got["stopped"]:
            self.panel.stopped("Stopped", self.read_words(got), "What was read is listed. Press Check the drafts to read the rest.")
        else:
            self.panel.done("Read", self.read_words(got))
        self.page.again()

    @staticmethod
    def read_words(got):
        n, m = len(got["files"]), got["pictures"]
        return " and ".join([f"{n} other file{_pl(n)}"] * bool(n) + [f"{m} picture{_pl(m)}"] * bool(m)).capitalize() + " read." if n or m else ""
