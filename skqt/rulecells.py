"""How a row of the Rules list is drawn (RC1/RC2 of claude/stationkeeper-rules-direction.md, mockup "Rules as the central
standards page"): the rule's sentence with its page-limited value under it in a smaller line, the value with Set for
the effort or the customer's limit under it, the Applies tag as a small pill, and the Slides (4.367.0) and Required check
boxes; a rule with no meaning on a slide has no Slides box. Group headings
are quiet bands across the row. Drawing only; the page fills the cells."""
from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import QApplication, QStyle, QStyledItemDelegate, QStyleOptionButton

from . import design as D

SUB = Qt.UserRole + 1          # the smaller line under the text
SUB_TONE = Qt.UserRole + 2     # its color token: muted, warn, crit
GROUP = Qt.UserRole + 3        # True on a group heading row
TONE = Qt.UserRole + 4         # the main text's color token: text, crit, warn, faint
PAD_X, PAD_Y, GAP = 10, 7, 2
COL_RULE, COL_VALUE, COL_SLIDES, COL_FROM, COL_APPLIES, COL_MUST = range(6)
EDITABLE = Qt.UserRole + 20           # the box can be ticked here (Required: the Global Standards, on a PC that keeps them)


class RuleCells(QStyledItemDelegate):
    def __init__(self, table):
        super().__init__(table)
        self.table = table

    def _fonts(self, option):
        main = option.font
        sub = option.font
        sub.setPointSizeF(max(7.0, main.pointSizeF() - 1.0))
        return main, sub

    def _lines(self, index, option, width):
        main, sub = self._fonts(option)
        text = index.data(Qt.DisplayRole) or ""
        extra = index.data(SUB) or ""
        fm, fs = QFontMetrics(main), QFontMetrics(sub)
        flags = Qt.TextWordWrap | Qt.AlignLeft | Qt.AlignTop
        h1 = fm.boundingRect(QRect(0, 0, max(10, width), 4000), flags, text).height() if text else 0
        h2 = fs.boundingRect(QRect(0, 0, max(10, width), 4000), flags, extra).height() if extra else 0
        return text, extra, main, sub, h1, h2

    def sizeHint(self, option, index):
        if index.data(GROUP):
            return QSize(10, QFontMetrics(option.font).height() + 2 * PAD_Y)
        width = self.table.columnWidth(index.column()) - 2 * PAD_X
        if index.column() in (COL_RULE, COL_VALUE):
            _t, extra, _m, _s, h1, h2 = self._lines(index, option, width)
            return QSize(width, h1 + (GAP + h2 if extra else 0) + 2 * PAD_Y)
        return QSize(width, QFontMetrics(option.font).height() + 2 * PAD_Y)

    def paint(self, p: QPainter, option, index):
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        r = option.rect
        if index.data(GROUP):
            p.fillRect(r, D.color("surface2"))
            if index.column() == 0:
                f = option.font
                f.setBold(True)
                p.setFont(f)
                p.setPen(D.color("muted"))
                p.drawText(r.adjusted(PAD_X, 0, -PAD_X, 0), Qt.AlignVCenter | Qt.AlignLeft, index.data(Qt.DisplayRole) or "")
            p.restore()
            return
        selected = bool(option.state & QStyle.State_Selected)
        if selected:
            p.fillRect(r, D.color("accent_soft"))
            if index.column() == 0:
                p.fillRect(QRect(r.left(), r.top(), 3, r.height()), D.color("accent"))
        p.setPen(QPen(D.color("border_soft")))
        p.drawLine(r.bottomLeft(), r.bottomRight())
        inner = r.adjusted(PAD_X, PAD_Y, -PAD_X, -PAD_Y)
        col = index.column()
        if col in (COL_RULE, COL_VALUE, COL_FROM):
            text, extra, main, sub, h1, _h2 = self._lines(index, option, inner.width())
            f = main
            if col == COL_VALUE and (index.data(TONE) in ("crit", "warn")):
                f.setBold(True)
            p.setFont(f)
            p.setPen(D.color(index.data(TONE) or "text"))
            p.drawText(QRect(inner.left(), inner.top(), inner.width(), h1 + 4), Qt.TextWordWrap | Qt.AlignLeft | Qt.AlignTop, text)
            if extra:
                p.setFont(sub)
                p.setPen(D.color(index.data(SUB_TONE) or "muted"))
                p.drawText(QRect(inner.left(), inner.top() + h1 + GAP, inner.width(), inner.height()),
                           Qt.TextWordWrap | Qt.AlignLeft | Qt.AlignTop, extra)
        elif col == COL_APPLIES:
            text = index.data(Qt.DisplayRole) or ""
            if text:
                _m, sub = self._fonts(option)
                p.setFont(sub)
                fm = QFontMetrics(sub)
                w, h = fm.horizontalAdvance(text) + 12, fm.height() + 4
                box = QRect(inner.left(), inner.top(), min(w, inner.width()), h)
                off = index.data(TONE) == "faint"
                p.setPen(Qt.NoPen)
                p.setBrush(D.color("head_soft"))
                p.drawRoundedRect(box, 4, 4)
                p.setPen(D.color("faint" if off else "head"))
                p.drawText(box, Qt.AlignCenter, text)
        elif col == COL_MUST or (col == COL_SLIDES and index.data(Qt.UserRole) is not None):     # his words 2026-12-20: Required, as a check box
            o = QStyleOptionButton()
            size = 16
            o.rect = QRect(inner.left() + 4, inner.top() + (QFontMetrics(option.font).height() - size) // 2 + 1, size, size)
            o.state = (QStyle.State_On if index.data(Qt.UserRole) else QStyle.State_Off) | (
                QStyle.State_Enabled if index.data(EDITABLE) else QStyle.State_None)
            st = option.widget.style() if option.widget is not None else QApplication.style()
            if not index.data(EDITABLE):
                p.setOpacity(0.4)                          # greyed: it is not changed here; the tip says why
            st.drawPrimitive(QStyle.PE_IndicatorCheckBox, o, p, option.widget)
        p.restore()
