"""Acronyms > List's commands (4.143.0, TP2; Nicholas 2026-12-06 23:01 MT: "Two buttons for exporting the list ... a
lot of items in More. Way too many things to pick"). 4.169.0 (NT5a): three buttons and no More. Export the list... (main)
is one window for every kind of export, with Lists... and Flags (Excel)... inside it (Volumes... went in 4.174.0: a term's volumes come from the drafts); Add a term; Open in
Excel. What acts on a term is on its row (right-click). The workbook is read again when it changed. Plain Qt; no AI."""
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
    # line across the top). Lists... and Flags (Excel)... are inside Export the list...; Which meaning
    # wins... is in Skipped and corrected terms (Decide's Show); Activity is Effort Activity in the menu
    page.b_addterm = bar.add("Add a term", lambda: add_term(page), "A term no document gave you: type it, with its type and "
                             "meaning. It goes on this effort's list")
    page.b_excel = bar.add("Open in Excel", lambda: _lx().open_in_excel(page), "The Acronyms tab of the effort's workbook")


NOT_FOUND = __import__("skqt.listsvol", fromlist=["x"]).NOT_FOUND


def add_term(page, **kw):
    """Add a term, from Lists: the same window as before, onto the effort's list. 4.213.0 (AM4, C9, his words 2026-12-16
    18:10 MT: "If it is entered manually, I like that app scanning the doc for it and finding it in the doc. If it isnt
    found, it is tagged as a manual add, not found in scanned doc"): the scanned documents are searched for it; its
    places are kept, or Found in says Added by hand. Not found in the scanned documents."""
    ap = page.host.acronym_page
    got = __import__("skqt.acrextras", fromlist=["x"]).add_term(ap, **kw)
    term = " ".join(str(kw.get("term") or "").split()) or (page.selected() or [None])[0]
    if got and term:
        import acrmore as AM
        _places(page, AM.written(term)[0])
    page.fill()
    if got and term:
        page.select([__import__("acrmore").written(term)[0]])
    return got


def _places(page, term):
    """The places the scanned documents write the term, kept on its find. Returns how many passages."""
    import acrseek as SK
    s = page.session
    d = ((s.results if s is not None else {}) or {}).get(term)
    if d is None:
        return 0
    hits = SK.places(s, term)
    have = [x for x in d.get("locations") or [] if x]
    new = [x for x in SK.locs(hits) if x not in have]
    if new:
        d["locations"] = have + new
        if term in getattr(s, "manual_items", {}):
            s.manual_items[term]["locations"] = list(d["locations"])
        s.save()
    return len(hits)


# 4.213.0 (AM4; C15 to C23, his comments 2026-12-16 18:15-18:18 MT): Edit... opens the Meanings window (Meanings... and the
# old Edit form go); Fix the term, Not a term and Take out of the list are Decide's (Send back to Decide); Add to database
# has a tick for each database; one Author Review toggle; Find in the documents (C9)
ROW = ("Edit...", "Change type...", "Correct the term...", "Send back to Decide", "Add to database", "Tag: Author Review", "Find in the documents")
TAG, UNTAG = "Tag: Author Review", "Remove tag for Author Review"
DATABASES = (("mine", "My database (this PC)"),)     # AM2 adds more (C7); one tick each


def tagged(page, terms=None):
    import acrreview as AR
    terms = terms or page.selected()
    return bool(terms) and all(AR.is_marked(__import__("skqt.programdocpick", fromlist=["x"]).ws_of(page.host), t) for t in terms)


def row_actions(page):
    """The commands on a term's row, in order: (label, what it does). 4.230.0 (DL1): a green row (not in the list yet)
    has Add to the list and Open on Decide only; a red row (no longer found) has Take out of this volume's list and Keep
    first."""
    sel = page.selected()
    dl = __import__("skqt.listgroups", fromlist=["x"]).actions(page, sel) if hasattr(page, "groups") else []
    if sel and dl and all(page.groups.get(t) == "Not in the list yet" for t in sel):
        return dl
    on = tagged(page)
    return dl + [("Edit...", lambda: __import__("skqt.meanpick", fromlist=["x"]).open_window(page)),
            ("Change type...", lambda: __import__("skqt.acrtypeui", fromlist=["x"]).ask(page)),   # 4.168.3 (TY1)
            ("Correct the term...", lambda: correct(page)),                                    # 4.248.0 (TF-A)
            ("Send back to Decide", lambda: back_to_decide(page)),
            ("Add to database", lambda: to_database(page, "mine")),
            (UNTAG if on else TAG, lambda: review(page, not on)),
            ("Find in the documents", lambda: find(page))] + (
        [("Put back in the list", lambda: page.set_status("In the list"))] if written(page) else [])   # 4.211.1 (UO-B)


def correct(page, terms=None):
    """4.248.0 (TF-A; his card TF2 "Card and List, one window"): LEOPs to LEOps, here, in his database and as a wrong form."""
    terms = terms or page.selected()
    if len(terms) != 1:
        page.host.toast("Pick one term to correct.")
        return ""
    return __import__("skqt.wrongform", fromlist=["x"]).on_list(page, terms[0])


def written(page, terms=None):
    """4.211.1 (UO-B) merged with 4.213.0: a term marked Written out keeps Put back in the list on its row."""
    import effort as E
    L, terms = page.L, terms or page.selected()
    return bool(terms) and L is not None and all((L.rows.get(t) or {}).get("Status") == E.WRITTEN for t in terms)


def back_to_decide(page, terms=None):
    """C18 ("Send Back to Decide ... the user can once again make a decision on it"): off the list, left to decide."""
    terms = terms or page.selected()
    if not terms or page.session is None:
        return 0
    n = page.session.list_remove(terms)
    diag.activity("acronym_sent_back_to_decide", n=n)
    page.host.toast(f"{n} sent back to Decide.")
    page.fill()
    return n


def in_database(page, terms):
    import acrmeanings as MN
    return bool(terms) and not MN.not_in_database(page.session, terms)


def to_database(page, which, terms=None):
    """C21: the selected terms into one database (only this PC's for now)."""
    terms = terms or page.selected()
    if which != "mine" or not terms:
        return None
    return _lx().to_database(page, terms=terms)


def find(page, terms=None):
    """C9 ("the option to scan for that (or any number of selected items in the list and show them in the preview"):
    each selected term's places in the scanned documents, kept on its find; the first found shows in the page beside
    the list. Returns what was found, in words."""
    terms = terms or page.selected()
    if not terms or page.session is None:
        return ""
    said, first = [], None
    for t in terms:
        n = _places(page, t)
        said.append(f"{t}: {n} passage{'' if n == 1 else 's'}" if n else f"{t}: not in the scanned documents")
        first = first or (t if n else None)
    diag.activity("acronym_list_found_in_documents", n=len(terms))
    page.fill()
    if first:
        page.select([first])
        page.show_where()
    text = "; ".join(said) + "."
    page.host.status(text)
    return text


def build_menu(page):
    """The row's menu: each command, Add to database with a tick for each database (ticked: the term is in it)."""
    m = QMenu(page.table)
    for text, fn in row_actions(page):
        if text == "Add to database":
            sub = m.addMenu(text)
            have = in_database(page, page.selected())
            for k, name in DATABASES:
                a = sub.addAction(name, lambda k=k: to_database(page, k))
                a.setCheckable(True); a.setChecked(have)
        else:
            m.addAction(text, fn)
    return m


def review(page, on, terms=None):
    """4.168.3 (AR1): the selected terms marked Author review (with the list's definition and the sections of our drafts
    they are found in), or the mark cleared. Returns how many changed."""
    import acrreview as AR
    ws, s, L = __import__("skqt.programdocpick", fromlist=["x"]).ws_of(page.host), page.session, page.L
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
    page.host.toast(f"{n} tagged for Author Review: in the list, and in the writer's next packet." if on else f"{n}: the Author Review tag is taken off.")
    page.fill()
    return n


def row_menu(page):
    t = page.table
    t.setContextMenuPolicy(Qt.CustomContextMenu)

    def pop(pos):
        if not page.selected():
            return None
        m = build_menu(page)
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
    more.addWidget(D.button("Flags (Excel)...", "ghost", lambda: (dlg.reject(), __import__("skqt.acrflagui", fromlist=["x"]).export(page)),
                            "Every place flagged: term, volume, section, page, the words around it, the note"))
    from . import firstusexl as FXL                                   # 4.196.0 (FU3, his answer FUD4)
    more.addWidget(D.button(FXL.LABEL, "ghost", lambda: (dlg.reject(), FXL.export(page)), FXL.TIP))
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
    import effort as E
    if L is None or not E.present(L.path):
        return False
    m = os.path.getmtime(E.store(L.path))
    seen = getattr(page, "_seen_mtime", {}).get(L.path)
    page._seen_mtime = {L.path: m}
    if seen is None or m <= seen:
        return False
    if E.open_in_excel(L.path):
        return False
    try:
        L.load(); page.session.apply_effort()
    except Exception:
        diag.swallowed()
        return False
    return True
