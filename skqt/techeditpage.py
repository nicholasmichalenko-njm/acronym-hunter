"""Technical Edit (3.54.0): copy review in its own space. Pick a document in Draft (4.338.0: Documents' list, skqt/docpicker;
its last line adds a file; Unfiled works the same), pick the level (Full copy review, Consistency and mechanics, Last look) and
Review. Findings by group, level, section and status; the selected one shows its sentence with the words marked, the
suggestion and why: Accept, Skip here, Skip in this effort, Add to the style sheet. Make the edited copy writes the
accepted ones as tracked changes with a comment each into a dated copy (the draft is only read). 4.229.0 (TE1): Copy
review is the first page of the Technical Editing section; the style sheet and readability are pages of their own
(stylesheetpage.py, readabilitypage.py), and the sheet is techsheet.py's. 4.253.0 (XR1 to XR3): the Cross-references kind
lists every reference (fine ones too, as OK, when that kind is picked): where it is, what it points to, what it shows now
and will show; Choose target... on the row; the accepted ones go to Word (xref_fixes.json, Apply Cross-reference Fixes)
when the edited copy is made. 4.254.0 (XR4): with that kind picked, the list is compared with the earlier version of the
same draft on Documents and split into New since Draft N, Still there, Fixed since Draft N (folded, read only) and OK
(folded), each with a count (xrefchanges.py). Rules only (techedit.py, xrefreview.py); nothing leaves the PC.
GS1 (4.265.0, open item 211): Review also checks the draft's figures for spelling (figspell, rule fig_spelling); a find
shows the cut-out of the picture with the word boxed, and its answers are Misspelled, Skip here, Scan misread... and
Right word. Words the reader was not sure of sit in the Check by eye group. The Graphics tab's Check shows its finds here.
GS2 (4.266.0): right-click a figure's word, Send to Graphics Review...: the words marked Misspelled, boxed on their
pictures, in a Review Pack (grsend).
BD-A (4.298.0, open items 235 and 238): every answer is saved with the effort as it is given, by its words, and the draft's
counts with it (techkeep.py, workrecord.py). 4.367.0 (LD-2): a PowerPoint deck is read too, by slide (deckreview.py)."""
import html
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFileDialog, QHBoxLayout, QHeaderView, QSplitter, QTableWidget,
                               QTableWidgetItem, QTextBrowser, QVBoxLayout, QWidget)

import diag
import figspell as FSP
import techedit as T
import techsheet as TS
import xrefchanges as XC
import xrefreview as XR
from . import deckreview as DK, design as D, docpicker, editedoffer
from .adaptive import FlowLayout
from .techkeep import Keeps
from counted import s as _pl

COLS = ["Level", "Found", "Words", "Suggested", "Section", "Status"]
STATUSES = ("Every status", "To decide", "Accepted", "Skipped")


class TechEditPage(QWidget, Keeps):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.extra_files, self.found, self.status, self.cur = [], [], {}, None      # status: {key: "Accepted" | "Skipped"}
        self.read_level = "full"
        self.deck = None                                      # 4.367.0: the deck as read, when the draft is one
        self._keep_init()
        self.cmp, self.was, self.folded = None, None, {XC.FIXED: True, XC.OK: True}   # 4.254.0 (XR4)
        outer = QVBoxLayout(self); outer.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"])
        outer.setSpacing(D.SPACE["m"])
        outer.addWidget(D.label("Copy Review: the editor's pass on the words. Every finding is a suggestion you accept or skip; "
                                "a Word draft's edited copy holds the accepted ones as tracked changes, and the draft itself is never changed.", "muted"))
        outer.addWidget(self._review_tab(), 1)

    # ------------------------------------------------------------ building
    def _review_tab(self):
        w = QWidget(); v = QVBoxLayout(w); v.setContentsMargins(0, D.SPACE["s"], 0, 0)
        top = FlowLayout(); v.addLayout(top)                                # 4.364.0 (I8): wraps in a small window
        top.addWidget(D.label("Draft", "label", wrap=False))
        self.draft = QComboBox(); self.draft.setMinimumWidth(260); top.addWidget(self.draft, 1)
        self.draft.currentIndexChanged.connect(lambda _i: None if self.found else self.fill())   # 4.298.0: where it stands
        self.draft.currentIndexChanged.connect(lambda _i: self.host.finish_line.soon(False))
        docpicker.wire(self, "techedit")                                    # 4.338.0 (AD-3): Documents' list; its last line adds a file
        top.addWidget(D.label("Level", "label", wrap=False))
        self.level = QComboBox()
        for k, (t, _g) in T.LEVELS.items():
            self.level.addItem(t, k)
        top.addWidget(self.level)
        self.b_run = D.button("Review", "primary", lambda: self.run())
        self.b_copy = D.button("Make the edited copy", None, lambda: self.make_copy(), DK.COPY_TIP)
        top.addWidget(self.b_copy); top.addRight(self.b_run)               # 4.309.0: last on the right
        v.addWidget(editedoffer.line(self))                                 # 4.312.0 (G7): the edited copy, the next draft
        self.draft.currentIndexChanged.connect(lambda _i: editedoffer.show(self))
        flt = QHBoxLayout(); v.addLayout(flt)
        self.f_group = QComboBox(); self.f_group.addItem("Every kind"); self.f_group.addItems(list(T.GROUPS) + [FSP.BY_EYE])
        self.f_level = QComboBox(); self.f_level.addItems(["Fix and Check", T.FIX, T.CHECK])
        self.f_status = QComboBox(); self.f_status.addItems(list(STATUSES))
        for b in (self.f_group, self.f_level, self.f_status):
            b.currentIndexChanged.connect(lambda _i: self.fill()); flt.addWidget(b)
        self.sum = D.label("", "muted"); flt.addWidget(self.sum, 1)
        split = QSplitter(Qt.Horizontal); v.addWidget(split, 1)
        self.t = QTableWidget(0, len(COLS)); self.t.setHorizontalHeaderLabels(COLS)
        self.t.verticalHeader().setVisible(False); self.t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.t.setSelectionBehavior(QAbstractItemView.SelectRows); self.t.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.t.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        for i, wd in ((0, 60), (2, 130), (3, 130), (4, 120), (5, 80)):
            self.t.setColumnWidth(i, wd)
        self.t.itemSelectionChanged.connect(self.show_one)
        self.t.cellClicked.connect(self.fold)                 # 4.254.0 (XR4): a group's heading folds and opens it
        self.t.setContextMenuPolicy(Qt.CustomContextMenu)          # GS2 (4.266.0): act on the row
        self.t.customContextMenuRequested.connect(lambda pos: self.row_menu(pos))
        split.addWidget(self.t)
        right = QWidget(); rv = QVBoxLayout(right); rv.setContentsMargins(0, 0, 0, 0)
        self.detail = QTextBrowser(); rv.addWidget(self.detail, 1)
        b1 = QHBoxLayout(); rv.addLayout(b1)
        self.b_acc = D.button("Accept", None, lambda: self.mark("Accepted"))
        self.b_skip = D.button("Skip here", None, lambda: self.mark("Skipped"))
        self.b_off = D.button("Skip in this effort", None, lambda: self.third(), "Turn this rule off for this effort")
        self.b_sheet = D.button("Add to the style sheet", None, lambda: self.to_sheet())
        for b in (self.b_acc, self.b_skip, self.b_off, self.b_sheet):
            b1.addWidget(b)
        split.addWidget(right); split.setSizes([700, 460])
        return w

    # ------------------------------------------------------------ the effort's sheet and lists
    def sheet(self):
        return TS.sheet(self.host.ws)

    def save_sheet(self, s):
        TS.save(self.host.ws, s)

    def refs(self):
        """What the review reads: the team's dictionaries and banned phrases, the acronym list, other efforts' names."""
        import banned as BN
        import customdict as CD
        import unfiled as UF
        h = self.host
        words = set(self.sheet()["words"])
        try:
            for dct in CD.Store(h.config_dir).dicts:
                words |= set(dct.get("words") or [])
        except Exception:  # noqa: BLE001
            diag.swallowed()
        acr = {}
        s = getattr(getattr(h, "acronym_page", None), "session", None)
        if s is not None and s.effort is not None:
            acr = {t: r.get("Definition", "") for t, r in s.effort.rows.items()}
        others = [n for n in h.efforts.names() if n not in (h.effort_name, UF.NAME)]
        team = []
        try:                                                      # 4.248.0: the Global Wall of Truth's right forms
            team = [(r["right"], r["wrong"]) for r in __import__("teamsheet").rows()]
        except Exception:  # noqa: BLE001
            diag.swallowed()
        return {"dictionaries": words, "acronyms": acr, "banned": BN.load(), "other_names": others,
                "customer_terms": self.sheet()["customer_terms"], "global_terms": team, "standard": self.standard(),
                "company": self.company(), "people": __import__("peoplenames").rows(h.config_dir, getattr(h, "ws", None), h.effort_name)}

    def company(self):
        """4.267.0 (V1): the company's short name (Folder plan)."""
        try:
            return __import__("folderplan").load(self.host.config_dir).get("company") or ""
        except Exception:  # noqa: BLE001
            diag.swallowed()
            return ""

    def standard(self):
        """The effort's standard (its caption labels, for cross-references); the team's default with no effort."""
        h = self.host
        if getattr(h, "ws", None) is None:
            return None
        try:
            import effortformat as EFM
            return EFM.effort_std(h.config_dir, h.ws)
        except Exception:  # noqa: BLE001
            diag.swallowed()
            return None

    # ------------------------------------------------------------ drafts and the review
    def refresh(self):
        self.left_effort()
        docpicker.fill(self, "techedit", hold=bool(self.found))
        if self.next_held:                                   # 4.313.0 (G13): findings are open, so the draft stays until he picks
            self.host.status(f"The next draft is in: {os.path.basename(self.next_held)}. Pick it in Draft when you are done with these findings.")
        editedoffer.show(self)
        self.fill()

    def add_files(self, paths=None, run=False):
        """Files brought from outside Documents (Quick tools): listed on this page for this effort only."""
        docpicker._mine(self)
        paths = [p for p in (paths or []) if DK.reads(p) and os.path.isfile(p)]
        self.extra_files += [p for p in paths if p not in self.extra_files]
        self.refresh()
        rp = getattr(self.host, "readability_page", None)
        if rp is not None:
            rp.refresh()
        if paths:
            self.draft.setCurrentIndex(self.draft.findData(paths[0]))
            if run:
                return self.run()
        return paths

    def run(self, path=None, level=None):
        path = path or self.draft.currentData()
        if not path or not os.path.isfile(path):
            self.host.status("Select a document first, in the Draft list.")
            return []
        level = level or self.level.currentData()
        try:
            refs = self.refs()
            found, paras, sheet = DK.text(self, path, level, refs)     # RU1; 4.298.0: skips are matched here
            old = set(sheet.get("skips") or [])
            self.status, self.before, self.gone_sigs, self.why_back = {}, {}, [], {}
            self.found, back = self.settle(path, found, paras)
            if T.rule_on(FSP.RULE, level, sheet):           # GS1 (4.265.0): the draft's figures, with its text
                self.found += self.figure_findings(path, sheet, refs)
            from . import filewarn
            filewarn.say(self.host, [path])                  # 3.57.0
        except Exception as e:  # noqa: BLE001
            diag.swallowed()
            self.host.status(f"The draft could not be read ({type(e).__name__}).")
            return []
        self.cur, self.read_level, self.root = path, level, self._ws_root()
        docpicker.carry_path(self, path)
        self.compare_earlier(path, back, old)
        self.compare_work()
        self.just_read = True
        self.note_work()
        self.fill()
        diag.activity("techedit_reviewed", n=len(self.found))
        self.host.status(f"{len(self.found)} finding{_pl(len(self.found))} in {os.path.basename(path)}.")
        return self.found

    def compare_earlier(self, path, back=(), old_skips=()):
        """4.254.0 (XR4): the cross-references compared with the earlier version of this draft on Documents, read now
        (nothing runs by itself). None with no earlier version, or a file not on Documents. back: this draft's references
        skipped before, listed as Skipped here; old_skips: skips kept by their place (before 4.298.0)."""
        self.cmp = self.was = None
        refs = [f for f in self.found if f.get("xref")]
        if not refs and not back:
            return None
        try:
            was = XC.earlier(getattr(self.host, "ws", None), path)
            if was is None:
                return None
            sheet = TS.for_review(self.host.config_dir, self.host.ws)      # 4.345.0 (RF-1): ranges judged by the same rules
            old = XR.findings(was["path"], self.standard(), *XR.range_rules(sheet, self.read_level))
            back = list(back)
            refs = sorted(refs + back, key=lambda f: (f["para"], f["start"]))
            cmp = XC.compare(refs, old, old_skips, XC.accepted_keys(self.fixes_folder(), was["path"]))
            self.cmp, self.was = cmp, was
            self.found += back
            for f in back:                                    # listed again: no longer counted as left out
                self.status[f["key"]] = "Skipped"
                self.before[f["rule"]] -= 1
                self.gone_sigs.remove(f["sig"])
            late = [f for f in refs if f["key"] in cmp["skipped"] and f["key"] not in self.status]
            for f in late:                                    # skipped on the earlier draft stays skipped
                self.status[f["key"]] = "Skipped"
            if late:
                self.rec().answer(self.place(path), [self._answer(f) for f in late], self.me())
        except Exception:  # noqa: BLE001  the earlier draft could not be read: the list shows as it is
            diag.swallowed()
            self.cmp = self.was = None
        return self.cmp

    def grouped(self):
        return self.cmp is not None and self.f_group.currentText() == XR.GROUP

    def fold(self, row, _col=0):
        it = self.t.item(row, 0)
        g = it.data(Qt.UserRole + 1) if it is not None else None
        if g:
            self.folded[g] = not self.folded.get(g, False)
            self.fill(group=g)
        return g

    def figure_findings(self, path, sheet, refs, figs=None):
        """GS1 (4.265.0): the figures' spelling finds as Copy Review findings (sure first, then Check by eye), places
        skipped before left out, ones marked Misspelled before marked again (4.298.0)."""
        from . import offthread
        known, sure = FSP.known_words(refs, sheet), FSP.sure_level(sheet.get("values"))
        try:                                                # reading and checking pictures off the window's thread
            finds = offthread.run(self.host, "Reading the figures", os.path.basename(path),
                                  lambda: FSP.check(DK.figures(self, path) if figs is None else figs, known, sure))
        except Exception as e:  # noqa: BLE001  the text's findings stand on their own
            diag.swallowed()
            self.host.status(f"The figures could not be read ({type(e).__name__}); the text was reviewed.")
            return []
        out, _refs = self.settle(path, [dict(f, of_file=path) for f in (DK.figure_findings(self, finds) if figs is None else FSP.findings(finds))], count=figs is None)
        return sorted(out, key=lambda f: not f["sure"])

    def show_figure_findings(self, findings, name=""):
        """GS1: the Graphics tab's Check shows its spelling finds here (the same list and answers)."""
        self.found = [f for f in self.found if f["rule"] != FSP.RULE] + list(findings)
        self.f_group.setCurrentIndex(0); self.f_status.setCurrentIndex(0)
        self.fill()
        self.host.status(f"{len(findings)} word{_pl(len(findings))} to check in {name or 'the graphic'}.")
        return len(findings)

    def shown(self):
        g, lv, st = self.f_group.currentText(), self.f_level.currentText(), self.f_status.currentText()
        out = []
        for f in self.found:
            s = self.status.get(f["key"], "To decide")
            if f["level"] == XR.OK and g != XR.GROUP:          # a fine reference shows with its own kind only
                continue
            if (g == "Every kind" or f["group"] == g) and (lv == "Fix and Check" or f["level"] == lv) and (st == STATUSES[0] or s == st):
                out.append(f)
        return out

    def fill(self, group=None):
        was = self._listed(), [f["key"] for f in self.selected()]
        rows = self.shown()
        self.t.clearSpans(); self.t.setRowCount(0)
        if self.grouped():
            self._fill_groups(rows)
        else:
            for f in rows:
                self._row(f)
        n_fix = sum(1 for f in self.found if f["level"] == T.FIX)
        n_chk = sum(1 for f in self.found if f["level"] == T.CHECK)
        n_ref = sum(1 for f in self.found if f["group"] == XR.GROUP)
        acc = sum(1 for v in self.status.values() if v == "Accepted")
        if self.grouped():                                  # 4.254.0 (XR4): the draft compared and the counts
            w = self.was
            self.sum.setText(f"Compared with {w['label']}" + (f" of {w['doc']}" if w["doc"] else "")
                             + (f", filed {w['filed']}" if w["filed"] else "") + " · " + XC.summary(self.cmp, w["label"])
                             + f" · {acc} accepted")
        else:
            self.sum.setText(f"{len(rows)} shown · {n_fix} Fix, {n_chk} Check · {acc} accepted"
                             + (f" · {n_ref} cross-reference{_pl(n_ref)}" if n_ref else "") + self.kept_words()
                             if self.found or (self.cur and self.cur == self.draft.currentData()) else self.where_words())
        DK.copy_button(self, acc)
        from .onebutton import only
        only(self.b_acc if self.found else self.b_run, self.b_run, self.b_acc)     # 4.309.0: Review until it has run, then Accept
        self.next_open(*was, group=group)

    def _listed(self):
        """The findings' keys in the list's order; a group's heading has none."""
        return [self.t.item(r, 0).data(Qt.UserRole) if self.t.item(r, 0) else None for r in range(self.t.rowCount())]

    def next_open(self, before=(), picked=(), group=None):
        """4.310.0 (the page audit, fix 6): the finding to answer is always picked: the one picked before if it is still
        open, else the next open one after it, else the first. A click on a group's heading (group) picks the next open
        one from that heading on, and the heading stays in view."""
        keys = self._listed()
        ok = {f["key"] for f in self.found if f["level"] != XR.OK and not self.status.get(f["key"])}
        opened = [k for k in keys if k in ok]
        if not opened:
            self._none_picked()
            if self.found and self.shown():
                self.detail.setHtml("<p>Every finding shown is answered.</p>")
            return None
        go = None
        if picked:
            before = list(before)
            i = max((before.index(k) for k in picked if k in before), default=-1)
            after = [k for k in before[i + 1:] if k in opened]
            go = next((k for k in before if k in picked and k in opened), after[0] if after else None)
        head = next((r for r in range(len(keys)) if self.t.item(r, 0) and self.t.item(r, 0).data(Qt.UserRole + 1) == group), None) if group else None
        if head is not None:
            go = next((k for k in keys[head:] if k in ok), None)
        r = keys.index(go or opened[0])
        self.t.selectRow(r); self.t.scrollToItem(self.t.item(r if head is None else head, 0))
        return keys[r]

    def _row(self, f, fixed=""):
        r = self.t.rowCount(); self.t.insertRow(r)
        x = f.get("xref")
        title = next((k for k, v in XR.STATES.items() if v[0] == f["rule"]), f["title"]) if x else f["title"]
        st = fixed.capitalize() if fixed else self.status.get(f["key"], "")
        if st == "Accepted" and f["rule"] == FSP.RULE:          # GS1: a figure's word is Misspelled, not changed
            st = "Misspelled"
        vals = (f["level"], title, f["hit"][:60], f["fix"][:60], f["section"][:40], st)
        before = self.cmp is not None and f["key"] in self.cmp["accepted_before"] and not fixed
        for c, v in enumerate(vals):
            it = QTableWidgetItem(v); it.setData(Qt.UserRole, ("was|" + f["key"]) if fixed else f["key"])
            if c == 0:
                it.setForeground(D.color("muted" if fixed or f["level"] == XR.OK else ("crit" if f["level"] == T.FIX else "warn")))
            if c == 1 and x:
                it.setToolTip(f["title"] + (f". Accepted on {self.was['label']}; the fix did not land." if before else ""))
            elif c == 1 and self.back_words(f):
                it.setToolTip(self.back_words(f))
            if fixed:
                it.setForeground(D.color("muted"))
            self.t.setItem(r, c, it)

    def _fill_groups(self, rows):
        """New since Draft N and Still there open; Fixed since Draft N (read only) and OK folded; each with a count."""
        keep = {f["key"] for f in rows}
        lv, st = self.f_level.currentText(), self.f_status.currentText()
        for g in XC.ORDER:
            if g == XC.FIXED:
                fs = [f for f in self.cmp["groups"][g] if (lv == "Fix and Check" or f["level"] == lv) and st == STATUSES[0]]
            else:
                fs = [f for f in self.cmp["groups"][g] if f["key"] in keep]
            r = self.t.rowCount(); self.t.insertRow(r)
            it = QTableWidgetItem(f"{XC.heading(g, self.was['label'])} ({len(fs)})")
            it.setData(Qt.UserRole + 1, g); f0 = it.font(); f0.setBold(True); it.setFont(f0)
            it.setToolTip("Click to fold or open")
            self.t.setItem(r, 0, it); self.t.setSpan(r, 0, 1, len(COLS))
            if not self.folded.get(g, False):
                for f in fs:
                    self._row(f, fixed=self.cmp["how"].get(f["key"], "") if g == XC.FIXED else "")

    def selected(self):
        keys = {self.t.item(i.row(), 0).data(Qt.UserRole) for i in self.t.selectedIndexes() if self.t.item(i.row(), 0)}
        return [f for f in self.found if f["key"] in keys]

    def selected_fixed(self):
        """4.254.0 (XR4): a row of Fixed since Draft N (the earlier draft's, read only)."""
        if self.cmp is None:
            return []
        keys = {str(self.t.item(i.row(), 0).data(Qt.UserRole) or "")[4:] for i in self.t.selectedIndexes() if self.t.item(i.row(), 0)}
        return [f for f in self.cmp["groups"][XC.FIXED] if f["key"] in keys]

    def _none_picked(self):
        """Nothing picked: nothing to answer."""
        for b in (self.b_acc, self.b_skip, self.b_off, self.b_sheet):
            b.setEnabled(False)

    def show_one(self):
        sel = self.selected()
        if not sel:
            old = self.selected_fixed()
            self.detail.setHtml("")
            if old:                                       # read only: nothing to accept on a fixed one
                self._show_xref(old[0])
                how = self.cmp["how"].get(old[0]["key"], "fixed")
                self.detail.append(f"<p><b>{'Fixed' if how == 'fixed' else 'Taken out'} since {html.escape(self.was['label'])}.</b> "
                                   + ("This draft has it right." if how == "fixed" else "This draft no longer has this reference.") + "</p>")
            self._none_picked()                           # after the words: showing a reference sets its own buttons
            return
        f = sel[0]
        fig = f["rule"] == FSP.RULE
        self.b_acc.setText("Misspelled" if fig else "Accept")              # GS1: the four answers on a figure's word
        self.b_off.setText("Scan misread..." if fig else "Skip in this effort")
        self.b_off.setEnabled(not fig or f.get("how") == "picture")       # words stored exactly are never misread
        if fig:
            self.show_figure(f)
            self.b_acc.setEnabled(True); self.b_skip.setEnabled(True)
            self.b_sheet.setEnabled(True); self.b_sheet.setText("Right word")
            return self._say_back(f)
        self.b_off.setEnabled(True)
        if f.get("xref"):
            self._show_xref(f)
            return self._say_back(f)
        sent = html.escape(f["sentence"])
        if f["hit"]:
            sent = sent.replace(html.escape(f["hit"]), f"<span style='background:{D.tokens()['warn_soft']}'>{html.escape(f['hit'])}</span>", 1)
        self.detail.setHtml(f"<p><b>{html.escape(f['title'])}</b> ({f['level']}, {html.escape(f['group'])})</p>"
                            f"<p style='color:gray'>{html.escape(f['section'])}</p><p>{sent}</p>"
                            f"<p><b>Suggested:</b> {html.escape(f['fix'] or '')}</p><p style='color:gray'>{html.escape(f['why'])}</p>")
        self.b_sheet.setEnabled(f["rule"] in ("variants", "customer_terms", "spelling", "hyphen_forms", "capitals", "names"))
        self.b_sheet.setText({"capitals": "Add as a proper noun", "names": "This Is Right"}.get(f["rule"], "Add to the style sheet"))   # 4.229.0 (TE3), 4.382.0 (NC-1)
        self.b_acc.setEnabled(True); self.b_skip.setEnabled(True); self.b_off.setEnabled(True)
        self._say_back(f)

    def _say_back(self, f):
        """4.298.0: why an answer given on an earlier draft does not hold here."""
        if self.back_words(f):
            self.detail.append(f"<p><b>{html.escape(self.back_words(f))}</b></p>")

    def _show_xref(self, f):
        """4.253.0 (XR1): where it is, what it points to, what it shows now and will show."""
        x = f["xref"]
        state = next((k for k, v in XR.STATES.items() if v[0] == f["rule"]), "")
        sent = html.escape(f["sentence"])
        if f["hit"]:
            sent = sent.replace(html.escape(f["hit"]), f"<span style='background:{D.tokens()['warn_soft']}'>{html.escape(f['hit'])}</span>", 1)
        will = x.get("will") or ""
        shows = html.escape(x.get("shows") or "") + ("" if will == x.get("shows") else f" &rarr; {html.escape(will)}")
        self.detail.setHtml(f"<p><b>{html.escape(state)}</b> ({f['level']})</p>"
                            f"<p style='color:gray'>{html.escape(f['section'])}</p><p>{sent}</p>"
                            f"<p><b>Points to:</b> {html.escape(x.get('points') or '')}</p>"
                            f"<p><b>Shows:</b> {shows}</p>"
                            + (f"<p><b>Suggested:</b> {html.escape(f['fix'])}</p>" if f["fix"] else "")
                            + f"<p style='color:gray'>{html.escape(f['why'])}</p>")
        self.b_sheet.setText("Choose target...")
        self.b_sheet.setEnabled(f["level"] != XR.OK and x.get("do") in ("relink", "link"))
        for b in (self.b_acc, self.b_skip, self.b_off):          # a fine one has nothing to decide
            b.setEnabled(f["level"] != XR.OK)

    def choose_target(self, findings=None, target=None):
        """Choose target... on a cross-reference: the draft's headings and captions, closest first. Choosing accepts it."""
        fs = [f for f in (findings if findings is not None else self.selected()) if f.get("xref")]
        if not fs or not self.cur:
            return None
        f = fs[0]
        if (f["xref"] or {}).get("do") == "range":               # 4.345.0 (RF-1): it has more than one target
            return None
        if target is None:
            from PySide6.QtWidgets import QInputDialog
            try:
                tg = XR.closest(XR.targets(self.cur, self.standard()), f)
            except Exception:  # noqa: BLE001
                diag.swallowed()
                tg = []
            if not tg:
                self.host.status("This draft has no headings or captions to point to.")
                return None
            names = [t["text"][:90] for t in tg]
            pick, ok = QInputDialog.getItem(self, "Choose target", f"What should \"{f['hit'][:50]}\" point to?", names, 0, False)
            if not ok:
                return None
            target = tg[names.index(pick)]
        g = XR.choose(f, target)
        self.found = [g if h["key"] == f["key"] else h for h in self.found]
        self.status[f["key"]] = "Accepted"
        self.keep([g])
        self.fill()
        return g

    def show_figure(self, f):
        """GS1: the figure's name, the word, the cut-out with the word boxed, and the suggestion."""
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QImage, QTextDocument
        cut = FSP.cutout(f.get("data"), f.get("boxes") or [])
        pic = ""
        if cut:
            img = QImage.fromData(cut)
            if img.width() > 440:
                img = img.scaledToWidth(440, Qt.SmoothTransformation)
            self.detail.document().addResource(QTextDocument.ImageResource, QUrl("figspell://cut"), img)
            pic = "<p><img src='figspell://cut'></p>"
        elif f.get("how") == "exact":
            pic = f"<p style='color:gray'>Stored in the file as text: {html.escape(f['sentence'])}</p>"
        sure = ("The reader was sure of it." if f.get("how") == "picture" else "") if f["sure"] else \
            f"Check by eye: the reader was {int(round(100 * float(f.get('conf') or 0)))}% sure."
        self.detail.setHtml(f"<p><b>{html.escape(f['title'])}</b> ({html.escape(f['group'])})</p>"
                            f"<p style='color:gray'>{html.escape(f['figure'])}</p><p><b>{html.escape(f['hit'])}</b></p>{pic}"
                            + (f"<p>Did you mean <b>{html.escape(f['fix'])}</b>?</p>" if f["fix"] else "")
                            + f"<p style='color:gray'>{html.escape(sure)} {html.escape(f['why'])}</p>")

    def row_menu(self, pos=None):
        """GS2 (4.266.0): right-click a figure's word: Send to Graphics Review (house rule 8: act on the row; the page has
        no More menu, and its count of controls stays)."""
        from PySide6.QtWidgets import QMenu
        sel = self.selected()
        if not sel or sel[0]["rule"] != FSP.RULE:
            return None
        m = QMenu(self)
        a = m.addAction("Send to Graphics Review...", lambda: self.send_to_review())
        a.setEnabled(any(self.status.get(f["key"]) == "Accepted" and f.get("data") for f in self.found if f["rule"] == FSP.RULE))
        a.setToolTip("The words marked Misspelled, boxed on their pictures, in a Review Pack for the designer")
        if pos is not None:
            m.exec(self.t.viewport().mapToGlobal(pos))
        return m

    def send_to_review(self, path=None, figure=None):
        """GS2 (4.266.0): the pictures' words marked Misspelled, each boxed with a comment, in a Review Pack named for the
        effort (grsend). The designer opens it in Graphics Review with File > Open a Review Pack."""
        import grsend
        fs = [f for f in self.found if f["rule"] == FSP.RULE and self.status.get(f["key"]) == "Accepted"
              and (figure is None or f.get("figure") in (figure if isinstance(figure, tuple) else (figure,)))]
        pics = [f for f in fs if f.get("data") and f.get("boxes")]
        if not pics:
            self.host.status("Mark a picture's words Misspelled first: the pack holds those, boxed on their pictures.")
            return None
        effort = getattr(self.host, "effort_name", "") or "Stationkeeper"
        if path is None:
            folder = os.path.dirname(self.cur) if self.cur else os.path.expanduser("~")
            path, _ = QFileDialog.getSaveFileName(self, "Send to Graphics Review", grsend.pack_path(folder, effort),
                                                  "Review Pack (*.skrpack)")
            if not path:
                return None
        try:
            got = grsend.write(effort, fs, path)
        except PermissionError:
            self.host.status("That pack is open in another program. Close it, then send again.")
            return None
        diag.activity("figspell_sent_to_review", n=got["marks"])
        self.host.toast(f"{os.path.basename(path)}: {got['marks']} word{_pl(got['marks'])} boxed on {got['pictures']} picture{_pl(got['pictures'])}"
                        + DK.left_words(self.cur, got["left_out"])
                        + ". The designer opens it in Graphics Review: File > Open a Review Pack.")
        return got

    # ------------------------------------------------------------ decisions
    def third(self):
        """The third answer: Scan misread... on a figure's word, else Skip in this effort."""
        sel = self.selected()
        if sel and sel[0]["rule"] == FSP.RULE:
            return self.scan_misread(sel)
        return self.rule_off()

    def scan_misread(self, findings=None, right=None):
        """GS1: the picture says something else. Asks what (the suggestion filled in), and adds misread > right to the
        reader's fixes list, so it is not found again, at any read on this PC."""
        fs = [f for f in (findings if findings is not None else self.selected()) if f["rule"] == FSP.RULE and f.get("how") == "picture"]
        if not fs:
            return None
        f = fs[0]
        if right is None:
            from PySide6.QtWidgets import QInputDialog
            right, ok = QInputDialog.getText(self, "Scan misread", f"What does the picture really say where it was read "
                                             f"as {f['hit']}?", text=f["fix"] or f["hit"])
            if not ok:
                return None
        right = " ".join(str(right or "").split())
        if not right or right == f["hit"]:
            return None
        import ocrfixes
        ocrfixes.add(f["hit"], right, "Graphics spelling")
        self.found = [g for g in self.found if not (g["rule"] == FSP.RULE and g["hit"] == f["hit"])]
        self.note_work()
        self.fill()
        self.host.status(f"{f['hit']} is read as {right} from now on (the reader's fixes list).")
        return right

    def mark(self, st, findings=None):
        fs = findings if findings is not None else self.selected()
        if st == "Accepted" and len(fs) == 1 and (fs[0].get("xref") or {}).get("do") == "range" and XR.fix_of(fs[0]) is None:
            self.host.status("Correct this one in Word, or Skip here: there is no one right way to write it.")
            return 0
        if st == "Accepted" and findings is None and len(fs) == 1 and fs[0].get("xref") and XR.fix_of(fs[0]) is None:
            return 1 if self.choose_target(fs) else 0           # a broken one needs its target first
        if st == "Accepted" and findings is None and fs and fs[0].get("choices") and all(f.get("choices") == fs[0]["choices"] for f in fs):
            return self.choose_name(fs)                         # 4.382.0 (NC-1): more than one right form
        if st == "Accepted":
            fs = [f for f in fs if f["level"] != XR.OK]
            ask = [f for f in fs if f.get("choices") and f["fix"] not in f["choices"]]
            if ask:                                             # never picked for him
                fs = [f for f in fs if f not in ask]
                self.host.status(f"{len(ask)} name{_pl(len(ask))} still to pick: select one and press Accept.")
        for f in fs:
            self.status[f["key"]] = st
        self.keep(fs)                                     # 4.298.0: saved with the effort now, by their words
        self.fill()
        return len(fs)

    def choose_name(self, fs, name=None):
        """4.382.0 (NC-1): Accept on a name with more than one right form asks which. The one picked is the fix; a place already
        written that way is left as it is. Returns how many were answered."""
        f = fs[0]
        if name is None:
            from PySide6.QtWidgets import QInputDialog
            name, ok = QInputDialog.getItem(self, "Pick the right name", f"{f['why']}\n\nWrite {f['hit']} as:", f["choices"], 0, False)
            if not ok:
                return 0
        for f in fs:
            f["fix"] = name
            self.status[f["key"]] = "Skipped" if f["hit"] == name else "Accepted"
        self.keep(fs)
        self.fill()
        return len(fs)

    def rule_off(self, findings=None):
        fs = findings if findings is not None else self.selected()
        if not fs:
            return []
        import ruleset as RS                           # RU2: a fixed rule has no switch (his card RQ2)
        fixed = {rid for rid, m in RS.WRITING_META.items() if m[0] != RS.SWITCH}    # fixed, or a value chosen on Rules
        if any(f["rule"] in fixed for f in fs):
            self.host.status("This rule cannot be skipped here. Turn it off on Rules, or, if the customer asks "
                             "otherwise, set it aside there.")
        s = self.sheet(); s["off"] = sorted(set(s["off"]) | {f["rule"] for f in fs if f["rule"] not in fixed}); self.save_sheet(s)
        self.found = [f for f in self.found if f["rule"] not in s["off"]]
        self.note_work()
        self.fill()
        return s["off"]

    def to_sheet(self, findings=None):
        """A term the editor chose becomes the effort's: the written form flagged, the right one suggested; a word the
        spelling check did not know becomes known."""
        fs = findings if findings is not None else self.selected()
        if fs and fs[0].get("xref"):
            return self.choose_target(fs)
        s = self.sheet()
        for f in fs:
            if f["rule"] in ("spelling", FSP.RULE):         # GS1: Right word, as for text
                s["words"] = sorted(set(s["words"]) | {f["hit"]})
            elif f["rule"] in ("variants", "hyphen_forms") and f["fix"]:
                s["terms"][f["hit"].lower()] = f["fix"]
            elif f["rule"] == "customer_terms":
                s["customer_terms"][f["hit"].lower()] = f["fix"]
            elif f["rule"] == "capitals":                 # 4.229.0 (TE3): a name the rule did not know
                TS.add_proper(s, [f["hit"]])
            elif f["rule"] == "names":                    # 4.382.0 (NC-1): This Is Right, in this effort
                TS.add_right(s, [f["hit"]])
        self.save_sheet(s)
        caps = {f["hit"].casefold() for f in fs if f["rule"] == "capitals"}
        right = {f["hit"].casefold() for f in fs if f["rule"] == FSP.RULE}
        kept = {f["hit"].casefold() for f in fs if f["rule"] == "names"}
        if caps or right or kept:
            self.found = [g for g in self.found if not (g["rule"] == "capitals" and g["hit"].casefold() in caps)
                          and not (g["rule"] == FSP.RULE and g["hit"].casefold() in right)
                          and not (g["rule"] == "names" and g["hit"].casefold() in kept)]
            self.note_work()
            self.fill()
        return s

    def make_copy(self, out=None):
        import techeditdocx as TD
        if DK.no_copy(self):
            return None
        acc = [f for f in self.found if self.status.get(f["key"]) == "Accepted"
               and not (f["rule"] == FSP.RULE and f.get("para", -1) < 0)]   # GS1: a graphic file's word has no place here
        if not acc or not self.cur:
            self.host.status("Accept findings first: the copy holds the accepted ones.")
            return None
        refs = [f for f in acc if f.get("xref")]
        out = out or TD.copy_path(self.cur)
        try:
            got = TD.write(self.cur, [f for f in acc if not f.get("xref")], out)
        except PermissionError:
            self.host.status("That copy is open in Word. Close it, then make it again.")
            return None
        word, made = "", [f for f in acc if not f.get("xref") and f["key"] not in got["left"]]
        if refs:                                           # 4.253.0 (XR3): Word re-points, links and updates them
            try:
                n = len([r for r in map(XR.fix_of, refs) if r])
                XR.write_fixes(self.fixes_folder(), self.cur, out, refs)
                word = (f" {n} cross-reference fix{_pl(n, 'es')} for Word: open the copy in Word and run Apply Cross-reference Fixes "
                        "(Stationkeeper Macros, Technical Edit).")
                made += refs
            except OSError:
                diag.swallowed()
                word = " The cross-reference fixes could not be written for Word."
        self.copy_made = out
        self.keep(made, made=True)
        editedoffer.show(self)
        diag.activity("techedit_copy_made", n=got["changes"] + got["comments"])
        self.host.toast(f"{os.path.basename(out)}: {got['changes']} tracked change{_pl(got['changes'])}, {got['comments']} comment{_pl(got['comments'])}"
                        + (f", {got['skipped']} left out (the draft changed since the review)" if got["skipped"] else "") + "." + word)
        return out

    def fixes_folder(self):
        """Where Word finds xref_fixes.json: the effort's Stationkeeper Data folder, else one beside the draft."""
        ep = getattr(self.host, "effort_path", None)
        if ep:
            import effortdata as ED
            return ED.folder(ep)
        return os.path.join(os.path.dirname(self.cur), "Stationkeeper Data")
