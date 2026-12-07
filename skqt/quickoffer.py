"""Work kept from Quick tools, offered once (4.158.0, QT2 of claude/stationkeeper-acronyms-direction.md; his card of
2026-12-07, "Retire it, after programs get Acronyms"). Quick tools and its Recent work are gone. At start, each piece of
work it kept under a file's name (quickhomes) that was never offered is listed once, with Save to an effort... (the same
move as before, skqt/quickview.ask_move); Done closes it. Each piece listed is marked offered on its registry entry
(quick_offer), so the list never shows by itself again. Nothing moves or is removed by itself: a piece left where it is
stays on this PC, opens from Ctrl+K, and while it is open its line still offers Move to an effort.... Rules only; nothing
leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QListWidget, QListWidgetItem, QVBoxLayout

import diag
from . import design as D

KEY = "quick_offer"
SAVE = "Save to an effort..."


def due(registry):
    import quickhomes as QH
    return [n for n in QH.names(registry) if not (registry.get(n) or {}).get(KEY)]


class OfferDialog(QDialog):
    def __init__(self, host, names):
        super().__init__(host)
        import quickhomes as QH
        self.host = host
        self.setWindowTitle("Work kept from Quick tools"); self.setMinimumWidth(560)
        v = QVBoxLayout(self)
        v.addWidget(D.label("Quick tools is gone: every job now starts in an effort or a program. This work was kept under "
                            "its file's name. Save it to an effort, or leave it: it stays on this PC and opens from Ctrl+K.",
                            "muted"))
        self.list = QListWidget(); v.addWidget(self.list)
        for n in names:
            it = QListWidgetItem(QH.row_text(host.efforts, n)); it.setData(Qt.UserRole, n); self.list.addItem(it)
        self.list.setCurrentRow(0)
        bb = QDialogButtonBox()
        self.save_btn = bb.addButton(SAVE, QDialogButtonBox.ActionRole)
        self.save_btn.clicked.connect(lambda: self.save())
        bb.addButton("Done", QDialogButtonBox.AcceptRole)
        bb.accepted.connect(self.accept)
        v.addWidget(bb)

    def save(self, answer=None):
        from . import quickview as QV
        it = self.list.currentItem()
        if it is None:
            return None
        got = QV.ask_move(self.host, it.data(Qt.UserRole), answer)
        if got:
            self.list.takeItem(self.list.row(it))
            if not self.list.count():
                self.accept()
        return got


def offer_at_start(host, answer=None):
    """Once for each piece of quick work never offered. answer (tests): {name: (effort name, folder) or {"into": effort}}
    to save those, the rest left. Returns the names offered ([] when nothing was due)."""
    h = host
    try:
        names = due(h.efforts)
    except Exception:  # noqa: BLE001  a registry that cannot be read is not offered; the start goes on
        diag.swallowed()
        return []
    if not names:
        return []
    for n in names:                                   # offered now, whatever is answered: once only
        h.efforts.put(n, **{KEY: "offered"})
    if answer is None:
        OfferDialog(h, names).exec()
    else:
        from . import quickview as QV
        for n, a in answer.items():
            QV.ask_move(h, n, a)
    diag.activity("quick_work_offered", n=len(names))
    return names
