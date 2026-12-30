"""A button with more than one way to do its job (4.376.0): a click does the usual one, the arrow at its right end lists
them. One button in the bar, so Documents keeps to five (house rule 8) with Add a Folder... at hand.

split(button, [(words, fn, tip), ...])   the arrow, its menu, and the same menu on a right-click and on Down"""
from PySide6.QtCore import QEvent, QObject, QPointF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QMenu

EDGE = 34                                                    # how much of the right end is the arrow's


def _arrow(ink):
    pm = QPixmap(48, 48); pm.setDevicePixelRatio(3); pm.fill(Qt.transparent)
    p = QPainter(pm); p.setRenderHint(QPainter.Antialiasing)
    line = QColor(ink); line.setAlpha(90)
    p.setPen(QPen(line, 1)); p.drawLine(QPointF(1.5, 0), QPointF(1.5, 16))
    p.setPen(QPen(QColor(ink), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPolyline(QPolygonF([QPointF(7, 6), QPointF(10.5, 9.8), QPointF(14, 6)])); p.end()
    return QIcon(pm)


class _Split(QObject):
    def __init__(self, button, menu):
        super().__init__(button)
        self.b, self.menu = button, menu
        button.installEventFilter(self)

    def show(self):
        self.menu.popup(self.b.mapToGlobal(self.b.rect().bottomLeft()))

    def eventFilter(self, b, e):
        t = e.type()
        if t in (QEvent.MouseButtonPress, QEvent.MouseButtonDblClick) and e.button() == Qt.LeftButton and b.isEnabled() \
                and e.position().x() >= b.width() - EDGE:
            self.show()
            return True
        if t == QEvent.ContextMenu and b.isEnabled() or t == QEvent.KeyPress and e.key() == Qt.Key_Down:
            self.show()
            return True
        return False


def split(button, ways, ink=""):
    from . import design as D
    menu = QMenu(button); menu.setToolTipsVisible(True)
    for text, fn, tip in ways:
        a = menu.addAction(text); a.setToolTip(tip); a.triggered.connect(lambda _c=False, f=fn: f())
    button.setLayoutDirection(Qt.RightToLeft)                # the arrow is at the right end
    button.setIcon(_arrow(ink or D.tokens()["go_fg" if button.property("kind") == "primary" else "text"])); button.setIconSize(QSize(16, 16))
    button.setToolTip((button.toolTip() + ". " if button.toolTip() else "") + "The arrow lists the other ways.")
    button.split = _Split(button, menu)
    return menu
