"""The Rules page's narrowing controls (RC1 of claude/stationkeeper-rules-direction.md, his card of 2026-12-20 18:36 MT,
"Views, sections, search, chips"; research behind it on that page: Baymard on applied filters, NN/g on filter values and
data tables). One search box and one Filter button above the list; the Filter opens a panel of four groups (From,
Applies, Affects, Required), each value with how many rules it would show, greyed at zero; the filters in use show
beside it as chips that take one group off, with Clear all and "N of M rules". The left side lists the sections and
the open one's categories with counts. The state and the counts are rulefacets'; this file only draws them."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QCheckBox, QFrame, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton,
                               QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

import rulefacets as F
from . import design as D


class FilterPanel(QFrame):
    """The panel the Filter button opens: tick values; Done (or a click outside) closes it."""
    changed = Signal(str, str)

    def __init__(self, parent):
        super().__init__(parent, Qt.Popup)
        self.setObjectName("rulesFilter")
        D.themed(self, lambda t: f"QFrame#rulesFilter{{background:{t['surface']};border:1px solid {t['border_strong']};"
                 f"border-radius:{D.RADIUS['card']}px;}} QLabel[role='count']{{color:{t['muted']};}}")
        v = QVBoxLayout(self); v.setContentsMargins(D.SPACE["l"], D.SPACE["m"], D.SPACE["l"], D.SPACE["m"])
        v.setSpacing(D.SPACE["s"])
        self.grid = QGridLayout(); self.grid.setHorizontalSpacing(D.SPACE["xl"]); self.grid.setVerticalSpacing(2)
        v.addLayout(self.grid)
        self.boxes = {}
        for col, (key, name, vals) in enumerate(F.FACETS):
            self.grid.addWidget(D.label(name, "label", wrap=False), 0, col * 2, 1, 2)
            for row, val in enumerate(vals, 1):
                b = QCheckBox(val)
                b.toggled.connect(lambda _on, k=key, x=val: self.changed.emit(k, x))
                n = QLabel(""); n.setProperty("role", "count"); n.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.grid.addWidget(b, row, col * 2); self.grid.addWidget(n, row, col * 2 + 1)
                self.boxes[(key, val)] = (b, n)
        foot = QHBoxLayout()
        foot.addWidget(D.label("Tick more than one in a group to see either. Groups narrow together.", "muted"), 1)
        self.b_done = D.button("Done", None, lambda: self.hide())
        foot.addWidget(self.b_done)
        v.addLayout(foot)

    def show_counts(self, st, counts):
        for key, pairs in counts.items():
            for val, n in pairs:
                b, lab = self.boxes[(key, val)]
                on = val in st["f"][key]
                b.blockSignals(True); b.setChecked(on); b.blockSignals(False)
                b.setEnabled(on or n > 0)                  # a value that would show nothing is greyed, unless ticked
                lab.setText(str(n))
                lab.setEnabled(on or n > 0)


class FilterBar(QWidget):
    """Search, Filter, the chips, Clear all and the count line, in one row above the list."""
    search_changed = Signal(str)
    open_filter = Signal()
    remove_chip = Signal(str)
    clear_all = Signal()

    def __init__(self):
        super().__init__()
        h = QHBoxLayout(self); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(D.SPACE["s"])
        self.search = QLineEdit(); self.search.setPlaceholderText("Find a rule"); self.search.setClearButtonEnabled(True)
        self.search.setMaximumWidth(280)
        self.search.textChanged.connect(self.search_changed.emit)
        h.addWidget(self.search)
        self.b_filter = QPushButton("Filter"); self.b_filter.setToolTip("Narrow the list by From, Applies, Affects and Required")
        self.b_filter.clicked.connect(self.open_filter.emit)
        h.addWidget(self.b_filter)
        self.chip_row = QHBoxLayout(); self.chip_row.setSpacing(D.SPACE["xs"])
        h.addLayout(self.chip_row)
        self.b_clear = D.button("Clear all", "ghost", lambda: self.clear_all.emit())
        h.addWidget(self.b_clear)
        h.addStretch(1)
        self.count = D.label("", "muted", wrap=False)
        h.addWidget(self.count)
        self.chips = []

    def show_state(self, st, n_shown, n_all):
        for c in self.chips:
            self.chip_row.removeWidget(c); c.hide(); c.setParent(None); c.deleteLater()
        self.chips = []
        for key, text in F.chips(st):
            c = D.Chip(text, "accent", on_remove=lambda _=False, k=key: self.remove_chip.emit(k), remove_tip="Take this filter off")
            c.key = key
            self.chip_row.addWidget(c); self.chips.append(c)
        n = sum(len(v) for v in st["f"].values())
        self.b_filter.setText(f"Filter ({n})" if n else "Filter")
        self.b_clear.setVisible(F.busy(st))
        self.count.setText(f"{n_shown} of {n_all} rules" if n_shown != n_all else f"{n_all} rules")
        if self.search.text() != st["q"]:
            self.search.blockSignals(True); self.search.setText(st["q"]); self.search.blockSignals(False)


class SectionNav(QTreeWidget):
    """Down the left: All sections, Writing, Look, Graphics, Submission, the open one's categories under it, with counts."""
    picked = Signal(str)

    def __init__(self):
        super().__init__()
        self.setColumnCount(2); self.setHeaderHidden(True); self.setRootIsDecorated(False); self.setIndentation(14)
        self.setFocusPolicy(Qt.StrongFocus); self.setMinimumWidth(236); self.setMaximumWidth(300)
        self.setFrameShape(QFrame.NoFrame); self.setObjectName("rulesNav")
        hh = self.header(); hh.setStretchLastSection(False)                # the name takes the room, the count its own
        hh.setSectionResizeMode(0, QHeaderView.Stretch); hh.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        D.themed(self, lambda t: f"QTreeWidget#rulesNav{{background:transparent;border:0;}}"
                 f"QTreeWidget#rulesNav::item{{padding:5px 4px;border-radius:5px;}}"
                 f"QTreeWidget#rulesNav::item:selected{{background:{t['accent_soft']};color:{t['accent_hover']};}}")
        self.itemClicked.connect(lambda it, _c: self.picked.emit(it.data(0, Qt.UserRole)))
        self.currentItemChanged.connect(self._moved)

    def _moved(self, it, _prev):
        if it is not None:                                 # the arrow keys move through the sections too
            self.picked.emit(it.data(0, Qt.UserRole))

    def show_rows(self, rows, nav):
        self.blockSignals(True)
        self.clear()
        parent, pick = None, None
        for nid, name, n, is_sec in rows:
            it = QTreeWidgetItem([name, str(n)])
            it.setData(0, Qt.UserRole, nid)
            it.setTextAlignment(1, Qt.AlignRight | Qt.AlignVCenter)
            f = it.font(0); f.setBold(is_sec); it.setFont(0, f)
            if not n:
                for c in (0, 1):
                    it.setForeground(c, D.color("faint"))
            if is_sec or parent is None:
                self.addTopLevelItem(it); parent = it
            else:
                parent.addChild(it)
            if nid == nav:
                pick = it
        self.expandAll()
        if pick is not None:
            self.setCurrentItem(pick)
        self.blockSignals(False)
