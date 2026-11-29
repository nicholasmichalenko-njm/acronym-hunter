"""The idea tray (4.89.0; Nicholas 2026-11-24, claude/stationkeeper-shred-structure-and-customer-facts-direction-2026-11-24.md,
step S6): a scratch pad on the Outline page where our outline can grow organically. In his words: "Maybe there is a
way to save text or scratch pad on the response structure page where we can either select text from the customer docs,
or type in ideas or just build it organically?"

A card has a short title, an optional note, its source and a tag (Theme, Requirement, Graphic idea, Question, To mark).
Every card fills something (his rule of 15:56): dropped between headings it becomes a heading of our outline; dropped
on a heading it is a writing note for that section, printed in the setup and the author's kickoff packet with its
source. A heading made from a card says where it came from ("Inspired by L.3.2") in the setup.

Three kinds of card:
- our own ("i1", ...), typed, sent from Shred (Send to idea tray, K), or added from the evaluation factors or the
  customer headings marked in Shred; kept in the matrix's setup under "ideas" (so Undo keeps them);
- "kp:<excerpt id>": a key point captured before 4.89.0 (the Key point capture), shown as a Theme card. It is the key
  point itself, not a copy: it still fills the matrix's Key points column, and placing it in a section puts the key
  point there (excerpts.place), as before;
- "tm:<piece id>": a piece sent with Send to Outline (4.74.0) that is not marked yet. It is marked on Outline > From the
  customer's document (decisions 165, 166), never dropped as a heading, and leaves the tray once marked.

Where a card went is kept on the outline's own heading (compliance.OUTLINE_EXTRA): "idea" (the card a heading was made
from) and "ideas" (cards that are its writing notes), so a heading renumbered, moved or renamed keeps them, and a
heading taken out lets its cards go back to Not yet placed. Parked cards are counted apart. Rules only (No AI); nothing
leaves the PC. Standard library only."""
import datetime

import setupdoc as SD

TAGS = ("Theme", "Requirement", "Graphic idea", "Question", "To mark")
OWN_TAGS = TAGS[:4]                        # To mark belongs to the pieces sent with Send to Outline
NOT_PLACED, PLACED, PARKED = "Not yet placed", "Placed", "Parked"
STATUS_ORDER = {NOT_PLACED: 0, PARKED: 1, PLACED: 2}


def store(M):
    return SD.setup_of(M).setdefault("ideas", [])


def _parked(M):
    return SD.setup_of(M).setdefault("ideas_parked", [])


def _short(text, n=10):
    words = " ".join((text or "").split()).split(" ")
    return " ".join(words[:n]) + (" ..." if len(words) > n else "")


def own(M, cid):
    return next((c for c in store(M) if c.get("id") == cid), None)


def for_piece(M, iid):
    """Our own card sent from this piece, or None."""
    return next((c for c in store(M) if iid and c.get("src") == iid), None)


def add(M, title, note="", tag="Theme", it=None, ref="", fac=""):
    """A card of our own. it: the customer's piece it was sent from (its reference is kept, as printed)."""
    import custstruct as CS
    S = SD.setup_of(M)
    n = int(S.get("ideas_n") or 0) + 1
    S["ideas_n"] = n
    c = {"id": f"i{n}", "title": " ".join((title or "").split())[:160] or "Idea", "note": (note or "").strip()[:2000],
         "tag": tag if tag in OWN_TAGS else "Theme", "on": datetime.date.today().isoformat()}
    if it is not None:
        c.update(src=it.get("id", ""), ref=CS.ref_of(M, it), file=it.get("file", ""), page=str(it.get("page", "") or ""))
    elif ref:
        c["ref"] = ref
    if fac:
        c["fac"] = fac
    store(M).append(c)
    M.pending = True
    return c


def from_piece(M, it):
    """Send to idea tray: a card from the customer's piece, its first words as the title, tagged Requirement."""
    c = add(M, _short(it.get("text", "")), tag="Requirement", it=it)
    M.log(it.get("id", ""), "sent to the idea tray")
    return c


def edit(M, cid, title=None, note=None, tag=None):
    c = own(M, cid)
    if c is None:
        return False
    if title is not None and " ".join(title.split()):
        c["title"] = " ".join(title.split())[:160]
    if note is not None:
        c["note"] = note.strip()[:2000]
    if tag in OWN_TAGS:
        c["tag"] = tag
    M.pending = True
    return True


def remove(M, cid):
    """Take one of our own cards away, and out of the outline (a heading made from it stays)."""
    c = own(M, cid)
    if c is None:
        return False
    store(M).remove(c)
    unplace(M, None, cid)
    M.pending = True
    return True


def park(M, cid, on=True):
    if cid.startswith(("kp:", "tm:")):
        cur = [x for x in _parked(M) if x != cid]
        if on:
            cur.append(cid)
        SD.setup_of(M)["ideas_parked"] = cur
    else:
        c = own(M, cid)
        if c is None:
            return False
        c["parked"] = bool(on)
    M.pending = True
    return True


# ------------------------------------------------------------------ the cards
def _keypoints(rec):
    if rec is None:
        return []
    import excerpts as EX
    return EX.excerpts(rec, "keypoint")


def cards(M, rec=None):
    """Every card, as shown: {"id", "kind" (own, kp, tm), "title", "note", "tag", "source", "status", "labels"}.
    Not yet placed first, then Parked, then Placed; within each, in the order they came."""
    import custstruct as CS
    import excerpts as EX
    import structmark as SMK
    out = []
    parked = set(_parked(M))
    for c in store(M):
        src = (c.get("ref") or "") + (f", p. {c['page']}" if c.get("page") else "")
        out.append({"id": c["id"], "kind": "own", "title": c.get("title", ""), "note": c.get("note", ""), "tag": c.get("tag", "Theme"),
                    "source": src or ("Evaluation factor" if c.get("fac") else "Typed"), "parked": bool(c.get("parked"))})
    for x in _keypoints(rec):
        out.append({"id": "kp:" + x["id"], "kind": "kp", "title": _short(EX.text_of(x), 12), "note": x.get("note", ""),
                    "tag": "Theme", "source": "Key point, " + (EX.where_of(x) or "captured"), "parked": "kp:" + x["id"] in parked,
                    "sections": list(x.get("sections") or [])})
    marked = SMK.marks(M)
    for it in CS.sent(M):
        if it.get("id") in marked:
            continue
        out.append({"id": "tm:" + it["id"], "kind": "tm", "title": _short(it.get("text", ""), 12), "note": "", "tag": "To mark",
                    "source": CS.ref_of(M, it) or it.get("file", ""), "parked": "tm:" + it["id"] in parked})
    for c in out:
        c["labels"] = placed_in(M, c["id"]) + [s for s in c.pop("sections", []) if s not in placed_in(M, c["id"])]
        c["status"] = PLACED if c["labels"] else PARKED if c["parked"] else NOT_PLACED
    order = {c["id"]: n for n, c in enumerate(out)}
    return sorted(out, key=lambda c: (STATUS_ORDER[c["status"]], order[c["id"]]))


def card(M, rec, cid):
    return next((c for c in cards(M, rec) if c["id"] == cid), None)


def counts(M, rec=None):
    got = {NOT_PLACED: 0, PLACED: 0, PARKED: 0}
    for c in cards(M, rec):
        got[c["status"]] += 1
    return got


def placed_in(M, cid):
    """The outline headings a card went to: made into, or a writing note of."""
    import compliance as C
    return [C.outline_label(o) for o in (getattr(M, "outline", None) or [])
            if o.get("idea") == cid or cid in (o.get("ideas") or [])]


# ------------------------------------------------------------------ growing the outline
def make_heading(M, cids, target=None, where="after", title=None, parent=None):
    """A heading of our outline from one card or a group of them: the first is what the heading was made from, the rest
    are its writing notes. target: the heading to put it after (or before); none: under parent, else at the end.
    Returns the new heading's label, or None."""
    import outline_ops as O
    cids = [c for c in cids if not c.startswith("tm:")]
    if not cids:
        return None
    first = own(M, cids[0])
    if title is None:
        title = first.get("title") if first is not None else None
    if title is None:
        return None
    if target and O.index_of(M, target) >= 0:
        lab = O.add(M, title, after=target)
        if lab and where == "before":
            lab = O.move(M, lab, -1) or lab
    else:
        lab = O.add(M, title, parent=parent) if parent and O.index_of(M, parent) >= 0 else O.add(M, title)
    if not lab:
        return None
    for cid in cids:
        unplace(M, None, cid)
    o = M.outline[O.index_of(M, lab)]
    o["idea"] = cids[0]
    if cids[1:]:
        o["ideas"] = list(cids[1:])
    M.pending = True
    return lab


def attach(M, rec, cid, label):
    """A card as a writing note of a heading. A key point is put in that section, as a capture placed there is."""
    import outline_ops as O
    i = O.index_of(M, label)
    if i < 0 or cid.startswith("tm:"):
        return False
    if cid.startswith("kp:"):
        import excerpts as EX
        return bool(rec is not None and EX.place(rec, {cid[3:]}, label))
    o = M.outline[i]
    if cid in (o.get("ideas") or []) or o.get("idea") == cid:
        return False
    o["ideas"] = list(o.get("ideas") or []) + [cid]
    M.pending = True
    return True


def unplace(M, rec, cid):
    """Back to the tray: off every heading's notes. A heading made from it stays (deletes nothing) and forgets it.
    Returns how many places it left."""
    n = 0
    for o in getattr(M, "outline", None) or []:
        if cid in (o.get("ideas") or []):
            o["ideas"] = [x for x in o["ideas"] if x != cid]
            if not o["ideas"]:
                o.pop("ideas")
            n += 1
        if o.get("idea") == cid:
            o.pop("idea")
            n += 1
    if cid.startswith("kp:") and rec is not None:
        import excerpts as EX
        x = EX.get(rec, cid[3:])
        for lab in list((x or {}).get("sections") or []):
            n += EX.place(rec, {cid[3:]}, lab, on=False)
    if n:
        M.pending = True
    return n


# ------------------------------------------------------------------ cards in one step
def add_factors(M, rec):
    """A card for each evaluation factor and subfactor not in the tray yet. Returns how many were added."""
    import custfocus as F
    have = {c.get("fac") for c in store(M) if c.get("fac")}
    n = 0
    for f in (F.factors(rec) if rec is not None else []):
        if f.get("id") and f["id"] not in have and f.get("name"):
            add(M, f["name"], tag="Requirement", ref="Subfactor" if f.get("parent") else "Evaluation factor", fac=f["id"])
            n += 1
    return n


def add_heads(M):
    """A card for each customer heading marked in Shred (the Customer Doc Structure) not in the tray yet."""
    import custstruct as CS
    have = {c.get("src") for c in store(M) if c.get("src")}
    by = {it.get("id"): it for it in M.items}
    n = 0
    for h in CS.tree(M):
        it = by.get(h["id"]) or CS.by_id(M, h["id"])              # 4.90.0: a heading line is not a piece
        if it is not None and h["id"] not in have:
            hh = CS.heads(M).get(h["id"]) or {}
            add(M, hh.get("title") or h["label"], tag="Requirement", it=it)
            n += 1
    return n


# ------------------------------------------------------------------ what the setup and the packets say
def _text(M, xs, cid):
    """(title, note, source) of a card by its id, for the setup; key points from the excerpts given."""
    if cid.startswith("kp:"):
        import excerpts as EX
        x = next((x for x in xs or [] if x.get("id") == cid[3:]), None)
        return (EX.text_of(x), x.get("note", ""), EX.where_of(x)) if x else None
    c = own(M, cid)
    if c is None:
        return None
    return c.get("title", ""), c.get("note", ""), (c.get("ref") or "") + (f", p. {c['page']}" if c.get("page") else "")


def setup_lines(M, o, xs=None):
    """The lines a heading of the setup gets from the tray: [(text, kind)]; kind "note" for where the heading came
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
