"""The small bar beside the words selected on Redlining (4.354.0, RL-A, open item 275): Strike, Replace, Insert after,
Comment, or 1 to 4 (said in the hover text: no key on a button, his words 2026-12-15); a place clicked between two words offers Insert here. Replace, Insert and Comment open one box: Enter puts it
in, Esc cancels.

MarkBar(over): offer(rect, kinds, here), type(kind, words, done, note), press("1".."4" or "Esc"), shut().
chosen  Signal(kind, words)"""
from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPlainTextEdit, QVBoxLayout, QWidget

from . import design as D

KINDS = (("Strike", "Strike", "1"), ("Replace", "Replace", "2"), ("Insert", "Insert after", "3"), ("Comment", "Comment", "4"))
TIPS = {"Strike": "Takes the words out: red and struck through", "Replace": "Takes the words out and puts yours in",
        "Insert": "Adds your words after these", "Comment": "A note about the words. It is not in the copy to send"}


class MarkBar(QFrame):
    chosen = Signal(str, str)
    closed = Signal()

    def __init__(self, over):
        super().__init__(over)
        self.setObjectName("noteBox"); self.setAttribute(Qt.WA_StyledBackground, True)
        v = QVBoxLayout(self); v.setContentsMargins(6, 6, 6, 6); v.setSpacing(6)
        self.row = QWidget(); h = QHBoxLayout(self.row); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(4)
        self.b = {}
        for kind, text, k in KINDS:
            b = self.b[kind] = D.button(text, None, lambda kind=kind: self._pick(kind), f"{TIPS[kind]}. Or press {k}")
            b.setFocusPolicy(Qt.NoFocus); b.setAccessibleName(f"{text}, key {k}")
            h.addWidget(b)
        v.addWidget(self.row)
        self.box = QWidget(); w = QVBoxLayout(self.box); w.setContentsMargins(0, 0, 0, 0); w.setSpacing(6)
        self.words = QPlainTextEdit(); self.words.setFixedSize(360, 78); self.words.setTabChangesFocus(True)
        self.words.installEventFilter(self); w.addWidget(self.words)
        h2 = QHBoxLayout(); w.addLayout(h2)
        self.b_ok = D.button("Put It In", None, lambda: self._done()); self.b_no = D.button("Cancel", "ghost", lambda: self.shut())
        h2.addWidget(self.b_ok); h2.addWidget(self.b_no); h2.addStretch(1)
        self.hint = QLabel("Enter or Esc"); self.hint.setProperty("role", "muted"); h2.addWidget(self.hint)
        v.addWidget(self.box)
        self.why = D.label("", "crit"); self.why.setFixedWidth(360); v.addWidget(self.why); self.why.hide()
        self.kinds, self.kind, self._then, self._rect = (), "", None, None
        self.hide()

    def offer(self, rect, kinds, here=False):
        """here: a place, not words: the one choice says Insert here."""
        self.kinds, self.kind, self._then = tuple(kinds), "", None
        for kind, text, k in KINDS:
            self.b[kind].setVisible(kind in kinds)
        self.b["Insert"].setText("Insert here" if here else "Insert after")
        self.row.show(); self.box.hide(); self.why.hide()
        self._place(rect)

    def refuse(self, why):
        """Why nothing was marked, where the bar was."""
        if self._rect is not None:
            self.row.hide(); self.box.hide(); self.why.setText(why); self.why.show()
            self._place(self._rect)

    def type(self, kind, words="", then=None, rect=None):
        """The box for a kind's words. then(words) takes them (an edit); else chosen says them."""
        self.kind, self._then = kind, then
        note = kind == "Comment"
        self.words.setPlaceholderText("Your comment" if note else "Your words"); self.words.setAccessibleName(self.words.placeholderText())
        self.words.setPlainText(words); self.words.selectAll()
        self.b_ok.setText("Save" if then else "Add Comment" if note else "Put It In")
        self.why.hide(); self.row.hide(); self.box.show()
        self._place(rect or self._rect)
        self.words.setFocus()

    def _place(self, rect):
        self._rect = rect
        self.adjustSize()
        p = self.parentWidget()
        x = max(8, min(rect.left(), p.width() - self.width() - 8))
        y = rect.bottom() + 8
        if y + self.height() > p.height() - 4:
            y = max(4, rect.top() - self.height() - 8)
        self.move(x, y); self.show(); self.raise_()

    def _pick(self, kind):
        if kind not in self.kinds:
            return
        if kind == "Strike":
            self.shut(); self.chosen.emit(kind, "")
        else:
            self.type(kind)

    def _done(self):
        t = self.words.toPlainText().strip()
        if self.kind != "Comment":
            t = " ".join(t.split())
        if not t:
            self.why.setText("Type the words first."); self.why.show(); self._place(self._rect)
            return
        then, kind = self._then, self.kind
        self.shut()
        then(t) if then else self.chosen.emit(kind, t)

    def press(self, k):
        """A key pressed on the page while the bar shows."""
        if k == "Esc":
            self.shut()
        elif not self.isHidden() and not self.row.isHidden():
            self._pick(next(kind for kind, _t, n in KINDS if n == k))

    def shut(self):
        if not self.isHidden():
            self.hide(); self.closed.emit()

    def eventFilter(self, o, e):
        if o is self.words and e.type() == QEvent.KeyPress:
            if e.key() == Qt.Key_Escape:
                self.shut()
                return True
            if e.key() in (Qt.Key_Return, Qt.Key_Enter) and not e.modifiers() & Qt.ShiftModifier:
                self._done()
                return True
        return super().eventFilter(o, e)
