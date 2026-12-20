"""Add selected as a term, on a right-click (4.135.0, step T1 of claude/stationkeeper-acronyms-direction.md; his words
2026-12-06 21:11 MT: "select text found in the preview panel and add it as a term for the effort list by just
highlighting and right clicking it"). Words highlighted in a preview's text, or a box drawn on a picture, then a
right-click: Add selected as a term adds them to the scan's terms and this effort's list with this place (the path the
3.80.0 Add as a term... button took; that button is gone, so one way in remains). On the preview beside The list
(foundview) and on Head start's page (acrpageview). 4.200.0 (XS-A): after it, Not a term here (This place only, This
effort) and Add to exclusion list (This effort, Every effort), greyed until words are selected (skqt/selexcl.py).
Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMenu

import diag

LABEL = "Add selected as a term"


def words(text):
    return " ".join(str(text or "").replace(" ", " ").split())


def _ask(m, title, choices, fn, on):
    """A submenu that asks: each choice with what it does on hover; greyed where on says so."""
    sub = QMenu(title, m)
    sub.setToolTipsVisible(True)
    for key, (label, says) in choices:
        a = QAction(label, sub)
        a.setToolTip(says)
        a.setEnabled(bool(on.get(key)))
        a.triggered.connect(lambda _c=False, k=key: fn(k))
        sub.addAction(a)
    sub.menuAction().setEnabled(any(on.get(k) for k, _c in choices))
    return sub.menuAction()


def excl_actions(m, t, excl):
    """4.200.0 (XS-A; his card XS2: "Two items, one per kind"): Not a term here... and Add to exclusion list...;
    4.233.0 (OW1): Ordinary word, one click, apart from the exclusion list."""
    from . import selexcl as SX, exclask as XA
    on = excl.can(t) if t else {}
    ow = QAction(SX.ORDINARY[0], m)
    ow.setToolTip(SX.ORDINARY[1]); ow.setEnabled(bool(on.get("ordinary")))
    ow.triggered.connect(lambda: excl.exclude(t, "ordinary"))
    return [_ask(m, SX.HERE, (("place", SX.PLACE), ("effort", SX.EFFORT)), lambda k: excl.not_here(t, k), on),
            ow,
            _ask(m, SX.EXCL, (("book", XA.EFFORT), ("every", XA.EVERY)),
                 lambda k: excl.exclude(t, "effort" if k == "book" else "every"), on)]


def menu(parent, text, add, base=None, extra=(), excl=None):
    """The right-click menu: Add selected as a term first (greyed with nothing selected), then Not a term here and Add
    to exclusion list (4.200.0, with excl, a skqt.selexcl.Side), then extra (4.137.0: Flag this place...), then base's
    own actions."""
    m = base if base is not None else QMenu(parent)
    t = words(text)
    first = m.actions()[0] if m.actions() else None
    ours = []
    if add is not None:
        act = QAction(LABEL if t else LABEL + " (select words first)", m)
        act.setEnabled(bool(t))
        act.triggered.connect(lambda: (diag.activity("preview_add_selected"), add(t)))
        ours.append(act)
    if excl is not None:
        ours += excl_actions(m, t, excl)
    for label, fn in extra:
        a = QAction(label, m); a.triggered.connect(lambda _c=False, fn=fn: fn()); ours.append(a)
    for a in ours:
        m.insertAction(first, a) if first is not None else m.addAction(a)
    if first is not None and ours:                                            # ours on top of Copy and Select all
        m.insertSeparator(first)
    return m


def on_text(browser, selected, add, run=True, extra=(), excl=None):
    """A text view: right-click shows Add selected as a term above the view's own Copy and Select all."""
    browser.setContextMenuPolicy(Qt.CustomContextMenu)

    def show(pos, run=run):
        m = menu(browser, selected(), add, browser.createStandardContextMenu(pos), extra, excl)
        browser.last_menu = m
        if run:
            m.exec(browser.viewport().mapToGlobal(pos))
        return m
    browser.customContextMenuRequested.connect(show)
    browser.show_menu = show
    return show


def on_picture(view, selected, add, run=True, extra=(), excl=None):
    """A picture: a right-click (not a right-drag, which moves the picture) shows Add selected as a term."""
    def show(gpos=None, run=run):
        m = menu(view, selected(), add, extra=extra, excl=excl)
        view.last_menu = m
        if run and gpos is not None:
            m.exec(gpos)
        return m
    view.on_menu = show
    return show
