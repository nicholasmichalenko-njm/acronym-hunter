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
