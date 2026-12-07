"""Add selected as a term, on a right-click (4.135.0, step T1 of claude/stationkeeper-acronyms-direction.md; his words
2026-12-06 21:11 MT: "select text found in the preview panel and add it as a term for the effort list by just
highlighting and right clicking it"). Words highlighted in a preview's text, or a box drawn on a picture, then a
right-click: Add selected as a term adds them to the scan's terms and this effort's list with this place (the path the
3.80.0 Add as a term... button took; that button is gone, so one way in remains). On the preview beside The list
(foundview) and on Head start's page (acrpageview). Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMenu

import diag

LABEL = "Add selected as a term"


def words(text):
    return " ".join(str(text or "").replace(" ", " ").split())


def menu(parent, text, add, base=None):
    """The right-click menu: Add selected as a term first (greyed with nothing selected), then base's own actions."""
    m = base if base is not None else QMenu(parent)
    t = words(text)
    act = m.addAction(LABEL if t else LABEL + " (select words first)")
    act.setEnabled(bool(t))
    act.triggered.connect(lambda: (diag.activity("preview_add_selected"), add(t)))
    if base is not None and m.actions() and m.actions()[0] is not act:       # ours on top of Copy and Select all
        m.removeAction(act); m.insertAction(m.actions()[0], act); m.insertSeparator(m.actions()[1])
    return m


def on_text(browser, selected, add, run=True):
    """A text view: right-click shows Add selected as a term above the view's own Copy and Select all."""
    browser.setContextMenuPolicy(Qt.CustomContextMenu)

    def show(pos, run=run):
        m = menu(browser, selected(), add, browser.createStandardContextMenu(pos))
        browser.last_menu = m
        if run:
            m.exec(browser.viewport().mapToGlobal(pos))
        return m
    browser.customContextMenuRequested.connect(show)
    browser.show_menu = show
    return show


def on_picture(view, selected, add, run=True):
    """A picture: a right-click (not a right-drag, which moves the picture) shows Add selected as a term."""
    def show(gpos=None, run=run):
        m = menu(view, selected(), add)
        view.last_menu = m
        if run and gpos is not None:
            m.exec(gpos)
        return m
    view.on_menu = show
    return show
