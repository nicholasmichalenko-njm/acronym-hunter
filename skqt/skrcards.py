"""Stationkeeper Review's margin (GR1): the marks of the version shown as numbered cards (who, when, the note, and the
words of a text mark), like comments in a margin; then, on v2 and later, the version before it's marks, each to tick
Fixed or Not fixed, and a switch that shows them faint over the picture. A card's fields are read only when the mark
is someone else's or the version is read only. The window owns the review; the cards report what was typed or ticked."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QCheckBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea, QVBoxLayout,
                               QWidget)

from . import skrstyle as S
from .skrcanvas import person_color

KIND_WORD = {"box": "Box", "circle": "Circle", "arrow": "Arrow", "highlight": "Highlight", "text": "Text"}


def _head(mark):
    col = person_color(mark["by"]).name()
    lab = QLabel(f'<span style="background:{col}; color:#FFFFFF; font-weight:600">&nbsp;{mark["no"]}&nbsp;</span>'
                 f'&nbsp; <b>{_esc(mark["by"])}</b> &nbsp;<span style="color:{S.color("muted")}">{_esc(mark["at"])} &middot; '
                 f'{KIND_WORD.get(mark["kind"], mark["kind"])}</span>')
    lab.setTextFormat(Qt.RichText)
    return lab


def _esc(t):
    return (t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class MarkCard(QFrame):
    def __init__(self, mark, editable, panel):
        super().__init__()
        self.setProperty("card", True)
        self.mid = mark["id"]
        v = QVBoxLayout(self); v.setContentsMargins(10, 8, 10, 8); v.setSpacing(4)
        v.addWidget(_head(mark))
        self.words = None
        if mark["kind"] == "text":
            self.words = QLineEdit(mark.get("text") or "")
            self.words.setPlaceholderText("Words on the picture")
            self.words.setReadOnly(not editable)
            self.words.editingFinished.connect(lambda: panel.words_changed.emit(self.mid, self.words.text()))
            v.addWidget(self.words)
        self.note = QLineEdit(mark.get("note") or "")
        self.note.setPlaceholderText("Note: what to change" if editable else "")
        self.note.setReadOnly(not editable)
        self.note.editingFinished.connect(lambda: panel.note_changed.emit(self.mid, self.note.text()))
        v.addWidget(self.note)
        self.setProperty("current", False)

    def mousePressEvent(self, e):
        self.parent_panel.picked.emit(self.mid)
        super().mousePressEvent(e)


class EarlierCard(QFrame):
    def __init__(self, mark, tick, editable, panel):
        super().__init__()
        self.setProperty("card", True)
        self.mid = mark["id"]
        v = QVBoxLayout(self); v.setContentsMargins(10, 8, 10, 8); v.setSpacing(4)
        v.addWidget(_head(mark))
        said = mark.get("note") or ""
        if mark["kind"] == "text" and mark.get("text"):
            said = f'"{mark["text"]}"' + (f"  {said}" if said else "")
        if said:
            lab = QLabel(_esc(said)); lab.setWordWrap(True); v.addWidget(lab)
        row = QHBoxLayout(); row.setSpacing(6)
        self.fixed = QPushButton("Fixed"); self.not_fixed = QPushButton("Not fixed")
        state = (tick or {}).get("state")
        for b, word in ((self.fixed, "Fixed"), (self.not_fixed, "Not fixed")):
            b.setCheckable(True); b.setChecked(state == word); b.setEnabled(editable)
            b.setProperty("kind", "primary" if state == word else None)
            b.clicked.connect(lambda _c=False, w=word: panel.ticked.emit(self.mid, None if state == w else w))
            row.addWidget(b)
        if tick:
            who = QLabel(f'<span style="color:{S.color("muted")}">{_esc(tick["by"])}</span>')
            who.setToolTip(f'{tick["state"]}: {tick["by"]}, {tick["at"]}')
            row.addWidget(who)
        row.addStretch(1)
        v.addLayout(row)


class CardsPanel(QScrollArea):
    picked = Signal(object)
    note_changed = Signal(str, str)
    words_changed = Signal(str, str)
    ticked = Signal(str, object)
    show_earlier_changed = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setMinimumWidth(300)
        body = QWidget(); body.setObjectName("page")
        self.v = QVBoxLayout(body); self.v.setContentsMargins(8, 8, 8, 8); self.v.setSpacing(8)
        self.title = QLabel("Marks"); self.title.setProperty("role", "title")
        self.v.addWidget(self.title)
        self.empty = QLabel("No marks yet. Pick a tool above the picture and drag on it.")
        self.empty.setWordWrap(True)
        self.v.addWidget(self.empty)
        self.mark_box = QVBoxLayout(); self.mark_box.setSpacing(8)
        self.v.addLayout(self.mark_box)
        self.earlier_title = QLabel(""); self.earlier_title.setProperty("role", "title")
        self.v.addWidget(self.earlier_title)
        self.show_earlier = QCheckBox("Show them faint on the picture")
        self.show_earlier.toggled.connect(self.show_earlier_changed.emit)
        self.v.addWidget(self.show_earlier)
        self.earlier_box = QVBoxLayout(); self.earlier_box.setSpacing(8)
        self.v.addLayout(self.earlier_box)
        self.v.addStretch(1)
        self.setWidget(body)
        self.mark_cards, self.earlier_cards = [], []

    @staticmethod
    def _clear(box):
        while box.count():
            w = box.takeAt(0).widget()
            if w:
                w.hide(); w.setParent(None); w.deleteLater()

    def show_marks(self, marks, me, writable, earlier=(), ticks=None, earlier_n=0, current=None):
        self._clear(self.mark_box); self._clear(self.earlier_box)
        self.mark_cards, self.earlier_cards = [], []
        self.empty.setVisible(not marks)
        if not writable:
            self.empty.setText("No marks on this version.")
        else:
            self.empty.setText("No marks yet. Pick a tool above the picture and drag on it.")
        for m in marks:
            c = MarkCard(m, writable and m["by"] == me, self)
            c.parent_panel = self
            self.mark_box.addWidget(c)
            self.mark_cards.append(c)
        self.set_current(current)
        self.earlier_title.setVisible(bool(earlier))
        self.show_earlier.setVisible(bool(earlier))
        self.earlier_title.setText(f"v{earlier_n}'s marks to check" if earlier else "")
        for m in earlier:
            c = EarlierCard(m, (ticks or {}).get(m["id"]), writable, self)
            self.earlier_box.addWidget(c)
            self.earlier_cards.append(c)

    def set_current(self, mid):
        for c in self.mark_cards:
            on = c.mid == mid
            c.setProperty("current", on)
            c.setObjectName("markcurrent" if on else "markcard")
            c.setStyleSheet(f"QFrame#markcurrent {{ border: 2px solid {S.color('accent')}; border-radius: 10px; }}" if on else "")
            if on:
                self.ensureWidgetVisible(c)
