"""The line on Decide that names the pictures neither reader could read well, and opens each at its place (4.373.0, PR-2;
poorpics.py). Plain Qt; no AI."""
from PySide6.QtWidgets import QMenu

import diag
import poorpics as PP
from .offerline import Offer


def line(page):
    ln = page.poor_line = Offer("", lambda: press(page), "Opens the picture at its place. One you opened leaves this line until the next read")
    ln.menu = lambda: _menu(page)
    return ln


def _rows(page):
    s = page.session
    return PP.left(s.ws, page.path_of) if s is not None else []


def show(page):
    ln = getattr(page, "poor_line", None)
    if ln is None:
        return None
    try:
        rows = _rows(page)
    except Exception:  # noqa: BLE001  never worth a page that will not open
        diag.swallowed(); rows = []
    ln.button.setText("Show It" if len(rows) == 1 else "Show Them")
    return ln.show_text(PP.words(rows))


def _menu(page):
    m = QMenu(page.poor_line)
    for r in _rows(page):
        m.addAction(r["name"].replace("&", "&&"), lambda r=r: go(page, r))
    return m


def press(page):
    rows = _rows(page)
    if len(rows) == 1:
        return go(page, rows[0])
    b = page.poor_line.button
    return _menu(page).popup(b.mapToGlobal(b.rect().bottomLeft())) if rows else None


def go(page, row):
    PP.looked(page.session.ws, row["place"], row["name"])
    page.onpage.go(row["place"])
    show(page)
    diag.activity("poor_picture_opened")
