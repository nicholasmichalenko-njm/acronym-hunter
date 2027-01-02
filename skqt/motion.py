"""4.241.0 (LF2, the look and feel direction, his card L3 2026-12-18 20:15 MT "Small, on everything you can click"):
small motion that says a thing can be clicked and that it heard you. The menu marker slides to the item picked; a
button's plus turns a quarter on hover (like Graphics Review's upload plus); a card or a number that opens something
lifts a little on hover and a number shows its arrow; buttons press in (the style sheet); tooltips wait half a second.
83 to 250 ms, fast out and slow in (Microsoft's timing). All of it is off when Windows' animation effects are off
(Settings > Accessibility > Visual effects), or with SK_MOTION=0. Qt style sheets have no transitions, so each
movement is a small animation here. Rules only (No AI); nothing leaves the PC."""
import os
import sys

from PySide6.QtCore import QEasingCurve, QEvent, QObject, QPointF, QPropertyAnimation, QRect, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QCalendarWidget, QGraphicsDropShadowEffect, QHeaderView, QProxyStyle, QPushButton, QStyle, QStyleFactory, QWidget

FAST, MID, SLOW = 83, 167, 250            # ms: Windows motion timing (Microsoft Learn, Timing and easing)
TIP_WAIT = 500                            # ms before a tooltip shows
_state = {"on": None}


def _windows_animates():
    """Windows' "Animation effects" switch (SPI_GETCLIENTAREAANIMATION); True off Windows or when it cannot be read."""
    if sys.platform != "win32":
        return True
    try:
        import ctypes
        val = ctypes.c_int(1)
        ok = ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(val), 0)
        return bool(val.value) if ok else True
    except Exception:                     # noqa: BLE001  a setting that cannot be read leaves motion on
        return True


def enabled():
    """Motion on or off: SK_MOTION (0 or 1, tests and support) wins, else Windows' animation effects."""
    want = os.environ.get("SK_MOTION", "").strip()
    if want in ("0", "1"):
        return want == "1"
    if _state["on"] is None:
        _state["on"] = _windows_animates()
    return _state["on"]


def ms(duration):
    """A duration, or 0 when motion is off (the end state at once)."""
    return duration if enabled() else 0


def curve():
    return QEasingCurve(QEasingCurve.OutCubic)    # fast out, slow in


# ------------------------------------------------------------------ tooltips wait half a second
class _Waits(QProxyStyle):
    """What only matters once a window is up: the tooltips' wait, and room for a menu entry's words in title case. A style of
    its own under _Style, so that it can be out of the way while a window is built: Qt asks for a hint or a size some 250,000
    times then, and each of them came here (4.383.0, D46)."""

    def styleHint(self, hint, option=None, widget=None, data=None):
        if hint == QStyle.SH_ToolTip_WakeUpDelay:
            return TIP_WAIT
        return super().styleHint(hint, option, widget, data)

    def sizeFromContents(self, ct, option, size, widget=None):
        got = super().sizeFromContents(ct, option, size, widget)
        from . import titlecase as TC
        return TC.wider(ct, option, got, widget)


class _Style(QProxyStyle):
    def waits(self, on):
        """Tooltips wait TIP_WAIT ms, or (while a window is built) Qt's own time. Draws nothing again."""
        fusion = QStyleFactory.create("Fusion")
        now = _Waits(fusion) if on else fusion
        self.setBaseStyle(now)
        self._base = now                                   # held here: Python would let go of it, and Qt put a plain one in its place

    # 4.290.0: titles and button text drawn in title case (skqt/titlecase.py); the words in the code stay as written
    def drawItemText(self, painter, rect, flags, pal, enabled, text, role=None):
        from . import titlecase as TC
        text, font = TC.item_text(painter, rect, flags, text)
        from . import fitwords
        flags = fitwords.flags_for(painter, flags)    # 4.324.0: a button's words may use its padding
        if font is not None:
            painter.save(); painter.setFont(font)
        try:
            if role is None:
                super().drawItemText(painter, rect, flags, pal, enabled, text)
            else:
                super().drawItemText(painter, rect, flags, pal, enabled, text, role)
        finally:
            if font is not None:
                painter.restore()

    def drawPrimitive(self, element, option, painter, widget=None):
        """4.309.0 (FA-1): a check box or an option button is seen while it is empty (skqt/boxes.py)."""
        from . import boxes
        if element in boxes.KINDS:
            return boxes.paint(element, option, painter)
        return super().drawPrimitive(element, option, painter, widget)

    def standardIcon(self, which, option=None, widget=None):
        """4.310.0: a calendar's month arrows in the page's text color (Qt's own are black, unseen in the dark look)."""
        if which in (QStyle.SP_ArrowLeft, QStyle.SP_ArrowRight) and isinstance(widget, QCalendarWidget):
            return _month_arrow(which == QStyle.SP_ArrowRight)
        return super().standardIcon(which, option, widget)

    def drawControl(self, element, option, painter, widget=None):
        if element in (QStyle.CE_MenuItem, QStyle.CE_MenuBarItem):
            from . import titlecase as TC
            option = TC.menu_option(option, widget)
        elif element == QStyle.CE_ItemViewItem:
            from . import titlecase as TC
            option = TC.row_option(option, widget)
        return super().drawControl(element, option, painter, widget)

    def polish(self, what):
        """4.292.0 (his words 2026-12-21 20:00 MT: "The justification of the headers and the content beneath them needs to be
        the same"): a table's headings start at the left, as its cells do (Qt centers them). A column whose cells are
        right or center says so with design.head_like."""
        if isinstance(what, QHeaderView) and what.orientation() == Qt.Horizontal:
            what.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        elif isinstance(what, QPushButton):           # 4.324.0: a button Qt made itself (a question's Update now)
            from . import fitwords
            fitwords.own_room(what)
        return super().polish(what)


def style():
    """Fusion, with tooltips that wait TIP_WAIT ms."""
    s = _Style(QStyleFactory.create("Fusion"))
    s.waits(True)
    return s


# ------------------------------------------------------------------ the menu marker
class RailMarker(QWidget):
    """A short bar on the menu's left edge that slides to the item picked (SLOW ms). It sits in the menu's own widget,
    so it scrolls with the items."""

    def __init__(self, rail, group):
        super().__init__(rail)
        self.group = group
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setFixedWidth(3)
        self.anim = QPropertyAnimation(self, b"geometry", self)
        self.anim.setEasingCurve(curve())
        self.anim.finished.connect(self.follow)       # a menu laid out again while it slid: land on the item as it is now
        self.hide()
        group.buttonToggled.connect(self._toggled)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        from . import design as D
        p.setBrush(QColor(D.tokens()["rail_sel_bar"]))
        p.drawRoundedRect(self.rect(), 1.5, 1.5)
        p.end()

    def target(self, b):
        """Where the marker sits for button b: its left edge, inset a little top and bottom, in the menu's coordinates."""
        top = b.mapTo(self.parentWidget(), b.rect().topLeft())
        return QRect(top.x(), top.y() + 6, 3, max(8, b.height() - 12))

    def _toggled(self, b, on):
        if on:
            self.move_to(b)

    def move_to(self, b):
        if b is None or not b.isVisible():
            self.hide()
            return
        end = self.target(b)
        self.anim.stop()
        if not self.isVisible() or not ms(SLOW):
            self.setGeometry(end)
            self.show(); self.raise_()
            return
        self.anim.setDuration(SLOW)
        self.anim.setStartValue(self.geometry())
        self.anim.setEndValue(end)
        self.raise_()
        self.anim.start()

    def follow(self):
        """After the menu is laid out again (an item shown or hidden), sit on the checked item at once."""
        self.anim.stop()
        b = self.group.checkedButton()
        if b is None or not b.isVisible():
            self.hide()
        else:
            self.setGeometry(self.target(b)); self.show(); self.raise_()


class _Relayout(QObject):
    def __init__(self, marker):
        super().__init__(marker)
        self.marker = marker

    def eventFilter(self, obj, e):
        if e.type() in (QEvent.Resize, QEvent.LayoutRequest, QEvent.Show) and self.marker.anim.state() != QPropertyAnimation.State.Running:
            self.marker.follow()
        return False


def rail_marker(rail, group):
    m = RailMarker(rail, group)
    rail.installEventFilter(_Relayout(m))
    return m


def _month_arrow(right, size=16):
    from . import design as D
    pm = QPixmap(size * 2, size * 2); pm.setDevicePixelRatio(2); pm.fill(Qt.transparent)
    p = QPainter(pm); p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor(D.tokens()["text"]), 2.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    a, b = (6, 10) if right else (10, 6)
    p.drawPolyline([QPointF(a, 4), QPointF(b, 8), QPointF(a, 12)]); p.end()
    return QIcon(pm)


# ------------------------------------------------------------------ a plus that turns
def _plus_icon(t, color, size=14):
    pm = QPixmap(size * 2, size * 2)
    pm.setDevicePixelRatio(2)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(size / 2, size / 2)
    p.rotate(90 * t)
    p.setPen(QPen(QColor(color), 2.0, Qt.SolidLine, Qt.RoundCap))
    r = size / 2 - 2.5
    p.drawLine(QPointF(-r, 0), QPointF(r, 0))
    p.drawLine(QPointF(0, -r), QPointF(0, r))
    p.end()
    return QIcon(pm)


class PlusTurn(QObject):
    """A button whose text starts "+ ": the plus is drawn as an icon that turns a quarter on hover (MID ms)."""

    def __init__(self, button):
        super().__init__(button)
        self.b = button
        self.t = 0.0
        from PySide6.QtWidgets import QAbstractButton
        own_text, own_set = QAbstractButton.text, QAbstractButton.setText
        button.setAccessibleName(own_text(button))
        own_set(button, own_text(button)[2:])
        # the words keep their "+ " for everyone who reads them from Python (pages and tests find "+ Volume");
        # only the drawing loses it, since the icon is the plus
        button.text = lambda: "+ " + own_text(button)
        button.setText = lambda s: own_set(button, s[2:] if str(s).startswith("+ ") else s)
        button.setProperty("plus", True)
        self.anim = QVariantAnimation(self)
        self.anim.setEasingCurve(curve())
        self.anim.valueChanged.connect(self._at)
        button.installEventFilter(self)
        self._at(0.0)

    def _ink(self):
        from . import design as D
        t = D.tokens()
        kind = self.b.property("kind")
        return t["go_fg"] if kind == "primary" else t["accent"] if kind == "ghost" else t["text"]

    def _at(self, v):
        self.t = float(v)
        self.b.setIcon(_plus_icon(self.t, self._ink()))

    def _go(self, to):
        self.anim.stop()
        if not ms(MID):
            self._at(to); return
        self.anim.setDuration(MID)
        self.anim.setStartValue(self.t)
        self.anim.setEndValue(to)
        self.anim.start()

    def eventFilter(self, obj, e):
        if e.type() == QEvent.Enter and self.b.isEnabled():
            self._go(1.0)
        elif e.type() == QEvent.Leave:
            self._go(0.0)
        elif e.type() in (QEvent.StyleChange, QEvent.PaletteChange):
            self._at(self.t)
        return False


def plus_turn(button):
    if button.text().startswith("+ ") and button.property("plus") is not True:
        PlusTurn(button)
    return button


# ------------------------------------------------------------------ cards and numbers lift
class Lift(QObject):
    """A clickable card or number lifts a little on hover: a soft shadow grows under it (MID ms) and goes on leave.
    on_hover(bool), when given, is told too (a number shows its arrow)."""

    def __init__(self, w, on_hover=None):
        super().__init__(w)
        self.w = w
        self.on_hover = on_hover
        self.v = 0.0
        self.fx = None
        self.anim = QVariantAnimation(self)
        self.anim.setEasingCurve(curve())
        self.anim.valueChanged.connect(self._at)
        w.setAttribute(Qt.WA_Hover)
        w.installEventFilter(self)

    def _at(self, v):
        self.v = float(v)
        if self.v <= 0.01:
            if self.fx is not None:
                self.w.setGraphicsEffect(None)            # no effect at rest: nothing extra to draw
                self.fx = None
            return
        if self.fx is None:
            self.fx = QGraphicsDropShadowEffect(self.w)
            self.fx.setColor(QColor(0, 0, 0, 110))
            self.w.setGraphicsEffect(self.fx)
        self.fx.setBlurRadius(18 * self.v)
        self.fx.setOffset(0, 3 * self.v)

    def _go(self, to):
        self.anim.stop()
        if not ms(MID):
            self._at(0.0)                                 # no motion: no lift (the pointer cursor still says it opens)
            return
        self.anim.setDuration(MID)
        self.anim.setStartValue(self.v)
        self.anim.setEndValue(to)
        self.anim.start()

    def eventFilter(self, obj, e):
        if e.type() == QEvent.Enter:
            self._go(1.0)
            if self.on_hover:
                self.on_hover(True)
        elif e.type() == QEvent.Leave:
            self._go(0.0)
            if self.on_hover:
                self.on_hover(False)
        return False


def lift(w, on_hover=None):
    if getattr(w, "_sk_lift", None) is None:
        w._sk_lift = Lift(w, on_hover)
    return w._sk_lift
