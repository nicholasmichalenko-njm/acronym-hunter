"""4.276.0: when a drag on Decide's page keeps the open card.

His card 2026-12-21 15:54 MT, "Drag always replaces the card": any drag on the page opens the card for what was dragged
over. The one exception is SF18 (4.168.1, his words 2026-12-09: "When I have a found item selected, I often need to
select text in the preview window near it to copy it and paste it into the definition"): when the card's meaning box
had the cursor just before the drag, the drag only selects the words, for Copy or Use as the meaning. Working on the
card's other controls, or a new card, ends that."""
from PySide6.QtWidgets import QApplication


def _meaning_box(op):
    b = getattr(op, "bar", None)
    if b is None:
        return None
    return getattr(b, "typed", None) or getattr(b, "dfn", None)


def _on_page(op, w):
    page = (op.text, op.text.viewport(), op.view, op.view.viewport())
    return w is not None and any(w is p for p in page)


def watch(op):
    """Follow the cursor: from the meaning box onto the page keeps the card; anywhere else (but the page) ends it."""
    op.from_meaning = False

    def moved(old, new):
        try:
            if _on_page(op, new):
                if old is not None and old is _meaning_box(op):
                    op.from_meaning = True
            elif new is not None:
                op.from_meaning = False
        except RuntimeError:                        # the card or the page was closed meanwhile
            op.from_meaning = False

    QApplication.instance().focusChanged.connect(moved)
    return moved


def fresh(op):
    """A card was opened: a drag replaces it until its meaning box is used."""
    op.from_meaning = False


def keeps(op):
    """True when a drag only selects words and the open card stays (the meaning box was in use)."""
    return bool(getattr(op, "sel", None)) and getattr(op, "bar", None) is not None and bool(getattr(op, "from_meaning", False))
