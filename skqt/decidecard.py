"""The card for a find to decide, version A (CD1, 4.168.0; claude/stationkeeper-acronyms-direction.md, "The decision card,
redrawn"). His words, 2026-12-08 15:55 MT: "I found myself frequently using keep part of a selection and found the list
beneath the main options in the selection menu to be too hard to get to. Can the menu itself be designed better with
hierarchy of options and in a way that prevents the need to scroll to see more actions?" His pick: "I like A"; on several
meanings: "The plus sign and also. I also need a little hover message that says what the button does."

Top to bottom (4.188.1): the term; one state line; the capitals
warning and Not a term in three efforts only when they apply; the meanings (round marks: decided in this effort, then not
used yet with where each is from, then a box to type a new one; + Also keeps a meaning beside the ones picked); the It is
switch on one line; Add to effort list as the one big button; Not a term... and Author review in one row (no Skip);
Change the term: Edit the find... (was Fix the reading), Plural of..., A form of... (Pick letters... and the parts sit under Add, addparts); then,
smaller, Take the mark off. 4.233.0 (NC1): no Not a term... step; its choices are two rows under Author review
(notwhy: Not a term here: This effort, This document, This page only, Part of a word...; Never a term: Ordinary word,
Exclusion list: this effort / every effort, Not text), one click each. Every meaning is on the card, past three in a box that scrolls. Pick letters, Later, Fix the
reading and every meaning (M) open in place of the card's middle with Back (Esc); the card opens tall enough for all it holds. Rules only (No AI); nothing
leaves the PC."""
import html
import re

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import (QButtonGroup, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QRadioButton, QSizePolicy,
                               QVBoxLayout, QWidget)

import acrlater as LT
import acrpages as AG
import diag
import keys as K
from . import design as D, findgrip as _GR

ALSO = "+ Also"
ALSO_TIP = "Keep this meaning too"
FIX = "Edit the find..."      # EF1 (4.221.0; his words 2026-12-17: "Maybe like an edit the find option"; was Fix the reading)
FIX_TIP = "Change what was found: type or highlight the longer term (18 SDS for SDS), or what a misread should say"
CHANGE = "Change the term"
DECIDED = "Decided in this effort"
UNUSED = "Not used yet"
NEW = "Type a new meaning"
CARD_ROW = ("later",)           # his card (2026-12-15): Remove Skip. 4.233.0 (NC1): Not a term... is two rows of choices
INLINE = 3                      # meanings shown on the card itself; the rest are one press away (M)


# ------------------------------------------------------------------ the meanings
def meanings(s, t):
    """[{definition, src, decided, customer}]: the term's meanings in the effort's list first, then every other one known
    (the customer's lists and documents, this PC's database), best first."""
    import acrfix as F
    import acrmeanings as MN
    row = (s.effort.rows.get(t) or {}) if getattr(s, "effort", None) is not None else {}
    mine = (row.get("Definition") or "").strip()
    out, seen = [], set()
    for m in F.meanings(mine):
        if m and not m.startswith("[") and m.casefold() not in seen:
            seen.add(m.casefold())
            out.append({"definition": m, "src": "In your list", "decided": True, "customer": False})
    try:
        others = MN.others(s, t, mine)
    except Exception:  # noqa: BLE001  a meaning the database cannot give is no reason to lose the card
        diag.swallowed()
        others = []
    seen |= {" ".join(m.split()).casefold() for m in __import__("acronlyas").left_out_meanings(s, t)}   # 4.280.0 (OM1)
    for x in others:
        m = " ".join(str(x.get("definition", "")).split())
        if m and m.casefold() not in seen:
            seen.add(m.casefold())
            out.append({"definition": m, "decided": False, "customer": bool(x.get("customer")), "source": x.get("source", ""),
                        "src": MN.said(x)[:1].upper() + MN.said(x)[1:] if x.get("text") else MN.said(x)})   # 4.168.3 (TX1): its place
    return out


def picked_text(f):
    """The meaning the card adds: the ones picked, in order, then the one typed; several are joined by "; " (4.167.5)."""
    got = list(getattr(f, "picked", []))
    typed = " ".join(f.typed.text().split()) if getattr(f, "typed", None) is not None else ""
    if typed and typed.casefold() not in {m.casefold() for m in got}:
        got.append(typed)
    return "; ".join(got)


def chosen_text(f, decided=True):
    """4.277.0 (his card 2026-12-21 16:20 MT: "Yes, and nothing pre-picked"): the meaning the card's Exclusion list
    buttons save: what was clicked, + Also'd or typed on this card, as picked_text gives it. The first known meaning the
    card opens with is a guess, not a choice, and is not saved; a meaning already decided in the effort is, unless
    decided is False (a longer term from Edit the find is not the term that meaning was decided for)."""
    if getattr(f, "chose", False):
        return picked_text(f)
    return "; ".join(getattr(f, "decided_means", []) or []) if decided else ""


def _chose(f):
    f.chose = True


def count(f):
    return len([m for m in picked_text(f).split("; ") if m])


def pick(f, k):
    """k (1 to 5): that meaning alone, as a click on it; 0: none (a meaning typed instead)."""
    xs = getattr(f, "all_means", [])
    if k and 0 < k <= len(xs):
        return choose(f, xs[k - 1]["definition"])
    f.picked = []
    _chose(f)
    refresh(f)
    return 0


def choose(f, m):
    """A click on a meaning: it alone, and the box for a new one empties."""
    f.picked = [m]
    if getattr(f, "typed", None) is not None:
        f.typed.clear()
    _chose(f)
    refresh(f)
    return m


def also(f, m):
    """+ Also: this meaning beside the ones picked."""
    if m not in f.picked:
        f.picked.append(m)
    _chose(f)
    refresh(f)
    diag.activity("acronym_meaning_also")
    return list(f.picked)


def refresh(f):
    for r in list(getattr(f, "mean_rows", [])):
        try:
            r.show_on(r.meaning in f.picked)
        except RuntimeError:                               # a panel closed under it
            f.mean_rows.remove(r)
    if getattr(f, "none_row", None) is not None:           # 4.168.2 (NM1)
        f.none_row.show_on(not picked_text(f))
    relabel(f)


def none(f):
    """4.168.2 (NM1; his answer T15, 2026-12-09: "A No meaning yet choice in the list"): no meaning picked, none typed."""
    f.picked = []
    if getattr(f, "typed", None) is not None:
        f.typed.clear()
    _chose(f)
    refresh(f)
    return 0


def edit(op, f, row, new=None):
    """4.168.3 (EM1, ME1): Edit beside a meaning. One in the effort's list is corrected there (a misspelling); one from my
    database is corrected in the database (acrmeanedit). The card is drawn again. Returns True when something changed."""
    from . import acrmeanedit as ME
    s, t, old = op.session, f.terms[0], row.meaning
    if not row.x.get("decided"):
        if new is None:          # 4.219.0: asked here, over the page; the helper below is no window to put a box on
            from . import symbols as SYM
            new, yes = SYM.ask_text(op, "Correct a meaning", f"{t} in my database (this PC). Correct the meaning:", old)
            if not yes:
                return False
        got = ME.correct(_ListSide(op), t, old, new)
        ok = got in ("changed", "merged")
    else:
        if new is None:
            from . import symbols as SYM
            new, yes = SYM.ask_text(op, "Correct a meaning", f"{t} in this effort's list. Correct the meaning:", old)
            if not yes:
                return False
        new = " ".join(str(new).split())
        import acrfix as F
        parts = [new if m == old else m for m in F.meanings((s.effort.rows.get(t) or {}).get("Definition") or "")]
        ok = bool(new) and new != old and bool(s.list_definition(t, "; ".join(dict.fromkeys(p for p in parts if p))))
    if ok:
        diag.activity("acronym_card_meaning_edited", n=1)
        op.select(list(op.sel)) if hasattr(op, "sel") else None
    return ok


class _ListSide:
    """What acrmeanedit.correct asks of the page it is called from, given by the card's page."""

    def __init__(self, op):
        self.session, self.host, self._op = op.session, op.page.host, op

    def selected(self):
        return []

    def fill(self):
        self._op.page.fill()

    def select(self, _terms):
        return None

    def show_where(self):
        return None

    def __getattr__(self, name):                           # the dialog's parent
        return getattr(self._op, name)


def relabel(f):
    """The four follow the Candidate box (acrdecide); Add says how many meanings go in when there are several."""
    from . import acrdecide as DC
    fixed = DC.relabel(f)
    b = getattr(f, "b_only", None)                               # 4.280.0 (OM1): the meaning chosen, in its words
    if b is not None:
        try:
            said = DC.only_label(f)
            b.setText(said or "Exclusion list: only as a meaning")
            b.setVisible(bool(said))                             # shown once a meaning is chosen: the card keeps its height
            b.setEnabled(bool(said) and not fixed)
            b.setToolTip(DC.ONLY_NONE if not said else DC.FIX_FIRST if fixed else
                         __import__("skqt.notwhy", fromlist=["x"]).SAYS["excl_only"][1])
        except RuntimeError:                                     # a card closed under it
            pass
    n = count(f) if len(getattr(f, "terms", [])) == 1 else 0
    text = f"Add with {n} meanings" if n > 1 and not fixed else DC.label("add", fixed)
    if not fixed and len(getattr(f, "terms", [])) == 1 and getattr(f, "none_row", None) is not None and f.all_means and not picked_text(f):   # a meaning is known and none is taken
        text = "Add with no meaning yet"            # 4.168.2 (NM1)
    k = __import__("skqt.addparts", fromlist=["x"]).count(f)
    if not fixed and (k != 1 or (getattr(f, "whole_box", None) is not None and not f.whole_box.isChecked())):
        text = f"Add {k} to effort list" if k else "Tick what to add"      # 4.188.1: the parts ticked under Add win
    for b in (getattr(f, "main", None), getattr(f, "all_add", None)):
        if b is not None:
            try:
                b.setText(text if b is f.main else (f"Add with {n} meanings" if n > 1 else "Add with 1 meaning"
                                                    if n == 1 else "Add with no meaning yet"))
            except RuntimeError:
                pass
    return fixed


class Row(QFrame):
    """One meaning: a round mark, the meaning and where it is from, its key, and + Also while it is not picked."""

    def __init__(self, f, x, k):
        super().__init__()
        self.f, self.meaning, self.x, self.edit = f, x["definition"], x, None
        t = D.tokens()
        self.setObjectName("meanRow"); self.setCursor(Qt.PointingHandCursor)
        h = QHBoxLayout(self); h.setContentsMargins(6, 4, 6, 4); h.setSpacing(6)
        self.mark = QRadioButton(); self.mark.setAutoExclusive(False); self.mark.setFocusPolicy(Qt.NoFocus)
        self.mark.clicked.connect(lambda _c=False: choose(f, self.meaning))
        h.addWidget(self.mark, 0, Qt.AlignTop)
        tone = t["cust"] if x.get("customer") else t["muted"]
        self.text = QLabel(f"{html.escape(self.meaning, False)}<br><span style='color:{tone};font-size:8pt'>"
                           f"{html.escape(x['src'], False)}</span>")
        self.text.setTextFormat(Qt.RichText); self.text.setWordWrap(True)
        self.text.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        h.addWidget(self.text, 1)
        self.also = QPushButton(ALSO); self.also.setToolTip(ALSO_TIP); self.also.setCursor(Qt.PointingHandCursor)
        self.also.setStyleSheet(f"QPushButton{{border:1px solid {t['border_strong']};border-radius:9px;padding:1px 7px;"
                                f"color:{t['accent']};background:{t['surface']};font-size:8pt}}")
        self.also.clicked.connect(lambda: also(f, self.meaning))
        h.addWidget(self.also, 0, Qt.AlignTop)
        if getattr(f, "op", None) is not None and (x.get("decided") or (x.get("source") == "This PC" and not x.get("customer"))):
            self.edit = QPushButton("Edit"); self.edit.setCursor(Qt.PointingHandCursor); self.edit.setFlat(True)   # 4.168.3 (EM1, ME1)
            self.edit.setStyleSheet(f"QPushButton{{border:0;color:{t['accent']};font-size:8pt;padding:1px 4px}}")
            self.edit.setToolTip("Correct this meaning in this effort's list (a misspelling)" if x.get("decided")
                                 else "Correct this meaning in my database (capitals, a misspelling)")
            self.edit.clicked.connect(lambda: edit(f.op, f, self))
            h.addWidget(self.edit, 0, Qt.AlignTop)
        self.setToolTip(f"{self.meaning} ({x['src']}). A click uses this meaning alone")
        f.mean_rows.append(self)
        self.show_on(self.meaning in f.picked)

    def show_on(self, on):
        t = D.tokens()
        self.mark.setChecked(bool(on))
        self.also.setVisible(not on)
        self.setStyleSheet(f"QFrame#meanRow{{background:{t['accent_soft'] if on else t['surface']};border:0}}")

    def mousePressEvent(self, e):
        choose(self.f, self.meaning)


class NoneRow(QFrame):
    """4.168.2 (NM1): No meaning yet, key 0: the term is added with no definition."""

    def __init__(self, f):
        super().__init__()
        self.f = f
        self.setObjectName("meanRow"); self.setCursor(Qt.PointingHandCursor)
        h = QHBoxLayout(self); h.setContentsMargins(6, 4, 6, 4); h.setSpacing(6)
        self.mark = QRadioButton(); self.mark.setAutoExclusive(False); self.mark.setFocusPolicy(Qt.NoFocus)
        self.mark.clicked.connect(lambda _c=False: none(f))
        h.addWidget(self.mark)
        self.text = QLabel("No meaning yet"); h.addWidget(self.text, 1)
        self.setToolTip("Adds the term with no definition for now (the list shows it under No definition yet)")

    def show_on(self, on):
        t = D.tokens()
        self.mark.setChecked(bool(on))
        self.setStyleSheet(f"QFrame#meanRow{{background:{t['accent_soft'] if on else t['surface']};border:0}}")

    def mousePressEvent(self, e):
        none(self.f)


def _group(col, words):
    g = D.label(words, "muted", wrap=False)
    g.setStyleSheet(f"font-size:8pt;padding:2px 6px;background:{D.tokens()['surface2']}")
    col.addWidget(g)
    return g


def _list(f, col, xs, start=1, limit=None):
    """The meanings under their two headings; returns the rows made."""
    shown = xs if limit is None else xs[:limit]
    made, last = [], None
    for k, x in enumerate(shown, start):
        grp = DECIDED if x["decided"] else UNUSED
        if grp != last:
            _group(col, grp); last = grp
        r = Row(f, x, k); col.addWidget(r); made.append(r)
    return made


def _scrolled(f, col):
    """4.188.1 (his note, 2026-12-15: "I dont want the one more in your database. I just want the list of potential
    definitions to be listed here. Even if it requires a scroll bar for just thisd part of the card"): every meaning in
    rows; past INLINE, in a box of their own that scrolls, its scroll bar always showing and the next row cut in half."""
    from PySide6.QtWidgets import QScrollArea
    f._scroll = None
    if len(f.all_means) <= INLINE:
        return _list(f, col, f.all_means)
    inner = QWidget(); ic = QVBoxLayout(inner); ic.setContentsMargins(0, 0, 0, 0); ic.setSpacing(0)
    rows = _list(f, ic, f.all_means)
    sa = QScrollArea(); sa.setWidget(inner); sa.setWidgetResizable(True); sa.setFrameShape(QFrame.NoFrame)
    sa.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn); sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    sa.setToolTip(f"{len(f.all_means)} meanings: scroll for the rest")
    sa.setFixedHeight(220)
    col.addWidget(sa)
    f._scroll = sa
    sa._fit = _Fit(sa, rows)
    return rows


class _Fit(QObject):
    """The box shows INLINE rows and half of the next, as the rows are laid out at the card's width."""
    def __init__(self, sa, rows):
        super().__init__(sa)
        self.sa, self.rows = sa, rows
        sa.widget().installEventFilter(self)

    def eventFilter(self, obj, e):
        if e.type() == QEvent.Resize:
            r = self.rows[INLINE]
            h = r.y() + r.height() // 2
            if h > 40 and abs(self.sa.height() - h) > 2:
                self.sa.setFixedHeight(h)
        return False


def _box():
    w = QFrame(); w.setObjectName("meanBox")
    w.setStyleSheet(f"QFrame#meanBox{{border:1px solid {D.tokens()['border']};border-radius:6px}}")
    col = QVBoxLayout(w); col.setContentsMargins(0, 0, 0, 0); col.setSpacing(0)
    return w, col


def _typed_row(f, col):
    from . import symbols as SYM
    r = QHBoxLayout(); r.setContentsMargins(6, 4, 6, 4); r.setSpacing(4)
    f.typed = QLineEdit(); f.typed.setPlaceholderText(NEW if f.all_means else "No meaning found: type one")
    f.typed.setToolTip("Right-click for subscript, superscript and symbols. With a meaning picked, + Also keeps both")
    f.typed.textEdited.connect(lambda txt: (setattr(f, "picked", []) if txt.strip() else None, _chose(f), refresh(f)))
    r.addWidget(f.typed, 1); r.addWidget(SYM.button(f.typed))
    col.addLayout(r)


# ------------------------------------------------------------------ the card
def build(op, host, items):
    from . import acrdecide as DC
    from . import acrselbar as SB
    s = op.session
    terms = list(dict.fromkeys(x["term"] for x in items))
    f, v = SB._frame(op); f.kind = "decide"
    f.terms, f.items = terms, items
    f.sugs, f.picked, f.all_means, f.mean_rows, f.cand = [], [], [], [], None
    f.chose, f.decided_means = False, []                 # 4.277.0: nothing chosen yet; the effort's decided meanings
    f.panels, f.op, f.none_row = [], op, None
    mk = LT.marks(s)
    one = len(terms) == 1
    _head(op, f, v, terms, mk)
    f.middle = QWidget(); m = QVBoxLayout(f.middle); m.setContentsMargins(0, 0, 0, 0); m.setSpacing(6)
    v.addWidget(f.middle)
    if one:
        f.all_means = meanings(s, terms[0])
        f.sugs = f.all_means[:INLINE]
        dec = [x["definition"] for x in f.all_means if x["decided"]]
        f.picked = dec or ([f.all_means[0]["definition"]] if f.all_means else [])
        f.decided_means = list(dec)
        box, col = _box()
        f.inline_rows, f.mean_scroll, f.b_all = _scrolled(f, col), None, None    # 4.188.1: every meaning, here
        f.mean_scroll = getattr(f, "_scroll", None)
        f.sug_btns = [r.text for r in f.inline_rows]      # the meanings' words, where each is from, in its color
        f.none_row = NoneRow(f); col.addWidget(f.none_row)
        _typed_row(f, col)
        m.addWidget(box)
    else:
        import acrplace as AP
        f.whole = QLineEdit(AP.combined(items)); f.whole.setPlaceholderText("The one term these spell")
        m.addWidget(D.label("Combine into", "muted", wrap=False)); m.addWidget(f.whole)
        from . import symbols as SYM      # 4.277.0 (his words 2026-12-21 16:31 MT): the symbol tools here too
        row, f.whole_tools = SYM.tools(f.whole); m.addLayout(row)
        f.typed = QLineEdit(); f.typed.setPlaceholderText("Its definition (type it, or leave it empty for now)")
        r = QHBoxLayout(); r.addWidget(f.typed, 1); r.addWidget(SYM.button(f.typed)); m.addLayout(r)
        f.says = D.label("", "muted"); m.addWidget(f.says)
        f.whole.textChanged.connect(lambda _t: SB._say_combine(f))
    types = {AG.type_of(s.results.get(t) or {}) for t in terms}
    _switch(f, m, types.pop() if len(types) == 1 else None)
    f.four = {}
    from . import notwhy as NW
    from . import addparts as AP
    f.review_on = DC.tagged(s, getattr(op.page.host, "ws", None), terms)
    fns = {"add": (lambda: SB.combine(op, f)) if not one else (lambda: AP.add(op, f)),     # 4.188.1: and the parts ticked
           "later": lambda: DC.untag(op, f) if f.review_on else DC.press(op, f, "later", "author")}   # SF18; 4.212.0 (C22): a toggle
    f.four["add"] = D.button(DC.label("add"), "primary", fns["add"]); m.addWidget(f.four["add"])
    f.b_keep, f.parts, f.whole_box = None, {}, None
    if one:
        AP.build(op, f, m, terms[0])                      # 4.188.1: the parts under Add (his card: "Tick boxes under Add")
    from .adaptive import FlowLayout
    row = FlowLayout(); row.setSpacing(6)                  # 4.187.12: each at its own width; narrow, they wrap, never cut off
    for k in CARD_ROW:
        b = D.button(DC.UNTAG if k == "later" and f.review_on else DC.label(k), None, fns[k]); row.addWidget(b); f.four[k] = b
    m.addLayout(row)
    f.main, f.b_not, f.b_later, f.b_skip = f.four["add"], None, f.four["later"], None
    f.b_later.setToolTip("Takes the Author Review tag off" if f.review_on else DC.REVIEW_TIP if one else "")
    if K.tip("acr:review"):                               # 4.281.0: a hover names a key only once one is set
        f.b_later.setToolTip((f.b_later.toolTip() + K.tip("acr:review")).strip())
    if K.tip("acr:add"):
        f.main.setToolTip((f.main.toolTip() + K.tip("acr:add")).strip())
    NW.build(op, f, m, picture_finds(items), NW.read_finds(items))              # 4.233.0 (NC1): every Not a term choice on the card, one click
    if not one:
        f.b_each = D.button("Add each as its own term", "ghost", lambda: DC.press(op, f, "add")); m.addWidget(f.b_each)
        SB._say_combine(f)
    _change(op, f, m, terms, items, mk)
    SB._later_row(op, f, v)
    if one:
        _fix_panel(op, f, v, terms[0])
    refresh(f)
    f.keys["enter"] = f.main.click
    f.keys["X"] = lambda: DC.press(op, f, "not")         # the key still marks it Not a term in this effort
    f.keys["R"] = f.b_later.click
    if one:
        for k in range(1, 6):
            f.keys[str(k)] = (lambda k=k: pick(f, k))
        f.keys["0"] = lambda: none(f)
        f.keys["T"] = lambda: (f.typed.setFocus(), f.typed.selectAll())
        f.keys["M"] = lambda: open_all(op, f)
        f.keys["F"] = lambda: open_fix(op, f)
    f.fold = lambda: fold(f)
    v.addStretch(1)                                        # 4.187.12: stretched tall, the room goes below the controls
    return f


def _head(op, f, v, terms, mk):
    from . import acrselbar as SB
    s = op.session
    if len(terms) > 1:
        v.addWidget(D.label(f"<b>{len(terms)} selected: {html.escape(', '.join(terms[:5]))}"
                            + ("...</b>" if len(terms) > 5 else "</b>")))
        return
    t = terms[0]
    h = QHBoxLayout(); h.setSpacing(6)
    title = D.label(f"<b>{html.escape(t)}</b>", None, wrap=True); title.setStyleSheet("font-size:12pt")    # 4.187.12: quieter
    h.addWidget(title, 1)
    v.addLayout(h)
    sl = D.label(state_line(op, t, mk), "muted"); sl.setTextFormat(Qt.PlainText)     # 4.180.0: a section's name in quotes reads as written
    v.addWidget(sl)
    from . import acrkeepbar as KB                         # 4.96.0: a term kept from longer finds says how it is written here
    fa = KB.found_as_line(s, t, op.key)
    if fa:
        v.addWidget(D.label(html.escape(fa), "muted"))
    if __import__("draftvols").plain_word(t):             # SF9 (4.167.4)
        f.caps_word = D.label(SB.CAPS_WORD, None)
        f.caps_word.setStyleSheet(f"color:{D.tokens()['warn']}"); v.addWidget(f.caps_word)
    f.several = None
    if several_known(s, t):                                # 4.233.0 (MM1; his card 2026-12-18 19:55 MT: "Decide once, warn on doubt")
        f.several = D.label(SEVERAL, None)
        f.several.setStyleSheet(f"color:{D.tokens()['warn']}"); f.several.setToolTip(SEVERAL_TIP); v.addWidget(f.several)
    from . import acrextras as AX                          # LR4 (4.167.0): Not a term in three efforts, asked once
    f.ask = AX.not_term_row(op.page, t, done=lambda text, yes: op.decided("", line=text, move=yes))
    if f.ask is not None:
        v.addLayout(f.ask)


SEVERAL = "Several meanings known: check how it is used here"
SEVERAL_TIP = ("This PC's database knows more than one meaning for it. What you pick holds for the whole effort; "
               "+ Also keeps a second meaning when the effort uses both.")


def several_known(s, t):
    """4.233.0 (MM1): the database knows two or more meanings for a term still to decide (a decided one says nothing)."""
    d = (s.results or {}).get(t) or {}
    if AG.state_of(d) != "decide":
        return False
    seen = {" ".join(str(x).split()).casefold() for x in d.get("definitions") or [] if str(x).strip()}
    return len(seen) >= 2


def state_line(op, t, mk):
    """One line: "To decide. Picture, page 4." (where the find is: a picture or the text, and the page or paragraph)."""
    from . import acrselbar as SB
    m = mk.get(t)
    st = (f"For later: {LT.label(m.get('reason'))[0].lower()}" + (f" ({m['note']})" if m.get("note") else "")
          if m else SB._state_words(op.session.results.get(t) or {}))
    st = st[:1].upper() + st[1:]
    where = "Picture" if getattr(op, "state", "") == "picture" else "Text"
    got = re.search(r"\(([^()]*)\)\s*$", str(getattr(op, "key", "") or ""))
    return f"{st}. {where}" + (f", {got.group(1)}." if got else ".")


SHORT = {"Acronym": "Acro.", "Abbreviation": "Abb."}


def _switch(f, col, now):
    """It is: Acronym, Abbreviation, Unit, Symbol on one line (keys A, B, U, S)."""
    t = D.tokens()
    style = (f"QPushButton{{border:1px solid {t['border_strong']};border-radius:0;padding:4px 2px;background:{t['surface']};"
             f"color:{t['text']};font-size:8pt}}QPushButton:checked{{background:{t['accent_soft']};color:{t['accent']};"
             f"font-weight:600}}")
    r = QHBoxLayout(); r.setSpacing(0)
    g = QButtonGroup(f); g.setExclusive(True)
    f.type_btns = {}
    for name, k in AG.TYPES:
        b = QPushButton(SHORT.get(name, name)); b.setCheckable(True); b.setStyleSheet(style); b.setChecked(name == now)
        # 4.188.1: Acro., Abb. (his notes, 2026-12-15)
        b.setToolTip(f"It is {'an' if name[0] in 'AEIOU' else 'a'} {name.lower()}"
                     + K.tip("acr:" + {"A": "acro", "B": "abb", "U": "unit", "S": "symbol"}.get(k, "")))   # 4.281.0
        b.setMinimumWidth(b.fontMetrics().horizontalAdvance(b.text()) + 10)   # 4.187.12: its word never cut off
        b.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        g.addButton(b); r.addWidget(b, len(b.text())); f.type_btns[name] = b
        f.keys[k] = b.click
    col.addLayout(r)


def _rule(col, words, right=None):
    r = QHBoxLayout(); r.setSpacing(6)
    r.addWidget(D.label(f"<b>{words}</b>", "muted", wrap=False))
    line = QFrame(); line.setFrameShape(QFrame.HLine); line.setStyleSheet(f"color:{D.tokens()['border']}")
    r.addWidget(line, 1)
    if right is not None:
        r.addWidget(right)
    col.addLayout(r)


def _change(op, f, m, terms, items, mk):
    """Change the term: Fix the reading, Plural of, A form of (4.188.1: Keep part is Pick letters... under Add; Part of a
    longer term gone; Not text under Not a term...)."""
    from .adaptive import FlowLayout
    from . import acrselbar as SB, wrongform as WF
    s = op.session
    f.b_more = None                    # SF18 (4.168.1; his words 2026-12-09: "I don't want a More menu. All.potential actions
    f.choices, f.b_everywhere = [], None   # should be listed and available"); 4.233.0: b_nottext is notwhy's
    if len(terms) != 1:
        _rare(op, f, m, terms, mk)
        return
    _rule(m, CHANGE)
    t = terms[0]
    flow = FlowLayout(); flow.setSpacing(6)
    f.b_fix = D.button(FIX, None, lambda: open_fix(op, f), FIX_TIP + K.tip("acr:fix"))
    flow.addWidget(f.b_fix); f.choices.append(f.b_fix)    # his note (2026-12-15): down with the other buttons
    g = s.singular_guess(t)                                # SF15 (4.167.4)
    for text, fn in ((SB.plural_label(t, g), lambda: (op.page.plural(t, g or None), op.decided())),
                     ("A form of...", lambda: (op.page.form(t), op.decided())),     # 4.188.1: no Part of a longer
                     (WF.WRONG, lambda: WF.on_card(op, t))):                         # 4.248.0 (WT2): POP for PoP
        b = D.button(text, None, fn); flow.addWidget(b); f.choices.append(b)    # term (his card: Fix the reading does it)
    for text, fn in WF.quick(op, t):                       # 4.249.0 (WT3): Misspelling of CDRL? one press
        b = D.button(text, None, fn); flow.addWidget(b); f.choices.append(b); f.b_quick = b
    m.addLayout(flow)                                      # 4.188.1: Not text is under Not a term... (picture finds only)
    _rare(op, f, m, terms, mk)


def picture_finds(items):
    """4.187.9 (his words, 2026-12-14 12:56 MT: "I also don't have a way to assign something found as not text if it is
    flagged as being found in multiple places"): the picture finds of one term, however many are picked; none when the
    picked finds are of several terms or all typed."""
    if len({x["term"] for x in items}) != 1:
        return []
    return [x for x in items if x.get("conf") is not None]


def _rare(op, f, m, terms, mk):
    """Take the mark off: on the card itself, smaller (SF18: no More menu)."""
    from .adaptive import FlowLayout
    from . import acrdecide as DC
    flow = FlowLayout(); flow.setSpacing(6)
    small = f"font-size:{D.TYPE['small']}pt"
    f.b_take_off = None                                    # 4.188.1: Leave out always and this page only are under Not a term...
    btns = []
    if any(t in mk for t in terms):
        f.b_take_off = D.button(DC.TAKE_OFF, "ghost", lambda: DC.take_off(op, [t for t in f.terms if t in LT.marks(op.session)]))
        btns.append(f.b_take_off)
    extra = __import__("skqt.exclask", fromlist=["x"]).rare(op, f, terms)      # 4.192.0 (EL3): its line, then buttons
    for b in btns + extra:
        if isinstance(b, QPushButton):
            b.setStyleSheet(small)
        flow.addWidget(b)
    m.addLayout(flow)


# ------------------------------------------------------------------ in place of the middle
def _panel(f, v):
    w = QWidget(); col = QVBoxLayout(w); col.setContentsMargins(0, 0, 0, 0); col.setSpacing(6)
    w.setVisible(False); f.panels.append(w)
    __import__("skqt.acrmargin", fromlist=["x"]).add_above_room(v, w)     # 4.187.12
    return w, col


def show(op, f, w, keys):
    """w in place of the card's middle; the card's keys are w's until Back (Esc)."""
    from . import acrmargin as MG
    f.middle.setVisible(False)
    for p in f.panels:
        if p is not w:
            p.setVisible(False)
    w.setVisible(True)
    if not hasattr(f, "panel_saved") or f.panel_saved is None:
        f.panel_saved = dict(f.keys)
    f.keys = dict(keys, Escape=lambda: back(op, f))
    f.open_panel = w
    MG.place(op)
    return w


def back(op, f, place=True):
    """Back (Esc): the middle again, the card's own keys; the meanings picked stay picked."""
    w = getattr(f, "open_panel", None)
    if w is None:
        return False
    w.setVisible(False); f.open_panel = None
    f.middle.setVisible(True)
    f.keys = f.panel_saved or f.keys; f.panel_saved = None
    refresh(f)
    if place:
        from . import acrmargin as MG
        MG.place(op)
    return True


def _back_btn(op, f, col, words="Back"):
    b = D.button(words, "ghost", lambda: back(op, f), "Back to the card; nothing is changed")
    col.addWidget(b, 0, Qt.AlignLeft)
    return b


def _fix_panel(op, f, v, t):
    from . import acrdecide as DC
    w, col = _panel(f, v)
    f.fix_w = w
    col.addWidget(D.label("<b>The find should be</b>", "muted"))
    f.cand = QLineEdit(t); f.cand.setToolTip("The term as it will go in the list")
    f.cand.textChanged.connect(lambda _t: relabel(f))
    col.addWidget(f.cand)
    row, f.cand_tools = __import__("skqt.symbols", fromlist=["x"]).tools(f.cand)     # 4.187.9: symbols, sub- and superscript
    col.addLayout(row)
    f.fix_hint = D.label(DC.FIX_HINT, "muted"); col.addWidget(f.fix_hint)   # EF1: says when it is a longer term
    f.fix_add = D.button("Fix and add to effort list", "primary", lambda: DC.press(op, f, "add"))
    col.addWidget(f.fix_add)
    r = QHBoxLayout(); r.setSpacing(6)
    f.fix_btns = {}
    for k, words in (("not", "Not a term"), ("skip", "Fix only"), ("later", "Author review")):
        b = D.button(words, None, lambda _c=False, k=k: DC.press(op, f, k, "author" if k == "later" else None))
        b.setToolTip(DC.label(k, True).split("  ")[0]); b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        r.addWidget(b); f.fix_btns[k] = b
    col.addLayout(r)
    r = QHBoxLayout(); r.setSpacing(6)            # WX-A (4.277.0; his card 2026-12-21 16:09 MT): a longer term typed or
    f.fix_excl = {}                               # highlighted goes whole to the exclusion list he picks (relabel shows them)
    for k in ("ordinary", "effort", "every"):     # his words 16:28 MT: a fixed read too, and Ordinary word
        b = D.button(DC.EXCL_FIXED[k], None, lambda _c=False, k=k: DC.excl_fixed(op, f, k))
        b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed); b.setVisible(False)
        r.addWidget(b); f.fix_excl[k] = b
    col.addLayout(r)
    b = D.button("Back", "ghost", lambda: (_GR.drop(op, f), f.cand.setText(t), back(op, f)), "Back to the card; the term stays as read")
    col.addWidget(b, 0, Qt.AlignLeft)


def take_selection(op, words):
    """EF1 (4.221.0): words highlighted on the page while Edit the find is open go in its box (True when they did)."""
    f = getattr(op, "bar", None)
    w = getattr(f, "fix_w", None)
    try:
        if w is None or not w.isVisible() or not " ".join(str(words or "").split()):
            return False
        f.cand.setText(" ".join(str(words).replace("\u2029", " ").split()))
    except RuntimeError:                                   # the card was closed meanwhile
        return False
    return True


def open_fix(op, f):
    if getattr(f, "fix_w", None) is None:
        return None
    show(op, f, f.fix_w, {"enter": f.fix_add.click, "X": f.fix_btns["not"].click, "N": f.fix_btns["skip"].click,
                          "R": f.fix_btns["later"].click})
    f.keys["Escape"] = lambda: (_GR.drop(op, f), f.cand.setText(f.terms[0]), back(op, f))   # RB-A: and the box as read
    f.cand.setFocus(); f.cand.selectAll()
    diag.activity("acronym_card_fix_opened")
    return f.fix_w


def open_all(op, f):
    """Every meaning (M), in place of the middle: decided first, then the unused ones with where each is from, a Find box,
    Type a new meaning, Add, and Back with the picks kept."""
    old = getattr(f, "all_w", None)
    if old is not None:
        f.panels.remove(old); old.setParent(None); old.deleteLater()
    v = f.inner.layout()
    w, col = _panel(f, v)
    f.all_w = w
    find = QLineEdit(); find.setPlaceholderText("Find a meaning"); col.addWidget(find)
    box, inner = _box()
    rows = _list(f, inner, f.all_means)
    typed = QLineEdit(f.typed.text()); typed.setPlaceholderText(NEW)
    typed.textEdited.connect(lambda txt: (f.typed.setText(txt), setattr(f, "picked", []) if txt.strip() else None, _chose(f),
                                          refresh(f)))
    tr = QHBoxLayout(); tr.setContentsMargins(6, 4, 6, 4); tr.addWidget(typed, 1); inner.addLayout(tr)
    col.addWidget(box)

    def filt(q):
        q = q.strip().casefold()
        for r in rows:
            r.setVisible(not q or q in r.meaning.casefold())
    find.textChanged.connect(filt)
    from . import acrdecide as DC
    f.all_add = D.button("", "primary", lambda: __import__("skqt.addparts", fromlist=["x"]).add(op, f))   # the parts too
    col.addWidget(f.all_add)
    _back_btn(op, f, col, "Back to the card")
    keys = {"enter": f.all_add.click}
    for k in range(1, 10):
        keys[str(k)] = (lambda k=k: pick(f, k))
    show(op, f, w, keys)
    refresh(f)
    diag.activity("acronym_card_all_meanings", n=len(f.all_means))
    return w


def fold(f):
    """A short view: the meaning rows not picked fold away first (M still lists them); the buttons never do. 4.188.1: in
    the box that scrolls, nothing folds."""
    hid = 0
    if getattr(f, "mean_scroll", None) is not None:
        return 0
    for r in reversed(getattr(f, "inline_rows", [])[1:]):
        if r.meaning not in f.picked and not r.isHidden():
            r.setVisible(False); hid += 1
            break
    return hid
