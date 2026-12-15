"""Folder icons in their colors, and Color... on a folder's right-click on Documents (step DF1; Nicholas 2026-12-15: "I
want folder icons next to the folders in documents and I want to be able to change the folder colors"; his cards:
"Settings, change on Documents", "From a set of named colors").

icon(key) -> a QIcon: a folder drawn in the named color (the plain grey one for ""); Black has a light outline so it
shows on the dark look. color_items(page, menu, place): Color... with No color and the ten names, each with its icon,
the folder's own ticked. The color is the app's own (foldercolors): Documents shows it, File Explorer does not.
Plain Qt; nothing leaves the PC."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

import foldercolors as FC

_CACHE = {}


def _draw(hexcolor, size, outline):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    s = size / 16.0
    body = QColor(hexcolor)
    tab = QColor(body).darker(118) if body.lightness() > 40 else QColor(body).lighter(160)
    path = QPainterPath()                                 # the tab at the top left
    path.moveTo(QPointF(1.5 * s, 3.5 * s)); path.lineTo(QPointF(6.0 * s, 3.5 * s)); path.lineTo(QPointF(7.5 * s, 5.0 * s))
    path.lineTo(QPointF(14.5 * s, 5.0 * s)); path.lineTo(QPointF(14.5 * s, 7.0 * s)); path.lineTo(QPointF(1.5 * s, 7.0 * s))
    path.closeSubpath()
    p.setPen(Qt.NoPen)
    p.setBrush(tab); p.drawPath(path)
    p.setBrush(body)
    pen = QPen(QColor("#C9D2DF") if outline else Qt.NoPen)
    if outline:
        pen.setWidthF(max(1.0, s)); p.setPen(pen)
    p.drawRoundedRect(QRectF(1.5 * s, 5.5 * s, 13.0 * s, 8.0 * s), 1.2 * s, 1.2 * s)
    p.end()
    return pm


def icon(key=""):
    """The folder icon in its color."""
    key = key if key in FC.NAMES else ""
    if key not in _CACHE:
        ic = QIcon()
        for size in (16, 24, 32):
            ic.addPixmap(_draw(FC.hex_of(key), size, key == "black"))
        _CACHE[key] = ic
    return _CACHE[key]


def color_items(page, m, place):
    """Color... in a folder's right-click: No color, then the ten, each drawn in its color and named in words."""
    lib = page.lib
    cm = m.addMenu("Color...")
    own = FC.of(lib, place)
    a = cm.addAction(icon(""), "No color", lambda: set_color(page, place, ""))
    a.setCheckable(True); a.setChecked(not own)
    cm.addSeparator()
    for k in FC.ORDER:
        a = cm.addAction(icon(k), FC.NAMES[k], lambda k=k: set_color(page, place, k))
        a.setCheckable(True); a.setChecked(k == own)
    return cm


def set_color(page, place, key):
    if not FC.set_color(page.lib, place, key):
        return False
    import diag
    diag.activity("library_folder_color")
    page.fill_tree()
    page.host.toast(f"{place.split('/')[-1]}: " + (FC.NAMES[key] if key else "no color") + " in this effort.")
    return True
