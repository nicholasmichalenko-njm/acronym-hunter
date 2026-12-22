"""CS-A (4.282.0; claude/stationkeeper-acronyms-direction.md, "The decision card built for speed", design item 5): the
quick bar, four buttons, an icon and a short word each (his words 2026-12-21 19:17 MT), right under a clicked find on Decide's page (above it when the find is near the bottom of the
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
from PySide6.QtWidgets import QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QToolButton, QWidget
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


WORDS = {"add": "Add", "not": "Not a term", "nottext": "Not text", "ordinary": "Ordinary", "edit": "Edit"}

# 4.292.0 (his words 2026-12-21 19:21 MT: "want to be able to customize the buttons here include add and remove them"):
# the buttons he picks, by a right-click on the bar. key: (short word, icon, kind, the card's choice it presses)
CHOICES = {
    "add": ("Add", "add", "add", "main"),
    "not": ("Not a term", "effort", "here", "why:effort"),
    "doc": ("This document", "doc", "here", "why:doc"),
    "here": ("This page", "page", "here", "why:here"),
    "inword": ("In a word", "inword", "here", "why:inword"),
    "misread": ("Misread", "misread", "never", "why:misread"),
    "third": ("Not text", "nottext", "never", "why:third"),
    "excl_effort": ("Exclude: this effort", "excl_effort", "never", "why:excl_effort"),
    "excl_every": ("Exclude: all efforts", "excl_every", "never", "why:excl_every"),
    "excl_only": ("Only as meaning", "excl_only", "never", "why:excl_only"),
    "review": ("Author review", "review", "review", "later"),
    "edit": ("Edit", "edit", "change", "edit"),
    "pick": ("Pick letters", "pick", "change", "tile:pick"),
    "plural": ("Plural of", "plural", "change", "tile:plural"),
    "form": ("A form of", "form", "change", "tile:form"),
    "wrong": ("Wrong form of", "wrong", "change", "tile:wrong"),
}
MENU = {"not": "Not a term: this effort", "third": "Not text on a picture, Ordinary word on typed text",
        "edit": "Edit the find", "doc": "Not a term: this document", "here": "Not a term: this page only",
        "inword": "Part of a word...", "excl_effort": "Exclusion list: this effort",
        "excl_every": "Exclusion list: every effort", "excl_only": "Exclusion list: only as a meaning"}
USUAL = ["add", "not", "third", "edit"]
MOST = 6
SETTING = "acr_quick_bar"
CHOOSE_TIP = "Right-click to choose these buttons"


def chosen():
    """The buttons he picked, in the card's order; the usual four until he picks."""
    try:
        import app_gui as A
        got = (A.load_settings() or {}).get(SETTING)
    except Exception:  # noqa: BLE001  settings unreadable: the usual four
        got = None
    if not isinstance(got, list):
        return list(USUAL)
    keys = [k for k in CHOICES if k in got]
    return keys[:MOST] or list(USUAL)


def set_chosen(keys):
    import app_gui as A
    st = A.load_settings() or {}
    st[SETTING] = None if keys is None else [k for k in CHOICES if k in keys][:MOST]
    A.save_settings(st)


def _source(f, key):
    """The card's own button for a quick bar key, or None."""
    how = CHOICES[key][3]
    if how == "main":
        return getattr(f, "main", None)
    if how == "later":
        return getattr(f, "b_later", None)
    if how.startswith("why:"):
        name = how[4:]
        if name == "third":
            name = getattr(f, "_quick_third", "nottext")
        return (getattr(f, "why", None) or {}).get(name)
    if how.startswith("tile:"):
        return next((b for b in getattr(f, "choices", []) or [] if getattr(b, "icon_key", None) == how[5:]), None)
    return None


def _press_key(op, f, key):
    if key == "edit":
        return __import__("skqt.decidecard", fromlist=["x"]).open_fix(op, f)
    return _click(_source(f, key))


def _rgba(hexcolor, a):
    c = QColor(hexcolor)
    return f"rgba({c.red()},{c.green()},{c.blue()},{a})"


def _button(bar, key, icon, kind, fn, word):
    """An icon with a short word beside it (his words 2026-12-21 19:17 MT: "text Add, Ordinary, Not Text, could work.
    Shorter versions of the full size buttons along with the icons"); Add in the card's orange, faded when it waits."""
    t = D.tokens()
    if kind == "add":                                      # the card's Add to effort list orange ("the plus box needs to be
        fg, bg, line = t["go_fg"], t["go"], t["go"]        # the same color as the Add to effort list button")
        off = (f"QToolButton:disabled{{background:{_rgba(t['go'], 70)};color:{t['text']};"
               f"border:1px dashed {t['go_mark']}}}")
    else:
        fg, bg = CT.colors(kind)
        line = _rgba(fg, 110)
        off = (f"QToolButton:disabled{{background:{t['surface2']};color:{t['muted']};"
               f"border:1px dashed {t['border']}}}")
    b = QToolButton(bar)
    b.setText(word)
    b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
    b.setIcon(CI.icon(icon, fg if kind != "add" else t["go_fg"], t["text"] if kind == "add" else t["muted"]))
    b.setIconSize(QSize(16, 16))
    b.setFixedHeight(BTN); b.setCursor(Qt.PointingHandCursor)
    b.setStyleSheet(f"QToolButton{{background:{bg};color:{fg};border:1px solid {line};border-radius:5px;"
                    f"padding:0 7px 0 4px;font-size:8.5pt;font-weight:600}}"
                    f"QToolButton:hover{{border:1px solid {fg}}}" + off)
    b.clicked.connect(lambda _c=False: press(bar.op, key, fn))
    bar.flow.addWidget(b)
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
        h = QHBoxLayout(self); h.setContentsMargins(3, 3, 3, 3); h.setSpacing(0)
        from .adaptive import FlowLayout
        self.inner = QWidget(self); self.inner.setStyleSheet("background:transparent")
        self.flow = FlowLayout(self.inner, spacing=3)                # 4.292.0: more buttons wrap onto a second line
        h.addWidget(self.inner)
        self.keys = chosen()
        for key in self.keys:
            word, icon, kind, _how = CHOICES[key]
            _button(self, key, icon, kind, lambda f, key=key: _press_key(op, f, key), word)
        self.third = "nottext"
        self.setToolTip(__import__("skqt.partnames", fromlist=["x"]).hover("Quick Bar") + " " + CHOOSE_TIP)   # PN-A (4.291.0)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(lambda p: choose_menu(self, self.mapToGlobal(p)))
        for b in self.btns.values():
            b.setContextMenuPolicy(Qt.CustomContextMenu)
            b.customContextMenuRequested.connect(lambda p, b=b: choose_menu(self, b.mapToGlobal(p)))
        self.adjustSize()


def choose_menu(q, at=None, run=True):
    """The tick list of every card choice, and Back to the usual four. Returns the menu (run False: not shown)."""
    from PySide6.QtWidgets import QMenu
    m = QMenu(q)
    head = m.addAction(f"Buttons on this bar (up to {MOST})"); head.setEnabled(False)
    keys = chosen()
    for key, (word, *_x) in CHOICES.items():
        act = m.addAction(MENU.get(key, word))
        act.setCheckable(True); act.setChecked(key in keys)
        act.setEnabled(key in keys or len(keys) < MOST)
        act.setData(key)
        act.toggled.connect(lambda on, key=key: _toggle(q.op, key, on))
    m.addSeparator()
    back = m.addAction("Back to the usual four"); back.setEnabled(keys != USUAL)
    back.triggered.connect(lambda: _reset(q.op))
    q._menu = m
    if run and at is not None:
        m.exec(at)
    return m


def _rebuild(op):
    q = getattr(op, "quick", None)
    try:
        if q is not None:
            q.hide(); q.deleteLater()
    except RuntimeError:
        pass
    op.quick = None
    diag.activity("acronym_quick_bar_chosen", n=len(chosen()))
    return place(op)


def _toggle(op, key, on):
    keys = chosen()
    if on and key not in keys:
        keys.append(key)
    elif not on and key in keys:
        if len(keys) == 1:
            return _rebuild(op)                            # the bar keeps one button: the right-click needs one
        keys.remove(key)
    set_chosen(keys)
    return _rebuild(op)


def _reset(op):
    set_chosen(None)
    return _rebuild(op)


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
    f._quick_third = q.third
    third = q.btns.get("third")
    if third is not None:
        third.setIcon(CI.icon(q.third, CT.colors("never")[0], D.tokens()["muted"]))
        third.setText(WORDS[q.third])
    q.adjustSize()
    doubt = DD.several_known(op.session, t)
    for key, b in q.btns.items():
        if key == "add":
            b.setEnabled(not doubt and f.main.isEnabled())
            meaning = DD.picked_text(f)
            b.setToolTip((f"Add to effort list: {ADD_WAIT}" if doubt else
                          "Add to effort list" + (f" as {meaning}" if meaning else " with no meaning yet"))
                         + ". " + CHOOSE_TIP)
            continue
        if key == "edit":
            b.setEnabled(True)
            b.setToolTip("Edit the find: open it on the Decision Card. " + CHOOSE_TIP)
            continue
        src = _source(f, key)
        ok = src is not None and src.isEnabled() and src.isVisibleTo(f) if src is not None else False
        b.setEnabled(bool(ok))
        if key in ("not", "third") or key in NW.SAYS:
            name = "effort" if key == "not" else q.third if key == "third" else key
            words, says = NW.SAYS[name]
            title = "Not a term: this effort" if name == "effort" else words
        else:
            title, says = (src.text() if src is not None else CHOICES[key][0]), getattr(src, "says", "")
        tip = (CT.tip(title, says) if says else title) if ok else (src.toolTip() if src is not None else
                                                                    f"{title}: not on this card")
        b.setToolTip(tip + ". " + CHOOSE_TIP if not tip.endswith(".") else tip + " " + CHOOSE_TIP)


def _fit(q, op):
    """As wide as its buttons in one line, or as wide as the page and on two lines when they do not fit beside the card."""
    from . import acrmargin as MG
    room = MG.host(op).viewport().width() - 4
    one = q.flow.sizeHint().width()
    w = max(min(one, room - 6), max((b.sizeHint().width() for b in q.btns.values()), default=0))
    q.inner.setFixedSize(w, q.flow.heightForWidth(w))
    q.setFixedSize(w + 6, q.inner.height() + 6)


def _spot(q, op):
    """Under the find's box, or above it near the bottom of the view; never over the find, inside the view."""
    from . import acrmargin as MG
    r = op.sel_rect()
    h_ = MG.host(op)
    vp = h_.viewport().geometry()
    if r is None:
        return None
    r = r.translated(vp.topLeft())
    w, h = q.width(), q.height()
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
        _fit(q, op)
        at = _spot(q, op)
        if at is None:
            return hide(op)
        q.move(*at); q.show(); q.raise_()
        return q
    except RuntimeError:                                   # the view closed under it
        op.quick = None
        return None
