"""Acronyms > Show > Skipped and corrected terms... (QF4, 4.148.0: was Finding rules..., 4.144.0, TP3 of claude/stationkeeper-acronyms-direction.md; Nicholas 2026-12-06 23:01 MT:
"making sure the options and tools are supporting the process of finding candidates in docs the first time and over
multiple drafts"). One window for what keeps a candidate from coming back and what reads better next time: the Skipped
always list with its Part of a word marks (each can be taken off), Letters joined by a hyphen are one term, Meaning from
context and Fixes for misread text. QF4 (Nicholas 2026-12-07 07:22 MT: "If this is about skipped items ... It should just be
like 'Skipped Items'"): named for what it holds, Left out always and Fixes for misread text, each with Take off; no rule
switches (each rule is made by a decision on a card and undone here). The hyphen choice and Meaning from context moved to
the card of a find they apply to (acrextras.card_extras). Rules and lists only (No AI); nothing leaves the PC."""
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QHBoxLayout, QHeaderView, QTableWidget,
                               QTableWidgetItem, QVBoxLayout)

import acrskip as SK
import diag
from . import design as D
from counted import s as _pl

COLS = ("Term", "Inside the word", "Since")
TITLE = "Skipped and corrected terms"
SHOW = TITLE + "..."


def window(page, run=True):
    """Returns the dialog (tests drive it: .table, .take_off(), .hyphen)."""
    s = page.session
    dlg = QDialog(page); dlg.setWindowTitle(TITLE); dlg.resize(640, 520)
    v = QVBoxLayout(dlg)
    v.addWidget(D.label("Exclusion Lists", "label"))            # 4.188.0 (EL1, design 9): was Left out always
    v.addWidget(D.label("Real terms you leave off the list, in every effort (the Acronyms, Abbreviations, Units tab of "
                        "Exclusion Lists.xlsx, shared beside Global Standards), and terms that are only letters inside a word "
                        "(this PC). None of them comes back to decide, in the customer's documents or in a draft.", "muted"))
    t = dlg.table = QTableWidget(0, len(COLS)); t.setHorizontalHeaderLabels(COLS)
    t.verticalHeader().setVisible(False); t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows); t.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
    v.addWidget(t, 1)

    def fill():
        rows = sorted(SK.load(), key=lambda r: (r["term"].casefold(), r["word"].casefold()))
        dlg.rows = rows
        t.setRowCount(len(rows))
        for i, r in enumerate(rows):
            for c, val in enumerate((r["term"] if r["word"] else SK.display(r), r["word"] or "(wherever it is)", r["added"])):   # 4.168.2 (LO2): Inc (Inc.)
                t.setItem(i, c, QTableWidgetItem(val))
        return rows

    def take_off(idx=None):
        idx = sorted({i.row() for i in t.selectedIndexes()}) if idx is None else idx
        try:
            n = sum(1 for i in idx if i < len(dlg.rows) and SK.remove(dlg.rows[i]["term"], dlg.rows[i]["word"]))
        except PermissionError:                          # 4.188.0: the workbook open in Excel
            page.host.status(__import__("exclusionlists").LOCKED); n = 0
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
    r.addWidget(D.button("Open in Excel", None, lambda: __import__("exclusionlists").open_in_excel(),
                         "Exclusion Lists.xlsx: both tabs, to see, add or delete rows"))
    r.addStretch(1)
    v.addWidget(D.label("Labels", "label"))                # 4.168.2 (LB1): the rule, said where the rules are listed
    v.addWidget(D.label(__import__("labelref").RULE, "muted"))
    v.addWidget(D.label("Corrected", "label"))
    v.addWidget(D.label("Words the reader misreads in pictures, and what they should be, for every later scan on this PC.", "muted"))
    from . import acrextras as AX
    r2 = QHBoxLayout(); v.addLayout(r2)
    r2.addWidget(D.button("Fixes for misread text...", None, lambda: AX.ocr_fixes_window(page), "What the reader gets wrong "
                          "in pictures and what it should be, for every later scan on this PC"))
    r2.addStretch(1)
    not_text_list(dlg, v)                                # LR3 (4.166.0): no text here, on every effort on this PC
    teach_line(dlg, v, page)                             # TR3 (4.164.0): what is saved to teach the reader, and the hand-off
    r3 = QHBoxLayout(); v.addLayout(r3)
    if dlg.teach_cmd:
        r3.addWidget(D.button("Teach the reader...", None, lambda: teach(dlg), "Opens Stationkeeper Training on Samples with "
                              "every effort on this PC already learned"))
    if not getattr(page, "tool", False):                 # 4.169.0 (NT5a; T25): was in The list's More
        r3.addWidget(D.button("Which meaning wins...", None, lambda: __import__("skqt.meanwins", fromlist=["x"]).open_window(page),
                              "Where your meaning differs from the customer's lists or your database: keep yours or use theirs"))
    r3.addStretch(1)
    r3.addWidget(D.button("Close", "ghost", dlg.accept))
    fill()
    if run:
        dlg.exec()
    return dlg


def not_text_list(dlg, v):
    """LR3: the readings marked Not text in pictures on this PC, each with Take off (dlg.not_text, dlg.take_off_not_text)."""
    import notext as NT
    v.addWidget(D.label("Not text in pictures: readings that are lines, arrows or specks, never read again in a picture on "
                        "this PC.", "muted"))
    t = dlg.not_text = QTableWidget(0, 2); t.setHorizontalHeaderLabels(("Reading", "Since"))
    t.verticalHeader().setVisible(False); t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows); t.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
    t.setMaximumHeight(140)

    def fill():
        rows = NT.rows(); dlg.not_text_rows = rows; t.setRowCount(len(rows))
        for i, (reading, note) in enumerate(rows):
            t.setItem(i, 0, QTableWidgetItem(reading)); t.setItem(i, 1, QTableWidgetItem(note))

    def take_off(idx=None):
        idx = sorted({i.row() for i in t.selectedIndexes()}) if idx is None else idx
        n = NT.remove([dlg.not_text_rows[i][0] for i in idx if i < len(dlg.not_text_rows)])
        diag.activity("not_text_taken_off", n=n)
        fill()
        return n
    dlg.take_off_not_text = take_off
    fill()
    r = QHBoxLayout(); r.addWidget(t, 1)
    r.addWidget(D.button("Take off", None, lambda: take_off(), "The selected readings are read again from the next scan"))
    v.addLayout(r)


def teach_line(dlg, v, page=None):
    """TR3: one line, what this PC's efforts saved to teach the reader; dlg.teach_cmd is how to start the trainer, None
    where it is not installed (then the line says so)."""
    import os
    import app_gui
    import effort as E
    if not __import__("scifbuild").has("trainerlink"):  # 4.256.0 (SR3): the SCIF build has no trainer hand-off
        dlg.teach_cmd, dlg.teach_text = None, ""
        return
    import trainerlink as TL
    from trainpack import TrainingGather
    g = type("Gather", (TrainingGather,), {})()
    reg = getattr(getattr(page, "host", None), "efforts", None)
    g.efforts, g.matrix = reg if reg is not None else E.Registry(os.path.join(app_gui.CONFIG_DIR, "efforts.json")), None
    try:
        n = TL.saved(g.tp_effort_roots())
    except Exception:  # noqa: BLE001
        diag.swallowed(); n = {"corrections": 0, "confirmed": 0, "efforts": 0}
    dlg.teach_cmd = TL.command(app_gui.BASE_DIR)
    words = (f"Saved to teach the reader: {n['corrections']} corrections"
             + (f" and {n['confirmed']} confirmed readings" if n["confirmed"] else "") + f" from {n['efforts']} effort{_pl(n['efforts'])} on this PC.")
    if not dlg.teach_cmd:
        words += " The reader trainer is not on this PC: Settings > Training library > Send to the trainer... sends them to the person who trains it."
    dlg.teach_text = words
    v.addWidget(D.label(words, "muted"))


def teach(dlg, start=None):
    """Teach the reader...: Stationkeeper Training opens on Samples with every allowed effort learned."""
    import trainerlink as TL
    try:
        (start or TL.start)(dlg.teach_cmd)
        diag.activity("trainer_handoff")
        return True
    except OSError:
        diag.swallowed()
        return False
