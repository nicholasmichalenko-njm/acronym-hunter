"""Where First use's findings are on the draft's own pages (4.311.0, step WP-C of claude/stationkeeper-acronyms-direction.md,
"PDFs scroll too, and First Use"; his card pick 2026-12-22 17:46 MT, "Draft's own pages beside the findings").

The findings always come from the draft's own text (acrfix), as before; the page copy Word makes on this PC only draws
the pages and says where to put each box (wordbox). acrfix counts every paragraph of the file, a text box's older copy
(mc:Fallback) too, and keeps tabs and line breaks; the scan's count (wordplace) leaves both out. So a finding's paragraph
is counted across by the paragraphs themselves, and its letters by the words they cover.
A finding with no place on the pages (in a picture, a text box, or split across two pages) has none here: it is still
listed and answered as before. Rules only (No AI); files are only read; nothing leaves the PC."""
import zipfile

import wordbox as WB


def spots(f):
    """The places of a finding, the one to show first, first: [(paragraph index, start, end)] as acrfix counts them. The
    later spelled-out places for Spelled out again; the draft's words for Spelled out differently; the first use, then
    where it is spelled out later, for Used before it is spelled out; the one place for the others."""
    first, spelled = f.get("first"), [tuple(x) for x in f.get("spelled") or []]
    if f.get("figure"):
        return []
    if f.get("kind") == "before":
        return [tuple(first)] + spelled[:1]
    if f.get("kind") == "again" and spelled:
        return spelled
    return spelled[:1] or ([tuple(first)] if first else [])


def paragraph_map(path):
    """(the draft's paragraph texts as acrfix reads them, {their index: the paragraph's number as the scan counts})."""
    import acrfix as F
    import app_gui as A
    with zipfile.ZipFile(path) as z:
        root = A._xml(z, "word/document.xml")
    texts, at, n = [], {}, 0
    for i, p in enumerate(F._paras(root)):
        texts.append(F._text(p))
        if not A._in_fallback(p):
            n += 1
            at[i] = n
    return texts, at


def _across(text, a, b, other):
    """Letters a to b of one reading of a paragraph as letters of the other reading: the same words, written the same
    n-th time. None when the other reading does not have them."""
    pw, ow = WB.words_of(text), WB.words_of(other)
    pat = WB._pattern(pw, a, b)
    if pat is None:
        return None
    i0, words, cut0, cut1 = pat
    nth = len(WB._nth([w for w, _s, _e in pw], words, 0, i0))
    here = WB._nth([w for w, _s, _e in ow], words, 0, len(ow))
    if nth >= len(here):
        return None
    j = here[nth]
    return ow[j][1] + cut0, ow[j + len(words) - 1][2] - cut1


def layout(path, pdf, wanted):
    """Everything the pages beside the findings need, read off the window's thread (one PDFium user at a time:
    foundview.READ_LOCK): {"sizes": [(w, h)], "places": {key: [{"page", "boxes", "main"}]}}.
    wanted: {key: spots(finding)}. main: the place to show first."""
    import wordplace as WP
    copy = WB.read_copy(pdf)
    texts, at = paragraph_map(path)
    paras = {p["n"]: p["text"] for p in WP.paragraphs(path)}
    finds = []
    for key, places in wanted.items():
        for k, (i, a, b) in enumerate(places):
            n = at.get(i)
            got = _across(texts[i], a, b, paras.get(n, "")) if n is not None else None
            if got:
                finds.append({"key": key, "main": k == 0, "n": n, "a": got[0], "b": got[1]})
    WB.place_finds(path, pdf, finds, copy)
    boxes = WB.boxes(pdf, [(f["page"], *f["chars"]) for f in finds if "page" in f])
    out = {}
    for f in finds:
        bx = boxes.get((f["page"], *f["chars"])) if "page" in f else None
        if bx:
            out.setdefault(f["key"], []).append({"page": f["page"], "boxes": bx, "main": f["main"]})
    return {"sizes": copy["sizes"], "places": out}
