"""Change a term's type on the list (4.168.3, TY1; Nicholas 2026-12-09 12:55 MT: "I also need to be able to modify the
type in the list view"). Change type... on the row's menu and a double-click on the Type open the same four choices;
the rule is acrtype.change. Plain Qt; no AI."""
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QMenu

import acrtype as TY

COL = 2                 # the list's Type column
LAST = ""               # what the last change said


def menu(page):
    """The four types, the selected rows' own ticked when they agree."""
    m = QMenu(page.table)
    have = {str(page.L.rows[t].get("Type") or "") for t in page.selected() if t in page.L.rows} if page.L is not None else set()
    for name in TY.TYPES:
        a = m.addAction(name, lambda name=name: change(page, name))
        a.setCheckable(True)
        a.setChecked(have == {name})
    return m


def ask(page, run=True):
    if page.L is None or not page.selected():
        return None
    m = menu(page)
    if run:
        m.exec(QCursor.pos())
    return m


def on_double(page, row, col, run=True):
    """A double-click on a row's Type."""
    if col != COL or not (0 <= row < len(page.terms)):
        return None
    if page.terms[row] not in page.selected():
        page.select([page.terms[row]])
    return ask(page, run)


def change(page, name, terms=None):
    """The selected rows take the type. Returns how many rows changed."""
    global LAST
    terms = list(terms or page.selected())
    s = page.session
    if s is None or not terms:
        return 0
    got = TY.change(s, terms, name)
    if got["list"]:
        import diag
        diag.activity("acronym_list_type_set", n=got["list"])
        LAST = TY.said(terms, name, got)
        page.host.toast(LAST)
        page.fill()
        page.select([t for t in terms if t in page.terms])
    return got["list"]
