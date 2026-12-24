"""The define pass on the list (4.168.3, DF1; cards T13 "A define pass on The list" and T14 "Fill them all with one
button"). While Show is No definition yet: one line above the list says how many terms have no definition and how many
have one known meaning, with Fill the ones with one meaning (then how many were written, and Undo); the selected term's
meanings stand above the preview of where it was found, and a click writes the definition and moves to the next term
with none. Type a new meaning... asks for one; No meaning yet moves on without writing (NM1). 4.281.0 (his words
2026-12-21: "I don't want them assigned by default"): no number keys and no numbers on the buttons; a key set on Settings
> Keyboard shortcuts (Meaning 1 to 5, No meaning yet) works while the list has the focus, so typing in Search is never
taken, and the button's hover names it. The rules are acrdefine. No AI; nothing leaves
the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QVBoxLayout, QWidget
import acrdefine as DF
import acrmeanings as MN
import diag
import keys as K
from . import design as D
from . import acrmeanedit as ME

FILL = "Fill the ones with one meaning"
NONE = "No meaning yet"
NEW = "Type a new meaning..."
MOST = 5


def install(page, box):
    """The line above the list (hidden until the pass is on) and the keys for 0 to 5 on the list (none until set)."""
    w = page.define_line = QWidget()
    h = QHBoxLayout(w); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(D.SPACE["m"])
    page.define_text = D.label("", "label", wrap=False)
    page.b_fill = D.button(FILL, None, lambda: fill_all(page), "Writes the definition of every term that has exactly one known "
                           "meaning. The customer's list wins over your database. A term with two or more is left for you")
    page.b_fill_undo = D.button("Undo", "ghost", lambda: fill_undo(page), "Takes back what the fill wrote; a definition you changed since is kept")
    h.addWidget(page.define_text); h.addWidget(page.b_fill); h.addWidget(page.b_fill_undo); h.addStretch(1)
    page.b_fill_undo.hide(); w.hide()
    page.filled = {}
    box.addWidget(w)
    for k in range(MOST + 1):
        K.make(f"acr:meaning{k}" if k else "acr:none", page.table, lambda k=k: take(page, k), context=Qt.WidgetWithChildrenShortcut)
    return w


def on(page):
    from .effortlistpage import NODEF
    from . import acrwords as W
    return page.session is not None and W.key(page.f_status.currentText()) == NODEF


def line(page, said=None):
    """The line follows the list: shown while the pass is on; after a fill it says what was written until the next change."""
    live = on(page)
    page.define_line.setVisible(live)
    if not live:
        page.filled = {}
        return ""
    s = page.session
    text = said or DF.line(s)
    page.define_text.setText(text)
    page.b_fill.setEnabled(bool(DF.single(s)))
    page.b_fill_undo.setVisible(bool(page.filled))
    if not page.selected() and page.terms and not page.table.signalsBlocked():
        page.select(page.terms[:1])
    return text


def _text(x):
    """4.168.3 (TX1): a meaning the text spells out says so on its button, with the place."""
    if not x.get("text"):
        return ""
    import acrtextdef as TX
    return f"  ({'from' if x['source'] == TX.SOURCE else 'also in'} the text, {TX.place(x['text'])})"


def panel(page, term):
    """The term's meanings above the preview: one button each, numbered, then Type a new meaning... and No meaning yet."""
    s = page.session
    w = QWidget()
    v = QVBoxLayout(w); v.setContentsMargins(0, 0, 0, D.SPACE["s"]); v.setSpacing(D.SPACE["xs"])
    xs = w.meanings = DF.known(s, term)[:MOST]
    v.addWidget(D.label(f"Define {term}" + (": click a meaning" if xs else ": no meaning is known for it"), "label"))
    for i, x in enumerate(xs, 1):
        b = D.button(f"{x['definition']}" + _text(x), None, lambda _c=False, i=i: take(page, i),
                     (x["why"] if x.get("customer") else "From " + MN.words(x["source"])
                      + (f", and from the text: {x['text']}" if x.get("text") and x["source"] != "Text" else f": {x['text']}" if x.get("text") else ""))
                     + K.tip(f"acr:meaning{i}"))
        if x.get("customer"):                           # 4.151.0 (CL1): the customer's list in its color, and by name
            b.setStyleSheet(f"color: {D.tokens()['cust']}; text-align: left;")
        else:
            b.setStyleSheet("text-align: left;")
        if ME.editable(x):                              # 4.168.3 (ME1): correct it in the Acronym Database, here
            row = QHBoxLayout(); row.setSpacing(D.SPACE["xs"])
            row.addWidget(b, 1)
            row.addWidget(D.button("Edit", "ghost", lambda _c=False, o=x["definition"]: ME.correct(page, term, o),
                                   "Correct this meaning in the Acronym Database (capitals, a misspelling)"))
            v.addLayout(row)
        else:
            v.addWidget(b)
    w.review = QCheckBox("Author review")               # 4.168.3 (AR1): the definition is saved and the term marked
    w.review.setToolTip("Ticked: the term is defined and marked for its author to confirm (the list, Show: Author review, "
                        "and the writer's next packet)")
    v.addWidget(w.review)
    v.addWidget(D.button(NEW, "ghost", lambda: typed(page, term), "A meaning that is not listed here"))
    v.addWidget(D.button(NONE, "ghost", lambda: take(page, 0), "Leaves it with no definition for now and moves to the next term"
                         + K.tip("acr:none")))
    return w


def _next(page, term, was):
    """After a term is defined it leaves the list shown; the one that took its place is selected (the next with none)."""
    page.fill()
    if not page.terms:
        return None
    if term in page.terms:                              # No meaning yet: the term stays, so step past it
        i = (page.terms.index(term) + 1) % len(page.terms)
    else:
        i = min(was, len(page.terms) - 1)
    page.select([page.terms[i]])
    page.table.setFocus()
    return page.terms[i]


def take(page, k):
    """k of 1 to 5: that meaning is the definition; 0: no meaning yet. Then the next term with none. False when nothing was done."""
    if not on(page):
        return False
    sel = page.selected()
    if len(sel) != 1:
        return False
    term, was = sel[0], page.terms.index(sel[0])
    if k:
        xs = DF.known(page.session, term)[:MOST]
        if k > len(xs) or not page.session.list_definition(term, xs[k - 1]["definition"]):
            return False
        diag.activity("acronym_define_pass", n=1)
        if _ticked(page):
            from . import acrlistbar as LB
            LB.review(page, True, [term])
    _next(page, term, was)
    return True


def _ticked(page):
    v = getattr(page, "others_view", None)
    return bool(v is not None and getattr(v, "review", None) is not None and v.review.isChecked())


def typed(page, term):
    was = page.terms.index(term) if term in page.terms else 0
    tick = _ticked(page)
    if not page.edit_definition(term=term):
        return False
    if tick:
        from . import acrlistbar as LB
        LB.review(page, True, [term])
    _next(page, term, was)
    return True


def fill_all(page):
    s = page.session
    if s is None:
        return 0
    page.filled = DF.fill(s)
    n = len(page.filled)
    diag.activity("acronym_define_fill", n=n)
    page.fill()
    line(page, f"{n} definition{'' if n == 1 else 's'} written. {len(DF.todo(s))} left to define.")
    return n


def fill_undo(page):
    s = page.session
    n = DF.undo(s, page.filled) if s is not None else 0
    page.filled = {}
    page.fill()
    return n
