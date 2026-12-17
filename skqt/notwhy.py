"""Not a term... on the acronym decision card (4.188.1; his card, 2026-12-15: "One button that asks why"; his words that
day: "There is a differenc ebetween somethign found that isnt a term because it was read incorrectly, isnt text at all, or
is just a general word."). The button opens a short list in place of the card's middle, each reason with what it does
under it: Read wrong (Fix the reading), Not text (picture finds only), Add to exclusion list (4.189.0, EL2: this effort
or every effort; it was An ordinary word), Not a term in this effort, Not a
term on this page only; Back. 4.200.0 (XS-A, his card XS3 2026-12-15 11:16 MT: "Two headings, same words"): Read wrong
first, on its own; then the heading Not a term here (This page only, This effort: the term stays real, never on an
exclusion list; 4.220.0 adds This document between them); then the heading Never a term (Add to exclusion list, Not text: the scan's mistake). Rules only (No AI);
nothing leaves the PC."""
from . import design as D
import diag

BUTTON = "Not a term..."
TIP = "Say why it is not a term; each choice says what it does"
ASK = "Why is it not a term?"
HERE_HEAD = "Not a term here"          # 4.200.0 (XS-A): a real term, not used as one in this place
NEVER_HEAD = "Never a term"            # the scan's mistake: only this goes on an exclusion list
SAYS = {
    "read": ("Read wrong", "Fix the reading: type what it should say, then decide on that."),
    "nottext": ("Not text", "Only lines or marks in the picture. Not a term here, and never read again in a picture on "
                            "this PC."),
    "word": ("Add to exclusion list", "Never offered again. You pick: this effort only, or every effort."),   # 4.189.0 (EL2)
    "effort": ("This effort", "A part number, a name, a label: hidden from To decide in every document of "
                                            "this effort."),
    "here": ("This page only", "Only here. It stays a find everywhere else in the effort."),
    "doc": ("This document", "Every place in this document, in later scans of it too. It stays a find in the effort's "
                             "other documents."),     # 4.220.0 (his words 2026-12-17 15:26 MT)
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
    col.addWidget(D.label(f"<b>{HERE_HEAD}</b>", "muted"))
    f.b_here = add("here", lambda: DC.here(op, f.terms))
    f.b_doc = add("doc", lambda: DC.in_doc(op, f.terms)) if DC.doc_name(op) else None
    add("effort", lambda: DC.press(op, f, "not"))
    col.addWidget(D.label(f"<b>{NEVER_HEAD}</b>", "muted"))
    from . import exclask as XA
    XA.build(op, f, v)
    f.b_always = add("word", lambda: XA.open_ask(op, f))
    f.b_nottext = add("nottext", lambda: SB.not_text(op, pictures[0])) if pictures else None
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
