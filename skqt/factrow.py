"""One fact of the customer profile (4.327.0, OS-2): its name, its value, under it where it came from, and a tag that
names what in the app uses it. Click the value to change it in place: Enter or a click elsewhere keeps it, Esc leaves it.
A fact not filled in says Type It and where it usually is.

FactRow(on_change, big=False): put(row), row as custinfo.profile gives it; edit(); type_in(text) (what a person's typing
and Enter do). on_change(label, text) writes it; text is None when nothing was changed."""
import re

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QGridLayout, QLabel, QLineEdit, QSizePolicy, QWidget

from . import design as D
from .titlecase import keep

NAME_WIDE = 200                 # the names' column, so the values of a card start on one line
NARROW = 560
A_PLACE = re.compile(r"\b(?:block|Section|DD) ")          # a hint that names a place in the documents


class Click(QLabel):
    """Words that do something when clicked, or with Enter or Space when the Tab key is on them."""
    def __init__(self, on_click, tone="text", css=""):
        super().__init__()
        self.on_click = on_click
        self.setTextFormat(Qt.PlainText); self.setWordWrap(True); self.setCursor(Qt.PointingHandCursor); self.setFocusPolicy(Qt.StrongFocus)
        self.setObjectName("click"); keep(self)
        self.look(tone, css)

    def look(self, tone, css=""):
        D.themed(self, lambda t: f"QLabel#click{{color:{t[tone]};{css}border-bottom:1px solid transparent}}"
                                 f"QLabel#click:hover{{color:{t['accent']}}}QLabel#click:focus{{border-bottom:1px solid {t['accent']}}}")

    def mouseReleaseEvent(self, e):
        super().mouseReleaseEvent(e)
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.on_click()

    def keyPressEvent(self, e: QKeyEvent):
        if e.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.on_click()
        else:
            super().keyPressEvent(e)


class _Edit(QLineEdit):
    def __init__(self, on_leave):
        super().__init__()
        self.on_leave = on_leave

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.on_leave()
        else:
            super().keyPressEvent(e)

    def focusOutEvent(self, e):
        """Going to another window (the solicitation, to look it up) is not being done: the box stays as it is."""
        away = e.reason() == Qt.ActiveWindowFocusReason
        was = self.blockSignals(True) if away else False
        super().focusOutEvent(e)
        if away:
            self.blockSignals(was)


class FactRow(QWidget):
    def __init__(self, on_change, big=False):
        super().__init__()
        self.on_change, self.big, self.row = on_change, big, {"label": "", "value": ""}
        self._open = False
        g = self.grid = QGridLayout(self); g.setContentsMargins(0, D.SPACE["xs"], 0, D.SPACE["xs"]); g.setHorizontalSpacing(D.SPACE["m"]); g.setVerticalSpacing(1)
        self.name = D.label("", "muted"); self.name.setFixedWidth(NAME_WIDE); self.name.setVisible(not big)
        self.value = Click(self.edit)
        self.src = keep(D.label("", "muted")); self.src.setTextFormat(Qt.PlainText)
        self.tag = keep(D.Pill("", "accent"))
        self.box = _Edit(self._esc); self.box.setVisible(False); self.box.editingFinished.connect(self._done)
        for w in (self.value, self.src):
            w.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        g.addWidget(self.name, 0, 0, 2, 1, Qt.AlignTop); g.addWidget(self.value, 0, 1); g.addWidget(self.box, 0, 1)
        g.addWidget(self.src, 1, 1, 1, 2); g.addWidget(self.tag, 0, 2, Qt.AlignTop | Qt.AlignRight)
        g.setColumnStretch(1, 1)
        self._narrow = False

    def resizeEvent(self, e):
        super().resizeEvent(e)
        narrow = self.width() < NARROW
        if narrow != self._narrow:                 # the tag goes under the value, so a long value keeps its width
            self._narrow = narrow
            self.grid.removeWidget(self.tag)
            self.grid.addWidget(self.tag, *((2, 1, 1, 2, Qt.AlignLeft) if narrow else (0, 2, 1, 1, Qt.AlignTop | Qt.AlignRight)))

    def put(self, row):
        self.row = row
        lab, val = row["label"], row["value"]
        self.name.setText(lab)
        lead = "Bought by " if self.big and lab == "Buying office" else ""
        self.value.setText(lead + val if val else "Type it")
        if self.big:
            first = lab == "Customer"
            self.value.look("text" if first else "muted", "font-size:20pt;font-weight:700;" if first else "")
        else:
            self.value.look("text" if val else "accent", "font-weight:600;")
        self.value.setToolTip((f"{lab}. " if self.big else "") + "Click to change it" + (". The same value as on Effort Settings" if row.get("shared") else ""))
        self.value.setAccessibleName(f"{lab}: {val or 'not filled in'}. Change it")
        said = row["from"] if val else (("Usually: " if A_PLACE.search(row["hint"]) else "") + row["hint"])
        self.src.setText(said); self.src.setVisible(bool(said))
        uses = row.get("uses", "")
        self.tag.setText(uses); self.tag.setVisible(bool(uses)); self.tag.setToolTip("What in the app uses it")
        self.setObjectName("fact"); self.box.setAccessibleName(lab)

    # ---- typing over it
    def editing(self):
        return self._open

    def edit(self):
        if self._open:
            return
        self._open = True
        self.box.setText(self.row["value"]); self.value.setVisible(False); self.box.setVisible(True)
        self.box.setFocus(); self.box.selectAll()

    def _esc(self):
        self.leave()
        self.on_change(self.row["label"], None)

    def leave(self):
        self._open = False
        self.box.setVisible(False); self.value.setVisible(True)

    def _done(self):
        if not self._open:                      # Esc, or the box losing the focus because it was just closed
            return
        text = self.box.text()
        self.leave()
        self.on_change(self.row["label"], text if " ".join(text.split()) != self.row["value"] else None)

    def type_in(self, text):
        self.edit(); self.box.setText(text); self._done()
