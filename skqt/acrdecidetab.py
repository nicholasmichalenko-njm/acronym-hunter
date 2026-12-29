"""Acronyms > Decide (4.169.0; NT1, NT1a and NT2 of claude/stationkeeper-acronyms-direction.md, "The Acronyms tabs,
rethought by the steps of the job").

His words, 2026-12-09 10:15 MT: "I don't think head start, our drafts, changes and the list are the right menu items."
His picks on the cards: T1 "The steps of the job", T7 "One Showing chooser", T8 "One Read again button", T23 "A sharp
split, two tabs" (Decide opens on only what is left to decide, and a decided term leaves it).

Decide is Head start and Our drafts as one tab: every find, from the customer's documents and from our drafts.
4.212.0 (AM3; his comments on the mockup, 2026-12-16: "This Decide page is purely about making decisions"): one bar,
Scan again and Next to decide (main); the term list on the left and the page on the right, a click on a term opens its
find with the card; no Showing, no pages list, no Add a file, Paste a picture or Add a term (files are added on
Documents, terms by hand on Lists). Show opens on To decide. Scan again (was Read again) reads the customer's documents
again and each volume's newest draft, keeps each draft's reading for Changes, then shows what is left to decide.

install(page) -> the bar, the list beside the page and the opening Show
go_term(page, term) -> the term's first place on the page, with the card, on the effort's page (the Acronym Finder keeps its own)
passes(page, term, d) / pages(page, pgs) -> what Showing lets through, in the list and on the page
read_again(page) -> "scan" while the customer's documents are read (the drafts follow), or the drafts' rows
Plain Qt; rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import QObject, Slot
from PySide6.QtWidgets import QCheckBox

import diag
from . import design as D
from .commandbar import CommandBar
from counted import s as _pl

EVERY, CUST, OURS = "Showing: everything", "Showing: the customer's documents", "Showing: our drafts"
VIEWS = ("On the page", "As a list")


def _from_drafts(name):
    import draftvols as DV
    return str(name or "").startswith(DV.FROM)


def _names(d):
    """The documents a find is in, by the names its places carry."""
    import acrpages as AG
    from .whereview import parse_loc
    return {parse_loc(AG.place_of(loc))[0] for loc in d.get("locations") or []}


def choice(page):
    box = getattr(page, "showing_box", None)
    return box.currentData() if box is not None else None


def passes(page, term, d):
    """Whether Showing lets this find into the list."""
    want = choice(page)
    if not want:
        return True
    if want == OURS:
        return bool(d.get("from_drafts")) or any(_from_drafts(n) for n in _names(d))
    names = _names(d)
    if want == CUST:
        return any(not _from_drafts(n) for n in names)
    return want in names


def pages(page, pgs):
    """The pages Showing lets through (On the page)."""
    want = choice(page)
    if not want:
        return pgs
    if want == OURS:
        return [p for p in pgs if _from_drafts(p["name"])]
    if want == CUST:
        return [p for p in pgs if not _from_drafts(p["name"])]
    return [p for p in pgs if p["name"] == want]


def fill_showing(page):
    """4.214.0 (DP1, his card 2026-12-17 "Decide and Lists both"): the Document chooser, All documents then each file
    and each of our drafts, with how many terms each holds (was Showing, C2)."""
    if not page.read_said.text() or page.read_said.text().startswith("Scan again reads"):
        say_reads(page)
    return docs_again(page, force=True)


def docs_again(page, force=False):
    """The chooser's documents and counts again, when the finds changed (a decision leaves them as they are)."""
    import acrpages as AG
    from . import acrdocpick as DP
    __import__("skqt.poorline", fromlist=["x"]).show(page)      # 4.373.0 (PR-2)
    box = getattr(page, "showing_box", None)
    s = page.session
    res = s.results if s is not None else {}
    key = (id(res), len(res), sum(len(d.get("locations") or ()) for d in res.values()))
    if box is None or (not force and getattr(page, "_docs_key", None) == key):
        return None
    page._docs_key = key
    try:
        more = __import__("skqt.acrdoclist", fromlist=["x"]).extras(page)     # 4.235.0 (NR2): the list's other documents
    except Exception:  # noqa: BLE001
        diag.swallowed(); more = []
    return DP.fill(box, res, [t for t, d in res.items() if AG._real(t, d)], more)


def _picked(page):
    data = choice(page)
    if str(data or "").startswith("+"):                    # 4.235.0 (NR2): read a document, or Add from Documents
        box = page.showing_box
        box.blockSignals(True); box.setCurrentIndex(0); box.blockSignals(False)
        got = __import__("skqt.acrdoclist", fromlist=["x"]).act(page, data)
        page._docs_key = None
        docs_again(page, force=True)
        return got
    from . import acrmove as MV
    MV.clear_pass(page.onpage)
    page.onpage.fill(keep=False)
    page.fill()
    diag.activity("acronym_showing")


def next_to_decide(page):
    """The main button: the next find still to decide, on the page or in the list, whichever is open."""
    from . import acrlayout as AL
    if AL.doubts(page) is not None:                          # 4.350.0 (HP-D): by the Doubtful list's order
        now = page.onpage.selected()
        t = AL.next_doubt(page, now[0]["term"] if now else None)
        return go_term(page, t) if t else None
    if page.tabs.currentIndex() == 0 or getattr(page, "one_view", False):
        return page.onpage.next_page()
    return AL.next_to_decide(page)


class _After(QObject):
    """What follows the customer's documents in Read again. A bound method of a QObject, so it runs on the window's
    thread (a bare function connected to a worker's signal runs on the worker's on Windows)."""

    def __init__(self, page):
        super().__init__(page)
        self.page = page

    @Slot(object)
    def scanned(self, _rec):
        from PySide6.QtCore import QTimer
        QTimer.singleShot(0, self.drafts)

    def drafts(self):
        only, self.page._select_after = getattr(self.page, "_select_after", None), None   # 4.187.7: Select a file's drafts
        if only is None and not getattr(self.page, "tool", False):        # 4.235.0 (NR2): the drafts on Acronyms' list
            only = __import__("skqt.acrdoclist", fromlist=["x"]).volumes(self.page)
        if only is not None and not only:
            show_left(self.page)
            return None
        return read_drafts(self.page, only)


def what_reads(page):
    """4.169.2 (his words, 2026-12-10: "read again doesn't clearly say what it is reading"): what Read again reads,
    by name: (the customer's files read last time, [(draft, its file)])."""
    import os
    import draftvols as DV
    s, fp = page.session, getattr(page.host, "draftacr_page", None)
    cust = [os.path.basename(p) for p in ((getattr(s, "last_scan", None) or {}).get("paths") or [])]
    mine = None
    if not getattr(page, "tool", False) and getattr(page.host, "ws", None) is not None:     # 4.235.0 (NR2): Acronyms' list
        from . import acrdoclist as AD
        cust, mine = [os.path.basename(p) for p in AD.paths(page)], set(AD.volumes(page))
    try:
        drafts = [(d["volume"], os.path.basename(d["file"])) for d in DV.drafts(page.host.ws, fp.M()) if d["file"]
                  and (mine is None or d["volume"] in mine)] if fp is not None else []
    except Exception:  # noqa: BLE001
        diag.swallowed(); drafts = []
    return cust, drafts


def draft_words(page):
    """4.176.0 (DC1): each draft as Documents names it, with when it was read: ["Draft 3 of Technical Volume, read today
    11:02"]. A program's documents, and a draft with no file here, are not named this way ([] then)."""
    import draftread as DRD
    fp = getattr(page.host, "draftacr_page", None)
    try:
        out = []
        for j in DRD.jobs(page.host.ws, fp.M()) if fp is not None else []:
            m = DRD.read_of(page.host.ws, j["doc"])
            out.append(DRD.name(j) + (f", read {DRD.when(m.get('at'))}" if m.get("version") == j["version"] else ", not read yet"))
        return out
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return []


def _some(names, most=2):
    return ", ".join(names[:most]) + (f" and {len(names) - most} more" if len(names) > most else "")


def reads_line(page, lead="Scan again reads"):
    """The line beside the bar, and every file by name in its tip."""
    cust, drafts = what_reads(page)
    named = draft_words(page)                             # 4.176.0 (DC1): the drafts in Documents' words
    dfiles = named if len(named) == len(drafts) else [f for _v, f in drafts]
    parts = ([f"{len(cust)} file{_pl(len(cust))} read before ({_some(cust)})"] if cust else []) + \
            (["; ".join(dfiles[:2]) + (f" and {len(dfiles) - 2} more" if len(dfiles) > 2 else "")] if drafts and dfiles is named
             else [f"{len(drafts)} draft{_pl(len(drafts))} ({_some(dfiles)})"] if drafts else ["no draft yet"])
    line = f"{lead}: " + "; ".join(parts) + "."
    tip = "\n".join(["Read before:"] + [f"  {n}" for n in cust] + ["Drafts:"] + [f"  {v}: {f}" for v, f in drafts]) if cust or drafts else ""
    return line, tip


def say_reads(page, lead="Scan again reads"):
    if page.worker is not None or getattr(page.host, "ws", None) is None:
        return None
    line, tip = reads_line(page, lead)
    page.read_said.setText(line); page.read_said.setToolTip(tip)
    return line


def reads_again(page):
    """4.313.0 (G13): the line beside the bar names the drafts as they are now, when it is up."""
    said = page.read_said.text() if getattr(page, "read_said", None) is not None else ""
    lead = "Scan again reads" if said.startswith("Scan again reads: ") else said[:len("Read at 00:00")] if said.startswith("Read at ") else ""
    return say_reads(page, lead) if lead else None


def read_drafts(page, only=None):
    """Each volume's newest draft against the list (only: those volumes); the reading is kept for Changes. Then what is
    left to decide."""
    import datetime
    fp = getattr(page.host, "draftacr_page", None)
    if fp is not None:
        fp.echo = lambda text: page.read_said.setText(f"Reading {text}")     # 4.169.2: the file being read, by name
    try:
        rows = fp.check(only=only) if fp is not None else None
    finally:
        if fp is not None:
            fp.echo = None
        if page.read_said.text().startswith("Reading "):    # a reading that failed leaves no file named as being read
            page.read_said.setText("")
    show_left(page)
    say_reads(page, f"Read at {datetime.datetime.now().strftime('%H:%M')}")
    return rows


def show_left(page):
    from . import acrlayout as AL
    if AL.current_count(page) != "To decide":
        AL.pick_count(page, "To decide")
    else:
        page.fill()
    fill_showing(page)
    return AL.current_count(page)


def read_again(page):
    """NT2 (T8): one Read again. The customer's documents read last time, again (new rules, lists and meanings apply),
    then the drafts."""
    s = page.session
    if s is None or page.worker is not None:
        return None
    diag.activity("acronym_read_again")
    if not getattr(page, "tool", False) and getattr(page.host, "ws", None) is not None:    # 4.235.0 (NR2): Scan all, the list
        from . import acrdoclist as AD
        paths, vols = AD.paths(page), AD.volumes(page)
        if paths:
            w = page.scan(paths)
            if w is not None:
                page._select_after = vols
                w.finished_ok.connect(page._after_read.scanned)
                return "scan"
            return None
        if vols:
            return read_drafts(page, vols)
        from . import programdocpick as PDP
        if PDP.on(page):
            page.host.status(PDP.NONE_YET)
            return None
        page.host.status("No document is on Acronyms' list yet. Pick one in the Document list, or Select a Document... lists what is on Documents.")
        return None
    if (s.last_scan or {}).get("paths") or (s.last_scan or {}).get("folder"):
        w = page.scan_again()
        if w is not None:
            w.finished_ok.connect(page._after_read.scanned)
            return "scan"
    return read_drafts(page)


def install(page):
    """The effort's Decide tab, over the page acrlayout built (its widgets keep their names for the tools and tests).
    4.212.0 (AM3): one view, the term list on the left and the page on the right; the bar is Scan again and Next to
    decide (his comments C2 to C6, C9, C10, C13, C14 on the mockup, 2026-12-16)."""
    bar = CommandBar(page)
    page._after_read = _After(page)
    page.b_read = bar.add("Scan again", lambda: read_again(page), "Reads the customer's documents again and each volume's "
                          "newest draft. What you decided is kept; what is new is here to decide")
    page.b_next = bar.primary("Next to decide", lambda: next_to_decide(page), "The next find still to decide")
    from . import acrfilter as FI
    page.b_filter = bar.add("Filter", lambda: FI.open_menu(page), "Show another kind of term, or one document's terms")
    __import__("skqt.suggestmeanings", fromlist=["x"]).install(page, bar)      # 4.351.0 (SM-A): a review list, when he asks
    __import__("skqt.acrkey", fromlist=["x"]).install(page, bar)      # 4.310.0: the color key, on a click
    page.decide_bar = bar
    head = page.head_w.layout()
    page.layout().insertWidget(page.layout().indexOf(page.head_w) + 1, __import__("skqt.poorline", fromlist=["x"]).line(page))   # 4.373.0
    page.bars.setVisible(False)                            # the two older bars: their buttons stay for the tools
    from . import acrdocpick as DP                         # 4.214.0 (DP1): Showing came back as the Document chooser
    page.showing_box = DP.box("Only the terms found in one document, and only its pages beside the list")
    page.showing_box.currentIndexChanged.connect(lambda _i: _picked(page))
    __import__("skqt.acrdoclist", fromlist=["x"]).menu_on(page)   # 4.236.0 (NR3): Take out of Acronyms...
    from .adaptive import FlowLayout
    from PySide6.QtWidgets import QWidget
    page.decide_row = QWidget()                            # the bar, then what Scan again reads
    row = FlowLayout(page.decide_row); row.setContentsMargins(0, 0, 0, 0); row.setSpacing(D.SPACE["m"])
    row.addWidget(bar)
    from .acrcommentsbox import box as comments_box    # 4.215.0 (CM1): comments counted only when ticked
    page.comments_box = comments_box(lambda: page, lambda: read_again(page))
    page.read_said = D.label("", "muted", wrap=False)      # 4.169.2: what Scan again reads, and the file being read
    row.addWidget(page.read_said)
    bar.main_to(row)                                       # 4.309.0: Next to decide ends the row
    head.insertWidget(1, page.decide_row, 8)
    page.tabs.setVisible(False)                            # C5: no On the page / As a list switch
    page.one_view = True                                   # acrtabs keeps the page (index 0) in view
    page.onpage.doc_pick.setVisible(False)
    page.show_not_box = QCheckBox("Show Not a term")       # was in On the page's More
    page.show_not_box.setToolTip("Also box the finds you called Not a term or left out (an exclusion list, an ordinary word), in gray")
    page.show_not_box.toggled.connect(lambda on: page.onpage.set_show_not(on))
    __import__("skqt.acrviewkeep", fromlist=["x"]).install(page)   # 4.187.7: his zoom and place, or each find centered
    for b in FI.ticks(page):                               # 4.310.0: in Filter; the boxes hold what is ticked, unseen
        b.setParent(page); b.setVisible(False)
    _together(page)
    from . import acrwords as W
    page.f_status.blockSignals(True)
    page.f_status.setCurrentText(W.shown("To decide"))    # NT1a (T23): Decide opens on what is left to decide
    page.f_status.blockSignals(False)
    page.empty.hide()
    from . import acrselect as SL                          # 4.187.7 (his words, 2026-12-14 10:55 MT): select a file
    page.empty = D.EmptyState("Nothing to decide yet", "Select the effort's documents to read: the customer's, our "
                              "drafts or any other. Every acronym, abbreviation, unit and symbol found comes here to "
                              "decide. Files are added on Documents.", "Select a Document...", lambda: SL.choose(page))
    page.layout().addWidget(page.empty)
    return bar


DECIDE_COLS = (0, 2)             # Term, Count (Found in reads Customer, Internal or Both; right-click a heading for it)


def _together(page):
    """C5 (his words, 2026-12-16 18:05 MT): "Put both of these on the page at the same time so users can view on the page
    and see the list. clicking on items in the list can navigate them to it on the page automatically." The term list
    (its Show over it; the type key is the page's) on the left, the page on the right, a bar between them to drag; the pages list,
    its document chooser and the hint under the page go (C13, C14)."""
    from PySide6.QtWidgets import QVBoxLayout, QWidget
    from . import colpick as CP
    op = page.onpage
    left = op.layout().itemAt(0).layout()                  # the pages list's column: kept, unseen, in a hidden holder (its
    op.pages_col = QWidget(op); op.pages_col.setVisible(False)   # count shows itself again after each decision)
    QVBoxLayout(op.pages_col)
    while left.count():
        it = left.takeAt(0)
        if it.widget() is not None:
            op.pages_col.layout().addWidget(it.widget())
    op.hint.setVisible(False)
    page.decide_list = QWidget()
    lv = QVBoxLayout(page.decide_list); lv.setContentsMargins(0, 0, 0, 0); lv.setSpacing(D.SPACE["s"])
    from . import acrdocpick as DP
    page.filter_hold = QWidget(page.decide_list); page.filter_hold.setVisible(False)    # 4.292.0: both choosers are on the
    hv = QVBoxLayout(page.filter_hold)                     # bar's Filter button now (acrfilter); kept, unseen, as its state
    hv.addWidget(DP.row(page.showing_box))
    for wd in (page.show_box, page.showing):
        page.counts_row.removeWidget(wd)
    hv.addWidget(page.show_box)
    page.showing.setWordWrap(True)
    lv.addWidget(page.showing)                             # seen only when nothing is left to decide
    lv.addWidget(page.table, 1)
    __import__("skqt.acrordinaryui", fromlist=["x"]).install(page)      # 4.365.0 (OG-A): the last row of the Term List
    page.table.setMinimumWidth(DP.LIST_MIN)
    page.table.col_name, page.table.col_usual = "decide_terms", list(DECIDE_COLS)
    saved = CP._saved("decide_terms")
    CP.apply(page.table, sorted(saved) if saved else list(DECIDE_COLS), room=0)   # 4.309.0: Term takes the room, not Count
    try:
        page.table.itemSelectionChanged.disconnect(page.show_detail)   # the list's own card is not shown: the page's is
    except (RuntimeError, TypeError):
        diag.swallowed()
    page.table.cellClicked.connect(lambda r, _c: go_row(page, r))
    page.table.currentCellChanged.connect(lambda r, _c, _r0, _c0: go_row(page, r) if page.table.hasFocus() else None)
    page.decide_split = DP.ListSplit()
    page.decide_split.setHandleWidth(8); page.decide_split.setChildrenCollapsible(False)
    stack = page.tab_stack
    stack.removeWidget(op)
    page.decide_split.addWidget(page.decide_list); page.decide_split.addWidget(op)
    page.decide_split.setStretchFactor(1, 1)
    page.decide_split.setSizes([DP.list_width(), 1000])   # 4.214.0 (DP1): kept as dragged; 4.364.0 (I1): opens at 320
    DP.keep_width(page.decide_split)
    op.margin_follow = __import__("skqt.acrmargin", fromlist=["x"]).Follow(op)    # 4.292.0: the card follows the page's width
    op.setVisible(True)                                    # the stack had hidden it while As a list showed
    page.decide_view = QWidget()                           # 4.292.0 (his words 2026-12-21 19:35 MT: "The legend also seems to
    dv = QVBoxLayout(page.decide_view); dv.setContentsMargins(0, 0, 0, 0); dv.setSpacing(D.SPACE["s"])   # get stuck with the
    dv.addWidget(page.decide_split, 1)                     # bar ... I think it needs to be above this space"); 4.310.0: on Key
    stack.insertWidget(0, page.decide_view)
    stack.setCurrentIndex(0)
    __import__("skqt.partnames", fromlist=["x"]).decide(page)   # PN-A (4.291.0): the parts name themselves in their hovers


def go_row(page, r):
    if 0 <= r < len(page.terms):
        return go_term(page, page.terms[r])
    return None


def go_term(page, term):
    """A term from the list: the first place it was found, on the page, its finds selected and the card open."""
    if getattr(page, "_going", False):
        return None
    page._going = True
    try:
        got = page.onpage.show_term(term)
    finally:
        page._going = False
    if got is None:
        page.read_said.setText(f"{term} has no place to show: it was added by hand or found only in a file not read now.")
    diag.activity("acronym_decide_term_clicked")
    return got
