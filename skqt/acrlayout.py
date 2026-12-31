"""Acronyms on the page (3.92.0; claude/stationkeeper-acronyms-on-the-page-3.92.md): the page in three panes. The terms on
the left (filters as counts you click), the customer's page in the middle where the term was found (the found view, made
large), the card on the right; a line from the words that spell the term out to the definition picked, through the
gutter. One command bar: Next to decide, Add a term, In our drafts, More (every scan and tool), Export. Keys on the card:
1 to 4 pick a definition, Enter adds to the list, X says Not a term. The card says when a find sits inside a longer term
(DC in DC-RVM), shows where the term goes (the A to Z rows of the Acronyms table) and its sources over the effort.
acrpage holds the rules. Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QAbstractButton, QDialog, QDialogButtonBox, QFrame, QHBoxLayout, QLineEdit, QPushButton,
                               QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

import acrdoubt as DB
import acrpage as P
import app_gui as A
import diag
from . import acrwords as W
from . import design as D
from .adaptive import FlowLayout
from .commandbar import CommandBar
from .splitlines import SplitView
from counted import s as _pl

KEEP_COLS = (0, 5, 6)                       # Term, Status, Definition; the rest stay in Export and Details
SAYS = {"To decide": "To decide", "In the list": "Added to effort list", "Not a term": "Not a term"}     # 4.26.1: what the chips read (the filters keep their saved words)
LIST_COLS = (0, 2, 6)   # 4.168.4 (14:49 MT: "the term and it's decided definition should be in that list"): Term, Count, Definition
                                   # since clicking on it takes the user to the place where it is used"); right-click a heading
                                   # for Status and Definition
DBDIFF = "Meanings not in the Acronym Database"      # QF5 (4.149.0): the Finder's Show (The list has the same in an effort)                       # 4.26.1: Term, Status, Definition, with the page beside them (was five columns, no page)


def install(page):
    """Rearranges the page built by AcronymPage.__init__ (its widgets and their names stay, for the tools and tests)."""
    v = page.layout()
    page.list_w = QWidget()                                # 3.93.0: The list, one of two tabs
    lv = QVBoxLayout(page.list_w); lv.setContentsMargins(0, 0, 0, 0); lv.setSpacing(D.SPACE["m"])
    # the bar
    bar = CommandBar(page)
    page.bar = bar
    # 4.23.0 (Nicholas 2026-11-12 13:51): Add a term is the main button; Next to decide is gone (both decisions move to
    # the next term by themselves); In our drafts and the report are in More
    # 4.23.2: a file handed over (a deliverable, a draft) is scanned from the bar, not from More
    # 4.142.0 (TP1; Nicholas 2026-12-06 23:01 MT: "too many options ... Scan files (why?) ... a lot of items in More"):
    # the bar serves deciding: Add a term (main) and Scan again. (4.234.0: nothing is scanned as it arrives.) So a
    # file from anywhere else is Scan another file... in More; export lives on The list (one home); the tabs are tabs
    page.b_addterm = bar.primary("Add a term", lambda: __import__("skqt.acrextras", fromlist=["x"]).add_term(page),
                                 "A term the scan did not find: select its words on the page, or type it")
    page.b_againbar = bar.add("Scan again", lambda: page.b_again.click(), "Read the same files again: new choices, rules "
                              "and definitions apply")
    # QF3 (4.147.0; Nicholas 2026-12-07 07:22 MT: "I also just don't want a 'More' menu"): five on the bar, none in More.
    # Scan the library..., Why is a term missing? (with the answer key) and Open in its own window are gone from the page
    page.b_scanfiles = bar.add("Scan another file...", lambda: page.pick_files(), "A file that is not in Documents: a "
                               "deliverable handed to you, a draft, pictures, PDFs. Read with the files already read")
    page.b_pastebar = bar.add(page.b_paste.text(), page.b_paste.click, page.b_paste.toolTip())
    page.b_custbar = bar.add("Customer's lists...", lambda: page.client_lists(), "The customer's own acronym lists: "
                             "their terms are found and their meanings come first")
    for b in (page.b_cust, page.b_files, page.b_lib, page.b_again, page.b_paste, page.b_window):
        b.setVisible(False)
    # the old rows of buttons and filters: hidden, still there for the tools
    for i in range(v.count()):
        it = v.itemAt(i)
        lay = it.layout() if it is not None else None
        if lay is not None and lay is not v:
            for k in range(lay.count()):
                w = lay.itemAt(k).widget()
                if w is not None and w not in (page.progress, page.b_cancel, page.f_search, page.showing):
                    w.setVisible(False)
    page.where.setVisible(False)                           # the page's title says what it is
    from . import acrtabs as TB
    TB.install(page, v)                                    # 3.93.0: On the page and The list
    # the filters as counts
    page.counts_row = FlowLayout(); page.counts_row.setSpacing(D.SPACE["s"])
    page.count_btns = {}
    chip = lambda t: (f"QPushButton{{border:1px solid {t['border_strong']};border-radius:12px;padding:3px 10px;background:{t['surface']};color:{t['text']}}}"   # noqa: E731
                      f"QPushButton:checked{{border:2px solid {t['accent']};background:{t['accent_soft']};color:{t['accent']};font-weight:600}}")
    for name in P.COUNTS:
        b = QPushButton(name); b.setCheckable(True); b.setObjectName("chip"); D.themed(b, chip)
        b.clicked.connect(lambda _c=False, n=name: pick_count(page, n))
        page.counts_row.addWidget(b); page.count_btns[name] = b
        b.setVisible(False)                                # 4.140.0 (OL1): one list, sorted by Status; the filters are in More
    import acrlater as LT                                  # 4.56.0 (UX decisions 107, 108): a filter for each reason on Later
    page.f_status.addItems(list(LT.FILTERS))
    for k, _w, _c in sorted(LT.REASONS, key=lambda r: r[0] != "author"):
        name = LT.filter_name(k)
        b = QPushButton(name); b.setCheckable(True); b.setObjectName("chip"); D.themed(b, chip)
        b.clicked.connect(lambda _c=False, n=name: pick_count(page, n))
        page.counts_row.addWidget(b); page.count_btns[name] = b
    from PySide6.QtWidgets import QComboBox                # 4.142.0 (TP1): the filters are one Show list beside the search
    page.show_box = QComboBox(); page.show_box.setToolTip("Show every term, or only one kind")
    page.show_box.addItem("Show: every term", None)
    for name in P.COUNTS:
        page.show_box.addItem(f"Show: {W.shown(name)}", name)
    page.show_box.activated.connect(lambda i: show(page, page.show_box.itemData(i)))
    from . import findrules as FR                          # QF4 (4.148.0): opened from Show, not from a bar
    page.show_box.addItem(f"Show: {DOUBT}", DOUBT)        # 4.350.0 (HP-D): the terms with a place held, hardest first
    page.show_box.addItem(f"Show: {ASKED}", ASKED)        # 4.356.0 (D58, 16): marked for its author, a meaning or not
    page.show_box.addItem(f"Show: {CAPS}", CAPS)          # SF9 (4.167.4): ordinary words in capitals, to mark at once
    page.show_box.addItem(f"Show: {LEFT}", LEFT)          # 4.168.2 (LO2): the terms left out always, in place
    page.show_box.addItem(f"Show: {FR.SHOW}", FR.SHOW)
    page.counts_row.addWidget(page.show_box)
    from . import acrtag as TG                             # 4.168.3 (VS1): the type tag before each term, hollow until defined
    page.table.setItemDelegateForColumn(0, TG.TermTags(TG.of_find(lambda: page.session), page.table))
    page.sort_col, page.sort_desc = 5, False               # 4.140.0 (OL1): the one list opens sorted by Status, To decide first
    page.table.horizontalHeader().setSortIndicator(5, Qt.AscendingOrder)
    page.counts_row.addWidget(page.f_search)
    page.f_search.setVisible(True); page.f_search.setMinimumWidth(200)
    __import__("skqt.acrseekui", fromlist=["x"]).install(page, page.counts_row)      # 4.168.3 (SR1): Search the documents
    page.counts_row.addWidget(page.showing)                # 3.93.0: in The list, with its filters
    lv.addLayout(page.counts_row)
    lv.addWidget(page.bulk)
    # three panes: the terms, the page, the card
    split = page.card_area.parentWidget()
    if isinstance(split, QSplitter):
        page.mid = QWidget(); page.mid_box = QVBoxLayout(page.mid); page.mid_box.setContentsMargins(D.SPACE["m"], 0, 0, 0)   # 4.30.7: room beside the list
        page.mid_hint = D.label("Select a term: the customer's page where it was found shows here.", "muted")
        page.mid_box.addWidget(page.mid_hint)
        page.decide = SplitView(page.mid, page.card_area, links=lambda: links(page))
        page.decide.layout().setStretch(0, 3); page.decide.layout().setStretch(2, 2)
        split.addWidget(page.decide)
        split.setSizes([300, 1200])
        lv.addWidget(split, 1)
        page.list_only = False                             # 4.26.1 (Nicholas's recording 05:00): the page shows beside the
        split.setSizes([760, 740])                         # list in Everything found too (3.93.0 hid it there)
        page.split = split
    page.table.setMinimumWidth(240)
    from . import colpick as CP                            # SF12 (4.167.4): right-click a heading to hide or show columns
    CP.install(page.table, "headstart_terms2", LIST_COLS)   # SF18 (4.168.1): the candidate only (a new name: it opens so)
    page.table.horizontalHeader().setStretchLastSection(True)
    page.table.setWordWrap(True)
    if getattr(page, "split", None) is not None:           # SF18 ("needs to be able to expand so we can see the whole thing"):
        page.split.setHandleWidth(8); page.split.setChildrenCollapsible(False)    # drag the bar between them to widen
    page.card_area.verticalScrollBar().valueChanged.connect(lambda _v: refresh_line(page))
    # keys on the card
    page.keys = []                                         # 4.281.0: 1 to 4 and X only once set in Settings (acrkeys)
    page.keys.append(_key(page, Qt.Key_Return, lambda: add_current(page)))
    page.keys.append(_key(page, Qt.Key_Enter, lambda: add_current(page)))
    page.pick = None                                       # the suggestion picked with a key or a click (its number)


def _key(page, seq, fn):
    sc = QShortcut(QKeySequence(seq), page.list_w)         # 3.93.0: The list's keys; On the page has its own
    sc.setContext(Qt.WidgetWithChildrenShortcut)
    sc.activated.connect(lambda: None if _typing() else fn())
    return sc


def _typing():
    from PySide6.QtWidgets import QApplication, QTextEdit
    w = QApplication.focusWidget()
    return isinstance(w, (QLineEdit, QTextEdit)) and not getattr(w, "isReadOnly", lambda: False)()


# ------------------------------------------------------------------ the counts
def kind_of(d):
    return "excluded" if d.get("excluded") else A.status_kind(d.get("status", ""))


def by_document(s):
    """{a document's name on Decide: [its terms still to decide, its terms]} (4.302.0, BD-C), for the board."""
    from . import acrdocpick as DP
    out, held = {}, DB.by_name(s)                          # 4.348.0 (HP-A): a term held in a document is to decide there
    for t, d in s.results.items():
        left = P.passes(d, "To decide", kind_of(d))
        for name in DP.docs_of(d):
            n = out.setdefault(name, [0, 0])
            n[0] += bool(left or t in held.get(name, ())); n[1] += 1
    return out


def fill_counts(page):
    s = page.session
    c = P.count_of(s.results, kind_of) if s else {k: 0 for k in P.COUNTS}
    import acrlater as LT                                  # 4.56.0: a term marked Later is not to decide; counted by reason
    mk = LT.marks(s) if s else {}
    c["To decide"] += len(DB.terms(s)) if s else 0         # 4.348.0 (HP-A): on the list, with a place still to decide
    c[DOUBT] = len(DB.terms(s)) if s else 0
    undecided = c["To decide"]                             # one marked Later is still not decided
    c["To decide"] -= sum(1 for t in mk if P.passes(s.results[t], "To decide", kind_of(s.results[t]))
                          and not (s.results[t].get("plural_of") or s.results[t].get("form_of") or s.results[t].get("part_of")))
    by = LT.counts(s) if s else {}
    for name, k in LT.FILTERS.items():
        c[name] = by.get(k, 0)
        if name in page.count_btns:
            page.count_btns[name].setVisible(False)        # 4.140.0 (OL1): For later is a Status in the one list
    page._counts = c
    __import__("skqt.acrtabcount", fromlist=["x"]).refresh(getattr(page, "host", None), {"acronyms": c["To decide"]})   # 4.179.0 (DC3): Decide (14)
    fl = getattr(getattr(page, "host", None), "finish_line", None)
    if fl is not None and page is getattr(page.host, "acronym_page", None):   # 4.299.0 (BD-B): Every find is decided
        fl.decided(undecided, len(s.results) if s else 0, lambda: by_document(s))
    want = current_count(page)
    for name, b in page.count_btns.items():
        b.setText(f"{SAYS.get(name, name)} {c[name]}")
        b.setChecked(name == want)
    box = getattr(page, "show_box", None)
    if box is not None:                                    # 4.142.0 (TP1): each kind with its count; the one shown picked
        box.blockSignals(True)
        for i in range(1, box.count()):
            name = box.itemData(i)
            if name in c:                                  # QF4: the last entry opens a window and has no count
                box.setItemText(i, f"Show: {W.shown(name)} ({c[name]})")
        box.setCurrentIndex(max(0, box.findData(want)) if want else 0)
        if getattr(page, "only", None) is not None and box.findData(DBDIFF) >= 0:
            box.setCurrentIndex(box.findData(DBDIFF))
        box.blockSignals(False)
    from . import acrtabs as TB
    TB.after_fill(page)                                    # 3.93.0: the tabs, and the page drawn again
    return c


CAPS = "Ordinary words in capitals"
DOUBT = "Doubtful"                                      # 4.350.0 (HP-D; his card 2026-12-24: "A Doubtful filter, hardest first")
ASKED = "Author review"
LEFT = "Excluded"                                       # 4.192.0 (EL3, design 4): was Left out always


def excluded_terms(s):
    """4.192.0 (EL3, design 4; his card EX5): every find an exclusion list leaves out: the shared workbook (either tab,
    a Terminology word recorded excluded too) and the effort's own list."""
    if s is None:
        return []
    out = []
    for t, d in s.results.items():
        if d.get("plural_of") or d.get("form_of") or d.get("part_of"):
            continue
        if d.get("skipped_always") or d.get("excluded_here") or d.get("excluded_listed"):
            out.append(t)
    return out


def for_author(page):
    """4.356.0 (D58, 16): every term marked for its author: still to decide with no meaning yet, or on the list."""
    import acrlater as LT, acrreview as AR
    s = page.session
    if s is None:
        return []
    ws = __import__("skqt.programdocpick", fromlist=["x"]).ws_of(page.host)
    asked = LT.asked(s) | set(AR.marked(ws))
    return [t for t in s.results if t in asked]


def caps_words(page):
    """SF9 (4.167.4; his words 2026-12-08: "some text is just all capital letters. I need to be able to identify these"):
    the terms still to decide that are an ordinary word written in capitals (DESIGN, WARNING, OVERVIEW)."""
    import acrpages as AG, draftvols as DV
    s = page.session
    if s is None:
        return []
    return [t for t, d in s.results.items() if DV.plain_word(t) and AG.state_of(d) == "decide"]


def doubts(page):
    """{term: (its order, how sure, why)} while Doubtful is shown, else None."""
    on = getattr(page, "only", None) is not None and getattr(page, "only_name", None) == DOUBT and page.session is not None
    if not on:
        return None
    got = DB.hardest(page.session)
    page._doubt_was = dict(getattr(page, "_doubt_was", {}), **got)      # one answered keeps its place, for what comes next
    return got


def doubt_cols(page, on):
    """While Doubtful is shown the list is Term and Why; then the columns he keeps come back."""
    if not hasattr(page.table, "col_usual") or on == getattr(page, "_doubt_cols", False):
        return
    from . import colpick as CP
    page._doubt_cols = on
    page.table.horizontalHeaderItem(5).setText("Why" if on else "Status")
    keep = CP._saved(page.table.col_name)
    CP.apply(page.table, [0, 5] if on else sorted(keep) if keep else list(page.table.col_usual), room=5 if on else 0)
    if on:
        page.table.setColumnWidth(0, 150)


def doubt_rows(page):
    """4.378.0 (D48, 6): while Doubtful is shown each row is as tall as its reason, which was cut off in a narrower window."""
    on, was = getattr(page, "_doubt_cols", False), getattr(page, "_doubt_tall", None)
    if was is None:
        from PySide6.QtCore import QTimer
        page._doubt_soon = QTimer(page, singleShot=True, interval=0, timeout=lambda: doubt_rows(page))
        page.table.horizontalHeader().sectionResized.connect(lambda *_a: page._doubt_soon.start() if getattr(page, "_doubt_cols", False) else None)
    if on:
        page.table.resizeRowsToContents()
    elif was:
        for i in range(page.table.rowCount()):
            page.table.setRowHeight(i, page.table.verticalHeader().defaultSectionSize())
    page._doubt_tall = on


def next_doubt(page, after=None):
    """The next term in doubt, down the list from the term given (answered or not) and round to its top. A place skipped
    waits. None when none is left."""
    import acrskiphere as SH
    s, why = page.session, doubts(page) or {}
    gone = SH.pairs(s)
    order = lambda t: (why.get(t) or page._doubt_was.get(t) or (-1,), t.casefold())     # noqa: E731
    left = sorted({t for k, t in DB.holds(s) if t in why and (k, t) not in gone}, key=order)
    return next((t for t in left if after is not None and order(t) > order(after)), left[0] if left else None)


def showing_line(page):
    """4.140.0 (OL1): one line over the one list: how many are left to decide, and how many it shows."""
    s = page.session
    c = getattr(page, "_counts", None) or P.count_of(s.results, kind_of)
    left = c.get("To decide", 0)
    shown = len(page.terms)
    if doubts(page) == {}:
        return f"Nothing left in doubt; {left} to decide"
    total = sum(1 for d in s.results.values() if not (d.get("plural_of") or d.get("form_of") or d.get("part_of")))
    from . import acrordinaryui as OU
    rest, words = OU.split(page, left)                     # 4.365.0 (OG-A): two counts, each named
    line = f"{left} to decide of {total}" if left else f"Nothing left to decide of {total}"
    if words:
        line = (f"{rest} to decide and {OU.words(words)}" if rest else f"Nothing left but {OU.words(words)}") + f" of {total}"
    return line + \
        ("" if shown >= total else f"; showing {shown}")


def current_count(page):
    if page.f_pics.isChecked():
        return "On pictures"
    st = W.key(page.f_status.currentText())
    return st if st in P.COUNTS or st in __import__("acrlater").FILTERS else None


def pick_count(page, name):
    """A count clicked: its filter (clicked again: every term)."""
    on = current_count(page) != name
    page.f_pics.blockSignals(True); page.f_status.blockSignals(True)
    page.f_pics.setChecked(on and name == "On pictures")
    page.f_status.setCurrentText(W.shown(name) if on and name != "On pictures" else page.f_status.itemText(0))
    page.f_pics.blockSignals(False); page.f_status.blockSignals(False)
    page.fill()
    return current_count(page)


def show(page, name):
    """4.142.0 (TP1): the Show list: one kind of term, or every term (None). QF4: its last entry opens Skipped and
    corrected terms, and the list keeps what it showed."""
    from . import findrules as FR
    if name == LEFT:                                       # 4.168.2 (LO2; his answer T18): no new tab, a Show choice
        res = page.session.results if page.session is not None else {}
        __import__("acrskip").apply(res)                   # one left out from another page since the last scan
        __import__("acrskip").apply_effort(res, __import__("exclusionlists").effort_book(page.session))
        page.only, page.only_name = set(excluded_terms(page.session)), LEFT       # 4.192.0 (EL3): both lists, every tab
        page.fill()
        return sorted(page.only)
    if name == CAPS:                                       # SF9: still to decide, an ordinary word in capitals
        page.only, page.only_name = set(caps_words(page)), CAPS
        page.fill()
        return sorted(page.only)
    if name == ASKED:
        page.only, page.only_name = set(for_author(page)), ASKED
        page.f_status.blockSignals(True); page.f_status.setCurrentIndex(0); page.f_status.blockSignals(False)   # to decide or on the list
        page.fill()
        return sorted(page.only)
    if name == DOUBT:                                      # HP-D: its rows are worked out as it fills, so one answered leaves
        page.only, page.only_name = set(), DOUBT
        if current_count(page) != "To decide":
            pick_count(page, "To decide")
        page.sort_col, page.sort_desc = 5, False
        page.table.horizontalHeader().setSortIndicator(5, Qt.AscendingOrder)
        page.fill()
        return list(page.terms)
    if name == DBDIFF:                                     # QF5 (4.149.0): the Finder's Show; Add to the Acronym Database on the row
        page.only, page.only_name = set(__import__("skqt.acrdbcheck", fromlist=["x"]).differs(page)), DBDIFF
        page.fill()
        return sorted(page.only)
    if getattr(page, "only", None) is not None:
        page.only = None
        if name is None:
            page.fill()
            return None
    if name == FR.SHOW:
        cur = current_count(page)
        page.show_box.setCurrentIndex(max(0, page.show_box.findData(cur)) if cur else 0)
        return FR.window(page, run=not getattr(page, "no_dialogs", False))
    if name is None:
        return pick_count(page, current_count(page)) if current_count(page) else None
    return pick_count(page, name) if current_count(page) != name else name


def next_to_decide(page):
    s = page.session
    if s is None:
        return None
    if current_count(page) != "To decide":
        pick_count(page, "To decide")
    cur = page.current()
    order = page.terms
    k, held = order.index(cur) + 1 if cur in order else 0, DB.terms(s)
    for t in order[k:] + order[:k]:
        if t in held or P.passes(s.results[t], "To decide", kind_of(s.results[t])):
            page.select(t)
            return t
    page.host.toast("Nothing left to decide.")
    return None


# ------------------------------------------------------------------ keys
def pick_suggestion(page, k):
    rows = getattr(page, "suggest_rows", []) or []
    t = page.current()
    if t is None or not (1 <= k <= len(rows)):
        return None
    page.pick = k
    page.typed.setText(rows[k - 1]["definition"])
    mark_pick(page)
    refresh_line(page)
    return rows[k - 1]["definition"]


def take(page, t, definition):
    """4.129.1: Use this on a suggestion adds the term to the effort list with that meaning, and the card moves on.
    It set a choice before (Classic's Apply Choice) that the card never showed and Add to effort list never read, so
    nothing seemed to happen (Nicholas 2026-12-06 20:29 MT: "I click on use this or the whole card for the suggestion").
    A click on the suggestion itself does the same (20:32 MT: "Doing so should also auto advance to the next one"), and
    the message says plainly which meaning went in, since the card it was on is gone once the page moves on."""
    msg = page.add([t], definition)
    d = page.session.results.get(t, {}) if page.session is not None else {}
    if d.get("effort") == "In the list":
        nxt = page.current()
        page.host.toast(f"{t} added to the effort list as: {definition}." + (f" Next: {nxt}." if nxt and nxt != t else ""))
    return msg


def add_current(page):
    t = page.current()
    if t is None:
        return None
    dfn = page.typed.text().strip() or None
    page.add([t], dfn)                                     # 4.23.0: the page moves to the next term itself
    return page.current() or t


def not_term_current(page):
    t = page.current()
    if t is None:
        return None
    page.set_status([t], "Not a term")                     # 4.23.0: the page moves to the next term itself
    return t


def mark_pick(page):
    for k, w in enumerate(getattr(page, "suggest_widgets", []) or [], 1):
        w.setProperty("picked", k == page.pick)
        w.setStyleSheet(f"QFrame#sugg{{border:2px solid {D.tokens()['ok']};border-radius:6px}}" if k == page.pick else
                        f"QFrame#sugg{{border:1px solid {D.tokens()['border']};border-radius:6px}}")


# ------------------------------------------------------------------ the line from the spelled-out words
def spelled_rect(page):
    """Where the picked definition's words are in the passage shown in the middle, in the middle pane's coordinates."""
    wv = getattr(page, "where_view", None)
    rows = getattr(page, "suggest_rows", []) or []
    if wv is None or not rows or wv.stack.currentWidget() is not wv.text:
        return None
    want = rows[(page.pick or 1) - 1]["definition"]
    doc = wv.text.document()
    cur = doc.find(want)
    if cur.isNull():
        return None
    r = wv.text.cursorRect(cur)
    tl = wv.text.viewport().mapTo(page.mid, r.topLeft())
    return QRect(tl, r.size())


def pick_rect(page):
    ws = getattr(page, "suggest_widgets", []) or []
    k = (page.pick or 1) - 1
    if not (0 <= k < len(ws)):
        return None
    w = ws[k]
    tl = w.mapTo(page.card_area.viewport(), w.rect().topLeft())
    return QRect(tl, w.size())


def links(page):
    """4.23.1: the line is drawn on every paint, and the card it joins is rebuilt at each selection, so a paint can
    come while the page view or a suggestion it knew is gone (Qt: the object is already deleted). No line then; before,
    that error came on every paint (51 times in one session's events, in the Finder)."""
    try:
        a, b = spelled_rect(page), pick_rect(page)
    except RuntimeError:
        return []
    return [(a, b)] if a is not None and b is not None else []


def refresh_line(page):
    if getattr(page, "decide", None) is not None:
        page.decide.refresh()


# ------------------------------------------------------------------ the card's new parts
def card_more(page, t):
    """After the card is built: the suggestions as rows you can key, a longer term, the sources. 4.134.0 (W0, his word
    2026-12-06 21:09 MT): Where it goes is off the card; Found in on The list says which volumes use a term."""
    s = page.session
    d = s.results.get(t, {})
    body = page.body
    page.suggest_widgets = []
    page.pick = None
    rows = getattr(page, "suggest_rows", []) or []
    if rows:                                                  # the same suggestions, framed so the line can find them
        box = QVBoxLayout(); box.setSpacing(4)
        for k, x in enumerate(rows[:4], 1):
            f = QFrame(); f.setObjectName("sugg")
            h = QHBoxLayout(f); h.setContentsMargins(8, 4, 8, 4)
            h.addWidget(D.label(f"<b>{k}</b>", None, wrap=False))
            tone = D.tokens()["cust"] if x.get("customer") else "gray"        # 4.151.0 (CL1): the customer's list, its color
            h.addWidget(D.label(f"<b>{x['definition']}</b><br><span style='color:{tone}'>"
                                + (x["why"] if x.get("customer") else f"{x['source']}: {x['why']}") + "</span>"), 1)
            if x.get("customer"):
                f.setStyleSheet(f"QFrame#sugg {{ border-left: 4px solid {tone}; }}")
            h.addWidget(D.button("Use this", "ghost", lambda _=False, x=x: take(page, t, x["definition"]),
                                 "Add the term to the effort list with this meaning"))    # 4.30.7: listed once
            f.setCursor(Qt.PointingHandCursor)                # 4.129.1: a click on the suggestion takes it, as Use this
            f.setToolTip("Click to add the term to the effort list with this meaning")
            f.mousePressEvent = lambda e, x=x: take(page, t, x["definition"])
            box.addWidget(f)
            page.suggest_widgets.append(f)
        body.insertLayout(1, box)
        page.pick = 1
        mark_pick(page)
    lg = P.longer(s.results, t)
    if lg and not d.get("part_of"):
        r = QHBoxLayout(); r.setSpacing(D.SPACE["s"])
        r.addWidget(D.label(f"Part of a longer term? Here {t} is inside <b>{lg['whole']}</b> in {lg['shared']} of {lg['places']} "
                            f"place{_pl(lg['places'])}.", None), 1)
        r.addWidget(D.button(f"Use {lg['whole']}, one term", None, lambda: use_whole(page, t, lg["whole"])))
        body.insertLayout(0, r)
        page.longer_line = lg
    else:
        page.longer_line = None
    sr = QHBoxLayout()
    if getattr(page, "list_only", False) and d.get("locations"):           # 3.93.0: the page is the other tab
        page.b_onpage = D.button("Show on the page", None, lambda: page.show_on_page(t),
                                 "The first page the term is on, with its finds selected")
        sr.addWidget(page.b_onpage)
    sr.addStretch(1)                                          # 4.30.7: Sources and timeline... is under More
    body.insertLayout(body.count() - 1, sr)
    if page.where_view is not None and getattr(page, "mid_box", None) is not None:
        page.where_view.text.verticalScrollBar().valueChanged.connect(lambda _v: refresh_line(page))
    refresh_line(page)


def use_whole(page, part, whole):
    import acrparts as AP
    ok = AP.set_part(page.session, part, whole)
    if ok:
        diag.activity("acronym_longer_used")
        page.fill()
        page.select(whole) or page.select(part)
    return ok


def list_entries(s):
    return DB.entries(s, [(t, _real(d.get("list_definition") or d.get("selected_definition"))) for t, d in s.results.items()
            if d.get("effort") in ("In the list", "Written out")])     # 4.348.0: DB.entries_for; 4.211.1 (UO-B): a written-out term is still looked for


def first_use_terms(s):
    """4.150.0 (FU0): the listed terms held to first use: Type Acronym only (his words, 2026-12-07: "acronyms only").
    A term with no type yet counts as an acronym (an unknown find defaults to Acronym)."""
    import acrpages as AP
    rows = getattr(getattr(s, "effort", None), "rows", {}) or {}
    out = set()
    for t, _d in list_entries(s):
        kind = AP.type_of(s.results.get(t) or {}) or str((rows.get(t) or {}).get("Type", "") or "")
        if kind.replace(" (Candidate)", "") in ("", "Acronym"):
            out.add(t)
    return out


def _real(dfn):
    """A definition, or "" for the scan's placeholders ([Not in Database ...])."""
    dfn = " ".join(str(dfn or "").split())
    return "" if dfn.startswith("[") else dfn


# ------------------------------------------------------------------ sources and the timeline
def sources_window(page, t, run=True):
    s = page.session
    d = s.results.get(t, {})
    dlg = QDialog(page); dlg.setWindowTitle(f"{t}: where its meaning comes from")
    v = QVBoxLayout(dlg)
    rows = P.sources(d)
    tab = QTableWidget(len(rows), 3); tab.setHorizontalHeaderLabels(["Source", "What it says", "Against yours"])
    tab.verticalHeader().setVisible(False); tab.setEditTriggers(QTableWidget.NoEditTriggers)
    tab.horizontalHeader().setStretchLastSection(True)
    for i, r in enumerate(rows):
        for c, k in enumerate(("source", "says", "against")):
            it = QTableWidgetItem(r[k] + (": " + ", ".join(r["lists"]) if k == "source" and r.get("lists") else ""))
            if r.get("lists"):                                   # 4.151.0 (CL1): the customer's list in its color
                it.setForeground(D.color("cust"))
            tab.setItem(i, c, it)
    tab.resizeColumnsToContents()
    v.addWidget(tab)
    v.addWidget(D.label("Which one wins: " + ", then ".join(P.SOURCE_ORDER) + ". A source lower down never changes a decision; "
                        "one that differs puts the term back in To decide.", "muted"))
    v.addWidget(D.SectionTitle("Over the effort"))
    tl = P.timeline(s.ws)
    v.addWidget(D.label("<br>".join(f"{x['when']}  <b>{x['what']}</b>" + (f": {P.counts_text(x['counts'])}" if x["counts"] else "")
                                    for x in tl[-12:]) or "Nothing yet: each scan, customer list and drafts check is noted here.",
                        None))
    bb = QDialogButtonBox(QDialogButtonBox.Close); bb.rejected.connect(dlg.reject); v.addWidget(bb)
    page.sources_dialog = dlg
    if run:
        dlg.exec()
    return rows


def note_scan(page):
    s = page.session
    if s is None:
        return None
    c = P.count_of(s.results, kind_of)
    return P.note(s.ws, "Scan", found=len(s.results), to_decide=c["To decide"], pictures=c["On pictures"])


# ------------------------------------------------------------------ the hyphen rule and In our drafts
def set_hyphen(page, on=None):
    s = page.session
    if s is None:
        return 0
    on = (not P.hyphen_whole(s)) if on is None else bool(on)
    n = P.set_hyphen_whole(s, on)
    page.host.toast((f"Letters joined by a hyphen are one term: {n} piece{_pl(n)} joined" if on else
                     "Letters joined by a hyphen are read apart again"))
    page.fill()
    return n
