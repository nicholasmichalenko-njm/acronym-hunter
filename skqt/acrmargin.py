"""The acronym card in the right margin (4.56.0; UX decisions 20 and 61, his answer 9). On the On the page tab the page
keeps a right margin of CARD_W (and a small gap each side), the card opens there level with the first selected find,
kept inside the view's height, following scroll and zoom; it never covers the page. Decided marks stay on the left.
The pattern is Shred's margin (shredselbar: gutter, place). A card taller than the view scrolls inside itself.
Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QColor, QFontMetrics
from PySide6.QtWidgets import QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

import diag
from . import cardmin as CM, design as D

CARD_W = 410                     # the card's width: one number, so a look can change it (answer 9); 4.296.0: 410 (was 360),
                                 # so each row of the roomier tiles fits on one line
CARD_H = 760                     # CS-A (design item 1): the decision card's height until he sets one; it scrolls inside
GAP = 8                          # between the page and the card, and the card and the view's edge


PAGE_LEAST = 240                 # 4.368.0 (D84): the page keeps this much beside the card; the Term List, then the card, give way
STRIP = 80                       # ... and never less than this, however the divider is dragged


PIN = "Pin to the right"


def margin(op=None):
    return width(op) + 2 * GAP


# SF18 (4.168.1; his words 2026-12-09: "The pop up window for selection in the acronyms needs to be resizeable..right now it
# requires scrolling already and clicking keep part shrinks the window to the point that it is unusable. The baseline window
# size needs to fit all the content in that menu and pinning to the right means that it should stay exactly where it is and
# not allow.any scrolling regardless of where I'm looking at the images I'm reviewing"): the card opens tall enough for all
# it holds (its height for its width, not its size hint), never shrinks while it is open, can be resized from its lower
# left corner (kept on this PC), and pinned to the right it stays at the top of the margin, whatever is scrolled.
MIN_W, MAX_W = 300, 480        # 4.187.12: stretched wider than this, the card only sprawls (his words, 2026-12-15)


def size_saved():
    """(width, height) the card was resized to on this PC, or None."""
    try:
        import app_gui as A
        got = (A.load_settings() or {}).get("acr_card_size")
        return (int(got[0]), int(got[1])) if isinstance(got, list) and len(got) == 2 else None
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return None


def set_size(wh):
    try:
        import app_gui as A
        st = A.load_settings() or {}
        st["acr_card_size"] = [int(wh[0]), int(wh[1])] if wh else None
        st["acr_card_roomy"] = bool(wh)                  # 4.296.0: a size set with the roomier tiles
        A.save_settings(st)
    except Exception:  # noqa: BLE001
        diag.swallowed()


def width(op=None):
    """The card's width: the one he set, else CARD_W. With op, no wider than its page has room for (4.368.0, D84)."""
    got = size_saved()
    if got and got[0] < CARD_W and not _roomy():         # 4.296.0: a width set for the smaller tiles would wrap every row
        got = None
    w = max(MIN_W, min(MAX_W, got[0])) if got else CARD_W
    room_w = getattr(op, "room_w", None)                 # Follow keeps it; None before the page is laid out
    return max(MIN_W, min(w, room_w - 2 * GAP - PAGE_LEAST)) if room_w else w


def _roomy():
    import app_gui as A
    return bool((A.load_settings() or {}).get("acr_card_roomy"))


def needed(b):
    """The height the card needs to show all it holds at its width, with no scrolling."""
    lay = b.inner.layout()
    b.layout().activate()
    vw = b.scroll.viewport().width() if getattr(b, "scroll", None) is not None else 0
    w = vw if 50 < vw <= b.width() - 2 else b.width() - 2    # 4.187.12: the width the words really wrap at
    body = lay.totalHeightForWidth(w) if lay.hasHeightForWidth() else b.inner.sizeHint().height()
    body = max(body, b.inner.sizeHint().height())
    top = b.grip.sizeHint().height() if getattr(b, "grip", None) is not None else 0
    foot = b.sizer.sizeHint().height() if getattr(b, "sizer", None) else 0
    return body + top + foot + 6


class Sizer(QLabel):
    """The card's lower left corner: drag to make it wider (to the left) and taller; the size is kept on this PC."""

    def __init__(self, op, card):
        super().__init__("")                                # 4.187.12: a small mark in the corner, not words
        self.op, self.card, self.start = op, card, None
        self.setCursor(Qt.SizeBDiagCursor); self.setToolTip(__import__("skqt.partnames", fromlist=["x"]).CORNER)   # PN-A: the Resize Corner
        self.setFixedSize(16, 14)

    def paintEvent(self, _e):
        from PySide6.QtGui import QPainter, QPen
        p = QPainter(self)
        p.setPen(QPen(QColor(D.tokens()["muted"]), 1))
        for k in (4, 8, 12):                                # three short lines across the lower left corner
            p.drawLine(3, 13 - k, 3 + k, 13)
        p.end()

    def mousePressEvent(self, e):
        self.start = (e.globalPosition().toPoint(), self.card.geometry())

    def mouseMoveEvent(self, e):
        if self.start is None:
            return
        p0, g = self.start
        d = e.globalPosition().toPoint() - p0
        w = max(MIN_W, min(MAX_W, g.width() - d.x()))
        h_ = self.card.parentWidget()
        h = max(160, min(h_.height() - 2 * GAP, g.height() + d.y()))
        self.card.setFixedWidth(w); self.card.setFixedHeight(h)
        self.card.move(g.right() + 1 - w, g.top())

    def mouseReleaseEvent(self, e):
        if self.start is None:
            return
        self.start = None
        resize_to(self.op, (self.card.width(), self.card.height()))


def resize_to(op, wh):
    """The card at this size from now on (this PC); pinned, the margin follows its width."""
    b = getattr(op, "bar", None)
    set_size((width(), wh[1]) if wh[0] == width(op) else wh)     # D84: only made taller, a card narrowed by a small window keeps his width
    split = getattr(getattr(op, "page", None), "decide_split", None)
    if split is not None:                                # D84: a wider card takes from the Term List, not from the page
        split.fit()
        op.room_w = op.stack.width()
    if b is not None:
        b.setFixedWidth(width(op)); b.base_h = 0
        if free_at() is not None:
            set_free((b.x(), b.y()))
    diag.activity("acronym_card_resized")
    gutter(op, True)
    return place(op)


# SF13 (4.167.4; his words 2026-12-08: "Id also like to be able to move the pop up decision window around where I want and
# be able to pin it to the right side of the screen"): the card's top strip moves it; where it is put, it stays (this PC);
# Pin to the right puts it back in the right margin, at the top of the view (SF18).
def free_at():
    """Where the card was put ((x, y) in the page view), or None when it is pinned to the right."""
    try:
        import app_gui as A
        got = (A.load_settings() or {}).get("acr_card_at")
        return (int(got[0]), int(got[1])) if isinstance(got, list) and len(got) == 2 else None
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return None


def spot(op):
    """Where the card shows over the page, or None when it is in its margin (pinned) or out of view (4.296.0)."""
    if CM.hidden(op):
        return None
    return free_at() or (CM.overlay(op) if CM.on() and getattr(op, "bar", None) is not None else None)


def set_free(at):
    try:
        import app_gui as A
        st = A.load_settings() or {}
        st["acr_card_at"] = [int(at[0]), int(at[1])] if at else None
        A.save_settings(st)
    except Exception:  # noqa: BLE001
        diag.swallowed()


def pin(op):
    """Back to the right margin."""
    set_free(None)
    CM.keep_open(op)                                     # 4.296.0: pinned is open for every find
    CC = __import__("skqt.cardclear", fromlist=["x"])
    CC.settle(op, glide=False)                           # CC-A (4.293.0): the page back at its usual place
    gutter(op, True)
    place(op)
    b = getattr(op, "bar", None)
    if getattr(b, "pin_btn", None) is not None:
        b.pin_btn.hide()                                 # 4.372.0 (D95): it is pinned now
    diag.activity("acronym_card_pinned")
    return place(op)


class Mover(QObject):
    """4.187.12 (his words, 2026-12-15 00:55Z: "I need to be able to click and drag it from any point outside of the
    controls, not just the top"): a press anywhere on the card that no control takes (its words, an empty spot, its edge)
    moves the card; a button, a box to type in or a meaning takes its own press. Before, only the top strip moved it (SF13)."""

    def __init__(self, op, card):
        super().__init__(card)
        self.op, self.card, self.start, self.at, self.moving, self.held = op, card, None, None, False, None
        self.watched = []
        self.watch(card)

    def watch(self, w):
        """CS-A (design item 2): w moves the card too (the grip strip, the card's own words); its hand opens and closes."""
        w.installEventFilter(self)
        w.setCursor(Qt.OpenHandCursor)
        self.watched.append(w)
        return w

    def eventFilter(self, obj, e):
        t = e.type()
        if t == QEvent.MouseButtonPress and e.button() == Qt.LeftButton:
            self.at = e.globalPosition().toPoint()
            self.start, self.moving, self.held = self.at - self.card.pos(), False, obj
            obj.setCursor(Qt.ClosedHandCursor)            # CS-A: the hand closes as the mouse goes down, not after a move
            return True
        if t == QEvent.MouseMove and self.start is not None:
            from PySide6.QtWidgets import QApplication
            g = e.globalPosition().toPoint()
            if not self.moving and (g - self.at).manhattanLength() < QApplication.startDragDistance():
                return True                                # a click, not a drag: a pinned card stays pinned
            self.moving = True
            p = g - self.start
            self.put((p.x(), p.y()), save=False)
            return True
        if t == QEvent.MouseButtonRelease and self.start is not None:
            self.start = None
            held, self.held = self.held, None
            try:
                (held or obj).setCursor(Qt.OpenHandCursor)
            except RuntimeError:
                pass
            if self.moving:
                self.moving = False
                self.put((self.card.x(), self.card.y()))
            return True
        return False

    def put(self, at, save=True):
        return move_to(self.op, at, save=save)


def move_to(op, at, save=True):
    """The card put at (x, y) in the page view (kept inside it). Returns where it is."""
    b = getattr(op, "bar", None)
    if b is None:
        return None
    if save:
        set_free(at)
        gutter(op, True)
        diag.activity("acronym_card_moved")
    h_ = b.parentWidget()
    x = max(0, min(int(at[0]), h_.width() - b.width()))
    y = max(0, min(int(at[1]), h_.height() - b.height()))
    b.move(x, y); b.raise_()
    if save and free_at() is not None:
        set_free((x, y))
        gutter(op, True)                                  # CC-A: typed text wraps beside where it really is
        __import__("skqt.cardclear", fromlist=["x"]).room(op)
    if getattr(b, "pin_btn", None) is not None:
        b.pin_btn.setVisible(free_at() is not None or not save)       # 4.187.12: only when it is off the margin
    return (x, y)


def views(op):
    return tuple(v for v in (getattr(op, "pic_view", op.view), op.text, getattr(op, "doc_view", None)) if v is not None)


def gutter(op, on):
    """Keep (on) or give back the right margin on both of the page's views (the picture and the typed text). A picture
    that was framed to the view is framed again for the narrower (or wider) view. Returns the margin."""
    want = margin(op) if on and free_at() is None and not CM.on() else 0     # SF13: a card put over the page leaves no margin; nor a minimized one
    changed = False
    for v in views(op):
        try:
            left, right = 0, want
            if on and not want and v is op.text:         # CC-A: typed text wraps beside a card against a side
                left, right = __import__("skqt.cardclear", fromlist=["x"]).text_margins(op)
            if (v.viewportMargins().left(), v.viewportMargins().right()) != (left, right):
                v.setViewportMargins(left, 0, right, 0)
                changed = True
        except Exception:  # noqa: BLE001
            diag.swallowed()
    op.margin_on = bool(on)
    if changed and getattr(op, "state", "") == "picture":
        try:
            op.frame()
        except Exception:  # noqa: BLE001
            diag.swallowed()
    if changed:
        place(op)
    return want


def host(op):
    """The view the card is a child of: the picture's or the typed text's (not their viewport)."""
    return op.view if op.state in ("picture", "pages") else op.text


def frame(op):
    """An empty card: (the outer frame, the column its contents go in). The column sits in a scroll area, so a card
    taller than the view scrolls inside itself."""
    t = D.tokens()
    f = QFrame(host(op)); f.setObjectName("selBar")
    f.setStyleSheet(f"QFrame#selBar{{background:{t['surface']};border:1px solid {t['border']};border-radius:8px}}"
                    f"QFrame#selBar QLabel{{color:{t['text']};background:transparent;border:0}}")
    sh = QGraphicsDropShadowEffect(f); sh.setBlurRadius(10); sh.setOffset(0, 2); sh.setColor(QColor(0, 0, 0, 45))   # 4.187.12: quieter
    f.setGraphicsEffect(sh)
    f.setFixedWidth(width(op))
    outer = QVBoxLayout(f); outer.setContentsMargins(1, 1, 1, 1); outer.setSpacing(0)
    grip = QWidget(); grip.setObjectName("cardGrip")               # CS-A (design item 2): the term's line, always a grip
    grip.setStyleSheet("QWidget#cardGrip{background:transparent}")
    grip.setToolTip(__import__("skqt.partnames", fromlist=["x"]).GRIP)   # PN-A: the Grip Strip
    top = QHBoxLayout(grip); top.setContentsMargins(12, 4, 6, 0); top.setSpacing(6)   # SF13: pin it to the right; 4.187.12: dragged anywhere
    f.mover = Mover(op, f)
    f.mover.watch(grip)
    f.grip, f.grip_row = grip, top
    f.pin_btn = QPushButton(PIN); f.pin_btn.setFlat(True); f.pin_btn.setCursor(Qt.PointingHandCursor)
    f.pin_btn.setStyleSheet(f"QPushButton{{color:{t['accent']};font-size:8pt;border:0;padding:1px 2px}}")
    f.pin_btn.clicked.connect(lambda: pin(op)); f.pin_btn.setVisible(free_at() is not None)
    top.addStretch(1); top.addWidget(f.pin_btn)
    f.min_btn = CM.MinButton(op); top.addWidget(f.min_btn)      # 4.296.0: puts the card away; the Quick Bar shows instead
    outer.addWidget(grip)
    sa = QScrollArea(f); sa.setWidgetResizable(True); sa.setFrameShape(QFrame.NoFrame)
    sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    sa.setStyleSheet("QScrollArea{background:transparent}QScrollBar:vertical{width:7px}")   # CS-A: a thin bar
    inner = QWidget(); inner.setObjectName("cardInner"); inner.setStyleSheet("QWidget#cardInner{background:transparent}")
    f.mover.watch(inner)                                              # CS-A: the gaps between controls move it too
    v = QVBoxLayout(inner); v.setContentsMargins(10, 6, 10, 10); v.setSpacing(8)   # CS-A: 10, so six tiles fit
    sa.setWidget(inner)
    outer.addWidget(sa)
    f.scroll, f.inner = sa, inner
    f.sizer = Sizer(op, f)                                            # SF18: resize from the lower left corner
    outer.addWidget(f.sizer, 0, Qt.AlignLeft | Qt.AlignBottom)
    f.base_h = 0
    f.keys = {}
    f.kind = None
    return f, v


def add_above_room(v, w):
    """w at the foot of the card's column, above the room kept below the controls (4.187.12)."""
    last = v.itemAt(v.count() - 1) if v.count() else None
    if last is not None and last.spacerItem() is not None:
        v.insertWidget(v.count() - 1, w)
    else:
        v.addWidget(w)
    return w


def room():
    """The width the card's contents have, inside its margins."""
    return CARD_W - 2 - 20 - 4


def wrap(text, widget, width=None):
    """The text broken into lines that fit the card (a push button does not wrap by itself)."""
    fm = QFontMetrics(widget.font())
    width = width or room() - 16
    out, line = [], ""
    for word in str(text).split():
        nxt = (line + " " + word) if line else word
        if line and fm.horizontalAdvance(nxt) > width:
            out.append(line); line = word
        else:
            line = nxt
    if line:
        out.append(line)
    return "\n".join(out)


def first_top(op):
    """The top of the first selected find (or the dragged area, or the selected words) in the view's own coordinates."""
    r = op.sel_rect()
    if r is None:
        return None
    vp = (op.view if op.state in ("picture", "pages") else op.text).viewport()
    return vp.geometry().top() + r.top()


def place(op):
    """In the right margin at the top of the view (SF18; before, level with the find); tall enough for all it holds. Returns the geometry."""
    b = getattr(op, "bar", None)
    if b is None:
        return None
    if any(i >= len(op.items) for i in op.sel):          # a new scan took the finds of this card: the next draw places it
        return None
    try:
        h_ = b.parentWidget()
        away = CM.hidden(op)
        if b.width() != width(op):                       # D84: the window's size changed while it was open
            b.setFixedWidth(width(op))
        b.setVisible(not away)
        if away:                                         # 4.296.0: minimized: the page has the room, the Quick Bar the find
            if op.state == "text" and op.margin_on:
                gutter(op, True)
            _quick(op)
            return b.geometry()
        vp = h_.viewport().geometry()
        room_h = h_.height() - 2 * GAP
        saved = size_saved()
        if saved or getattr(b, "steady", False):         # CS-A (design item 1; his words 2026-12-21 17:21 MT: "it didn't
            want = saved[1] if saved else CARD_H         # stay resized. It expanded again"): the size he set is the size,
            b.base_h = 0                                 # smaller too, and every find's card is that one size; what does
            b.setFixedHeight(max(60, min(want, room_h))) # not fit scrolls inside the card
        else:
            inner_h = needed(b)
            while inner_h > room_h and getattr(b, "fold", None) is not None and b.fold():   # CD1: meanings fold first
                b.inner.adjustSize()
                inner_h = needed(b)
            b.base_h = max(getattr(b, "base_h", 0) or 0, inner_h)       # SF18: never shrinks while it is open (Keep part)
            h = max(60, min(b.base_h, room_h))
            b.setFixedHeight(h)
            b.layout().activate()                        # the scroll area's own width and frame, measured once laid out
            vw = b.scroll.viewport()
            lay = b.inner.layout()
            over = (lay.totalHeightForWidth(vw.width()) if lay.hasHeightForWidth() else b.inner.sizeHint().height()) - vw.height()
            if over > 0 and h < room_h:
                h = min(room_h, h + over)
                b.base_h = max(b.base_h, h)
                b.setFixedHeight(h)
        at = spot(op)
        if at is not None:                               # SF13: where it was put, kept inside the view
            if op.state == "text" and op.margin_on:
                gutter(op, True)                         # CC-A: the lines beside it, at the view's width now
            move_to(op, at, save=False)
            _quick(op)
            return b.geometry()
        x = vp.right() + 1 + GAP
        y = vp.top()                                     # SF18: pinned, it stays at the top of the margin
        b.move(int(x), int(max(0, y)))
        b.raise_()
        _quick(op)     # CS-A: the quick bar follows its find
        return b.geometry()
    except RuntimeError:                 # the view closed under it
        op.bar = None
        return None



class Follow(QObject):
    """4.292.0: the bar between the list and the page dragged, or the window resized: the card and the Quick Bar are put
    in place again at the page's new width (before, they stayed where the old width had put them). 4.368.0 (D84): the
    page's width is kept for the card's own (width), so in a small window the card narrows instead of hiding the page."""

    def __init__(self, op):
        super().__init__(op)
        from PySide6.QtCore import QTimer
        self.op = op
        self.timer = QTimer(self, singleShot=True, interval=0)
        self.timer.timeout.connect(self.again)
        op.stack.installEventFilter(self)

    def eventFilter(self, _obj, e):
        if e.type() == QEvent.Resize:
            self.op.room_w = e.size().width()
            self.timer.start()
        return False

    def again(self):
        if getattr(self.op, "margin_on", False):
            gutter(self.op, True)
        if getattr(self.op, "bar", None) is not None:
            self.op.place_bar()


def _quick(op):
    """CS-A: the quick bar follows its find (a plain import, so the build bundles it)."""
    from . import quickbar
    quickbar.place(op)
