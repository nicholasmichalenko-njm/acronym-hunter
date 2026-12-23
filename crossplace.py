"""MP3 (4.261.0; Matrix walk 1, item 2): a section suggested for an evaluation factor (Section M) or a work requirement
(Section C, SOW, PWS) piece from the crosswalk, when our outline is numbered by Section L and gives it none by its own
number or words. The piece's section is found on the crosswalk beside the instructions (L) it goes with; the suggestion
is where those instructions' pieces are placed in our outline (the section most of them are in), else the section the
instruction's own number and title suggest. Rules only (No AI); nothing leaves the PC. Standard library only."""
import compliance as C
import crosswalk as CW
import setupdoc as SD


def _key(M):
    """What the crosswalk is built from: the pieces' sections, words and references, the headings and our own links."""
    own = repr(SD.setup_of(M).get("crosswalk") or {})
    pieces = hash(tuple((it.get("id"), it.get("section"), it.get("section_title"), it.get("text"), repr(it.get("xrefs")))
                        for it in M.items))
    heads = hash(repr(M.headings or []))
    return (pieces, heads, len(M.outline or []), own)


def links(M):
    """{M or work section number: [the L numbers it goes with]} from the crosswalk, kept on M until the matrix changes."""
    k = _key(M)
    got = getattr(M, "_cross_links", None)
    if got is not None and got[0] == k:
        return got[1]
    out = {}
    secs = {}
    try:
        for r in CW.build(M):
            if r.get("kind") != "L":
                continue
            for num, _t, _how in list(r.get("m") or []) + list(r.get("c") or []):
                out.setdefault(num, []).append(r["num"])
        secs = CW.sections(M)
    except Exception:  # noqa: BLE001  no crosswalk: no suggestion from it
        out = {}
    try:
        M._cross_links = (k, out)
        M._cross_secs = secs
    except AttributeError:
        pass
    return out


def _ls_for(M, sec):
    """The L numbers a piece in section sec goes with: its own section's, else the nearest parent's on the crosswalk."""
    ln = links(M)
    s = (sec or "").strip()
    while s:
        if s in ln:
            return ln[s]
        if "." not in s:
            break
        s = s.rsplit(".", 1)[0]
    return []


def section_for(M, it):
    """The section of our outline suggested for a piece: by its own number and words first (compliance.suggest_map),
    then, for an M or work piece, from the instructions it goes with. '' when there is none."""
    if not M.outline:
        return ""
    import goesto as GT                                  # 4.304.0 (SF-2): the heading matched once, then its number,
    got = GT.matched(M, it)                              # then a section with the heading's own title, then its words
    if got:
        return got
    try:
        got, score = C.suggest_map(it, M.outline)
    except Exception:  # noqa: BLE001
        got, score = "", 0.0
    if got and score >= 2.0:
        return got
    got = GT.by_title(M, it) or got
    if got:
        return got
    sec = (it.get("section") or "").strip()
    if CW.kind_of(sec, it.get("file", "")) not in ("M", "C"):
        return ""
    ls = _ls_for(M, sec)
    if not ls:
        return ""
    labels = set(C.outline_label(o) for o in M.outline)
    secs = getattr(M, "_cross_secs", None) or CW.sections(M)
    by = {x.get("id"): x for x in M.items}
    for l_num in ls:
        count = {}
        for iid in (secs.get(l_num) or {}).get("items", []):
            for lab in SD.item_sections(M, by.get(iid) or {}):
                if lab in labels:
                    count[lab] = count.get(lab, 0) + 1
        if count:
            return max(count, key=lambda x: count[x])
        try:
            lab = C.suggest_map({"section": l_num, "text": (secs.get(l_num) or {}).get("title", ""), "lead": ""}, M.outline)[0]
        except Exception:  # noqa: BLE001
            lab = ""
        if lab:
            return lab
    return ""
