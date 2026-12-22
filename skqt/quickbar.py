"""CS-A (4.282.0; claude/stationkeeper-acronyms-direction.md, "The decision card built for speed", design item 5): the
quick bar, four icon buttons right under a clicked find on Decide's page (above it when the find is near the bottom of the
view), never over it. His words, 2026-12-21 17:21 MT: "if you click on the box of a find, could the most commonly used
features have a button right there near the box and the preview window (so people don't have to move their mouse a lot
or as quickly)? I don't want to get rid of that big decision box". His cards: CS-Q2 "Four-icon bar under the box", CS-Q3
"Card's pick, waits on doubt".

Add (the meaning picked on the card; greyed when this PC's database knows two or more meanings, so he picks on the card),
Not a term: this effort, Not text on a picture find or Ordinary word on a typed one (call e), Edit the find (opens it on
the card). Each press is the card's own button, so what it does, its line and its Undo are the card's. Same icons and
colors as the card's tiles; the hover names each. One find at a time, not several picked, and hidden while Edit the find or
another panel is open (call d). Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QToolButton
from PySide6.QtGui import QColor

import diag
from . import cardicons as CI, cardtiles as CT, design as D

GAP = 6
BTN = 30
ADD_WAIT = "Several meanings known: pick the meaning on the Decision Card"


def _card(op):
    """The open decision card of one find, or None."""
    f = getattr(op, "bar", None)
    if f is None or getattr(f, "kind", None) != "decide" or len(getattr(f, "terms", [])) != 1:
        return None
    if len(getattr(op, "sel", []) or []) != 1 or getattr(op, "new_text", "") or getattr(op, "new_area", None) is not None:
        return None
    if getattr(f, "open_panel", None) is not None:
        return None
    return f


def _button(bar, key, icon, kind, fn):
    t = D.tokens()
    fg, bg = (t["go_fg"], t["go"]) if kind == "add" else CT.colors(kind)
    b = QToolButton(bar)
    b.setIcon(CI.icon(icon, fg, t["faint"])); b.setIconSize(QSize(18, 18))
    b.setFixedSize(BTN, BTN); b.setCursor(Qt.PointingHandCursor)
    b.setStyleSheet(f"QToolButton{{background:{bg};border:1px solid {bg};border-radius:5px}}"
                    f"QToolButton:hover{{border:1px solid {fg}}}"
                    f"QToolButton:disabled{{background:{t['surface2']};border:1px dashed {t['border']}}}")
    b.clicked.connect(lambda _c=False: press(bar.op, key, fn))
    bar.layout().addWidget(b)
    bar.btns[key] = b
    return b


def press(op, key, fn):
    f = _card(op)
    if f is None:
        return None
    diag.activity("acronym_quick_bar", n=1)
    return fn(f)


def _click(b):
    if b is not None and b.isEnabled():
        b.click()
        return True
    return False


class Bar(QFrame):
    def __init__(self, op, host):
        super().__init__(host)
        t = D.tokens()
        self.op, self.btns = op, {}
        self.setObjectName("quickBar")
        self.setStyleSheet(f"QFrame#quickBar{{background:{t['surface']};border:1px solid {t['border']};border-radius:7px}}")
        sh = QGraphicsDropShadowEffect(self); sh.setBlurRadius(8); sh.setOffset(0, 1); sh.setColor(QColor(0, 0, 0, 45))
        self.setGraphicsEffect(sh)
        h = QHBoxLayout(self); h.setContentsMargins(3, 3, 3, 3); h.setSpacing(3)
        _button(self, "add", "add", "add", lambda f: _click(f.main))
        _button(self, "not", "effort", "here", lambda f: _click((f.why or {}).get("effort")))
        _button(self, "third", "nottext", "never", lambda f: _click((f.why or {}).get(self.third)))
        _button(self, "edit", "edit", "change", lambda f: __import__("skqt.decidecard", fromlist=["x"]).open_fix(op, f))
        self.third = "nottext"
        self.setToolTip(__import__("skqt.partnames", fromlist=["x"]).hover("Quick Bar"))   # PN-A (4.291.0)
        self.adjustSize()


def _get(op):
    q = getattr(op, "quick", None)
    try:
        if q is not None and q.parentWidget() is not None:
            from . import acrmargin as MG
            if q.parentWidget() is MG.host(op):
                return q
            q.hide(); q.deleteLater()
    except RuntimeError:
        pass
    from . import acrmargin as MG
    op.quick = Bar(op, MG.host(op))
    return op.quick


def hide(op):
    q = getattr(op, "quick", None)
    if q is not None:
        try:
            q.hide()
        except RuntimeError:
            op.quick = None
    return None


def show(op):
    return place(op)


def _fill(q, op, f):
    """Each button's state and hover from the card: greyed when the card's own choice is."""
    from . import decidecard as DD, notwhy as NW
    t = f.terms[0]
    x = op.items[op.sel[0]] if op.sel and op.sel[0] < len(op.items) else {}
    q.third = "nottext" if x.get("conf") is not None or getattr(op, "state", "") == "picture" else "ordinary"
    third = q.btns["third"]
    third.setIcon(CI.icon(q.third, CT.colors("never")[0], D.tokens()["faint"]))
    doubt = DD.several_known(op.session, t)
    add = q.btns["add"]
    add.setEnabled(not doubt and f.main.isEnabled())
    meaning = DD.picked_text(f)
    add.setToolTip(f"Add to effort list: {ADD_WAIT}" if doubt else
                   "Add to effort list" + (f" as {meaning}" if meaning else " with no meaning yet"))
    for key, name in (("not", "effort"), ("third", q.third)):
        b, src = q.btns[key], (f.why or {}).get(name)
        ok = src is not None and src.isEnabled()
        b.setEnabled(ok)
        words, says = NW.SAYS[name]
        title = "Not a term: this effort" if name == "effort" else words
        b.setToolTip(CT.tip(title, says) if ok else (src.toolTip() if src is not None else title))
    q.btns["edit"].setToolTip("Edit the find: open it on the Decision Card")


def _spot(q, op):
    """Under the find's box, or above it near the bottom of the view; never over the find, inside the view."""
    from . import acrmargin as MG
    r = op.sel_rect()
    h_ = MG.host(op)
    vp = h_.viewport().geometry()
    if r is None:
        return None
    r = r.translated(vp.topLeft())
    w, h = q.sizeHint().width(), q.sizeHint().height()
    x = min(max(r.left(), vp.left() + 2), max(vp.left() + 2, vp.right() - w - 2))
    if r.bottom() + GAP + h <= vp.bottom():
        y = r.bottom() + GAP
    elif r.top() - GAP - h >= vp.top():
        y = r.top() - GAP - h
    else:
        return None                                        # the find fills the view: the card is enough
    if r.bottom() < vp.top() or r.top() > vp.bottom():
        return None                                        # the find is scrolled out of view
    return int(x), int(y)


def place(op):
    """Shown under the selected find while its card is open (one find, no panel open); hidden otherwise."""
    try:
        f = _card(op)
        if f is None:
            return hide(op)
        q = _get(op)
        _fill(q, op, f)
        at = _spot(q, op)
        if at is None:
            return hide(op)
        q.adjustSize(); q.move(*at); q.show(); q.raise_()
        return q
    except RuntimeError:                                   # the view closed under it
        op.quick = None
        return None
