"""Not a term... on the acronym decision card (4.188.1; his card, 2026-12-15: "One button that asks why"; his words that
day: "There is a differenc ebetween somethign found that isnt a term because it was read incorrectly, isnt text at all, or
is just a general word."). The button opens a short list in place of the card's middle, each reason with what it does
under it: Read wrong (Fix the reading), Not text (picture finds only), Add to exclusion list (4.189.0, EL2: this effort
or every effort; it was An ordinary word), Not a term in this effort, Not a
term on this page only; Back. Rules only (No AI); nothing leaves the PC."""
from . import design as D
import diag

BUTTON = "Not a term..."
TIP = "Say why it is not a term; each choice says what it does"
ASK = "Why is it not a term?"
SAYS = {
    "read": ("Read wrong", "Fix the reading: type what it should say, then decide on that."),
    "nottext": ("Not text", "Only lines or marks in the picture. Not a term here, and never read again in a picture on "
                            "this PC."),
    "word": ("Add to exclusion list", "Never offered again. You pick: this effort only, or every effort."),   # 4.189.0 (EL2)
    "effort": ("Not a term in this effort", "A part number, a name, a label: hidden from To decide in every document of "
                                            "this effort."),
    "here": (None, "Only here. It stays a find everywhere else in the effort."),
}


def build(op, f, v, pictures):
    """The list, hidden until Not a term... is pressed. pictures: the picture finds of the one term picked (Not text)."""
    from . import decidecard as DD, acrdecide as DC, acrselbar as SB
    w, col = DD._panel(f, v)
    f.why_w, f.why = w, {}
    col.addWidget(D.label(f"<b>{ASK}</b>", "muted"))

    def add(key, fn):
        words, says = SAYS[key]
        b = D.button(words or DC.HERE, None, fn, says)
        col.addWidget(b)
        col.addWidget(D.label(says, "muted"))
        f.why[key] = b
        return b
    if len(f.terms) == 1:
        add("read", lambda: DD.open_fix(op, f))
    f.b_nottext = add("nottext", lambda: SB.not_text(op, pictures[0])) if pictures else None
    from . import exclask as XA
    XA.build(op, f, v)
    f.b_always = add("word", lambda: XA.open_ask(op, f))
    add("effort", lambda: DC.press(op, f, "not"))
    f.b_here = add("here", lambda: DC.here(op, f.terms))
    DD._back_btn(op, f, col)
    return w


def open_why(op, f):
    from . import decidecard as DD
    if getattr(f, "why_w", None) is None:
        return None
    DD.show(op, f, f.why_w, {"enter": f.why["effort"].click, "X": f.why["effort"].click})
    diag.activity("acronym_card_not_why", n=len(f.terms))
    return f.why_w


def close(op, f):
    from . import decidecard as DD
    return DD.back(op, f)
