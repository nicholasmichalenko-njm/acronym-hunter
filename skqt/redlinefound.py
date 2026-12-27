"""What a redlined copy's check found, as a list (4.354.0, RL-A, open item 275): opened from the line at the top of Redlining.
Text only; it changes nothing."""
import os

from PySide6.QtWidgets import QAbstractItemView, QDialog, QDialogButtonBox, QTableWidget, QTableWidgetItem, QVBoxLayout

from . import design as D


def show(host, name, cols, rows):
    d = QDialog(host); d.setWindowTitle("What to Look At"); d.resize(860, 460)
    v = QVBoxLayout(d); v.setContentsMargins(D.SPACE["l"], D.SPACE["l"], D.SPACE["l"], D.SPACE["l"]); v.setSpacing(D.SPACE["m"])
    v.addWidget(D.label(name, "title"))
    t = d.table = QTableWidget(len(rows), len(cols)); t.setHorizontalHeaderLabels(cols); t.verticalHeader().setVisible(False)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers); t.setSelectionBehavior(QAbstractItemView.SelectRows); t.setWordWrap(True)
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            t.setItem(r, c, QTableWidgetItem(str(val)))
    for c, w in enumerate((210, 200, 180)):
        t.setColumnWidth(c, w)
    t.horizontalHeader().setStretchLastSection(True); t.resizeRowsToContents()
    v.addWidget(t, 1)
    bb = QDialogButtonBox(QDialogButtonBox.Close); bb.rejected.connect(d.reject); v.addWidget(bb)
    if not os.environ.get("AH_TEST"):
        d.exec()
    return d
