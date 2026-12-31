"""4.317.0 (his words 2026-12-23 11:45 MT: "the tools that appear near the find dont clearly allow the user to see if the find
is labeled as not text, exclusion for the effrot or for everything. That menu needs to also be moveable and I think it needs
to allow all the tools in it maybe in an expandable menu"): the bar says how the find is labeled (findlabel) and marks that
button; More opens every choice of the card in place (quickmore; his card "A. The bar opens up in place"); it drags by its
grip or any empty spot, and stays there for every find until Back to the Find ("It stays where you put it").

4.296.0 (his words 2026-12-22 14:09 MT; cardmin.py): the bar shows only while the Decision Card is minimized, never with it;
its top line says the term and the meaning Add would add; its buttons are taller and further apart; with several meanings
known, Add reads Pick meaning and opens the card. Every find of one term picked (a click in the Term List) counts as one.

CS-A (4.282.0; claude/stationkeeper-acronyms-direction.md, "The decision card built for speed", design item 5): the
quick bar, four buttons, an icon and a short word each (his words 2026-12-21 19:17 MT), at a clicked find on Decide's page:
under it, or the clearest spot above, beside or along its line when that would cover another find to decide or the card (CC-A,
4.293.0), never over it. His words, 2026-12-21 17:21 MT: "if you click on the box of a find, could the most commonly used
features have a button right there near the box and the preview window (so people don't have to move their mouse a lot
or as quickly)? I don't want to get rid of that big decision box". His cards: CS-Q2 "Four-icon bar under the box", CS-Q3
"Card's pick, waits on doubt".

Add (the meaning picked on the card; greyed when the Acronym Database knows two or more meanings, so he picks on the card),
Not a term: this effort, Not text on a picture find or Ordinary word on a typed one (call e), Edit the find (opens it on
the card). Each press is the card's own button, so what it does, its line and its Undo are the card's. Same icons and
colors as the card's tiles; the hover names each. One find at a time, not several picked, and hidden while Edit the find or
another panel is open (call d). Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import QPoint, QRect, QRectF, QSize, Qt
from PySide6.QtWidgets import QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QScrollArea, QToolButton, QVBoxLayout, QWidget
from PySide6.QtGui import QColor, QPainter

import diag
from . import acrmargin as MG, acrpdfview as PD, cardicons as CI, cardtiles as CT, design as D, heldcard as HC, takenback as TB

GAP = 6
LINE = 5
BTN = 34                  # 4.296.0: 34 high and 8 apart (30 and 3 before; "Buttons are also cramped and crowded")
APART, EDGE = 8, 8
LEAST = 300               # the bar is never narrower, so its top line can be read
ADD_WAIT = "Several meanings known: opens the Decision Card to pick one"
PICK = "Pick meaning"


GRIP = 10
HOME = "Back to the Find"
HOME_TIP = "Puts the Quick Bar beside each find again"
GRIP_TIP = "Drag to move the Quick Bar; it stays where you put it"
AT = "acr_quick_at"
_AT = []                   # the spot once read: the bar is placed again at every scroll


def free_at():
    """Where he put the bar ((x, y) in the page view, this PC), or None: beside each find."""
    if not _AT:
        try:
            import app_gui as A
            got = (A.load_settings() or {}).get(AT)
            _AT.append((int(got[0]), int(got[1])) if isinstance(got, list) and len(got) == 2 else None)
        except Exception:  # noqa: BLE001  settings unreadable: beside the find
            diag.swallowed()
            _AT.append(None)
    return _AT[0]


def set_free(at):
    _AT[:] = [(int(at[0]), int(at[1])) if at else None]
    try:
        import app_gui as A
        st = A.load_settings() or {}
        st[AT] = [int(at[0]), int(at[1])] if at else None
        A.save_settings(st)
    except Exception:  # noqa: BLE001
        diag.swallowed()


def home(op):
    """Back to the Find."""
    set_free(None)
    op._quick_off = None
    diag.activity("acronym_quick_bar_home")
    return place(op)


def _held(at, size, vp):
    """(x, y) kept inside the page's view."""
    return (int(max(vp.left(), min(at[0], vp.right() - size[0] + 1))), int(max(vp.top(), min(at[1], vp.bottom() - size[1] + 1))))


def free_rect(op):
    """The room a bar he moved takes over the page (cardclear slides a find out from under it), or None."""
    from . import cardmin as CM
    q, at = getattr(op, "quick", None), free_at()
    try:
        if at is None or q is None or _card(op) is None or not CM.hidden(op):
            return None
        return QRect(QPoint(*_held(at, (q.width(), q.height()), MG.host(op).viewport().geometry())), q.size())
    except RuntimeError:                                   # the view closed under it
        return None


class Grip(QWidget):
    """Six dots at the bar's left."""

    def __init__(self):
        super().__init__()
        self.setFixedWidth(GRIP); self.setToolTip(GRIP_TIP); self.setAccessibleName(GRIP_TIP)

    def paintEvent(self, _e):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen); p.setBrush(QColor(D.tokens()["muted"]))
        for x in (0, 5):
            for y in (-7, 0, 7):
                p.drawEllipse(x, self.height() // 2 + y - 1, 3, 3)
        p.end()


class Mover(MG.Mover):
    """A press on the grip, the top line or an empty spot moves the bar, as it does the Decision Card."""

    def put(self, at, save=True):
        q = self.card
        at = _held(at, (q.width(), q.height()), MG.host(self.op).viewport().geometry())
        q.move(*at)
        if save:
            set_free(at)
            diag.activity("acronym_quick_bar_moved")
            place(self.op)
        return at


def _card(op):
    """The open decision card of one term, or None (4.296.0: all its finds picked too, as a click in the Term List does)."""
    f = getattr(op, "bar", None)
    if f is None or getattr(f, "kind", None) != "decide" or len(getattr(f, "terms", [])) != 1:
        return None
    if not getattr(op, "sel", None) or getattr(op, "new_text", "") or getattr(op, "new_area", None) is not None:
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
    "redraw": ("Redraw box", "redraw", "change", "tile:redraw"),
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
CHECK = "\u2713 "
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


def waits(op):
    """The Quick Bar stands in for the card and its find has several known meanings: Add opens the card to pick one."""
    from . import cardmin as CM, decidecard as DD
    f = _card(op)
    return f is not None and CM.hidden(op) and DD.several_known(op.session, f.terms[0])


def _press_key(op, f, key):
    if key == "add" and waits(op):
        return __import__("skqt.cardmin", fromlist=["x"]).peek(op)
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
    b.setIconSize(QSize(18, 18))
    b.setFixedHeight(BTN); b.setCursor(Qt.PointingHandCursor)
    b.setStyleSheet(f"QToolButton{{background:{bg};color:{fg};border:1px solid {line};border-radius:5px;"
                    f"padding:0 11px 0 8px;font-size:9pt;font-weight:600}}"
                    f"QToolButton:hover{{border:1px solid {fg}}}"
                    f"QToolButton[now=\"true\"]{{border:2px solid {fg if kind != 'add' else t['go_fg']}}}" + off
                    + f"QToolButton[now=\"true\"]:disabled{{border:2px solid {fg};color:{fg}}}")
    b.clicked.connect(lambda _c=False: press(bar.op, key, fn))
    bar.flow.addWidget(b)
    if key != "assign":                                    # 4.348.0: a held place's button is not his to pick (heldcard)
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
        out = QHBoxLayout(self); out.setContentsMargins(EDGE, EDGE - 2, EDGE, EDGE); out.setSpacing(EDGE)
        self.grip = Grip(); out.addWidget(self.grip)
        h = QVBoxLayout(); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(LINE); out.addLayout(h)
        top = QHBoxLayout(); top.setContentsMargins(0, 0, 0, 0); top.setSpacing(EDGE); h.addLayout(top)
        self.says = QLabel(""); self.says.setTextFormat(Qt.PlainText)      # what Add would add, now that the card is out of view
        self.says.setStyleSheet(f"color:{t['text']};font-size:9pt;border:0;background:transparent")
        top.addWidget(self.says)
        self.chip = QLabel(""); self.chip.setTextFormat(Qt.PlainText); top.addWidget(self.chip)      # 4.317.0: the find's label
        top.addStretch(1)
        self.home = QToolButton(self); self.home.setText(HOME); self.home.setToolTip(HOME_TIP); self.home.setCursor(Qt.PointingHandCursor)
        self.home.setStyleSheet(f"QToolButton{{border:0;background:transparent;color:{t['accent']};font-size:9pt}}"
                                f"QToolButton:hover{{text-decoration:underline}}")
        self.back = QToolButton(self); self.back.setText(TB.BACK); self.back.setToolTip(TB.TIP); self.back.setCursor(Qt.PointingHandCursor)
        self.back.setStyleSheet(self.home.styleSheet()); self.back.clicked.connect(lambda _c=False: _click(op.bar.b_back)); top.addWidget(self.back)
        self.home.clicked.connect(lambda _c=False: home(op)); top.addWidget(self.home)
        from .adaptive import FlowLayout
        self.inner = QWidget(self); self.inner.setStyleSheet("background:transparent")
        self.flow = FlowLayout(self.inner, spacing=APART)                # 4.292.0: more buttons wrap onto a second line
        h.addWidget(self.inner)
        self.keys = chosen()
        HC.bar_buttons(self, lambda key, word, kind: _button(self, key, "add", kind, lambda f: HC.bar_press(op, f, key), word))
        for key in self.keys:
            word, icon, kind, _how = CHOICES[key]
            _button(self, key, icon, kind, lambda f, key=key: _press_key(op, f, key), word)
        from . import quickmore as QM
        self.more = QM.button(self); self.flow.addWidget(self.more)
        self.panel = QM.Panel(self)
        self.scroll = QScrollArea(self); self.scroll.setFrameShape(QFrame.NoFrame); self.scroll.setWidget(self.panel)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet("QScrollArea{background:transparent}")
        h.addWidget(self.scroll)
        self.mover = Mover(op, self); self.mover.watch(self.grip)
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
            if q.parentWidget() is MG.host(op):
                return q
            q.hide(); q.deleteLater()
    except RuntimeError:
        pass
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
    q.third = "nottext" if x.get("conf") is not None or PD.pictured(op) else "ordinary"
    f._quick_third = q.third
    third = q.btns.get("third")
    if third is not None:
        third.setIcon(CI.icon(q.third, CT.colors("never")[0], D.tokens()["muted"]))
        third.setText(WORDS[q.third])                      # _mark puts the check back
    from . import findlabel as FL, quickmore as QM
    labels = FL.on_card(op, f)
    _key, words, kind = labels[0]
    if q.chip.text() != words or not q.chip.styleSheet():
        fg, bg = FL.colors(kind)
        q.chip.setText(words); q.chip.setToolTip("How this find is labeled now: " + "; ".join(x[1] for x in labels))
        q.chip.setStyleSheet(f"background:{bg};color:{fg};border:1px solid {fg};border-radius:4px;padding:1px 6px;font-size:9pt;font-weight:600")
    now = FL.keys(labels)
    for key, b in q.btns.items():
        _mark(b, ("effort" if key == "not" else q.third if key == "third" else key) in now)
    taken = getattr(f, "b_back", None) is not None
    q.back.setVisible(taken)
    QM.fill(q, op, f)
    doubt = DD.several_known(op.session, t)
    meaning = DD.picked_text(f)
    q.line = f"{t}: " + ("several meanings known" if doubt else meaning or "no meaning yet")
    held = HC.bar_fill(q, f)                               # 4.348.0 (HP-A): Assign, or Choose Meaning, in place of Add
    for key, b in q.btns.items():
        if key == "add":
            b.setVisible(not held)
            b.setText(PICK if doubt else (CHECK if b.property("now") else "") + WORDS["add"])
            b.setEnabled(f.main.isEnabled())
            b.setToolTip((TB.FIRST.capitalize() if taken else ADD_WAIT if doubt else
                          "Add to effort list" + (f" as {meaning}" if meaning else " with no meaning yet")) + ". " + CHOOSE_TIP)
            continue
        if key == "edit":
            b.setEnabled(not taken)                        # 4.378.0 (D42 b)
            b.setToolTip((TB.FIRST.capitalize() if taken else "Edit the find: open it on the Decision Card") + ". " + CHOOSE_TIP)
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


def _mark(b, on):
    """4.317.0: the button that is the find's label now: a thicker outline, and a check before its word (_fill keeps it)."""
    if bool(b.property("now")) != bool(on):
        b.setProperty("now", bool(on))
        b.style().unpolish(b); b.style().polish(b)
    word = b.text().removeprefix(CHECK)
    b.setText((CHECK if on else "") + word)


def _fit(q, op):
    """As wide as its buttons in one line, or as wide as the page and on two lines when they do not fit beside the card."""
    pad = 3 * EDGE + GRIP
    room = MG.host(op).viewport().width() - 4
    one = q.flow.sizeHint().width()
    w = max(min(max(one, LEAST), room - pad), max((b.sizeHint().width() for b in list(q.btns.values()) + list(q.held.values())), default=0))
    q.inner.setFixedSize(w, q.flow.heightForWidth(w))
    q.home.setVisible(free_at() is not None)
    chip = q.chip.sizeHint()
    links = [x for x, on in ((q.home, free_at() is not None), (q.back, getattr(op.bar, "b_back", None) is not None)) if on]
    left = w - chip.width() - EDGE - sum(x.sizeHint().width() + EDGE for x in links)
    line = max(q.says.fontMetrics().height() + 2, chip.height())
    fm = q.says.fontMetrics()
    q.says.setFixedSize(max(30, min(left, fm.horizontalAdvance(q.line) + 4)), line)
    q.says.setText(fm.elidedText(q.line, Qt.ElideRight, q.says.width()))
    q.says.setToolTip(q.line)
    high = q.inner.height() + line + LINE + 2 * EDGE - 2
    from . import quickmore as QM
    tall = QM.fit(q, w, MG.host(op).viewport().height() - high - LINE - 4)
    q.setFixedSize(w + pad, high + (tall + LINE if tall else 0))
    q.layout().activate()


def pick(r, size, vp, others, card):
    """CC-A (4.293.0; his card 2026-12-21 20:18 MT: "Yes, pick the clearest spot"): where the bar goes for the find r, inside
    vp: under it, else above, beside, then along its line; the first spot clear of the other finds still to decide and of the
    Decision Card, else the one that covers the fewest. Never over r itself. None when the find fills the view."""
    w, h = size
    left, right, top, bottom = vp.left() + 2, max(vp.left() + 2, vp.right() - w - 2), vp.top(), vp.bottom() - h + 1
    fit = lambda x: int(min(max(x, left), right))          # noqa: E731
    under, above = r.bottom() + GAP, r.top() - GAP - h
    mid = int(min(max(r.center().y() - h // 2, top), max(top, bottom)))
    rows = [y for y in (under, above) if top <= y <= bottom]
    spots = [(fit(r.left()), y) for y in rows]
    spots += [(x, mid) for x in (r.right() + GAP, r.left() - GAP - w) if left <= x <= right]
    edges = [x for o in list(others) + ([card] if card is not None else []) for x in (o.left() - GAP - w, o.right() + GAP)]
    along = sorted({fit(x) for x in edges + [r.right() - w] if r.left() - w <= x <= r.right()}, key=lambda x: abs(x - r.left()))
    spots += [(x, y) for y in rows for x in along]
    best = None
    for x, y in spots:
        q = QRect(int(x), int(y), w, h)
        if q.intersects(r):
            continue
        n = sum(1 for o in others if q.intersects(o)) + (len(others) + 1 if card is not None and q.intersects(card) else 0)
        if best is None or n < best[0]:
            best = (n, (q.x(), q.y()))
        if not n:
            break
    return best[1] if best else None


def _others(op, near):
    """The boxes of the other finds still to decide near the selected one, in the viewport's coordinates."""
    from . import cardclear as CC
    out = []
    if op.state == "text":
        return [CC.text_rect(op, i).toRect() for i, x in enumerate(op.items) if i not in op.sel and "span" in x
                and op.visible(i) and op.kind(x) in ("decide", "doubt")]
    zone = op.view.mapToScene(near).boundingRect()
    hit = lambda b: b[0] < zone.right() and b[2] > zone.left() and b[1] < zone.bottom() and b[3] > zone.top()   # noqa: E731
    boxes = [x["box"] for i, x in enumerate(op.items) if i not in op.sel and hit(x["box"]) and op.visible(i)
             and op.kind(x) in ("decide", "doubt")]
    if op.state == "pages":                                # the finds of the file's other passages on the same pages
        boxes += [b for b in getattr(op, "_wp_todo", []) if hit(b)]
    for b in boxes:
        out.append(op.view.mapFromScene(QRectF(b[0], b[1], b[2] - b[0], b[3] - b[1])).boundingRect())
    return out


def _rect(op):
    """The selected find in the viewport; the first of them when every find of the term is picked."""
    if len(op.sel) < 2:
        return op.sel_rect()
    from . import cardclear as CC
    return (CC.text_rect(op, op.sel[0]) if op.state == "text" else CC._box_rect(op, op.sel[0])).toRect()


def _spot(q, op):
    """The clearest spot at the find, in the host's coordinates; None when the find is out of view."""
    r = _rect(op)
    h_ = MG.host(op)
    vp = h_.viewport().geometry()
    if r is None:
        return None
    at = vp.topLeft()
    if r.bottom() + at.y() < vp.top() or r.top() + at.y() > vp.bottom():
        return None                                        # the find is scrolled out of view
    w, h = q.width(), q.height()
    r = r.translated(at)
    off = getattr(op, "_quick_off", None)                  # 4.317.0: More and Less leave the bar's corner where it was
    if off is not None and off[0] is op.bar:
        p = r.topLeft() + off[1]
        kept = _held((p.x(), p.y()), (w, h), vp)
        if not QRect(*kept, w, h).intersects(r):
            return kept
    r = r.translated(-at)
    others = [o.translated(at) for o in _others(op, r.adjusted(-2 * w, -2 * h, 2 * w, 2 * h))]
    r = r.translated(at)
    return pick(r, (w, h), vp, others, None) or _corner(r, (w, h), vp)     # 4.296.0: the card is out of view while the bar shows


def _corner(r, size, vp):
    """4.317.0: no spot beside the find is big enough (More open): the corner of the page that covers least of it."""
    spots = [_held((x, y), size, vp) for x in (vp.left(), vp.right()) for y in (vp.bottom(), vp.top())]
    under = lambda s: (lambda o: o.width() * o.height() if o.isValid() else 0)(QRect(*s, *size).intersected(r))   # noqa: E731
    return min(spots, key=under)


def place(op):
    """Shown at the selected find while its Decision Card is minimized (4.296.0; one find, no panel open); hidden otherwise."""
    try:
        f = _card(op)
        if f is None or not __import__("skqt.cardmin", fromlist=["x"]).hidden(op):
            return hide(op)
        q = _get(op)
        _fill(q, op, f)
        _fit(q, op)
        at = free_at()
        at = _held(at, (q.width(), q.height()), MG.host(op).viewport().geometry()) if at is not None else _spot(q, op)
        if at is None:
            return hide(op)
        q.move(*at); q.show(); q.raise_()
        return q
    except RuntimeError:                                   # the view closed under it
        op.quick = None
        return None
