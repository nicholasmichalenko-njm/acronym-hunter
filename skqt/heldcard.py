"""A held place on Decide (4.348.0, HP-A; acrdoubt.py says which places and why). His words, 2026-12-24 02:42 MT: "the issue
is knowing if all the found items for that acronym are accurate"; his cards: "Settle the sure, hold the doubtful", "Hold once
per document", "Keep both meanings". The Decision Card says why the place is held and has two answers in place of Add: Same
Meaning (Enter) and Keep Both. The Quick Bar has the same two. Author Review keeps the list's meaning, marks the term and
settles the place. Every other choice stays. Rules only (No AI); nothing leaves the PC."""
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QSizePolicy

import acrdoubt as DB
import diag
from . import cardtiles as CT, design as D

SAME, BOTH = "Same Meaning", "Keep Both"
PICK_FIRST = "pick or type the other meaning above first"
ON_LIST = "every meaning picked is on the list already"
NOT_ITS = "the meaning picked is not the one on the list; Keep Both adds it"


def of(op, terms):
    """The hold of the find a card is opening on, or None."""
    return DB.held(op.session, getattr(op, "key", None), terms[0]) if len(terms) == 1 else None


def prepare(op, f, terms):
    """Before the card is laid out: its hold, and the other meaning filled in beside the list's."""
    f.held, f.why_held, f.b_both = of(op, terms), None, None
    return f.held


def fill_in(f):
    """The meaning spelled out in the document, picked beside the list's (typed when the card has no row for it)."""
    other = f.held["other"] if f.held else ""
    if not other:
        return
    row = next((x["definition"] for x in f.all_means if DB.norm(x["definition"]) == DB.norm(other)), None)
    if row is None:
        f.typed.setText(other)
    elif row not in f.picked:
        f.picked.append(row)


def line(f, col):
    """Why it is held, on the card's own notes."""
    f.why_held = D.label(f.held["line"], None)
    f.why_held.setStyleSheet(f"color:{D.tokens()['warn']}"); f.why_held.setToolTip(f.held["tip"])
    col.addWidget(f.why_held)


def buttons(op, f, row):
    """Keep Both beside the main button (Same Meaning)."""
    f.b_both = D.button(BOTH, "secondary", lambda: answer(op, f, "both"))
    f.b_both.setFixedHeight(CT.TILE_H); f.b_both.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
    row.addWidget(f.b_both, 1)


def _picked(f):
    """(the list's meanings picked, the first one picked or typed that is not on the list)."""
    from . import decidecard as DD
    mine = DB.listed(DB._definition(f.op.session, f.terms[0]))
    got = [m for m in DD.picked_text(f).split("; ") if m]
    known = {DB.norm(m) for m in mine}
    return mine, [m for m in got if DB.norm(m) in known], next((m for m in got if DB.norm(m) not in known), "")


def same(f):
    """The list's meaning Same Meaning settles the document under; "" while another meaning alone is picked."""
    mine, on, other = _picked(f)
    if f.chose and other and not on:
        return ""
    return on[0] if f.chose and len(on) == 1 else mine[0]


def other(f):
    """The meaning Keep Both adds, or ""."""
    return _picked(f)[2] or f.held["other"]


def words(f):
    """The two buttons and their hovers follow the meanings picked (decidecard.relabel)."""
    t, m, o = f.terms[0], same(f), other(f)
    f.main.setText(SAME)
    f.main.setEnabled(bool(m))
    f.main.setToolTip(f"{t} is {m} here too. This settles " + ("this place" if f.held["id"] else "the whole document")
                      if m else f"{SAME}: {NOT_ITS}")
    f.b_both.setEnabled(bool(o))
    f.b_both.setToolTip(f"Adds {o} to {t} in the effort list and settles " + ("this place" if f.held["id"] else "the whole document")
                        if o else f"{BOTH}: {ON_LIST if f.held['listed'] and f.chose else PICK_FIRST}")


def answer(op, f, use):
    """Same Meaning or Keep Both: one line with Undo, then the next find."""
    t, mean = f.terms[0], same(f) if use == "same" else other(f)
    undo = DB.answer(op.session, op.key, t, use, mean) if mean else None
    if undo is None:
        return None
    if use == "same":
        diag.activity("acronym_held_same")
    else:
        diag.activity("acronym_held_both")
    where = "at this place" if f.held["id"] else "in this document"
    return op.decided("", undo=undo, line=f"{t} is {mean} {where}." if use == "same"
                      else f"{t}: {mean} added to its meanings in the effort list. It is the one used {where}.")


def review(op, f):
    """Author Review: the list's meaning stays, the term is marked for its author, the place is settled."""
    import acrreview as AR
    s, t = op.session, f.terms[0]
    ws = __import__("skqt.programdocpick", fromlist=["x"]).ws_of(op.page.host)
    undo = DB.answer(s, op.key, t, "same")
    if undo is None:
        return None
    AR.mark(ws, t, DB._definition(s, t), (s.results.get(t) or {}).get("locations") or [])
    diag.activity("acronym_held_review")
    return op.decided("", undo=lambda: (AR.clear(ws, t), undo()), line=f"{t} stays on the effort list as it is, marked Author review.")


# ------------------------------------------------------------------ the Quick Bar
def bar_buttons(q, make):
    """Same Meaning and Keep Both on the Quick Bar, first; shown only at a held place. make: quickbar's own button."""
    q.held = {"same": make("same", SAME, "add"), "both": make("both", BOTH, "change")}
    q.held["same"].setIcon(QIcon())                        # nothing is added: no plus


def bar_press(op, f, use):
    """Keep Both with no meaning filled in opens the card, where it is picked."""
    if use == "both" and not other(f):
        return __import__("skqt.cardmin", fromlist=["x"]).peek(op)
    b = f.main if use == "same" else f.b_both
    return b.click() if b.isEnabled() else None


def bar_fill(q, f):
    """The bar's two buttons and line at this find. True when it is a held place."""
    on = getattr(f, "held", None) is not None
    for b in q.held.values():
        b.setVisible(on)
    if on:
        q.held["same"].setEnabled(f.main.isEnabled()); q.held["same"].setToolTip(f.main.toolTip())
        q.held["both"].setEnabled(True)
        q.held["both"].setToolTip(f.b_both.toolTip() if f.b_both.isEnabled() else "Opens the Decision Card to pick the other meaning")
        q.line = f"{f.terms[0]}: {f.held['line'][:1].lower()}{f.held['line'][1:]}"
    return on
