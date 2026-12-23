"""4.309.0 (the page audit, fix 4): names get the room in tables. A page names the column that says what a row is (it sets
that column to stretch); that column takes the room the others leave, and a number or a date takes only what it needs. The
last column used to take the room whatever it held, so Decide's Count was four times as wide as its Term.
Every edge can still be dragged. Once a person drags one, their widths are kept and the last column fills what is left."""
from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtWidgets import QHeaderView, QTreeView

ROOM_MIN = 160                                             # a name is never squeezed under this; the table scrolls


def header(view):
    return view.header() if isinstance(view, QTreeView) else getattr(view, "horizontalHeader", lambda: None)()


class Room(QObject):
    def __init__(self, view, names, fits=()):
        super().__init__(view)
        self.view, self.hh = view, header(view)
        self.names, self.fits = tuple(names), tuple(fits)
        self.by_hand = self.held = self.busy = False
        self.soon = QTimer(self); self.soon.setSingleShot(True); self.soon.setInterval(0); self.soon.timeout.connect(self.fill)
        self.hh.sectionResized.connect(self.resized)
        self.hh.sectionHandleDoubleClicked.connect(self.let_go)
        self.hh.viewport().installEventFilter(self)
        view.viewport().installEventFilter(self)
        if self.fits and view.model() is not None:
            for sig in (view.model().rowsInserted, view.model().modelReset, view.model().dataChanged):
                sig.connect(self.later)
        self.fill()

    def later(self, *_a):
        if not self.by_hand:
            self.soon.start()

    def resized(self, *_a):
        if self.held and not self.busy:
            self.let_go()
        elif not self.busy:
            self.later()

    def let_go(self, *_a):
        """A person set a width: theirs from now on, with the last column filling the rest."""
        if not self.by_hand:
            self.by_hand = True
            self.hh.setStretchLastSection(True)

    def again(self, names):
        self.names, self.by_hand = tuple(names), False
        self.fill()

    def fill(self):
        if self.by_hand or self.busy:
            return
        hh = self.hh
        names = [c for c in self.names if c < hh.count() and not hh.isSectionHidden(c)]
        self.busy = True
        try:
            hh.setStretchLastSection(not names)            # the name is hidden: the last column shown takes the room
            for c in self.fits:
                if c < hh.count() and c not in names and not hh.isSectionHidden(c):
                    hh.resizeSection(c, max(self.view.sizeHintForColumn(c), hh.sectionSizeHint(c)))
            if not names:
                return
            rest = sum(hh.sectionSize(c) for c in range(hh.count()) if c not in names)
            room = self.view.viewport().width() - rest
            low = hh.minimumSectionSize() if self.view.horizontalScrollBarPolicy() == Qt.ScrollBarAlwaysOff else ROOM_MIN
            each = max(low, room // len(names))
            for c in names[:-1]:
                hh.resizeSection(c, each)
            hh.resizeSection(names[-1], max(low, room - each * (len(names) - 1)))
        finally:
            self.busy = False

    def eventFilter(self, obj, ev):
        if QEvent is None:                                 # the app is closing: this module's names are already gone, and an
            return False                                   # error raised now would end the program badly
        k = ev.type()
        if k == QEvent.Resize and obj is self.view.viewport():
            self.fill()
        elif k in (QEvent.MouseButtonPress, QEvent.MouseButtonRelease) and obj is self.hh.viewport():
            self.held = k == QEvent.MouseButtonPress
        return False


def give(view, names):
    """The columns that take the room, for a table already on screen or not yet."""
    r = getattr(view, "_sk_room", None)
    hh = header(view)
    if r is None and view.property("sk_tuned"):            # tuned before its columns were known
        for c in range(hh.count()):
            hh.setSectionResizeMode(c, QHeaderView.Interactive)
        view._sk_room = Room(view, names)
        return
    if r is None:
        for c in range(hh.count()):
            hh.setSectionResizeMode(c, QHeaderView.Stretch if c in names else QHeaderView.Interactive)
        return
    for c in range(hh.count()):
        hh.setSectionResizeMode(c, QHeaderView.Interactive)
    if r.names != tuple(names):                            # the same columns again (a refill) keep a person's widths
        r.again(names)
    else:
        r.later()
