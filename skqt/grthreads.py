"""Graphics Review's Comments: one thread card per mark (his asks 2026-12-14 21:27 to 23:50 MT).
A thread is resolved as a whole, by a Designer, from the thread menu at the card's top right (set apart from the
comment dots); each comment has its poster's three-dot menu (Edit, Delete) with a thumbs-up beneath it that anyone
may press. Post adds a reply. Names and badges take each person's dot color. Filter All / Open / Resolved, and Sort
with tick boxes for people whose threads go to the top. The same card shows over the picture when the panel is
folded away. Every request goes out through one ThreadBus, so the window handles it once."""
from PySide6.QtCore import QObject, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (QComboBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QMenu, QPushButton, QScrollArea,
                               QSizePolicy, QToolButton, QVBoxLayout, QWidget)

import grmodel as M

from . import grstyle as S


class ThreadBus(QObject):
    picked = Signal(str)
    post = Signal(str, str)                 # mark id, words
    edit_comment = Signal(str, str)         # mark id, comment id
    delete_comment = Signal(str, str)
    ack = Signal(str, str)
    resolve = Signal(str)
    unresolve = Signal(str)
    delete_mark = Signal(str)
    words = Signal(str, str)                # a Text or Replace text mark's words
    style_asked = Signal(str)


def thumb_icon(color):
    """A drawn thumbs-up (house rule 6: no emoji)."""
    pm = QPixmap(28, 28); pm.fill(Qt.transparent)
    p = QPainter(pm); p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen); p.setBrush(QColor(color))
    p.drawRoundedRect(QRectF(3, 12, 5, 13), 1.5, 1.5)                 # the cuff
    path = QPainterPath()
    path.moveTo(10, 12); path.lineTo(14, 3); path.cubicTo(17, 2, 18, 5, 17, 8); path.lineTo(16, 11)
    path.lineTo(23, 11); path.cubicTo(26, 11, 26, 14, 25, 15); path.lineTo(22, 24); path.cubicTo(21, 25, 20, 25, 19, 25)
    path.lineTo(10, 25); path.closeSubpath()
    p.drawPath(path); p.end()
    return QIcon(pm)


def _dots(name):
    b = QToolButton(); b.setObjectName("dots"); b.setText("⋮"); b.setAccessibleName(name)
    b.setPopupMode(QToolButton.InstantPopup); b.setCursor(Qt.PointingHandCursor)
    return b


class ThreadCard(QFrame):
    def __init__(self, bus, st, m, me, live):
        super().__init__()
        self.setObjectName("thread")
        self.mid = m["id"]
        self.bus = bus
        col = M.color_of(st, m["by"])
        resolved = M.is_resolved(m)
        lay = QVBoxLayout(self); lay.setContentsMargins(10, 4, 8, 8); lay.setSpacing(4)
        # the thread menu: its own line, above and apart from the name line (his ask 23:50 MT)
        bar = QHBoxLayout(); bar.setContentsMargins(0, 0, 0, 0)
        bar.addStretch(1)
        self.thread_menu = None
        menu = QMenu(self)
        if live and M.is_designer(st, me):
            if resolved:
                menu.addAction("Unresolve", lambda: bus.unresolve.emit(self.mid))
            else:
                menu.addAction("Resolve", lambda: bus.resolve.emit(self.mid))
        if live and m["by"] == me:
            menu.addAction("Delete mark and thread", lambda: bus.delete_mark.emit(self.mid))
        if menu.actions():
            tm = QToolButton(); tm.setText("•••"); tm.setAccessibleName("Thread menu")
            tm.setToolTip("Thread"); tm.setPopupMode(QToolButton.InstantPopup); tm.setMenu(menu)
            tm.setCursor(Qt.PointingHandCursor)
            tm.setStyleSheet("QToolButton { border: 1px solid %s; border-radius: 9px; padding: 0 6px; color: %s;"
                             " font-size: 9px; font-weight: 900; } QToolButton::menu-indicator { image: none; width: 0; }"
                             % (S.TOKENS["border_strong"], S.MUTED))
            bar.addWidget(tm)
            self.thread_menu = tm
        lay.addLayout(bar)
        head = QLabel('<span style="background:%s; color:#ffffff; font-weight:700">&nbsp;%d&nbsp;</span>&nbsp; '
                      '<b style="color:%s">%s</b> &nbsp;<span style="color:%s">%s &middot; %s</span>'
                      % (col, m["no"], S.readable(col), S.esc(m["by"]), S.MUTED, M.KIND_NAMES.get(m["kind"], m["kind"]),
                         S.when(m["at"])))
        head.setTextFormat(Qt.RichText)
        lay.addWidget(head)
        if resolved:
            r = m["resolved"]
            done = QLabel("✓ Resolved by %s, %s" % (r["by"], S.when(r["at"])))
            done.setStyleSheet("color: %s; font-weight: 600;" % S.CURRENT)
            lay.addWidget(done)
        self.words = None
        if m["kind"] in ("text", "replace"):
            row = QHBoxLayout(); row.setSpacing(4)
            self.words = QLineEdit(m.get("text") or "")
            self.words.setPlaceholderText("New words" if m["kind"] == "replace" else "Words on the picture")
            mine = live and m["by"] == me
            self.words.setReadOnly(not mine)
            self.words.editingFinished.connect(lambda: bus.words.emit(self.mid, self.words.text()))
            row.addWidget(self.words, 1)
            if mine:
                sty = QPushButton("Text style..."); sty.clicked.connect(lambda: bus.style_asked.emit(self.mid))
                row.addWidget(sty)
            lay.addLayout(row)
        self.comment_rows = {}
        for c in m["comments"]:
            lay.addWidget(self._comment(st, c, me, live))
        self.reply = QLineEdit(); self.reply.setPlaceholderText("Reply")
        self.post = QPushButton("Post")
        can = live and not resolved
        self.reply.setEnabled(can); self.post.setEnabled(can)
        if not can:
            self.reply.setPlaceholderText("Resolved" if resolved and live else "Read only")
        self.post.clicked.connect(self._post)
        self.reply.returnPressed.connect(self._post)
        row = QHBoxLayout(); row.setSpacing(4); row.addWidget(self.reply, 1); row.addWidget(self.post)
        lay.addLayout(row)

    def _comment(self, st, c, me, live):
        w = QWidget(); h = QHBoxLayout(w); h.setContentsMargins(0, 2, 0, 2); h.setSpacing(6)
        col = M.color_of(st, c["by"])
        text = QLabel('<b style="color:%s">%s</b> <span style="color:%s; font-size:11px">%s%s</span><br>%s'
                      % (S.readable(col), S.esc(c["by"]), S.MUTED, S.when(c["at"]), " (edited)" if c.get("edited") else "",
                         S.esc(c["text"]).replace("\n", "<br>")))
        text.setTextFormat(Qt.RichText); text.setWordWrap(True)
        text.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        text.setMinimumWidth(60)
        text.setTextInteractionFlags(Qt.TextSelectableByMouse)
        h.addWidget(text, 1)
        side = QVBoxLayout(); side.setSpacing(0); side.setContentsMargins(0, 0, 0, 0)
        if live and c["by"] == me:
            d = _dots("Comment menu")
            menu = QMenu(d)
            menu.addAction("Edit", lambda cid=c["id"]: self.bus.edit_comment.emit(self.mid, cid))
            menu.addAction("Delete", lambda cid=c["id"]: self.bus.delete_comment.emit(self.mid, cid))
            d.setMenu(menu)
            side.addWidget(d, 0, Qt.AlignHCenter)
        else:
            side.addSpacing(18)
        ack = QToolButton(); ack.setObjectName("ack")
        n = len(c["acks"])
        on = me in c["acks"]
        ack.setIcon(thumb_icon(S.BLUE if on else S.MUTED)); ack.setIconSize(QSize(14, 14))
        ack.setText(str(n) if n else ""); ack.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        ack.setProperty("on", on)
        ack.setToolTip(", ".join(c["acks"]) if c["acks"] else "Thumbs-up: seen")
        ack.setAccessibleName("Thumbs-up")
        ack.setEnabled(live)
        ack.clicked.connect(lambda _=False, cid=c["id"]: self.bus.ack.emit(self.mid, cid))
        side.addWidget(ack, 0, Qt.AlignHCenter)
        side.addStretch(1)
        h.addLayout(side)
        self.comment_rows[c["id"]] = (text, ack)
        return w

    def _post(self):
        t = self.reply.text().strip()
        if t:
            self.bus.post.emit(self.mid, t)

    def set_current(self, on):
        self.setProperty("current", on)
        self.style().unpolish(self); self.style().polish(self)

    def mousePressEvent(self, e):
        self.bus.picked.emit(self.mid)
        super().mousePressEvent(e)


class CommentsPanel(QWidget):
    collapse = Signal()
    view_changed = Signal()                 # filter, sort or people ticks changed

    def __init__(self, bus):
        super().__init__()
        self.setObjectName("comments")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setMinimumWidth(180)
        self.bus = bus
        self.filter = "all"
        self.sort = "new"
        self.people = []
        lay = QVBoxLayout(self); lay.setContentsMargins(8, 6, 8, 6); lay.setSpacing(6)
        head = QHBoxLayout()
        self.fold = QToolButton(); self.fold.setObjectName("collapse"); self.fold.setText("▶")
        self.fold.setToolTip("Hide Comments"); self.fold.clicked.connect(self.collapse.emit)
        title = QLabel("Comments"); title.setObjectName("commentsHead"); title.setAlignment(Qt.AlignCenter)
        head.addWidget(self.fold, 0, Qt.AlignTop); head.addWidget(title, 1); head.addSpacing(22)
        lay.addLayout(head)
        row = QHBoxLayout(); row.setSpacing(6)
        self.filter_box = QComboBox()
        for k, word in M.FILTERS:
            self.filter_box.addItem(word, k)
        self.filter_box.currentIndexChanged.connect(self._filter)
        self.sort_btn = QToolButton(); self.sort_btn.setPopupMode(QToolButton.InstantPopup)
        self.sort_btn.setText("Sort: " + M.sort_label(self.sort))
        self.sort_menu = QMenu(self.sort_btn)
        self.sort_btn.setMenu(self.sort_menu)
        self.sort_menu.aboutToShow.connect(self._fill_sort)
        row.addWidget(self.filter_box); row.addWidget(self.sort_btn, 1)
        lay.addLayout(row)
        self.box = QWidget()
        self.list = QVBoxLayout(self.box); self.list.setContentsMargins(0, 0, 4, 0); self.list.setSpacing(8)
        self.scroll = QScrollArea(); self.scroll.setWidget(self.box); self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        lay.addWidget(self.scroll, 1)
        self.cards = {}
        self._names = []

    def _filter(self):
        self.filter = self.filter_box.currentData()
        self.view_changed.emit()

    def set_filter(self, which):
        i = self.filter_box.findData(which)
        if i >= 0:
            self.filter_box.setCurrentIndex(i)

    def _fill_sort(self):
        m = self.sort_menu
        m.clear()
        for k, word in M.SORTS:
            a = m.addAction(word); a.setCheckable(True); a.setChecked(k == self.sort)
            a.triggered.connect(lambda _=False, k=k: self._set_sort(k))
        if self._names:
            m.addSeparator()
            t = m.addAction("People to the top"); t.setEnabled(False)
            for name in self._names:
                a = m.addAction(name); a.setCheckable(True); a.setChecked(name in self.people)
                a.triggered.connect(lambda on, n=name: self._tick(n, on))
            if self.people:
                m.addAction("Clear people", lambda: self._tick(None, False))

    def _set_sort(self, k):
        self.sort = k
        self._label()
        self.view_changed.emit()

    def _tick(self, name, on):
        if name is None:
            self.people = []
        elif on and name not in self.people:
            self.people.append(name)
        elif not on and name in self.people:
            self.people.remove(name)
        self._label()
        self.view_changed.emit()

    def _label(self):
        self.sort_btn.setText("Sort: " + M.sort_label(self.sort, self.people))

    def fill(self, st, marks, me, live, current_mid):
        """marks: the version's marks as stored; sorted and filtered here."""
        self._names = sorted({p["name"] for p in st["people"]} |
                             {m["by"] for m in marks} | {c["by"] for m in marks for c in m["comments"]}, key=str.lower)
        self.people = [p for p in self.people if p in self._names]
        self._label()
        bar = self.scroll.verticalScrollBar().value()
        S.clear(self.list)
        self.cards = {}
        shown = M.sort_marks(M.filter_marks(marks, self.filter), self.sort, self.people)
        if not shown:
            word = {"open": "No open comments.", "resolved": "No resolved comments."}.get(
                self.filter, "No marks yet. Pick a tool above the picture and draw on it.")
            empty = QLabel(word); empty.setWordWrap(True); empty.setStyleSheet("color: %s; padding: 8px;" % S.MUTED)
            self.list.addWidget(empty)
        for m in shown:
            card = ThreadCard(self.bus, st, m, me, live)
            card.set_current(m["id"] == current_mid)
            self.list.addWidget(card)
            self.cards[m["id"]] = card
        self.list.addStretch(1)
        self.list.activate()
        self.scroll.verticalScrollBar().setValue(bar)

    def show_mark(self, mid):
        """Mark the card and scroll only this panel to it (his ask 21:41 MT)."""
        for k, c in self.cards.items():
            c.set_current(k == mid)
        card = self.cards.get(mid)
        if card:
            QTimer.singleShot(0, lambda: self.scroll.ensureWidgetVisible(card, 0, 24))


class FloatingThread(QFrame):
    """The thread as a fixed-size card over the picture, while Comments is folded away (his ask 21:47 MT)."""

    def __init__(self, bus, parent):
        super().__init__(parent)
        self.bus = bus
        self.setFixedSize(QSize(330, 380))
        self.setObjectName("floatThread"); self.setAttribute(Qt.WA_StyledBackground, True)
        lay = QVBoxLayout(self); lay.setContentsMargins(4, 4, 4, 4); lay.setSpacing(2)
        top = QHBoxLayout(); top.addStretch(1)
        x = QToolButton(); x.setText("✕"); x.setAutoRaise(True); x.setToolTip("Close"); x.clicked.connect(self.hide)
        top.addWidget(x)
        lay.addLayout(top)
        self.scroll = QScrollArea(); self.scroll.setWidgetResizable(True); self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        lay.addWidget(self.scroll, 1)
        self.card = None
        self.hide()

    def show_thread(self, st, m, me, live, at):
        old = self.scroll.takeWidget()
        if old is not None:
            old.deleteLater()
        self.card = ThreadCard(self.bus, st, m, me, live)
        box = QWidget(); v = QVBoxLayout(box); v.setContentsMargins(0, 0, 0, 0)
        v.addWidget(self.card); v.addStretch(1)
        self.scroll.setWidget(box)
        par = self.parentWidget().rect()
        x = min(max(8, at.x() + 24), par.width() - self.width() - 8)
        y = min(max(56, at.y() - 40), par.height() - self.height() - 8)       # below the tools
        self.move(int(x), int(y))
        self.show(); self.raise_()
