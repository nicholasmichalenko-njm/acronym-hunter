"""A row of controls that wraps (2.86.0; its own file since 4.364.0, so Graphics Review for Authors can use it without the
rest of adaptive.py, which its build leaves out)."""
from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtWidgets import QCheckBox, QLabel, QLayout, QWidgetItem


class FlowLayout(QLayout):
    """A row of controls that wraps onto the next line when the window is too narrow. addStretch is accepted (it ends a
    group: the next controls start after a wider gap) so a QHBoxLayout can be swapped for it."""

    def __init__(self, parent=None, spacing=8, center=False):
        super().__init__(parent)
        self._items = []
        self._center = center                       # 4.364.0: each line in the middle of the row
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
        i = max(0, min(i, len(self._items)))
        self._gap_after = {g + 1 if g >= i else g for g in self._gap_after}
        self._items.insert(i, QWidgetItem(w))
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
        sp, row = self.spacing(), []
        for k, it in enumerate(self._items):
            if it.isEmpty():
                continue
            hint = it.sizeHint()
            if hint.width() > rect.width():           # 4.364.0: a control wider than the whole row takes the row, never more
                hint.setWidth(max(rect.width(), it.minimumSize().width()))
            if it.hasHeightForWidth():                # 3.20.3: wrapped text (a tile's caption) gets the height it needs
                hint = QSize(hint.width(), max(hint.height(), it.heightForWidth(hint.width())))
            nx = x + hint.width()
            if nx > rect.right() + 1 and line > 0:
                self._level(row, rect, line)
                x, y, line, row = rect.x(), y + line + sp, 0, []
                nx = x + hint.width()
            if self._right is not None and it.widget() is self._right:
                x = max(x, rect.right() + 1 - hint.width()); nx = x + hint.width()
            if not test:
                it.setGeometry(QRect(QPoint(x, y), hint)); row.append(it)
            x = nx + sp + (sp * 2 if k in self._gap_after else 0)
            line = max(line, hint.height())
        self._level(row, rect, line)
        return y + line - rect.y()

    def _level(self, row, rect, tall):
        """A finished line: its words level with the middle of its buttons, and the line moved to the middle of the row
        when the row is a centered one."""
        for it in row:
            if isinstance(it.widget(), (QCheckBox, QLabel)) and it.geometry().height() < tall:
                it.setGeometry(it.geometry().translated(0, (tall - it.geometry().height()) // 2))
        if self._center and row:
            by = (rect.right() - row[-1].geometry().right()) // 2
            for it in row:
                it.setGeometry(it.geometry().translated(max(0, by), 0))
