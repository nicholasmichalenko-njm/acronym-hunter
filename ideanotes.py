"""The idea tray's ideas are notes now (4.363.0, LU-4 of claude/stationkeeper-little-used-features-direction.md, his card
"Yes, all three").

carry(rec, M, who, config_dir)       each idea of ours on no heading becomes a note once: its title, its words, where they
                                     came from, and its tag as a topic. One not yet placed waits under To Sort; a parked one
                                     is a kept note. An idea on a heading stays there and prints as before. Nothing is taken
                                     out of the matrix: the record's "ideas_noted" says which are notes. Returns how many
from_piece(rec, M, it, who, config_dir)   a note with the customer's words and where they came from
came_from(n)                         "L.3.2, p. 4" for a note made from a customer's piece, else ""
heading(rec, M, nid, title, after, who)   New Heading: a heading of our outline from the note, after the heading named (at the
                                     end when none is). Returns its label. The caller takes the Undo step
sends(rec), put_back(rec, state)     what Undo puts back in the record with the outline: the headings made from notes, and
                                     which section each send went to
Rules only (No AI); no Qt; nothing leaves the PC."""
import ideas as I
import noteslist as NB
import notesend as NS
import sendto as ST

DONE = "ideas_noted"


def _where(c):
    return ", ".join(x for x in (c.get("ref") or "", f"p. {c['page']}" if c.get("page") else "") if x)


def _text(words, where, file=""):
    src = ", ".join(x for x in (where, file) if x)
    return words.strip() + (f"\n(From {src})" if src else "")


def _key(M, c):
    """One idea of one matrix, for good: its number is used again in another matrix of the effort."""
    import os
    return f"{os.path.basename(getattr(M, 'path', '') or '')}|{c.get('id')}"


def carry(rec, M, who=None, config_dir=None):
    import notetopics as NT
    done = rec.data.setdefault(DONE, [])
    n = 0
    for c in list(I.store(M)):
        k = _key(M, c)
        if k in done or c.get("nid") or I.placed_in(M, c.get("id")):
            continue
        it = next((x for x in M.items if c.get("src") and x.get("id") == c["src"]), None)
        words = "\n".join(x for x in ((it or {}).get("text") or c.get("title") or "", c.get("note") or "") if x.strip())
        about = {"on": "requirement", "on_id": c["src"], "label": _where(c)} if c.get("src") else {}
        if NB.add(rec, _text(words, _where(c), c.get("file", "")), name=c.get("title") or "", topics=NT.named(rec, c.get("tag") or "", config_dir),
                  who=who, sort=not c.get("parked"), config_dir=config_dir, **about) is None:
            continue
        done.append(k); n += 1
    if n:
        rec.save()
    return n


def from_piece(rec, M, it, who=None, config_dir=None):
    import custstruct as CS
    where = _where({"ref": CS.ref_of(M, it), "page": it.get("page")})
    return NB.add(rec, _text(it.get("text", ""), where, it.get("file", "")), who=who, config_dir=config_dir,
                  on="requirement", on_id=it.get("id", ""), label=where)


def came_from(n):
    return n.get("label") or "" if n.get("on") == "requirement" and n.get("label") != n.get("on_id") else ""


def heading(rec, M, nid, title, after="", who=None):
    """The heading keeps where it came from, as one made from an idea always did (ideas.setup_lines)."""
    n = NB.get(rec, nid)
    if n is None or not " ".join((title or "").split()):
        return None
    got = I.make_heading(M, title, n["text"] if n["text"].strip() != title.strip() else "", came_from(n), nid, after)
    if got is None:
        return None
    rec.load()                                             # the outline's new numbers were written to it (outline_ops.HOOKS)
    NS.to_heading(rec, NB.get(rec, nid), got[0], got[1], who)
    return got[0]


def _placed(rec):
    return [e for e in ST.items(rec) if e["place"].get("kind") in (ST.SECTION, NS.HEADING)]


def sends(rec):
    return [{"id": e["id"], "place": dict(e["place"]), "entry": dict(e) if e["place"].get("kind") == NS.HEADING else None} for e in _placed(rec)]


def put_back(rec, state):
    was = {x["id"]: x for x in state or []}
    now = {e["id"]: e for e in _placed(rec)}
    gone = [e for i, e in now.items() if i not in was and e["place"].get("kind") == NS.HEADING]
    for e in gone:                                         # the heading goes, and the note waits again if it did
        rec.data[ST.KEY] = [x for x in rec.data[ST.KEY] if x is not e]
        n = NB.get(rec, e["from"].get("id"))
        if n is not None and e.get("waited") and not NS.of_note(rec, n["id"]):
            n["sort"] = True
    moved = [e for i, e in now.items() if i in was and e["place"] != was[i]["place"]]
    for e in moved:
        e["place"] = dict(was[e["id"]]["place"])
    if gone or moved:
        rec.save()
    return len(gone) + len(moved)
