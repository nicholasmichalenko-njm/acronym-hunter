"""A Global set's Formatting (4.334.0, TS-3 of claude/stationkeeper-template-sets-direction.md): each setting a dropdown
of what the other sets hold, or a new value, with where it comes from. Every Setting opens the full editor on this set;
Page Layout is beside it (skqt/stdbar.py). Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QScrollArea, QVBoxLayout, QWidget

import diag
from . import design as D, setvaluesview as SVV


class SetFormatPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        outer = QVBoxLayout(self); outer.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"])
        sc = QScrollArea(); sc.setWidgetResizable(True); sc.setFrameShape(QFrame.NoFrame)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); outer.addWidget(sc, 1); self.scroll = sc
        inner = QWidget(); sc.setWidget(inner)
        v = QVBoxLayout(inner); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["m"])
        self.table = SVV.ValueTable(host, after=self.refresh)
        self.rows = self.table.rows
        v.addWidget(self.table); v.addStretch(1)

    def std_actions(self):
        return {"tabs": ("Settings",)}

    def refresh(self):
        try:
            self.table.fill()
        except Exception:  # noqa: BLE001
            diag.swallowed()
