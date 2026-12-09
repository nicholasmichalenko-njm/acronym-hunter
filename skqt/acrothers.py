"""Acronyms > The list: every other meaning we know for the selected term, in grey, as suggestions (4.127.0).

His words, 2026-12-06 07:46 MT: "sometimes an acronym can have several meanings so all potential meanings should show as
suggestions." Each line says where the meaning comes from; Use this makes it the list's definition. Nothing is taken
or added to a database on its own. Rules only (No AI); nothing leaves the PC."""
import html

from PySide6.QtCore import Qt

import acrmeanings as MN
from . import design as D
from . import acrmeanedit as ME


def pick(mine, xs, k):
    """Use this (k a number) is that meaning; Keep both ("both" and a number; 4.167.5, his words 2026-12-08: "Efforts will
    sometimes have multiple definitions for the same acronym") adds it to the row's meaning: "ours; theirs"."""
    k = str(k)
    if k.startswith("both"):
        mine = " ".join(str(mine or "").split())
        x = xs[int(k[4:])]["definition"]
        return f"{mine}; {x}" if mine and not mine.startswith("[") else x
    return xs[int(k)]["definition"]


def panel(page, term):
    """A label for the side of The list, or None when nothing else is known for the term."""
    s = page.session
    L = page.L
    if s is None or L is None or term not in L.rows:
        return None
    xs = MN.others(s, term, L.rows[term].get("Definition", ""))
    if not xs:
        return None
    lines = [f"<b>Other meanings we know for {html.escape(term)}</b> "
             f"<span style='color:gray'>(suggestions: none is taken or added to a database on its own)</span>"]
    for i, x in enumerate(xs):                           # 4.151.0 (CL1): the customer's list in its color, by name
        tone, src = (D.tokens()["cust"], x["why"]) if x.get("customer") else ("gray", MN.words(x["source"]))
        lines.append(f"<span style='color:{tone}'>{html.escape(x['definition'])} &nbsp;({html.escape(src)})"
                     f"</span> &nbsp;<a href='{i}'>Use this</a> &nbsp;<a href='both{i}'>Keep both</a>"
                     + (f" &nbsp;<a href='edit{i}'>Edit</a>" if ME.editable(x) else ""))   # 4.168.3 (ME1): correct it in my database
    lab = D.label("<br>".join(lines), None)
    lab.setTextFormat(Qt.RichText)
    lab.setTextInteractionFlags(Qt.TextBrowserInteraction)
    lab.linkActivated.connect(lambda k: ME.correct(page, term, xs[int(k[4:])]["definition"]) if str(k).startswith("edit")
                              else page.edit_definition(text=pick(L.rows[term].get("Definition", ""), xs, k), term=term))
    lab.meanings = xs
    return lab
