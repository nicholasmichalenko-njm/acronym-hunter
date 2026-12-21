"""Fixes to share... in the reader trainer's Keep it? step (TL4, 4.274.0; his pick of 2026-12-21 10:05 MT, "Middle
path"): every misread fix on this PC with a tick box; only the ticked ones go out with Share with everyone (fixshare).
A fix can hold a word from one effort, so nothing is ticked until he ticks it. Rules only; nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QListWidget, QListWidgetItem, QVBoxLayout

import fixshare as FS
from . import design as D


def open_dialog(parent, config_dir, rows, answer=None):
    """The list of fixes, ticked as kept. answer (tests): the misread texts to tick, saved at once. Returns the ticked
    misread texts, or None when cancelled."""
    if answer is not None:
        keep = [r[0] for r in rows if r[0] in set(answer)]
        FS.set_shared(config_dir, keep)
        return keep
    have = FS.shared(config_dir)
    dlg = QDialog(parent); dlg.setWindowTitle("Fixes to share"); dlg.setMinimumWidth(520)
    v = QVBoxLayout(dlg)
    v.addWidget(D.label("Tick the fixes safe for everyone. A fix can hold a program name, a customer term or a part "
                        "number from one effort: leave those unticked and they stay on this PC.", "muted"))
    lst = QListWidget(); v.addWidget(lst, 1)
    for r in rows:
        it = QListWidgetItem(f"{r[0]}  >  {r[1]}" + (f"   ({r[2]})" if len(r) > 2 and r[2] else ""))
        it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
        it.setCheckState(Qt.Checked if r[0] in have else Qt.Unchecked)
        it.setData(Qt.UserRole, r[0])
        lst.addItem(it)
    if not rows:
        v.addWidget(D.label("No misread fixes on this PC.", "muted"))
    bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel); v.addWidget(bb)
    bb.accepted.connect(dlg.accept); bb.rejected.connect(dlg.reject)
    if dlg.exec() != QDialog.Accepted:
        return None
    keep = [lst.item(k).data(Qt.UserRole) for k in range(lst.count()) if lst.item(k).checkState() == Qt.Checked]
    FS.set_shared(config_dir, keep)
    return keep
