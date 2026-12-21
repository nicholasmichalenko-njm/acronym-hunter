"""Settings, Acronym databases (4.252.0, AM2; claude/stationkeeper-acronyms-direction.md, C7 and C8).

His words, 2026-12-16 18:08 MT: "Adding Acronym database files should be in the Settings since they are global. I need
to be able to add multiple global ones and have it clear about which ones the process is running against."

A list with a tick per database (My database (this PC) first; it cannot be removed), and Add a database..., Remove,
Remove all. The ticks are the same as the Databases dropdown on the Acronyms tabs (acrtopline). acrdbs keeps them.

install(page, v) -> the card, with page.dbs, page.fill_databases, page.add_databases, page.remove_database,
page.remove_all_databases
Plain Qt; rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QListWidget, QListWidgetItem

import acrdbs
from . import design as D


def _changed(page):
    top = __import__("skqt.acrtopline", fromlist=["x"])
    top.refresh(page.host)


def fill(page):
    page.dbs.blockSignals(True); page.dbs.clear()
    for key, words, on in acrdbs.entries():
        it = QListWidgetItem(words, page.dbs)
        it.setData(Qt.UserRole, key)
        it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
        it.setCheckState(Qt.Checked if on else Qt.Unchecked)
    page.dbs.blockSignals(False)
    page.dbs_line.setText(f"The scan runs against the ticked ones: {acrdbs.summary()}. Add to database writes to My "
                          "database (this PC); the others are read where they are and never changed.")
    page.dbs.setFixedHeight(min(8, max(2, page.dbs.count())) * 24 + 6)
    return acrdbs.entries()


def add(page, paths=None):
    if paths is None:
        paths, _ = QFileDialog.getOpenFileNames(page, "Add acronym databases", "",
                                                "Database (*.csv *.xlsx);;Acronym lists (*.docx *.pdf *.txt);;All files (*.*)")
    if not paths:
        return None
    acrdbs.add(list(paths))
    fill(page); _changed(page)
    return acrdbs.entries()


def remove(page):
    it = page.dbs.currentItem()
    key = it.data(Qt.UserRole) if it is not None else None
    if key in (None, acrdbs.MINE):
        page.host.status("My database (this PC) stays: untick it to leave it out of the scan.")
        return None
    acrdbs.remove(key)
    fill(page); _changed(page)
    return key


def remove_all(page):
    acrdbs.remove_all()
    fill(page); _changed(page)
    return acrdbs.entries()


def _ticked(page, it):
    acrdbs.set_on(it.data(Qt.UserRole), it.checkState() == Qt.Checked)
    fill(page); _changed(page)


def install(page, v):
    card = D.Card("Acronym databases", "Your acronym database and any others the team uses, for every effort on this PC.",
                  actions=[D.button("Add a database...", None, lambda: add(page)),
                           D.button("Remove", "ghost", lambda: remove(page)),
                           D.button("Remove all", "ghost", lambda: remove_all(page))])
    page.dbs = card.add(QListWidget())
    page.dbs_line = card.add(D.label("", "muted")); page.dbs_line.setWordWrap(True)
    page.dbs.itemChanged.connect(lambda it: _ticked(page, it))
    page.fill_databases = lambda: fill(page)
    page.add_databases = lambda paths=None: add(page, paths)
    page.remove_database = lambda: remove(page)
    page.remove_all_databases = lambda: remove_all(page)
    v.addWidget(card)
    fill(page)
    return card
