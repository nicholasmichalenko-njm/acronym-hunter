"""Acronyms: one document at a time, on Decide and on Lists (4.214.0, DP1).

His words, 2026-12-17 12:16 MT: "I need to be able to see the acronyms by document. The left panel is too narrow and
there is no way to switch between docs for acronyms soni can just see those in a single document". His card pick 12:22 MT:
"Decide and Lists both" (a Document chooser, All documents then each file; the list, its counts and the page show that one
file).

A term is in a document when one of its places names it: the customer's files by file name, our drafts by volume
("Our draft: Technical Volume"). Added by hand with no place: in no document. The chooser says how many terms each
document holds. Decide's term list keeps the width it is dragged to (settings "acr_decide_list_w"); never dragged, it is
320 wide since 4.364.0 (item 282, his pick I1 "Give the page more room": two short columns need no more; 520 before).

box(tip) -> the chooser; fill(box, results, terms) -> its items again, the pick kept when it is still there
docs_of(d) -> the documents a find is in; keep(pick, d) -> whether a term shows under the pick
Plain Qt; rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QSizePolicy, QSplitter, QWidget

import diag
from . import design as D

ALL = "All documents"
LIST_W, LIST_KEY = 320, "acr_decide_list_w"
LIST_LEAST = 220                 # 4.368.0 (D84): as narrow as a small window makes it: Term and Count still fit
LIST_MIN = 140                   # 4.292.0 (his words 2026-12-21 19:35 MT: "allow more dragging to the left to be smaller")


def docs_of(d):
    """The documents a find is in, by the names its places carry."""
    import acrpages as AG
    from .whereview import parse_loc
    out = []
    for loc in (d or {}).get("locations") or []:
        loc = str(loc or "")
        if not loc or loc.startswith("Added manually"):
            continue
        name = parse_loc(AG.place_of(loc))[0]
        if name and name not in out:
            out.append(name)
    return out


def shown(name):
    import draftvols as DV
    return "Our draft: " + name[len(DV.FROM) + 2:] if str(name).startswith(DV.FROM + ": ") else name


def counts(results, terms=None):
    """{document: how many terms it holds}, the customer's files first, then our drafts, each by name."""
    import draftvols as DV
    n = {}
    for t in (results if terms is None else terms):
        for name in docs_of(results.get(t)):
            n[name] = n.get(name, 0) + 1
    return dict(sorted(n.items(), key=lambda kv: (kv[0].startswith(DV.FROM), kv[0].casefold())))


def keep(pick, d):
    return not pick or pick in docs_of(d)


def box(tip):
    b = QComboBox()
    b.setToolTip(tip)
    b.setSizeAdjustPolicy(QComboBox.AdjustToContents)
    b.setMinimumWidth(220)
    b.addItem(ALL, "")
    return b


def row(b):
    """"Document" and its chooser, side by side."""
    w = QWidget()
    h = QHBoxLayout(w); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(D.SPACE["xs"])
    h.addWidget(D.label("Document", "label", wrap=False)); h.addWidget(b)
    w.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
    return w


def fill(b, results, terms=None, more=()):
    """All documents (n), then each document (n); the pick kept while its document is still there. more (4.235.0, NR2):
    [(words, data)] after them: Acronyms' documents not read yet, the suggested ones and Add from Documents...; data
    starts with "+" (acrdoclist.act)."""
    n = counts(results or {}, terms)
    total = sum(1 for t in (results if terms is None else terms) if docs_of((results or {}).get(t)))
    want = [(f"{ALL} ({total})", "")] + [(f"{shown(k)} ({v})", k) for k, v in n.items()] + list(more or ())
    if [(b.itemText(i), b.itemData(i)) for i in range(b.count())] == want:
        return want
    keep_ = b.currentData()
    b.blockSignals(True)
    b.clear()
    for text, data in want:
        b.addItem(text, data)
    i = b.findData(keep_ or "")
    b.setCurrentIndex(max(0, i))                           # its document gone (read again without it): all of them
    b.blockSignals(False)
    return want


def list_width():
    try:
        from . import modes as MO
        return max(LIST_MIN, int(MO.settings().get(LIST_KEY) or LIST_W))
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return LIST_W


class ListSplit(QSplitter):
    """Decide's Term List and its page. 4.368.0 (D84): in a small window the list gives the page and the card their room,
    down to LIST_LEAST, and is as wide as he left it again when there is room. Nothing here is saved."""

    def __init__(self):
        super().__init__(Qt.Horizontal)
        self.usual = None                                  # the list's width before a small window took from it
        self.seen = False                                  # resized on screen: before that its sizes are Qt's own guesses
        self.splitterMoved.connect(lambda *_a: self.dragged())

    def left_at(self):
        """The list's width as he left it."""
        return self.usual if self.usual is not None else self.sizes()[0]

    def _give(self, page_w, least):
        """The page given page_w, as far as the list can go (least)."""
        room = sum(self.sizes())
        self.setSizes([max(least, room - page_w), min(page_w, room - least)])

    def resizeEvent(self, e):
        usual = self.left_at() if self.seen else list_width()
        super().resizeEvent(e)
        if self.count() < 2:
            return
        self.seen = self.seen or self.isVisible()
        self.fit(usual)

    def fit(self, usual=None):
        """The list as wide as he left it, less what the page and the card (at the width he set) need."""
        from . import acrmargin as MG
        usual = usual or self.left_at()
        want, room = MG.margin() + MG.PAGE_LEAST, sum(self.sizes())
        if room - usual < want:
            self.usual = usual
            self._give(want, min(usual, LIST_LEAST))
        elif self.usual is not None:
            self.usual = None
            self.setSizes([usual, room - usual])

    def dragged(self):
        """The divider stops where the narrowest card and a strip of the page still fit."""
        from . import acrmargin as MG
        self.usual, self.seen = None, True
        least = MG.MIN_W + 2 * MG.GAP + MG.STRIP
        if self.sizes()[1] < least:
            self._give(least, LIST_MIN)


class Leave(QObject):
    """The divider going out of view with a drag not saved yet: it is saved then."""

    def __init__(self, split, save):
        super().__init__(split)
        self.split, self.save = split, save

    def eventFilter(self, _obj, ev):
        if QEvent is None:                                 # the app is closing and this module's names are gone
            return False
        if ev.type() == QEvent.Hide and self.split._w_timer.isActive():
            self.split._w_timer.stop(); self.save()
        return False


def keep_width(split):
    """The term list's width, kept for next time: a short wait after the drag ends, or at once when the page is left or
    the app closes before that (4.364.0)."""
    from PySide6.QtCore import QTimer

    def save():
        try:
            from . import modes as MO
            MO.save(**{LIST_KEY: int(split.left_at())})
        except Exception:  # noqa: BLE001
            diag.swallowed()
    split._w_timer = QTimer(split, singleShot=True, interval=600, timeout=save)
    split.splitterMoved.connect(lambda *_a: split._w_timer.start())
    split._w_leave = Leave(split, save); split.installEventFilter(split._w_leave)
    return save
