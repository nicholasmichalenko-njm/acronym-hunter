"""The customer on Where Things Stand (4.326.0, OS-1; claude/stationkeeper-overview-direction.md, "Overview's tabs, and
the customer as a profile"): name, solicitation, contract type, who questions go to and where the proposal goes, always
open, with the way to the profile. What it says: custinfo.card."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QSizePolicy, QWidget

from . import design as D
from .titlecase import keep


class CustomerCard(D.Card):
    def __init__(self, host):
        self.host = host
        self.open_btn = D.button("Open the profile", None, lambda: host.go("custinfo"), "Everything known about the customer and the buy, to read and to change")
        super().__init__("Customer", actions=[self.open_btn])
        self.name = keep(D.label("")); self.name.setTextFormat(Qt.PlainText); D.themed(self.name, lambda t: "font-weight:600"); self.add(self.name)
        self.box = QWidget(); self.grid = QGridLayout(self.box); self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setHorizontalSpacing(D.SPACE["l"]); self.grid.setVerticalSpacing(D.SPACE["xs"]); self.grid.setColumnStretch(1, 1)
        self.add(self.box)
        self.none = self.add(D.label("Type what you know in the profile, or mark it in the customer's documents in Shred.", "muted"))

    def fill(self, card):
        """card: custinfo.card(). The words are data: shown as written, and selectable to copy an e-mail."""
        self.name.setText(card["name"] or "Customer not set yet")
        while self.grid.count():
            x = self.grid.takeAt(0).widget()
            x.hide(); x.deleteLater()
        for i, (label, value) in enumerate(card["rows"]):
            b = keep(D.label(value)); b.setTextFormat(Qt.PlainText); b.setTextInteractionFlags(Qt.TextSelectableByMouse)
            b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred); b.setToolTip(value)     # a long e-mail never widens the page
            self.grid.addWidget(D.label(label, "muted", wrap=False), i, 0, Qt.AlignTop); self.grid.addWidget(b, i, 1)
        self.box.setVisible(bool(card["rows"]))
        self.none.setVisible(not card["name"] and not card["rows"])
        self.open_btn.setVisible(self.host.blocked("custinfo") is None)      # another role's page: the card alone
