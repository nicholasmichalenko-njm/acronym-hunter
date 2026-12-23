"""Not Marked Yet (4.306.0; step SF-4 of claude/stationkeeper-shred-one-menu-direction.md, "Shred feeds the matrix and the
formatting"; his card answer of 2026-12-22, "A Not Marked Yet count you can step"): the sentences of a document that say
shall, must, should or will and carry no mark of any kind. Each is marked, or said to be Not a Requirement, which is
kept on the piece (the setup's comp_marks, as Not needed was) and can be taken back. It is a count, never a gate: a
document can be ticked done with some left. Rules only (No AI); nothing leaves the PC. Standard library only."""
import re

import compmark as CM
import custstruct as CS
import delivmark as DM
import keydatemark as KM

OBLIGES = re.compile(r"\b(?:shall|must|should|will)\b", re.I)
NO_MARK = {"task", "tquestion", "note", "question"}          # asked or noted about a piece: it is still to be marked


def obliges(it):
    return it.get("type") != "Heading" and bool(OBLIGES.search(it.get("text") or ""))


def is_not(M, it):
    """Said to be Not a Requirement."""
    return CM.state(M, it) == CM.NOT_NEEDED


def marked(M, it, rec=None, page_marks=None):
    """Whether anybody (or anything he accepted) has dealt with the piece: a mark, a decision, a capture, a lead."""
    return bool(CM.kinds_of(it) or it.get("decision") or it.get("goes_with") or CM.state(M, it) or CS.is_head(M, it)
                or KM.of_piece(M, it) is not None or (rec is not None and DM.of_piece(rec, it) is not None)
                or set((page_marks or {}).get(it.get("id")) or ()) - NO_MARK)


def left(M, file, rec=None, page_marks=None):
    """The document's sentences still to mark, in its order."""
    return [it for it in M.items if it.get("file") == file and obliges(it) and not marked(M, it, rec, page_marks)]


def step(rows, ids, at=""):
    """The next of rows after the piece `at` in the page's order (ids), around to the first. "" when none is left."""
    have = {it["id"] for it in rows}
    order = [i for i in ids if i in have]
    if not order:
        return ""
    if at in ids:
        k = ids.index(at)
        return next((i for i in ids[k + 1:] if i in have), order[0])
    return order[0]
