"""The Style Sheet page's switch, This effort | Team (4.248.0; his card 2026-12-20 09:31 MT: "A team-level Style Sheet").

This effort is the page as it was (the effort's own decisions). Team shows the team Style Sheet's Terms, Style
Sheet.xlsx beside Global Standards (teamsheet.py): Write it as, Never write, Kind. Add... and Remove change the workbook,
Open in Excel opens it. Every effort reads it, and a row reaches an effort's Wall of Truth once found there.
Rules only (No AI); nothing leaves the PC."""
import os, sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QComboBox, QHBoxLayout, QHeaderView, QLineEdit, QPushButton, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

import diag
import teamsheet as TSH
from . import design as D

EFFORT, TEAM = "This effort", "Team"


def install(page, v, body):
    """Puts the switch at the top of the page (v: its layout) and the team's card after body. Returns the switch row."""
    top = QHBoxLayout(); top.setSpacing(0)
    D.themed(page, lambda t: f"QPushButton#sheetSide{{border:1px solid {t['border_strong']};padding:4px 12px;"
                             f"background:{t['surface']};color:{t['text']};border-radius:0;min-height:22px}}"
                             f"QPushButton#sheetSide:checked{{background:{t['accent_soft']};color:{t['accent']};font-weight:600}}")
    page.b_side_effort, page.b_side_team = QPushButton(EFFORT), QPushButton(TEAM)
    for b, side in ((page.b_side_effort, EFFORT), (page.b_side_team, TEAM)):
        b.setObjectName("sheetSide"); b.setCheckable(True); b.setCursor(Qt.PointingHandCursor)
        b.clicked.connect(lambda _c=False, s=side: pick(page, s)); top.addWidget(b)
    page.b_side_effort.setToolTip("This effort's own style sheet")
    page.b_side_team.setToolTip("The team's right forms (Style Sheet.xlsx beside Global Standards): every effort reads them")
    top.addStretch(1)
    v.insertLayout(0, top)
    page.team = QWidget(); tv = QVBoxLayout(page.team); tv.setContentsMargins(0, 0, 0, 0)
    card = D.Card("The team's right forms", "Written one way in every effort. A row goes on an effort's Wall of Truth once its "
                  "right form or a wrong form is found in that effort's documents.")
    page.team_table = QTableWidget(0, 3); page.team_table.setHorizontalHeaderLabels(["Write it as", "Never write", "Kind"])
    page.team_table.verticalHeader().setVisible(False)
    page.team_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    page.team_table.setEditTriggers(QTableWidget.NoEditTriggers)
    card.add(page.team_table)
    row = QWidget(); h = QHBoxLayout(row); h.setContentsMargins(0, 0, 0, 0)
    h.addWidget(D.button("Add...", None, lambda: add(page)))
    h.addWidget(D.button("Remove", "ghost", lambda: remove(page)))
    h.addWidget(D.button("Open in Excel", "ghost", lambda: open_excel(page)))
    h.addStretch(1)
    card.add(row)
    tv.addWidget(card)
    v.addWidget(page.team, 1)
    page.side = EFFORT
    show(page)
    return top


def pick(page, side):
    page.side = side
    show(page)


def show(page):
    team = page.side == TEAM
    page.b_side_effort.setChecked(not team); page.b_side_team.setChecked(team)
    page.team.setVisible(team)
    has = page.host.ws is not None
    page.body.setVisible(has and not team); page.none.setVisible(not has and not team)
    page.b_export.setVisible(not team)
    if team:
        fill(page)


def fill(page):
    t = page.team_table
    t.setRowCount(0)
    try:
        rows = TSH.rows()
    except Exception:  # noqa: BLE001
        diag.swallowed()
        rows = []
    for r in rows:
        i = t.rowCount(); t.insertRow(i)
        for c, val in enumerate((r["right"], "; ".join(r["wrong"]), r["kind"])):
            t.setItem(i, c, QTableWidgetItem(val))
    return len(rows)


def add(page, right=None, wrong=None, kind="Term"):
    if right is None:
        dlg = QDialog(page); dlg.setWindowTitle("Add a right form")
        v = QVBoxLayout(dlg)
        v.addWidget(D.label("Write it as", "label")); e_right = QLineEdit(); v.addWidget(e_right)
        v.addWidget(D.label("Never write (several with a semicolon between)", "label")); e_wrong = QLineEdit(); v.addWidget(e_wrong)
        v.addWidget(D.label("Kind", "label")); e_kind = QComboBox(); e_kind.addItems(list(TSH.KINDS)); v.addWidget(e_kind)
        row = QHBoxLayout(); v.addLayout(row); row.addStretch(1)
        row.addWidget(D.button("Cancel", "ghost", dlg.reject))
        ok = D.button("Save", "primary", dlg.accept); ok.setDefault(True); row.addWidget(ok)
        if dlg.exec() != QDialog.Accepted:
            return None
        right, wrong, kind = e_right.text(), TSH.split(e_wrong.text()), e_kind.currentText()
    try:
        got = TSH.add(right, wrong or [], kind, added_from=getattr(page.host, "effort_name", "") or "")
    except PermissionError:
        page.host.status(TSH.LOCKED)
        return None
    fill(page)
    return got


def remove(page):
    t = page.team_table
    rights = [t.item(r, 0).text() for r in sorted({i.row() for i in t.selectedIndexes()})]
    n = 0
    for right in rights:
        try:
            n += bool(TSH.remove(right))
        except PermissionError:
            page.host.status(TSH.LOCKED)
            break
    fill(page)
    return n


def open_excel(page):
    p = TSH.path()
    try:
        if not os.path.isfile(p):
            wb = TSH._open(p)
            TSH._save(wb, p)
        if sys.platform.startswith("win"):
            os.startfile(p)                                   # noqa: S606  the team's own workbook
    except OSError:
        page.host.status(TSH.LOCKED)
    return p
