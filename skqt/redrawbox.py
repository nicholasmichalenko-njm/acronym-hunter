"""Redraw Box (4.316.0; claude/stationkeeper-acronyms-direction.md, "Redraw a find's box"). His words 2026-12-23 11:42 MT:
"I want to be able to delete a find box and just make a new one. Sometime the find boxes are oddly shaped or not exactly
over the find. In that case, I want to jsut redraw the box and set the find". His card the same day: "Redraw Box on the
Decision Card" (one click clears the old box; drag a new one; the app reads it; fix or set the find; Esc brings it back).

The button on the Change the term row takes the selected find's box off the page and opens Edit the find, which waits for
the next drag. The box dragged becomes the find's box (findgrip's resized box, so the drawing, the training line and Back
are the same as a box resized by its handles) and is read into Edit the find: a picture by the reader, typed words from the
page itself, with no reading and no training line. Another drag draws it again. The decision keeps the new box with the
effort (acrfixbox.keep_new); until then nothing is changed, and leaving the card brings the old box back. Rules and the
trained readers only (No AI); nothing leaves the PC."""
from PySide6.QtCore import QRectF, Qt

import diag
from . import acrpdfview as PD, findgrip as GR

NAME = "Redraw Box"
TIP = "Takes this find's box off so you can draw a new one, then reads the new box"
WHY_NOT = "only for one find that has a box on the page"
DRAW = "Drag a new box around the letters. Esc brings the old box back."
TOO_SMALL = "That box is too small to read. Drag one a little larger than the letters."
SAME_PAGE = "Draw the new box on the same page as the old one."
EDGES = " ,;:()[]{}\"'"


def can(op):
    """One whole find with a box is selected."""
    try:
        if getattr(op, "state", "") not in ("picture", "pages") or len(op.sel) != 1:
            return False
        x = op.items[op.sel[0]]
        return bool(x.get("box")) and not x.get("behind") and not __import__("skqt.parttabs", fromlist=["x"]).on_part(op)
    except (IndexError, AttributeError):
        return False


def _on(op):
    """The open card whose find is being drawn again, or None."""
    f = getattr(op, "bar", None)
    return f if f is not None and getattr(f, "redraw", None) is not None else None


def waiting(op):
    """The old box is off the page and no new one is drawn yet."""
    f = _on(op)
    return f is not None and getattr(f, "resized", None) is None


def hides(op, x):
    return waiting(op) and op.bar.redraw is x


def start(op, f):
    if not can(op) or getattr(f, "fix_w", None) is None:
        return False
    from . import decidecard as DD
    f.resized, f.reread, f.redraw = None, None, op.items[op.sel[0]]
    DD.open_fix(op, f)
    GR.reading(f, True)                     # no decision until a box is drawn
    f.fix_hint.setText(DRAW)
    op.view.setFocus()                      # Esc still reaches the card
    op.view.viewport().setCursor(Qt.CrossCursor)
    op.draw_boxes()
    diag.activity("acronym_box_redraw")
    return True


def stop(op, f):
    """Back, Esc, or another find: the old box again (the caller draws the page)."""
    if getattr(f, "redraw", None) is None:
        return False
    was = getattr(f, "resized", None) is None
    f.redraw = None
    try:
        op.view.viewport().unsetCursor()
        if was:
            GR.reading(f, False)
    except RuntimeError:                    # the card was closed meanwhile
        pass
    return True


def typed(op, x):
    """The find is typed words, not a reading of a picture."""
    return not PD.pictured(op) or (x.get("conf") is None and not x.get("drawn"))


def _words(op, term, box):
    """The page's own words in the box, without the marks around them: "(IMS)." is IMS. A full stop stays when it may be
    the term's own (No., U.S.): it goes only when the letters without it are the find or a term the effort knows."""
    import acrpages as AG
    got = " ".join(AG.area_text(op.lines, box).split()).strip(EDGES)
    bare = got.rstrip(".")
    if bare.rstrip(EDGES) != bare:                   # "IMS).": the stop ends the sentence, after the bracket
        return bare.rstrip(EDGES)
    known = getattr(op.session, "results", None) or {}
    return bare if got not in known and got != term and (bare == term or bare in known) else got


def off_page(op, box):
    """A box dragged on a page other than the find's (a PDF or a Word file): it is not taken."""
    f = _on(op)
    if f is None or op.state != "pages":
        return False
    v, b = op.doc_view, f.redraw["box"]
    if v.page_at((box[1] + box[3]) / 2) == v.page_at((b[1] + b[3]) / 2):
        return False
    GR.say(op, f, SAME_PAGE)
    return True


def taken(op, box):
    """A box dragged while its find is drawn again: it is the find's box now, and is read. True when it was taken."""
    f = _on(op)
    if f is None:
        return False
    op.drag_box = None
    if off_page(op, box):
        return True
    x = f.redraw
    if op.state == "pages":                 # only the part on the page
        v = op.doc_view
        r = QRectF(box[0], box[1], box[2] - box[0], box[3] - box[1]).intersected(v.page_rect(v.page_at((box[1] + box[3]) / 2)))
        box = (r.left(), r.top(), r.right(), r.bottom())
    if box[2] - box[0] < GR.SMALL or box[3] - box[1] < GR.SMALL:
        GR.say(op, f, TOO_SMALL)
        return True
    f.resized, f.reread = (x, tuple(box)), None
    op.view.viewport().unsetCursor()
    op.draw_boxes()
    if not typed(op, x):
        op.grip.reread(f, tuple(box))
        return True
    GR.reading(f, False)
    f.reread = _words(op, f.terms[0], box)
    if f.reread:
        f.cand.setText(f.reread)
    else:
        GR.say(op, f, GR.NOTHING)
    f.cand.setFocus(); f.cand.selectAll()
    return True
