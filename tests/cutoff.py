"""4.324.0: finds words a window draws cut off. watch() (before the app's style is made) looks at every piece of text the
style draws: a button's, a tab's, a check box's and a plain label's. cut() gives the ones that were drawn wider or
taller than their room, or shortened to "...", on widgets still on screen at that size. Not a test itself."""
from PySide6.QtCore import QRect, Qt

SEEN = {}


def watch():
    from skqt import motion as M, titlecase as TC
    old = M._Style.drawItemText

    def draw(self, painter, rect, flags, pal, enabled, text, role=None):
        _note(TC, painter, rect, int(flags), text)
        old(self, painter, rect, flags, pal, enabled, text, role)
    M._Style.drawItemText = draw


def _note(TC, painter, rect, flags, text):
    from PySide6.QtGui import QFontMetrics
    from PySide6.QtWidgets import QAbstractButton, QTabBar, QWidget
    w = painter.device()
    if not text or not isinstance(w, QWidget):
        return
    t, f = TC.item_text(painter, rect, flags, text)
    fm = QFontMetrics(f) if f is not None else painter.fontMetrics()
    if flags & Qt.TextWordWrap.value:
        r = fm.boundingRect(QRect(0, 0, rect.width(), 100000), flags & ~Qt.AlignVertical_Mask.value, t)
    else:
        r = fm.size(Qt.TextShowMnemonic, t)
    room = rect.width()
    try:
        from skqt import fitwords
        free = bool(fitwords.flags_for(painter, flags) & Qt.TextDontClip.value)      # drawn past its box, not cut there
    except ImportError:
        free = False
    if free and isinstance(w, QAbstractButton):       # a button may use a little of its padding, never its edge
        room = max(room, min(room + 8, w.width() - 6))
    elif free and isinstance(w, QTabBar):
        room += 8
    key = (id(w), w.width(), w.height(), text)
    if r.width() > room or r.height() > rect.height() + 2 or (t.endswith("\u2026") and not text.endswith("\u2026")):
        SEEN[key] = (w, t, r.width(), room, r.height(), rect.height())
    else:
        SEEN.pop(key, None)


def _where(w):
    out = []
    p = w.parentWidget()
    while p is not None and len(out) < 4:
        out.append(type(p).__name__ + ("#" + p.objectName() if p.objectName() else ""))
        p = p.parentWidget()
    return " < ".join(out)


def cut(clear=True):
    """[(kind, words, needs, room, tall, height, where)] of what is on screen now."""
    import shiboken6
    out = []
    for key, (w, t, need, room, tall, high) in list(SEEN.items()):
        if shiboken6.isValid(w) and w.isVisible() and (w.width(), w.height()) == key[1:3]:
            out.append((type(w).__name__, t, need, room, tall, high, _where(w)))
    if clear:
        SEEN.clear()
    return out
