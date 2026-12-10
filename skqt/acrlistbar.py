"""Acronyms > List's commands (4.143.0, TP2; 4.169.0, NT5a: Export the list..., Add a term, Open in Excel, no More; Nicholas 2026-12-06 23:01 MT: "Two buttons for exporting the list ... a
lot of items in More. Way too many things to pick"). One main button, Export the list..., one window for every kind of
export; Import a list... (a volume's Word list is a choice in it); what acts on a term is on its row (right-click); More
keeps Volumes..., Open in Excel and Activity. The workbook is read again when it changed (Reload is gone). Plain Qt; no AI."""
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QButtonGroup, QDialog, QHBoxLayout, QMenu, QRadioButton, QVBoxLayout

import diag
from . import design as D

SCOPES = (("whole", "The whole effort: one list"), ("volume", "One list per volume"), ("both", "Both"))


def _lx():
    from . import effortlistextras as LX
    return LX


def _lv():
    from . import acrlistsview as LV
    return LV


def install(page):
    bar = page.bar
    page.b_export = bar.primary("Export the list...", lambda: export_window(page), "The effort's acronym list in Word and "
                                "Excel: for the whole effort, one per volume, or both")
    # 4.169.0 (NT5a; his picks T24 "Remove it" and T25 "Export, Add a term, Open in Excel", 2026-12-09 13:43 MT): three
    # buttons and no More. Import a list... is gone (a list he is handed is a Customer's list or a database load on the
    # line across the top). Lists..., Volumes... and Flags (Excel)... are inside Export the list...; Which meaning
    # wins... is in Skipped and corrected terms (Decide's Show); Activity is Effort Activity in the menu
    page.b_addterm = bar.add("Add a term", lambda: add_term(page), "A term no document gave you: type it, with its type and "
                             "meaning. It goes on this effort's list")
    page.b_excel = bar.add("Open in Excel", lambda: _lx().open_in_excel(page), "The effort's list workbook")


def add_term(page, **kw):
    """Add a term, from List: the same window as Decide's, onto the effort's list."""
    ap = page.host.acronym_page
    got = __import__("skqt.acrextras", fromlist=["x"]).add_term(ap, **kw)
    page.fill()
    return got


ROW = ("Edit definition...", "Meanings...", "Fix the term (read wrong)...", "Change type...", "Not a term", "Put back in the list", "Take out of the list",
       "Add to my database", "Author review", "Clear Author review")   # QF5 (4.149.0): was Add to this PC's database...; 4.168.3 (AR1)


def row_actions(page):
    """The commands on a term's row, in order: (label, what it does)."""
    LX = _lx()
    return [("Edit definition...", lambda: page.edit_definition()),
            ("Meanings...", lambda: __import__("skqt.meanpick", fromlist=["x"]).open_window(page)),   # 4.167.5: any number
            ("Fix the term (read wrong)...", lambda: page.fix_term()),           # SF11 (4.167.4); double-click the term too
            ("Change type...", lambda: __import__("skqt.acrtypeui", fromlist=["x"]).ask(page)),   # 4.168.3 (TY1); or double-click the Type
            ("Not a term", lambda: page.set_status("Not a term")),
            ("Put back in the list", lambda: page.set_status("In the list")),
            ("Take out of the list", lambda: page.remove()),
            ("Add to my database", lambda: LX.to_database(page, terms=page.selected() or None)),
            ("Author review", lambda: review(page, True)),               # 4.168.3 (AR1): the mark on the term, and off
            ("Clear Author review", lambda: review(page, False))]


def review(page, on, terms=None):
    """4.168.3 (AR1): the selected terms marked Author review (with the list's definition and the sections of our drafts
    they are found in), or the mark cleared. Returns how many changed."""
    import acrreview as AR
    ws, s, L = page.host.ws, page.session, page.L
    terms = terms or page.selected()
    if ws is None or L is None or not terms:
        return 0
    n = 0
    for t in terms:
        if on:
            places = ((s.results if s is not None else {}).get(t) or {}).get("locations") or []
            n += 1 if AR.mark(ws, t, (L.rows.get(t) or {}).get("Definition", ""), places) else 0
        else:
            n += AR.clear(ws, t)
    diag.activity("acronym_author_review", n=n)
    page.host.toast(f"{n} marked Author review: in the list, and in the writer's next packet." if on else f"{n} cleared.")
    page.fill()
    return n


def row_menu(page):
    t = page.table
    t.setContextMenuPolicy(Qt.CustomContextMenu)

    def pop(pos):
        if not page.selected():
            return None
        m = QMenu(t)
        for text, fn in row_actions(page):
            m.addAction(text, fn)
        m.exec(t.viewport().mapToGlobal(pos))
        return m
    t.customContextMenuRequested.connect(pop)


def export_window(page, run=True):
    """Export the list...: which lists, only terms with a definition, then Export. Returns the dialog (tests drive it)."""
    dlg = QDialog(page); dlg.setWindowTitle("Export the list"); dlg.resize(460, 300)
    v = QVBoxLayout(dlg)
    v.addWidget(D.label("Word and Excel. A term with no definition picked has an empty Definition.", "muted"))
    lr = QHBoxLayout(); v.addLayout(lr)                       # 4.152.0 (LT1): which lists, each A to Z
    dlg.lists = D.label(_lv().summary(page.host.ws if getattr(page, "host", None) else None), None); lr.addWidget(dlg.lists, 1)
    lr.addWidget(D.button("Lists...", "ghost", lambda: (_lv().window(page),
                                                        dlg.lists.setText(_lv().summary(page.host.ws)))))
    dlg.group = QButtonGroup(dlg)
    want = page.scope.currentData() or "whole"
    for i, (k, text) in enumerate(SCOPES):
        r = QRadioButton(text); r.setProperty("scope", k); r.setChecked(k == want)
        dlg.group.addButton(r, i); v.addWidget(r)
    v.addWidget(page.approved_only)
    v.addStretch(1)
    row = QHBoxLayout(); v.addLayout(row)
    more = QHBoxLayout(); v.insertLayout(v.count() - 1, more)     # 4.169.0 (NT5a): what was in More, where it is used
    more.addWidget(D.button("Volumes...", "ghost", lambda: _lx().assign_volumes(page), "Name volumes and say which use the "
                            "selected terms (for One list per volume)"))
    more.addWidget(D.button("Flags (Excel)...", "ghost", lambda: (dlg.reject(), __import__("skqt.acrflagui", fromlist=["x"]).export(page)),
                            "Every place flagged: term, volume, section, page, the words around it, the note"))
    more.addStretch(1)
    row.addWidget(D.button("Choose columns and volumes...", "ghost", lambda: (dlg.reject(), _lx().export_picker(page))))
    row.addWidget(D.button("Every effort's list...", "ghost", lambda: (dlg.reject(), _lx().export_all(page)),
                           "Every effort's acronym list in one workbook"))
    row.addStretch(1)
    dlg.scope = lambda: dlg.group.checkedButton().property("scope")

    def go(folder=None):
        dlg.accept()
        page.scope.setCurrentIndex(max(0, page.scope.findData(dlg.scope())))
        return page.export(folder=folder, scope=dlg.scope())
    dlg.go = go
    row.addWidget(D.button("Export", "primary", lambda: go()))
    row.addWidget(D.button("Cancel", "ghost", dlg.reject))
    if run:
        dlg.exec()
    return dlg


def read_if_changed(page):
    """The workbook edited in Excel and saved: read again when The list shows (was More > Reload)."""
    L = page.L
    if L is None or not os.path.isfile(L.path):
        return False
    m = os.path.getmtime(L.path)
    seen = getattr(page, "_seen_mtime", {}).get(L.path)
    page._seen_mtime = {L.path: m}
    if seen is None or m <= seen:
        return False
    import effort as E
    if E.open_in_excel(L.path):
        return False
    try:
        L.load(); page.session.apply_effort()
    except Exception:
        diag.swallowed()
        return False
    return True
