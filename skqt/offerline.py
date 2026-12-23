"""One line that offers something the effort already has, with one button that takes it (4.312.0; UF-1 of
claude/stationkeeper-user-flows.md). Hidden while there is nothing to offer; nothing is done until the button is
pressed. Plain Qt; no AI."""
from PySide6.QtWidgets import QFrame, QHBoxLayout

from . import design as D


class Offer(QFrame):
    def __init__(self, button, on_take, tip="", no=None):
        """no: (words, function, tooltip) of a plain button that turns the offer down."""
        super().__init__()
        self.setProperty("role", "notice")
        h = QHBoxLayout(self); h.setContentsMargins(D.SPACE["m"], D.SPACE["s"], D.SPACE["m"], D.SPACE["s"])
        self.say = D.label("", None); self.say.setWordWrap(True)
        h.addWidget(self.say, 1)
        self.button = D.button(button, None, on_take, tip)
        h.addWidget(self.button)
        self.no = D.button(no[0], "ghost", *no[1:]) if no else None
        if no:
            h.addWidget(self.no)
        self.setVisible(False)

    def show_text(self, text):
        self.say.setText(text or "")
        self.setVisible(bool(text))
        return bool(text)
