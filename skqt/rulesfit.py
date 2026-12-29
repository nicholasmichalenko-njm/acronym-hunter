"""How the Rules page fits its window (4.371.0, D92): every column that can be ticked stays in sight. With room, the
sections, the list and the side panel stand side by side. In a narrow window the panel goes under the list, and a list
still too narrow leaves out Applies, then From; the panel says both for the rule picked. Layout only."""
from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import QHeaderView, QSplitter

from .rulecells import COL_APPLIES, COL_FROM, COL_MUST, COL_SLIDES, COL_VALUE

WIDTHS = {COL_VALUE: 118, COL_SLIDES: 54, COL_FROM: 92, COL_APPLIES: 98, COL_MUST: 78}
RULE_LEAST = 160                                 # a rule's sentence still reads in it
SIDE_BY_SIDE = 960                               # the page's width that holds the sections, the list and the panel in a row


class Fit(QObject):
    def __init__(self, view, outer, mid, panel):
        super().__init__(view)
        self.view, self.table = view, view.t
        self.inner = QSplitter(Qt.Horizontal)
        self.inner.addWidget(mid); self.inner.addWidget(panel); self.inner.setStretchFactor(0, 1)
        mid.setMinimumWidth(300); panel.setMinimumWidth(250); panel.setMinimumHeight(150)
        self.inner.setChildrenCollapsible(False)
        self.inner.setSizes([682, 290])
        outer.addWidget(self.inner); outer.setStretchFactor(1, 1); outer.setSizes([240, 972])
        h = self.table.horizontalHeader()
        for c, w in WIDTHS.items():
            h.setSectionResizeMode(c, QHeaderView.Interactive); self.table.setColumnWidth(c, w)
        view.installEventFilter(self); self.table.viewport().installEventFilter(self)

    def eventFilter(self, o, e):
        if e.type() == QEvent.Resize:
            self.turn() if o is self.view else self.columns()
        return False

    def turn(self):
        want = Qt.Horizontal if self.view.width() >= SIDE_BY_SIDE else Qt.Vertical
        if self.inner.orientation() != want:
            self.inner.setOrientation(want)
            self.inner.setSizes([682, 290] if want == Qt.Horizontal else [600, 400])

    def columns(self):
        """From and Applies as the width allows."""
        room = self.table.viewport().width() - RULE_LEAST - sum(self.table.columnWidth(c) for c in (COL_VALUE, COL_SLIDES, COL_MUST))
        for c in (COL_FROM, COL_APPLIES):
            w = self.table.columnWidth(c) or WIDTHS[c]
            show = room >= w
            room = room - w if show else -1                 # Applies is the first left out
            if self.table.isColumnHidden(c) == show:
                self.table.setColumnHidden(c, not show)
