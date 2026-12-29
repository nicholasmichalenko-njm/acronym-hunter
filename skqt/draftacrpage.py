"""Acronyms > First use (4.169.0, NT4 of claude/stationkeeper-acronyms-direction.md; his pick T3, 2026-12-09 10:24 MT:
first use gets "Its own tab"). Was Our drafts (4.4.0), whose First use... button opened the review in a window.

Each volume's newest draft is listed at the top (pick one); under it, that draft's first-use findings in reading order:
used before it is spelled out, spelled out again, never used again. Accept or Deny (4.250.0, AM5; were Fix and Leave as
it is), kept for the next draft. One bar, no More: Accept (main), Deny, Accept all of this kind, Next first use, Export. 4.197.0 (FU4): every finding and
its answer is written for the Word form at once (first_use_fixes.json, format 2), and the Word form's answers are read
back when a draft is shown (first_use_word.json); Save fixes for Word is gone. First use is judged in the paragraphs only: never a picture, a
text box or (4.169.0, his answer) a table. The drafts are read by Read again on Decide (check() here is that reading:
each volume against the list, its terms not in the list sent to Decide, the reading kept for Changes); a draft picked
here that was not read yet is read for its first use alone. The draft is never changed. Rules only (No AI); nothing
leaves the PC."""
import os

from PySide6.QtCore import Qt, Signal, Slot
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

import diag
import draftvols as DV
import firstusefix as FX
from . import design as D, programdocpick as PDP
from . import purposebox as PB
from .commandbar import CommandBar
from counted import s as _pl

COLS = ["Volume", "Draft", "Used before it is spelled out", "Spelled out again"]


VOL_SUB = "Each volume's newest draft on Documents. Pick a volume. Nothing in a draft is changed."
PROG_SUB = "The newest version of each Word file on the program's Documents. Pick one. Nothing in a document is changed."
MACRO = "First Use"                   # 4.197.0 (FU4): the Word form, Stationkeeper Macros 1.36.0


class DraftAcrPage(QWidget):
    reading = Signal(str)                  # 4.329.1: the file and picture being read, from the reading thread to _say

    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.rows, self._root = [], None
        self.reading.connect(self._say)
        v = QVBoxLayout(self)
        v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); v.setSpacing(D.SPACE["m"])
        from .acrdrafts import DraftsCheck
        rv = self.review = DraftsCheck(self)
        rv.page = host.acronym_page                         # the effort's acronym session, and its flags
        bar = self.bar = CommandBar()
        # 4.197.0 (FU4, his answer FUD1): Save fixes for Word leaves the bar; every answer is written for Word at once
        # 4.250.0 (AM5, his C41 and card of 2026-12-20): Accept and Deny in place of Fix and Leave as it is
        self.b_fix = bar.primary("Accept", lambda: rv.take(), "Accept this fix: kept for the next draft, written for the Word "
                                 f"form ({MACRO}) at once, and put in the copy as tracked changes at Export")
        self.b_leave = bar.add("Deny", lambda: rv.leave(), "No change here: kept for the next draft, not asked again"
                              + __import__("keys").tip("acr:fu_leave"))
        self.b_all = bar.add("Accept all of this kind", lambda: rv.take_all(), "Accept every finding in this group")
        rv.on_current = self._words
        bar.add("Next first use", lambda: rv.next_one(), "The next finding, in reading order"
                + __import__("keys").tip("acr:fu_next"))     # 4.281.0: a key named only once one is set
        # FT-B (his answer FT4, "Export copy button, opens in Word"): Fix writes no file; this writes the copy and opens it
        bar.add("Export copy with first-use changes", lambda: rv.export_copy(),
                "A copy of the draft with every Fix as tracked changes, beside the draft, opened in Word")
        v.addWidget(bar)
        self.card = D.Card("Each volume's draft", VOL_SUB)
        t = self.table = QTableWidget(0, len(COLS)); t.setHorizontalHeaderLabels(COLS)
        D.head_like(t, range(2, len(COLS)), Qt.AlignRight | Qt.AlignVCenter)
        t.verticalHeader().setVisible(False); t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.setSelectionBehavior(QAbstractItemView.SelectRows); t.setSelectionMode(QAbstractItemView.SingleSelection)
        t.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch); t.setMinimumHeight(84); t.setMaximumHeight(150)
        t.setColumnWidth(0, 220); t.setColumnWidth(2, 210); t.setColumnWidth(3, 150)
        t.itemSelectionChanged.connect(lambda: self.fix())
        self.card.add(t)
        self.said = self.card.add(D.label("Not read yet.", "muted"))
        from .draftoffers import Line                    # 4.174.0 (DH5): a volume folder's file is offered, never read
        self.offer = Line(host, lambda: self._filed(), lambda: self.M())
        v.addWidget(self.offer)
        v.addWidget(self.card)
        v.addWidget(rv, 1)
        self.empty = D.EmptyState("No drafts to read yet", "A draft is a Word file on Documents with the type Draft. File one "
                                  "there and it is read here. The newest Word file in a volume's folder (Drafts > Status > "
                                  "Volume folders...) is offered to it.",
                                  "Open Documents", lambda: self.host.go("library"))    # 4.176.0 (DC1): one way in
        v.addWidget(self.empty)
        self.deck_empty = D.EmptyState("The draft is a PowerPoint deck", "Copy Review reads it. This page reads Word files.",
                                       "Open Copy Review", lambda: self.host.go("techedit"))    # 4.371.0 (D91)
        v.addWidget(self.deck_empty)

    def _words(self, f):
        """UO-A: on a used-once finding the bar says Write it out here and Keep the acronym, and Fix all of this kind is
        off (his answer UO2: each place is his to decide)."""
        fix, leave = self.review.words(f)
        self.b_fix.setText(fix); self.b_leave.setText(leave)
        kind = (f or {}).get("kind")
        self.b_all.setEnabled(kind not in ("once", *PB.KINDS))
        self.b_fix.setEnabled(kind not in (PB.KEPT, PB.GONE))    # 4.315.0 (BD-E): nothing to put back

    # ------------------------------------------------------------ state
    def M(self):
        R = getattr(self.host, "review", None)
        return R.M if R is not None else None

    def session(self):
        ap = getattr(self.host, "acronym_page", None)
        if ap is None:
            return None
        if ap.session is None and self.host.ws is not None:
            try:
                ap.load()
            except Exception:  # noqa: BLE001
                diag.swallowed()
        if PDP.stale(ap):                                # 4.295.0 (PB-B): a new version, or another document picked
            ap.refresh()
        return ap.session

    def _drafts(self):
        self.session()
        return PDP.rows(self.host.acronym_page, DV.drafts(self.host.ws, self.M()))

    def refresh(self):
        self.setEnabled(self.host.ws is not None)
        if self.host.ws is None:
            return
        import programs as PG                            # 4.156.0 (P1): a program's drafts are its program documents
        prog = PG.holds(self.host.ws)
        self.card.title.setText("Each program document" if prog else "Each volume's draft")
        self.card.subtitle.setText(PROG_SUB if prog else VOL_SUB)
        key = (self.host.ws.root, (PDP.doc(self.host.acronym_page) or {}).get("path") if prog and self.session() is not None else None)
        if self._root != key or not any(r["file"] for r in self.rows):   # 4.295.0 (PB-B): in a program, the picked document alone;
            # 4.371.0: with no Word draft to read, Documents is looked at each time (a deck may have been added)
            self._root = key
            self.review.path = None
            self.rows = [dict(d, report=None, said="") for d in self._drafts()]
        self.offer.refresh()
        self.fill()
        self.fix()

    def _filed(self):
        """A draft was filed from its volume's folder: the rows are read again from Documents."""
        self.rows = [dict(d, report=None, said="") for d in self._drafts()]
        self.fill()
        self.fix()

    def showEvent(self, e):
        self.refresh()
        super().showEvent(e)

    # ------------------------------------------------------------ the check
    def check(self, only=None):
        """Read again: every draft, or only these volumes' (4.179.0, DC3: Read this draft again on Changes)."""
        M, s = self.M(), self.session()
        if self.host.ws is None:
            return None
        # 4.144.3 (Nicholas 2026-12-07): a draft is checked with or without a response structure
        if not any(d["file"] for d in self._drafts()):
            self.rows = [dict(d, report=None, said="") for d in self._drafts()]
            self.fill()
            import programs as PG
            self.said.setText("No program documents to read yet. Add them on Documents." if PG.holds(self.host.ws) else
                              DV.DECK_SAYS + "." if any(d.get("deck") for d in self.rows) else
                              "No drafts on Documents yet. Add a Word file there with the type Draft, or file the "
                              "one offered from a volume's folder.")
            return self.rows
        if PDP.on(self.host.acronym_page):               # 4.295.0 (PB-B): a program's documents are read one at a time
            mine = [d["volume"] for d in self._drafts()]
            only = mine if only is None else [v for v in only if v in mine]
        from .acrlayout import list_entries, first_use_terms
        import acrpage as P
        import draftcarry as DC                          # SF16 (4.167.4): every earlier decision holds in the next draft
        of = DC.how(s) if s is not None else None
        ws, entries = self.host.ws, list_entries(s) if s is not None else []
        reads = __import__("acrkeep").reads(s) if s is not None else None                    # 4.96.0
        terms = first_use_terms(s) if s is not None else None                                # 4.150.0 (FU0)
        settle = (lambda rep: (DC.apply(s, rep, of), rep)[1]) if s is not None else None      # 4.169.2

        def read():
            got = DV.check_acronyms(ws, M, entries, reads, self.reading.emit, terms, settle, only=only)   # 4.119.0: figures too
            for r in got:
                if r["report"] is not None:
                    r["places"] = DV.places_sent(r["file"], r["volume"], r["report"])
            return got
        try:                                              # 4.329.1 (Nicholas 2026-12-23: "it completely froze"): never on the
            from . import offthread as OT                 # window's thread; the window is covered and names the file being read
            new = OT.run(self.host, "Reading for acronyms", "Opening the document", read)
        finally:
            self.review.path = None                       # the draft shown is read again below
        if only is None:
            self.rows = new
        return self.took(new, of)

    def took(self, new, of=None, firsts=None):
        """What follows a reading (new: the rows just read): the earlier decisions applied, the terms not in the list sent
        to Decide, the reading kept for Changes, and each draft's version marked as read. 4.176.0 (DC1): split from
        check(), so a draft read in the background when it is filed (skqt/draftreader.py) is kept the same way, one
        draft at a time. firsts {volume: (report, file)}: a first check the Acronym Finder made, made again."""
        import draftcarry as DC
        import draftread as DRD
        import acrpage as P
        M, s = self.M(), self.session()
        if s is not None and of is None:
            of = DC.how(s)
        if new is not self.rows:                          # one draft, or a few: the other rows stay as they were read
            by, old = {r["volume"]: r for r in new}, {r["volume"]: r for r in self.rows}
            self.rows = [by.get(d["volume"]) or (old[d["volume"]] if d["volume"] in old and old[d["volume"]].get("file") == d["file"]
                                                 else dict(d, report=None, said="")) for d in self._drafts()]   # 4.235.0: a volume never read
            self.review.path = None
        if s is not None:
            import acrfirstcheck as FC
            for v, (rep, path) in (firsts or {}).items():
                DC.apply(s, rep, of)
                FC.put(s.ws, v, rep, path)
        jobs = {j["volume"]: j for j in DRD.jobs(self.host.ws, M)}
        added, held = 0, {}
        for r in new:
            rep = r["report"]
            if rep is None:
                continue
            if s is not None:
                held.update(DC.apply(s, rep, of))
                added += DV.send_unlisted(s, r["volume"], rep, r.get("file"), r.pop("places", None))
                # each term's uses in this volume, text and figures (Where it goes; 4.121.0: Found in on The list, and
                # the volume's earlier entries go, so a term the draft no longer uses is no longer marked for it)
                __import__("acrfound").record(s.ws, r["volume"], rep)
                __import__("poorpics").drafted(s.ws, r["volume"], r["file"], rep.get("figures"))      # 4.373.0 (PR-2)
                j = jobs.get(r["volume"])
                j = j if j is not None and j["file"] == r["file"] else None
                import acrchecks as AK                            # 4.123.0 (AC3); 4.178.0 (DC2): one reading per draft
                AK.add(s.ws, r["volume"], AK.snapshot(rep, r["file"]), **({"doc": j["doc"], "version": j["version"]} if j else {}))
                __import__("acrflags").recheck(s.ws, r["volume"], r["file"])     # 4.138.0 (FL2): Fixed in this draft, or Still there
                P.note(s.ws, f"{r['volume']} checked", to_fix=sum(1 for f in rep["findings"] if f["kind"] != "unlisted"))
                if j is not None:                                  # 4.176.0 (DC1): this version of the draft is read
                    DRD.mark(s.ws, j)
        back = 0
        if s is not None and getattr(s, "effort", None) is not None:      # 4.211.1 (UO-B): a written-out term used again
            import writtenout as WO
            for r in new:
                if r["report"] is not None:
                    got = FX.answers(s.ws, r["volume"])
                    back += WO.settle(s.effort, r["volume"], r["report"], [dict(term=f["term"], kind=f["kind"], answered=got.get(
                        FX.key(f), "")) for f in r["report"]["findings"] if f.get("kind") == "once"])
        if s is not None and getattr(s, "effort", None) is not None:      # 4.174.0 (DH5): a term's volumes come from the drafts
            import draftoffer as DO
            if DO.sync_volumes(s.effort, s.ws, [r["volume"] for r in new if r["report"] is not None]) or back:
                s._save_effort_list()
            if back:
                s.apply_effort()
        got = sum(1 for r in self.rows if r["report"] is not None)
        n_pend = len(DV.pending(s)) if s is not None else 0   # WF5 (4.167.2): the count says what is listed below
        figs = [(r["report"] or {}).get("figures") or {} for r in self.rows if r["report"] is not None]
        pics, kept = sum(f.get("pictures", 0) for f in figs), sum(f.get("kept", 0) for f in figs)
        only = sorted({t for r in self.rows for t in ((r["report"] or {}).get("only_in_figure") or [])})
        self.said.setText(f"{got} of {len(self.rows)} volume{_pl(len(self.rows))} read, text and figures."
                          + (f" {pics} picture{_pl(pics)} in the drafts" + (f", {kept} unchanged since the last check." if kept else ".")
                             if pics else "")
                          + (f" {n_pend} term{_pl(n_pend)} not in the list are on Decide." if n_pend else "")
                          + DC.said(held)
                          + (f" Used only in a figure, so still to spell out in the text: {', '.join(only)}." if only else ""))
        try:
            ap = self.host.acronym_page
            ap.fill()
        except Exception:  # noqa: BLE001
            diag.swallowed()
        self.fill()
        self.fix()
        diag.activity("draft_acronyms_checked", n=got, added=added)
        return self.rows

    @Slot(str)
    def _say(self, text):
        """4.119.0: what the check is reading, while it reads (a large draft's pictures move the line)."""
        self.said.setText(str(text))
        from . import offthread as OT
        if OT.busy(self.host):                            # 4.329.1: said from the reading thread; the cover says it, and
            self.host.overlay.detail.setText(str(text))   # the window's own loop is running
        if getattr(self, "echo", None):                   # 4.169.2: Decide says the file being read too
            self.echo(str(text))
        if OT.busy(self.host):
            return
        from PySide6.QtCore import QEventLoop
        from PySide6.QtWidgets import QApplication
        QApplication.processEvents(QEventLoop.ExcludeUserInputEvents)

    def fill(self):
        t = self.table
        keep = t.currentRow()
        t.blockSignals(True)
        t.setRowCount(0)
        for r in self.rows:
            i = t.rowCount(); t.insertRow(i)
            n = DV.acr_counts(r["report"]) if r["report"] is not None else None
            if n is None:
                vals = (r["volume"], os.path.basename(r["file"]) if r["file"] else (r.get("said") or DV._why_not(r)), "", "")
            else:
                vals = (r["volume"], os.path.basename(r["file"]), str(n["before"]), str(n["again"]))
            for c, val in enumerate(vals):
                it = QTableWidgetItem(val)
                if c >= 2:
                    it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                t.setItem(i, c, it)
        if self.rows:
            want = keep if 0 <= keep < len(self.rows) else next((i for i, r in enumerate(self.rows) if r["file"]), 0)
            t.selectRow(want)
        t.blockSignals(False)
        t.setMaximumHeight(max(84, min(150, t.horizontalHeader().sizeHint().height() + t.verticalHeader().length() + 24)))   # 4.311.0: the draft's pages get the room
        has = any(r["file"] for r in self.rows)
        PDP.first_use_empty(self, not has)
        self.card.setVisible(has); self.review.setVisible(has); self.bar.setVisible(has)      # 4.309.0: nothing to accept yet
        __import__("skqt.acrtabcount", fromlist=["x"]).refresh(self.host)   # 4.179.0 (DC3): First use (3)
        return len(self.rows)

    def current(self):
        i = self.table.currentRow()
        return self.rows[i] if 0 <= i < len(self.rows) else None

    def fix(self, path=None):
        """The picked volume's first-use findings, in the review below (read once; again after Read again)."""
        r = self.current()
        path = path or (r or {}).get("file")
        rv = self.review
        if not path or not self.isVisible():
            return None
        if rv.path == path and rv.report is not None:
            return rv
        self.session()
        rv.page, rv.volume = self.host.acronym_page, (r or {}).get("volume", "")     # the session, and the volume its answers are kept for
        rv.load(path, ((r or {}).get("report") or {}).get("figures"))    # UO-A: the figures read count toward used once
        if r is not None and r.get("report") is None and rv.report is not None:
            r["report"] = rv.report
            self.fill()
        return rv
