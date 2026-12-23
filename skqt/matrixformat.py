"""The matrix's Formatting group (4.305.0; step SF-3 of claude/stationkeeper-shred-one-menu-direction.md; his card answer
of 2026-12-22, "A Formatting group of its own"): the customer's formatting rules under the matrix, each with its source
and whether the effort meets it. None of them is a section to write, so none is a piece of the matrix: they are read
from the submission requirements (custreq.py) and are in no count, not on Assign and not on Outline. The export has them
on a sheet of their own. Rules only (No AI); nothing leaves the PC."""
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidget, QTableWidgetItem

import custreq as CR
import diag
import matrixdesign as MD
from . import design as D
from .custreqview import COLOR, _matrix, show_piece, tuned


def add(page, card):
    page.fmt_head = D.label("Formatting", "title", wrap=False)
    page.fmt_note = D.label("", "muted")
    t = page.fmt_table = QTableWidget(0, 3)
    t.setHorizontalHeaderLabels(["From", "Rule", "Status"]); t.setAccessibleName("The customer's formatting rules")
    t.setEditTriggers(QAbstractItemView.NoEditTriggers); t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.verticalHeader().setVisible(False)
    hh = t.horizontalHeader()
    hh.setSectionResizeMode(0, QHeaderView.ResizeToContents); hh.setSectionResizeMode(1, QHeaderView.Stretch)
    hh.setSectionResizeMode(2, QHeaderView.ResizeToContents)
    t.setToolTip("Double-click From to open the sentence in Shred, anything else to open Formatting")
    t.cellDoubleClicked.connect(lambda r, c: opened(page, r, c))
    tuned(t)
    page.fmt_rows = []
    for x in (page.fmt_head, page.fmt_note, t):
        card.add(x); x.setVisible(False)


def opened(page, r, c):
    x = page.fmt_rows[r] if 0 <= r < len(page.fmt_rows) else None
    if x is None:
        return False
    return show_piece(page, x["sid"]) if c == 0 and x["sid"] else page.host.go("effortfmt")


def rows(host):
    try:
        return CR.for_ws(host.config_dir, host.ws, _matrix(host))
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return []


def show(page):
    page.fmt_rows = rs = rows(page.host) if page.host.review is not None else []
    for x in (page.fmt_head, page.fmt_note, page.fmt_table):
        x.setVisible(bool(rs))
    n = CR.counts(rs)
    page.fmt_note.setText(f"{CR.GROUP_NOTE} {n['not']} not met, {n['read']} read, not confirmed.")
    t, tk = page.fmt_table, D.tokens()
    t.setRowCount(len(rs))
    for i, x in enumerate(rs):
        for c, text in enumerate((x["from"], CR.rule_words(x), x["status"])):
            it = QTableWidgetItem(text); it.setToolTip(x["sentence"] or text)
            if c == 2:
                it.setForeground(QColor(tk[COLOR[x["status"]]]))
            t.setItem(i, c, it)
    t.setFixedHeight(min(170, t.horizontalHeader().sizeHint().height() + len(rs) * t.verticalHeader().defaultSectionSize() + 6))
    return rs


def ctx(host):
    """What an export takes from the effort, the customer's formatting rules with it."""
    return dict(MD.effort_ctx(host.ws), formatting=rows(host))
