"""Submission Check: the report (3.58.0 as Final Check, claude/stationkeeper-final-check-decisions-2026-11-05.md; 4.91.0,
claude/stationkeeper-submission-check-one-report-direction-2026-11-25.md). The entry opens here. One main button, Check
now; Add volumes and Export are under More. 4.92.0: the report leads with Deliverables (every deliverable on the list:
its file, a redline marked, a form filled in), and each volume's part leads with Outline and Template (subsections.py).
Then the whole effort's lines (the RFP's written rules, the
response elements, the package folder), then each volume in its sections, on its Word file and on its PDF once one is set
(a line that waits for the PDF says Needs the PDF, not a fail). A section with nothing to fix is closed and says so, "as
of the last check"; a line names where it is fixed and a double-click opens it. The older Submission Check and Final
Checks pages are no longer tabs: they are where a line opens. The last check is kept in the effort with each file's saved
time, so the page says when it ran and which volume changed since. With no volume, one sentence and one button. Your files are only
read; Accept on a section the draft renamed or moved (4.353.0, skqt/sectionrows.py) changes our outline, with Undo.
4.108.0: in quick work (the Submission Check on one file, from Quick tools; skqt/quickcheck) the report shows only what the
file alone can tell: no deliverables, no whole effort, no outline, template, compliance or acronyms, and a line under it
says those come once the work is moved to an effort."""
import os

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout, QHeaderView,
                               QTableWidget, QTableWidgetItem, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

import diag
import finalcheck as FC
import subvols as SV
from . import design as D
from .adaptive import FlowLayout
from .commandbar import CommandBar
from .offerline import Offer
from . import sectionrows as SR
from . import namewrap as NW
from counted import s as _pl

TONE = {FC.PASS: "ok", FC.FAIL: "crit", FC.HUMAN: "warn", FC.NEEDPDF: "accent"}
LINE = Qt.UserRole + 7                             # a line's place in the reports: (report, line)
NOTHING = "Nothing to fix, as of the last check"
RG_TEXT = {"Required": "Required: a fail holds Submit until it is fixed or the rule is set for the effort on Rules.",
           "Not required": "Not required: a fail is flagged; Submit goes ahead."}
QUICK_LINE = ("Checked as one file: what the file alone shows. The deliverables, the outline, the template, the compliance "
              "matrix and the acronym list are checked too once it is moved to an effort.")


class FinalCheckPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.reports, self.beside = [], None
        self.last = None
        v = QVBoxLayout(self)
        v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"])
        v.setSpacing(D.SPACE["m"])
        self.none = D.EmptyState("No volumes to check yet", "The Word files you will submit. The report checks each one as it "
                                 "stands, and its PDF once there is one.", "Add volumes...", lambda: self.add_volumes())
        v.addWidget(self.none, 1)
        self.ready = D.EmptyState("Your newest drafts are ready to check", "The newest draft of each volume, from Documents.",   # 4.312.0 (G2)
                                  "Check the newest drafts", lambda: self.check_newest(),
                                  also=("Add volumes...", lambda: self.add_volumes(), "Other Word files you will submit"), width=640)
        v.addWidget(self.ready, 1)
        self.offer = Offer("Use the newest", lambda: self.check_newest(run=False)); v.addWidget(self.offer)
        self.top = QWidget(); top = FlowLayout(self.top, D.SPACE["s"])        # 4.364.0 (I8)
        v.addWidget(self.top)
        self.p_fail, self.p_human, self.p_pdf, self.p_pass = (D.Pill("0 fail", "ok"), D.Pill("0 need a person", "ok"),
                                                              D.Pill("0 need the PDF", "ok"), D.Pill("0 pass", "ok"))
        self.p_left = D.Pill("", "accent"); self.p_left.setVisible(False)        # 4.356.0 (D62): the time to the deadline
        for p in (self.p_left, self.p_fail, self.p_human, self.p_pdf, self.p_pass):
            top.addWidget(p)
        self.clock = QTimer(self); self.clock.setInterval(20000); self.clock.timeout.connect(self.say_left)
        self.asof = D.label("Not checked yet.", "muted", wrap=False); top.addWidget(self.asof)
        self.hold = D.label("", "crit"); self.hold.setObjectName("submitHold"); self.hold.setVisible(False)
        v.addWidget(self.hold)                                       # its own line: beside the counts it made the page wider than the window. 4.270.0 (RC-C): "Submit is held: N Required findings..." 
        top.addStretch(1)
        self.bar = CommandBar(); top.addRight(self.bar)
        self.bar.more("Add volumes...", lambda: self.add_volumes(), "Word files you will submit")
        self.bar.more("Export the report...", lambda: self.export(), "The report as an Excel file, recorded in the effort record")
        self.b_check = self.bar.primary("Check now", lambda: self.check(), "Reads every volume as it stands. Nothing is changed")
        self.vcard = card = D.Card("Volumes", "Each volume's Word file, and the PDF you will upload once there is one. Every page "
                                   "counts against the limit until you tick it out.", key=True)
        self._rows = QTimer(self, singleShot=True, interval=0, timeout=self.size_rows)
        self.vols = QTableWidget(0, 3); self.vols.setHorizontalHeaderLabels(["Word file", "PDF", "Pages that do not count"])
        self.vols.verticalHeader().setVisible(False); self.vols.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.vols.setSelectionBehavior(QAbstractItemView.SelectRows); self.vols.setSelectionMode(QAbstractItemView.SingleSelection)
        hh = self.vols.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Stretch); hh.setSectionResizeMode(1, QHeaderView.Stretch); self.vols.setColumnWidth(2, 260)
        NW.whole_names(self.vols)                                # 4.357.0 (I12): a long name wraps, never cut off
        hh.sectionResized.connect(lambda *_a: self._rows.start())
        card.add(self.vols)
        row = QHBoxLayout(); row.setSpacing(D.SPACE["s"])
        row.addWidget(D.button("Set the PDF...", None, lambda: self.set_pdf(), "The PDF you will upload for the selected volume"))
        row.addWidget(D.button("Pages that do not count...", None, lambda: self.set_exclude(),
                               "The cover, the TOC, the acronym list, resumes, dividers: tick only what the RFP leaves out"))
        row.addStretch(1)
        card.body.addLayout(row)
        v.addWidget(card)
        self.rcard = rc = D.Card("The report", "What is owed first, then what is not right yet. Double-click a line to open where it is fixed. Your files are not changed.")
        self.tree = QTreeWidget(); self.tree.setHeaderLabels(["Check", "Result", "Detail", "Where it is fixed"])
        self.tree.setWordWrap(True); self.tree.setColumnWidth(0, 300); self.tree.setColumnWidth(1, 250); self._cols = (300, 250)
        self.tree.itemDoubleClicked.connect(lambda it, _c: self.open_line(it))
        NW.whole_names(self.tree, 0); NW.whole_names(self.tree, 2)  # 4.378.0 (D52): the whole of a long Detail, on more lines
        rc.add(self.tree)
        self.note = rc.add(D.label("", "muted"))
        self.quickline = rc.add(D.label(QUICK_LINE, "muted"))      # 4.108.0: one file, in quick work
        self.quickline.setVisible(False)
        v.addWidget(rc, 1)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.fit()

    def fit(self):
        """Detail takes the room that is left; Where it is fixed (the last column) keeps 190 pixels and is never cut. In a small
        window Result and then Check give up some of theirs, unless the user has set them."""
        now = (self.tree.columnWidth(0), self.tree.columnWidth(1))
        if now == self._cols:
            short = max(0, 940 - self.tree.viewport().width())
            res = max(150, 250 - short)
            self._cols = (max(200, 300 - (short - (250 - res))), res)
            self.tree.setColumnWidth(0, self._cols[0]); self.tree.setColumnWidth(1, self._cols[1])
        self.tree.setColumnWidth(2, max(200, self.tree.viewport().width() - self.tree.columnWidth(0) - self.tree.columnWidth(1) - 190))

    # ------------------------------------------------------------ the volumes
    def _ws(self):
        return self.host.ws

    def one_file(self):
        """The home open now is quick work (4.108.0): the report is the file's alone."""
        try:
            import quickhomes as QH
            return self._ws() is not None and QH.is_quick(self.host.efforts, self.host.effort_name)
        except Exception:  # noqa: BLE001
            diag.swallowed()
            return False

    def volumes(self):
        """[{"name", "docx", "pdf", "exclude"}] Submission Check's volumes with their PDFs and tick-outs."""
        ws = self._ws()
        if ws is None:
            return []
        pdfs, ex = ws.get("final_pdfs", {}) or {}, ws.get("final_exclude", {}) or {}
        out = []
        for p, _src in self.host.qa_page.volumes():
            out.append({"name": os.path.splitext(os.path.basename(p))[0], "docx": p, "pdf": pdfs.get(p, ""), "exclude": list(ex.get(p, []))})
        return out

    def refresh(self):
        self.setEnabled(self._ws() is not None)
        every = self.volumes()
        for w in (self.top, self.vcard, self.rcard):             # 4.62.0's rule: with nothing to list, one sentence and one button
            w.setVisible(bool(every))
        self.show_offers(every); self.say_left()
        self.quickline.setVisible(bool(every) and self.one_file())
        self.fit()
        last = (self._ws().get("final_last") if self._ws() is not None else None) or None
        if last != self.last:                                    # another effort, or the first look since it was opened
            self.last = last
            self.reports = list((last or {}).get("reports") or [])
            self.fill()
        else:
            self.say()
        keep = self.vols.currentRow()
        self.vols.setRowCount(0)
        names = dict(FC.EXCLUDE)
        for vol in self.volumes():
            k = self.vols.rowCount(); self.vols.insertRow(k)
            a = QTableWidgetItem(os.path.basename(vol["docx"])); a.setData(Qt.UserRole, vol["docx"])
            if not os.path.isfile(vol["docx"]):
                a.setForeground(D.color("warn"))
            b = QTableWidgetItem(os.path.basename(vol["pdf"]) if vol["pdf"] else "not set")
            if not vol["pdf"] or not os.path.isfile(vol["pdf"]):
                b.setForeground(D.color("warn"))
            c = QTableWidgetItem(", ".join(names[x] for x in vol["exclude"] if x in names) or "every page counts")
            for col, it in enumerate((a, b, c)):
                self.vols.setItem(k, col, it)
        self.size_rows()
        if self.vols.rowCount():
            self.vols.selectRow(min(max(keep, 0), self.vols.rowCount() - 1))

    def size_rows(self):
        """Each volume's row as tall as its longest name; the list as tall as its rows, up to about four."""
        self.vols.resizeRowsToContents()
        self.vols.setFixedHeight(min(240, self.vols.horizontalHeader().height() + 4 + sum(self.vols.rowHeight(i) for i in range(self.vols.rowCount()))))

    def _sel(self):
        r = self.vols.currentRow()
        it = self.vols.item(r, 0) if r >= 0 else None
        return it.data(Qt.UserRole) if it else None

    def add_volumes(self, paths=None):
        got = self.host.qa_page.add_volumes(paths)
        self.refresh()
        return got

    # 4.312.0 (UF-1, G2): the drafts Documents has are offered, never added on their own (subvols.py)
    def offers(self, every=None):
        try:
            R = self.host.review
            return [] if self.one_file() else SV.offers(self._ws(), R.M if R is not None else None,
                                                        [v["docx"] for v in (self.volumes() if every is None else every)])
        except Exception:  # noqa: BLE001  an offer is never worth a page that will not open
            diag.swallowed()
            return []

    def show_offers(self, every):
        got = self.offers(every)
        self.none.setVisible(not every and not got)
        self.ready.setVisible(not every and bool(got))
        self.ready.line.setText("From Documents: " + ", ".join(os.path.basename(o["file"]) for o in got))
        self.offer.show_text(SV.words(got) if every else "")

    def check_newest(self, run=True):
        """The newest drafts into the check, each in the place of the earlier version there. Returns how many."""
        got = self.offers()
        for o in got:
            if o["instead"]:
                self.host.qa_page.swap_volume(o["instead"], o["file"])
        self.host.qa_page.add_volumes([o["file"] for o in got if not o["instead"]])
        diag.activity("submission_newest_used", n=len(got))
        self.refresh()
        if run and got:
            self.check()
        return len(got)

    def set_pdf(self, path=None, docx=None):
        docx = docx or self._sel()
        if not docx or self._ws() is None:
            self.host.status("Pick a volume first.")
            return ""
        if path is None:
            start = self._ws().get("final_dir", "") or os.path.dirname(docx)
            path, _ = QFileDialog.getOpenFileName(self, "The PDF you will upload", start, "PDF (*.pdf)")
            if not path:
                return ""
        d = dict(self._ws().get("final_pdfs", {}) or {}); d[docx] = path
        self._ws().set("final_pdfs", d)
        self.refresh()
        return path

    def set_exclude(self, kinds=None, docx=None):
        docx = docx or self._sel()
        if not docx or self._ws() is None:
            self.host.status("Pick a volume first.")
            return None
        cur = set((self._ws().get("final_exclude", {}) or {}).get(docx, []))
        if kinds is None:
            dlg = QDialog(self); dlg.setWindowTitle("Pages that do not count"); dv = QVBoxLayout(dlg)
            dv.addWidget(D.label("Tick only what the RFP says does not count against this volume's page limit. "
                                 "Every page counts until you do.", "muted"))
            boxes = {}
            for k, t in FC.EXCLUDE:
                cb = QCheckBox(t); cb.setChecked(k in cur); dv.addWidget(cb); boxes[k] = cb
            bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel); bb.accepted.connect(dlg.accept); bb.rejected.connect(dlg.reject)
            dv.addWidget(bb)
            if dlg.exec() != QDialog.Accepted:
                return None
            kinds = [k for k, cb in boxes.items() if cb.isChecked()]
        d = dict(self._ws().get("final_exclude", {}) or {}); d[docx] = [k for k, _t in FC.EXCLUDE if k in kinds]
        self._ws().set("final_exclude", d)
        self.refresh()
        return d[docx]

    # ------------------------------------------------------------ the check
    def context(self, vols):
        h = self.host
        try:
            h.checks_page.refresh()                                  # its values (page size, file size, the required list) as the effort has them
        except Exception:  # noqa: BLE001
            diag.swallowed()
        ctx = {"effort_name": h.effort_name or ""}
        if self.one_file():                                          # 4.108.0: one file, in quick work
            ctx.update(one_file=True, first=False)
        if h.review is not None and not ctx.get("one_file"):
            ctx["matrix"] = h.review.M
        try:
            ctx["rows"] = h.checks_page._rows()
            ctx["allowed_sizes"] = ("Letter", "A4") if h.checks_page.size.currentText() == "Letter or A4" else (h.checks_page.size.currentText(),)
            ctx["size_mb"] = h.checks_page.mb.value() or None
            ctx["must_contain"], ctx["solicitation"] = h.checks_page.names(), h.checks_page.solicitation()
        except Exception:  # noqa: BLE001
            diag.swallowed()
        try:
            import amendforms as AF, docversions as DV, effortrec as RR
            ctx["amendments"] = AF.states(RR.Record(h.ws.root), DV.Library(h.ws.p("documents")).load(), h.ws.get("final_dir", "") or "")
        except Exception:  # noqa: BLE001
            diag.swallowed()
        try:
            import unfiled as UF
            ctx["other_names"] = [n for n in h.efforts.names() if n not in (h.effort_name, UF.NAME)]
        except Exception:  # noqa: BLE001
            diag.swallowed()
        try:                                                         # 3.66.0: the sections and numbering plans, the field recipes
            import effortrec as RR, fieldrecipes as FR
            import partplan as PP                            # 3.68.0: shared plans for its effort type too
            ctx["part_plans"] = PP.for_effort(h.config_dir, h.ws)
            ctx["recipes"] = FR.effective(h.config_dir, h.ws)
        except Exception:  # noqa: BLE001
            diag.swallowed()
        try:                                                         # 4.270.0 (RC-C): the CUI banner is checked when the effort is CUI
            import ruleguard as RG
            ctx["cui"] = h.ws is not None and RG.is_cui(h.ws) and RG.cui_rule(h.config_dir, h.ws).get("on", True) is not False
        except Exception:  # noqa: BLE001
            diag.swallowed()
        try:                                                         # 4.361.0 (W19): pictures older than the approved ones
            import incoming as IN
            if h.ws is not None and not ctx.get("one_file"):
                ctx["graphics_review"], ctx["pictures_settled"] = h.ws.p("graphics_review"), IN.settled_pictures(h.ws)
        except Exception:  # noqa: BLE001
            diag.swallowed()
        ctx["outline_kept"] = SR.kept(self)                          # 4.353.0 (HT-3)
        ctx["volumes"] = [{"name": v["name"], "docx": v["docx"]} for v in vols]    # 4.361.0 (G2)
        ctx["n_volumes"] = len(vols)                                 # 4.92.0: Outline and Template (subsections.py)
        try:
            ctx["templates"] = self.templates()
        except Exception:  # noqa: BLE001
            diag.swallowed()
        docx = [v["docx"] for v in vols if os.path.isfile(v["docx"])]
        s = getattr(h.acronym_page, "session", None)
        if docx and s is not None and s.effort is not None and not ctx.get("one_file"):
            try:
                ctx["qa_report"] = s.qa_check(docx, None, ctx.get("rows") or (), ())
            except Exception:  # noqa: BLE001
                diag.swallowed()
        if s is not None and h.ws is not None and not ctx.get("one_file"):   # 4.125.0 (AC5): figures and meanings
            try:
                import acrchecks as AK
                from .acrlayout import list_entries
                ctx["acr_checks"] = {}                                   # 4.125.1: by file name, each volume's own
                for v, snap in AK.newest(h.ws).items():
                    ctx["acr_checks"].setdefault(snap.get("file", ""), []).append(dict(snap, volume=v))
                ctx["acr_listed"] = {t: d for t, d in list_entries(s) if t}
                ctx["acr_customer"] = {t: list(d.get("customer_definitions") or []) for t, d in (s.results or {}).items()
                                       if d.get("customer_definitions")}
            except Exception:  # noqa: BLE001
                diag.swallowed()
        return ctx

    def templates(self):
        """{outline volume: {"name", "path", "starts": [(kind, the page's Word file, its name)]}} the templates picked for
        the effort's volumes (namedtemplates.picks), each with its made file and its starting pages."""
        import namedtemplates as NT, templatesets as TS
        h, out = self.host, {}
        for vol, p in NT.picks(h.ws).items():
            t = NT.get(h.config_dir, p.get("id"))
            if not t:
                continue
            rec = TS.recipe({TS.KEY: t.get("sets") or {}})
            out[vol] = {"name": t.get("name") or p.get("name") or "the template", "path": (t.get("made") or {}).get("path") or "",
                        "starts": [(k, path, name) for k, path, _g, name in TS.start_files(h.config_dir, rec)]}
        return out

    def deliverables(self, vols):
        """The report's leading part (4.92.0): every deliverable on the list, read from the effort record and Documents."""
        import subsections as SS
        h = self.host
        rec = lib = None
        try:
            import effortrec as RR
            rec = RR.Record(h.ws.root)
            import docversions as DV
            lib = DV.Library(h.ws.p("documents")).load()
        except Exception:  # noqa: BLE001
            diag.swallowed()
        from .delivact import copies
        eff = ""
        try:
            import effortfolders as EF
            eff = EF.root(h.effort_path) if getattr(h, "effort_path", "") else ""
        except Exception:  # noqa: BLE001
            diag.swallowed()
        sent = None
        try:
            import redlinework as RK                                 # 4.354.0 (RL-A): what Redlining knows of each copy to send
            k = h.redline_page.keeper()
            sent = RK.sent(k) if k is not None else None
        except Exception:  # noqa: BLE001
            diag.swallowed()
        return SS.deliverables(rec, lib, copies(h), vols, eff, sent)

    def whole_context(self, vols, ctx):
        """What the whole effort's lines read (4.91.0): the written rules, the response elements, the package folder."""
        h = self.host
        out = {"docx": [v["docx"] for v in vols]}
        try:
            import effortrec as RR, excerpts as EX
            out["written"] = EX.written_rules(RR.Record(h.ws.root))
        except Exception:  # noqa: BLE001
            diag.swallowed()
        try:
            import effortrec as RR, qachanges as QC                  # 4.322.0 (QA-3)
            out["not_amended"] = QC.said(RR.Record(h.ws.root)) if h.ws is not None else []
        except Exception:  # noqa: BLE001
            diag.swallowed()
        try:
            import custinfo as CI, effortrec as RR                   # 4.328.0 (OS-3)
            out["delivery"] = CI.delivery(RR.Record(h.ws.root)) if h.ws is not None else []
        except Exception:  # noqa: BLE001
            diag.swallowed()
        try:
            import resumecheck as RCK, resumeheads as RHD            # 4.369.0 (RP-2)
            st, heads = RCK.Store(h.ws) if h.ws is not None else None, RHD.load(h.config_dir)
            if st is not None and (st.held or st.files):
                out["resumes"] = ("The resumes can't be read right now: another program is holding the effort's file. Check again." if st.held
                                  else RCK.counts(st.files, heads) if heads else "The resume headings can't be read, so nothing was counted. Open Resumes.")
        except Exception:  # noqa: BLE001
            diag.swallowed()
        try:
            import elementcheck as EC, responseelements as RE
            M = h.review.M if h.review is not None else None
            out["elements"] = EC.check(M, RE.load(h.config_dir)) if M is not None and getattr(M, "outline", None) else None
        except Exception:  # noqa: BLE001
            diag.swallowed()
        try:
            import pkgcheck as PK
            d, cp = (h.ws.get("final_dir", "") or ""), h.checks_page
            out["package"] = None
            if d and os.path.isdir(d):
                out["package"] = PK.check([os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith(".pdf")],
                                          ctx.get("rows") or (), ctx.get("size_mb"),
                                          ctx.get("must_contain") or (), [x.strip() for x in cp.required.toPlainText().splitlines() if x.strip()],
                                          tuple(ctx.get("allowed_sizes") or ("Letter",)), ctx.get("solicitation") or "")
        except Exception:  # noqa: BLE001
            diag.swallowed()
        return out

    def check(self, vols=None):
        vols = vols if vols is not None else self.volumes()
        if not vols:
            self.refresh()
            return []
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            ctx = self.context(vols)
            todo = []                                                # 4.102.8: gathered here, checked off the window's thread
            for vol in vols:
                c = dict(ctx)
                try:
                    c["std"] = self.host.fixcopy_page.std_for(vol["docx"]) if os.path.isfile(vol["docx"]) else None
                except Exception:  # noqa: BLE001
                    diag.swallowed(); c["std"] = None
                try:
                    c["marking"] = ((c["std"] or {}).get("variables") or {}).get("marking") or ""
                except Exception:  # noqa: BLE001
                    c["marking"] = ""
                c["datum_line"] = __import__("datum").line(__import__("skqt.datummark", fromlist=["x"]).state(self.host))    # 4.47.1
                todo.append((vol, c))
            from . import offthread as OT                            # 4.102.8 (B23; 50 l, 51 o): each volume read and checked on a worker
            out = OT.run(self.host, "Checking the volumes", f"{len(todo)} volume{'s' if len(todo) != 1 else ''}: each Word file and its PDF",
                         lambda: [FC.run(vol, c) for vol, c in todo])
            if not ctx.get("one_file"):                              # 4.108.0: one file: the effort's parts come once it is one
                whole = FC.whole(self.whole_context(vols, ctx))
                if whole["lines"]:
                    out.append(whole)                                # kept last, shown first: the volumes keep their places in the list
                out.append(self.deliverables(vols))                  # 4.92.0: what is owed leads the report
        finally:
            QApplication.restoreOverrideCursor()
        try:                                                         # 4.270.0 (RC-C): a failed Must line holds Submit
            import submithold as SH
            SH.mark(self.host.config_dir, self._ws(), out)
        except Exception:  # noqa: BLE001
            diag.swallowed()
        self.reports = out
        self.last = FC.stamp(out)
        if self._ws() is not None:
            self._ws().set("final_last", self.last)                  # 4.91.0: "as of the last check" holds after a restart
        self.fill()
        diag.activity("final_check_run", n=sum(r["counts"][FC.FAIL] for r in out))
        return out

    def totals(self):
        return {k: sum(r["counts"].get(k, 0) for r in self.reports) for k in FC.STATUSES}

    def fill(self):
        self.tree.clear()
        stale = set(FC.changed(self.last, self.volumes()))
        for r in sorted(self.reports, key=lambda r: 0 if r.get("lead") else 1 if r.get("whole") else 2):   # Deliverables, the whole effort, each volume
            c = r["counts"]
            rest = ", ".join(t for t in (f"{c[FC.HUMAN]} need a person" if c[FC.HUMAN] else "",
                                         f"{c.get(FC.NEEDPDF, 0)} need the PDF" if c.get(FC.NEEDPDF) else "") if t)
            top = QTreeWidgetItem([r["volume"], f"{c[FC.FAIL]} fail" if c[FC.FAIL] else (NOTHING if not rest else "No fail"),
                                   rest + ((". " if rest else "") + "Changed since the last check: check again." if r["volume"] in stale else "")])
            f = top.font(0); f.setBold(True); top.setFont(0, f)
            top.setForeground(1, D.color("crit" if c[FC.FAIL] else "ok" if not rest else "warn"))
            self.tree.addTopLevelItem(top)
            secs = {}
            for x in r["lines"]:
                s_it = secs.get(x["section"])
                if s_it is None:
                    s_it = secs[x["section"]] = QTreeWidgetItem([x["section"], "", ""]); top.addChild(s_it)
                key = x.get("open") or ""
                res = x["status"] + (" (Required: holds Submit)" if x.get("holds") else "")
                it = QTreeWidgetItem([x["check"], res, x["detail"], FC.OPENS.get(key, "")])
                if x.get("strength"):
                    it.setToolTip(1, RG_TEXT.get(x["strength"], ""))
                it.setData(0, Qt.UserRole, key); it.setData(0, LINE, (self.reports.index(r), r["lines"].index(x)))
                it.setForeground(1, D.color(TONE[x["status"]])); it.setToolTip(2, x["detail"])
                if key:
                    it.setToolTip(3, "Double-click to open it")
                s_it.addChild(it)
                if x.get("sections"):                                # 4.353.0 (HT-3): Accept or Keep Ours on each
                    SR.add(self, it, x)
            top.setExpanded(True)
            for name, s_it in secs.items():
                kids = [s_it.child(i).text(1) for i in range(s_it.childCount())]
                clean = all(k == FC.PASS for k in kids)
                if clean:                                            # nothing says "done": content can still change
                    s_it.setText(1, NOTHING); s_it.setForeground(1, D.color("ok"))
                else:
                    n = {k: kids.count(k) for k in (FC.FAIL, FC.HUMAN, FC.NEEDPDF)}
                    s_it.setText(1, ", ".join(t for t in (f"{n[FC.FAIL]} fail" if n[FC.FAIL] else "", f"{n[FC.HUMAN]} need a person" if n[FC.HUMAN] else "",
                                                          f"{n[FC.NEEDPDF]} need the PDF" if n[FC.NEEDPDF] else "") if t))
                    s_it.setForeground(1, D.color("crit" if n[FC.FAIL] else "warn" if n[FC.HUMAN] else "accent"))
                s_it.setExpanded(not clean)
        tot = self.totals()
        self.p_fail.setText(f"{tot[FC.FAIL]} fail"); self.p_fail.set_tone("crit" if tot[FC.FAIL] else "ok")
        self.p_human.setText(f"{tot[FC.HUMAN]} need a person"); self.p_human.set_tone("warn" if tot[FC.HUMAN] else "ok")
        self.p_pdf.setText(f"{tot[FC.NEEDPDF]} need the PDF"); self.p_pdf.set_tone("accent" if tot[FC.NEEDPDF] else "ok")
        self.p_pdf.setVisible(bool(tot[FC.NEEDPDF]))
        self.p_pass.setText(f"{tot[FC.PASS]} pass")
        import submithold as SH
        n = len(SH.held(self.reports))
        self.hold.setText(SH.say(n)); self.hold.setVisible(bool(n))
        self.say()
        self.fit()

    def say_left(self, now_utc=None):
        """How long is left to the customer's due time, in its time zone; nothing when no date is known."""
        import branding as BR, duedate as DD
        dd = None
        if self._ws() is not None:
            import effortrec as RR
            if now_utc is None and self.sender() is self.clock:
                dd = self.due
            else:
                rec = RR.Record(self._ws().root)
                dd = self.due = DD.of(rec)
                self.due_zone = dd.zone_key if dd.read else rec.zone_key()
        c = BR.countdown(dd.iso, zone=self.due_zone, now_utc=now_utc) if dd is not None and dd.iso else None
        self.p_left.setText(BR.time_left(c)); self.p_left.set_tone(BR.countdown_tone(c)); self.p_left.setVisible(c is not None)
        self.p_left.setToolTip(f"Due {DD.say(dd.iso, dd.zone)}" if c is not None else "")
        self.clock.start() if c is not None else self.clock.stop()

    def say(self):
        """The line beside the counts: when the last check ran, and what changed since."""
        if not self.reports:
            self.asof.setText("Not checked yet.")
            self.note.setText("Check now reads each volume's Word file as it stands, and its PDF once one is set."); self.note.setVisible(True)
            return
        stale = FC.changed(self.last, self.volumes())
        when = FC.as_of(self.last)
        self.asof.setText((f"As of the last check, {when}." if when else "As of the last check.")
                          + (f" Changed since: {', '.join(stale)}." if stale else ""))
        self.note.setVisible(False)

    def undo_text(self):
        return SR.undo_text(self)

    def undo_here(self):
        return SR.undo(self)

    def open_line(self, it):
        """A line opens the page where it is fixed (the older pages are no longer tabs; 4.91.0)."""
        key = it.data(0, Qt.UserRole) if it is not None else ""
        if not key:
            return False
        diag.activity("final_check_line_opened")
        if key == "pdfbeside":                                       # 4.361.0 (PW-2): the PDF page beside the Word text
            from .pdfbeside import open_on
            r, k = it.data(0, LINE)
            self.beside = open_on(self, self.reports[r], self.reports[r]["lines"][k])
            return self.beside is not None
        return self.host.go(key) is not False

    def export(self, path=None):
        if not self.reports:
            self.host.status("Check first.")
            return ""
        if path is None:
            start = os.path.join(os.path.dirname(self.host.out_path("xref_check")), FC.TITLE + ".xlsx") if self.host.effort_path else ""
            path, _ = QFileDialog.getSaveFileName(self, "Export the report", start, "Excel (*.xlsx)")
            if not path:
                return ""
        FC.export(path, self.reports, self.host.effort_name or "")
        try:
            import effortrec as R
            rec = R.Record(self.host.ws.root)
            tot = self.totals()
            rec.log("check", f"{FC.TITLE}: {sum(1 for r in self.reports if not r.get('whole'))} volume{_pl(sum(1 for r in self.reports if not r.get('whole')))}, {tot[FC.FAIL]} fail, "
                    f"{tot[FC.HUMAN]} need a person ({os.path.basename(path)})", save=True)
        except Exception:  # noqa: BLE001
            diag.swallowed()
        self.host.toast("The report is exported and recorded")
        return path
