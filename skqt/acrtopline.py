"""The line across the top of every Acronyms tab (4.169.0, NT3 of claude/stationkeeper-acronyms-direction.md).

His words, 2026-12-09 10:20 MT: "I need to be able to add my acronym database file somewhere in the acronyms page and
still have it populate the same place the same action does when selecting team references. For customer acronym lists,
same thing and adding that in the acronym process is connected to the effort, not the team references." His pick on
the card (T2, 10:24 MT): "A line across the top, always shown".

Customer's lists: N (this effort), with Add a file, saved with the effort (the same lists window the page had a button
for). My database: N terms (this PC), with Add a file, which runs the loader Team References runs and fills the same
file. Each says in brackets where it applies. A program has no customer, so it shows only My database.

show(main, head) -> the line, shown on the tab row, right of the tabs, while an Acronyms tab is open
counts(main) -> (customer's lists or None for a program, database terms)
Plain Qt; rules only (No AI); nothing leaves the PC."""
from PySide6.QtWidgets import QFileDialog, QFrame, QHBoxLayout

import diag
from . import design as D

CUST, DB = "Customer's lists", "My database"


def _session(main):
    ap = getattr(main, "acronym_page", None)
    return getattr(ap, "session", None) if ap is not None else None


def db_terms():
    """How many different terms this PC's database holds (the rows he added in the app too)."""
    import app_gui as A
    try:
        return len({str(r[0]).strip() for r in A.read_db_rows()} - {""})
    except Exception:  # noqa: BLE001  no database yet, or open in Excel
        diag.swallowed()
        return 0


def counts(main):
    import programs as PG
    ws = getattr(main, "ws", None)
    s = _session(main)
    lists = None if ws is None or PG.holds(ws) else len(getattr(s, "client_lists", None) or ws.get("client_lists", []) or [])
    return lists, db_terms()


def add_customer(main, paths=None):
    """Add a file beside Customer's lists: one or more of the customer's own acronym lists, kept with this effort."""
    ap = main.acronym_page
    if ap.session is None:
        main.status("Open an effort first: a customer's list is kept with its effort.")
        return None
    if paths is None:
        import app_gui as A
        exts = " ".join("*" + e for e in sorted(A.CLIENT_IMAGE_EXTS))
        paths, _ = QFileDialog.getOpenFileNames(main, "Add customer acronym list(s)", "",
                                                f"Acronym lists (*.csv *.tsv *.txt *.xlsx *.docx *.pdf);;Pictures of a list ({exts})")
    got = ap.client_lists(add_paths=list(paths)) if paths else None
    refresh(main)
    return got


def add_database(main, path=None):
    """Add a file beside My database: the loader Team References runs, into the same file."""
    info = main.settings_page.load_master(path)
    refresh(main)
    if info:
        main.toast(f"My database: {info['added']} new, {info['removed']} removed. Team References shows it too.")
    return info


def open_lists(main):
    got = main.acronym_page.client_lists(run=not getattr(main.acronym_page, "no_dialogs", False))
    refresh(main)
    return got


def _build(main):
    box = QFrame()
    h = QHBoxLayout(box); h.setContentsMargins(0, 0, D.SPACE["l"], 0); h.setSpacing(D.SPACE["s"])
    box.cust = D.button(CUST, "ghost", lambda: open_lists(main), "The customer's own acronym lists for this effort: their "
                        "terms are found and their meanings come first. Opens the lists")
    box.cust_add = D.button("Add a file", None, lambda: add_customer(main), "A list the customer gave you (Excel, CSV, "
                            "Word, PDF or a picture). Kept with this effort only")
    box.db = D.label("", None, wrap=False)
    box.db_add = D.button("Add a file", None, lambda: add_database(main), "Your acronym database file. It fills the same "
                          "database Team References shows, for every effort on this PC")
    for w in (box.cust, box.cust_add):
        h.addWidget(w)
    h.addSpacing(D.SPACE["xl"])
    for w in (box.db, box.db_add):
        h.addWidget(w)
    # on the tab row itself, right of the tabs: a row of its own took 30 px from every tab, and the card on Decide's
    # page then folded its meanings at a usual window height (found by the PC build, 2026-12-09)
    lay = main.page_tabs_box.layout()
    lay.insertWidget(lay.indexOf(main.page_tabs) + 2, box)
    return box


def refresh(main):
    box = getattr(main, "acr_topline", None)
    if box is None:
        return None
    n_lists, n_db = counts(main)
    for w in (box.cust, box.cust_add):
        w.setVisible(n_lists is not None)
    if n_lists is not None:
        box.cust.setText(f"{CUST}: {n_lists} (this effort)")
    box.db.setText(f"{DB}: {n_db:,} terms (this PC)")
    return n_lists, n_db


def show(main, head):
    on = head == "acronyms" and getattr(main, "ws", None) is not None and bool(getattr(main, "_tab_keys", None))
    from . import draftreader as DRD                     # 4.176.0 (DC1): the line under the tab row; a draft not read yet is read
    DRD.show_line(main, on)
    if on:
        DRD.notice(main)
    box = getattr(main, "acr_topline", None)
    if box is None:
        if not on:
            return None
        box = main.acr_topline = _build(main)
    box.setVisible(on)
    if on:
        refresh(main)
    return box
