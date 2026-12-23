"""More on the Quick Bar (4.317.0): every choice of the Decision Card, opened in place under the bar's own buttons. His words,
2026-12-23 11:45 MT: "I think it needs to allow all the tools in it maybe in an expandable menu"; his card 11:51 MT: "A. The
bar opens up in place". The same buttons in the same rows and order as the card (cardtiles), so they look alike and follow
its look; each press is the card's own button, greyed when the card's is, and the find's label has its check. Under them
Author Review, Take Off and Move for a term on a list, and Meaning and Type, which opens the card for this find.
Open or closed is kept on this PC. Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QToolButton, QVBoxLayout, QWidget

import diag
from . import cardtiles as CT, design as D
from .adaptive import FlowLayout

SETTING = "acr_quick_more"
_OPEN = []                 # open or closed once read: asked at every scroll
MORE, LESS = "More \u25be", "Less \u25b4"
MORE_TIP, LESS_TIP = "Every choice of the Decision Card, here", "Closes the extra choices"
MEANING = "Meaning and Type..."
MEANING_TIP = "Opens the Decision Card for this find, to pick or type its meaning and say what it is"


def is_open():
    if not _OPEN:
        try:
            import app_gui as A
            _OPEN.append(bool((A.load_settings() or {}).get(SETTING)))
        except Exception:  # noqa: BLE001  settings unreadable: closed
            diag.swallowed()
            _OPEN.append(False)
    return _OPEN[0]


def set_open(yes):
    import app_gui as A
    _OPEN[:] = [bool(yes)]
    st = A.load_settings() or {}
    st[SETTING] = bool(yes)
    A.save_settings(st)


def button(bar):
    from . import quickbar as QB
    t = D.tokens()
    b = QToolButton(bar)
    b.setFixedHeight(QB.BTN); b.setCursor(Qt.PointingHandCursor)
    b.setStyleSheet(f"QToolButton{{background:{t['surface']};color:{t['text']};border:1px solid {t['border_strong']};"
                    f"border-radius:5px;padding:0 10px;font-size:9pt;font-weight:600}}QToolButton:hover{{border-color:{t['text']}}}")
    b.clicked.connect(lambda _c=False: toggle(bar.op))
    return b


def toggle(op):
    """More or Less; the bar's corner stays where it is."""
    from . import quickbar as QB, acrmargin as MG
    set_open(not is_open())
    q, r = op.quick, QB._rect(op)
    if QB.free_at() is None and r is not None:
        op._quick_off = (op.bar, q.pos() - r.translated(MG.host(op).viewport().geometry().topLeft()).topLeft())
    diag.activity("acronym_quick_bar_more")
    return QB.place(op)


class Panel(QWidget):
    def __init__(self, bar):
        super().__init__()
        self.bar, self.tiles, self.foot, self.sig, self.body = bar, [], {}, None, None
        self.setObjectName("quickMore"); self.setStyleSheet("QWidget#quickMore{background:transparent}")
        self.col = QVBoxLayout(self); self.col.setContentsMargins(0, 0, 0, 0)

    def rebuild(self, op, f):
        if self.body is not None:
            self.body.hide(); self.body.setParent(None); self.body.deleteLater()
        self.body = QWidget(); self.tiles, self.foot = [], {}
        v = QVBoxLayout(self.body); v.setContentsMargins(0, 2, 0, 0); v.setSpacing(8)
        for r in _rows(f):
            made = [_copy(op, b) for b in r.tiles]
            CT.row(v, r.tiles[0].kind, r.head, made)
            self.tiles += made
        flow = FlowLayout(); flow.setSpacing(6)
        for key, src in _foot(f):
            self._add(flow, key, src.text(), src.toolTip(), lambda _c=False, src=src: _press(op, src))
        self._add(flow, "meaning", MEANING, MEANING_TIP, lambda _c=False: __import__("skqt.cardmin", fromlist=["x"]).peek(op))
        v.addLayout(flow)
        self.col.addWidget(self.body)

    def _add(self, flow, key, text, tip, fn):
        b = D.button(text, "ghost", fn, tip)
        flow.addWidget(b); self.foot[key] = b


def _rows(f):
    return [r for r in (getattr(f, n, None) for n in ("big_row", "here_row", "never_row", "change_row")) if r is not None and r.tiles]


def _foot(f):
    """Author Review and what the card shows only for some terms: Take off, Move to every effort, Take the mark off."""
    got = (("review", "b_later"), ("off", "b_excl_off"), ("move", "b_move"), ("unmark", "b_take_off"))
    return [(k, b) for k, b in ((k, getattr(f, n, None)) for k, n in got) if b is not None and b.isEnabled()]


def _press(op, src):
    from . import quickbar as QB
    diag.activity("acronym_quick_bar", n=1)
    return QB._click(src)


def _copy(op, src):
    b = CT.Tile(src.kind, src.icon_key, src.words, src.name, src.says, lambda: _press(op, src), src.look)
    b.setEnabled(src.isEnabled()); b.setToolTip(src.toolTip()); b.heard = src.heard; b.set_now(src.now)
    return b


def fill(q, op, f):
    """The choices of this find's card, made again only when the card or one of its buttons is another."""
    on = is_open()
    q.more.setText(LESS if on else MORE); q.more.setToolTip(LESS_TIP if on else MORE_TIP)
    if not on:
        return
    sig = (id(f), tuple((b.name, b.words, b.isEnabled(), b.now) for r in _rows(f) for b in r.tiles), tuple(b.text() for _k, b in _foot(f)))
    if q.panel.sig != sig:
        q.panel.rebuild(op, f)
        q.panel.sig = sig


def fit(q, width, most):
    """The panel at the bar's width, as tall as its choices, scrolling only when the page is shorter. Returns its height."""
    on = is_open() and q.panel.body is not None
    q.scroll.setVisible(on); q.panel.setVisible(on)
    if not on:
        return 0
    lay = q.panel.body.layout()
    high = lay.totalHeightForWidth(width)
    if high > most:
        high = lay.totalHeightForWidth(width - 14)         # room for the scroll bar
        q.panel.setFixedSize(width - 14, high)
    else:
        q.panel.setFixedSize(width, high)
    shown = max(60, min(high, most))
    q.scroll.setFixedSize(width, shown)
    return shown
