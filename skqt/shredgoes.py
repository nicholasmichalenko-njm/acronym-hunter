"""Goes with in Shred's menu (4.128.0; step SM3 of claude/stationkeeper-shred-one-menu-direction.md, section 3). The
supporting text selected goes with a lead: the menu names the lead before anything is changed ("Goes with: L.3.2,
0012: ..."), Enter takes it, or another lead above is picked from the lines under it. Several pieces selected go with
the one lead together. An Evaluation Criterion (M) just marked is offered the instruction (L) above it the same way
(decision 172); Esc leaves it a criterion on its own. Goes with pressed on pieces that already go with a lead takes
them off it (the menu's toggle). The rules are goeswith.py. Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel

import diag
import goeswith as GW


def _M(page):
    return page.R.M if getattr(page, "R", None) is not None else None


def asking(page, rows):
    a = getattr(page, "_goes_ask", None)
    return a if a and rows and a["ids"] == [it["id"] for it in rows] else None


def start(page, rows=None, m_only=False):
    """Goes with pressed (or an M just marked, m_only): the question opens under the option; with the pieces already
    going with a lead, they are taken off it. Returns "ask", "off", or None (no lead above to go with)."""
    M = _M(page)
    rows = rows if rows is not None else (page.selected() if M is not None and page.cx is None else [])
    if not rows or M is None:
        return None
    if not m_only and GW.goes(M, rows):
        n = GW.detach(page.R, rows)
        diag.activity("shred_goes_off", n=n)
        page.after(f"{_who(rows)}: no longer goes with a requirement")
        return "off"
    cands = GW.offer(M, rows, last=getattr(page.R, "last_req", None))
    if m_only:
        cands = [x for x in cands if GW.is_l(x)]
    if not cands:
        if not m_only:
            page.host.status("There is no requirement above this piece to go with. Mark its lead first: "
                             "Response Instruction (L), Evaluation Criterion (M) or Work Requirement.")
        return None
    page._goes_ask = {"ids": [it["id"] for it in rows], "cands": [x["id"] for x in cands], "m": bool(m_only)}
    return "ask"


def take(page, lead_id=None):
    """The lead named (the first offered, by default) is taken: the pieces go with it."""
    a = getattr(page, "_goes_ask", None)
    M = _M(page)
    if not a or M is None:
        return None
    lead_id = lead_id or a["cands"][0]
    rows = [x for x in (page.R.item(i) for i in a["ids"]) if x is not None]
    n = GW.attach(page.R, rows, lead_id)
    page._goes_ask = None
    lead = page.R.item(lead_id)
    diag.activity("shred_goes_with", n=n)
    page.after(f"{_who(rows)}: goes with {GW.describe(M, lead)}" if n else "Nothing changed")
    SM = __import__("skqt.shredmenu", fromlist=["x"])
    if SM.active(page):
        SM.refresh(page)                                     # 4.356.0 (D58 1): the question goes once it is answered
    page.view.setFocus()
    return n


def _who(rows):
    return rows[0]["id"] if len(rows) == 1 else f"{len(rows)} pieces"


def buttons(page, f, col):
    """The question under Goes with: the lead offered, Take it (Enter), the other leads above, and Cancel (Esc)."""
    SM = __import__("skqt.shredmenu", fromlist=["x"])
    a = page._goes_ask
    M = _M(page)
    first = page.R.item(a["cands"][0])
    head = "This criterion goes with the instruction above?" if a.get("m") else "Goes with:"
    lab = QLabel(f"{head}\n{GW.describe(M, first)}"); lab.setWordWrap(True)
    col.addWidget(lab)
    f.goes_lbl = lab
    f.goes_take = SM._btn("Take it", "The selected pieces go with this requirement", lambda: take(page), lead=True)
    col.addWidget(f.goes_take)
    f.goes_other = []
    others = [page.R.item(i) for i in a["cands"][1:]]
    if others:
        col.addWidget(QLabel("Or with:"))
    for x in others:
        if x is None:
            continue
        says = GW.describe(M, x)
        b = SM._btn(says, "The selected pieces go with this requirement instead: " + says, lambda _c=False, i=x["id"]: take(page, i))
        # 4.356.0 (E30): a button does not wrap, and a long one pushed the menu past its width
        b.setText(b.fontMetrics().elidedText(b.text(), Qt.ElideRight, SM.WIDTH - 100))
        col.addWidget(b); f.goes_other.append(b)
    f.goes_pick = SM._btn("Pick up and place it", "For a requirement not on screen or in another document: click it next",
                          lambda: __import__("skqt.shredlinks", fromlist=["x"]).pick_up(page, [x for x in (page.R.item(i) for i in a["ids"]) if x]))
    col.addWidget(f.goes_pick)
    f.goes_cancel = SM._btn("Leave it on its own" if a.get("m") else "Cancel", "", lambda: SM.escape(page))
    col.addWidget(f.goes_cancel)


def top_line(page, rows):
    """For the top of the menu: what the one selected piece goes with, or what goes with it ("" for nothing)."""
    M = _M(page)
    if M is None or len(rows) != 1:
        return ""
    it = rows[0]
    lead = GW.lead_of(M, it)
    if lead is not None:
        return f"Goes with: {lead['id']}"
    w = GW.with_it(M, it) if GW.is_lead(it) else []
    return f"With it: {len(w)} piece" + ("s" if len(w) != 1 else "") if w else ""
