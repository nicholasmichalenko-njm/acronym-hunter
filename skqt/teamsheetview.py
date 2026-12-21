"""The Wall of Truth page's switch, This effort | Global (4.248.0; his card 2026-12-20 09:31 MT: "A team-level Style
Sheet"; named the Global Wall of Truth by his card of 10:56 MT, and so on the Wall of Truth page, not the Style Sheet's).

This effort is the page as it was. Global shows the Global Wall of Truth, Global Wall of Truth.xlsx beside Global
Standards (teamsheet.py): its Terms and (4.260.0, WT4) its Facts in one table: Kind, Write it as, Never write, What.
Add... and Remove change the workbook, Open in Excel opens it. Every effort reads it; a term reaches an effort's Wall of
Truth once found there, a fact with Add the Global facts.
Rules only (No AI); nothing leaves the PC."""
import os, sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QComboBox, QHBoxLayout, QHeaderView, QLineEdit, QPushButton, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

import diag
import teamsheet as TSH
from . import design as D

EFFORT, TEAM = "This effort", "Global"


def install(page, v):
    """Puts the switch at the top of the page (v: its layout; page.body: the effort's side) and the Global card after it.
    Returns the switch row."""
    top = QHBoxLayout(); top.setSpacing(0)
    D.themed(page, lambda t: f"QPushButton#sheetSide{{border:1px solid {t['border_strong']};padding:4px 12px;"
                             f"background:{t['surface']};color:{t['text']};border-radius:0;min-height:22px}}"
                             f"QPushButton#sheetSide:checked{{background:{t['accent_soft']};color:{t['accent']};font-weight:600}}")
    page.b_side_effort, page.b_side_team = QPushButton(EFFORT), QPushButton(TEAM)
    for b, side in ((page.b_side_effort, EFFORT), (page.b_side_team, TEAM)):
        b.setObjectName("sheetSide"); b.setCheckable(True); b.setCursor(Qt.PointingHandCursor)
        b.clicked.connect(lambda _c=False, s=side: pick(page, s)); top.addWidget(b)
    page.b_side_effort.setToolTip("This effort's own Wall of Truth")
    page.b_side_team.setToolTip("The Global Wall of Truth (Global Wall of Truth.xlsx beside Global Standards): every effort reads it")
    top.addStretch(1)
    v.insertLayout(0, top)
    page.team = QWidget(); tv = QVBoxLayout(page.team); tv.setContentsMargins(0, 0, 0, 0)
    card = D.Card("The Global Wall of Truth", "Written one way in every effort. A term goes on an effort's Wall of Truth once "
                  "it or a wrong form is found in that effort's documents; a fact with Add the Global facts.")
    page.team_table = QTableWidget(0, 4); page.team_table.setHorizontalHeaderLabels(["Write it as", "Never write", "Kind", "What"])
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
    page.body.setVisible(has and not team)
    if getattr(page, "none", None) is not None:
        page.none.setVisible(not has and not team)
    if getattr(page, "b_export", None) is not None:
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
    try:
        facts = TSH.facts()
    except Exception:  # noqa: BLE001
        diag.swallowed()
        facts = []
    for vals, key in ([((r["right"], "; ".join(r["wrong"]), r["kind"], r.get("note", "")), ("term", r["right"])) for r in rows]
                      + [((f["value"], "; ".join(f["wrong"]), f["kind"], f["label"]), ("fact", f["label"])) for f in facts]):
        i = t.rowCount(); t.insertRow(i)
        for c, val in enumerate(vals):
            it = QTableWidgetItem(val)
            if c == 0:
                it.setData(Qt.UserRole, key)
            t.setItem(i, c, it)
    return len(rows) + len(facts)


def add(page, right=None, wrong=None, kind="Term"):
    if right is None:
        dlg = QDialog(page); dlg.setWindowTitle("Add to the Global Wall of Truth")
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
    keys = [t.item(r, 0).data(Qt.UserRole) or ("term", t.item(r, 0).text()) for r in sorted({i.row() for i in t.selectedIndexes()})]
    n = 0
    for kind, name in keys:
        try:
            n += bool(TSH.remove_fact(name) if kind == "fact" else TSH.remove(name))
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
