"""CC-A (4.293.0; claude/stationkeeper-acronyms-direction.md, "The Decision Card never hides the find you are on"). His
words, 2026-12-21 19:54 MT: "The issue is that the card sometimes blocks the next candidate in review"; his card 20:18 MT:
"The page slides, the card stays".

With the Decision Card off its margin, a find selected under it (or closer than GAP to it) counts as out of view: the page
slides by the shortest move that brings the find's box clear of the card and inside the view (glide_at: eased, at once
with motion off). The card never moves, the zoom never changes, and a find already clear moves nothing. Only selecting a
find slides the page, never moving the card (call a). While the card is off its margin the page has room to scroll past
its left and right edges; pinned or closed, the page goes back to its usual place, unless he moved it himself.
Typed text cannot slide sideways: its lines wrap beside a card that is against a side (text_margins), else the find goes
above or below the card where there is room. Pinned to the right nothing changes. Plain Qt; no AI."""
from PySide6.QtCore import QEvent, QObject, QRectF, QTimer
from PySide6.QtGui import QTextCursor

from . import acrpdfview as PD
from .acrdocview import glide_at, stop_glide

GAP = 8                      # the least room between a find's box and the card
RING = 14                    # the selected find's ring past its box, in the page's own units (acrpageview.draw_boxes)
MOST_RING = 24               # ... in screen pixels at most (zoomed far in)
SIDE = 160                   # a card this near the view's side is against it: no text fits in the strip left over
TEXT_LEAST = 260             # the narrowest the wrapped lines may be


class _Mine(QObject):
    """His own wheel or press on the page takes over from a glide."""

    def __init__(self, op, views):
        super().__init__(op)
        self.views = {v.viewport(): v for v in views}
        for vp in self.views:
            vp.installEventFilter(self)

    def eventFilter(self, obj, e):
        if e.type() in (QEvent.Wheel, QEvent.MouseButtonPress) and obj in self.views:
            stop_glide(self.views[obj])
        return False


def watch(op):
    op._mine = _Mine(op, (op.pic_view, op.doc_view, op.text))


# ------------------------------------------------------------------ the geometry
def _over(a, b):
    """The area two boxes share (under a pixel each way is none: whole-pixel scrolling)."""
    x = a.intersected(b)
    return x.width() * x.height() if x.width() > 1 and x.height() > 1 else 0.0


def _hidden(find, view, card):
    """How much of the find's box is under the card (its gap too) or out of the view."""
    return _over(find, card) + max(0.0, find.width() * find.height() - _over(find, view))


def best(find, view, card, across, down):
    """The shortest scroll (dh, dv) that takes the find's box off the card and into the view. across, down: how far each
    scroll bar can still go, (least, most). None when the find is clear already, or when no scroll shows more of it."""
    c = card.adjusted(-GAP, -GAP, GAP, GAP)
    if not _over(find, c):
        return None
    fit = lambda at, lo, hi: max(lo, min(hi, at))        # noqa: E731
    x_in = fit(find.left(), view.left(), max(view.left(), view.right() - find.width()))
    y_in = fit(find.top(), view.top(), max(view.top(), view.bottom() - find.height()))
    spots = ((min(find.left(), c.left() - find.width()), y_in), (max(find.left(), c.right()), y_in),    # left, right of it
             (x_in, min(find.top(), c.top() - find.height())), (x_in, max(find.top(), c.bottom())))     # above, below it
    got = []
    for x, y in spots:
        dh = int(round(fit(find.left() - x, *across)))
        dv = int(round(fit(find.top() - y, *down)))
        left = _hidden(find.translated(-dh, -dv), view, c)
        got.append((round(left, 1), dh * dh + dv * dv, dh, dv))
    left, far, dh, dv = min(got)
    return (dh, dv) if far and left < _hidden(find, view, c) - 1 else None


# ------------------------------------------------------------------ the card and the find, on the view shown
def free(op):
    from . import acrmargin as MG
    return MG.spot(op) is not None                       # 4.296.0: off its margin, and in view


def shown_view(op):
    """The view the finds are on: the pages, the picture or the typed text; None when there is no page."""
    return op.view if op.state in ("picture", "pages") else op.text if op.state == "text" else None


def card_rect(op):
    """The Decision Card over the page, in the viewport's coordinates; None when it is closed, or pinned to its margin."""
    b, v = getattr(op, "bar", None), shown_view(op)
    q = __import__("skqt.quickbar", fromlist=["x"]).free_rect(op)      # 4.317.0: a Quick Bar he moved stays; the page slides
    if q is not None and v is not None:
        return QRectF(q.translated(-v.viewport().geometry().topLeft()))
    if b is None or v is None or not free(op) or b.parentWidget() is not v:
        return None
    return QRectF(b.geometry().translated(-v.viewport().geometry().topLeft()))


def text_rect(op, i):
    """Where find i is in the typed text as shown (the first line of it, when it wraps)."""
    a, b = op.items[i]["span"]
    c = QTextCursor(op.text.document()); c.setPosition(a)
    r = op.text.cursorRect(c)
    c.setPosition(min(b, op.text.document().characterCount() - 1))
    end = op.text.cursorRect(c)
    r.setRight(end.right() if abs(end.top() - r.top()) < r.height() else op.text.viewport().width() - 4)
    return QRectF(r)


def _box_rect(op, i):
    from . import findgrip as GR
    b = GR.box_of(op, op.items[i])
    return QRectF(op.view.mapFromScene(QRectF(b[0], b[1], b[2] - b[0], b[3] - b[1])).boundingRect())


def find_rect(op, i):
    """Find i's box with its ring, in the viewport's coordinates."""
    if op.state == "text":
        return text_rect(op, i).adjusted(-2, -2, 2, 2)
    r = _box_rect(op, i)
    ring = min(MOST_RING, RING * PD.big(op) * op.view.transform().m11())
    return r.adjusted(-ring, -ring, ring, ring)


def _one(op):
    """The find the slide is for: the one selected, or the first when every one selected is the same term (Term List)."""
    sel = [i for i in op.sel if 0 <= i < len(op.items)]
    return sel[0] if sel and len({op.items[i].get("term") for i in sel}) == 1 else None


# ------------------------------------------------------------------ the slide
def go_to(op, i, h, v):
    """Glide so that the view's scroll bars would be at (h, v), moved on by what clears the card there. Returns True when
    the card made a difference; False when (h, v) is clear, with nothing done (the caller moves as it always has)."""
    view, card = shown_view(op), card_rect(op)
    if card is None:
        return False
    hb, vb = view.horizontalScrollBar(), view.verticalScrollBar()
    h, v = max(hb.minimum(), min(hb.maximum(), int(h))), max(vb.minimum(), min(vb.maximum(), int(v)))
    r = find_rect(op, i).translated(hb.value() - h, vb.value() - v)
    got = best(r, QRectF(view.viewport().rect()), card, (hb.minimum() - h, hb.maximum() - h), (vb.minimum() - v, vb.maximum() - v))
    if got is None:
        return False
    keep_home(op, view)
    to = (h + got[0], v + got[1])
    if getattr(op, "_home", None) is not None:
        s = view.transform().m11()
        now = _middle(view)
        op._home["at"] = (now.x() + (to[0] - hb.value()) / s, now.y() + (to[1] - vb.value()) / s)
    glide_at(view, *to)
    return True


def clear(op, covered=False):
    """The selected find off the card, from where the page is now; nothing when it is clear already. covered (a click, call
    b): only when the card is over part of the box itself, not merely near it."""
    try:
        view, i = shown_view(op), _one(op)
        if view is None or i is None or card_rect(op) is None:
            return False
        if covered and not _over(text_rect(op, i) if op.state == "text" else _box_rect(op, i), card_rect(op)):
            return False
        return go_to(op, i, view.horizontalScrollBar().value(), view.verticalScrollBar().value())
    except (RuntimeError, IndexError, KeyError):           # the page closed or was drawn again under it
        return False


# ------------------------------------------------------------------ room to slide, and the usual place
def room(op):
    """Room to scroll past the page's left and right edges by the card's width while it is off its margin; none else."""
    b = getattr(op, "bar", None)
    want = 0
    if b is not None and free(op):
        i, wide = _one(op), 0
        if i is not None and op.state in ("picture", "pages"):
            wide = find_rect(op, i).width()
        want = int(b.width() + 2 * GAP + max(80, wide))
    for view in (op.pic_view, getattr(op, "doc_view", None)):
        if view is not None and view.side_room != want:
            _with_room(view, want)
    return want


def _with_room(view, want):
    """The view's side room changed with the page left where it is (or as near as the new room lets it be)."""
    p = view.mapToScene(0, 0)
    view.side_room = want
    view._room()
    off = view.mapFromScene(p)
    hb, vb = view.horizontalScrollBar(), view.verticalScrollBar()
    hb.setValue(hb.value() + off.x()); vb.setValue(vb.value() + off.y())


def _middle(view):
    return view.mapToScene(view.viewport().rect().center())


def _keeps_place(op):
    return op.state == "picture" and __import__("skqt.acrviewkeep", fromlist=["x"]).keeps(op)


def _untouched(op):
    """The page is where the last slide left it (he has not moved or zoomed it since)."""
    home = op._home
    now, s = _middle(home["view"]), home["view"].transform().m11()
    return s == home["scale"] and abs(now.x() - home["at"][0]) * s <= 3


def keep_home(op, view):
    """The page's usual place, kept before the first slide. A picture is centered on each find, so it has none, unless
    Keep my zoom and place is on."""
    home = getattr(op, "_home", None)
    if op.state == "text" or (op.state == "picture" and not _keeps_place(op)):
        op._home = None
        return None
    gliding = getattr(view, "glide", None) is not None and view.glide.state() == view.glide.State.Running
    if home is None or home["view"] is not view or not (gliding or _untouched(op)):
        m = _middle(view)
        op._home = {"view": view, "home": (m.x(), m.y()), "at": (m.x(), m.y()), "scale": view.transform().m11()}
    return op._home


def moved_on(op, view, h):
    """4.296.0: a find out of view, not under the card, glides in with the scroll bar going to h: still the app's own move,
    so the page's usual place is kept (before, it was taken for his, and the page stayed there when the card closed)."""
    home = getattr(op, "_home", None)
    if home is None or home["view"] is not view:
        return
    if _untouched(op) or (getattr(view, "glide", None) is not None and view.glide.state() == view.glide.State.Running):
        now = _middle(view)
        home["at"] = (now.x() + (h - view.horizontalScrollBar().value()) / view.transform().m11(), now.y())


def settle(op, glide=True):
    """The card pinned or closed: the page back at its usual place (sideways; up and down too with Keep my zoom and
    place), and its side room gone."""
    home, op._home = getattr(op, "_home", None), None
    if home is not None and home["view"] is shown_view(op):
        view, op._home = home["view"], home
        ours = _untouched(op) or (getattr(view, "glide", None) is not None and view.glide.state() == view.glide.State.Running)
        op._home = None
        if ours:
            now, s = _middle(view), view.transform().m11()
            hb, vb = view.horizontalScrollBar(), view.verticalScrollBar()
            h = hb.value() + (home["home"][0] - now.x()) * s
            v = vb.value() + ((home["home"][1] - now.y()) * s if _keeps_place(op) else 0)
            glide_at(view, h, v, done=lambda: room(op), at_once=not glide)
            return True
    room(op)
    return False


def closed(op):
    """The card closed: settle, unless the next find's card opens in the same step (a decision closes one and opens the
    next, and the page is not slid back between finds)."""
    t = getattr(op, "_settle", None)
    if t is None:
        t = op._settle = QTimer(op, singleShot=True)
        t.timeout.connect(lambda: _settled(op))
    t.start(0)


def _settled(op):
    try:
        if op.bar is not None:
            return None
        if op.state == "reading":                          # the next page is still being read; its card may open
            op._settle.start(100)
            return None
        from . import acrmargin as MG, cardmin as CM
        if CM.on() and op.state == "text":                 # 4.296.0: the lines take a minimized card's room back
            MG.gutter(op, op.margin_on)
        return settle(op)
    except RuntimeError:                                   # the page closed meanwhile
        return None


# ------------------------------------------------------------------ typed text
def text_margins(op):
    """(left, right): the margins that wrap the typed text beside a card put against a side; (0, 0) for one in the
    middle, or where too little would be left for the lines."""
    from . import acrmargin as MG
    at = MG.spot(op)
    if at is None:
        return (0, 0)
    wide, card = op.text.width(), MG.width(op)
    x = max(0, min(at[0], wide - card))
    before, after = x, wide - x - card
    if after <= before and after <= SIDE and before - GAP >= TEXT_LEAST:
        return (0, wide - x + GAP)
    if before < after and before <= SIDE and after - GAP >= TEXT_LEAST:
        return (x + card + GAP, 0)
    return (0, 0)
