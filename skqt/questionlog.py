"""The Question log in Qt (4.102.0; step A4 of the setup-to-the-author-packet direction, UX decision 97): the second
tab of Authors. One row per question an author typed into a returned packet: who asked, about which task and section,
when, and Open, Answered or Applied. Answer... (or a double-click) opens the question with a box for the answer and one
tick that sends the answer to every author. An answer rides out at the top of the next author packet; nothing is sent
by the app. Decision 97 put the log on a page beside Data calls; that page is set aside, so it is a tab here (Nicholas
2026-12-01, "A tab on Authors"). Rules only (No AI); nothing leaves the PC."""
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QDialog, QHBoxLayout, QHeaderView, QPlainTextEdit,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

import authorq as AQ
from saydate import day as say_day
from . import design as D

COLS = ("No.", "From", "About", "Asked", "Status", "Question", "Answer")
EMPTY = ("No questions yet", "An author asks in a box named \"" + AQ.BOX + "\" in their author packet. Read answers... "
         "brings the questions of a returned file here.", "Read answers...")
EVERYONE = "Send this answer to every author"


class AnswerDialog(QDialog):
    """One question, to read, with its answer to type."""

    def __init__(self, parent, rec, q):
        super().__init__(parent)
        self.setWindowTitle(f"Question {AQ.code_of(q)}")
        self.setMinimumWidth(640)
        v = QVBoxLayout(self)
        who = q.get("author") or "An author not named by the file"
        v.addWidget(D.label(f"{who}, {say_day(q.get('at', ''))}. {AQ.about_text(rec, q)}.", "muted"))
        self.question = QPlainTextEdit(q.get("text", "")); self.question.setReadOnly(True); self.question.setMaximumHeight(120)
        v.addWidget(self.question)
        v.addWidget(D.label("Your answer", "label"))
        self.answer = QPlainTextEdit(q.get("answer", ""))
        self.answer.setPlaceholderText("It goes out at the top of the next author packet. Leave it empty to keep the question open.")
        v.addWidget(self.answer, 1)
        self.everyone = QCheckBox(EVERYONE); self.everyone.setChecked(bool(q.get("everyone")))
        self.everyone.setToolTip("Each author gets it once, at the top of their next packet. Without the tick only the author who asked gets it.")
        v.addWidget(self.everyone)
        row = QHBoxLayout(); row.addStretch(1)
        row.addWidget(D.button("Cancel", "ghost", self.reject))
        self.ok = D.button("Keep the answer", "primary", self.accept); self.ok.setDefault(True); row.addWidget(self.ok)
        v.addLayout(row)

    def values(self):
        return {"text": self.answer.toPlainText(), "everyone": self.everyone.isChecked()}


class QuestionLog(QWidget):
    def __init__(self, page):
        super().__init__()
        self.page = page                                         # the Authors page: its record, its Read answers...
        self.qs = []
        v = QVBoxLayout(self)
        v.setContentsMargins(0, D.SPACE["s"], 0, 0); v.setSpacing(D.SPACE["s"])
        top = QHBoxLayout()
        self.line = D.label("", "label"); top.addWidget(self.line, 1)
        self.answer_btn = D.button("Answer...", "primary", lambda: self.answer(),
                                   "Type the answer to the question picked. It goes out at the top of the next author packet.")
        top.addWidget(self.answer_btn)
        v.addLayout(top)
        t = QTableWidget(0, len(COLS)); t.setHorizontalHeaderLabels(COLS)
        t.verticalHeader().setVisible(False); t.setSelectionBehavior(QAbstractItemView.SelectRows)
        t.setSelectionMode(QAbstractItemView.SingleSelection); t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.horizontalHeader().setStretchLastSection(True)
        for c, wd in enumerate((60, 150, 250, 100, 190, 330)):
            t.horizontalHeader().setSectionResizeMode(c, QHeaderView.Interactive)
            t.setColumnWidth(c, wd)
        t.itemSelectionChanged.connect(self._picked)
        t.itemDoubleClicked.connect(lambda _i: self.answer())
        self.table = t
        v.addWidget(t, 1)
        self.empty = D.EmptyState(EMPTY[0], EMPTY[1], EMPTY[2], lambda: self.page.read())
        v.addWidget(self.empty, 1)

    def _picked(self):
        self.answer_btn.setEnabled(0 <= self.table.currentRow() < len(self.qs))

    def fill(self):
        rec = self.page.rec()
        keep = self.qs[self.table.currentRow()]["id"] if 0 <= self.table.currentRow() < len(self.qs) else None
        order = {"Open": 0, "Answered": 1, "Applied": 2}
        self.qs = sorted(AQ.items(rec), key=lambda q: (order.get(q.get("status"), 0), q.get("n", 0)))   # what waits on him first
        none = not self.qs
        for x in (self.line, self.answer_btn, self.table):
            x.setVisible(not none)
        self.empty.setVisible(none)
        self.line.setText(AQ.line(rec) if rec is not None else "")
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.qs))
        for r, q in enumerate(self.qs):
            st = q.get("status", "Open") + (", to every author" if q.get("everyone") and q.get("status") != "Open" else "")
            vals = (AQ.code_of(q), q.get("author") or "Not named", AQ.about_text(rec, q), say_day(q.get("at", "")), st,
                    q.get("text", ""), q.get("answer", ""))
            for c, val in enumerate(vals):
                it = QTableWidgetItem(str(val).replace("\n", " "))
                if c >= 5:
                    it.setToolTip(str(val))
                self.table.setItem(r, c, it)
        self.table.clearSelection(); self.table.setCurrentCell(-1, -1)
        self.table.blockSignals(False)
        if keep is not None:
            self.select(keep)
        self._picked()
        return len(self.qs)

    def select(self, qid):
        for r, q in enumerate(self.qs):
            if q["id"] == qid:
                self.table.selectRow(r)
                return True
        return False

    def answer(self, values=None):
        """The answer to the question picked, kept; it rides out with the next author packet."""
        rec = self.page.rec()
        r = self.table.currentRow()
        if rec is None or not 0 <= r < len(self.qs):
            return False
        q = self.qs[r]
        if values is None:
            d = AnswerDialog(self, rec, q)
            if d.exec() != QDialog.Accepted:
                return False
            values = d.values()
        ok = AQ.answer(rec, q["id"], values.get("text", ""), everyone=values.get("everyone", False))
        if ok:
            now = AQ.get(rec, q["id"])
            code = AQ.code_of(q)
            if not now.get("answer"):
                say = f"Question {code} is open again."
            elif now.get("everyone"):
                say = f"Question {code} answered. The answer goes out at the top of every author's next packet: Send author packets..."
            elif q.get("author"):
                say = f"Question {code} answered. The answer goes out at the top of {q['author']}'s next packet: Send author packets..."
            else:
                say = f"Question {code} answered, but its file did not name its author: tick {EVERYONE} for it to go out."
            self.page.host.status(say)
        self.page.fill()
        self.select(q["id"])
        return ok
