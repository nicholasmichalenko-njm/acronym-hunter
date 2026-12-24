"""4.324.0: a button is always wide enough for its words (his words 2026-12-23 13:06 MT: "Just make sure buttons and such
are shaped and sized to avoid this and that scaling the app doesnt cause this either").

Qt sizes a button by the words as the code wrote them, in the button's resting look. Three things drew wider than that:
the words in title case on a button Qt makes itself (Update Now and Not Now in a question: Qt never asks Python for
its size), the 2 px edge of the button the keyboard is on, and the heavier letters of a button that is picked. Here
a button's size takes all three in, so it does not change size when it is picked or reached with Tab. A button a page
squeezes narrower than that anyway draws into its own padding, then a little tighter, then ends in "...": its words are
never cut through a letter. Rules only; nothing leaves the PC."""
EDGE = 4             # the thicker edge (1 px more each side) and 2 px for letters that round up at 90 to 150%
SPILL = 8            # how much of its padding (12 px a side) a button's words may use in all
PAD = 24             # design.qss: a button's padding, left and right
TAB_SPILL = 8        # and a tab's
HEAVY = 600          # design.qss and the pages' own styles: the weight of a main button and of one that is picked


def is_button(w):
    from PySide6.QtWidgets import QPushButton, QToolButton
    return isinstance(w, (QPushButton, QToolButton))


def _shown(w):
    """The button's words as drawn: in title case unless they are data."""
    from . import titlecase as TC
    text = w.text() or ""
    return TC.tc(text) if TC.widget_wants(w) else text


def _width(font, text):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QFontMetrics
    return QFontMetrics(font).size(Qt.TextShowMnemonic, text).width()


def _heavy(font):
    from PySide6.QtGui import QFont
    if font.weight() >= HEAVY:
        return font
    f = QFont(font)
    f.setWeight(QFont.Weight(HEAVY))
    return f


def _bare(w):
    """A tool button that shows only its picture."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QToolButton
    return isinstance(w, QToolButton) and w.toolButtonStyle() == Qt.ToolButtonIconOnly and not w.icon().isNull()


def more_room(w):
    """How much wider than Qt's own answer a button has to be."""
    text = w.text() or ""
    if not text.strip() or _bare(w):
        return 0
    font = w.font()
    need = _width(_heavy(font) if w.isCheckable() else font, _shown(w))
    return max(0, need - _width(font, text)) + EDGE


def button_hint(orig):
    def hint(self, *a):
        s = orig(self, *a)
        try:
            s.setWidth(s.width() + more_room(self))
        except RuntimeError:                         # the button is gone
            pass
        return s
    hint._sk_title = True
    return hint


def tab_hint(orig):
    def hint(self, i, *a):
        s = orig(self, i, *a)
        try:
            from . import titlecase as TC
            text = self.tabText(i) or ""
            if text:
                f = _heavy(self.font())
                t = TC.tc(text) if TC.widget_wants(self) else text
                s.setWidth(s.width() + max(0, _width(f, t) - _width(self.font(), text)) + EDGE // 2)   # Qt measured the plain weight
        except RuntimeError:
            pass
        return s
    hint._sk_title = True
    return hint


def own_room(b):
    """A button Qt made (a question's, a file window's): its least width set from its words, since Qt does not ask
    button_hint for it. Called by the style as the button first gets its look."""
    import shiboken6
    from PySide6.QtGui import QFont
    from . import design as D
    if shiboken6.createdByPython(b) or not (b.text() or "").strip():
        return
    f = QFont(D.UI_FONT, D.TYPE["body"])
    f.setWeight(QFont.Weight(HEAVY))
    want = _width(f, _shown(b)) + PAD + EDGE + 2
    if not b.icon().isNull():
        want += b.iconSize().width() + 4
    if b.minimumWidth() < want:
        b.setMinimumWidth(want)


def fit(painter, rect, flags, text, t):
    """(the words to draw, a narrower font or None) for a button or a drop-down: as they are when they fit (its padding may help),
    else a little tighter (at most 8%), else as many as fit and "..."."""
    from PySide6.QtCore import Qt
    if int(flags) & Qt.TextWordWrap.value or "\n" in t:
        return t, None
    room = rect.width() + _spill(painter, rect)
    if _width(painter.font(), t) <= room:
        return t, None
    from PySide6.QtGui import QFont, QFontMetrics
    for pct in (98, 96, 94, 92):
        f = QFont(painter.font())
        f.setLetterSpacing(QFont.PercentageSpacing, pct)
        if _width(f, t) <= room:
            return t, f
    return QFontMetrics(painter.font()).elidedText(t, Qt.ElideRight, max(0, room), Qt.TextShowMnemonic.value), None


def smaller(font, text, room):
    """The largest font no smaller than a card's title that fits the words in the room; None when none does."""
    from PySide6.QtGui import QFont, QFontMetrics
    from . import design as D
    f = QFont(font)
    size = int(font.pointSizeF())
    while size > D.TYPE["title"]:
        size -= 1
        f.setPointSize(size)
        if QFontMetrics(f).horizontalAdvance(text) <= room:
            return f
    return None


def _spill(painter, rect):
    """The part of the button's own padding its words may use: never onto its edge (a drop-down has its arrow there)."""
    if not is_button(painter.device()):
        return 0
    return max(0, min(SPILL, painter.device().width() - 6 - rect.width()))


def flags_for(painter, flags):
    """A button's words are not cut at the edge of their box: fit() has already kept them inside the button."""
    from PySide6.QtCore import Qt
    try:
        dev = painter.device()
    except RuntimeError:
        return flags
    from PySide6.QtWidgets import QTabBar
    return int(flags) | Qt.TextDontClip.value if is_button(dev) or isinstance(dev, QTabBar) else flags
