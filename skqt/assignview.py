"""Matrix > Assign (4.66.0; Nicholas 2026-11-24). The one place a kept requirement or evaluation criterion is linked
to the section of the outline that answers it. On the left the pieces (Not assigned, All, or the ones in the section
picked); on the right the outline with how many each section holds. Pick pieces, pick a section, Assign to section.
Also in this section keeps a piece where it is and adds it here; Take out removes it; Take the suggestions places
every piece that has a suggested section. Nothing else is decided here: what a piece is comes from Shred, the sections
from Outline. The same links as Place on the customer's page (More), the matrix and the setup. The logic is
assignlinks; this is its page.

4.86.0 (step I4): Last changed by, the newest version of a customer document whose changes touched a piece's words
(lastchanged.py, read from what What changed keeps); blank when none did. Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QHBoxLayout, QHeaderView, QLineEdit, QSplitter, QTableWidget,
                               QTableWidgetItem, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

import assignlinks as AL
import diag
import lastchanged as LC
from . import design as D
from .commandbar import CommandBar

SHOWS = (("unplaced", "Not assigned"), ("all", "All"), ("section", "In the section picked"))


class AssignView(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.data = []
        v = QVBoxLayout(self); v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); v.setSpacing(D.SPACE["m"])
        self.bar = CommandBar()
        self.b_assign = self.bar.primary("Assign to section", lambda: self.assign(), "The pieces picked go to the section picked")
        self.b_sug = self.bar.add("Take the suggestions", lambda: self.take_suggestions(),
                                  "Every piece not assigned that has a suggested section goes to it (the pieces picked, when some are)")
        self.b_also = self.bar.add("Also in this section", lambda: self.also(), "The pieces picked stay where they are and are in the section picked too")
        self.b_out = self.bar.add("Take out", lambda: self.take_out(), "The pieces picked leave the section picked, or every section when none is picked")
        self.b_imp = self.bar.add("Importance...", lambda: self.importance(),          # 4.112.0 (SM5, his answer 3)
                                  "For the evaluation criteria picked: how much the customer says each counts, and the deliverables it judges")
        for _mk, _nm in AL.MARKS:                                            # 4.68.0: where the pieces picked stand in the draft
            self.bar.more(f"Mark {_nm}", lambda m=_mk: self.mark(m), "Set by a person; the app never sets it")
        self.bar.more_sep()
        self.bar.more("Place on the customer's page...", lambda: self.host.go("place"), "The customer's page with the outline beside it")
        v.addWidget(self.bar)
        self.none = D.EmptyState("Nothing to assign yet", "Assign links each requirement kept in Shred to a section of the outline. Keep some in "
                                 "Shred first.", "Open Shred", lambda: self.host.go("assign"))
        v.addWidget(self.none, 1)
        self.body = QSplitter(Qt.Horizontal); v.addWidget(self.body, 1)
        left = QWidget(); lv = QVBoxLayout(left); lv.setContentsMargins(0, 0, 0, 0); lv.setSpacing(D.SPACE["s"])
        row = QHBoxLayout(); row.setSpacing(D.SPACE["s"]); lv.addLayout(row)
        self.show_box = QComboBox()
        for k, n in SHOWS:
            self.show_box.addItem(n, k)
        self.show_box.currentIndexChanged.connect(lambda _i: self.fill())
        row.addWidget(self.show_box)
        self.kind_box = QComboBox(); self.kind_box.addItem("Requirements and criteria", "")
        for k in AL.KINDS:
            self.kind_box.addItem(AL.NAMES[k] + ("s" if k == "Requirement" else ""), k)
        self.kind_box.setItemText(2, "Evaluation criteria")
        self.kind_box.currentIndexChanged.connect(lambda _i: self.fill())
        row.addWidget(self.kind_box)
        self.find = QLineEdit(); self.find.setPlaceholderText("Find"); self.find.setClearButtonEnabled(True)
        self.find.textChanged.connect(lambda _t: self.fill())
        row.addWidget(self.find, 1)
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(["From", "The customer's words", "Section", "Suggested", "Status", "Last changed by", "Importance"])
        self.table.horizontalHeaderItem(6).setToolTip("An evaluation criterion's importance and the deliverables it judges (Importance...)")
        self.table.horizontalHeaderItem(5).setToolTip("The newest version of the customer's document that changed these words")
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows); self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers); self.table.verticalHeader().setVisible(False)
        self.table.setWordWrap(False)
        h = self.table.horizontalHeader(); h.setStretchLastSection(False)
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents); h.setSectionResizeMode(1, QHeaderView.Stretch)
        h.setSectionResizeMode(2, QHeaderView.Interactive); h.setSectionResizeMode(3, QHeaderView.Interactive)
        self.table.setColumnWidth(2, 170); self.table.setColumnWidth(3, 170)
        h.setSectionResizeMode(4, QHeaderView.ResizeToContents); h.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)                # 4.68.0: the mark, on the row
        self.table.customContextMenuRequested.connect(lambda pos: self.row_menu().exec(self.table.viewport().mapToGlobal(pos)))
        self.table.itemSelectionChanged.connect(self.enable)
        lv.addWidget(self.table, 1)
        self.said = D.label("", "muted"); lv.addWidget(self.said)
        self.body.addWidget(left)
        self.tree = QTreeWidget(); self.tree.setHeaderLabels(["Outline", "Pieces"]); self.tree.setRootIsDecorated(False)
        self.tree.header().setSectionResizeMode(0, QHeaderView.Stretch); self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.tree.header().setStretchLastSection(False)
        self.tree.itemSelectionChanged.connect(self.section_picked)
        self.tree.itemDoubleClicked.connect(lambda _it, _c: self.assign())
        self.tree.setToolTip("Pick a section, then Assign to section. Double-click assigns the pieces picked.")
        self.body.addWidget(self.tree)
        self.body.setStretchFactor(0, 3); self.body.setStretchFactor(1, 1); self.body.setSizes([880, 360])

    # ------------------------------------------------------------------ state
    def _M(self):
        r = getattr(self.host, "review", None)
        return r.M if r is not None else None

    def section(self):
        it = self.tree.currentItem()
        return it.data(0, Qt.UserRole) if it is not None else ""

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
        keep = self.section()
        per, un, n = AL.counts(M)
        self.tree.blockSignals(True)
        self.tree.clear()
        import compliance as C
        base = min((o.get("level", 1) for o in M.outline), default=1)
        for o in M.outline:
            lab = C.outline_label(o)
            it = QTreeWidgetItem(["    " * max(0, o.get("level", 1) - base) + lab, str(per.get(lab, "") or "")])
            it.setData(0, Qt.UserRole, lab); it.setToolTip(0, lab)
            it.setTextAlignment(1, Qt.AlignRight | Qt.AlignVCenter)
            self.tree.addTopLevelItem(it)
            if lab == keep:
                self.tree.setCurrentItem(it)
        self.tree.blockSignals(False)
        self.total = (un, n)
        return self.fill()

    def fill(self):
        M = self._M()
        if M is None:
            return 0
        show = self.show_box.currentData()
        sec = self.section()
        self.data = AL.rows(M, sec if show == "section" else show, self.kind_box.currentData() or "", self.find.text()) \
            if not (show == "section" and not sec) else []
        t = self.table
        t.blockSignals(True)
        t.setRowCount(len(self.data))
        last = LC.for_host(self.host)                                     # 4.86.0
        imp = self._importance()                                          # 4.112.0 (SM5)
        self._m_ids = self._ms(M)
        for r, d in enumerate(self.data):
            e = last.get(d["id"])
            for c, text in enumerate((d["ref"], " ".join(d["text"].split()), "; ".join(d["sections"]), d["suggested"], d["mark"], LC.text(e),
                                      imp.get(d["id"], ("", ""))[0] if d["id"] in self._m_ids else "")):
                it = QTableWidgetItem(text); it.setToolTip(d["text"] if c == 1 else (LC.tip(e) if c == 5 else
                                                           imp.get(d["id"], ("", ""))[1] if c == 6 else text))
                t.setItem(r, c, it)
        t.blockSignals(False)
        t.clearSelection()
        un, n = getattr(self, "total", (0, 0))
        self.said.setText((f"{un} of {n} not assigned." if un else f"All {n} assigned.") +
                          ("  Pick a section on the right to see what is in it." if show == "section" and not sec else ""))
        self.enable()
        return len(self.data)

    def section_picked(self):
        if self.show_box.currentData() == "section":
            self.fill()
        self.enable()

    def enable(self):
        got, sec = bool(self.picked()), bool(self.section())
        self.b_assign.setEnabled(got and sec); self.b_also.setEnabled(got and sec); self.b_out.setEnabled(got)
        self.b_sug.setEnabled(any(d["suggested"] for d in self.data))
        self.b_imp.setEnabled(any(d["id"] in getattr(self, "_m_ids", ()) for d in self._picked_rows()))

    def pick_section(self, label):
        """4.67.0 (from Check): the section picked in the outline, the list on Not assigned."""
        self.show_box.setCurrentIndex(0)
        for i in range(self.tree.topLevelItemCount()):
            if self.tree.topLevelItem(i).data(0, Qt.UserRole) == label:
                self.tree.setCurrentItem(self.tree.topLevelItem(i)); self.tree.scrollToItem(self.tree.topLevelItem(i))
                return True
        return False

    def pick_piece(self, iid, all_rows=False):
        """4.67.0 (from Check): the piece picked in the list of Not assigned, and its suggested section in the outline."""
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
    def _done(self, n, text):
        M = self._M()
        if n:
            M.pending = True
            self.host.changed()
            diag.activity("qt_assign_view")
        self.refresh()
        self.host.status(text)
        return n

    def assign(self):
        ids, sec = self.picked(), self.section()
        if not ids or not sec:
            self.host.status("Pick the pieces on the left and a section on the right.")
            return 0
        n = AL.assign(self._M(), ids, sec)
        return self._done(n, f"{n} assigned to {sec}." if n else f"Already in {sec}.")

    def also(self):
        ids, sec = self.picked(), self.section()
        if not ids or not sec:
            self.host.status("Pick the pieces on the left and a section on the right.")
            return 0
        n = AL.also(self._M(), ids, sec)
        return self._done(n, f"{n} also in {sec}." if n else f"Already in {sec}.")

    def take_out(self):
        ids = self.picked()
        if not ids:
            return 0
        sec = self.section() if self.show_box.currentData() == "section" else ""
        n = AL.take_out(self._M(), ids, sec)
        return self._done(n, (f"{n} taken out of {sec}." if sec else f"{len(ids)} piece(s) taken out of their sections.") if n else "Not in a section.")

    def mark(self, mark):
        """4.68.0: the pieces picked are Not started (''), Drafted or Addressed."""
        ids = self.picked()
        if not ids:
            self.host.status("Pick the pieces on the left first.")
            return 0
        n = AL.set_mark(self._M(), ids, mark)
        return self._done(n, f"{n} marked {mark or 'Not started'}." if n else f"Already {mark or 'Not started'}.")

    def row_menu(self):
        from PySide6.QtWidgets import QMenu
        m = QMenu(self)
        for mk, nm in AL.MARKS:
            m.addAction(f"Mark {nm}", lambda k=mk: self.mark(k))
        return m

    def take_suggestions(self):
        ids = self.picked() or None
        n = AL.take_suggestions(self._M(), ids)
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
