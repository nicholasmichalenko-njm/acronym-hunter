"""One orange button a page (4.309.0, the page audit's fix 2; claude/stationkeeper-look-and-feel-direction.md): the page's
next step, last on the right of the top bar, with the item where a person works through a list, or in the middle of a
page with nothing on it. A page that can show two of them says here which one gives way.
kind(button, name)            the button's look, changed after it was made ("primary", None)
only(main, *others)           main is the orange one, the others plain
gives_way(button, empty)      while the empty page's own button shows, this one is plain (hide=True: not shown, for the
                              same action in both places)
tests/qt_screenrules.py counts them on every page."""
from PySide6.QtCore import QEvent, QObject


def kind(b, name):
    if (b.property("kind") or None) != (name or None):
        b.setProperty("kind", name or None)
        b.style().unpolish(b); b.style().polish(b); b.update()
    return b


def only(main, *others):
    for b in others:
        if b is not None and b is not main:
            kind(b, None)
    return kind(main, "primary") if main is not None else None


class _Way(QObject):
    def __init__(self, b, empty, hide, when):
        super().__init__(b)
        self.b, self.empty, self.hide, self.when = b, empty, hide, when
        empty.installEventFilter(self)
        self.again()

    def again(self, *_a):
        self.set(not self.empty.isHidden())

    def set(self, empty_on):
        empty_on = empty_on and (self.when is None or bool(self.when()))
        if self.hide:
            self.b.setVisible(not empty_on)
        else:
            kind(self.b, None if empty_on else "primary")

    def eventFilter(self, _o, e):
        if QEvent is None:                                 # the app is closing (nameroom says why)
            return False
        if e.type() in (QEvent.ShowToParent, QEvent.HideToParent):
            self.set(e.type() == QEvent.ShowToParent)
        return False


def gives_way(b, empty, hide=False, when=None):
    """when: a second condition (the tab that holds the empty page is the one in view); call .again() as it changes."""
    return _Way(b, empty, hide, when)
