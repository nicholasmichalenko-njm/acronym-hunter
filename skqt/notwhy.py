"""Not a term... on the acronym decision card (4.188.1; his card, 2026-12-15: "One button that asks why"; his words that
day: "There is a differenc ebetween somethign found that isnt a term because it was read incorrectly, isnt text at all, or
is just a general word."). The button opens a short list in place of the card's middle, each reason with what it does
under it: Read wrong (Fix the reading), Not text (picture finds only), Add to exclusion list (4.189.0, EL2: this effort
or every effort; it was An ordinary word), Not a term in this effort, Not a
term on this page only; Back. 4.200.0 (XS-A, his card XS3 2026-12-15 11:16 MT: "Two headings, same words"): Read wrong
first, on its own; then the heading Not a term here (This page only, This effort: the term stays real, never on an
exclusion list; 4.220.0 adds This document between them); then the heading Never a term (Add to exclusion list, Not text: the scan's mistake). 4.218.0 (PW2, open
item 157; his words 2026-12-17 15:04 MT: "I don't see a way to say that it's not a term because it's part of an existing
word. For example, it detects A in the word Adjudicate"): Part of a word... under Not a term here, for one term: the word
it was read in (guessed from the reading, a split one joined), kept as a rule (acrskip, every effort on this PC) and the
find taken off this page; the term found anywhere else is decided as usual. Rules only (No AI); nothing leaves the PC."""
import re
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
    "inword": ("Part of a word...", "Read inside a longer word, like A in Adjudicate. Never found inside that word again, "
                                    "in every effort on this PC; found on its own, it is still a find."),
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
    if len(f.terms) == 1:
        add("inword", lambda: part_word(op, f.terms[0]))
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


def guess(op, term):
    """The word the picked find of the term sits in, from this page's reading (a split reading joined), else from its
    other places; "" when none is seen."""
    import wordparts as WP
    try:
        x = op.items[op.sel[0]] if op.sel else {}
        if x.get("term") == term and x.get("span") and getattr(op, "src_text", None):
            w = WP.around(op.src_text, *x["span"], term)
            if w:
                return w
        line = x.get("line") or ""
        for m in re.finditer(re.escape(term), line):
            w = WP.around(line, m.start(), m.end(), term)
            if w:
                return w
        return WP.guess(op.page, term)
    except Exception:  # noqa: BLE001  a page with no reading gives no guess; he types the word
        diag.swallowed()
        return ""


def ask_word(op, term, said):
    """The word, shown to correct or typed. None when he cancels."""
    from PySide6.QtWidgets import QInputDialog
    word, ok = QInputDialog.getText(op.page, "Part of a word", f"{term} was read inside this word (correct it if need be). "
                                    "It will not be found inside that word again:", text=said)
    return word if ok else None


def part_word(op, term):
    """Part of a word...: the rule kept (every effort on this PC), the find taken off this page, then the next find.
    Undo takes both back."""
    import acrskip as SK
    import acrplace as AP
    word = " ".join(str(ask_word(op, term, guess(op, term)) or "").split())
    if not word or word.casefold() == term.casefold() or term.casefold() not in word.casefold():
        return None
    s = op.session
    new = SK.add(term, word)
    took = AP.not_here(s, [term], op.key)
    diag.activity("acronym_card_part_of_word")

    def undo():
        if new:
            SK.remove(term, word)
        AP.undo(s, took)
    return op.decided("", undo=undo, line=f"{term} inside {word}: not found inside that word again, in every effort on "
                                          "this PC.")
