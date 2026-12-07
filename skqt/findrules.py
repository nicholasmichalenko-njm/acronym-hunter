"""Acronyms > Finding rules... (4.144.0, TP3 of claude/stationkeeper-acronyms-direction.md; Nicholas 2026-12-06 23:01 MT:
"making sure the options and tools are supporting the process of finding candidates in docs the first time and over
multiple drafts"). One window for what keeps a candidate from coming back and what reads better next time: the Skipped
always list with its Part of a word marks (each can be taken off), Letters joined by a hyphen are one term, Meaning from
context and Fixes for misread text. Rules and lists only (No AI); nothing leaves the PC."""
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QDialog, QHBoxLayout, QHeaderView, QTableWidget,
                               QTableWidgetItem, QVBoxLayout)

import acrpage as P
import acrskip as SK
import diag
from . import design as D

COLS = ("Term", "Inside the word", "Since")


def window(page, run=True):
    """Returns the dialog (tests drive it: .table, .take_off(), .hyphen)."""
    s = page.session
    dlg = QDialog(page); dlg.setWindowTitle("Finding rules"); dlg.resize(640, 520)
    v = QVBoxLayout(dlg)
    v.addWidget(D.label("Skipped always", "label"))
    v.addWidget(D.label("Real terms you leave off the list, on every effort on this PC, and terms that are only letters "
                        "inside a word. None of them comes back to decide, in the customer's documents or in a draft.", "muted"))
    t = dlg.table = QTableWidget(0, len(COLS)); t.setHorizontalHeaderLabels(COLS)
    t.verticalHeader().setVisible(False); t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows); t.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
    v.addWidget(t, 1)

    def fill():
        rows = sorted(SK.load(), key=lambda r: (r["term"].casefold(), r["word"].casefold()))
        dlg.rows = rows
        t.setRowCount(len(rows))
        for i, r in enumerate(rows):
            for c, val in enumerate((r["term"], r["word"] or "(wherever it is)", r["added"])):
                t.setItem(i, c, QTableWidgetItem(val))
        return rows

    def take_off(idx=None):
        idx = sorted({i.row() for i in t.selectedIndexes()}) if idx is None else idx
        n = sum(1 for i in idx if i < len(dlg.rows) and SK.remove(dlg.rows[i]["term"], dlg.rows[i]["word"]))
        if n and s is not None:
            SK.apply(s.results)
            s.save()
            page.fill()
        diag.activity("skip_taken_off", n=n)
        fill()
        return n
    dlg.fill, dlg.take_off = fill, take_off
    r = QHBoxLayout(); v.addLayout(r)
    r.addWidget(D.button("Take off", None, lambda: take_off(), "The selected rows come back as candidates at the next scan"))
    r.addStretch(1)
    v.addWidget(D.label("Reading", "label"))
    dlg.hyphen = QCheckBox("Letters joined by a hyphen are one term")
    dlg.hyphen.setToolTip("On: C-band and NASA-STD are one term each. Off: the letters are read apart")
    dlg.hyphen.setChecked(bool(s is not None and P.hyphen_whole(s)))
    from .acrlayout import set_hyphen
    dlg.hyphen.toggled.connect(lambda on: set_hyphen(page, on))
    v.addWidget(dlg.hyphen)
    from . import acrextras as AX
    r2 = QHBoxLayout(); v.addLayout(r2)
    r2.addWidget(D.button("Meaning from context", None, lambda: AX.suggest_context(page), "For each term with several "
                          "meanings, read the words around each use and suggest the meaning that fits (you still decide)"))
    r2.addWidget(D.button("Fixes for misread text...", None, lambda: AX.ocr_fixes_window(page), "What the reader gets wrong "
                          "in pictures and what it should be, for every later scan on this PC"))
    r2.addStretch(1)
    r2.addWidget(D.button("Close", "ghost", dlg.accept))
    fill()
    if run:
        dlg.exec()
    return dlg
