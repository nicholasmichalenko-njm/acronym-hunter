"""The customer's documents beside ours (4.251.0, AM6; claude/stationkeeper-acronyms-direction.md, C39).

His words, 2026-12-16 23:17 MT: "I love the idea of making use of the c ustomer docs, extracting and seeing if and how they
use or define the same acronym as found in our drafts to make sure we are aligning with the custmer docs."

For one term: how many times the customer's documents use it (its places; our drafts' places, "From our drafts: ...",
never count as the customer's), the meanings they spell out ("Words (TERM)" or a glossary line, kept by the scan as
text_defs, 4.168.3), and whether our meaning is the same by first use's loose match (FT1: capitals, & and "and", marks,
hyphens and plurals do not count). The customer's own acronym lists are acrcustlist's (Meanings that differ from the
customer's list).

of(d, ours) -> {"uses", "docs", "spelled": [(meaning, place)], "match": True | False | None, "line"}
differs(results, rows) -> [terms]   list terms the customer's documents spell out another way
Rules only (No AI); nothing leaves the PC."""
FROM = "From our drafts"


def _name(loc):
    from acrpages import place_of
    from skqt.whereview import parse_loc
    return parse_loc(place_of(loc))[0]


def _ours(loc):
    return str(loc or "").startswith(FROM)


def _place(loc):
    import acrtextdef as TD
    p = TD.place(loc)
    name = _name(loc)
    return name if p == name or not p else f"{name}, {p}"


def of(d, ours):
    import acrfix as F
    d = d or {}
    locs = [x for x in d.get("locations") or [] if x and not _ours(x) and not str(x).startswith("Added manually")]
    docs = []
    for x in locs:
        n = _name(x)
        if n and n not in docs:
            docs.append(n)
    spelled, seen = [], set()
    for t in d.get("text_defs") or []:
        w = t.get("where", "")
        dfn = " ".join(str(t.get("definition") or "").split())
        if not dfn or _ours(w) or dfn.casefold() in seen:
            continue
        seen.add(dfn.casefold()); spelled.append((dfn, _place(w)))
    mine = [m for m in F.meanings(ours) if m]
    match = None
    if spelled and mine:
        match = any(F.same_meaning(m, s) for m in mine for s, _p in spelled)
    if not locs and not spelled:
        line = "Not in the customer's documents."
    elif not spelled:
        line = (f"The customer's documents use it {len(locs)} time{'s' if len(locs) != 1 else ''} ({', '.join(docs)}) "
                "and never spell it out.")
    else:
        said = "; ".join(f"\"{s}\" ({p})" for s, p in spelled)
        line = f"The customer's documents spell it out as {said}. "
        if not mine:
            line += "Ours has no meaning yet."
        elif match:
            line += "Ours matches."
        else:
            line += f"Ours is \"{'; '.join(mine)}\": they differ."
    return {"uses": len(locs), "docs": docs, "spelled": spelled, "match": match, "line": line}


def differs(results, rows):
    """The list's terms whose meaning the customer's documents spell out another way, A to Z."""
    out = []
    for t, r in (rows or {}).items():
        d = (results or {}).get(t)
        if d and (r.get("Definition") or "").strip() and of(d, r.get("Definition", ""))["match"] is False:
            out.append(t)
    return sorted(out, key=str.casefold)
