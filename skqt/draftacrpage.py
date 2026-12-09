"""Drafts > Acronyms (4.4.0; claude/stationkeeper-drafts-plan-4.4.md, step 3; decision 7). Each volume's newest draft
checked against the effort's acronym list (acrfix.check): used before it is spelled out, spelled out again, not in the
list, and the volume's Acronyms table. Fix in a copy opens the 3.92.0 check on the selected volume (fixes go into a copy as
tracked changes; the draft is never changed). A term not in the list is decided right here (4.23.2: its meaning typed
on its row, Add to effort list or Not a term on the row); it is the same decision as on Shred > Acros & Abs, where it
also shows, marked From our drafts: <volume>. Rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QHBoxLayout, QHeaderView, QLineEdit, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

import diag
import draftvols as DV
from . import design as D
from .commandbar import CommandBar

COLS = ["Volume", "Draft", "Used before it is spelled out", "Spelled out again", "Not in the list", "Acronyms table"]


VOL_SUB = "The newest Word file in each volume's folder (Status > Volume folders...). Nothing in a draft is changed."
PROG_SUB = "The newest version of each Word file on the program's Documents. Nothing in a document is changed."


class DraftAcrPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.rows = []
        v = QVBoxLayout(self)
        v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); v.setSpacing(D.SPACE["m"])
        bar = self.bar = CommandBar()
        self.b_check = bar.primary("Check the drafts", lambda: self.check(), "Each volume's newest draft against the "
                                   "effort's acronym list. A term not in the list is decided below.")
        self.b_fix = bar.add("First use...", lambda: self.fix(), "The selected volume's findings in reading order: Fix or "
                             "Leave as it is, kept for the next draft; fixes go into a copy as tracked changes (4.155.0)")
        from . import acrflagui as FU                    # 4.143.0 (TP2): the flags export moved here from The list
        bar.more("Flags (Excel)...", lambda: FU.export(self), "Every place flagged: term, volume, section, page, the "
                 "words around it, the note")
        # 4.23.2 (Nicholas 2026-11-12 13:51: "Why would I decide them in two places? Why would I have to move to the
        # other one?"): the jump to Acros & Abs is gone; the terms are decided on their rows below
        v.addWidget(bar)
        self.card = D.Card("Each volume against the list", VOL_SUB)
        t = self.table = QTableWidget(0, len(COLS)); t.setHorizontalHeaderLabels(COLS)
        t.verticalHeader().setVisible(False); t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.setSelectionBehavior(QAbstractItemView.SelectRows); t.setSelectionMode(QAbstractItemView.SingleSelection)
        t.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch); t.setMinimumHeight(160)
        t.doubleClicked.connect(lambda _i: self.fix())
        self.card.add(t)
        self.said = self.card.add(D.label("Not checked yet.", "muted"))
        v.addWidget(self.card)
        self.p_card = D.Card("From our drafts, still to decide", "Terms our drafts use that are not in the list. Type what "
                             "each means (it may stay empty), then Add to effort list, Not a term, or Leave out always.")
        p = self.pending_list = QTableWidget(0, 4); p.setHorizontalHeaderLabels(["Term", "In", "Means", ""])
        p.verticalHeader().setVisible(False); p.setSelectionMode(QAbstractItemView.NoSelection); p.setMinimumHeight(140)
        p.setEditTriggers(QAbstractItemView.NoEditTriggers)
        p.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        p.setColumnWidth(0, 160); p.setColumnWidth(1, 220); p.setColumnWidth(3, 280)
        self.pending_terms = []
        self.p_card.add(self.pending_list)
        v.addWidget(self.p_card, 1)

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
        return ap.session

    def refresh(self):
        self.setEnabled(self.host.ws is not None)
        if self.host.ws is None:
            return
        import programs as PG                            # 4.156.0 (P1): a program's drafts are its program documents
        prog = PG.holds(self.host.ws)
        self.card.title.setText("Each program document against the list" if prog else "Each volume against the list")
        self.card.subtitle.setText(PROG_SUB if prog else VOL_SUB)
        if not self.rows:
            self.rows = [dict(d, report=None, said="") for d in DV.drafts(self.host.ws, self.M())]
        self.fill()

    def showEvent(self, e):
        self.refresh()
        super().showEvent(e)

    # ------------------------------------------------------------ the check
    def check(self):
        M, s = self.M(), self.session()
        if self.host.ws is None:
            return None
        # 4.144.3 (Nicholas 2026-12-07): a draft is checked with or without a response structure
        if not any(d["file"] for d in DV.drafts(self.host.ws, M)):
            self.rows = [dict(d, report=None, said="") for d in DV.drafts(self.host.ws, M)]
            self.fill()
            import programs as PG
            self.said.setText("No program documents to check yet. Add them on Documents." if PG.holds(self.host.ws) else
                              "No drafts to check yet. Put the drafts in a folder and choose it on Drafts > Status > "
                              "Volume folders....")
            return self.rows
        from .acrlayout import list_entries, first_use_terms
        import acrpage as P
        self.b_check.setEnabled(False)
        try:
            self.rows = DV.check_acronyms(self.host.ws, M, list_entries(s) if s is not None else [],
                                          __import__("acrkeep").reads(s) if s is not None else None,   # 4.96.0
                                          self._say,                     # 4.119.0: the figures in the same check
                                          first_use_terms(s) if s is not None else None)   # 4.150.0 (FU0)
        finally:
            self.b_check.setEnabled(True)
        added, held = 0, {}
        import draftcarry as DC                          # SF16 (4.167.4): every earlier decision holds in the next draft
        of = DC.how(s) if s is not None else None
        for r in self.rows:
            rep = r["report"]
            if rep is None:
                continue
            if s is not None:
                held.update(DC.apply(s, rep, of))
                added += DV.send_unlisted(s, r["volume"], rep)
                # each term's uses in this volume, text and figures (Where it goes; 4.121.0: Found in on The list, and
                # the volume's earlier entries go, so a term the draft no longer uses is no longer marked for it)
                __import__("acrfound").record(s.ws, r["volume"], rep)
                __import__("acrchecks").add(s.ws, r["volume"], __import__("acrchecks").snapshot(rep, r["file"]))   # 4.123.0 (AC3)
                __import__("acrflags").recheck(s.ws, r["volume"], r["file"])     # 4.138.0 (FL2): Fixed in this draft, or Still there
                P.note(s.ws, f"{r['volume']} checked", to_fix=sum(1 for f in rep["findings"] if f["kind"] != "unlisted"))
        got = sum(1 for r in self.rows if r["report"] is not None)
        n_pend = len(DV.pending(s)) if s is not None else 0   # WF5 (4.167.2): the count says what is listed below
        figs = [(r["report"] or {}).get("figures") or {} for r in self.rows if r["report"] is not None]
        pics, kept = sum(f.get("pictures", 0) for f in figs), sum(f.get("kept", 0) for f in figs)
        only = sorted({t for r in self.rows for t in ((r["report"] or {}).get("only_in_figure") or [])})
        self.said.setText(f"{got} of {len(self.rows)} volume(s) checked, text and figures."
                          + (f" {pics} picture(s) in the drafts" + (f", {kept} unchanged since the last check." if kept else ".")
                             if pics else "")
                          + (f" {n_pend} term(s) not in the list are below to decide." if n_pend else "")
                          + DC.said(held)
                          + (f" Used only in a figure, so still to spell out in the text: {', '.join(only)}." if only else ""))
        try:
            ap = self.host.acronym_page
            ap.fill()
        except Exception:  # noqa: BLE001
            diag.swallowed()
        self.fill()
        diag.activity("draft_acronyms_checked", n=got, added=added)
        return self.rows

    def _say(self, text):
        """4.119.0: what the check is reading, while it reads (a large draft's pictures move the line)."""
        self.said.setText(str(text))
        from PySide6.QtCore import QEventLoop
        from PySide6.QtWidgets import QApplication
        QApplication.processEvents(QEventLoop.ExcludeUserInputEvents)

    def fill(self):
        t = self.table
        keep = t.currentRow()
        t.setRowCount(0)
        for r in self.rows:
            i = t.rowCount(); t.insertRow(i)
            n = DV.acr_counts(r["report"]) if r["report"] is not None else None
            if n is None:
                vals = (r["volume"], os.path.basename(r["file"]) if r["file"] else (r.get("said") or DV._why_not(r)), "", "", "", "")
            else:
                vals = (r["volume"], os.path.basename(r["file"]), str(n["before"]), str(n["again"]), str(n["unlisted"]),
                        "none found" if n["table"] is None else ("matches" if n["table"] == 0 else f"{n['table']} to fix"))
            for c, val in enumerate(vals):
                it = QTableWidgetItem(val)
                if 2 <= c <= 4:
                    it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                t.setItem(i, c, it)
        if self.rows:
            t.selectRow(min(max(keep, 0), len(self.rows) - 1))
        s = self.session()
        pend = DV.pending(s)
        p = self.pending_list
        self.pending_terms = sorted(pend, key=str.lower)
        p.setRowCount(len(self.pending_terms))
        for i, term in enumerate(self.pending_terms):
            figs_of = ((s.results.get(term) or {}).get("from_figures") or {}) if s is not None else {}
            p.setItem(i, 0, QTableWidgetItem(term))
            p.setItem(i, 1, QTableWidgetItem(", ".join(f"{v} ({figs_of[v][3:]})" if v in figs_of else v for v in pend[term])))
            means = QLineEdit(); means.setPlaceholderText("What it means (may stay empty)")
            got = ((s.results.get(term) or {}).get("selected_definition") or "") if s is not None else ""
            means.setText("" if got == "Keep All Possibilities" or got.startswith("[") or got.endswith("]") else got)   # WF5
            means.returnPressed.connect(lambda t=term: self.decide(t, True))
            p.setCellWidget(i, 2, means)
            box = QWidget(); h = QHBoxLayout(box); h.setContentsMargins(4, 0, 4, 0); h.setSpacing(D.SPACE["s"])
            h.addWidget(D.button("Add to effort list", "primary", lambda _c=False, t=term: self.decide(t, True)))
            h.addWidget(D.button("Not a term", "ghost", lambda _c=False, t=term: self.decide(t, False)))   # WF5: the card's words
            h.addWidget(D.button("Leave out always", "ghost", lambda _c=False, t=term: self.decide(t, "always"),
                                 "Never offer it again, in any effort on this PC"))
            p.setCellWidget(i, 3, box)
            p.setRowHeight(i, 38)
        self.p_card.setVisible(bool(pend))
        return len(pend)

    def decide(self, term, add, definition=None):
        """4.23.2: a term from our drafts decided on its row: in the effort's list with the meaning typed, or Not a term.
        The same decision as on Acros & Abs. Returns True when it was decided."""
        s = self.session()
        if s is None or term not in s.results:
            return False
        if add == "always":                               # WF5 (4.167.2): the same decisions as the card
            import acrskip as SK
            SK.add(term)
            SK.apply(s.results); s.save()
            self.host.toast(f"{term}: Left out always. It will not be offered again, in any effort on this PC.")
        elif add:
            if definition is None and term in self.pending_terms:
                w = self.pending_list.cellWidget(self.pending_terms.index(term), 2)
                definition = w.text().strip() if w is not None else ""
            s.add([term], definition or "")
            self.host.toast(f"{term} is in the effort's list" + ("" if definition else ", with no definition yet") + ".")
        else:
            s.set_status([term], "Not a term")
            self.host.toast(f"{term}: Not a term in this effort.")
        diag.activity("draft_acronym_decided", n=1)
        try:
            self.host.acronym_page.fill()
        except Exception:  # noqa: BLE001
            diag.swallowed()
        self.fill()
        return True

    def current(self):
        i = self.table.currentRow()
        return self.rows[i] if 0 <= i < len(self.rows) else None

    def fix(self, path=None):
        """The 3.92.0 check on the selected volume: Fix in the copy, Leave it, the Acronyms table."""
        r = self.current()
        path = path or (r or {}).get("file")
        ap = getattr(self.host, "acronym_page", None)
        if not path or ap is None:
            self.host.status("Pick a volume with a draft: Check the drafts first.")
            return None
        self.session()
        from .acrdrafts import open_drafts
        w = open_drafts(ap, path, (r or {}).get("volume", ""))     # 4.138.0: a flag knows its volume; 4.155.0: answers too
        return w
