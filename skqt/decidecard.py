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

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QButtonGroup, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QRadioButton, QSizePolicy,
                               QVBoxLayout, QWidget)

import acrlater as LT
import acrpages as AG
import diag
import keys as K
from . import acrpdfview as PD, design as D, findgrip as _GR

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
def meanings(s, t, key=None):
    """[{definition, src, decided, customer}]: the term's meanings in the effort's list first, then every other one known
    (the customer's lists and documents, the Acronym Database), best first; key: the place, whose document's own come first."""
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
        others = __import__("acrdoubt").here_first(s, t, key, MN.others(s, t, mine))      # 4.350.0 (D48)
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
            new, yes = SYM.ask_text(op, "Correct a meaning", f"{t} in the Acronym Database. Correct the meaning:", old)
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
        from . import cardtiles as CT
        try:
            said = DC.only_label(f)
            b.setText(said or "Exclusion list: only as a meaning")
            if getattr(b, "na", None):                           # CS-A: greyed in place, never hidden
                pass
            elif not said or fixed:
                CT.grey(b, (DC.ONLY_NONE if not said else DC.FIX_FIRST)[0].lower()
                        + (DC.ONLY_NONE if not said else DC.FIX_FIRST)[1:])
            else:
                CT.ungrey(b, __import__("skqt.notwhy", fromlist=["x"]).SAYS["excl_only"][1])
        except RuntimeError:                                     # a card closed under it
            pass
    if getattr(f, "held", None):
        __import__("skqt.heldcard", fromlist=["x"]).words(f)     # 4.348.0: Assign to it, or Add as Another Meaning
        return fixed
    n = count(f) if len(getattr(f, "terms", [])) == 1 else 0
    text = f"Add with {n} meanings" if n > 1 and not fixed else DC.label("add", fixed)
    if not fixed and len(getattr(f, "terms", [])) == 1 and getattr(f, "none_row", None) is not None and f.all_means and not picked_text(f):   # a meaning is known and none is taken
        text = "Add with no meaning yet"            # 4.168.2 (NM1)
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
                                 else "Correct this meaning in the Acronym Database (capitals, a misspelling)")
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
    from . import cardrows as CR
    inner = QWidget(); ic = QVBoxLayout(inner); ic.setContentsMargins(0, 0, 0, 0); ic.setSpacing(0)
    rows = _list(f, ic, f.all_means)
    f.none_row = NoneRow(f); ic.addWidget(f.none_row)
    ic.addStretch(1)
    sa = QScrollArea(); sa.setWidget(inner); sa.setWidgetResizable(True); sa.setFrameShape(QFrame.NoFrame)
    sa.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn); sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    if len(f.all_means) > INLINE:
        sa.setToolTip(f"{len(f.all_means)} meanings: scroll for the rest")
    sa.setFixedHeight(CR.MEANS_H)                          # CS-A (design item 1): one height on every card, it scrolls
    col.addWidget(sa)
    f._scroll = sa
    return rows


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
    from . import heldcard as HC
    HC.prepare(op, f, terms)                               # 4.348.0 (HP-A): a place of a listed term with a doubt
    _head(op, f, v, terms, mk)
    from . import parttabs as PT
    PT.row(op, f, v)                                       # 4.297.0 (FP-A): a tab for each part of the find
    f.middle = QWidget(); m = QVBoxLayout(f.middle); m.setContentsMargins(0, 0, 0, 0); m.setSpacing(10)
    v.addWidget(f.middle)
    if one:
        f.all_means = meanings(s, terms[0], op.key)
        f.sugs = f.all_means[:INLINE]
        dec = [x["definition"] for x in f.all_means if x["decided"]]
        f.picked = dec or ([f.all_means[0]["definition"]] if f.all_means else [])
        f.decided_means = list(dec)
    if one and f.held:
        HC.meanings(op, f, m)                              # 4.348.0: the meanings it may have, to pick one
    elif one:
        box, col = _box()
        f.inline_rows, f.mean_scroll, f.b_all = _scrolled(f, col), None, None    # 4.188.1: every meaning, here
        f.mean_scroll = getattr(f, "_scroll", None)
        f.sug_btns = [r.text for r in f.inline_rows]      # the meanings' words, where each is from, in its color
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
    from . import cardrows as CR
    f.review_on = DC.tagged(s, __import__("skqt.programdocpick", fromlist=["x"]).ws_of(op.page.host), terms)
    fns = {"add": (lambda: HC.assign(op, f)) if f.held else (lambda: SB.combine(op, f)) if not one else (lambda: DC.press(op, f, "add")),
           "later": lambda: DC.untag(op, f) if f.review_on else HC.review(op, f) if f.held else DC.press(op, f, "later", "author")}   # SF18; 4.212.0 (C22): a toggle
    f.four["add"], f.four["later"] = CR.add_row(op, f, m, fns["add"], fns["later"], one)   # CS-A: one row, orange and purple
    f.b_keep = None
    f.main, f.b_not, f.b_later, f.b_skip = f.four["add"], None, f.four["later"], None
    NW.build(op, f, m, picture_finds(items), NW.read_finds(items))              # 4.233.0 (NC1): every Not a term choice on the card, one click
    if not one:
        f.b_each = D.button("Add each as its own term", "ghost", lambda: DC.press(op, f, "add")); m.addWidget(f.b_each)
        SB._say_combine(f)
    _change(op, f, m, terms, items, mk)
    if one:
        __import__("skqt.findlabel", fromlist=["x"]).mark(op, f)     # 4.317.0: the find's label, on its own button
    SB._later_row(op, f, v)
    if one:
        _fix_panel(op, f, v, terms[0])
    refresh(f)
    taken = __import__("skqt.takenback", fromlist=["x"]).hold(op, f)     # 4.317.0: taken out here: Bring It Back first
    f.keys["enter"] = f.main.click
    f.keys["X"] = (lambda: None) if taken else lambda: DC.press(op, f, "not")         # the key still marks it Not a term in this effort
    f.keys["R"] = f.b_later.click
    if one:
        for k in range(1, 6):
            f.keys[str(k)] = (lambda k=k: pick(f, k))
        f.keys["0"] = lambda: none(f)
        f.keys["T"] = lambda: (f.typed.setFocus(), f.typed.selectAll())
        f.keys["M"] = lambda: open_all(op, f)
        f.keys["F"] = lambda: open_fix(op, f)
    if f.held:
        HC.keys(f)
    f.fold = lambda: 0                                     # CS-A: nothing folds; the card is one size and scrolls
    f.steady = True                                        # CS-A (design item 1): acrmargin.place keeps one size
    v.addStretch(1)                                        # 4.187.12: stretched tall, the room goes below the controls
    return f                                               # CS-A: the quick bar shows as the card is placed (quickbar)


def _head(op, f, v, terms, mk):
    from . import acrselbar as SB
    s = op.session
    if len(terms) > 1:
        v.addWidget(D.label(f"<b>{len(terms)} selected: {html.escape(', '.join(terms[:5]))}"
                            + ("...</b>" if len(terms) > 5 else "</b>")))
        return
    t = terms[0]
    T = getattr(op, "tabs", None)
    title = D.label(f"<b>{html.escape(T.find if T else t)}</b>", None, wrap=False); title.setStyleSheet("font-size:12pt")    # 4.187.12: quieter
    title.setToolTip(T.find if T else t)
    grip = getattr(f, "grip_row", None)                    # CS-A (design item 2): the term's line is the grip strip
    if grip is not None:
        grip.insertWidget(0, title, 1)
        f.title = title
    else:
        v.addWidget(title)
    col = __import__("skqt.cardrows", fromlist=["x"]).notes(f, v)   # CS-A: one height for the lines that differ
    sl = D.label(state_line(op, t, mk), "muted"); sl.setTextFormat(Qt.PlainText)     # 4.180.0: a section's name in quotes reads as written
    col.addWidget(sl)
    if f.held:
        __import__("skqt.heldcard", fromlist=["x"]).line(f, col)     # 4.348.0: why this place is held
    from . import acrkeepbar as KB                         # 4.96.0: a term kept from longer finds says how it is written here
    fa = KB.found_as_line(s, t, op.key)
    if fa:
        col.addWidget(D.label(html.escape(fa), "muted"))
    why = __import__("skqt.acrordinaryui", fromlist=["x"]).warning(op.page, t)
    if why:                                                # SF9 (4.167.4); 4.365.0: a word, a name or a misread
        f.caps_word = D.label(why, None)
        f.caps_word.setStyleSheet(f"color:{D.tokens()['warn']}"); col.addWidget(f.caps_word)
    f.several = None
    if several_known(s, t):                                # 4.233.0 (MM1; his card 2026-12-18 19:55 MT: "Decide once, warn on doubt")
        f.several = D.label(SEVERAL, None)
        f.several.setStyleSheet(f"color:{D.tokens()['warn']}"); f.several.setToolTip(SEVERAL_TIP); col.addWidget(f.several)
    from . import acrextras as AX                          # LR4 (4.167.0): Not a term in three efforts, asked once
    f.ask = AX.not_term_row(op.page, t, done=lambda text, yes: op.decided("", line=text, move=yes))
    if f.ask is not None:
        col.addLayout(f.ask)
    col.addStretch(1)


SEVERAL = "Several meanings known: check how it is used here"
SEVERAL_TIP = ("The Acronym Database knows more than one meaning for it. What you pick holds for the whole effort; "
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
          if m else "to decide" if __import__("acrdoubt").held(op.session, getattr(op, "key", None), t)
          else SB._state_words(op.session.results.get(t) or {}))
    st = st[:1].upper() + st[1:]
    if not m and (got := __import__("skqt.findlabel", fromlist=["x"]).main(op.session, t, getattr(op, "key", None)))[0] in LEFT_OUT:
        st = got[1]                                        # 4.317.0: which list, and for which efforts
    where = "Picture" if PD.pictured(op) else "Text"
    got = re.search(r"\(([^()]*)\)\s*$", str(getattr(op, "key", "") or ""))
    return f"{st}. {where}" + (f", {got.group(1)}." if got else ".")


LEFT_OUT = ("here", "doc", "excl_effort", "excl_every", "ordinary", "nottext", "misread", "inword")
SHORT = {"Acronym": "Acro.", "Abbreviation": "Abb."}


def _switch(f, col, now):
    """It is: Acronym, Abbreviation, Unit, Symbol on one line (keys A, B, U, S)."""
    t = D.tokens()
    style = (f"QPushButton{{border:1px solid {t['border_strong']};border-radius:0;padding:6px 2px;background:{t['surface']};"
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
    __import__("skqt.cardrows", fromlist=["x"]).change_row(op, f, m, terms[0], lambda: open_fix(op, f))   # CS-A: blue tiles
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
    f.b_back = __import__("skqt.takenback", fromlist=["x"]).button(op, f)    # 4.317.0
    if f.b_back is not None:
        btns.append(f.b_back)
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
    __import__("skqt.quickbar", fromlist=["x"]).hide(op)  # CS-A (call d): no quick bar while a panel is open
    op.card_away = None                                   # 4.296.0: a panel opened shows a minimized card
    MG.place(op)
    __import__("skqt.cardmin", fromlist=["x"]).opened(op)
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
    __import__("skqt.quickbar", fromlist=["x"]).show(op)
    return True


def _back_btn(op, f, col, words="Back"):
    b = D.button(words, "ghost", lambda: back(op, f), "Back to the Decision Card; nothing is changed")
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
    _row, f.cand_tools = __import__("skqt.symbols", fromlist=["x"]).tools(f.cand)     # 4.187.9: symbols, sub- and superscript
    from .adaptive import FlowLayout
    row = FlowLayout(); row.setSpacing(4)                  # CS-A (design item 4): they wrap, so nothing is cut off at 360 px
    for k in ("symbols", "sub", "sup", "normal"):
        row.addWidget(f.cand_tools[k])
    col.addLayout(row)
    f.fix_hint = D.label(DC.FIX_HINT, "muted"); col.addWidget(f.fix_hint)   # EF1: says when it is a longer term
    f.fix_add = D.button("Fix and add to effort list", "primary", lambda: DC.press(op, f, "add"))
    f.fix_add.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)    # CS-A: its words never widen the card
    col.addWidget(f.fix_add)
    __import__("skqt.cardrows", fromlist=["x"]).fix_tiles(op, f, col)   # CS-A (design item 4): in tile rows, never cut off
    b = D.button("Back", "ghost", lambda: (_GR.drop(op, f), f.cand.setText(t), back(op, f)), "Back to the Decision Card; the term stays as read")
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
    f.all_add = D.button("", "primary", lambda: DC.press(op, f, "add"))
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
