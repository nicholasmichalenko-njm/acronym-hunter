"""Acronyms > Changes (4.123.0; AC3 of claude/stationkeeper-acronyms-direction.md): what changed in each volume since the
last time its draft was checked. One reading of each draft is kept (acrchecks; 4.178.0, DC2: Compare with lists the
drafts by name; 4.176.0, DC1: a draft is read when it is
filed on Documents, skqt/draftreader.py, and Check a new draft... is gone); this tab compares the
newest check of each volume with the one before: New, Gone, Meanings differ, First use moved, Only in a figure now
and, from 4.124.0, Changed in a figure and Could not read (a figure's line opens its row on Drafts > Graphics). It counts and lists; nothing is marked done (Question 8). One main
button, Go to next change; a double-click opens the term where it is decided (The list, or Our drafts for a term not in
the list). Rules only (No AI); nothing leaves the PC."""
from PySide6.QtWidgets import QAbstractItemView, QComboBox, QHBoxLayout, QHeaderView, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

import acrchecks as AK
import acrflags as FL
import diag
from . import design as D
from .commandbar import CommandBar

COLS = ["Volume", "Change", "Term", "What changed"]
TONE = {AK.NEW: "accent", AK.GONE: "faint", AK.DIFFER: "warn", AK.MOVED: "warn", AK.ONLY_FIG: "warn",
        AK.FIG_CHANGED: "accent", AK.UNREAD: "warn", FL.FIXED: "ok", FL.STILL: "crit"}
KINDS = AK.KINDS + (FL.FIXED, FL.STILL)        # 4.138.0 (FL2): a flag sent to its writer, checked again


class AcrChangesPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.rows = []
        v = QVBoxLayout(self)
        v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); v.setSpacing(D.SPACE["m"])
        bar = self.bar = CommandBar()
        self.b_next = bar.primary("Go to next change", lambda: self.next_change(), "The next line, with where it is decided")
        bar.add("Open where it is decided", lambda: self.open_current(), "The term on List, or on Decide when it is "
                                                                          "not in the list yet (a double-click works too)")
        v.addWidget(bar)                                    # 4.176.0 (DC1; his card P1): Check a new draft... is gone, a
        from .draftoffers import Line                       # draft is filed on Documents and read there; the offer shows here
        self.offer = Line(host, lambda: self.fill())
        v.addWidget(self.offer)
        self.said = D.label("", "muted"); v.addWidget(self.said)
        self.f_kind = QComboBox(); self.f_kind.addItem("Every change", "")
        for k in KINDS:
            self.f_kind.addItem(k, k)
        self.f_kind.currentIndexChanged.connect(lambda _i: self.fill())
        self.f_base = QComboBox()                           # WF3 (4.167.2): his words, "see what has changed ... from draft to draft"
        self.f_base.setToolTip("Compare each volume's newest draft with this one")
        self.f_base.currentIndexChanged.connect(lambda _i: self.fill())
        row = QHBoxLayout(); row.addWidget(self.f_kind); row.addWidget(self.f_base); row.addStretch(1)
        v.addLayout(row)
        t = self.table = QTableWidget(0, len(COLS)); t.setHorizontalHeaderLabels(COLS)
        t.verticalHeader().setVisible(False); t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.setSelectionBehavior(QAbstractItemView.SelectRows); t.setSelectionMode(QAbstractItemView.SingleSelection)
        t.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        t.setColumnWidth(0, 180); t.setColumnWidth(1, 150); t.setColumnWidth(2, 110)
        t.doubleClicked.connect(lambda _i: self.open_current())
        v.addWidget(t, 1)
        self.empty = D.EmptyState("No draft yet", "File a draft on Documents and it is read and compared here: what is "
                                                  "New, Gone or different since the draft before.",
                                  "Open Documents", lambda: self.host.go("library"))
        v.addWidget(self.empty)

    def session(self):
        return self.host.draftacr_page.session() if getattr(self.host, "draftacr_page", None) is not None else None

    def refresh(self):
        self.setEnabled(self.host.ws is not None)
        self.offer.refresh()
        self.fill()

    def showEvent(self, e):
        self.refresh()
        super().showEvent(e)

    def _lists(self):
        s = self.session()
        listed, customer = {}, {}
        if s is not None:
            from .acrlayout import list_entries
            listed = {t: d for t, d in list_entries(s) if t}
            customer = {t: list(d.get("customer_definitions") or []) for t, d in (s.results or {}).items()
                        if d.get("customer_definitions")}
        return listed, customer

    def _custlist(self):
        """4.151.0 (CL1): {term: [(meaning, "Customer's list: name")]} from the customer's own lists."""
        import acrcustlist as CL
        s = self.session()
        return {t: [(m, CL.says(CL.names(d, m))) for m in d.get("client_definitions") or []]
                for t, d in ((s.results or {}) if s is not None else {}).items() if d.get("client_definitions")}

    def fill(self):
        ws = self.host.ws
        listed, customer = self._lists()
        base = self._bases(ws)
        allrows = ((AK.compare(ws, listed, customer, custlist=self._custlist(), base=base)
                    + (FL.change_rows(ws) if base == AK.BEFORE else [])) if ws is not None else [])
        vols = AK.volumes(ws) if ws is not None else []
        kind = self.f_kind.currentData() or ""
        self.rows = [r for r in allrows if not kind or r["kind"] == kind]
        t = self.table
        t.setRowCount(len(self.rows))
        for i, r in enumerate(self.rows):
            for c, val in enumerate((r["volume"], r["kind"], r["term"], r["said"])):
                it = QTableWidgetItem(val)
                if c == 1:
                    it.setForeground(D.color(TONE.get(r["kind"], "accent")))
                t.setItem(i, c, it)
        counts = {}
        for r in allrows:
            counts[r["kind"]] = counts.get(r["kind"], 0) + 1
        once = [v for v in vols if len(AK.history(ws, v)) == 1]
        against = ("" if base == AK.BEFORE else "Against the first draft: " if base == AK.FIRST else
                   "Against " + self._base_words() + ": ")        # WF8 (4.167.3): says which; 4.178.0 (DC2): the draft, by name
        self.said.setText(against + (", ".join(f"{n} {k.lower()}" for k, n in sorted(counts.items(), key=lambda x: KINDS.index(x[0])))
                           or (("Nothing changed since the last check." if base == AK.BEFORE else
                               "Nothing changed since the check compared with.") if vols else ""))
                          + (f" Checked once so far, nothing to compare yet: {', '.join(once)}." if once else ""))
        self.empty.setVisible(not vols); t.setVisible(bool(vols)); self.f_kind.setVisible(bool(vols))
        self.f_base.setVisible(bool(vols))
        if self.rows and t.currentRow() < 0:
            t.selectRow(0)
        return self.rows

    def _bases(self, ws):
        """Compare with: the draft before (default), the first draft, or any kept reading (4.178.0, DC2: a draft by its
        name on Documents, "Draft 2 of Technical Volume"). Returns the one picked."""
        f, had = self.f_base, self.f_base.currentData() or AK.BEFORE
        items = [("Compare with the draft before", AK.BEFORE), ("Compare with the first draft", AK.FIRST)]
        items += [(f"Compare with {say}", at) for at, say in (AK.kept(ws) if ws is not None else [])]
        if [f.itemData(i) for i in range(f.count())] != [d for _s, d in items]:
            f.blockSignals(True); f.clear()
            for say, d in items:
                f.addItem(say, d)
            i = f.findData(had); f.setCurrentIndex(i if i >= 0 else 0)
            f.blockSignals(False)
        return f.currentData() or AK.BEFORE

    def _base_words(self):
        say = self.f_base.currentText().replace("Compare with ", "", 1)
        return "an" + say[2:] if say.startswith("An ") else say

    def current(self):
        i = self.table.currentRow()
        return self.rows[i] if 0 <= i < len(self.rows) else None

    def next_change(self):
        if not self.rows:
            return None
        i = self.table.currentRow()
        self.table.selectRow((i + 1) % len(self.rows) if i >= 0 else 0)
        diag.activity("acronym_change_next")
        return self.current()

    def open_current(self):
        r = self.current()
        if r is None:
            return None
        listed, _c = self._lists()
        if r["kind"] in (AK.FIG_CHANGED, AK.UNREAD):              # 4.124.0: a figure's line opens its row on Graphics
            self.host.go("graphics")
            gp = getattr(self.host, "graphics_page", None)
            if gp is not None:
                gp.search.setText(r["term"]); gp.fill()
            return "graphics"
        if r["term"] in listed:
            self.host.go("acrlist")
            lp = self.host.acrlist_page
            lp.f_search.setText(r["term"]); lp.fill(); lp.select([r["term"]])
            return "acrlist"
        self.host.go("acronyms")                          # 4.169.0 (NT4): a term not in the list is decided on Decide
        return "acronyms"
