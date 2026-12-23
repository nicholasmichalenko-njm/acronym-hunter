"""4.310.0 (the page audit, fix 5): Decide's color key behind a Key button, so the page starts higher. The key took two
lines over the list on every visit; it is read a few times and then known. The button opens it beside the page, one
meaning on a line, and it closes on a click anywhere else. Its three tick boxes are in Filter (acrfilter)."""
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QFrame, QVBoxLayout

import diag
from . import design as D

TIP = "What each Box color and each Badge means"


def install(page, bar):
    """The Key button on Decide's bar; the page's own key (op.legend_w) moves into what it opens."""
    op = page.onpage
    panel = QFrame(page, Qt.Popup)
    panel.setProperty("card", "true")
    v = QVBoxLayout(panel); v.setContentsMargins(D.SPACE["m"], D.SPACE["m"], D.SPACE["m"], D.SPACE["m"]); v.setSpacing(D.SPACE["s"])
    row = op.legend_row
    while row.count():
        w = row.takeAt(0).widget()
        if w is not None:
            v.addWidget(w)
    op.legend_w.setVisible(False)
    op.legend_w, op.legend_row = panel, v
    page.key_panel = panel
    page.b_key = bar.add("Key", lambda: show(page), TIP)
    return page.b_key


def show(page):
    p, b = page.key_panel, page.b_key
    p.adjustSize()
    at, room = b.mapToGlobal(QPoint(0, b.height() + 4)), b.screen().availableGeometry()
    y = at.y() if at.y() + p.height() <= room.bottom() else at.y() - b.height() - 8 - p.height()      # over the button when there is no room under it
    p.move(max(room.left(), min(at.x(), room.right() - p.width())), max(room.top(), min(y, room.bottom() - p.height())))      # never off the screen
    p.show()
    diag.activity("acronym_key")
    return p
