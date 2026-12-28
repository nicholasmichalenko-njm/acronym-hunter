"""The effort's acronym list in Qt (2.64.0): every term in the effort list workbook, scanned or not, with its definition,
status and where it was found. 3.76.0: no approval (a term is in the list or Not a term; one with no definition shows
No definition yet); Import a list... merges any Excel or CSV list; one command bar (Rule 8). Change a definition, take a
term out, and export the acronym lists (the whole effort, per volume, or both: Word and Excel).
The workbook is the same one the classic window keeps. Rules only (No AI); nothing leaves the PC."""
import os
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QFileDialog, QHBoxLayout, QHeaderView, QInputDialog, QLineEdit,
                               QLabel, QPushButton, QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)
import acrfound as FD
import acrmeanings as MN
import diag
import effortfolders as EF
import effort as E
from . import acrwords as W
from . import acrlistmarks as LM
from . import design as D
from .adaptive import FlowLayout, ShownStack
from counted import s as _pl

COLS = ["Term", "Definition", "Type", "Status", "Found in", "Volumes", "Flagged", "Notes"]   # 4.248.0 (WT2): Flagged   # 4.213.0 (AM4, C34): Volumes
TONE = {"In the list": "ok", "Not a term": "faint", "Written out": "faint", "No definition yet": "warn"}   # 4.211.1: Written out
NODEF = "No definition yet"
FLAGGED = "Flagged"                         # 4.137.0 (FL1): terms with a flag on one of their places
NEWSCAN = "New in the last scan"            # 4.143.0 (TP2): was in More; now a Show choice
DBDIFF = "Meanings not in the Acronym Database"      # QF5 (4.149.0): was the "N meanings differ from your database" line on Head start
CUSTDIFF = "Meanings that differ from the customer's list"   # 4.167.4 (SF3): decided before the list was added
CUSTUSE = "Differs from the customer's documents"           # 4.251.0 (AM6, C39): spelled out another way in their text
NOTINDB = "Not in the Acronym Database"              # 4.154.0 (DB1): terms the database does not hold at all
REVIEW = "Author review"                 # 4.168.3 (AR1): terms marked for the author to confirm
ADDED = "Added to effort list"            # 4.26.1: the Effort list tab holds what was added; Not a term is a filter away
ROWFILL, ROWALPHA = {NODEF: (224, 168, 0), REVIEW: (124, 58, 237)}, 70   # 4.187.9: the Decide legend's yellow and purple


class EffortListPage(QWidget):
    def __init__(self, host):
        super().__init__(); self.fixed_page = True    # SF18 (4.168.1): "This double scroll bar thing is in the list page too"
        self.setObjectName("page")
        self.host = host
        self.terms = []
        self.slots = []         # 4.230.0 (DL1): the table's rows: a term, a green term not in the list, or None (a heading)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); outer.setSpacing(D.SPACE["m"])
        from PySide6.QtCore import Qt
        # 3.37.0: one page for the effort's list and the lists you submit (Lists to Submit folded in)
        # 4.213.0 (AM4; C32, C33 "Remove."): no switch on the page. The submission's lists open only from a Submission
        # check's Lists to submit (go("lists")), with this row to come back
        self.switch_row = QWidget(); sw = QHBoxLayout(self.switch_row); sw.setContentsMargins(0, 0, 0, 0); sw.setSpacing(D.SPACE["xs"])
        sw.addWidget(D.label("Show", "label", wrap=False))
        self.view_group = QButtonGroup(self)
        self.b_list = QPushButton("The effort's list"); self.b_submit = QPushButton("Lists to submit, by volume")
        for i, b in enumerate((self.b_list, self.b_submit)):
            b.setCheckable(True); self.view_group.addButton(b, i); sw.addWidget(b)
        self.b_list.setChecked(True)
        self.b_list.setToolTip("Every term with its definition and where it was found: what writers work from")
        self.b_submit.setToolTip("The lists that go in the submission: only the terms each volume uses, from the latest Submission check")
        self.view_group.idClicked.connect(lambda i: self.show_view("submit" if i == 1 else "list"))
        sw.addStretch(1)
        outer.addWidget(self.switch_row); self.switch_row.setVisible(False)
        self.views = ShownStack(); outer.addWidget(self.views, 1)
        self.list_view = QWidget(); self.views.addWidget(self.list_view)
        from .listspage import ListsPage
        self.submit = ListsPage(host); self.views.addWidget(self.submit)
        if self.submit.layout() is not None:
            self.submit.layout().setContentsMargins(0, 0, 0, 0)
        v = QVBoxLayout(self.list_view); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["m"])
        self.where = D.label("<b>THROUGHOUT</b> &nbsp;The effort's acronym list: acronyms, abbreviations, units and symbols with "
                             "the definitions writers work from. Lists to submit, by volume, holds only the terms your "
                             "volumes use.", "muted")
        self.where.setTextFormat(Qt.RichText); v.addWidget(self.where); self.where.setVisible(False)   # 2.86.0; 4.169.0: the line under the title says it
        from .commandbar import CommandBar
        self.bar = CommandBar()                                          # 3.76.0: one bar (Rule 8)
        self.scope = QComboBox()                                         # kept for export(): set by Export the list...
        for k, text in (("whole", "The whole effort"), ("volume", "One list per volume"), ("both", "Both")):
            self.scope.addItem(text, k)
        self.approved_only = QCheckBox("Only terms with a definition")
        from . import acrlistbar as LB                                   # 4.143.0 (TP2): one export, the rest on the row
        LB.install(self)
        v.addWidget(self.bar)
        top = FlowLayout(); top.setSpacing(D.SPACE["m"]); v.addLayout(top)
        self.pills = {k: D.Pill(f"0 {W.shown(k).lower()}", TONE[k]) for k in E.STATUSES + [NODEF]}
        for p in self.pills.values():
            top.addWidget(p)
        self.p_unused = D.Pill("", "accent"); self.p_unused.hide(); top.addWidget(self.p_unused)
        __import__("skqt.acrtag", fromlist=["x"]).legend(top)       # 4.169.0: what the tags and their fill mean
        for k, words in ((NODEF, "no definition yet"), (REVIEW, "for author review")):     # 4.187.9: the row colors
            sw = QLabel("    "); sw.setStyleSheet(f"background: rgba({','.join(map(str, ROWFILL[k]))},{ROWALPHA}); border-radius: 3px")
            pair = QWidget(); h_ = QHBoxLayout(pair); h_.setContentsMargins(0, 0, 0, 0); h_.setSpacing(4)
            h_.addWidget(sw); h_.addWidget(D.label(words, "muted", wrap=False)); top.addWidget(pair)
        top.addStretch(1)
        __import__("skqt.listsvol", fromlist=["x"]).install(self, v)       # 4.213.0 (AM4, C34): the Volume row
        f = FlowLayout(); f.setSpacing(D.SPACE["s"]); v.addLayout(f)
        self.f_status = QComboBox(); self.f_status.addItems([ADDED, "All statuses"] + E.STATUSES + [NODEF, FLAGGED, REVIEW, NEWSCAN, NOTINDB, DBDIFF, CUSTDIFF, CUSTUSE, LM.TABLEDIFF]); W.relabel(self.f_status)   # 4.26.1: opens on what was added; 4.137.0: Flagged
        self.f_kind = QComboBox(); self.f_kind.addItem("All kinds", "")                      # 3.37.0: by kind
        for k in ("Acronym", "Abbreviation", "Unit", "Symbol"):
            self.f_kind.addItem(k + "s", k)
        self.f_kind.currentIndexChanged.connect(lambda _i: self.fill())
        self.f_use = QComboBox()                                                            # 2.86.0: in the submission or not
        self.f_use.addItems(["In the submission or not", "Used in the submission volumes", "Not used in any submission volume"])
        self.f_use.setToolTip("From the latest Submission check: terms no volume uses stay out of the lists you submit")
        self.f_use.currentIndexChanged.connect(lambda _i: self.fill())
        self.f_search = QLineEdit(); self.f_search.setPlaceholderText("Search terms and definitions"); self.f_search.setClearButtonEnabled(True)
        from . import symbols as SYM
        SYM.attach(self.f_search)
        self.f_search.setMinimumWidth(280)
        self.f_search.textChanged.connect(lambda _t: self.fill())
        self.f_found = QComboBox()                                  # 4.121.0 (AC1): by where the term is found
        self.f_found.addItems(list(FD.FILTERS))
        self.f_found.setToolTip("Found in: the customer's documents (Head start), our drafts' text, our drafts' figures")
        self.f_found.currentIndexChanged.connect(lambda _i: self.fill())
        _one_show(self)                                     # 4.187.9 (his card, 14:36 MT): "One Show menu and Search"
        f.addWidget(self.f_status); f.addWidget(self.f_search, 1)
        self.b_adddb = D.button("Add to the Acronym Database", None, lambda: self.add_to_db(), "The selected terms, with the meaning "
                                "in this list, into the Acronym Database (one by one: a customer's meaning is often right for "
                                "that customer only)")
        f.addWidget(self.b_adddb); self.b_adddb.setVisible(False)       # QF5: only while Show is Meanings not in the Acronym Database
        self.table = QTableWidget(0, len(COLS))
        self.table.setHorizontalHeaderLabels(COLS)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        for i, wd in enumerate((140, 0, 110, 110, 260, 200, 160)):     # 4.168.3 (VS1): the term has its tag before it
            if i != 1:
                self.table.setColumnWidth(i, wd)
        __import__("skqt.colpick", fromlist=["x"]).install(self.table, "thelist3", range(len(COLS) - 1), room=1)   # 4.213.0: a new key (Volumes moved Notes); 4.187.9: Notes hidden; colors say it   # SF12: hide or show
        from . import acrtag as TG                                    # 4.168.3 (VS1): the type tag before the term
        self.table.setItemDelegateForColumn(0, TG.TagDelegate(self.table))
        # 4.213.0 (AM4, C15: "DOuble clicking should open the current meanings window"): anywhere on the row
        self.table.cellDoubleClicked.connect(lambda r, c: self.open_row(r))
        __import__("skqt.acrlistbar", fromlist=["x"]).row_menu(self)          # 4.143.0 (TP2): the row's own commands
        # 4.29.2 (Nicholas 2026-11-13 answer 12): the customer's page where the selected term was found, beside the list
        from PySide6.QtWidgets import QSplitter, QWidget as _W
        from PySide6.QtCore import Qt as _Qt
        self.split = QSplitter(_Qt.Horizontal)
        self.side = _W(); self.side_box = QVBoxLayout(self.side); self.side_box.setContentsMargins(D.SPACE["s"], 0, 0, 0)
        self.side_hint = D.label("Select a term: the customer's page where it was found shows here.", "muted")
        # 4.251.0 (AM6, his C39): how the customer's documents use and spell out the one term selected, and whether ours matches
        self.cust_line = D.label("", "muted"); self.cust_line.setWordWrap(True); self.cust_line.setVisible(False)
        self.side_box.addWidget(self.cust_line)
        self.side_box.addWidget(self.side_hint); self.side_box.addStretch(1)
        self.where_view = None
        self.others_view = None
        self.split.addWidget(self.table); self.split.addWidget(self.side)
        self.split.setStretchFactor(0, 3); self.split.setStretchFactor(1, 2)
        from . import acrdefineui as DU                              # 4.168.3 (DF1): the define pass, its line above the list
        DU.install(self, v)
        __import__("skqt.listgroups", fromlist=["x"]).install(self, v)    # 4.230.0 (DL1): the draft against the list
        self.table.itemSelectionChanged.connect(self.show_where)
        __import__("skqt.listsvol", fromlist=["x"]).side_toggle(self, f)     # 4.213.0 (AM4, C24): drag and collapse
        v.addWidget(self.split, 1)
        self.empty = D.EmptyState("The acronym list is empty", "A term comes here when you add it on Decide, or with Add a term. "
                                                              "Each one keeps its definition and where it was found.")
        v.addWidget(self.empty, 1)                        # 4.187.7: an empty list takes the room, so the rows above stay together

    @property
    def session(self):
        return self.host.acronym_page.session

    @property
    def L(self):
        s = self.session
        return s.effort if s is not None else None

    def show_view(self, which):
        """3.37.0: the effort's list, or the lists you submit (by volume)."""
        sub = which == "submit"
        self.views.setCurrentWidget(self.submit if sub else self.list_view)
        self.switch_row.setVisible(sub)                  # 4.213.0 (AM4): only to come back from the submission's lists
        (self.b_submit if sub else self.b_list).setChecked(True)
        if sub:
            self.submit.refresh()
        else:
            self.fill()
        return sub

    def refresh(self):
        h = self.host
        if h.ws is not None and self.session is None:
            h.acronym_page.load()
        self.setEnabled(h.ws is not None)
        __import__("skqt.acrlistbar", fromlist=["x"]).read_if_changed(self)    # 4.143.0 (TP2): Reload is gone
        self.fill()
        if self.views.currentWidget() is self.submit:
            self.submit.refresh()

    def add_to_db(self):
        """QF5 (4.149.0): Add to the Acronym Database for the selected rows; never all at once."""
        terms = self.selected()
        if not terms:
            self.host.status("Select the terms to add to your database first.")
            return None
        got = __import__("skqt.effortlistextras", fromlist=["x"]).to_database(self, terms=terms)
        self.fill()
        return got

    def fill(self):
        L = self.L
        rows = L.rows if L is not None else {}
        st, q = self.show_key(), self.f_search.text().strip().casefold()
        plain_show = st in (ADDED, "All statuses")          # 4.230.0 (DL1): green rows show with the plain Show only
        self.b_adddb.setVisible(st in (DBDIFF, NOTINDB))
        kind = self.f_kind.currentData() or ""
        keep = set(self.selected())
        unused = self.unused_terms()
        use = self.f_use.currentIndex()
        found = self.f_found.currentText()
        self.marks = mk = FD.marks(self.session, [t for t in (L.order if L is not None else []) if t in rows])
        from . import programdocpick as PDP                 # 4.295.0: a program document's own flags and marks
        flagged = (__import__("acrflags").terms(PDP.ws_of(self.host)) | set(__import__("acrwrong").flagged(self.session) if self.session else ())
                   if st == FLAGGED else set())                 # 4.248.0 (WT2): a wrong form in our drafts flags its term
        import acrreview as AR
        from . import acrtag as TG, listsvol as VOL
        VOL.counts(self, rows)                              # 4.213.0 (AM4, C34)
        rev = AR.marked(PDP.ws_of(self.host))                     # 4.168.3 (AR1): the terms marked Author review
        asked = __import__("acrlater").asked(self.session) if st == REVIEW else ()     # 4.356.0 (D58, 16): marked with no meaning yet
        tabd = LM.table_diffs(self) if st == LM.TABLEDIFF else {}   # T9: each volume's own Acronyms table
        if st == LM.TABLEDIFF:
            st, flagged = FLAGGED, set(tabd)
        elif st == REVIEW:
            st, flagged = FLAGGED, set(rev)
        elif st == NEWSCAN:
            st, flagged = FLAGGED, {t for t in rows if str(rows[t].get("Scan status") or "").startswith(E.SCAN_NEW)}
        elif st == DBDIFF:                                  # QF5: a meaning the database does not hold; Add to the Acronym Database on the row
            st, flagged = FLAGGED, set(__import__("acrsuggest").differs_from_database(self.session.results)) if self.session else set()
        elif st == CUSTDIFF:                                # SF3: Use this beside the row takes the customer's meaning
            st, flagged = FLAGGED, set(__import__("acrcustlist").differs(self.session.results, rows)) if self.session else set()
        elif st == CUSTUSE:                                 # 4.251.0 (AM6): the customer's text spells it out another way
            st, flagged = FLAGGED, set(__import__("acrcustuse").differs(self.session.results, rows)) if self.session else set()
        elif st == NOTINDB:                                 # 4.154.0 (DB1): never by itself; Add to the Acronym Database on the selection
            st, flagged = FLAGGED, set(MN.not_in_database(self.session, [t for t in rows if self.status_of(rows[t]) != "Not a term"])) if self.session else set()
        self.terms = [t for t in (L.order if L is not None else []) if t in rows
                      and FD.keep(found, mk.get(t), self.session, t, rows[t].get("Definition", ""))
                      and (st == "All statuses" or (t in flagged if st == FLAGGED else self.status_of(rows[t]) != "Not a term" if st == ADDED
                                                    else self.status_of(rows[t]) == st))
                      and (not kind or str(rows[t].get("Type", "") or "").casefold().startswith(kind.casefold()))
                      and (use == 0 or unused is None or ((t in unused) == (use == 2)))
                      and (not q or q in t.casefold() or q in rows[t].get("Definition", "").casefold())
                      and VOL.keep(self, rows[t], t)]
        if unused is None:
            self.p_unused.hide()
        else:
            self.p_unused.setText(f"{len(unused)} not used in the submission"); self.p_unused.show()
        import acrtypelists as ALT                          # 4.227.0: the exported list's own A to Z, never the plain one
        self.terms.sort(key=lambda t: ALT.sort_key(t, rows[t].get("Definition", "")))
        from . import listgroups as LG                      # 4.230.0 (DL1; DL-Q5): three groups with counts
        self.slots = LG.arrange(self, self.terms, rows, q=q, also=asked, show_all=plain_show and not kind and use == 0
                                and self.f_found.currentIndex() == 0 and not (getattr(self, "doc_box", None) and self.doc_box.currentData()))
        self.table.clearSpans()
        some = bool(rows or self.slots)                     # 4.356.0 (D58, 3): a draft's finds show with nothing added yet
        self.empty.setVisible(not some); self.table.setVisible(some); self.split.setVisible(some)
        self.terms = [t for t in self.slots if t is not None and t in rows]     # the listed terms, as shown
        self.table.setRowCount(len(self.slots))
        for i, t in enumerate(self.slots):
            if t is None:
                LG.heading(self, i, self.heads[i])
                continue
            if t not in rows:
                LG.green_row(self, i, t, COLS)
                continue
            r = rows[t]
            m = mk.get(t)
            grey = FD.known(m) and self.status_of(r) != "Not a term"
            ox = MN.others(self.session, t, r.get("Definition", "")) if self.status_of(r) != "Not a term" else []
            for c, col in enumerate(COLS):
                val = self.status_of(r) if col == "Status" else str(r.get(col, "") or "")
                if col == "Definition" and "\n" in val:            # 4.187.10: several meanings, one line here
                    val = "; ".join(x.strip() for x in val.split("\n") if x.strip())
                files = ""
                if col == "Found in":                    # 4.121.0 (AC1): Customer, Our text, Our figure; the files say where
                    files, val = val, FD.label(m) or VOL.not_found(self, t) or "not found in this effort's documents or drafts yet"   # 4.187.9: by document name; 4.213.0 (C9)
                if col == "Volumes":                     # 4.213.0 (AM4, C34): the volumes that use it
                    val = str(r.get("Used in volumes") or "")
                ftip = ""
                if col == "Flagged":                     # 4.248.0 (WT2): wrong forms found, where and why
                    val, ftip = __import__("acrwrong").cell(self.session, t) if self.session else ("", "")
                sug = col == "Definition" and not val.strip() and bool(ox)   # 4.127.0: every known meaning, grey
                none = col == "Definition" and not val.strip() and not sug and self.status_of(r) == NODEF   # 4.168.3 (VS1)
                if col == "Notes":                          # 4.168.3 (AR1): the mark on the row; 4.169.0: the drafts' marks
                    val = "; ".join(x for x in (tabd.get(t, ""), val) if x)   # 4.187.9: author review is the row's color; 4.230.0: New/Removed marks gave way to the groups
                it = QTableWidgetItem(W.shown(val) if col == "Status" else NODEF if none else
                                      ("Suggested: " + "; ".join(x["definition"] for x in ox)) if sug else val)
                if col == "Term":
                    TG.mark(it, r.get("Type", ""), bool((r.get("Definition") or "").strip()))
                if col == "Definition" and ox:
                    it.setToolTip(MN.tip(ox))
                if col == "Definition" and val.strip() and not sug:      # 4.151.0 (CL1): from or against the customer's list
                    _cust(it, (self.session.results.get(t) or {}) if self.session else {}, val)
                if sug or none:
                    f_ = it.font(); f_.setItalic(True); it.setFont(f_); it.setForeground(D.color("faint"))
                if col == "Found in":
                    it.setToolTip((("Files: " + files) if files else val)
                                  + ("\nA known meaning: not in our drafts yet, so in no final table" if grey else ""))
                if ftip:
                    it.setToolTip(ftip); it.setForeground(D.color("crit"))
                if col == "Status":
                    it.setForeground(D.color(TONE.get(val, "accent")))
                elif grey and not sug:
                    it.setForeground(D.color("faint"))   # a known meaning, grey until a draft uses it
                if (fk := REVIEW if t in rev else NODEF if self.status_of(r) == NODEF else None) is not None:
                    it.setBackground(QColor(*ROWFILL[fk], ROWALPHA))     # 4.187.9 (his words 14:26 MT): a color, in the legend
                self.table.setItem(i, c, it)
            LG.dress(self, i, t, COLS)
            if t in keep:
                self.table.selectRow(i)
        for k, p in self.pills.items():
            n = sum(1 for r in rows.values() if (self.status_of(r) == k or (k == E.IN and r["Status"] == E.IN)))
            p.setText(f"{n} {W.shown(k).lower()}")
        __import__("skqt.acrdefineui", fromlist=["x"]).line(self)       # 4.168.3 (DF1)
        LG.folds(self)
        LG.tab_count(self)

    def show_key(self):
        """The status Show stands on: a kind, a place found or the submission choice is the terms added, narrowed."""
        return ADDED if isinstance(self.f_status.currentData(), tuple) else W.key(self.f_status.currentText())

    @staticmethod
    def status_of(r):
        """In the list, Not a term, or No definition yet (shown, not set: in the list with no definition)."""
        if r.get("Status") == E.IN and not (r.get("Definition") or "").strip():
            return NODEF
        return r.get("Status", "")

    def unused_terms(self):
        """2.86.0: effort-list terms no submission volume uses (the latest check), or None before any check."""
        s = self.session
        r = s.volume_report if s is not None else None
        if not r:
            return None
        return {x["term"] for x in r.get("unused", [])}

    def show_where(self):
        """The page beside the list: where the one selected term was found (the last scan's places). Returns the view,
        or None when nothing or several are selected, or the term has no place in the customer's documents."""
        if self.where_view is not None:
            self.where_view.setParent(None); self.where_view.deleteLater(); self.where_view = None
        sel = self.selected()
        s = self.session
        if self.others_view is not None:                 # 4.127.0: every other meaning we know, as suggestions
            self.others_view.setParent(None); self.others_view.deleteLater(); self.others_view = None
        self.cust_line.setVisible(False)
        if len(sel) == 1:
            from . import acrothers as AO, acrdefineui as DU     # 4.168.3 (DF1): in the define pass, the meanings to pick
            self.others_view = (DU.panel if DU.on(self) else AO.panel)(self, sel[0])
            if self.others_view is not None:
                self.side_box.insertWidget(0, self.others_view)
            row = (self.L.rows if self.L is not None else {}).get(sel[0]) or {}
            got = __import__("acrcustuse").of(((s.results if s is not None else {}) or {}).get(sel[0]), row.get("Definition", ""))
            self.cust_line.setText(got["line"]); self.cust_line.setVisible(True)
        d = ((s.results if s is not None else {}) or {}).get(sel[0]) if len(sel) == 1 else None
        locs = (d or {}).get("locations") or []
        ap = getattr(self.host, "acronym_page", None)
        if locs and ap is not None:
            try:
                from .foundview import FoundView
                from . import acrpart as APT                 # 4.135.0 (T1): right-click, Add selected as a term
                from . import acrflagui as FU                # 4.137.0 (FL1): and Flag this place...
                self.where_view = FoundView(sel[0], locs, ap.path_of,
                                            on_meaning=lambda x, t=sel[0]: self.meaning_from_page(t, x),   # SF18 (4.168.1)
                                            on_add_term=lambda text, loc, read, crop: (APT.missed(ap, text, loc, read, crop), self.refresh()),
                                            copies=lambda: __import__("skqt.acrcard", fromlist=["x"]).copies_dir(ap),   # 4.136.0 (P1)
                                            on_flag=FU.on_view(self, ap.path_of, lambda: __import__("skqt.acrcard", fromlist=["x"]).copies_dir(ap)),
                                            excl=lambda fv: __import__("skqt.selexcl", fromlist=["x"]).for_page(ap, fv, self.refresh))   # 4.200.0 (XS-A)
                __import__("skqt.acruses", fromlist=["x"]).install(self.where_view, ap.path_of)      # 4.168.3 (NU1)
                self.side_box.insertWidget(0 if self.others_view is None else 1, self.where_view, 1)
            except Exception:  # noqa: BLE001
                diag.swallowed()
                self.where_view = None
        self.side_hint.setText("Select a term: the customer's page where it was found shows here." if len(sel) != 1
                               else "" if self.where_view is not None else f"{sel[0]} was not found in the customer's documents in the last scan.")
        self.side_hint.setVisible(self.where_view is None)
        return self.where_view

    def selected(self):
        rows = sorted({ix.row() for ix in self.table.selectedIndexes()})
        return [self.slots[r] for r in rows if r < len(self.slots) and self.slots[r] is not None]

    def row_of(self, term):
        """The table row that shows the term (listed or green), or -1."""
        return self.slots.index(term) if term in self.slots else -1

    def open_row(self, r):
        """A double-click: a green row (not in the list yet) is added; a listed term opens its Meanings window."""
        t = self.slots[r] if 0 <= r < len(self.slots) else None
        if t is None:
            return None
        from . import listgroups as LG
        if LG.group_of(self, t) == LG.GREEN:
            return LG.add(self, t)
        return __import__("skqt.meanpick", fromlist=["x"]).open_window(self, t)

    def select(self, terms):
        """4.213.0: every term given stays selected (selectRow alone kept only the last)."""
        from PySide6.QtCore import QItemSelectionModel as SM
        self.table.clearSelection()
        sm = self.table.selectionModel()
        for i, t in enumerate(x for x in terms if x in self.slots):
            r = self.slots.index(t)
            if i == 0:
                self.table.setCurrentCell(r, 0, SM.ClearAndSelect | SM.Rows)
            else:
                sm.select(self.table.model().index(r, 0), SM.Select | SM.Rows)

    # ------------------------------------------------------------ decisions
    def set_status(self, status, terms=None, approver=""):
        terms = terms or self.selected()
        if not terms:
            return 0
        n = self.session.list_status(terms, status, approver)
        self.host.toast(f"{n} set to {status.lower()}" + ("" if not self.L.pending else ". NOT SAVED yet: close the list in Excel."))
        self.fill()
        return n

    def meaning_from_page(self, term, words):
        """SF18 (4.168.1; his words 2026-12-09: "the user as the meaning doesn't work"): the words selected on the page,
        in the definition box to check, then on the term's row."""
        from . import symbols as SYM
        text, ok = SYM.ask_text(self, "Definition", f"Definition of {term}:", words)
        return self.edit_definition(text, term) if ok and text.strip() else False

    def edit_definition(self, text=None, term=None):
        term = term or (self.selected() or [None])[0]
        if term is None:
            return False
        if text is None:
            from . import symbols as SYM                             # 3.50.0: with the Symbols button
            text, ok = SYM.ask_text(self, "Definition", f"Definition of {term}:", self.L.rows[term].get("Definition", ""))
            if not ok:
                return False
        ok = self.session.list_definition(term, text)
        diag.activity("qt_effort_definition_set")
        self.fill()
        return ok

    def fix_term(self, right=None, term=None):
        """SF11 (4.167.4; his words 2026-12-08: "I need to be able to fix the acronym in the list by double click to fix the
        read and therefore the acronym in the list"): the term as it is really written takes the row, with its meaning;
        what was read is Not a term (part of it, where it sits inside); a read from a picture is fixed on this PC."""
        term = term or (self.selected() or [None])[0]
        if term is None or self.L is None or term not in self.L.rows:
            return None
        if right is None:
            from . import symbols as SYM
            right, ok = SYM.ask_text(self, "Fix the term", f"{term} was read wrong. How is it really written?", term)
            if not ok:
                return None
        import acrmore as AM                                         # 4.187.10: "GB (Gb)" is GB, also written Gb
        right, alt = AM.written(right)
        if alt and term in (right, alt):
            got = AM.make_alt(self.session, alt, right) if term == right else AM.make_alt(self.session, term, right)
            self.fill(); self.select([right])
            return f"{right}: {alt} is another way of writing it." if got else None
        if not right or right == term:
            return None
        dfn = self.L.rows[term].get("Definition", "") or ""
        from . import acrpart as APT
        said = APT.read_as(self, term, right, "" if dfn.startswith("[") else dfn)
        if alt:
            AM.make_alt(self.session, alt, right)
        diag.activity("acronym_list_term_fixed")
        self.fill(); self.select([right])
        return said

    def remove(self, terms=None):
        terms = terms or self.selected()
        if not terms:
            return 0
        n = self.session.list_remove(terms)
        self.host.toast(f"{n} taken out of the effort list")
        self.fill()
        return n

    def export(self, folder=None, scope=None):
        s = self.session
        if s is None or s.effort is None:
            return None
        if folder is None:
            folder = QFileDialog.getExistingDirectory(self, "Folder for the acronym lists", self.host.out_path("acronym_lists") if self.host.effort_path else EF.out(s.effort.path))
            if not folder:
                return None
        try:
            os.makedirs(folder, exist_ok=True)
            made = s.export_effort_lists(folder=folder, scope=scope or self.scope.currentData(), approved_only=self.approved_only.isChecked())
        except PermissionError:
            self.host.status("A list with that name is open in Word or Excel. Close it, then export again.")
            return None
        if made and self.host.ws is not None and os.path.normcase(s.effort.path) == os.path.normcase(self.host.effort_path or ""):            # 4.299.0 (BD-B): exported as it is now
            import donefacts as DF
            import workrecord as WR
            DF.exported(WR.Record(self.host.ws), self.host.ws, self.host.effort_path, self.host.finish_line.me(), s.effort); self.host.finish_line.soon()
        self.host.toast(f"Acronym lists exported: {len(made or [])} file{_pl(len(made or []))}")
        return made


def _cust(it, d, val):
    """4.151.0 (CL1): a meaning from the customer's list in the customer's color, named; one that differs is flagged."""
    import acrcustlist as CL
    how = CL.against(d, val)
    if how == "from":
        it.setForeground(D.color("cust"))
        it.setToolTip(CL.says(CL.names(d, val)) + ("\n" + it.toolTip() if it.toolTip() else ""))
    elif how == "differs":
        it.setForeground(D.color("warn"))
        theirs = CL.one(d) or "; ".join(x["definition"] for x in CL.choice(d))
        it.setToolTip(f"{CL.DIFFERS}: it gives {theirs}" + ("\n" + it.toolTip() if it.toolTip() else ""))
        it.setText(f"{val}   ({CL.DIFFERS})")


def _one_show(page):
    """4.187.9 (his words, 2026-12-14 14:26 MT: "there are way too many drop down filtering options"; his card 14:36 MT:
    "One Show menu and Search"): the kinds, where a term is found and the submission choice are Show choices below the
    statuses. Their own menus are kept off screen, set from Show (and still read by fill)."""
    cb = page.f_status
    for sub, items in ((page.f_kind, [(page.f_kind.itemText(i), i) for i in range(1, page.f_kind.count())]),
                       (page.f_found, [(page.f_found.itemText(i), i) for i in range(1, page.f_found.count())]),
                       (page.f_use, [(page.f_use.itemText(i), i) for i in range(1, page.f_use.count())])):
        cb.insertSeparator(cb.count())
        for text, i in items:
            cb.addItem(text, (sub, i))
    for sub in (page.f_kind, page.f_found, page.f_use):
        sub.setParent(page); sub.setVisible(False)

    def changed(_i):
        d = cb.currentData()
        for sub in (page.f_kind, page.f_found, page.f_use):
            sub.blockSignals(True); sub.setCurrentIndex(d[1] if isinstance(d, tuple) and d[0] is sub else 0); sub.blockSignals(False)
        page.fill()
    cb.currentIndexChanged.connect(changed)

