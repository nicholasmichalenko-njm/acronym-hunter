"""Acronyms > Lists: each volume's newest draft checked against the effort's list, in three groups (4.230.0, step DL1 of
the acronyms direction; his cards 2026-12-18: DL-Q1 "On Lists, Changes tab goes", DL-Q2 "Add on the row, Not a term on
Decide", DL-Q3 "Take out, or Keep until next draft", DL-Q4 "Meaning differs as a mark; rest go", DL-Q5 "Three groups
with counts").

Not in the list yet (green): found in the draft, not on the list. Add to the list opens the Meanings window; Open on
Decide goes to its find (Not a term and the rest stay on Decide). No longer found (red): on the volume's part of the
list, found nowhere in its newest draft. Take out of this volume's list, or Keep (plain until that volume's next draft).
In the list: the rest. Each heading folds; the first two open, In the list folded while the others hold anything. A line
above names each draft checked. A meaning the draft writes another way is marked amber, the draft's words in its tip.
Undo takes back the last of these. The checking is acrdraftlist (no Qt). Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from saydate import day as say_day
from PySide6.QtGui import QColor, QKeySequence, QShortcut
from PySide6.QtWidgets import QTableWidgetItem

import acrdraftlist as DL
import diag
from . import design as D

GREEN, RED, IN = DL.GREEN, DL.RED, DL.IN
GROUPS = (GREEN, RED, IN)
ADD, DECIDE = "Add to the list", "Open on Decide"
TAKE, KEEP = "Take out of this volume's list", "Keep"
TINT = {GREEN: (22, 163, 74), RED: (220, 38, 38)}
AMBER = (224, 140, 0)
ALPHA = 70


def install(page, layout):
    page.dl, page.heads, page.groups, page.folds, page.undo_last = DL.check(None, {}), {}, {}, {}, None
    page.dl_line = D.label("", "muted"); page.dl_line.setVisible(False)
    layout.addWidget(page.dl_line)
    page.undo = lambda: undo(page)
    page.table.cellClicked.connect(lambda r, c: clicked(page, r, c))
    sc = QShortcut(QKeySequence(Qt.Key_Return), page.table); sc.setContext(Qt.WidgetShortcut)
    sc.activated.connect(lambda: enter(page))
    page._dl_enter = sc


# ------------------------------------------------------------ the check
def _results(page):
    s = page.session
    return ((s.results if s is not None else {}) or {})


def state(page, rows=None, pick=None):
    """acrdraftlist.check for the volume picked on the Volume row (every volume for All volumes and In no volume)."""
    from . import listsvol as VOL
    host = page.host
    L = page.L
    rows = (L.rows if L is not None else {}) if rows is None else rows
    pick = getattr(page, "vol_pick", VOL.ALL) if pick is None else pick
    res = _results(page)
    listed = {t: r.get("Definition", "") for t, r in rows.items() if r.get("Status") not in DL.OFF and r.get("Definition")}
    customer = {t: list(d.get("customer_definitions") or []) for t, d in res.items() if d.get("customer_definitions")}
    custlist = {}
    try:
        import acrcustlist as CL
        custlist = {t: [(m, CL.says(CL.names(d, m))) for m in d.get("client_definitions") or []]
                    for t, d in res.items() if d.get("client_definitions")}
    except Exception:  # noqa: BLE001  the customer's lists could not be read: their meanings are not compared
        diag.swallowed()
    try:
        out = __import__("exclusionlists").leaves_out()
    except Exception:  # noqa: BLE001  the exclusion list could not be read
        diag.swallowed()
        out = set()
    import acrpages as AG                                # decided on Decide: Not a term, a plural, a form, part of a word
    done = {t for t, d in res.items() if AG.state_of(d) in ("not", "tied")}
    skip = _Skip(out, done)
    try:
        from . import programdocpick as PDP
        d = PDP.doc(host.acronym_page) if PDP.on(host.acronym_page) else None      # 4.295.0: a program document's own reading
        only = [d["name"]] if d else [] if PDP.on(host.acronym_page) else None if pick in (VOL.ALL, VOL.NONE) else [pick]
        return DL.check(host.ws, rows, only=only, listed=listed,
                        customer=customer, custlist=custlist, skip=skip)
    except Exception:  # noqa: BLE001  the readings could not be read: the list shows as it is
        diag.swallowed()
        return DL.check(None, {})


class _Skip:
    """`term in skip`: excluded, or already decided on Decide (never turns green)."""
    def __init__(self, out, done):
        self.out, self.done = out, done

    def __contains__(self, t):
        return t in self.done or t in self.out


def count(main):
    """The Lists tab's count: green plus red, every volume."""
    lp = getattr(main, "acrlist_page", None)
    if lp is None or getattr(main, "ws", None) is None or lp.L is None:
        return 0
    from . import listsvol as VOL
    return DL.count(state(lp, pick=VOL.ALL))


def group_of(page, term):
    return page.groups.get(term)


def arrange(page, terms, rows, show_all=True, q="", also=()):
    """The rows in their groups: [None (a heading), term, ...]; page.heads {row: group}, page.groups {term: group}.
    No draft read yet: the list as it was, no groups. also: the draft's own terms shown when show_all is not (4.356.0:
    those marked Author review with no meaning yet)."""
    from . import listsvol as VOL
    got = page.dl = state(page, rows)
    page.heads, page.groups = {}, {}
    line(page)
    if not got["drafts"]:
        return list(terms)
    import acrtypelists as TL
    green = [] if getattr(page, "vol_pick", VOL.ALL) == VOL.NONE else \
        sorted((t for t in got["green"] if (show_all or t in also) and (not q or q in t.casefold())), key=lambda t: TL.sort_key(t))
    red = [t for t in terms if t in got["red"]]
    plain = [t for t in terms if t not in got["red"]]
    out = []
    for g, members in ((GREEN, green), (RED, red), (IN, plain)):
        page.heads[len(out)] = g
        out.append(None)
        for t in members:
            page.groups[t] = g
            out.append(t)
    return out


def line(page):
    import acrreadings as AR
    got = page.dl
    if not got["drafts"]:
        page.dl_line.setVisible(False)
        return ""
    try:
        nums = AR.numbers(page.host.ws)
    except Exception:  # noqa: BLE001  Documents could not be read: the reading's time names it
        diag.swallowed()
        nums = {}
    bits = []
    for v, c in got["drafts"]:
        name = AR.draft(c, nums) or "the newest reading"
        bits.append(f"{name} of {v}, read {_day(c.get('at'))}")
    text = "Checked against " + "; ".join(bits) + "."
    page.dl_line.setText(text); page.dl_line.setVisible(True)
    return text


def _day(at):
    return say_day(at)


# ------------------------------------------------------------ the rows
def heading(page, i, group):
    n = sum(1 for g in page.groups.values() if g == group)
    it = QTableWidgetItem(f"{group} ({n})")
    f = it.font(); f.setBold(True); it.setFont(f)
    it.setFlags(Qt.ItemIsEnabled)
    if group in TINT:
        it.setForeground(QColor(*TINT[group]))
    it.setToolTip("Click to fold or open")
    page.table.setItem(i, 0, it)
    page.table.setSpan(i, 0, 1, page.table.columnCount())


def green_row(page, i, term, cols):
    d = _results(page).get(term) or {}
    vols = "; ".join(page.dl["green"].get(term) or [])
    vals = {"Term": term, "Definition": "Not in the list yet", "Type": str(d.get("category") or ""),
            "Status": GREEN, "Found in": "this draft", "Volumes": vols}
    for c, col in enumerate(cols):
        it = QTableWidgetItem(vals.get(col, ""))
        if col == "Definition":
            f = it.font(); f.setItalic(True); it.setFont(f)
        it.setToolTip(f"Found in the newest draft of {vols}, not on the list. Add to the list, or Open on Decide (right-click)")
        it.setBackground(QColor(*TINT[GREEN], ALPHA))
        page.table.setItem(i, c, it)


def dress(page, i, term, cols):
    """A listed row: its term red when no longer found; the amber mark on a meaning the draft writes another way."""
    g = page.groups.get(term)
    for c, col in enumerate(cols):
        it = page.table.item(i, c)
        if it is None:
            continue
        if g == RED and col == "Term":                  # the term's cell: the row keeps its own fill (no meaning, review)
            it.setBackground(QColor(*TINT[RED], ALPHA))
            if col == "Term":
                it.setToolTip(f"No longer found in the newest draft of {'; '.join(page.dl['red'].get(term) or [])}. "
                              "Take out of this volume's list, or Keep (right-click)")
        if col == "Definition" and term in page.dl["differs"]:
            it.setBackground(QColor(*AMBER, ALPHA))
            it.setToolTip(page.dl["differs"][term] + ("\n" + it.toolTip() if it.toolTip() else ""))


def folds(page):
    """Each group's rows shown or folded: green and red open, In the list folded while they hold anything."""
    busy = any(g in (GREEN, RED) for g in page.groups.values())
    shown = {}
    for g in GROUPS:
        shown[g] = page.folds.get(g, g != IN or not busy)
    cur = None
    for i, t in enumerate(page.slots):
        if i in page.heads:
            cur = page.heads[i]
            page.table.setRowHidden(i, False)
            it = page.table.item(i, 0)
            if it is not None:
                it.setToolTip("Folded: click to open" if not shown[cur] else "Click to fold")
            continue
        page.table.setRowHidden(i, cur is not None and not shown[cur])


def clicked(page, r, _c):
    g = page.heads.get(r)
    if g is None:
        return None
    busy = any(x in (GREEN, RED) for x in page.groups.values())
    page.folds[g] = not page.folds.get(g, g != IN or not busy)
    folds(page)
    return page.folds[g]


def enter(page):
    sel = page.selected()
    if sel and all(page.groups.get(t) == GREEN for t in sel):
        return add(page, sel[0])
    if sel:
        return __import__("skqt.meanpick", fromlist=["x"]).open_window(page, sel[0])
    return None


# ------------------------------------------------------------ the actions
def actions(page, terms):
    """The commands for the selection: green only, or red first (then the row's own)."""
    if terms and all(page.groups.get(t) == GREEN for t in terms):
        return [(ADD, lambda: add(page, terms[0])), (DECIDE, lambda: open_on_decide(page, terms[0]))]
    red = [t for t in terms if page.groups.get(t) == RED]
    return [(TAKE, lambda: take_out(page, red)), (KEEP, lambda: keep(page, red))] if red else []


def _undo_toast(page, text, fn):
    page.undo_last = fn
    host = page.host
    toaster = getattr(host, "toaster", None)
    if toaster is not None:
        toaster.show_text(text, 6000, link="Undo", on_link=lambda: undo(page))
    elif hasattr(host, "status"):                          # 4.357.0 (I2): said once
        host.status(text)


def undo(page):
    fn, page.undo_last = page.undo_last, None
    if fn is None:
        return False
    fn()
    page.fill()
    diag.activity("acronym_draftlist_undo")
    return True


def _save(s):
    s._save_effort_list()
    s.apply_effort()
    s.save()


def add(page, term, run=True):
    """Add to the list: the Meanings window (a known meaning, or a new one); the term goes in for the volumes whose draft
    has it."""
    from .meanpick import Window
    w = Window(page, term, "", on_done=lambda got: _added(page, term, got))
    page.meanpick = w
    if run:
        w.open()
    return w


def _added(page, term, meaning):
    s = page.session
    if s is None or s.effort is None:
        return False
    vols = list(page.dl["green"].get(term) or [])
    if term in (s.results or {}):
        s.add([term], meaning)
    else:
        __import__("acrmore").add_manual(s, term, "Acronym", meaning, "", ("results", "list"))
    if term not in s.effort.rows:
        return False
    s.effort.rows[term]["Definition"] = meaning
    DL.put_volumes(s.effort, term, vols)
    _save(s)
    diag.activity("acronym_draftlist_add")
    _undo_toast(page, f"{term} added to the list: {meaning}.", lambda: s.list_remove([term]))
    page.fill(); page.select([term])
    return True


def open_on_decide(page, term):
    host = page.host
    host.go("acronyms")
    ap = getattr(host, "acronym_page", None)
    if ap is not None and getattr(ap, "one_view", False) and term in _results(page):
        __import__("skqt.acrdecidetab", fromlist=["x"]).go_term(ap, term)
    diag.activity("acronym_draftlist_decide")
    return "acronyms"


def keep(page, terms):
    ws = page.host.ws
    done = [(t, v) for t in terms for v in page.dl["red"].get(t) or [] if DL.keep(ws, v, t)]
    if not done:
        return 0
    diag.activity("acronym_draftlist_keep", n=len(terms))
    vols = sorted({v for _t, v in done})
    _undo_toast(page, f"{', '.join(terms)} kept on the list until the next draft of {', '.join(vols)}.",
                lambda: [DL.keep(ws, v, t, on=False) for t, v in done])
    page.fill()
    return len(terms)


def take_out(page, terms):
    s = page.session
    if s is None or s.effort is None or not terms:
        return 0
    L = s.effort
    was = {t: (dict(L.rows[t]), list(page.dl["red"].get(t) or [])) for t in terms if t in L.rows}
    gone = [t for t, (_r, vols) in was.items() if DL.take_out(L, t, vols)]
    if gone:
        s.list_remove(gone)
    _save(s)
    diag.activity("acronym_draftlist_take_out", n=len(was))

    def back():
        for t, (row, vols) in was.items():
            if t in gone:
                L.rows[t] = dict(row)
                if t not in L.order:
                    L.order.append(t)
            else:
                DL.put_volumes(L, t, vols)
        _save(s)
    vols = sorted({v for _r, vs in was.values() for v in vs})
    _undo_toast(page, f"{', '.join(was)} taken out of the list of {', '.join(vols)}"
                + (f"; off the effort's list: {', '.join(gone)}." if gone else "."), back)
    page.fill()
    return len(was)


def tab_count(page):
    """The Lists tab's name brought in step: green plus red across every volume."""
    from . import listsvol as VOL
    try:
        n = DL.count(page.dl) if getattr(page, "vol_pick", VOL.ALL) == VOL.ALL else count(page.host)
        __import__("skqt.acrtabcount", fromlist=["x"]).refresh(page.host, {"acrlist": n})
    except Exception:  # noqa: BLE001  a count that cannot be made is not shown
        diag.swallowed()
