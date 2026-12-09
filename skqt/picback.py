"""The background behind a picture with see-through parts (4.168.3, PB1; Nicholas 2026-12-09 11:26 MT: "some images are
pngs which makes them unreadable. Can the background of the preview be black to accommodate images without backgrounds").

attach(view) is called by every picture preview (foundview.PicView). A picture with see-through parts is shown on the
background that contrasts with its ink: white under dark ink, black under light ink. A small button on the picture
changes it by hand: automatic, white, black, squares. The choice holds for every preview until the app closes. A
picture with no see-through parts is shown as before, and the button stays away. Plain Qt; no AI."""
from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QBrush, QColor, QPainter, QPixmap
from PySide6.QtWidgets import QToolButton

MODES = ("automatic", "white", "black", "squares")
PLAIN = "#3A3F47"           # the preview's own background
MODE = {"now": MODES[0]}


def clear_parts(qimg):
    """True when the picture has see-through parts."""
    if qimg is None or qimg.isNull() or not qimg.hasAlphaChannel():
        return False
    small = qimg.scaled(48, 48)
    return any(small.pixelColor(x, y).alpha() < 200 for x in range(small.width()) for y in range(small.height()))


def ink_is_light(qimg):
    """The picture's own ink, where it is not see-through: light (True) or dark."""
    small = qimg.scaled(48, 48)
    tot = n = 0
    for x in range(small.width()):
        for y in range(small.height()):
            c = small.pixelColor(x, y)
            if c.alpha() >= 200:
                tot += 0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue(); n += 1
    return bool(n) and tot / n > 140


def _squares():
    pm = QPixmap(16, 16); pm.fill(QColor("#ffffff"))
    p = QPainter(pm); p.fillRect(0, 0, 8, 8, QColor("#c8c8c8")); p.fillRect(8, 8, 8, 8, QColor("#c8c8c8")); p.end()
    return QBrush(pm)


def brush(qimg, mode=None):
    mode = mode or MODE["now"]
    if not clear_parts(qimg):
        return QBrush(QColor(PLAIN))
    if mode == "squares":
        return _squares()
    if mode == "automatic":
        mode = "black" if ink_is_light(qimg) else "white"
    return QBrush(QColor("#ffffff" if mode == "white" else "#000000"))


def apply(view):
    img = getattr(view, "pb_img", None)
    view.setBackgroundBrush(brush(img))
    view.pb_button.setText(f"Background: {MODE['now']}")
    view.pb_button.setVisible(clear_parts(img))
    view.pb_button.adjustSize()
    view.pb_button.move(max(0, view.viewport().width() - view.pb_button.width() - 6), 6)


def cycle(view):
    MODE["now"] = MODES[(MODES.index(MODE["now"]) + 1) % len(MODES)]
    apply(view)
    return MODE["now"]


class _Keep(QObject):
    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.Resize and getattr(obj, "pb_button", None) is not None:
            b = obj.pb_button
            b.move(max(0, obj.viewport().width() - b.width() - 6), 6)
        return False


def attach(view):
    view.setBackgroundBrush(QBrush(QColor(PLAIN)))
    view.pb_img = None
    view.pb_button = QToolButton(view)
    view.pb_button.setCursor(Qt.PointingHandCursor)
    view.pb_button.setToolTip("This picture has see-through parts. The background behind it: chosen by itself to contrast "
                              "with the picture, or white, black or squares. A press changes it, in every preview")
    view.pb_button.clicked.connect(lambda: cycle(view))
    view.pb_button.setVisible(False)
    view._pb_keep = _Keep(view); view.installEventFilter(view._pb_keep)
    drawn = view.set_picture

    def set_picture(qimg, boxes, *a, **k):
        view.pb_img = qimg
        r = drawn(qimg, boxes, *a, **k)
        apply(view)
        return r
    view.set_picture = set_picture
    return view
