"""Ideas on the outline (4.89.0, step S6 of claude/stationkeeper-shred-structure-and-customer-facts-direction-2026-11-24.md;
4.363.0, LU-4: the idea tray is gone and an idea is a note, ideanotes.py). What stays here is what the outline keeps of an
idea, so a heading made from one, and the writing notes put on one before 4.363.0, print as they always did.

An idea is kept in the matrix's setup under "ideas" (so Undo keeps it): {"id", "title", "note", "tag", "on"}, with "src",
"ref", "file" and "page" when it came from a customer's piece, and "nid" when a note made it. Where it went is kept on the
outline's own heading (compliance.OUTLINE_EXTRA): "idea" (what a heading was made from) and "ideas" (its writing notes),
so a heading renumbered, moved or renamed keeps them. "kp:<excerpt id>" among them is a key point captured in Shred. A
heading made from an idea says where it came from ("Inspired by L.3.2") in the setup and the author's packet.
Rules only (No AI); nothing leaves the PC. Standard library only."""
import datetime

import setupdoc as SD


def store(M):
    return SD.setup_of(M).setdefault("ideas", [])


def own(M, cid):
    return next((c for c in store(M) if c.get("id") == cid), None)


def placed_in(M, cid):
    """The outline headings an idea went to: made into, or a writing note of."""
    import compliance as C
    return [C.outline_label(o) for o in (getattr(M, "outline", None) or [])
            if o.get("idea") == cid or cid in (o.get("ideas") or [])]


def make_heading(M, title, note="", ref="", nid="", after=None):
    """A heading of our outline after the one named (at the end when there is none), which keeps what it was made from.
    Returns (its label, the idea's id), or None."""
    import outline_ops as O
    title = " ".join((title or "").split())[:160]
    lab = O.add(M, title, after=after if after and O.index_of(M, after) >= 0 else None) if title else None
    if not lab:
        return None
    S = SD.setup_of(M)
    S["ideas_n"] = int(S.get("ideas_n") or 0) + 1
    c = {"id": f"i{S['ideas_n']}", "title": title, "note": (note or "").strip()[:2000], "tag": "Theme",
         "on": datetime.date.today().isoformat(), "nid": nid}
    if ref:
        c["ref"] = ref
    store(M).append(c)
    M.outline[O.index_of(M, lab)]["idea"] = c["id"]
    M.pending = True
    return lab, c["id"]


# ------------------------------------------------------------------ what the setup and the packets say
def _text(M, xs, cid):
    """(title, note, source) of an idea by its id, for the setup; key points from the excerpts given."""
    if cid.startswith("kp:"):
        import excerpts as EX
        x = next((x for x in xs or [] if x.get("id") == cid[3:]), None)
        return (EX.text_of(x), x.get("note", ""), EX.where_of(x)) if x else None
    c = own(M, cid)
    if c is None:
        return None
    return c.get("title", ""), c.get("note", ""), (c.get("ref") or "") + (f", p. {c['page']}" if c.get("page") else "")


def setup_lines(M, o, xs=None):
    """The lines a heading of the setup gets from its ideas: [(text, kind)]; kind "note" for where the heading came
    from, "pm" for a writing note."""
    out = []
    got = _text(M, xs, o["idea"]) if o.get("idea") else None
    if got:
        out.append(("Inspired by: " + (got[2] or got[0]), "note"))
    for cid in o.get("ideas") or []:
        got = _text(M, xs, cid)
        if got:
            out.append(("Idea: " + got[0] + (f". {got[1]}" if got[1] else "") + (f" ({got[2]})" if got[2] else ""), "pm"))
    return out


def packet_rows(M, label, xs=None):
    """The writing notes of a heading for its author's kickoff packet: [{"text", "note", "where"}]."""
    import outline_ops as O
    i = O.index_of(M, label)
    if i < 0:
        return []
    o = M.outline[i]
    rows = []
    for cid in ([o["idea"]] if o.get("idea") else []) + list(o.get("ideas") or []):
        got = _text(M, xs, cid)
        if got:
            rows.append({"text": got[0], "note": got[1], "where": got[2]})
    return rows
