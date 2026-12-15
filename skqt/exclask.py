"""Add to exclusion list on the acronym decision card (4.189.0, EL2; his card EX5, 2026-12-14 18:02 MT: "One button,
effort or every effort"; his words that evening: "Remove Leave out always. I think this is going to be replaced by my
updated approach that includes the exclusion list"). Under Not a term..., in place of An ordinary word: it asks This
effort (first, Enter takes it) or Every effort, each with what it does under it; Back. Rules only (No AI); nothing
leaves the PC."""
import os

from . import design as D
import diag

BUTTON = "Add to exclusion list"
SAYS = "Never offered again. You pick: this effort only, or every effort."
ASK = "Which exclusion list?"
EFFORT = ("This effort", "The Exclusion List tab of this effort's workbook. Its drafts skip it too.")
EVERY = ("Every effort", "The shared Exclusion Lists workbook, beside Global Standards: every effort, every PC that "
                         "reads it.")


def has_book(session):
    import exclusionlists as XL
    b = XL.effort_book(session)
    return b is not None and os.path.isfile(b.path)


def build(op, f, v):
    """The question, hidden until Add to exclusion list is pressed."""
    from . import decidecard as DD, acrdecide as DC
    w, col = DD._panel(f, v)
    f.excl_w, f.excl = w, {}
    col.addWidget(D.label(f"<b>{ASK}</b>", "muted"))
    first = True
    for key, (words, says) in (("effort", EFFORT), ("every", EVERY)):
        if key == "effort" and not has_book(op.session):
            continue
        b = D.button(words, "primary" if first else None, lambda _c=False, k=key: DC.exclude(op, f, k), says)
        col.addWidget(b)
        col.addWidget(D.label(says, "muted"))
        f.excl[key] = b
        first = False
    b = D.button("Back", "ghost", lambda: back(op, f), "Back to the reasons; nothing is changed")
    col.addWidget(b, 0, __import__("PySide6.QtCore", fromlist=["Qt"]).Qt.AlignLeft)
    return w


def back(op, f):
    """Back (Esc): the Not a term... reasons again."""
    from . import notwhy as NW, decidecard as DD
    DD.back(op, f, place=False)
    return NW.open_why(op, f) or DD.back(op, f)


def open_ask(op, f):
    from . import decidecard as DD
    if getattr(f, "excl_w", None) is None:
        return None
    first = f.excl.get("effort") or f.excl["every"]
    DD.show(op, f, f.excl_w, {"enter": first.click})
    f.keys["Escape"] = lambda: back(op, f)
    diag.activity("acronym_card_exclude_ask", n=len(f.terms))
    return f.excl_w


# ------------------------------------------------------------------ EL3: a term already excluded, on its card
TAKE_OFF = "Take off exclusion list"
EFFORT_LIST = "this effort's Exclusion List"
SHARED = "the shared Exclusion Lists"
MOVE = "Move to every effort"

def where_line(session, terms):
    """4.190.0 (EL3, design 4): which list and which tab leaves the terms out, in words; "" when none does."""
    import exclusionlists as XL
    out = []
    for t in terms:
        w = XL.where_left_out(t, session)
        if w:
            name = EFFORT_LIST if w[0] == "effort" else SHARED
            out.append(f"{t}: on {name}, {w[1]} tab")
    return "; ".join(out[:3]) + ("..." if len(out) > 3 else "")


def rare(op, f, terms):
    """The excluded term's card: where it is left out, Take off exclusion list, and Move to every effort when it is on
    the effort's own list (his card EX5). Returns the widgets, or [] when no term picked is excluded."""
    import exclusionlists as XL
    from . import acrdecide as DC
    s = op.session
    on = [t for t in terms if XL.where_left_out(t, s)]
    f.b_excl_off = f.b_move = None
    if not on:
        return []
    out = [D.label(where_line(s, on), "muted")]
    f.b_excl_off = D.button(TAKE_OFF, "ghost", lambda: DC.excl_off(op, f), "Back to deciding it: its row comes off the list")
    out.append(f.b_excl_off)
    if any((XL.where_left_out(t, s) or ("",))[0] == "effort" for t in on):
        f.b_move = D.button(MOVE, "ghost", lambda: DC.move_every(op, f),
                            "Off this effort's list and onto the shared Exclusion Lists, for every effort")
        out.append(f.b_move)
    return out
