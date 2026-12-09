"""The acronym card in the right margin (4.56.0; UX decisions 20 and 61, his answer 9). On the On the page tab the page
keeps a right margin of CARD_W (and a small gap each side), the card opens there level with the first selected find,
kept inside the view's height, following scroll and zoom; it never covers the page. Decided marks stay on the left.
The pattern is Shred's margin (shredselbar: gutter, place). A card taller than the view scrolls inside itself.
Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFontMetrics
from PySide6.QtWidgets import QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

import diag
from . import design as D

CARD_W = 320                     # the card's width: one number, so a look can change it (answer 9)
GAP = 8                          # between the page and the card, and the card and the view's edge


PIN = "Pin to the right"
MOVE = "Drag here to move the card"


def margin():
    return width() + 2 * GAP


# SF18 (4.168.1; his words 2026-12-09: "The pop up window for selection in the acronyms needs to be resizeable..right now it
# requires scrolling already and clicking keep part shrinks the window to the point that it is unusable. The baseline window
# size needs to fit all the content in that menu and pinning to the right means that it should stay exactly where it is and
# not allow.any scrolling regardless of where I'm looking at the images I'm reviewing"): the card opens tall enough for all
# it holds (its height for its width, not its size hint), never shrinks while it is open, can be resized from its lower
# left corner (kept on this PC), and pinned to the right it stays at the top of the margin, whatever is scrolled.
MIN_W, MAX_W = 300, 640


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
        A.save_settings(st)
    except Exception:  # noqa: BLE001
        diag.swallowed()


def width():
    got = size_saved()
    return max(MIN_W, min(MAX_W, got[0])) if got else CARD_W


def needed(b):
    """The height the card needs to show all it holds at its width, with no scrolling."""
    lay = b.inner.layout()
    w = b.width() - 2
    body = lay.totalHeightForWidth(w) if lay.hasHeightForWidth() else b.inner.sizeHint().height()
    body = max(body, b.inner.sizeHint().height())
    top = b.grip.sizeHint().height() + 4 if getattr(b, "grip", None) else 0
    foot = b.sizer.sizeHint().height() if getattr(b, "sizer", None) else 0
    return body + top + foot + 6


class Sizer(QLabel):
    """The card's lower left corner: drag to make it wider (to the left) and taller; the size is kept on this PC."""

    def __init__(self, op, card):
        super().__init__("Drag to resize")
        self.op, self.card, self.start = op, card, None
        self.setCursor(Qt.SizeBDiagCursor); self.setToolTip("Drag this corner to make the card wider or taller")
        self.setStyleSheet(f"color:{D.tokens()['muted']};font-size:8pt;padding:0 0 2px 10px")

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
    set_size(wh)
    if b is not None:
        b.setFixedWidth(width()); b.base_h = 0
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
    gutter(op, True)
    place(op)
    diag.activity("acronym_card_pinned")
    return place(op)


class Grip(QLabel):
    """The card's top strip: press and drag to move the card over the page."""

    def __init__(self, op, card):
        super().__init__(MOVE)
        self.op, self.card, self.start = op, card, None
        self.setCursor(Qt.SizeAllCursor); self.setToolTip("Drag to put the card where you want it; Pin to the right puts it back")

    def mousePressEvent(self, e):
        self.start = e.globalPosition().toPoint() - self.card.pos()

    def mouseMoveEvent(self, e):
        if self.start is not None:
            p = e.globalPosition().toPoint() - self.start
            move_to(self.op, (p.x(), p.y()), save=False)

    def mouseReleaseEvent(self, e):
        if self.start is not None:
            self.start = None
            move_to(self.op, (self.card.x(), self.card.y()))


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
    if getattr(b, "pin_btn", None) is not None:
        b.pin_btn.setEnabled(free_at() is not None or not save)
    return (x, y)


def views(op):
    return (op.view, op.text)


def gutter(op, on):
    """Keep (on) or give back the right margin on both of the page's views (the picture and the typed text). A picture
    that was framed to the view is framed again for the narrower (or wider) view. Returns the margin."""
    want = margin() if on and free_at() is None else 0     # SF13: a card put over the page leaves no margin
    changed = False
    for v in views(op):
        try:
            if v.viewportMargins().right() != want:
                v.setViewportMargins(0, 0, want, 0)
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
    return op.view if op.state == "picture" else op.text


def frame(op):
    """An empty card: (the outer frame, the column its contents go in). The column sits in a scroll area, so a card
    taller than the view scrolls inside itself."""
    t = D.tokens()
    f = QFrame(host(op)); f.setObjectName("selBar")
    f.setStyleSheet(f"QFrame#selBar{{background:{t['surface']};border:1px solid {t['border_strong']};border-radius:8px}}"
                    f"QFrame#selBar QLabel{{color:{t['text']};background:transparent;border:0}}")
    sh = QGraphicsDropShadowEffect(f); sh.setBlurRadius(18); sh.setOffset(0, 4); sh.setColor(QColor(0, 0, 0, 80))
    f.setGraphicsEffect(sh)
    f.setFixedWidth(width())
    outer = QVBoxLayout(f); outer.setContentsMargins(1, 1, 1, 1); outer.setSpacing(0)
    top = QHBoxLayout(); top.setContentsMargins(10, 4, 6, 0)         # SF13: move it, or pin it to the right
    f.grip = Grip(op, f); f.grip.setStyleSheet(f"color:{t['muted']};font-size:9pt")
    f.pin_btn = QPushButton(PIN); f.pin_btn.setFlat(True); f.pin_btn.setStyleSheet(f"color:{t['accent']};font-size:9pt")
    f.pin_btn.clicked.connect(lambda: pin(op)); f.pin_btn.setEnabled(free_at() is not None)
    top.addWidget(f.grip, 1); top.addWidget(f.pin_btn)
    outer.addLayout(top)
    sa = QScrollArea(f); sa.setWidgetResizable(True); sa.setFrameShape(QFrame.NoFrame)
    sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    sa.setStyleSheet("QScrollArea{background:transparent}")
    inner = QWidget(); inner.setObjectName("cardInner"); inner.setStyleSheet("QWidget#cardInner{background:transparent}")
    v = QVBoxLayout(inner); v.setContentsMargins(12, 10, 12, 10); v.setSpacing(6)
    sa.setWidget(inner)
    outer.addWidget(sa)
    f.scroll, f.inner = sa, inner
    f.sizer = Sizer(op, f)                                            # SF18: resize from the lower left corner
    outer.addWidget(f.sizer, 0, Qt.AlignLeft)
    f.base_h = 0
    f.keys = {}
    f.kind = None
    return f, v


def room():
    """The width the card's contents have, inside its margins."""
    return CARD_W - 2 - 24 - 4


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
    vp = (op.view if op.state == "picture" else op.text).viewport()
    return vp.geometry().top() + r.top()


def place(op):
    """In the right margin at the top of the view (SF18; before, level with the find); tall enough for all it holds. Returns the geometry."""
    b = getattr(op, "bar", None)
    if b is None:
        return None
    try:
        h_ = b.parentWidget()
        vp = h_.viewport().geometry()
        room_h = h_.height() - 2 * GAP
        inner_h = needed(b)
        while inner_h > room_h and getattr(b, "fold", None) is not None and b.fold():   # CD1: meanings fold first
            b.inner.adjustSize()
            inner_h = needed(b)
        saved = size_saved()
        b.base_h = max(getattr(b, "base_h", 0) or 0, inner_h)       # SF18: never shrinks while it is open (Keep part)
        h = max(60, min(max(b.base_h, saved[1] if saved else 0), room_h))
        b.setFixedHeight(h)
        b.layout().activate()                            # the scroll area's own width and frame, measured once laid out
        vw = b.scroll.viewport()
        lay = b.inner.layout()
        over = (lay.totalHeightForWidth(vw.width()) if lay.hasHeightForWidth() else b.inner.sizeHint().height()) - vw.height()
        if over > 0 and h < room_h:
            h = min(room_h, h + over)
            b.base_h = max(b.base_h, h)
            b.setFixedHeight(h)
        at = free_at()
        if at is not None:                               # SF13: where it was put, kept inside the view
            move_to(op, at, save=False)
            return b.geometry()
        x = vp.right() + 1 + GAP
        y = vp.top()                                     # SF18: pinned, it stays at the top of the margin
        b.move(int(x), int(max(0, y)))
        b.raise_()
        return b.geometry()
    except RuntimeError:                 # the view closed under it
        op.bar = None
        return None
