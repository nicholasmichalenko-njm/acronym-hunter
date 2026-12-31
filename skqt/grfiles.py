"""Graphics Review's Files panel: the dark navy library on the left (his asks 2026-12-14 21:27 to 23:38 MT).
FILES heading with the orange plus that turns and reveals Upload; one numbered card per file (title, version badge or
version dropdown, Upload new version, decision tag, N Open Comments, a three-dot menu); below them the Decision List,
one row per person for the version shown. The window owns the review; the panel reports what was asked."""
import os
import re

from PySide6.QtCore import Property, QEasingCurve, QPointF, QPropertyAnimation, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QMenu, QPushButton, QScrollArea, QSizePolicy, QSplitter,
                               QToolButton, QVBoxLayout, QWidget, QWidgetAction)

import grjoin as J
import grmodel as M
import grnum

from . import grstyle as S


class PlusButton(QToolButton):
    """The upload plus: orange at rest; on hover it turns 90 degrees clockwise, fades to white and slides out
    'Upload' (his asks 23:34-23:36 MT). words=False keeps the turn without the word (the collapsed strip)."""

    def __init__(self, words=True, parent=None):
        super().__init__(parent)
        self._t = 0.0
        self.words = words
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Upload pictures")
        self.setAccessibleName("Upload")
        self._anim = QPropertyAnimation(self, b"t", self)
        self._anim.setDuration(220)
        self._anim.setEasingCurve(QEasingCurve.InOutCubic)
        self.setFixedHeight(24)
        self._fit()

    def _get(self):
        return self._t

    def _set(self, v):
        self._t = v
        self._fit()
        self.update()

    t = Property(float, _get, _set)

    def _fit(self):
        self.setFixedWidth(24 + (int(58 * self._t) if self.words else 0))

    def _go(self, to):
        self._anim.stop()
        from .motion import ms                       # 4.241.0 (LF2): no turn when Windows' animation effects are off
        self._anim.setDuration(ms(220))
        self._anim.setStartValue(self._t)
        self._anim.setEndValue(to)
        self._anim.start()

    def enterEvent(self, e):
        self._go(1.0)

    def leaveEvent(self, e):
        self._go(0.0)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        a, b = QColor(S.ORANGE), QColor("#ffffff")
        col = QColor(round(a.red() + (b.red() - a.red()) * self._t), round(a.green() + (b.green() - a.green()) * self._t),
                     round(a.blue() + (b.blue() - a.blue()) * self._t))
        p.save()
        p.translate(12, 12)
        p.rotate(90 * self._t)
        p.setPen(QPen(col, 2.6, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(-6, 0), QPointF(6, 0))
        p.drawLine(QPointF(0, -6), QPointF(0, 6))
        p.restore()
        if self.words and self._t > 0.05:
            col.setAlphaF(self._t)
            p.setPen(col)
            f = p.font(); f.setBold(True); p.setFont(f)
            p.drawText(QRectF(26, 0, self.width() - 26, 24), Qt.AlignVCenter | Qt.AlignLeft, "Upload")


class _Row(QLabel):
    pressed = Signal()

    def mousePressEvent(self, e):
        self.pressed.emit()


def _menu_label(menu, html, then=None):
    """A menu row with colored words (Current in green, Locked in red); then() runs when it is clicked."""
    lab = _Row(html)
    lab.setTextFormat(Qt.RichText)
    lab.setContentsMargins(12, 4, 16, 4)
    if then:
        lab.setCursor(Qt.PointingHandCursor)
        lab.setObjectName("menuRow")
        lab.pressed.connect(lambda: (menu.close(), then()))
    act = QWidgetAction(menu)
    act.setDefaultWidget(lab)
    return act


LONG = 16                                                # letters of a decision that share a line with N Open Comments


_OWN_NO = re.compile(r"[ _.\-]*\(?(?:v|ver|version|rev)[ ._\-]?(\d{1,3})\)?$", re.I)     # a file's own version number, at the end of its name


def own_name(p, v):
    """4.356.0 (D62): (the name a card shows for a version, the version number its file carries or None). Files that are one name but
    for a version number show their own; a new version named otherwise keeps the figure's name."""
    stems = [os.path.splitext(x)[0] for x in (p["name"], v["name"])]
    a, b = (_OWN_NO.sub("", s).casefold() for s in stems)
    m = _OWN_NO.search(stems[1])
    return (v["name"] if a == b else p["name"]), int(m.group(1)) if m else None


class FileCard(QFrame):
    def __init__(self, panel, st, p, number, shown_n, me, look=""):
        super().__init__()
        self.setObjectName("fileCard")
        self.pid = p["id"]
        self.panel = panel
        cur = M.newest(p)
        v = M.version(st, p["id"], shown_n)
        lay = QVBoxLayout(self); lay.setContentsMargins(10, 8, 8, 8); lay.setSpacing(5)
        top = QHBoxLayout(); top.setSpacing(6)
        no = QLabel(str(number)); no.setObjectName("cardNo")
        name, own_no = own_name(p, v)
        title = QLabel(name); title.setObjectName("cardTitle")
        title.setToolTip(name)
        title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        title.setMinimumWidth(40)
        self.title = title
        self.badge = QToolButton(); self.badge.setObjectName("badge")
        self.badge.setText(grnum.word(p, shown_n) + (" ▾" if len(p["versions"]) > 1 else ""))
        if len(p["versions"]) > 1:              # a plain badge until a v2 exists (his ask 22:06 MT)
            self.badge.setPopupMode(QToolButton.InstantPopup)
            self.badge.setMenu(self._versions_menu(st, p, shown_n, me))
            self.badge.setCursor(Qt.PointingHandCursor)
            self.badge.setToolTip("Pick a version")
        else:
            self.badge.setEnabled(True); self.badge.setFocusPolicy(Qt.NoFocus)
            self.badge.setToolTip("Version %d" % grnum.no(p, shown_n))
        if own_no not in (None, grnum.no(p, shown_n)):     # 4.358.0: the badge says the file's number; only one that goes back is told apart
            self.badge.setToolTip("Version %d in this review; the file's name says v%d" % (grnum.no(p, shown_n), own_no))
        dots = QToolButton(); dots.setObjectName("dots"); dots.setText("⋮"); dots.setAccessibleName("File menu")
        dots.setPopupMode(QToolButton.InstantPopup); dots.setMenu(self._card_menu(st, p, cur, v, me))
        dots.setCursor(Qt.PointingHandCursor)
        self.dots = dots
        top.addWidget(no); top.addWidget(title, 1); top.addWidget(self.badge); top.addWidget(dots)
        lay.addLayout(top)
        up = QPushButton("Upload new version"); up.setFlat(True); up.setCursor(Qt.PointingHandCursor)
        up.setStyleSheet("QPushButton { color: %s; background: transparent; text-align: left; border: none; padding: 0;"
                         " font-size: 11px; min-height: 0; }"
                         "QPushButton:hover { text-decoration: underline; }" % S.BLUE)
        up.clicked.connect(lambda: panel.upload_version.emit(self.pid))
        self.upload = up
        up.setVisible(M.is_designer(st, me))             # 4.285.0 (call b): a new version is the designer's
        lay.addWidget(up)
        self.look = None
        if look:                                         # 4.360.0 (GR-Q2): why it needs a look, until it is seen
            self.look = QLabel(look); self.look.setObjectName("lookTag"); self.look.setToolTip("Came in with a Review Pack; open it to look")
            row = QHBoxLayout(); row.addWidget(self.look); row.addStretch(1)
            lay.addLayout(row)
        foot = QHBoxLayout(); foot.setSpacing(6)
        below = foot
        word = M.strictest(v)
        tag = QLabel(word); tag.setObjectName("tag"); tag.setStyleSheet(S.tag_sheet(word))
        tag.setToolTip(word); tag.setMinimumWidth(40)     # 4.356.0 (E32): never wider than Files, so the menu stays in reach
        foot.addWidget(tag)
        self.tag = tag
        n_open = J.open_in(p)                    # 4.323.0: the picture's, earlier versions' open threads included
        self.open_tag = None
        if n_open:
            ot = QPushButton("%d Open Comment%s" % (n_open, "" if n_open == 1 else "s")); ot.setObjectName("openTag")
            ot.setCursor(Qt.PointingHandCursor)
            ot.clicked.connect(lambda: panel.open_comments.emit(self.pid))
            if len(word) > LONG:                         # a long decision has the line to itself, the comments below it
                foot.addStretch(1)
                below = QHBoxLayout(); below.setSpacing(6)
            below.addWidget(ot)
            self.open_tag = ot
        below.addStretch(1)
        lay.addLayout(foot)
        if below is not foot:
            lay.addLayout(below)

    def _versions_menu(self, st, p, shown_n, me):
        menu = QMenu(self)
        cur = M.newest(p)
        designer = M.is_designer(st, me)
        for v in reversed(p["versions"]):
            n, vn = v["n"], grnum.word(p, v["n"])          # 4.358.0: shown by the number in the file's name
            if v.get("deleted"):
                menu.addAction(_menu_label(menu, '<span style="color:%s">%s Deleted</span>' % (S.TOKENS["faint"], vn)))
                if designer:
                    menu.addAction("Restore " + vn, lambda n=n: self.panel.restore_version.emit(self.pid, n))
                continue
            state = ('<span style="color:%s; font-weight:600">Current</span>' % S.CURRENT if v is cur else
                     '<span style="color:%s; font-weight:600">Locked</span>' % S.LOCKED)
            mark = "✓ " if n == shown_n else "&nbsp;&nbsp;&nbsp;"
            menu.addAction(_menu_label(menu, "%s<b>%s</b> &middot; %s &nbsp; %s" % (mark, vn, S.esc(v["name"]), state),
                                       lambda n=n: self.panel.version_picked.emit(self.pid, n)))
            if designer and v is not cur:
                menu.addAction("Delete %s..." % vn, lambda n=n: self.panel.delete_version.emit(self.pid, n))
        return menu

    def _card_menu(self, st, p, cur, v, me):
        menu = QMenu(self)
        showing_current = v is cur
        designer = M.is_designer(st, me)          # 4.287.0 (call b, review): versions are the designer's
        if showing_current and M.may_replace(st, cur, me):   # on any card that shows its current version (his ask 23:52 MT)
            a = menu.addAction("Replace %s file..." % grnum.word(p, cur["n"]), lambda: self.panel.replace.emit(self.pid))
            a.setEnabled(not M.decided(cur))
            if M.decided(cur):
                a.setToolTip("Someone has decided on %s." % grnum.word(p, cur["n"]))
            if designer and M.earlier(p, cur):
                menu.addAction("Revert to previous version...", lambda: self.panel.revert.emit(self.pid, 0))
        elif designer and not showing_current and not v.get("deleted"):
            menu.addAction("Revert to %s..." % grnum.word(p, v["n"]), lambda n=v["n"]: self.panel.revert.emit(self.pid, n))
        if M.my_decision(v, me) and not M.locked(st, p["id"], v["n"]):
            menu.addAction("Undo Decision", lambda: self.panel.undo_decision.emit(self.pid))
        if M.may_delete_picture(st, p["id"], me):
            if menu.actions():
                menu.addSeparator()
            menu.addAction("Delete from Files...", lambda: self.panel.delete_picture.emit(self.pid))
        if not menu.actions():
            a = menu.addAction("Nothing to do here"); a.setEnabled(False)
        return menu

    def set_current(self, on):
        self.setProperty("current", on)
        self.style().unpolish(self); self.style().polish(self)

    def mousePressEvent(self, e):
        self.panel.picked.emit(self.pid)
        if e.button() == Qt.RightButton:          # a right-click shows the same menu as the three dots
            self.dots.menu().exec(e.globalPosition().toPoint())
            return
        super().mousePressEvent(e)


class DecisionList(QWidget):
    """One row per person for the version shown: the latest decision, or No decision (his asks 23:30-23:37 MT)."""
    toggled = Signal(bool)

    def __init__(self):
        super().__init__()
        lay = QVBoxLayout(self); lay.setContentsMargins(12, 6, 12, 8); lay.setSpacing(4)
        self.head = QPushButton("DECISION LIST")
        self.head.setCursor(Qt.PointingHandCursor)
        self.head.setStyleSheet("QPushButton { color: #ffffff; background: transparent; font-weight: 700; letter-spacing: 1px; text-align: left;"
                                " border: none; border-bottom: 3px solid #ffffff; padding: 2px 0 4px 0; }")
        self.head.setToolTip("Show or hide the Decision List")
        self.head.clicked.connect(self._flip)
        lay.addWidget(self.head)
        self.body = QWidget()
        self.rows = QVBoxLayout(self.body); self.rows.setContentsMargins(0, 2, 0, 0); self.rows.setSpacing(3)
        sc = QScrollArea(); sc.setWidget(self.body); sc.setWidgetResizable(True); sc.setFrameShape(QFrame.NoFrame)
        self.body.setObjectName("dlBody")
        sc.setStyleSheet("QScrollArea, QWidget#dlBody { background: transparent; }")
        sc.viewport().setAutoFillBackground(False)
        self.scroll = sc
        lay.addWidget(sc, 1)
        self.open = True
        self.was = {}

    def _flip(self):
        self.open = not self.open
        self.scroll.setVisible(self.open)
        self.toggled.emit(self.open)

    def fill(self, st, rows):
        S.clear(self.rows)
        self.was = {}
        for r in rows:
            row = QWidget(); g = QGridLayout(row); g.setContentsMargins(0, 0, 0, 2); g.setHorizontalSpacing(6)
            g.setVerticalSpacing(0)
            dot = QLabel("\u25cf"); dot.setStyleSheet("color: %s;" % M.color_of(st, r["by"]))
            name = QLabel(r["by"]); name.setObjectName("dlName")
            name.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred); name.setToolTip(r["by"])
            name.setWordWrap(True)                        # 4.378.0 (D76): beside the longest decision a name takes a second line
            word = QLabel(r["d"]); word.setStyleSheet("color: %s; font-weight: 600;" % S.DECISION_TEXT[r["d"]])
            g.addWidget(dot, 0, 0); g.addWidget(name, 0, 1); g.addWidget(word, 0, 2, Qt.AlignRight)
            if r["at"]:
                t = QLabel(S.when(r["at"])); t.setObjectName("dlWhen"); g.addWidget(t, 1, 1, 1, 2)
            if r.get("was"):                              # 4.323.0: shown, never counted for this version
                self.was[r["by"]] = "On %s: %s" % (r["was_on"], r["was"][1])
                t = QLabel(self.was[r["by"]]); t.setObjectName("dlWhen"); t.setWordWrap(True); g.addWidget(t, 1, 1, 1, 2)
            g.setColumnStretch(1, 1)
            self.rows.addWidget(row)
        self.rows.addStretch(1)


class LogoPlate(QFrame):
    """The company logos at the top of the Files panel, drawn as on Stationkeeper's menu (skqt.logoplate): the files in
    the program's assets\\brand (logo_01.png to logo_03.png, bundled by the build; his ask 2026-12-15 11:08 MT). Graphics
    Review is always dark, so a logo's dark file (logo_01_dark.png) wins and sits on the panel itself; any other sits on a
    white plate (4.202.0). Hidden when none are placed; nothing inside the program adds one."""

    def __init__(self):
        super().__init__()
        import branding
        from . import logoplate
        self.setObjectName("logoPlate")
        row = QHBoxLayout(self); row.setContentsMargins(10, 8, 10, 8); row.setSpacing(logoplate.GAP)
        self.paths = branding.baked_logos(True)
        self.labels = logoplate.fill(self, row, self.paths, 220, margin="margin: 2px 10px 8px 10px;")
        self.setVisible(bool(self.labels))


class FilesPanel(QWidget):
    picked = Signal(str)
    version_picked = Signal(str, int)
    upload = Signal()
    upload_version = Signal(str)
    open_comments = Signal(str)
    replace = Signal(str)
    revert = Signal(str, int)                # 0: the version before the current one
    undo_decision = Signal(str)
    delete_picture = Signal(str)
    delete_version = Signal(str, int)
    restore_version = Signal(str, int)
    collapse = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("files")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setMinimumWidth(180)
        lay = QVBoxLayout(self); lay.setContentsMargins(0, 6, 0, 0); lay.setSpacing(0)
        self.logos = LogoPlate()
        lay.addWidget(self.logos)
        head = QHBoxLayout(); head.setContentsMargins(8, 0, 10, 6); head.setSpacing(4)
        self.fold = QToolButton(); self.fold.setObjectName("collapse"); self.fold.setText("◀")
        self.fold.setStyleSheet("color: #ffffff;"); self.fold.setToolTip("Hide Files")
        self.fold.clicked.connect(self.collapse.emit)
        lab = QLabel("FILES"); lab.setObjectName("filesHead")
        self.plus = PlusButton()
        self.plus.clicked.connect(self.upload.emit)
        head.addWidget(self.fold, 0, Qt.AlignTop); head.addWidget(lab); head.addWidget(self.plus); head.addStretch(1)
        lay.addLayout(head)
        split = QSplitter(Qt.Vertical); split.setChildrenCollapsible(False); split.setHandleWidth(6)
        split.setStyleSheet("QSplitter::handle { background: %s; }" % S.NAVY_LINE)
        self.cards_box = QWidget(); self.cards_box.setObjectName("cardsBox")
        self.cards_box.setStyleSheet("QWidget#cardsBox { background: transparent; }")
        self.cards = QVBoxLayout(self.cards_box); self.cards.setContentsMargins(10, 4, 10, 10); self.cards.setSpacing(8)
        sc = QScrollArea(); sc.setWidget(self.cards_box); sc.setWidgetResizable(True); sc.setFrameShape(QFrame.NoFrame)
        sc.setStyleSheet("QScrollArea { background: transparent; } QScrollArea > QWidget > QWidget#cardsBox "
                         "{ background: transparent; }")
        sc.viewport().setAutoFillBackground(False)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.decisions = DecisionList()
        self.decisions.toggled.connect(lambda on: split.setSizes([400, 160 if on else 34]))
        split.addWidget(sc); split.addWidget(self.decisions)
        split.setSizes([400, 160])
        self.split = split
        lay.addWidget(split, 1)
        self.card_of = {}

    def fill(self, st, me, current_pid, shown, looks=None):
        """shown: {pid: version number shown on that card}. looks: {pid: why it needs a look}."""
        S.clear(self.cards)
        self.card_of = {}
        pics = M.live_pictures(st)
        if not pics:
            empty = QLabel("No files yet. Press the plus to upload pictures, or drop them here.")
            empty.setWordWrap(True); empty.setStyleSheet("color: #ced4da; padding: 8px;")
            self.cards.addWidget(empty)
        for i, p in enumerate(pics, 1):
            card = FileCard(self, st, p, i, shown.get(p["id"], M.newest(p)["n"]), me, (looks or {}).get(p["id"], ""))
            card.set_current(p["id"] == current_pid)
            self.cards.addWidget(card)
            self.card_of[p["id"]] = card
        self.cards.addStretch(1)
        if current_pid:
            self.decisions.fill(st, M.decision_rows(st, current_pid, shown.get(current_pid)))
        else:
            self.decisions.fill(st, [])


class FilesStrip(QWidget):
    """Files folded away: the expand arrow and, under it, the plus (it still turns; no words), his ask 23:38 MT."""
    expand = Signal()
    upload = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("files")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFixedWidth(34)
        lay = QVBoxLayout(self); lay.setContentsMargins(4, 6, 4, 6); lay.setSpacing(8)
        b = QToolButton(); b.setObjectName("collapse"); b.setText("▶"); b.setStyleSheet("color: #ffffff;")
        b.setToolTip("Show Files"); b.clicked.connect(self.expand.emit)
        self.plus = PlusButton(words=False); self.plus.clicked.connect(self.upload.emit)
        lay.addWidget(b, 0, Qt.AlignHCenter); lay.addWidget(self.plus, 0, Qt.AlignHCenter); lay.addStretch(1)

    def sizeHint(self):
        return QSize(34, 200)
