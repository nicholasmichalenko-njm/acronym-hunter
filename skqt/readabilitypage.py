"""Readability (4.229.0, TE1 of claude/stationkeeper-technical-editing-direction.md; his card of 2026-12-18 19:15 MT,
"Section with three pages"): how hard each section of a draft is to read, lifted out of Copy Review onto a page of its
own under Technical Editing. Pick a draft (the same list Copy Review has) and Read: grade level (Flesch-Kincaid), words
a sentence and the share of sentences in the passive, by section. The draft is only read. Rules only; nothing leaves
the PC."""
import os

from PySide6.QtWidgets import QComboBox, QHBoxLayout, QHeaderView, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

import diag
import techedit as T
from . import design as D
from .draftfollow import follow
from counted import s as _pl

COLS = ["Section", "Grade", "Words a sentence", "Passive", "Words"]


class ReadabilityPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.stats = []
        v = QVBoxLayout(self); v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"])
        v.setSpacing(D.SPACE["m"])
        v.addWidget(D.label("Grade level, words a sentence and the share of sentences in the passive, for each section of a "
                            "draft. Plain language aims at grade 12 or under and sentences of about 20 words.", "muted"))
        top = QHBoxLayout(); v.addLayout(top)
        top.addWidget(D.label("Draft", "label", wrap=False))
        self.draft = QComboBox(); self.draft.setMinimumWidth(260); top.addWidget(self.draft, 1)
        self.b_read = D.button("Read", "primary", lambda: self.read()); top.addWidget(self.b_read)
        self.sum = D.label("", "muted"); v.addWidget(self.sum)
        self.t = QTableWidget(0, len(COLS)); self.t.setHorizontalHeaderLabels(COLS)
        self.t.verticalHeader().setVisible(False); self.t.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.t.setColumnWidth(2, 130)                              # its heading in full
        v.addWidget(self.t, 1)

    def files(self):
        """Copy Review's drafts: the effort's Volumes folder and any added there."""
        te = getattr(self.host, "techedit_page", None)
        if te is None:
            return []
        return list(dict.fromkeys(te.volumes() + [f for f in te.files if os.path.isfile(f)]))

    def refresh(self):
        keep = self.draft.currentData()
        fs = self.files()
        self.draft.blockSignals(True); self.draft.clear()
        for f in fs:
            self.draft.addItem(os.path.basename(f), f)
        self.draft.setCurrentIndex(max(0, self.draft.findData(follow(self, keep))))      # 4.313.0 (G13)
        self.draft.blockSignals(False)
        follow(self, self.draft.currentData())
        self.b_read.setEnabled(bool(fs))
        if not fs:
            self.sum.setText("No draft yet: put drafts in the effort's Volumes folder, or Add files... on Copy Review.")

    def read(self, path=None):
        path = path or self.draft.currentData()
        if not path or not os.path.isfile(path):
            self.host.status("Pick a draft first.")
            return []
        try:
            self.stats = T.section_stats(T.read(path)[0])
        except Exception as e:  # noqa: BLE001
            diag.swallowed()
            self.host.status(f"The draft could not be read ({type(e).__name__}).")
            return []
        self.t.setRowCount(0)
        for s in self.stats:
            r = self.t.rowCount(); self.t.insertRow(r)
            vals = (s["section"], f"{s['grade']:g}", f"{s['per_sentence']:g}", f"{round(s['passive_share'] * 100)}%", str(s["words"]))
            for c, val in enumerate(vals):
                it = QTableWidgetItem(val)
                if c == 1 and s["grade"] > 14:
                    it.setForeground(D.color("warn"))
                self.t.setItem(r, c, it)
        words = sum(s["words"] for s in self.stats)
        self.sum.setText(f"{os.path.basename(path)}: {len(self.stats)} section{_pl(len(self.stats))}, {words} words." if self.stats else
                         f"{os.path.basename(path)} has no running text to read.")
        return self.stats
