"""The customer's answers, on their own view of Customer Q&A (4.321.0, QA-2; his cards 2026-12-23 "Read their file, every question" and
"Only facts we will repeat"). A Q&A file in Documents is offered (nothing runs by itself, 4.234.0); one click reads it. Each answer,
to our question or another company's, waits until a person says what it does. The rules: qaanswers.py; the reader: qaread.py.

files(host, rec) -> [(version id, file name)] of the Q&A files not read yet
read(host, version id) -> what qaanswers.take returned, or the words that say why nothing was read
Offer(page): the line that offers a file        AnswersView(page): the list, and one answer beside it with its picks
Rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QButtonGroup, QComboBox, QCompleter, QFormLayout, QFrame, QHBoxLayout, QLineEdit, QPlainTextEdit, QRadioButton,
                               QScrollArea, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

import custqa as Q
import diag
import qaanswers as QA
import qachanges as QC
from . import custqamarks as MK
from . import design as D
from .titlecase import keep

SHOW = ("Not Reviewed Yet", "All", "Our Questions", "Other Companies'", "Not in an Amendment Yet")
COLS = ("Whose", "No.", "Question", "What It Does")


def _lib(host):
    import docversions as DV
    return DV.Library(host.ws.p("documents")).load()


def files(host, rec, lib=None):
    """The newest version of each document typed Q&A (or kept with the Q&A), not read and not set aside."""
    import docversions as DV
    if host.ws is None or rec is None:
        return []
    names = {"Q&A"} | {new for old, new in DV.TYPE_ALIAS.items() if old == "Q&A"}
    return [(d["versions"][-1]["id"], d["versions"][-1].get("file") or d["name"]) for d in (lib or _lib(host)).all if d.get("versions")
            and (d.get("category") == "qa" or (d.get("type") in names and d.get("category", "customer") != "ours"))
            and not QA.was_read(rec, d["versions"][-1]["id"])]


def read(host, version):
    import effortrec as R
    import qaread as QR
    from . import sharedfacts as SF
    lib = _lib(host)
    v = next((x for d in lib.all for x in d["versions"] if x["id"] == version), None)
    if v is None:
        return "That file is not in Documents any more."
    name = v.get("file", "")
    QApplication.setOverrideCursor(Qt.WaitCursor)
    try:
        try:
            rows = QR.read(lib.path_of(v) or "")
        except ValueError:
            rows = []
        if not rows:                                  # a scanned file, or one that is not here: the words Documents holds of it
            rows = QR.of_text([s.get("text", "") if isinstance(s, dict) else str(s) for s in lib.text(v)])
        if not any(r["answer"] for r in rows):
            return f"No questions and answers were found in {name}. Type them in under Our Questions."
        got = QA.take(R.Record(host.ws.root), rows, name, version=version, who=SF.who() or None)
    finally:
        QApplication.restoreOverrideCursor()
    diag.activity("qa_answers_read", n=got["ours"] + got["ask"] + got["others"])
    return got


def says(got):
    """'2 answers to our questions, 1 to check, 12 from other companies' questions': what a file brought."""
    parts = [f"{got['ours']} to our questions" if got["ours"] else "", f"{got['ask']} that may be ours" if got["ask"] else "",
             f"{got['others']} to other companies' questions" if got["others"] else ""]
    new = ", ".join(p for p in parts if p)
    return "Answers read: " + (new or "nothing new") + (f". {got['blank']} with no answer yet" if got["blank"] else "")


class Offer(QFrame):
    def __init__(self, page):
        super().__init__()
        self.page, self.version, self.failed = page, "", ""
        self.setObjectName("qaOffer")
        D.themed(self, lambda t: f"QFrame#qaOffer{{background:{t['accent_soft']};border:none;border-left:4px solid {t['accent']};border-radius:4px;}}")
        h = QHBoxLayout(self); h.setContentsMargins(D.SPACE["m"], 6, D.SPACE["s"], 6); h.setSpacing(D.SPACE["s"])
        self.says = D.label("", None); keep(self.says); h.addWidget(self.says, 1)
        self.read_btn = D.button("Read the Answers", None, self.read, "Fills in the answers to your questions and lists every other company's. Nothing takes effect until it is reviewed")
        self.skip_btn = D.button("Not This One", "ghost", self.skip, "It holds no answers. It stays in Documents and is not offered again")
        h.addWidget(self.read_btn); h.addWidget(self.skip_btn)
        self.hide()

    def fill(self, rec):
        got = files(self.page.host, rec) if rec is not None else []
        self.setVisible(bool(got))
        if got:
            if got[0][0] != self.version:
                self.failed = ""
            self.version = got[0][0]
            self.says.setText(self.failed or f"{got[0][1]} is new, not read yet." + (f" {len(got) - 1} more after it." if len(got) > 1 else ""))

    def read(self):
        got = read(self.page.host, self.version)
        if isinstance(got, str):
            self.failed = got
            return self.fill(self.page.rec())
        self.page.host.toast(says(got))
        self.page.refresh()
        self.page.view("answers")

    def skip(self):
        rec = self.page.rec()
        rec.data.setdefault(QA.READ, {})[self.version] = "set aside"
        rec.save()
        self.page.refresh()


class AnswersView(QWidget):
    def __init__(self, page):
        super().__init__()
        self.page, self.host, self.rows, self.key, self.x = page, page.host, [], "", None
        self.lib, self.amended = None, []                 # Documents, and the amendments to check marks against (4.322.0)
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["s"])
        self.split = QSplitter(Qt.Horizontal); self.split.setChildrenCollapsible(False); v.addWidget(self.split, 1)
        left = QWidget(); lv = QVBoxLayout(left); lv.setContentsMargins(0, 0, 0, 0); lv.setSpacing(D.SPACE["s"])
        top = QHBoxLayout(); lv.addLayout(top)
        self.count = D.label("", "label", wrap=False); top.addWidget(self.count); top.addStretch(1)
        self.filter = QComboBox(); self.filter.addItems(SHOW); self.filter.setAccessibleName("Which answers to show")
        self.filter.currentIndexChanged.connect(lambda _i: self.fill()); top.addWidget(self.filter)
        self.table = QTableWidget(0, len(COLS)); self.table.setHorizontalHeaderLabels(COLS); self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows); self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers); self.table.setWordWrap(True)
        for k, wd in enumerate((78, 44, 215, 180)):                 # fits beside the answer on a 1440 screen; What It Does takes the rest
            self.table.setColumnWidth(k, wd)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.itemSelectionChanged.connect(self._picked); lv.addWidget(self.table, 1)
        self.none = D.label("", "muted"); lv.addWidget(self.none); lv.addStretch(0)
        self.split.addWidget(left)
        self.scroll = QScrollArea(); self.scroll.setWidgetResizable(True); self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); self.scroll.setMinimumWidth(380)
        body = QWidget(); c = QVBoxLayout(body); c.setContentsMargins(D.SPACE["m"], 0, D.SPACE["s"], 0); c.setSpacing(D.SPACE["s"])
        self.whose = D.label("", "label"); c.addWidget(self.whose)
        self.question = self._words(c, None); c.addWidget(D.label("The customer's answer", "label"))
        self.answer = self._words(c, None)
        self.source = self._words(c, "muted"); self.was = self._words(c, "muted")
        self.may_line = D.label("The proposal manager reviews this one.", "muted"); c.addWidget(self.may_line)
        self.ask_box = QWidget(); av = QVBoxLayout(self.ask_box); av.setContentsMargins(0, D.SPACE["s"], 0, 0); av.setSpacing(D.SPACE["s"]); c.addWidget(self.ask_box)
        self.ask_btns = []
        self.marks = self.mark_box = MK.MarkBox(self); c.addWidget(self.mark_box)          # 4.322.0 (QA-3)
        self.mark_says, self.mark_near, self.mark_btns, self.unclear_btn = self.marks.says, self.marks.near, self.marks.btns, self.marks.back
        self.pick_box = QWidget(); pv = QVBoxLayout(self.pick_box); pv.setContentsMargins(0, D.SPACE["s"], 0, 0); pv.setSpacing(D.SPACE["xs"]); c.addWidget(self.pick_box)
        pv.addWidget(D.label("What It Does", "label"))
        self.radios, self.grp, self.more = {}, QButtonGroup(self), {}
        for k, name, tip in QA.PICKS:
            b = QRadioButton(name); b.setAccessibleDescription(tip); self.grp.addButton(b); self.radios[k] = b; pv.addWidget(b)
            t = D.label(tip, "muted"); t.setContentsMargins(24, 0, 0, 0); pv.addWidget(t)
            f = self._fields(k)
            if f is not None:
                self.more[k] = f; pv.addWidget(f)
            b.toggled.connect(lambda _on: self._ready())
        row = QHBoxLayout(); row.addStretch(1)
        self.save_btn = D.button("Save and Next", "primary", self.save, "Keep this pick and go to the next answer to review"); row.addWidget(self.save_btn)
        pv.addLayout(row)
        c.addStretch(1)
        self.body = body; self.scroll.setWidget(body); self.split.addWidget(self.scroll)
        self.split.setStretchFactor(0, 3); self.split.setStretchFactor(1, 2)

    @staticmethod
    def _words(lay, role):
        """The customer's words: as written, and can be copied."""
        w = keep(D.label("", role)); w.setTextFormat(Qt.PlainText); w.setTextInteractionFlags(Qt.TextSelectableByMouse); lay.addWidget(w)
        return w

    def _fields(self, k):
        if k == QA.NOTHING:
            return None
        w = QWidget(); f = QFormLayout(w); f.setContentsMargins(24, 0, 0, D.SPACE["s"])
        if k == QA.EXPLAINS:
            self.req = self._req_box(); f.addRow("Requirement", self.req)
        elif k == QA.CHANGES:
            self.req_new = self._req_box(); f.addRow("Requirement", self.req_new)
            self.direction = QPlainTextEdit(); self.direction.setFixedHeight(92); self.direction.setTabChangesFocus(True); self.direction.setAccessibleName("The new direction")
            self.direction.textChanged.connect(self._ready); f.addRow("New direction", self.direction)
        else:
            self.fact = QLineEdit(); self.fact.setPlaceholderText("Ground stations in operation"); self.fact.textChanged.connect(lambda _t: self._ready())
            self.value = QLineEdit(); self.value.setPlaceholderText("4"); self.value.textChanged.connect(lambda _t: self._ready())
            f.addRow("What it is", self.fact); f.addRow("Write it as", self.value)
        return w

    def _req_box(self):
        b = QComboBox(); keep(b); b.setEditable(True); b.setInsertPolicy(QComboBox.NoInsert)
        b.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon); b.setMinimumContentsLength(28)
        b.lineEdit().setPlaceholderText("Find it by its number or its words"); b.setAccessibleName("The requirement")
        cm = b.completer(); cm.setFilterMode(Qt.MatchContains); cm.setCompletionMode(QCompleter.PopupCompletion); cm.setCaseSensitivity(Qt.CaseInsensitive)
        b.currentIndexChanged.connect(lambda _i: (b.lineEdit().setCursorPosition(0), self._ready())); b.editTextChanged.connect(lambda _t: self._ready())
        return b

    # ------------------------------------------------------------ the list
    def refresh(self):
        self.lib = _lib(self.host) if self.host.ws is not None else None
        self._requirements()
        self.fill()

    def _requirements(self):
        M = self.host.review.M if getattr(self.host, "review", None) is not None else None
        got = []
        if M is not None:
            import matrixdesign as MD
            import setupdoc as SD
            import goesto as GT
            import pagemarks as PM
            inh = SD.inherited_sections(M)
            rules, forms = PM.load(self.host.ws), SD.setup_of(M).get("comp_marks") or {}
            for it in M.items:                       # 4.374.0 (D101): a formatting rule and how to submit too, not only what is kept
                if it.get("decision") == "Keep" or {"format", "submit"} & set(rules.get(it["id"]) or ()) or forms.get(it["id"]) == GT.FORMATTING:
                    got.append((f"{MD._sref(M, it, inh)}: {' '.join(MD._stext(it).split())[:160]}", it["id"]))
        for b in (self.req, self.req_new):
            b.blockSignals(True); b.clear()
            for text, sid in got:
                b.addItem(text, sid)
            b.setCurrentIndex(-1); b.blockSignals(False)

    def fill(self, stay=""):
        rec = self.page.rec()
        every = QA.items(rec) if rec is not None else []
        left = [x for x in every if x["to_review"]]
        k = self.filter.currentIndex()
        self.amended = MK.due(self.host, rec, self.lib)
        marks = {e["from"]["id"] for e in QC.marks(rec)} if rec is not None else set()
        self.rows = [x for x in every if (x["to_review"], True, x["mine"], not x["mine"], x["key"] in marks)[k]]
        self.count.setText(f"{len(left)} to review" if left else "Nothing to review")
        want = stay or self.key
        self.table.blockSignals(True); self.table.setRowCount(len(self.rows))
        for r, x in enumerate(self.rows):
            does = "Is it one of ours?" if x["ask"] else "To review" if x["to_review"] else (QA.NAME.get(x["pick"], "") + (f": {x['where']}" if x["where"] else "")
                                                                                               + (", not in an amendment yet" if x["key"] in marks else ""))
            for c, val in enumerate(("Ours" if x["mine"] else "Another's", str(x["n"] if x["mine"] else x["no"]), x["question"], does)):
                self.table.setItem(r, c, QTableWidgetItem(val))
        self.table.resizeRowsToContents(); self.table.blockSignals(False)
        self.table.setVisible(bool(self.rows)); self.none.setVisible(not self.rows)
        self.none.setText("No requirement is waiting for an amendment." if every and k == 4 else "Every answer is reviewed. Show All lists them." if every and k == 0 else "None of these." if every else
                          "No answers yet. Add the customer's Q&A file to Documents as a Customer Doc and it is offered here. If it "
                          "isn't, right-click it on Documents, choose Details... and set its Kind to Q&A.")
        self.scroll.setVisible(bool(self.rows))
        if self.rows:
            self.select(want if any(x["key"] == want for x in self.rows) else self.rows[0]["key"])
        else:
            self.key, self.x = "", None

    def _picked(self):
        r = self.table.currentRow()
        if 0 <= r < len(self.rows):
            self._show(self.rows[r])

    def select(self, key):
        r = next((i for i, x in enumerate(self.rows) if x["key"] == key), -1)
        if r < 0:
            return False
        self.table.blockSignals(True); self.table.selectRow(r); self.table.blockSignals(False)
        self._show(self.rows[r])
        return True

    # ------------------------------------------------------------ one answer
    def may(self, x):
        """Call d: the proposal manager reviews; a question's owner can review that one."""
        import roleaccess as RA
        from . import sharedfacts as SF
        return self.host.profile()[0] in (RA.PM, RA.ADMIN) or bool(x["owner"]) and x["owner"].casefold() == (SF.who() or "").casefold()

    def _show(self, x):
        self.key, self.x = x["key"], x
        self.whose.setText(f"Your question {x['n']}" if x["mine"] else "Another company's question" + (f" {x['no']}" if x["no"] else ""))
        self.question.setText(x["question"]); self.answer.setText(x["answer"])
        self.source.setText(", ".join(b for b in (QA.source_words(x), x["ref"]) if b))
        old = x["was"][-1] if x["was"] else None
        self.was.setVisible(bool(old)); self.was.setText(f"Before, in {old['doc'] or 'Customer Q&A'}: {old['answer']}" if old else "")
        may = self.may(x)
        self.may_line.setVisible(not may)
        self._ask(x, may)
        self.pick_box.setVisible(not x["ask"])
        self.marks.show_mark(QC.of_answer(self.page.rec(), x["key"]), self.amended, self.lib, may)
        self.grp.setExclusive(False)
        for k, b in self.radios.items():
            b.setChecked(k == x["pick"] and not x["to_review"]); b.setEnabled(may)
        self.grp.setExclusive(True)
        for b in (self.req, self.req_new):
            b.setCurrentIndex(b.findData(x["place"] or x["sid"] or "\0"))
            if b.currentIndex() < 0:
                b.setEditText("")
            b.lineEdit().setCursorPosition(0)                 # its start shows, not its end
        mark = QC.of_answer(self.page.rec(), x["key"])
        self.direction.setPlainText(mark["text"] if mark and not x["to_review"] else x["answer"])   # theirs to start from; a person makes it ours
        lab, _c, val = x["where"].partition(": ") if x["pick"] == QA.FACT else ("", "", "")
        self.fact.setText(lab); self.value.setText(val)
        self._ready()

    def _ask(self, x, may):
        lay = self.ask_box.layout()
        while lay.count():
            w = lay.takeAt(0).widget()
            if w is not None:
                w.hide(); w.setParent(None); w.deleteLater()
        self.ask_btns = []
        self.ask_box.setVisible(bool(x["ask"]))
        if not x["ask"]:
            return
        lay.addWidget(D.label("Is this one of ours?", "label"))
        rec = self.page.rec()
        for i in x["ask"]:
            q = Q.get(rec, i)
            if q is None:
                continue
            w = keep(D.label(f"{q['n']}. {q.get('question') or q.get('quote')}")); w.setTextFormat(Qt.PlainText); lay.addWidget(w)
            b = D.button(f"Yes, It Is Our Question {q['n']}", None, lambda _=False, k=i: self.settle(k)); lay.addWidget(b, 0, Qt.AlignLeft); self.ask_btns.append(b)
        b = D.button("No, It Is Another Company's", None, lambda _=False: self.settle("")); lay.addWidget(b, 0, Qt.AlignLeft); self.ask_btns.append(b)
        for b in self.ask_btns:
            b.setEnabled(may)

    def settle(self, qid):
        from . import sharedfacts as SF
        key = QA.settle(self.page.rec(), self.key, qid, who=SF.who() or None)
        self.page.fill(); self.fill(stay=key)

    def pick(self):
        return next((k for k, b in self.radios.items() if b.isChecked()), "")

    @staticmethod
    def _requirement(b):
        i = b.currentIndex()
        return b.itemData(i) if i >= 0 and b.currentText() == b.itemText(i) else ""

    def _values(self):
        k = self.pick()
        at = lambda b: {"place": self._requirement(b), "label": b.currentText().partition(": ")[0]}
        return at(self.req) if k == QA.EXPLAINS else dict(at(self.req_new), value=self.direction.toPlainText()) if k == QA.CHANGES else \
            {"label": self.fact.text(), "value": self.value.text()} if k == QA.FACT else {}

    def _ready(self):
        k = self.pick()
        for n, w in self.more.items():
            w.setVisible(n == k)
        self.save_btn.setEnabled(bool(k and self.x and self.may(self.x) and QA.ready(k, **self._values())))

    def save(self):
        from . import sharedfacts as SF
        r = self.table.currentRow()
        if not QA.review(self.page.rec(), self.key, self.pick(), who=SF.who() or None, **self._values()):
            return False
        diag.activity("qa_answer_reviewed")
        nxt = next((x["key"] for x in self.rows[r + 1:] + self.rows[:max(r, 0)] if x["to_review"]), "")
        self.fill(stay=nxt or self.key)
        self.page.counted()
        return True

    def at_work(self):
        """Opened with nothing to review and an amendment to check: the marked requirements are what shows (4.322.0)."""
        if self.filter.currentIndex() == 0 and self.amended and not any(x["to_review"] for x in self.rows):
            self.filter.setCurrentIndex(len(SHOW) - 1)

    def show_only(self, part):
        """4.378.0 (D103, 5): "review" the answers nobody reviewed, "check" the requirements to check against an amendment."""
        self.filter.setCurrentIndex(0 if part == "review" else len(SHOW) - 1)

    def after_mark(self):
        """A mark was cleared: the next one to check, in the order they are listed."""
        self.fill()
        left = [e["from"]["id"] for a in self.amended for e in a["marks"]]
        nxt = next((x["key"] for x in self.rows if x["key"] in left), "")
        if nxt:
            self.select(nxt)
        self.page.counted()
