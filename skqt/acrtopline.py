"""The line across the top of every Acronyms tab (4.169.0, NT3 of claude/stationkeeper-acronyms-direction.md).

His words, 2026-12-09 10:20 MT: "I need to be able to add my acronym database file somewhere in the acronyms page and
still have it populate the same place the same action does when selecting team references. For customer acronym lists,
same thing and adding that in the acronym process is connected to the effort, not the team references." His pick on
the card (T2, 10:24 MT): "A line across the top, always shown".

Customer's lists: N (this effort), with Add a file, saved with the effort (the same lists window the page had a button
for). The Acronym Database: N terms (this PC), with Add a file, which runs the loader Words and Terms runs and fills the same
file. Each says in brackets where it applies. A program has no customer, so it shows only the Acronym Database.
4.252.0 (AM2; his C7, C8, C11, C36 of 2026-12-16): Customer's lists: N of M in use (this effort) and Databases: N of M in
use (this PC), each a dropdown with a tick per list or database; the scan reads only the ticked ones. No Add a file here:
customer's lists come in through Documents, databases are added and removed in Settings (settingsdbs).

fit(main) -> the line says less when the row is too narrow for the tabs and the line (4.179.0)
show(main, head) -> the line, shown on the tab row, right of the tabs, while an Acronyms tab is open
counts(main) -> (customer's lists or None for a program, database terms)
Plain Qt; rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QFileDialog, QFrame, QHBoxLayout

import diag
from . import design as D

CUST, DB = "Customer's lists", "Databases"


def _session(main):
    ap = getattr(main, "acronym_page", None)
    return getattr(ap, "session", None) if ap is not None else None


def db_terms():
    """How many different terms the Acronym Database holds (the rows he added in the app too)."""
    import app_gui as A
    try:
        return len({str(r[0]).strip() for r in A.read_db_rows()} - {""})
    except Exception:  # noqa: BLE001  no database yet, or open in Excel
        diag.swallowed()
        return 0


def _lists(main):
    ws = getattr(main, "ws", None)
    s = _session(main)
    return list(getattr(s, "client_lists", None) or (ws.get("client_lists", []) if ws is not None else []) or [])


def _off(main):
    ws = getattr(main, "ws", None)
    return set(ws.get("client_lists_off", []) or []) if ws is not None else set()


def counts(main):
    """((customer's lists in use, all) or None for a program, (databases in use, all)) (4.252.0, AM2)."""
    import acrdbs
    import programs as PG
    ws = getattr(main, "ws", None)
    lists = None
    if ws is not None and not PG.holds(ws):
        names = [x.get("name") for x in _lists(main)]
        lists = (sum(1 for n in names if n not in _off(main)), len(names))
    return lists, acrdbs.in_use()


def set_list_on(main, name, on):
    """AM2 (C11): a customer's list ticked on or off for this effort; its meanings are used only while ticked."""
    ws = main.ws
    off = _off(main)
    off.discard(name) if on else off.add(name)
    ws.set("client_lists_off", sorted(off))
    s = _session(main)
    if s is not None:
        s.set_client_lists(_lists(main))
    refresh(main)
    return sorted(off)


def set_db_on(main, key, on):
    """AM2 (C7): a database ticked on or off for the scan, on this PC (Settings shows the same ticks)."""
    import acrdbs
    acrdbs.set_on(key, on)
    sp = getattr(main, "settings_page", None)
    if sp is not None and hasattr(sp, "fill_databases"):
        sp.fill_databases()
    refresh(main)
    return acrdbs.in_use()


def cust_menu(main):
    """The Customer's lists dropdown: a tick per list (this effort), then Open the lists..."""
    from PySide6.QtWidgets import QMenu
    box = main.acr_topline
    m = QMenu(box.cust)
    off = _off(main)
    for x in _lists(main):
        name = x.get("name") or "Customer's list"
        a = m.addAction(name); a.setCheckable(True); a.setChecked(name not in off)
        a.triggered.connect(lambda on, n=name: set_list_on(main, n, on))
    if m.actions():
        m.addSeparator()
    m.addAction("Open the lists...", lambda: open_lists(main))
    box.cust.setMenu(m)
    return m


def db_menu(main):
    """The Databases dropdown: a tick per database (this PC), then Add or remove databases in Settings..."""
    import acrdbs
    from PySide6.QtWidgets import QMenu
    box = main.acr_topline
    m = QMenu(box.db)
    for key, words, on in acrdbs.entries():
        a = m.addAction(words); a.setCheckable(True); a.setChecked(on)
        a.triggered.connect(lambda on, k=key: set_db_on(main, k, on))
    m.addSeparator()
    m.addAction("Add or remove databases in Settings...", lambda: main.go("settings"))
    box.db.setMenu(m)
    return m


def add_customer(main, paths=None):
    """Add a file beside Customer's lists: one or more of the customer's own acronym lists, kept with this effort."""
    ap = main.acronym_page
    if ap.session is None:
        main.status("Open an effort first: a customer's list is kept with its effort.")
        return None
    if paths is None:
        import app_gui as A
        exts = " ".join("*" + e for e in sorted(A.CLIENT_IMAGE_EXTS))
        paths, _ = QFileDialog.getOpenFileNames(main, "Add customer acronym lists", "",
                                                f"Acronym lists (*.csv *.tsv *.txt *.xlsx *.docx *.pdf);;Pictures of a list ({exts})")
    got = ap.client_lists(add_paths=list(paths)) if paths else None
    refresh(main)
    return got


def add_database(main, path=None):
    """Add a file beside the Acronym Database: the loader Words and Terms runs, into the same file."""
    info = main.settings_page.load_master(path)
    refresh(main)
    if info:
        main.toast(f"The Acronym Database: {info['added']} new, {info['removed']} removed. Words and Terms shows it too.")
    return info


def open_lists(main):
    got = main.acronym_page.client_lists(run=not getattr(main.acronym_page, "no_dialogs", False))
    refresh(main)
    return got


class _Fit(QObject):
    """4.179.0 (DC3; open item 129 e): when the window is narrow the line says less, so the four tabs keep their room
    and none sits behind scroll arrows."""

    def __init__(self, main):
        super().__init__(main.page_tabs_box)
        self.main = main

    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.Resize:
            fit(self.main)
        return False


def fit(main):
    """The long words when the row has room for the tabs and the line, else the short ones (where each applies is in
    its tip). Returns True when the short ones show."""
    box = getattr(main, "acr_topline", None)
    if box is None or not box.isVisible():
        return None
    n_lists, n_db = getattr(box, "nums", (None, 0))
    row = main.page_tabs_box
    lay = row.layout()

    def say(short):
        if n_lists is not None:
            box.cust.setText(f"{CUST}: {n_lists[0]} of {n_lists[1]}" + ("" if short else " in use (this effort)"))
        box.db.setText(f"{DB}: {n_db[0]} of {n_db[1]}" + ("" if short else " in use (this PC)"))

    say(True)                                            # 4.324.0: the short words are the least the row asks of the window
    box.setMinimumWidth(box.sizeHint().width())
    say(False)
    m = lay.contentsMargins()
    others = sum(lay.itemAt(i).widget().sizeHint().width() + lay.spacing() for i in range(lay.count())
                 if lay.itemAt(i).widget() is not None and lay.itemAt(i).widget().isVisible()
                 and lay.itemAt(i).widget() not in (main.page_tabs, box))
    short = main.page_tabs.sizeHint().width() + box.sizeHint().width() + others + m.left() + m.right() + lay.spacing() > row.width()
    if short:
        say(True)
    return short


def _build(main):
    box = QFrame()
    h = QHBoxLayout(box); h.setContentsMargins(0, 0, D.SPACE["l"], 0); h.setSpacing(D.SPACE["s"])
    # 4.252.0 (AM2; C7, C8, C11, C36): each a dropdown with a tick per list or database; no Add a file here (customer's
    # lists come in through Documents, databases are added and removed in Settings)
    box.cust = D.button(CUST, "ghost", None, "The customer's own acronym lists for this effort: their terms are found and "
                        "their meanings come first. Tick the ones the scan uses")
    box.db = D.button(DB, "ghost", None, "The acronym databases on this PC. Tick the ones the scan runs against; add or "
                      "remove them in Settings")
    h.addWidget(box.cust)
    h.addSpacing(D.SPACE["xl"])
    h.addWidget(box.db)
    # on the tab row itself, right of the tabs: a row of its own took 30 px from every tab, and the card on Decide's
    # page then folded its meanings at a usual window height (found by the PC build, 2026-12-09)
    lay = main.page_tabs_box.layout()
    lay.insertWidget(lay.indexOf(main.page_tabs) + 2, box)
    box.fitter = _Fit(main); main.page_tabs_box.installEventFilter(box.fitter)
    return box


def refresh(main):
    box = getattr(main, "acr_topline", None)
    if box is None:
        return None
    n_lists, n_db = counts(main)
    box.cust.setVisible(n_lists is not None)
    cust_menu(main); db_menu(main)                       # AM2: the ticks as they are now
    box.nums = (n_lists, n_db)
    fit(main)                                            # 4.179.0: "in use (this effort)" and "in use (this PC)" when there is room
    return n_lists, n_db


def show(main, head):
    on = head == "acronyms" and getattr(main, "ws", None) is not None and bool(getattr(main, "_tab_keys", None))
    from . import draftreader as DRD                     # 4.176.0 (DC1): the line under the tab row; 4.234.0 (NR1): a draft not read yet is offered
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
    __import__("skqt.acrlistoffer", fromlist=["x"]).show(main, on)       # 4.312.0 (G4): the customer's list seen on Documents
    return box
