"""The command bar (3.74.0, claude/stationkeeper-simplify-decisions-2026-11-06.md decision 1): one screen's commands in
one row. One main button (the screen's job, on the right), at most four more commands, then one More menu for the rest
(one level, labeled) and one Export menu for every output. tests/qt_screenrules.py holds every bar to MAX.
4.364.0 (item 282, his pick "I8 Keep main buttons on the screen"): with less room than its buttons need, a bar goes on
to a second line; the main button stays at the right edge."""
from PySide6.QtWidgets import QMenu, QPushButton, QSizePolicy, QWidget

from . import design as D
from .adaptive import FlowLayout

MAX = 5                                   # visible commands in a bar, the main one included (More and Export are menus)


class CommandBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("commandbar")
        h = FlowLayout(self, D.SPACE["s"])
        self.row = h
        self.commands = []                # the visible buttons that count toward MAX
        self._n = 0
        self.main = None
        self.more_menu = QMenu(self)
        self.export_menu = QMenu(self)
        self.b_more = D.button("More", None, None, "Everything else this screen does")
        self.b_more.setMenu(self.more_menu)
        self.b_export = D.button("Export", None, None, "Every file this screen makes")
        self.b_export.setMenu(self.export_menu)
        self.b_more.setVisible(False); self.b_export.setVisible(False)
        h.addWidget(self.b_more); h.addWidget(self.b_export)

    def add(self, text, fn, tip=""):
        """A command in the bar (before More and Export)."""
        b = D.button(text, None, fn, tip)
        self.row.insertWidget(self._n, b)
        self._n += 1
        self.commands.append(b)
        return b

    def add_menu(self, text, tip=""):
        """A command that opens a menu of its own (+ Add): one command in the bar. Returns the menu."""
        b = D.button(text, None, None, tip)
        m = QMenu(b); m.setToolTipsVisible(True); b.setMenu(m)
        self.row.insertWidget(self._n, b)
        self._n += 1
        self.commands.append(b)
        return m

    def one_row(self):
        """Beside words that wrap: the words give way, not the bar."""
        self.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Preferred)
        return self

    def primary(self, text, fn, tip=""):
        """The screen's one main button, on the right."""
        b = D.button(text, "primary", fn, tip)
        self.row.addRight(b)
        self.main = b
        self.commands.append(b)
        return b

    def main_to(self, row):
        """4.309.0: the main button ends this row, on the right, when the bar shares the row with more controls."""
        self.row.removeWidget(self.main)
        (getattr(row, "addRight", None) or row.addWidget)(self.main)
        return self.main

    def more(self, text, fn=None, tip="", checkable=False):
        a = self.more_menu.addAction(text)
        if tip:
            a.setToolTip(tip)
        a.setCheckable(checkable)
        if fn is not None and checkable:
            a.toggled.connect(fn)
        elif fn is not None:
            a.triggered.connect(lambda *_x: fn())
        self.more_menu.setToolTipsVisible(True)
        self.b_more.setVisible(True)
        return D._made_here(a, fn)        # 4.105.0: a note can say this entry does what a button does

    def more_sep(self):
        self.more_menu.addSeparator()

    def export(self, text, fn, tip=""):
        a = self.export_menu.addAction(text)
        if tip:
            a.setToolTip(tip)
        a.triggered.connect(lambda *_x: fn())
        self.export_menu.setToolTipsVisible(True)
        self.b_export.setVisible(True)
        return D._made_here(a, fn)

    def action(self, text):
        """A More or Export item by its words (tests, and the Guide)."""
        for m in (self.more_menu, self.export_menu):
            for a in m.actions():
                if a.text() == text:
                    return a
        return None

    def visible_commands(self):
        return [b for b in self.commands if (b.isVisibleTo(self) if self.isAncestorOf(b) else not b.isHidden())]

    def labels(self):
        return [b.text() for b in self.commands] + [a.text() for a in self.more_menu.actions() if a.text()] + \
               [a.text() for a in self.export_menu.actions() if a.text()]
