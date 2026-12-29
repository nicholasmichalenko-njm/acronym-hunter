"""Matrix > Assign (4.66.0; Nicholas 2026-11-24). The one place a kept requirement or evaluation criterion is linked
to the section of the outline that answers it. On the left the pieces (Not assigned, All, or the ones in the section
picked); on the right the outline with how many each section holds. Pick pieces, pick a section, Assign to section.
Also in this section keeps a piece where it is and adds it here; Take out removes it; Take the suggestions places
every piece that has a suggested section. Nothing else is decided here: what a piece is comes from Shred, the sections
from Outline. The same links as the matrix and the setup. The logic is assignlinks; this is its page.

4.115.0 (M1 of claude/stationkeeper-effort-menu-direction.md; Nicholas "Agreed", 2026-12-05 00:13 MT): no longer a tab.
It is the Matrix page's By requirement grid. A row's Section cell is where it is assigned (double-click it and pick a
section of the outline, or (not assigned)); the outline list on the right is gone. What is left to do is the count
line above the grid (Matrix's own), which sets which rows show here (show_only). Also in this section... asks for the
section; Take out leaves every section. Place on the customer's page is off its More (Shred shows the customer's page).

4.86.0 (step I4): Last changed by, the newest version of a customer document whose changes touched a piece's words
(lastchanged.py, read from what What changed keeps); blank when none did. Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QHBoxLayout, QHeaderView, QLineEdit, QStyledItemDelegate,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

import assignlinks as AL
import diag
import lastchanged as LC
from . import design as D
from .commandbar import CommandBar
from .matrixplace import Placing
from counted import s as _pl

SHOWS = (("unplaced", "Not assigned"), ("all", "All"), ("section", "In the section picked"), ("open", "Not yet addressed"), ("out", "Left out"))
NONE = "(not assigned)"
SEC_COL, LEAD_COL = 2, 3


class SectionCell(QStyledItemDelegate):
    """4.115.0 (M1): the Section cell is a list of the outline's sections; picking one assigns the row there."""
    def __init__(self, view):
        super().__init__(view.table)
        self.view = view

    def createEditor(self, parent, _opt, index):
        if index.column() != SEC_COL:
            return None
        box = QComboBox(parent)
        box.addItem(NONE, "")
        for lab in self.view.labels():
            box.addItem(lab, lab)
        return box

    def setEditorData(self, box, index):
        cur = (index.data() or "").split(";")[0].strip()
        i = box.findData(cur)
        box.setCurrentIndex(i if i >= 0 else 0)
        box.showPopup()

    def setModelData(self, box, _model, index):
        self.view.set_section(index.row(), box.currentData() or "")


class AssignView(Placing, QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.data = []
        self._sec = ""
        v = QVBoxLayout(self); v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); v.setSpacing(D.SPACE["m"])
        self.bar = CommandBar()
        self.b_sug = self.bar.add("Take the suggestions", lambda: self.take_suggestions(),     # 4.115.0: the Section cell assigns
                                  "Every piece not assigned that has a suggested section goes to it (the pieces picked, when some are)")
        self.b_also = self.bar.add("Also in this section...", lambda: self.also(), "The pieces picked stay where they are and are in another section too")
        self.b_out = self.bar.add("Take out", lambda: self.take_out(), "The pieces picked leave every section they are in")
        self.b_imp = self.bar.add("Importance...", lambda: self.importance(),          # 4.112.0 (SM5, his answer 3)
                                  "For the evaluation criteria picked: how much the customer says each counts, and the deliverables it judges")
        for _mk, _nm in AL.MARKS:                                            # 4.68.0: where the pieces picked stand in the draft
            self.bar.more(f"Mark {_nm}", lambda m=_mk: self.mark(m), "Set by a person; the app never sets it")
        v.addWidget(self.bar)
        self.none = D.EmptyState("Nothing to assign yet", "Assign links each requirement kept in Shred to a section of the outline. Keep some in "
                                 "Shred first.", "Open Shred", lambda: self.host.go("assign"))
        v.addWidget(self.none, 1)
        self.body = QWidget(); v.addWidget(self.body, 1)                      # 4.115.0: the grid alone (no outline beside it)
        left = self.body; lv = QVBoxLayout(left); lv.setContentsMargins(0, 0, 0, 0); lv.setSpacing(D.SPACE["s"])
        row = QHBoxLayout(); row.setSpacing(D.SPACE["s"]); lv.addLayout(row)
        self.show_box = QComboBox()
        for k, n in SHOWS:
            self.show_box.addItem(n, k)
        self.show_box.currentIndexChanged.connect(lambda _i: self.fill())
        self.show_box.setVisible(False)                                     # 4.115.0: Matrix's count line sets it (show_only)
        self.kind_box = QComboBox(); self.kind_box.addItem("Requirements and criteria", "")
        for k in AL.KINDS:
            self.kind_box.addItem(AL.NAMES[k] + ("s" if k == "Requirement" else ""), k)
        self.kind_box.setItemText(2, "Evaluation criteria")
        self.kind_box.currentIndexChanged.connect(lambda _i: self.fill())
        row.addWidget(self.kind_box)
        self.find = QLineEdit(); self.find.setPlaceholderText("Find"); self.find.setClearButtonEnabled(True)
        self.find.textChanged.connect(lambda _t: self.fill())
        row.addWidget(self.find, 1)
        self.table = QTableWidget(0, 8)                                     # 4.116.0 (M2): Lead, after Section
        self.table.setHorizontalHeaderLabels(["From", "The customer's words", "Section", "Lead", "Suggested", "Status", "Last changed by", "Importance"])
        self.table.horizontalHeaderItem(7).setToolTip("An evaluation criterion's importance and the deliverables it judges (Importance...)")
        self.table.horizontalHeaderItem(6).setToolTip("The newest version of the customer's document that changed these words")
        self.table.horizontalHeaderItem(3).setToolTip("Who writes the row's section: one lead per section, set here (double-click)")
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows); self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed | QAbstractItemView.SelectedClicked)
        self.table.setItemDelegateForColumn(SEC_COL, SectionCell(self)); self.table.verticalHeader().setVisible(False)
        from .leadcell import LeadCell                                      # 4.116.0 (M2): the row's section's lead
        self.table.setItemDelegateForColumn(LEAD_COL, LeadCell(self.table, host, self._sec_of, self.set_lead))
        self.table.horizontalHeaderItem(SEC_COL).setToolTip("Double-click to assign the row to a section of the outline")
        self.table.setWordWrap(False)
        h = self.table.horizontalHeader(); h.setStretchLastSection(False)
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents); h.setSectionResizeMode(1, QHeaderView.Stretch)
        h.setSectionResizeMode(2, QHeaderView.Interactive); h.setSectionResizeMode(3, QHeaderView.Interactive)
        h.setSectionResizeMode(4, QHeaderView.Interactive)
        self.table.setColumnWidth(2, 170); self.table.setColumnWidth(3, 130); self.table.setColumnWidth(4, 170)
        for c in (5, 6, 7):
            h.setSectionResizeMode(c, QHeaderView.ResizeToContents)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)                # 4.68.0: the mark, on the row
        self.table.customContextMenuRequested.connect(lambda pos: self.row_menu().exec(self.table.viewport().mapToGlobal(pos)))
        self.table.itemSelectionChanged.connect(self.enable)
        self.table.installEventFilter(self)                                 # 4.363.0: Enter takes the suggestion (matrixplace)
        lv.addWidget(self.table, 1)
        self.said = D.label("", "muted"); lv.addWidget(self.said)

    # ------------------------------------------------------------------ state
    def _M(self):
        r = getattr(self.host, "review", None)
        return r.M if r is not None else None

    def section(self):
        return self._sec

    def labels(self):
        """The outline's sections, in order."""
        import compliance as C
        M = self._M()
        return [C.outline_label(o) for o in (M.outline if M is not None else [])]

    def show_only(self, show, kind=""):
        """4.115.0: which rows show (Matrix's count line): 'all', 'unplaced', 'open', or a section's label."""
        if show not in dict(SHOWS):
            self._sec = show; show = "section"
        self.show_box.blockSignals(True); self.show_box.setCurrentIndex(max(0, self.show_box.findData(show))); self.show_box.blockSignals(False)
        self.kind_box.blockSignals(True); self.kind_box.setCurrentIndex(max(0, self.kind_box.findData(kind))); self.kind_box.blockSignals(False)
        return self.fill()

    def picked(self):
        return [self.data[i.row()]["id"] for i in self.table.selectionModel().selectedRows() if i.row() < len(self.data)]

    # ------------------------------------------------------------------ filling
    def refresh(self):
        M = self._M()
        has = M is not None and bool(M.outline) and bool(AL.pieces(M))
        self.none.setVisible(not has); self.body.setVisible(has); self.bar.setVisible(has)
        if not has:
            self.data = []
            return 0
        _per, un, n = AL.counts(M)
        self._sec = self._sec if self._sec in self.labels() else ""
        self.total = (un, n)
        return self.fill()

    def fill(self):
        M = self._M()
        if M is None:
            return 0
        show = self.show_box.currentData()
        sec = self.section()
        if show == "open":                                                # 4.115.0: assigned, not yet marked Addressed
            self.data = [r for r in AL.rows(M, "all", self.kind_box.currentData() or "", self.find.text()) if r["sections"] and r["mark"] != AL.DONE]
        else:
            self.data = AL.rows(M, sec if show == "section" else show, self.kind_box.currentData() or "", self.find.text()) \
                if not (show == "section" and not sec) else []
        t = self.table
        t.blockSignals(True)
        t.setRowCount(len(self.data))
        last = LC.for_host(self.host)                                     # 4.86.0
        imp = self._importance()                                          # 4.112.0 (SM5)
        self._m_ids = self._ms(M)
        from .leadcell import lead_of
        theirs = __import__("outsideplan").theirs(M)                      # 4.366.0: rows not found in a customer document yet
        for r, d in enumerate(self.data):
            e = last.get(d["id"])
            for c, text in enumerate(("  ·  ".join(x for x in (d["ref"], "From their matrix" if d["id"] in theirs else "") if x), " ".join(d["text"].split()), "; ".join(d["sections"]),
                                      lead_of(M, d["sections"][0]) if d["sections"] else "", d["suggested"], d["mark"], LC.text(e),
                                      imp.get(d["id"], ("", ""))[0] if d["id"] in self._m_ids else "")):
                it = QTableWidgetItem(text)
                if c != SEC_COL and not (c == LEAD_COL and d["sections"]):
                    it.setFlags(it.flags() & ~Qt.ItemIsEditable)
                it.setToolTip(d["text"] if c == 1 else (LC.tip(e) if c == 6 else
                                                           imp.get(d["id"], ("", ""))[1] if c == 7 else
                                                           (f"Leads {d['sections'][0]}" if text else "Nobody leads it yet: double-click to name the lead")
                                                           if c == LEAD_COL and d["sections"] else
                                                           d["why"] + ". Enter takes it." if c == 4 and text and d["why"] else text))
                t.setItem(r, c, it)
        t.blockSignals(False)
        t.clearSelection()
        un, n = getattr(self, "total", (0, 0))
        self.said.setText((f"{un} of {n} not assigned." if un else f"All {n} assigned.") + "  Double-click a Section cell to assign the row, or press Enter to take its suggestion.")
        self.enable()
        return len(self.data)

    def enable(self):
        got = bool(self.picked())
        self.b_also.setEnabled(got); self.b_out.setEnabled(got)
        self.b_sug.setEnabled(any(d["suggested"] for d in self.data))
        self.b_imp.setEnabled(any(d["id"] in getattr(self, "_m_ids", ()) for d in self._picked_rows()))

    def pick_section(self, label):
        """The section the next Assign or Also goes to (4.115.0: kept, not shown; the Section cell picks it on screen)."""
        if label in self.labels():
            self._sec = label
            return True
        return False

    def pick_piece(self, iid, all_rows=False):
        """The piece picked in the list of Not assigned (or All), and its suggested section kept for Assign."""
        self.find.setText(""); self.kind_box.setCurrentIndex(0); self.show_box.setCurrentIndex(1 if all_rows else 0)
        self.fill()
        for r, d in enumerate(self.data):
            if d["id"] == iid:
                self.table.selectRow(r); self.table.scrollToItem(self.table.item(r, 1))
                if d["suggested"]:
                    self.pick_section(d["suggested"])
                return True
        return False

    # ------------------------------------------------------------------ the four things
    def _step(self, label, fn):
        """4.187.5 (MX5): one Undo step for a change made here (none when nothing changed). Returns fn()."""
        R = getattr(self.host, "review", None)
        took = False
        if R is not None and hasattr(R, "snap"):
            last = R.undo[-1] if R.undo else None
            R.snap(label)
            took = bool(R.undo) and R.undo[-1] is not last and len(R.undo) >= 1    # a new step (not inside a group's)
        n = fn()
        if took and not n:
            R.undo.pop(); R._fresh = False
        return n

    def _done(self, n, text):
        M = self._M()
        if n:
            M.pending = True
            self.host.changed()
            diag.activity("qt_assign_view")
        self.refresh()
        if n and getattr(self, "on_done", None):                          # 4.115.0: Matrix's count line follows
            self.on_done()
        self.host.status(text)
        return n

    def set_section(self, row, label):
        """4.115.0 (M1): the row's Section cell set: the piece goes to label, or leaves every section when label is ''."""
        if not (0 <= row < len(self.data)):
            return 0
        iid = self.data[row]["id"]
        if not label:
            n = self._step("take out of its sections", lambda: AL.take_out(self._M(), [iid]))
            return self._done(n, "Taken out of its sections." if n else "Not in a section.")
        n = self._step(f"assign to {label}", lambda: AL.assign(self._M(), [iid], label))
        return self._done(n, f"Assigned to {label}." if n else f"Already in {label}.")

    def _sec_of(self, index):
        r = index.row()
        return self.data[r]["sections"][0] if 0 <= r < len(self.data) and self.data[r]["sections"] else ""

    def set_lead(self, label, name):
        """4.116.0 (M2): the lead of label (the row's section), for every row in it."""
        from .leadcell import set_lead
        n = self._step(f"lead of {label}", lambda: int(set_lead(self._M(), label, name)))
        return self._done(n, (f"{label}: led by {name}." if name else f"{label}: no lead.") if n else "No change.")

    def ask_section(self, title):
        """The section picked from the outline's, or ""."""
        from PySide6.QtWidgets import QInputDialog
        labs = self.labels()
        if not labs:
            return ""
        lab, ok = QInputDialog.getItem(self, title, "Section of the outline:", labs, 0, False)
        return lab if ok else ""

    def assign(self, sec=None):
        ids = self.picked()
        sec = sec or self.section()
        if not ids or not sec:
            self.host.status("Pick the rows first, then a section in a row's Section cell.")
            return 0
        n = self._step(f"assign to {sec}", lambda: AL.assign(self._M(), ids, sec))
        return self._done(n, f"{n} assigned to {sec}." if n else f"Already in {sec}.")

    def also(self, sec=None):
        ids = self.picked()
        if ids and not sec:
            sec = self.ask_section("Also in this section")
        if not ids or not sec:
            self.host.status("Pick the rows first.")
            return 0
        n = self._step(f"also in {sec}", lambda: AL.also(self._M(), ids, sec))
        return self._done(n, f"{n} also in {sec}." if n else f"Already in {sec}.")

    def take_out(self):
        ids = self.picked()
        if not ids:
            return 0
        sec = self.section() if self.show_box.currentData() == "section" else ""
        n = self._step("take out", lambda: AL.take_out(self._M(), ids, sec))
        return self._done(n, (f"{n} taken out of {sec}." if sec else f"{len(ids)} piece{_pl(len(ids))} taken out of their sections.") if n else "Not in a section.")

    def mark(self, mark):
        """4.68.0: the pieces picked are Not started (''), Drafted or Addressed."""
        ids = self.picked()
        if not ids:
            self.host.status("Pick the pieces on the left first.")
            return 0
        n = self._step(f"mark {mark or 'Not started'}", lambda: AL.set_mark(self._M(), ids, mark))
        return self._done(n, f"{n} marked {mark or 'Not started'}." if n else f"Already {mark or 'Not started'}.")

    def row_menu(self):
        from PySide6.QtWidgets import QMenu
        m = QMenu(self)
        if self.place_menu(m):                                               # 4.363.0: what Place did (matrixplace); left out: no marks
            return m
        m.addSeparator()
        for mk, nm in AL.MARKS:
            m.addAction(f"Mark {nm}", lambda k=mk: self.mark(k))
        return m

    def take_suggestions(self):
        ids = self.picked() or None
        n = self._step("take the suggestions", lambda: AL.take_suggestions(self._M(), ids))
        return self._done(n, f"{n} placed in the section suggested." if n else "No piece has a suggested section.")


    # ------------------------------------------------------------------ 4.112.0 (SM5): importance on the M rows
    def _rec(self):
        import effortrec as R
        return R.Record(self.host.ws.root) if getattr(self.host, "ws", None) is not None else None

    @staticmethod
    def _ms(M):
        """The ids of the evaluation criteria: marked Evaluation Criterion (M) in Shred, or read as one."""
        import compmark as CM
        import setupdoc as SD
        return {it["id"] for it in (M.items if M is not None else []) if "evaluation" in CM.kinds_of(it) or SD.kind_of(it) == "Evaluation"}

    def _picked_rows(self):
        ids = set(self.picked())
        return [d for d in self.data if d["id"] in ids]

    def _importance(self):
        """{row id: (importance, what it judges)} for the rows that have a factor."""
        import custfocus as F
        import deliverables as DL
        rec = self._rec()
        if rec is None:
            return {}
        names = {x["id"]: x["name"] for x in DL.items(rec)}
        out = {}
        for f in F.factors(rec):
            if f.get("sid"):
                judged = [names[i] for i in (f.get("deliverables") or []) if i in names]
                out[f["sid"]] = (f.get("importance", "Not stated"), "Judges: " + (", ".join(judged) if judged else "no deliverable tied yet"))
        return out

    def importance(self, answer=None):
        """Importance...: the importance and the deliverables judged, for the evaluation criteria picked. answer (tests):
        (importance, [deliverable ids]). Returns how many rows were set."""
        import custfocus as F
        import deliverables as DL
        M, rec = self._M(), self._rec()
        ms = self._ms(M)
        rows = [d for d in self._picked_rows() if d["id"] in ms]
        if M is None or rec is None or not rows:
            self.host.status("Pick one or more evaluation criteria first.")
            return 0
        items = [x for x in (next((i for i in M.items if i["id"] == d["id"]), None) for d in rows) if x]
        first = F.factor_of_row(rec, items[0]["id"]) if items else None
        if answer is None:
            from PySide6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox
            dlg = QDialog(self); dlg.setWindowTitle("Importance"); v = QVBoxLayout(dlg)
            v.addWidget(D.label(f"{len(items)} evaluation criteri{'on' if len(items) == 1 else 'a'}", "muted"))
            box = QComboBox()
            for x in F.IMPORTANCE:
                box.addItem(x)
            box.setCurrentText((first or {}).get("importance") or F.importance_guess(items[0].get("text", "")) or "Not stated")
            v.addWidget(D.label("How much it counts, in the customer's words", None)); v.addWidget(box)
            v.addWidget(D.label("The deliverables it judges", None))
            ticks = []
            for x in DL.items(rec):
                cb = QCheckBox(x["name"]); cb.setChecked(x["id"] in ((first or {}).get("deliverables") or [])); cb.did = x["id"]
                v.addWidget(cb); ticks.append(cb)
            if not ticks:
                v.addWidget(D.label("No deliverables yet. Mark them in Shred or add them on Deliverables.", "muted"))
            bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel); bb.accepted.connect(dlg.accept); bb.rejected.connect(dlg.reject)
            v.addWidget(bb)
            if dlg.exec() != QDialog.Accepted:
                return 0
            answer = (box.currentText(), [cb.did for cb in ticks if cb.isChecked()])
        n = F.set_rows(rec, items, answer[0], answer[1])
        diag.activity("eval_importance_set", n=n)
        self.fill()
        self.host.status(f"{n} evaluation criteri{'on' if n == 1 else 'a'}: {answer[0]}.")
        return n
