"""Long names shown whole (4.357.0; his pick I12, 2026-12-27: "Show full names in Submission Check"). A file's name has no
spaces to wrap at, so a list cuts its end off, and the end is what tells two volumes apart. whole_names(view) lets a
name break after _ - . and before a capital, in the drawing only: the item's own text is not changed."""
import re

from PySide6.QtCore import QRect
from PySide6.QtWidgets import QStyleOptionViewItem, QStyledItemDelegate, QTreeView

BREAK = "\u200b"                                         # a place a line may break; nothing is drawn there
_AT = re.compile(r"(?<=[_\-.])(?=[^\s_\-.])|(?<=[a-z0-9])(?=[A-Z])")


def breakable(text):
    """The text with a break allowed inside its long words (over 20 letters); shorter ones are left whole."""
    return re.sub(r"\S{21,}", lambda m: _AT.sub(BREAK, m.group(0)), text or "")


class WholeName(QStyledItemDelegate):
    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        option.text = breakable(option.text)

    def sizeHint(self, option, index):
        """A tree never makes a row taller for a wrapped line (a table does): the height comes from the column's width, less
        the tree's indent."""
        tree = self.parent()
        if isinstance(tree, QTreeView):
            deep, up = 1 if tree.rootIsDecorated() else 0, index.parent()
            while up.isValid():
                deep, up = deep + 1, up.parent()
            wide = tree.columnWidth(index.column()) - (tree.indentation() * deep if index.column() == 0 else 0)
            option = QStyleOptionViewItem(option)
            option.rect = QRect(0, 0, max(40, wide), 10000)
        return super().sizeHint(option, index)


def whole_names(view, column=None):
    """view: a table or a tree. column: one column, or every column."""
    view.setWordWrap(True)
    d = view._whole_names = WholeName(view)
    if isinstance(view, QTreeView):
        view.header().sectionResized.connect(lambda *_a: view.scheduleDelayedItemsLayout())
    view.setItemDelegate(d) if column is None else view.setItemDelegateForColumn(column, d)
    return d
