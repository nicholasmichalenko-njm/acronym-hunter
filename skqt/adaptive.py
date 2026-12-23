"""The window adapts to its size (2.86.0): button rows wrap onto a second line instead of cutting buttons off; a page
scrolls only when the window is smaller than the page needs; every table and tree is compact, its columns resize by
dragging (double-click a column edge to fit it), long text ends in "..." with the full text on hover, and a table
wider than its space scrolls left and right. Nothing here changes what a page does."""
from PySide6.QtCore import QEvent, QObject, QPoint, QRect, QSize, Qt, QTimer
from PySide6.QtWidgets import (QAbstractItemView, QCalendarWidget, QComboBox, QFrame, QHeaderView, QLayout, QScrollArea, QStackedWidget, QTableWidget,
                               QTreeView, QTreeWidget, QVBoxLayout, QWidgetItem)

from . import nameroom


class FlowLayout(QLayout):
    """A row of controls that wraps onto the next line when the window is too narrow. addStretch is accepted (it ends a
    group: the next controls start after a wider gap) so a QHBoxLayout can be swapped for it."""

    def __init__(self, parent=None, spacing=8):
        super().__init__(parent)
        self._items = []
        self._gap_after = set()
        self._right = None                          # 4.309.0: the control that ends the row at the right edge
        self.setSpacing(spacing)
        self.setContentsMargins(0, 0, 0, 0)

    def addStretch(self, _n=0):
        if self._items:
            self._gap_after.add(len(self._items) - 1)

    def addSpacing(self, _n):
        self.addStretch()

    def insertWidget(self, i, w, *_a):
        self.addChildWidget(w)
        self._items.insert(max(0, min(i, len(self._items))), QWidgetItem(w))
        self.invalidate()

    def addWidget(self, w, *_a):
        super().addWidget(w)

    def addRight(self, w):
        """The row's main button: at the right edge, last."""
        self._right = w
        super().addWidget(w)

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, i):
        return self._items[i] if 0 <= i < len(self._items) else None

    def takeAt(self, i):
        if 0 <= i < len(self._items):
            it = self._items.pop(i)
            self._gap_after = {g - 1 if g > i else g for g in self._gap_after if g != i}
            return it
        return None

    def expandingDirections(self):
        return Qt.Orientations(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, w):
        return self._lay(QRect(0, 0, w, 0), True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._lay(rect, False)

    def sizeHint(self):
        w = sum(it.sizeHint().width() for it in self._items if not it.isEmpty()) + self.spacing() * max(0, len(self._items) - 1)
        h = max((it.sizeHint().height() for it in self._items), default=0)
        return QSize(w, h)

    def minimumSize(self):
        s = QSize()
        for it in self._items:
            s = s.expandedTo(it.minimumSize())
        return s

    def _lay(self, rect, test):
        x, y, line = rect.x(), rect.y(), 0
        sp = self.spacing()
        for k, it in enumerate(self._items):
            if it.isEmpty():
                continue
            hint = it.sizeHint()
            if it.hasHeightForWidth():                # 3.20.3: wrapped text (a tile's caption) gets the height it needs
                hint = QSize(hint.width(), max(hint.height(), it.heightForWidth(hint.width())))
            nx = x + hint.width()
            if nx > rect.right() + 1 and line > 0:
                x, y, line = rect.x(), y + line + sp, 0
                nx = x + hint.width()
            if self._right is not None and it.widget() is self._right:
                x = max(x, rect.right() + 1 - hint.width()); nx = x + hint.width()
            if not test:
                it.setGeometry(QRect(QPoint(x, y), hint))
            x = nx + sp + (sp * 2 if k in self._gap_after else 0)
            line = max(line, hint.height())
        return y + line - rect.y()


class TopColumn(QVBoxLayout):
    """A column that starts at the top and gives each part the height its words need at the width it has. 4.324.0: a
    column set to AlignTop is measured by Qt at the width the words would like, so in a narrower panel (a small
    screen, Size 125%) a note of three lines got the height of two and was cut at the top and bottom."""

    def setGeometry(self, r):
        if not self.expandingDirections() & Qt.Vertical:
            tall = self.heightForWidth(r.width()) if self.hasHeightForWidth() else self.sizeHint().height()
            r = QRect(r.x(), r.y(), r.width(), min(tall, r.height()))
        super().setGeometry(r)


class _FitArea(QScrollArea):
    """4.187.7: a fixed page is given exactly the room the window has. A page with a wrapping row (FlowLayout) asked
    QScrollArea for its height-for-width, which could be taller than the window, so its foot (the Acronyms preview)
    hung below the window edge with no way to reach it."""

    def _fit(self):
        w = self.widget()
        if w is not None:
            vp = self.viewport().size()
            w.setGeometry(0, 0, max(vp.width(), w.minimumSizeHint().width() if w.minimumSizeHint().isValid() else 0), vp.height())

    def resizeEvent(self, e):
        super().resizeEvent(e); self._fit()


class PageStack(QStackedWidget):
    """Pages sit in scroll areas that scroll only when the window is smaller than the page needs. currentWidget(),
    setCurrentWidget(), indexOf() and widget() speak in pages, so the rest of the app does not see the scroll areas."""

    def addWidget(self, page):
        fixed = getattr(page, "fixed_page", False)
        sa = _FitArea() if fixed else QScrollArea()
        sa.setWidgetResizable(not fixed)
        sa.setFrameShape(QFrame.NoFrame)
        sa.setWidget(page)
        sa.page = page
        if fixed:                                  # 3.20.3: a page that lays itself out in the window (Review): its toolbar
            sa.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)       # and panels stay put; its parts scroll inside
            sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        return super().addWidget(sa)

    def _wrap(self, page):
        for i in range(self.count()):
            w = super().widget(i)
            if getattr(w, "page", None) is page:
                return w
        return page

    def currentWidget(self):
        w = super().currentWidget()
        return getattr(w, "page", w)

    def setCurrentWidget(self, page):
        super().setCurrentWidget(self._wrap(page))
        tune_later(page)                                   # 4.59.3: its tables, now that it is the page shown

    def indexOf(self, page):
        return super().indexOf(self._wrap(page))

    def widget(self, i):
        w = super().widget(i)
        return getattr(w, "page", w)


ROW_H = 24


class ViewTuner(QObject):
    """Every table and tree, once it is on screen: columns resized by dragging (the column that names the row takes the room
    left, nameroom; in a table that names none, the last column does), "..." for text that does not fit with the full text
    on hover, and smooth scrolling left and right.
    4.59.3: it no longer listens to every event of the whole application. It did, and each of the hundreds of thousands
    of events sent while the window is built, and every event after, ran this Python code (the start froze for 11 to 13
    seconds, and the window crawled whenever a background read was busy). Now it looks for tables not yet tuned when a
    page is shown (PageStack) and when the place being worked in changes (a click into another part or window)."""

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self._whole = set()
        self._held = {}                                    # 4.103.1: see hold()
        self.timer = QTimer(self); self.timer.setSingleShot(True); self.timer.setInterval(0); self.timer.timeout.connect(lambda: self.sweep(True))
        app.focusChanged.connect(lambda *_a: self.timer.start())
        self.tick = QTimer(self); self.tick.setInterval(2000)          # a box or a table made on a page already shown
        self.tick.timeout.connect(lambda: self.sweep(True) if app.activeWindow() is not None else 0); self.tick.start()

    def one(self, obj):
        """Tune one view the first time; True when it was tuned now."""
        if not isinstance(obj, QAbstractItemView) or obj.property("sk_tuned"):
            return False
        obj.setProperty("sk_tuned", True)
        if _inside_calendar(obj) or isinstance(obj.parentWidget(), QComboBox) or obj.objectName().startswith("qt_"):
            return False                                    # a calendar's days and a drop-down's list keep Qt's own layout
        try:
            tune(obj)
        except Exception:
            pass
        return True

    def within(self, root):
        """Every table and tree under root that is not hidden and not yet tuned; and the wheel's rule on its boxes."""
        n = 0
        self.hold(root)
        try:
            from . import nowheel, usage
            nowheel.within(root)
            usage.within(root)                             # 4.59.4
        except Exception:
            pass
        for v in ([root] if isinstance(root, QAbstractItemView) else []) + root.findChildren(QAbstractItemView):
            if not v.property("sk_tuned") and not v.isHidden():
                n += bool(self.one(v))
        return n

    def hold(self, root):
        """4.103.1 (error E4): keep Python's own handle on every part that is looked through, for as long as the part
        lives. A part Qt made itself (the row of buttons inside a question box) has no handle until the sweep asks for
        one; looking through it ties its children's handles to that one, and when it was let go at the end of the
        sweep the children's went dead with it. The button a question had added then never matched the button
        pressed, so Update now read as Not now and Install update pack... did nothing (since 4.59.4, which put the
        button-use counter into this sweep). Handles of parts that are gone are dropped at each sweep."""
        self._held[id(root)] = root

    def let_go(self):
        import shiboken6
        for k in [k for k, v in self._held.items() if not shiboken6.isValid(v)]:
            del self._held[k]

    def sweep(self, light=False):
        """The windows on screen now. light: in a window that holds pages, only the page shown and the part being
        worked in (looking through every page of the main window takes too long to do every two seconds)."""
        n = 0
        self.let_go()
        for w in self.app.topLevelWidgets():
            if not w.isVisible():
                continue
            st = getattr(w, "stack", None) if light else None
            if isinstance(st, PageStack) and id(w) not in self._whole:   # 4.59.4: once, the whole window (its menu, its top bar)
                self._whole.add(id(w))
                st = None
            if isinstance(st, PageStack):
                pg = st.currentWidget()
                n += self.within(pg) if pg is not None else 0
            else:
                n += self.within(w)
        if light:
            f = self.app.focusWidget()
            for _k in range(4):                            # a drawer or a panel beside the page
                if f is None or f.parentWidget() is None or f.parentWidget().isWindow():
                    break
                f = f.parentWidget()
            big = f is not None and any(isinstance(getattr(w, "stack", None), PageStack) and (f is w.stack or f.isAncestorOf(w.stack))
                                        for w in self.app.topLevelWidgets())
            if f is not None and not f.isWindow() and not big:   # never the part that holds every page
                n += self.within(f)
        return n

    def eventFilter(self, obj, ev):
        """Kept for a caller that hands it a Show event; it is not installed on the application any more."""
        if ev.type() == QEvent.Show:
            self.one(obj)
        return False


def tune_later(root=None):
    """Look again soon (after the page that was just shown has filled its tables)."""
    from PySide6.QtWidgets import QApplication
    t = getattr(QApplication.instance(), "_sk_tuner", None)
    if t is not None:
        t.within(root) if root is not None else None
        t.timer.start()


def _inside_calendar(w):
    p = w.parentWidget()
    while p is not None:
        if isinstance(p, (QCalendarWidget, QComboBox)):
            return True
        p = p.parentWidget()
    return False


def tune(view):
    view.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
    view.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
    view.setTextElideMode(Qt.ElideRight)
    view.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
    hh = view.header() if isinstance(view, QTreeView) else getattr(view, "horizontalHeader", lambda: None)()
    if hh is not None and hh.count() > 1:
        hh.setMinimumSectionSize(36)
        modes = [hh.sectionResizeMode(i) for i in range(hh.count())]
        for i, mode in enumerate(modes):
            if mode != QHeaderView.Interactive:
                hh.setSectionResizeMode(i, QHeaderView.Interactive)
        hh.setStretchLastSection(True)
        names = [i for i, mode in enumerate(modes) if mode == QHeaderView.Stretch]
        if names:                                        # 4.309.0: the column the page names takes the room, not the last
            view._sk_room = nameroom.Room(view, names, [i for i, mode in enumerate(modes) if mode == QHeaderView.ResizeToContents])
        if not hh.toolTip():                             # 4.296.0: a header that names itself keeps its words (Term List)
            hh.setToolTip("Drag a column edge to resize it; double-click the edge to fit the column")
    if isinstance(view, QTableWidget):
        vh = view.verticalHeader()
        sized_to_text = vh.count() > 0 and vh.sectionResizeMode(0) == QHeaderView.ResizeToContents
        if not sized_to_text and not view.property("sk_rows_fixed"):     # 2.93.0: tables of pickers keep their row height
            vh.setDefaultSectionSize(ROW_H)                 # rows a table sizes to their text keep that size
            soon = QTimer(view); soon.setSingleShot(True); soon.setInterval(0); soon.timeout.connect(lambda: roomy(view))
            view.model().rowsInserted.connect(lambda *_a: soon.start())     # once, however many rows were added
            roomy(view)
        _hover_text(view)


def roomy(view):
    """4.324.0: rows that hold drop-downs, boxes to type in or buttons are tall enough for them, so their words are not
    cut at the top and bottom (Add Documents, on ROW_H rows)."""
    tall = 0
    for r in range(min(view.rowCount(), 3)):               # every row of a table holds the same controls
        for c in range(view.columnCount()):
            w = view.cellWidget(r, c)
            if w is not None:
                tall = max(tall, w.sizeHint().height())
    vh = view.verticalHeader()
    if tall + 2 > vh.defaultSectionSize() and tall <= 40:   # a taller cell (a list, a picture) sets its own row
        vh.setDefaultSectionSize(tall + 2)


def _hover_text(view):
    """The full text of a long cell on hover, without changing a cell's own tooltip. 4.30.3: only the cells that changed
    are looked at. It used to look at every cell of the table each time one cell was set, so filling a list of 2,500
    terms looked at hundreds of millions of cells and the window froze after every decision."""
    def cells(r0, r1, c0, c1):
        try:
            for r in range(max(0, r0), min(view.rowCount(), r1 + 1)):
                for c in range(max(0, c0), min(view.columnCount(), c1 + 1)):
                    it = view.item(r, c)
                    if it is not None and not it.toolTip() and len(it.text()) > 30:
                        it.setToolTip(it.text())
        except Exception:
            pass
    view.model().rowsInserted.connect(lambda _p, first, last: cells(first, last, 0, view.columnCount() - 1))
    view.model().dataChanged.connect(lambda a, b, *_r: cells(a.row(), b.row(), a.column(), b.column()))
    cells(0, view.rowCount() - 1, 0, view.columnCount() - 1)


def install(app):
    t = ViewTuner(app)                                     # 4.59.3: no installEventFilter on the application
    app._sk_tuner = t
    return t
