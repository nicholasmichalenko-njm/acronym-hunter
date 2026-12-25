"""The card beside a selection on the page (3.93.0; claude/stationkeeper-acronyms-two-tabs-3.93.md). Four kinds:
found, to decide (its definitions, 1 and 2 pick, the type, the Candidate and Definition boxes, the four decisions);
partly found (DC inside DC-RVM: use the whole term, or keep the part too); read with doubt (what it says, Fix the
reading, Read again, Not text); not found before (what the reader sees there now, the term and its definition, Add as a
term). Every decision goes to the effort's list and both tabs at once.
4.56.0 (UX decisions 20, 61, 107 to 110; his answers 8 and 9): the card opens in the page's right margin, one column
(acrmargin); the four decisions are Add to effort list (Enter), Not a term for the whole effort (X), Skip (N) and Later
(L), with Fix and... once the Candidate box differs (acrdecide); Not a term on this page only is the smaller second
choice; each moves on to the next find to decide (acrmove). Rules and the trained readers only (No AI); nothing leaves
the PC."""
import html

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QLineEdit, QPushButton, QWidget

import acrlater as LT
import acrpage as P
import acrpages as AG
import app_gui as A
import diag
from . import acrpdfview as PD, design as D
from counted import s as _pl


def _frame(op):
    """4.56.0: the card in the right margin, CARD_W wide, one column (acrmargin)."""
    from . import acrmargin as MG
    return MG.frame(op)


def _chips(f, v, now):
    """It is: Acronym A, Abbreviation B, Unit U, Symbol S (one at a time); 4.56.0: they wrap in the one column."""
    from .adaptive import FlowLayout
    t = D.tokens()
    style = (f"QPushButton{{border:1px solid {t['border_strong']};border-radius:12px;padding:3px 10px;background:{t['surface']};"
             f"color:{t['text']}}}QPushButton:checked{{border:2px solid {t['accent']};background:{t['accent_soft']};"
             f"color:{t['accent']};font-weight:600}}")
    r = FlowLayout(); r.setSpacing(6)
    r.addWidget(D.label("It is", "muted", wrap=False))
    g = QButtonGroup(f); g.setExclusive(True)
    f.type_btns = {}
    for name, k in AG.TYPES:
        b = QPushButton(name); b.setCheckable(True); b.setStyleSheet(style); b.setChecked(name == now)
        g.addButton(b); r.addWidget(b); f.type_btns[name] = b
        f.keys[k] = b.click
    v.addLayout(r)


def chosen_type(f):
    for name, b in getattr(f, "type_btns", {}).items():
        if b.isChecked():
            return name
    return None


def _buttons(v, spec):
    """4.56.0: one button per row (the card is one column)."""
    out = []
    for text, kind, fn in spec:
        if text is None:
            continue
        b = D.button(text, kind, fn); v.addWidget(b); out.append(b)
    return out


def build(op, host=None):
    """The card for what is selected on the page op shows."""
    T = __import__("skqt.parttabs", fromlist=["x"]).begin(op)    # 4.297.0 (FP-A): a tab for each part of the find
    items = op.selected()
    if not items:
        return new_bar(op, host)
    s = op.session
    kind = "decide" if getattr(op, "force_decide", False) or (T is not None and (T.asked or T.lit != T.find)) else AG.bar_kind(items, s.results, A.ocr_cutoff())
    op.force_decide = False
    if kind in ("doubt", "partial") and (items[0].get("taken") or AG.shown_state(s.results.get(items[0]["term"]) or {}) == "not"):
        kind = "decide"                                  # 4.317.0: answered already: its label, not the doubt
    f = {"partial": partial_bar, "doubt": doubt_bar}.get(kind, decide_bar)(op, host, items)
    diag.activity("acronym_page_bar")
    return f


def key(op, name):
    """A key pressed while the card is open; True when the card took it."""
    b = op.bar
    fn = b.keys.get(name) if b is not None else None
    if fn is None:
        return False
    if name == "enter" and __import__("skqt.quickbar", fromlist=["x"]).waits(op):   # 4.296.0: minimized, a meaning to pick
        __import__("skqt.cardmin", fromlist=["x"]).peek(op)
        return True
    fn()
    return True


# ------------------------------------------------------------------ found, to decide
def decide_bar(op, host, items):
    """CD1 (4.168.0): the card is version A, his pick (skqt/decidecard.py)."""
    from . import decidecard as DD
    return DD.build(op, host, items)


def _later_row(op, f, v):
    """Later's two reasons and an optional note, shown by the first L (L or Enter: Come back to it; R: For author review;
    Esc closes it without marking)."""
    from . import acrdecide as DC
    f.later_w = QWidget(); col = __import__("PySide6.QtWidgets", fromlist=["x"]).QVBoxLayout(f.later_w)
    col.setContentsMargins(12, 0, 0, 0); col.setSpacing(4)
    f.later_btns = {}
    for k, words, _c in LT.REASONS[:2]:
        b = D.button(words, None, lambda _c=False, k=k: DC.press(op, f, "later", k, f.note.text()))
        col.addWidget(b); f.later_btns[k] = b
    f.note = QLineEdit(); f.note.setPlaceholderText("A note (optional)")
    col.addWidget(f.note)
    f.later_back = D.button("Back", "ghost", lambda: close_later(op, f), "Close the reasons without marking")
    col.addWidget(f.later_back)
    f.later_w.setVisible(False)
    v.addWidget(f.later_w)


def open_later(op, f):
    """The first L: the reasons open on the card; the keys take a reason, Esc closes them."""
    from . import acrmargin as MG
    first, second = (r[0] for r in LT.REASONS)
    if getattr(f, "middle", None) is not None:          # CD1 (4.168.0): in place of the card's middle
        f.middle.setVisible(False)
    f.later_w.setVisible(True)
    f.saved_keys = dict(f.keys)
    f.keys = {"enter": f.later_btns[first].click, "L": f.later_btns[first].click, "R": f.later_btns[second].click,
              "Escape": lambda: close_later(op, f)}
    MG.place(op)
    return True


def close_later(op, f):
    from . import acrmargin as MG
    f.later_w.setVisible(False)
    if getattr(f, "middle", None) is not None:
        f.middle.setVisible(True)
    f.keys = getattr(f, "saved_keys", f.keys)
    MG.place(op)
    return False


def _say_combine(f):
    """What goes in the list, said before the button is pressed."""
    w = " ".join(f.whole.text().split())
    f.says.setText(f"Add to effort list adds one term, {w}. {', '.join(f.terms[:5])} on this page become part of it."
                   if w else "Type the one term these spell, or add each as its own term.")
    return w


def combine(op, f):
    """Several finds side by side are one term: it goes in the effort's list, and the finds on this page become part of it
    (acrparts: where they sit together), so they are not left to decide here."""
    import acrmore as AM
    import acrparts as APS
    import acrplace as AP
    s = op.session
    whole = " ".join(f.whole.text().split())
    if not whole:
        op.page.host.status("Type the one term these spell first.")
        return None
    typ = chosen_type(f) or "Acronym"
    dfn = f.typed.text().strip()
    parts = [t for t in f.terms if t != whole]
    also = AP.together(s, parts) if len(parts) > 1 else {}       # 4.29.3: the same finds side by side elsewhere, decided once
    n_else = len({APS.place(l) for ls in also.values() for l in ls} - {APS.place(l) for t in parts for l in AP.here(s, t, op.key)})
    was = AG.before(s, [whole]) if whole in s.results else None
    for t in parts:
        APS.set_part(s, t, whole, places=list(AP.here(s, t, op.key)) + list(also.get(t, [])))
    made = whole not in s.results
    if made:
        AM.add_manual(s, whole, typ, dfn, document=op.key, to=("results",))
        unseek = __import__("acrsought").seek(s, whole)
    AG.set_type(s, [whole], typ)
    s.add([whole], dfn)
    __import__("acrdoubt").added(s, [whole], op.key)         # 4.348.0 (HP-A)
    diag.activity("acronym_page_combined", n=len(parts))

    def back():
        for t in parts:
            APS.clear_part(s, t)
        if was is not None:
            AG.undo_not_term(s, was)
        else:
            s.list_remove([whole])
            if made:
                unseek()
                AM.remove_manual(s, whole)
        s.save()
    return op.decided("", undo=back, line=f"{whole} added to the effort list ({', '.join(parts[:4])} on this page are part of it"
                      + (f", and in {n_else} other place{'' if n_else == 1 else 's'} where they sit together" if n_else else "") + ").")


def _state_words(d):
    st = AG.state_of(d)
    return {"decide": "to decide", "list": "added to effort list", "not": "Not a term", "tied": "tied to another term"}[st]


def _pick(f, k):
    if hasattr(f, "picked"):                             # CD1 (4.168.0): the meanings of version A
        from . import decidecard as DD
        f.pick = k
        return DD.pick(f, k)
    f.pick = k
    for i, b in enumerate(getattr(f, "sug_btns", []), 1):
        b.setChecked(i == k)
    if k and getattr(f, "typed", None) is not None:
        f.typed.clear()
    return k


def definition_of(f):
    if hasattr(f, "picked"):                             # CD1: the ones picked and the one typed, joined by "; "
        from . import decidecard as DD
        return DD.picked_text(f)
    typed = f.typed.text().strip() if getattr(f, "typed", None) is not None else ""
    if typed:
        return typed
    if f.pick and 0 < f.pick <= len(f.sugs):
        return f.sugs[f.pick - 1]["definition"]
    return ""


def add(op, f):
    """Add to effort list (Enter): each term with its definition (the one picked or typed; with many, each one's best).
    A term with no definition goes in without one; the move goes on (UX decision 19, Q7)."""
    from . import acrdecide as DC
    return DC.press(op, f, "add")


def not_term(op, terms, why=None, everywhere=True):
    """Not a term. 4.56.0 (his answer 8): for the whole effort; everywhere=False: on this page only (what X did from
    4.26.1). Undo puts them back as they were."""
    from . import acrdecide as DC
    if not everywhere:
        return DC.here(op, list(terms))
    f = type("Card", (), {"terms": list(terms)})()
    return DC.press(op, f, "not")


def skip_card(op):
    from . import acrmove as MV
    return MV.skip(op)


# ------------------------------------------------------------------ partly found
def partial_bar(op, host, items):
    s = op.session
    t = items[0]["term"]
    lg = P.longer(s.results, t)
    f, v = _frame(op); f.kind = "partial"; f.terms = [t]; f.whole = lg["whole"]
    v.addWidget(D.label(f"<b>{html.escape(t)} is part of {html.escape(lg['whole'])} here</b>"))
    v.addWidget(D.label(f"{html.escape(lg['whole'])} is in {lg['places']} place{_pl(lg['places'])}; {html.escape(t)} sits inside it in "
                        f"{lg['shared']}.", "muted"))
    from . import acrkeepbar as KB                         # 4.96.0: the longer find is read right; only the part is the term
    only = KB.can_only(s, t, lg["whole"])
    got = _buttons(v, [(f"Use {lg['whole']}", "primary", lambda: use_whole(op, t, lg["whole"])),
                       (f"Keep {t} too", None, lambda: keep_part(op)),
                       (KB.only_label(t) if only else None, None, lambda: KB.run(op, f, lg["whole"], t)),
                       ("Not a term", None, lambda: not_term(op, [t])),
                       ("Skip", None, lambda: skip_card(op))])
    f.main, f.b_keep, f.b_not, f.b_skip = got[0], got[1], got[-2], got[-1]
    _into_row(v, [f.b_not, f.b_skip])                       # CD1 (4.168.0): the small ones in one row
    f.b_only = got[2] if only else None
    if only:
        f.b_only.setToolTip(f"{lg['whole']} is read right and only {t} is the term. {lg['whole']} stays found as written, "
                            f"counts for {t}, and is not offered again in this effort")
        f.keys["K"] = f.b_only.click
    v.addWidget(D.label("Letters joined by a hyphen can be one term for the whole effort: Read as one term, on the Decision Card of such a find", "muted"))
    f.keys["enter"] = f.main.click
    f.keys["X"] = f.b_not.click
    f.keys["N"] = f.b_skip.click
    return f


def use_whole(op, part, whole):
    import acrparts as APS
    import efftrain as ET
    s = op.session
    ok = APS.set_part(s, part, whole)
    if not ok:
        return op.decided("", move=False)
    ET.add(s, "part", part, whole, [op.key])
    diag.activity("acronym_longer_used")
    return op.decided("", undo=lambda: (APS.clear_part(s, part), s.save()),
                      line=f"{part} is part of {whole} where they sit together: {whole} takes the row.")


def keep_part(op):
    op.force_decide = True
    return op.show_bar()


# ------------------------------------------------------------------ read with doubt
def _sure(conf):
    c = float(conf or 0)
    return int(round(c * 100 if c <= 1 else c))


def doubt_bar(op, host, items):
    x = items[0]
    f, v = _frame(op); f.kind = "doubt"; f.terms = [x["term"]]; f.item = x
    v.addWidget(D.label(f"<b>Read as {html.escape(x['term'])}</b>  <span style='color:{D.tokens()['warn']}'>{_sure(x['conf'])}% "
                        "sure</span>"))
    r = QHBoxLayout(); r.addWidget(D.label("It says", "muted", wrap=False))
    f.says = QLineEdit(x["term"]); r.addWidget(f.says, 1); v.addLayout(r)
    row, f.says_tools = __import__("skqt.symbols", fromlist=["x"]).tools(f.says); v.addLayout(row)   # 4.187.9
    f.main = _buttons(v, [("Fix the reading", "primary", lambda: fix_reading(op, f))])[0]
    f.b_again, f.b_nottext, f.b_skip = _row(v, [("Read again", lambda: read_again(op, f, x["box"])),       # CD1 (4.168.0):
                                                ("Not text", lambda: not_text(op, x)), ("Skip", lambda: skip_card(op))])   # one row
    f.b_nottext.setToolTip(NOT_TEXT)
    v.addWidget(_link("It reads right: decide it", lambda: keep_part(op)))
    f.keys["enter"] = f.main.click
    f.keys["X"] = f.b_nottext.click
    f.keys["N"] = f.b_skip.click
    return f


def _row(v, spec):
    """CD1 (4.168.0): buttons side by side in one row under the big one."""
    from PySide6.QtWidgets import QSizePolicy
    r = QHBoxLayout(); r.setSpacing(6); out = []
    for text, fn in spec:
        b = D.button(text, None, fn); b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed); b.setMinimumWidth(40)
        r.addWidget(b); out.append(b)
    v.addLayout(r)
    return out


def _into_row(v, btns):
    from PySide6.QtWidgets import QSizePolicy
    r = QHBoxLayout(); r.setSpacing(6)
    for b in btns:
        v.removeWidget(b); b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed); r.addWidget(b)
    v.addLayout(r)


def _link(text, fn):
    b = D.button(text, "ghost", fn)
    return b


def fix_reading(op, f):
    """What the picture says: this PC reads it that way from the next scan; the right term is listed here now and the
    misreading is Not a term (Undo puts it back)."""
    term, right = f.terms[0], " ".join(f.says.text().split())
    if not right or right == term:
        op.page.host.status("Type what the picture says, then Fix the reading.")
        return None
    from . import acrdecide as DC
    said, back = DC.fix(op, term, right, f.item["box"])
    return op.decided("", undo=back, line=f"{term} reads as {right}; {right} is a find to decide." + said, move=False)


def plural_label(term, singular):
    """SF15 (4.167.4; his words 2026-12-08: "PSRs ... its an acronym not an abbrevaition. How do i select to say its a plural
    of PSR and I need to omit the period"): the card names the singular, and says when the full stop goes."""
    if not singular:
        return "Plural of..."
    return f"Plural of {singular}" + (" (drops the full stop)" if str(term).endswith(".") else "")


NOT_TEXT = "Not text: only lines or marks in the picture"
CAPS_WORD = "An ordinary word written in capitals, not an acronym? Not a term."   # 4.281.0: no key named


def not_text(op, x):
    import efftrain as ET
    ET.add(op.session, "not text", x["term"], "", [op.key], crop=crop(op, x["box"]))
    if x.get("conf") is not None:                          # LR3 (4.166.0): a reading, not typed text
        import notext
        notext.from_find(op.session, x["term"])
    return not_term(op, [x["term"]], everywhere=False)


# ------------------------------------------------------------------ not found before
def new_bar(op, host):
    import acrsuggest as AS
    s = op.session
    f, v = _frame(op); f.kind = "new"; f.terms = []
    parts = list(getattr(op, "part_terms", None) or [])
    f.combine = bool(parts)                               # CB1 (4.233.0): a find and the words around it, as one term
    v.addWidget(D.label("<b>Make one term</b>" if f.combine else "<b>Not found before</b>"))
    f.seen = D.label("", None); f.seen.setTextFormat(Qt.RichText); v.addWidget(f.seen)
    _seen(f, op.new_text)
    if f.combine:
        f.seen.setText(f"<span style='color:gray'>{html.escape(', '.join(parts))} was found; the whole is one term, held "
                       "as one everywhere in this effort.</span>")
    f.term = QLineEdit(op.new_text if f.combine else AG.guess_term(op.new_text))
    f.term.setPlaceholderText("The term, as written")
    f.dfn = QLineEdit(); f.dfn.setPlaceholderText("Its definition (type it)")
    known = s.results.get(f.term.text()) or {}
    sg = AS.suggestions(known) if known else []
    if sg:
        f.dfn.setPlaceholderText(f"Type it, or leave it for {sg[0]['definition']}")
    from . import symbols as SYM
    for lab, w in (("Term", f.term), ("Definition", f.dfn)):
        r = QHBoxLayout(); r.addWidget(D.label(lab, "muted", wrap=False)); r.addWidget(w, 1); v.addLayout(r)
        if w is f.term:          # 4.277.0 (his words 2026-12-21 16:31 MT): subscript, superscript and symbols here too
            row, f.term_tools = SYM.tools(f.term); v.addLayout(row)
        else:
            r.addWidget(SYM.button(f.dfn))
    from . import newmeans                                 # 4.289.0 (item 228): the databases' meanings, to pick
    newmeans.attach(f, v, s)
    _chips(f, v, "Acronym")
    spec = [(combine_label(f.term.text()) if f.combine else "Add as a term", "primary", lambda: add_new(op, f))]
    if PD.pictured(op) and op.new_area is not None:
        spec.append(("Read this area again", None, lambda: read_again(op, f, op.new_area)))
        spec.append(("Not text", None, lambda: area_not_text(op)))
    got = _buttons(v, spec)
    f.main = got[0]
    f.b_again = got[1] if len(got) > 1 else None
    f.b_nottext = got[2] if len(got) > 2 else None
    f.keys["enter"] = f.main.click
    if f.combine:
        f.main.setToolTip("The finds inside become part of it, here and everywhere else in this effort")
        f.term.textChanged.connect(lambda t: f.main.setText(combine_label(t)))
    if f.b_again is not None and not (op.new_text or "").strip():      # SF18 (4.168.1; his words 2026-12-09: "Why does the
        from PySide6.QtCore import QTimer                              # reader not see anything in a box I made"): the scan's
        QTimer.singleShot(0, lambda: _auto_read(op, f))                # readings count only when a whole line sits in the box,
    return f                                                           # so a box with none of its own is read at once


def combine_label(term):
    """CB1 (4.233.0): the card's top button, Make one term: 18 SDS."""
    t = " ".join(str(term or "").split())
    return f"Make one term: {t}" if len(t) <= 24 else "Make one term"


def area_not_text(op):
    """4.187.9 (his words, 2026-12-14 12:56 MT: "highlight something and select it as not text and have it influence
    subsequent scans"): what the reader reads in the box drawn is not read again in any picture on this PC (as Not text on
    a find), and the box is kept as a training sample."""
    import efftrain as ET
    import notext
    said = " ".join((op.new_text or "").split())
    if not said:
        op.page.host.status("Nothing is read in this box, so there is nothing to skip. Read this area again first.")
        return False
    try:
        notext.add(said, op.key)
    except OSError:                                        # the list is open in Excel
        op.page.host.status("The list of readings that are not text is open in Excel. Close it, then try again.")
        return False
    ET.add(op.session, "not text", said, "", [op.key], crop=crop(op, op.new_area))
    diag.activity("acronym_area_not_text")
    op.close_bar()
    op.page.host.status(f"{said}: not text. It is not read again in a picture on this PC.")
    return True


def _auto_read(op, f):
    try:
        if op.bar is f and op.new_area is not None:
            return read_again(op, f, op.new_area)
    except RuntimeError:                                   # the card was closed meanwhile
        pass
    return None


def _seen(f, text, again=False):
    f.seen.setText(f"<span style='color:gray'>{'Read again' if again else 'The reader sees here now'}</span>&nbsp;&nbsp;"
                   f"<span style='font-family:Consolas,monospace'>{html.escape(text) if text else '(nothing read in this box)'}</span>"
                   + ("" if text else "<br><span style='color:gray'>" + ("Still nothing: the letters may be too small or faint. "
                                                                         "Type the term below." if again else
                                                                         "Read this area again, or type the term below.") + "</span>"))


def _reading(f, on):
    """SF10: Read this area again says it is reading, and waits for the reading."""
    b = getattr(f, "b_again", None)
    if b is not None:
        if on:
            b.label_was = b.text()
        b.setEnabled(not on); b.setText("Reading this box..." if on else getattr(b, "label_was", b.text()))
    if on and getattr(f, "seen", None) is not None:
        f.seen.setText("<span style='color:gray'>Reading this box again...</span>")


def _said(f, text):
    if getattr(f, "seen", None) is not None:
        f.seen.setText(f"<span style='color:gray'>{html.escape(text)}</span>")
    elif getattr(f, "b_again", None) is not None:
        f.b_again.setToolTip(text)


def add_new(op, f):
    """A term the scan never found: listed with the scan's terms at this page, and in this effort's list."""
    return add_words(op, f.term.text(), chosen_type(f) or "Acronym", f.dfn.text().strip())


def add_words(op, term, kind="Acronym", dfn="", read=None, area=None):
    """The term with this page as its place (the bar's Add as a term, and 4.135.0's right-click Add selected as a term)."""
    import acrmore as AM
    import efftrain as ET
    s = op.session
    term = " ".join(str(term or "").split())
    if not term:
        op.page.host.status("Type the term first.")
        return None
    area = op.new_area if area is None else area
    to = ("results", "list") if s.effort is not None else ("results",)
    said = AM.add_manual(s, term, kind, dfn, document=op.key, to=to)
    if area and PD.pictured(op):                         # SF18 (4.168.1): the box stays drawn on the page as this term
        AG.add_drawn(s.ws, op.key, term, PD.to_px(op, area))
    __import__("acrsought").seek(s, term)                # 4.297.0 (FP-A): boxed wherever else it is written, at once
    ET.add(s, "missed", op.new_text if read is None else read, term, [op.key], crop=crop(op, area) if area else None)
    diag.activity("acronym_page_new_added")
    import acrparts as APS                               # SF2 (4.167.4): a find inside it (OC in OC-N) is part of it here
    inner = [p for p in getattr(op, "part_terms", []) or [] if p != term and p.casefold() in term.casefold()
             and APS.set_part(s, p, term, places=[l for l in (s.results.get(p) or {}).get("locations", [])
                                                     if AG.place_of(l) == op.key])]
    op.part_terms = []
    tail = "".join(f" {p} is part of {term} here." for p in inner)
    if "list" in to:                                     # PT-A: on the list, it holds its pieces everywhere in the effort
        import acrheld as H
        H.use(s)
        moved = [p for p in H.hold_now(s, term) if p not in inner]
        if H.holds(term):
            tail += "".join(f" {p} inside it is part of it everywhere in this effort." for p in moved) or (
                f" Pieces inside {term} are part of it everywhere in this effort." if inner else "")
            s.save()
    return op.decided("", line=(f"{term} added to the effort list." if "list" in to else f"{term} added: {said}.") + tail,
                      move=False)


# ------------------------------------------------------------------ the picture's parts
def crop(op, box):
    """Part of the page shown, as a PIL image (for Read again and the effort's training samples), or None."""
    q = PD.picture(op)
    if box is None or q is None:
        return None
    from PIL import Image
    box = PD.to_px(op, box)
    q = q.convertToFormat(QImage.Format_RGB888)
    w, h, bpl = q.width(), q.height(), q.bytesPerLine()
    im = Image.frombuffer("RGB", (w, h), bytes(q.constBits()), "raw", "RGB", bpl, 1)
    x0, y0, x1, y1 = [int(round(c)) for c in box]
    return im.crop((max(0, x0 - 4), max(0, y0 - 4), min(w, x1 + 4), min(h, y1 + 4))).copy()


def read_text(c):
    """What the reader reads in a cut-out of the page, as one line (Read this area again; RB-A's resized box)."""
    import pictures as PIC
    lines = PIC.read_region_lines(c)
    text = " ".join(t for _b, t, _c in lines).strip()
    if not text:
        text, _conf = PIC.read_region_as_one_line(c)
    return text


def read_again(op, f, box, wait=False):
    """Reads only that part of the page again (off the window's thread); what it reads now goes in the bar."""
    c = crop(op, box)
    if c is None or min(c.size) < 6:
        op.page.host.status("Drag a box around the letters, a little larger than them, then Read this area again.")
        return None
    _reading(f, True)                              # SF10 (4.167.4; his words 2026-12-08: "read this area again doesnt
    from .progress import JobWorker                # appear to work"): it says it is reading, and what it read, or nothing
    from . import foundview as FV

    def job(_p, _s, c=c):
        return read_text(c)

    w = JobWorker(job)

    def done(res):
        try:
            _reading(f, False)
            if not isinstance(res, str):
                _said(f, "This box could not be read again. Type the term instead.")
                return
            if f.kind == "doubt":
                f.says.setText(AG.guess_term(res) or res)
                _said(f, f"Read again: {res}" if res else "Read again: still nothing read. Type what it says.")
            else:
                op.new_text = res
                _seen(f, res, again=True)
                if res:
                    f.term.setText(AG.guess_term(res))
        except RuntimeError:                     # the bar was closed meanwhile
            pass
    w.done.connect(done)
    FV._ALIVE.append(w); w.finished.connect(lambda w=w: FV._ALIVE.remove(w) if w in FV._ALIVE else None)
    w.start()
    diag.activity("acronym_page_read_again")
    if wait:
        import time
        from PySide6.QtWidgets import QApplication
        t0 = time.time()
        while w.isRunning() and time.time() - t0 < 60:
            QApplication.processEvents(); time.sleep(0.02)
        QApplication.processEvents()
    return w
