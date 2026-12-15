"""The parts of a find under Add to effort list (4.188.1; his words, 2026-12-15: "have the parts underneath that button where
someone could just add the full find to the effort list, select part, or split the finds into multiple items to add to the
list. For example FAT/OAT could be one entry and FAT and OAT could be two more entries for the list"; his card: "Tick boxes
under Add"). The whole find ticked, each piece (split at / and -) unticked, and Pick letters... for any other part (the
old Keep part). Add adds every ticked one; with the whole unticked, the find is tied to its first piece (acrkeep.keep) and
is not offered again. One Undo takes it all back. Rules only (No AI); nothing leaves the PC."""
from PySide6.QtWidgets import QCheckBox

import acrkeep as KP
import acrpages as AG
import diag
from . import design as D

PICK = "Pick letters..."


def build(op, f, col, t):
    """Under Add, for one find: the boxes when it has pieces, and Pick letters... when a part can be kept."""
    from .adaptive import FlowLayout
    from . import acrkeepbar as KB
    s = op.session
    f.parts, f.whole_box = {}, None
    pieces = KP.split_pieces(t)
    can = KP.can_keep(t) and AG.state_of(s.results.get(t) or {}) == "decide"
    if not pieces and not can:
        return None
    row = FlowLayout(); row.setSpacing(8)
    small = f"font-size:{D.TYPE['small']}pt"
    if pieces:
        f.whole_box = QCheckBox(t); f.whole_box.setChecked(True); f.whole_box.setStyleSheet(small)
        f.whole_box.setToolTip("Add the find as it is written")
        row.addWidget(f.whole_box)
        for p in pieces:
            c = QCheckBox(p); c.setStyleSheet(small); c.setToolTip(f"Also add {p} as its own term")
            row.addWidget(c); f.parts[p] = c
        for c in [f.whole_box] + list(f.parts.values()):
            c.toggled.connect(lambda _on: __import__("skqt.decidecard", fromlist=["x"]).relabel(f))
    f.b_keep = D.button(KB.PART, "ghost", lambda: KB.open_pieces(op, f, t),
                        "Only a part of what was read is the term: pick its letters and numbers, or type it")
    f.b_keep.setStyleSheet(small); f.b_keep.setVisible(can)
    if can:
        f.keys["K"] = f.b_keep.click                       # the key still opens it (4.187.12: no key in the words)
    row.addWidget(f.b_keep)
    col.addLayout(row)
    return row


def ticked(f):
    """(the whole ticked, the pieces ticked) on a card with boxes; (True, []) otherwise."""
    if getattr(f, "whole_box", None) is None:
        return True, []
    return f.whole_box.isChecked(), [p for p, c in f.parts.items() if c.isChecked()]


def count(f):
    whole, parts = ticked(f)
    return int(whole) + len(parts)


def add(op, f):
    """Add to effort list: the whole as before when no piece is ticked; else every ticked one, with one Undo."""
    from . import acrdecide as DC, acrselbar as SB
    whole, parts = ticked(f)
    if not parts:
        return DC.press(op, f, "add") if whole else ""
    import acrmore as AM
    s, t = op.session, f.terms[0]
    was = AG.before(s, [t] + parts)
    typ = SB.chosen_type(f)
    new = [p for p in parts if p not in s.results]       # added here: Undo takes them out of the finds too
    for p in parts:
        AM.add_manual(s, p, document=getattr(op, "key", "") or "", to=("results", "list"))
    back_keep = None
    if whole:
        if typ:
            AG.set_type(s, [t], typ)
        s.add([t], SB.definition_of(f))
    else:
        _tied, back_keep = KP.keep(s, t, parts[0])
    s.save()
    diag.activity("acronym_page_added_parts", n=len(parts))
    words = ", ".join(([t] if whole else []) + parts)
    line = f"{words} added to the effort list." + ("" if whole else f" {t} is tied to {parts[0]} and not offered again.")

    def back():
        if back_keep is not None:
            back_keep()
        AG.undo_not_term(s, was)
        for p in new:
            s.results.pop(p, None)
            (getattr(s, "manual_items", None) or {}).pop(p, None)
        s.save()
    return op.decided("", undo=back, line=line)
