"""Likely Ordinary Words, the group at the foot of Decide's Term List (4.365.0, OG-A, open item 289). His pick 2026-12-27
07:45 MT: "I3 Set names and drawing words apart"; his cards: "Last, after the other terms", "Tick list, one button", "Words
everywhere, names this effort".

Closed at first. Its words are not in the Term List over it; they are still to decide and still count. Open, it is a tick
list: the word, where it was found, and where it goes (a click changes it). A click on a row shows the word on its page with
its Decision Card. One button leaves out the ticked ones: to the shared Ordinary Words list, or Not in This Effort; an
unticked one joins the Term List for good. One Undo takes all of it back. Next to Decide opens the group after every other
term. acrordinary holds the rule. On the effort's Decide only, not in the Acronym Finder.

install(page)            the group under the Term List           refresh(page)   the group drawn again after a fill
work_out(page)           which finds are in it, before a fill    listed(page)    those kept out of the Term List now
last(op)                 opens it when it is its turn            warning(page, t)  the card's line for a likely ordinary word
Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QSizePolicy, QTableWidget, QTableWidgetItem, QToolButton, QVBoxLayout, QWidget

import acrordinary as AO
import acrpages as AG
import diag
from . import design as D
from .adaptive import ROW_H
from counted import s as _pl

NAME = "Likely Ordinary Words"
WHERE = {"every": "Every Effort", "effort": "This Effort"}
WHERE_TIP = {"every": "On the shared Ordinary Words list: never offered again in any effort. Click for This Effort",
             "effort": "Not in This Effort: other efforts still find it. Click for Every Effort"}
LEAVE, MOVE = "Leave Out the Ticked Words", "Move All to the Term List"
LEAVE_TIP = "Leaves out every ticked word where Goes To says. An unticked one joins the Term List. One Undo takes it all back"
MOVE_TIP = "None is ticked: all of them join the Term List, still to decide"
ONLY_LEFT = "Only likely ordinary words are left to decide."
TURN = "Likely ordinary words come last; {n} other term{s} still to decide."
HOW = " Untick any real term, then press Leave Out the Ticked Words."
FAILED = "The Ordinary Words list could not be reached, so nothing was changed. Try again."
NAME_CARD = "Likely a person's name, not an acronym? Not in This Effort."
MISREAD_CARD = "Likely a misread of {word}, not an acronym? Edit the Find."
JOINED_CARD = "Likely two words run together ({word}), not an acronym? Not in This Effort."
KEPT = -1                                                  # what an Undo gives when it could not be done, so it stays


# ------------------------------------------------------------------ which finds
def _people(page):
    """Everyone named in the effort: its team, owners and authors (skqt.whosejobs)."""
    host = page.host
    if getattr(host, "ws", None) is None:
        return []
    try:
        return __import__("skqt.whosejobs", fromlist=["x"]).people(host)
    except Exception:  # noqa: BLE001  a record that cannot be read: the names list alone
        diag.swallowed()
        return []


def _reviewed(page):
    ws = __import__("skqt.programdocpick", fromlist=["x"]).ws_of(page.host)
    return __import__("acrreview").marked(ws) if ws is not None else ()


def work_out(page):
    """{term: its kind} for the whole effort, kept on the page until the next fill."""
    if getattr(page, "ordinary_group", None) is None:
        return {}
    s = page.session
    page.ordinary = AO.group(s, _people(page), _reviewed(page)) if s is not None and s.results else {}
    return page.ordinary


def among(page):
    """The finds in the group, whatever the Term List shows ({} in the Acronym Finder)."""
    return getattr(page, "ordinary", None) or {}


def here(page):
    """Those in the document picked."""
    got = among(page)
    if not got or page.session is None:
        return {}
    from . import acrdecidetab as DT
    return {t: k for t, k in got.items() if t in page.session.results and DT.passes(page, t, page.session.results[t])}


def _usual(page):
    """Whether the Term List shows what is to decide; any other Show lists these words with the rest."""
    from . import acrlayout as AL
    return getattr(page, "only", None) is None and AL.current_count(page) == "To decide" and not page.f_search.text().strip()


def listed(page):
    return here(page) if among(page) and _usual(page) else {}


def warning(page, t):
    """The Decision Card's line for a likely ordinary word, or ""."""
    from . import acrselbar as SB
    k = among(page).get(t, "") if getattr(page, "ordinary_group", None) is not None else AO.kind(t)
    if k == AO.MISREAD:
        word = AO.reads_as(t)
        return (JOINED_CARD if " " in word else MISREAD_CARD).format(word=word)
    return {AO.WORD: SB.CAPS_WORD, AO.NAME: NAME_CARD}.get(k, "")


# ------------------------------------------------------------------ the counts
def split(page, left):
    """(terms, likely ordinary words) of what is left to decide."""
    n = min(len(among(page)), left)
    return left - n, n


def words(n):
    return f"{n} likely ordinary word{_pl(n)}"


# ------------------------------------------------------------------ the group
class _Table(QTableWidget):
    """Space ticks a row (Qt's own). Enter shows the word on its page, or changes where it goes when that cell is current."""

    def keyPressEvent(self, e):
        r, c = self.currentRow(), self.currentColumn()
        if r >= 0 and (e.key() in (Qt.Key_Return, Qt.Key_Enter) or (e.key() == Qt.Key_Space and c == 2)):
            self.parent().parent().picked(r, c)
            return
        super().keyPressEvent(e)


class Group(QWidget):
    def __init__(self, page):
        super().__init__(page.decide_list)
        self.page, self.off, self.to, self.of, self._ticked = page, set(), {}, None, False
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["s"])
        self.head = QToolButton(); self.head.setCheckable(True); self.head.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.head.setArrowType(Qt.RightArrow); self.head.setIconSize(QSize(12, 12))
        self.head.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed); self.head.setCursor(Qt.PointingHandCursor)
        D.themed(self.head, lambda t: (f"QToolButton{{border:1px solid {t['border_strong']};border-radius:6px;padding:6px 8px;text-align:left;"
                                       f"background:{t['surface']};color:{t['text']};font-weight:600}}"
                                       f"QToolButton:hover,QToolButton:focus{{border-color:{t['accent']}}}"))
        self.head.toggled.connect(self.open)
        v.addWidget(self.head)
        self.body = QWidget(self); b = QVBoxLayout(self.body); b.setContentsMargins(0, 0, 0, 0); b.setSpacing(D.SPACE["s"])
        self.table = _Table(0, 3, self.body)
        self.table.setHorizontalHeaderLabels(["Word", "Found In", "Goes To"])
        self.table.setAccessibleName(NAME)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows); self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); self.table.setTextElideMode(Qt.ElideRight)
        self.table.setProperty("sk_tuned", True)            # its three columns fit the narrow list by themselves (adaptive.tune)
        self.table.verticalHeader().setDefaultSectionSize(ROW_H)
        hh = self.table.horizontalHeader()
        for c, how in enumerate((QHeaderView.ResizeToContents, QHeaderView.Stretch, QHeaderView.ResizeToContents)):
            hh.setSectionResizeMode(c, how)
        self.table.itemChanged.connect(self._changed)
        self.table.cellClicked.connect(self._clicked)
        b.addWidget(self.table, 1)
        self.b_out = D.button(LEAVE, None, lambda: leave_out(self.page), LEAVE_TIP)
        b.addWidget(self.b_out)
        self.body.setVisible(False)
        v.addWidget(self.body, 1)

    def open(self, on=True):
        self.head.blockSignals(True); self.head.setChecked(on); self.head.blockSignals(False)
        self.head.setArrowType(Qt.DownArrow if on else Qt.RightArrow)
        self.body.setVisible(on)
        self.page.decide_list.layout().setStretchFactor(self, 1 if on else 0)
        return on

    def terms(self):
        return [self.table.item(i, 0).data(Qt.UserRole) for i in range(self.table.rowCount())]

    def draw(self, got):
        s = self.page.session
        if self.of is not s:                                # another effort or document: closed, everything ticked
            self.of, self.off, self.to = s, set(), {}
            self.open(False)
        self.setVisible(bool(got))
        self.head.setText(f"{NAME} ({len(got)})")
        self.head.setToolTip(f"{NAME}: words, names and misreads in capitals, still to decide. Next to Decide comes to them last")
        now = self.table.currentRow(), self.table.currentColumn()
        was = self.table.blockSignals(True)
        self.table.setRowCount(len(got))
        from . import acrdocpick as DP
        for i, t in enumerate(sorted(got, key=str.casefold)):
            it = QTableWidgetItem(t); it.setData(Qt.UserRole, t)
            it.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Unchecked if t in self.off else Qt.Checked)
            reads = AO.reads_as(t) if got[t] == AO.MISREAD else ""
            it.setToolTip(f"Reads as {reads}" if reads else "A person's name" if got[t] == AO.NAME else "")
            docs = DP.docs_of(s.results[t])
            fi = QTableWidgetItem(docs[0] if len(docs) == 1 else f"{len(docs)} documents"); fi.setToolTip("\n".join(docs))
            self.table.setItem(i, 0, it); self.table.setItem(i, 1, fi)
            self.table.setItem(i, 2, QTableWidgetItem())
            self._goes(i, self.to.get(t, AO.GOES[got[t]]))
        if 0 <= now[0] < len(got):
            self.table.setCurrentCell(*now)
        self.table.blockSignals(was)
        self._button()

    def _goes(self, i, where):
        it = self.table.item(i, 2)
        it.setText(WHERE[where]); it.setData(Qt.UserRole, where); it.setToolTip(WHERE_TIP[where]); it.setForeground(D.color("accent"))

    def _button(self):
        some = any(t not in self.off for t in self.terms())
        self.b_out.setText(LEAVE if some else MOVE); self.b_out.setToolTip(LEAVE_TIP if some else MOVE_TIP)

    def _changed(self, it):
        if it.column() != 0:
            return
        (self.off.discard if it.checkState() == Qt.Checked else self.off.add)(it.data(Qt.UserRole))
        self._button()
        self._ticked = True                                 # the same click also reaches cellClicked: it is not a click on the row
        QTimer.singleShot(0, self._tick_over)

    def _tick_over(self):
        self._ticked = False

    def _clicked(self, r, c):
        if not self._ticked:
            self.picked(r, c)

    def picked(self, r, c):
        t = self.table.item(r, 0).data(Qt.UserRole)
        if c == 2:
            self.to[t] = "effort" if self.table.item(r, 2).data(Qt.UserRole) == "every" else "every"
            was = self.table.blockSignals(True)
            self._goes(r, self.to[t])
            self.table.blockSignals(was)
            return None
        from . import acrdecidetab as DT
        return DT.go_term(self.page, t)

    def plan(self):
        """(words for every effort, those for this effort, the unticked ones), as the rows say."""
        out = {"every": [], "effort": [], "": []}
        for i, t in enumerate(self.terms()):
            out["" if t in self.off else self.table.item(i, 2).data(Qt.UserRole)].append(t)
        return out["every"], out["effort"], out[""]


def install(page):
    """The group under the Term List, and its one home: the Filter's Ordinary words in capitals goes from Decide."""
    from . import acrlayout as AL
    i = page.show_box.findData(AL.CAPS)
    if i >= 0:
        page.show_box.removeItem(i)
    page.ordinary = {}
    page.ordinary_group = Group(page)
    page.ordinary_group.setVisible(False)
    page.decide_list.layout().addWidget(page.ordinary_group)
    return page.ordinary_group


def refresh(page):
    g = getattr(page, "ordinary_group", None)
    if g is not None:
        g.draw(listed(page))


# ------------------------------------------------------------------ the one button
def leave_out(page):
    """Leave Out the Ticked Words. The shared list is written first, once: when it can't be, nothing changes, and when a
    later step fails it goes back."""
    import exclusionlists as XL
    from . import acrmove as MV
    from .acrdecide import _not_term
    g, op, s = page.ordinary_group, page.onpage, page.session
    every, here_, keep = g.plan()
    if s is None or not (every or here_ or keep):
        return None
    items = [{"term": t, "added_from": getattr(s.effort, "name", "") or ""} for t in every]
    was, off, to = AG.before(s, here_), set(g.off), dict(g.to)
    if every:
        try:
            XL.add(XL.TERMINOLOGY, items)
        except PermissionError:
            return MV._say(op, XL.ORDINARY_LOCKED)
        except OSError:
            diag.swallowed()
            return MV._say(op, FAILED)
    mine = [it["term"] for it in items if it.get("new")]    # the rows this press added: one another PC added is not ours to undo

    def back():
        if mine:
            try:
                XL.remove(XL.TERMINOLOGY, mine)
            except OSError as e:
                MV._say(op, XL.ORDINARY_LOCKED if isinstance(e, PermissionError) else FAILED)
                return KEPT
            __import__("acrskip").reapply(s)
        AG.undo_not_term(s, was)
        AO.unkeep(s, keep)
        g.off, g.to = set(off), dict(to)
        return len(every) + len(here_) + len(keep)

    try:
        if every:
            __import__("acrskip").reapply(s)
        if here_:
            _not_term(s, here_)
        AO.keep(s, keep)
    except Exception:                                       # the shared list is written already: it goes back too
        diag.swallowed()
        try:
            if back() == KEPT:
                return None                                 # back() said why
        except Exception:                                   # the list went back first; what failed above failed here again
            diag.swallowed()
        return MV._say(op, FAILED)
    diag.activity("acronym_ordinary_left_out", n=len(every) + len(here_))
    op.sel = []                                             # the find selected has nothing to do with this press
    return op.decided("", undo=back, move=False, line=said(len(every), len(here_), len(keep)))


def said(every, here_, keep):
    n = every + here_
    parts = [f"{every} of every effort"] * bool(every) + [f"{here_} of this effort"] * bool(here_)
    return " ".join([f"{n} left out: {', '.join(parts)}."] * bool(n) + [f"{keep} joined the Term List."] * bool(keep))


# ------------------------------------------------------------------ Next to Decide
def first_page(op, pgs):
    """The page Decide opens on: the first with a term to decide that is not in the group."""
    apart = among(op.page)
    for p in pgs:
        if apart and not p["done"] and any(st == "decide" and t not in apart for t, st in p["terms"].items()):
            return p["key"]
    return AG.next_page(pgs) or pgs[0]["key"]


def _others(op):
    """The other terms still to decide on the pages shown."""
    import acrlater as LT
    apart, mk = among(op.page), LT.marks(op.session)
    return {t for p in op.shown_pages() for t, st in p["terms"].items() if st == "decide" and t not in apart and t not in mk}


def last(op):
    """The group's turn: opens it and says what to do. None when it is empty."""
    page = op.page
    if not here(page):
        return None
    from . import acrlayout as AL
    from . import acrmove as MV
    if not _usual(page):
        page.only = None
        page.f_search.clear()
        if AL.current_count(page) != "To decide":
            AL.pick_count(page, "To decide")
        else:
            page.fill()
    MV.clear_pass(op)
    page.ordinary_group.open(True)
    page.ordinary_group.table.setFocus()
    n = len(_others(op))
    return MV._say(op, (TURN.format(n=n, s=_pl(n)) if n else ONLY_LEFT) + HOW)
