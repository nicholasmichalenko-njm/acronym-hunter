"""Assign: each kept requirement and evaluation criterion linked to the section of the outline that answers it
(4.66.0; Nicholas 2026-11-24 "Start there", to the Matrix page as three views by job: Assign, Check, Matrix).

This is the list and the four things done to it; the links themselves are the ones the app has always kept (a
piece's Outline column and its extra copies, through setupdoc.place, add_section and unplace), so the matrix, the
setup, Place on the customer's page and the crosswalk all read what is assigned here. Standard library only."""
import compliance as C
import goeswith as GW
import setupdoc as SD

KINDS = ("Requirement", "Evaluation")
NAMES = {"Requirement": "Requirement", "Evaluation": "Evaluation criterion"}
# 4.68.0: where a piece stands in the draft, set by a person and never by the app. Kept in the piece's own Compliance
# status (the matrix's column of that name), so nothing new is saved: "" is Not started.
MARKS = (("", "Not started"), ("Drafted", "Drafted"), ("Addressed", "Addressed"))
DONE = "Addressed"


def mark_of(it):
    return (it.get("status") or "").strip()


def mark_name(it):
    return mark_of(it) or "Not started"


def set_mark(M, ids, mark):
    """Each piece's mark becomes mark ('' for Not started). Returns how many changed."""
    by = SD.by_id(M)
    mark = (mark or "").strip()
    n = 0
    for i in ids:
        it = by.get(i)
        if it is not None and mark_of(it) != mark:
            it["status"] = mark
            if hasattr(M, "log"):
                M.log(i, f"status: {mark or 'Not started'}")
            n += 1
    return n


def suggest(M, it):
    """(section, why) suggested for a piece with none, or ("", ""). A customer heading he matched, the requirement it
    supports and a reference it makes come first (homesuggest); then its own number, title and words, and the crosswalk."""
    import goesto as GT
    import homesuggest as HS
    h = HS.home(M, it) or {}
    if GT.matched(M, it) and h.get("kind") not in ("map", "parent"):          # the heading marked above it in Shred
        lab = GT.matched(M, it)
        return lab, f"{GT.name(*GT.heading(M, it))} is answered by {lab}"
    if h.get("kind") in ("support", "map", "parent", "ref"):
        return h["label"], h["why"]
    lab = __import__("crossplace").section_for(M, it)      # MP3 (4.261.0): an M or work piece from the crosswalk
    if lab:
        return lab, h["why"] if h.get("label") == lab else "Its number, title or words match this section, or the instruction it goes with is there"
    return h.get("label", ""), h.get("why", "")


def pieces(M, out=False):
    """Every kept requirement and evaluation criterion, once, in matrix order. out: the ones left out of the matrix
    instead (leaveout.py), which nothing counts as not assigned (4.363.0)."""
    seen, got = set(), []
    for it in SD.all_items(M):
        if SD.kind_of(it) in KINDS and it["id"] not in seen and bool(it.get("left_out")) == out:
            seen.add(it["id"]); got.append(it)
    return got


def ref_of(it):
    """Where the piece is in the customer's documents, short: 'L.4.1' or the file's name."""
    return it.get("section") or it.get("num") or it.get("file") or ""


def rows(M, show="unplaced", kind="", find=""):
    """The list. show: 'unplaced', 'all', 'out' (left out of the matrix), or a section's label (what is assigned to it). kind: '' or one of KINDS.
    find: words in the text or the reference. Each row: {id, ref, text, kind, sections, suggested, why}."""
    out = []
    words = [w for w in (find or "").lower().split() if w]
    for it in pieces(M, show == "out"):
        k = SD.kind_of(it)
        if kind and k != kind:
            continue
        secs = SD.item_sections(M, it)
        if show == "unplaced" and secs:
            continue
        if show not in ("unplaced", "all", "out") and show not in secs:
            continue
        text = it.get("text", "")
        if words and not all(w in (text + " " + ref_of(it)).lower() for w in words):
            continue
        sug, why = suggest(M, it) if not secs and show != "out" else ("", "")
        out.append({"id": it["id"], "ref": ref_of(it), "text": text, "kind": k, "sections": secs, "suggested": sug, "why": why,
                    "mark": mark_name(it) if show != "out" else "Left out: " + str(it.get("left_out"))})
    return out


def counts(M):
    """({section label: pieces assigned}, pieces not assigned, pieces in all)."""
    per, un, n = {}, 0, 0
    for it in pieces(M):
        n += 1
        secs = SD.item_sections(M, it)
        un += 0 if secs else 1
        for lab in secs:
            per[lab] = per.get(lab, 0) + 1
    return per, un, n


def _group(M, it):
    """4.187.5 (MX1): what goes with a lead (its supporting text, an M that goes with it); nothing for any other piece."""
    return [x for x in GW.with_it(M, it) if x is not it] if GW.is_lead(it) else []


def _carry(M, it, before, label, add=False):
    """MX1: the lead it is now in label; what goes with it follows, as Enter in Shred always did. A piece of the group
    with no section goes there; one that was only where the lead was (before) moves with it, or is added there too
    (add=True, Also in this section) and leaves only the sections the lead left; one the person put somewhere else is
    left where it is. Returns how many of the group changed."""
    left = set(before) - set(SD.item_sections(M, it))
    n = 0
    for x in _group(M, it):
        xs = SD.item_sections(M, x)
        if not xs:
            SD.place(M, x["id"], label); n += 1
        elif label in xs:
            continue
        elif set(xs) <= set(before):
            if not add:
                for lab in xs:
                    if lab in left:
                        SD.unplace(M, x["id"], lab)
            SD.add_section(M, x, label); n += 1
    return n


def _held(M, x, lead_id, lab):
    """Supporting text that another of its leads, still in lab, needs there."""
    if x.get("decision") != "Context":
        return False
    by = SD.by_id(M)
    return any(j != lead_id and j in by and lab in SD.item_sections(M, by[j]) for j in C.cf_ids(x.get("context_for", "")))


def assign(M, ids, label):
    """Each piece's section becomes label (a piece already there is left). Returns how many moved or were placed.
    4.187.5 (MX1): what goes with a lead goes with it."""
    by = SD.by_id(M)
    n = 0
    for i in ids:
        it = by.get(i)
        if it is None or not label:
            continue
        before = list(SD.item_sections(M, it))
        if it.get("map") != label:
            if label in before:                              # it was an extra copy here: make this its section
                SD.unplace(M, i, label)
            SD.place(M, i, label)
            n += 1
        elif _carry(M, it, before, label):                   # the lead was there; its group now is too
            n += 1
            continue
        _carry(M, it, before, label)
    return n


def also(M, ids, label):
    """Each piece is in label as well as where it is. Returns how many were added. MX1: what goes with it too."""
    by = SD.by_id(M)
    n = 0
    for i in ids:
        it = by.get(i)
        if it is None or not label:
            continue
        before = list(SD.item_sections(M, it))
        if not before:
            SD.place(M, i, label); n += 1
        elif SD.add_section(M, it, label):
            n += 1
        elif _carry(M, it, before, label, add=True):         # the lead was there; its group now is too
            n += 1
            continue
        _carry(M, it, before, label, add=True)
    return n


def take_out(M, ids, label=""):
    """Each piece leaves label, or every section it is in when no label is given. Returns how many links went.
    MX1: what goes with a lead leaves those sections with it."""
    by = SD.by_id(M)
    n = 0
    for i in ids:
        it = by.get(i)
        if it is None:
            continue
        for lab in ([label] if label else list(SD.item_sections(M, it))):
            if lab in SD.item_sections(M, it):
                SD.unplace(M, i, lab); n += 1
                for x in _group(M, it):
                    if lab in SD.item_sections(M, x) and not _held(M, x, i, lab):
                        SD.unplace(M, x["id"], lab)
    return n


def take_suggestions(M, ids=None):
    """Every piece not assigned (or the ones named) goes to the section suggested for it, when there is one. Returns
    how many were placed. MX1: what goes with a lead goes with it."""
    want = set(ids) if ids is not None else None
    by = SD.by_id(M)
    n = 0
    for r in rows(M, "unplaced"):
        if r["suggested"] and (want is None or r["id"] in want) and not SD.item_sections(M, by[r["id"]]):   # MX1: not one carried
            SD.place(M, r["id"], r["suggested"]); n += 1
            _carry(M, by[r["id"]], [], r["suggested"])
    return n


# ---------------------------------------------------------------- 4.67.0: Check, what is left to link
def gaps(M):
    """What Assign has left: {"requirements": rows not assigned, "criteria": rows not assigned, "empty": [labels of
    sections that hold nothing, in themselves or in any section under them]}. A volume's own heading, and the parts
    Word builds (a table of contents, a divider), are not sections to fill."""
    un = rows(M, "unplaced")
    per, _un, _n = counts(M)
    try:
        _mode, _name, heads = SD.volumes_of(M)
    except Exception:  # noqa: BLE001
        heads = []
    heads = set(heads or [])
    out, o = [], list(M.outline)
    for i, e in enumerate(o):
        lab = C.outline_label(e)
        if lab in heads or e.get("kind") in ("element", "divider", "reserve") or str(e.get("num", "")).lower().startswith("volume"):
            continue
        n = per.get(lab, 0)
        lv = e.get("level", 1)
        for f in o[i + 1:]:
            if f.get("level", 1) <= lv:
                break
            n += per.get(C.outline_label(f), 0)
        if not n:
            out.append(lab)
    return {"requirements": [r for r in un if r["kind"] == "Requirement"], "criteria": [r for r in un if r["kind"] == "Evaluation"],
            "empty": out, "open": [r for r in rows(M, "all") if r["sections"] and r["mark"] != DONE]}   # 4.68.0: assigned, not yet Addressed


def gap_count(M):
    g = gaps(M)
    return len(g["requirements"]) + len(g["criteria"]) + len(g["empty"]) + len(g["open"])
