"""4.309.0 (FA-1, the page audit's fix 1): check boxes and option buttons drawn by one rule, everywhere: an empty one has
an outline that is seen (the box token, at least 3 to 1 on every ground), a ticked one is filled in the accent with its
mark, one between has a bar, and one that cannot be used is faint. The app's style (skqt/motion.py) calls paint() for a
box on a page, in a table and in a tree, so no page draws its own. Nothing leaves the PC."""
import os
import sys

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QStyle

CHECK = (QStyle.PE_IndicatorCheckBox, QStyle.PE_IndicatorItemViewItemCheck)
RADIO = QStyle.PE_IndicatorRadioButton
KINDS = frozenset(CHECK + (RADIO,))


def paint(element, option, painter):
    """Draw the box or button the style was asked for."""
    from . import design as D
    t = D.tokens()
    st = option.state
    live = bool(st & QStyle.State_Enabled)
    on, some = bool(st & QStyle.State_On), bool(st & QStyle.State_NoChange)
    full = on or some
    edge = t["accent"] if full or (live and st & QStyle.State_MouseOver) else t["box"]
    fill, mark = (t["accent"] if full else t["surface"]), t["accent_fg"]
    if not live:
        edge, fill, mark = t["border_strong"], t["surface2"], t["faint"]
    r = QRectF(option.rect)
    side = min(r.width(), r.height(), 16.0) - 1.5
    box = QRectF(0, 0, side, side); box.moveCenter(r.center())
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor(edge), 1.5)); painter.setBrush(QColor(fill))
    if element == RADIO:
        painter.drawEllipse(box)
        if on:
            painter.setPen(Qt.NoPen); painter.setBrush(QColor(mark))
            painter.drawEllipse(box.center(), side * 0.2, side * 0.2)
    else:
        painter.drawRoundedRect(box, 3, 3)
        painter.setPen(QPen(QColor(mark), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); painter.setBrush(Qt.NoBrush)
        at = lambda x, y: QPointF(box.x() + side * x, box.y() + side * y)
        if some:
            painter.drawLine(at(0.27, 0.5), at(0.73, 0.5))
        elif on:
            painter.drawPolyline(QPolygonF([at(0.24, 0.52), at(0.43, 0.71), at(0.77, 0.31)]))
    painter.restore()


def drop_arrow():
    """4.383.0 (D118): the style sheet's words for a drop-down box's arrow. Left to itself Qt draws the arrow on a raised
    button with a dark edge, in both looks; with these it draws only the picture. No picture, no words: Qt's own stays."""
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for base in (getattr(sys, "_MEIPASS", ""), here):
        p = os.path.join(base, "assets", "drop_arrow.png")
        if base and os.path.isfile(p):
            p = p.replace(os.sep, "/").replace('"', "")
            return ('QComboBox::drop-down { border: none; background: transparent; width: 18px; }\n'
                    f'QComboBox::down-arrow {{ image: url("{p}"); width: 10px; height: 10px; }}')
    return ""
