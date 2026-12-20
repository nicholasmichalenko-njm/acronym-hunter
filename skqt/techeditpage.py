"""Technical Edit (3.54.0): copy review in its own space. Pick a draft (the effort's Volumes folder, or Add files... for
any Word file; Unfiled works the same), pick the level (Full copy review, Consistency and mechanics, Last look) and
Review. Findings by group, level, section and status; the selected one shows its sentence with the words marked, the
suggestion and why: Accept, Skip here, Skip in this effort, Add to the style sheet. Make the edited copy writes the
accepted ones as tracked changes with a comment each into a dated copy (the draft is only read). 4.229.0 (TE1): Copy
review is the first page of the Technical Editing section; the style sheet and readability are pages of their own
(stylesheetpage.py, readabilitypage.py), and the sheet is techsheet.py's. Rules only (techedit.py); nothing leaves the PC.
GS1 (4.265.0, open item 211): Review also checks the draft's figures for spelling (figspell, rule fig_spelling); a find
shows the cut-out of the picture with the word boxed, and its answers are Misspelled, Skip here, Scan misread... and
Right word. Words the reader was not sure of sit in the Check by eye group. The Graphics tab's Check shows its finds here.
GS2 (4.266.0): right-click a figure's word, Send to Graphics Review...: the words marked Misspelled, boxed on their
pictures, in a Review Pack (grsend)."""
import html
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFileDialog, QHBoxLayout, QHeaderView, QSplitter, QTableWidget,
                               QTableWidgetItem, QTextBrowser, QVBoxLayout, QWidget)

import diag
import figspell as FSP
import techedit as T
import techsheet as TS
from . import design as D

COLS = ["Level", "Found", "Words", "Suggested", "Section", "Status"]
STATUSES = ("Every status", "To decide", "Accepted", "Skipped")


class TechEditPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.files, self.found, self.status, self.cur = [], [], {}, None      # status: {key: "Accepted" | "Skipped"}
        outer = QVBoxLayout(self); outer.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"])
        outer.setSpacing(D.SPACE["m"])
        outer.addWidget(D.label("Copy Review: the editor's pass on the words. Every finding is a suggestion you accept or skip; "
                                "the edited copy holds the accepted ones as tracked changes, and the draft itself is never changed.", "muted"))
        outer.addWidget(self._review_tab(), 1)

    # ------------------------------------------------------------ building
    def _review_tab(self):
        w = QWidget(); v = QVBoxLayout(w); v.setContentsMargins(0, D.SPACE["s"], 0, 0)
        top = QHBoxLayout(); v.addLayout(top)
        top.addWidget(D.label("Draft", "label", wrap=False))
        self.draft = QComboBox(); self.draft.setMinimumWidth(260); top.addWidget(self.draft, 1)
        top.addWidget(D.button("Add files...", None, lambda: self.add_files()))
        top.addWidget(D.label("Level", "label", wrap=False))
        self.level = QComboBox()
        for k, (t, _g) in T.LEVELS.items():
            self.level.addItem(t, k)
        top.addWidget(self.level)
        self.b_run = D.button("Review", "primary", lambda: self.run()); top.addWidget(self.b_run)
        self.b_copy = D.button("Make the edited copy", None, lambda: self.make_copy(), "The accepted findings as tracked changes, "
                               "each with a comment, in a dated copy beside the draft")
        top.addWidget(self.b_copy)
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
        for i, wd in ((0, 60), (2, 150), (3, 150), (4, 150), (5, 80)):
            self.t.setColumnWidth(i, wd)
        self.t.itemSelectionChanged.connect(self.show_one)
        self.t.setContextMenuPolicy(Qt.CustomContextMenu)          # GS2 (4.266.0): act on the row
        self.t.customContextMenuRequested.connect(lambda pos: self.row_menu(pos))
        split.addWidget(self.t)
        right = QWidget(); rv = QVBoxLayout(right); rv.setContentsMargins(0, 0, 0, 0)
        self.detail = QTextBrowser(); rv.addWidget(self.detail, 1)
        b1 = QHBoxLayout(); rv.addLayout(b1)
        self.b_acc = D.button("Accept", "primary", lambda: self.mark("Accepted"))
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
        return {"dictionaries": words, "acronyms": acr, "banned": BN.load(), "other_names": others,
                "customer_terms": self.sheet()["customer_terms"]}

    # ------------------------------------------------------------ drafts and the review
    def volumes(self):
        h = self.host
        if not getattr(h, "effort_path", None):
            return []
        import effortfolders as EF
        d = EF.folder(h.effort_path, "volumes", make=False)
        return sorted(os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith(".docx") and not f.startswith("~$")
                      and " - edited " not in f) if d and os.path.isdir(d) else []

    def refresh(self):
        keep = self.draft.currentData()
        self.files = list(dict.fromkeys(self.volumes() + [f for f in self.files if os.path.isfile(f)]))
        self.draft.blockSignals(True); self.draft.clear()
        for f in self.files:
            self.draft.addItem(os.path.basename(f), f)
        i = self.draft.findData(keep)
        self.draft.setCurrentIndex(max(0, i)); self.draft.blockSignals(False)
        self.fill()

    def add_files(self, paths=None, run=False):
        if paths is None:
            paths, _ = QFileDialog.getOpenFileNames(self, "Drafts to review", "", "Word (*.docx)")
        paths = [p for p in (paths or []) if p.lower().endswith(".docx") and os.path.isfile(p)]
        for p in paths:
            if p not in self.files:
                self.files.append(p)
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
            self.host.status("Pick a draft first: Add files..., or put drafts in the effort's Volumes folder.")
            return []
        level = level or self.level.currentData()
        try:
            src = T.read(path)
            sheet = TS.for_review(self.host.config_dir, self.host.ws)
            refs = self.refs()
            self.found = T.review(src, level, sheet, refs)   # RU1
            if T.rule_on(FSP.RULE, level, sheet):           # GS1 (4.265.0): the draft's figures, with its text
                self.found += self.figure_findings(path, sheet, refs)
            from . import filewarn
            filewarn.say(self.host, [path])                  # 3.57.0
        except Exception as e:  # noqa: BLE001
            diag.swallowed()
            self.host.status(f"The draft could not be read ({type(e).__name__}).")
            return []
        self.cur = path
        self.status = {k: v for k, v in self.status.items() if any(f["key"] == k for f in self.found)}
        self.fill()
        diag.activity("techedit_reviewed", n=len(self.found))
        self.host.status(f"{len(self.found)} finding(s) in {os.path.basename(path)}.")
        return self.found

    def figure_findings(self, path, sheet, refs, figs=None):
        """GS1 (4.265.0): the figures' spelling finds as Copy Review findings (sure first, then Check by eye), places
        skipped before left out."""
        from . import offthread
        known, sure = FSP.known_words(refs, sheet), FSP.sure_level(sheet.get("values"))
        try:                                                # reading and checking pictures off the window's thread
            finds = offthread.run(self.host, "Reading the figures", os.path.basename(path),
                                  lambda: FSP.check(FSP.figures(path) if figs is None else figs, known, sure))
        except Exception as e:  # noqa: BLE001  the text's findings stand on their own
            diag.swallowed()
            self.host.status(f"The figures could not be read ({type(e).__name__}); the text was reviewed.")
            return []
        skips = set(sheet.get("skips") or [])
        out = [f for f in FSP.findings(finds) if f["key"] not in skips]
        return sorted(out, key=lambda f: not f["sure"])

    def show_figure_findings(self, findings, name=""):
        """GS1: the Graphics tab's Check shows its spelling finds here (the same list and answers)."""
        self.found = [f for f in self.found if f["rule"] != FSP.RULE] + list(findings)
        self.f_group.setCurrentIndex(0); self.f_status.setCurrentIndex(0)
        self.fill()
        self.host.status(f"{len(findings)} word(s) to check in {name or 'the graphic'}.")
        return len(findings)

    def shown(self):
        g, lv, st = self.f_group.currentText(), self.f_level.currentText(), self.f_status.currentText()
        out = []
        for f in self.found:
            s = self.status.get(f["key"], "To decide")
            if (g == "Every kind" or f["group"] == g) and (lv == "Fix and Check" or f["level"] == lv) and (st == STATUSES[0] or s == st):
                out.append(f)
        return out

    def fill(self):
        rows = self.shown()
        self.t.setRowCount(0)
        for f in rows:
            r = self.t.rowCount(); self.t.insertRow(r)
            st = self.status.get(f["key"], "")
            if st == "Accepted" and f["rule"] == FSP.RULE:      # GS1: a figure's word is Misspelled, not changed
                st = "Misspelled"
            vals = (f["level"], f["title"], f["hit"][:60], f["fix"][:60], f["section"][:40], st)
            for c, v in enumerate(vals):
                it = QTableWidgetItem(v); it.setData(Qt.UserRole, f["key"])
                if c == 0:
                    it.setForeground(D.color("crit" if f["level"] == T.FIX else "warn"))
                self.t.setItem(r, c, it)
        n_fix = sum(1 for f in self.found if f["level"] == T.FIX)
        acc = sum(1 for v in self.status.values() if v == "Accepted")
        self.sum.setText(f"{len(rows)} shown · {n_fix} Fix, {len(self.found) - n_fix} Check · {acc} accepted" if self.found else "")
        self.b_copy.setEnabled(acc > 0)

    def selected(self):
        keys = {self.t.item(i.row(), 0).data(Qt.UserRole) for i in self.t.selectedIndexes()}
        return [f for f in self.found if f["key"] in keys]

    def show_one(self):
        sel = self.selected()
        if not sel:
            self.detail.setHtml("")
            return
        f = sel[0]
        fig = f["rule"] == FSP.RULE
        self.b_acc.setText("Misspelled" if fig else "Accept")              # GS1: the four answers on a figure's word
        self.b_off.setText("Scan misread..." if fig else "Skip in this effort")
        self.b_off.setEnabled(not fig or f.get("how") == "picture")       # words stored exactly are never misread
        if fig:
            self.show_figure(f)
            self.b_sheet.setEnabled(True); self.b_sheet.setText("Right word")
            return
        self.b_off.setEnabled(True)
        sent = html.escape(f["sentence"])
        if f["hit"]:
            sent = sent.replace(html.escape(f["hit"]), f"<span style='background:{D.tokens()['warn_soft']}'>{html.escape(f['hit'])}</span>", 1)
        self.detail.setHtml(f"<p><b>{html.escape(f['title'])}</b> ({f['level']}, {html.escape(f['group'])})</p>"
                            f"<p style='color:gray'>{html.escape(f['section'])}</p><p>{sent}</p>"
                            f"<p><b>Suggested:</b> {html.escape(f['fix'] or '')}</p><p style='color:gray'>{html.escape(f['why'])}</p>")
        self.b_sheet.setEnabled(f["rule"] in ("variants", "customer_terms", "spelling", "hyphen_forms", "capitals"))
        self.b_sheet.setText("Add as a proper noun" if f["rule"] == "capitals" else "Add to the style sheet")   # 4.229.0 (TE3)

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
        self.host.toast(f"{os.path.basename(path)}: {got['marks']} word(s) boxed on {got['pictures']} picture(s)"
                        + (f"; {got['left_out']} in charts or SmartArt are in the edited copy's comments only" if got["left_out"] else "")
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
        self.fill()
        self.host.status(f"{f['hit']} is read as {right} from now on (the reader's fixes list).")
        return right

    def mark(self, st, findings=None):
        fs = findings if findings is not None else self.selected()
        for f in fs:
            self.status[f["key"]] = st
        if st == "Skipped" and fs:                        # skipped places stay skipped on the next review
            s = self.sheet(); s["skips"] = sorted(set(s["skips"]) | {f["key"] for f in fs}); self.save_sheet(s)
        self.fill()
        return len(fs)

    def rule_off(self, findings=None):
        fs = findings if findings is not None else self.selected()
        if not fs:
            return []
        import ruleset as RS                           # RU2: a fixed rule has no switch (his card RQ2)
        fixed = {rid for rid, m in RS.WRITING_META.items() if m[0] != RS.SWITCH}    # fixed, or a value chosen on Rules
        if any(f["rule"] in fixed for f in fs):
            self.host.status("This rule cannot be skipped here. Change its value on Rules, or, if the customer asks "
                             "otherwise, set it aside there.")
        s = self.sheet(); s["off"] = sorted(set(s["off"]) | {f["rule"] for f in fs if f["rule"] not in fixed}); self.save_sheet(s)
        self.found = [f for f in self.found if f["rule"] not in s["off"]]
        self.fill()
        return s["off"]

    def to_sheet(self, findings=None):
        """A term the editor chose becomes the effort's: the written form flagged, the right one suggested; a word the
        spelling check did not know becomes known."""
        fs = findings if findings is not None else self.selected()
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
        self.save_sheet(s)
        caps = {f["hit"].casefold() for f in fs if f["rule"] == "capitals"}
        right = {f["hit"].casefold() for f in fs if f["rule"] == FSP.RULE}
        if caps or right:
            self.found = [g for g in self.found if not (g["rule"] == "capitals" and g["hit"].casefold() in caps)
                          and not (g["rule"] == FSP.RULE and g["hit"].casefold() in right)]
            self.fill()
        return s

    def make_copy(self, out=None):
        import techeditdocx as TD
        acc = [f for f in self.found if self.status.get(f["key"]) == "Accepted"
               and not (f["rule"] == FSP.RULE and f.get("para", -1) < 0)]   # GS1: a graphic file's word has no place here
        if not acc or not self.cur:
            self.host.status("Accept findings first: the copy holds the accepted ones.")
            return None
        out = out or TD.copy_path(self.cur)
        try:
            got = TD.write(self.cur, acc, out)
        except PermissionError:
            self.host.status("That copy is open in Word. Close it, then make it again.")
            return None
        diag.activity("techedit_copy_made", n=got["changes"] + got["comments"])
        self.host.toast(f"{os.path.basename(out)}: {got['changes']} tracked change(s), {got['comments']} comment(s)"
                        + (f", {got['skipped']} left out (the draft changed since the review)" if got["skipped"] else "") + ".")
        return out
