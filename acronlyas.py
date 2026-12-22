"""Exclusion list, only as one meaning (4.280.0, OM1). His words 2026-12-21 16:23 MT: "I can define something like IL for
Illinois and add it with that definition of Illinois to the Exclusion list. However, there may be another definition for
IL I will want to keep and have it come up as a candidate"; his cards that evening: "Leave out where it reads as
Illinois", "Its own button on the card", "Spelled out, plus addresses".

A row on the Only as one meaning list (exclusionlists.ONLY, shared or the effort's own) leaves its term out only in the
places where it reads as that meaning: every use of the term on the page sits in a sentence that spells the meaning out,
or, for a US state or territory code whose excluded meaning is that state's name, in an address (Springfield, IL 62701).
A page where the term is used any other way keeps the find. Places left out this way are taken out as places are by Not a
term on this page (acrrules._drop_instance), marked only_as_out on the term so the next apply (a scan, a row added or
taken off) puts them back first. Rules only (no AI); nothing leaves the PC."""
import os
import re

import acrpages as AG
import diag
import exclusionlists as XL

STATES = {"AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
          "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia",
          "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
          "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan",
          "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
          "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York", "NC": "North Carolina",
          "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania",
          "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas",
          "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington", "WV": "West Virginia",
          "WI": "Wisconsin", "WY": "Wyoming", "PR": "Puerto Rico", "GU": "Guam", "VI": "Virgin Islands",
          "AS": "American Samoa", "MP": "Northern Mariana Islands"}
_SENT = re.compile(r"(?<=[.!?])\s+(?=[\"'(\[]?[A-Z0-9])|\n\s*\n")


def _norm(t):
    return " ".join(str(t or "").split()).casefold()


def meanings_of(row):
    """A row's meanings: several are kept as Add writes them, with "; " between."""
    return [m for m in (" ".join(x.split()) for x in str(row.get("meaning") or "").split(";")) if m]


def rules(session=None, book=None):
    """{writing: [meanings]} over the shared list and the effort's own: each writing of a row (its term, its forms, each
    with or without a final period) left out as each of its meanings."""
    out = {}
    for _where, row in XL.only_rows(session, book):
        for w in XL.writings(row):
            have = out.setdefault(w, [])
            have += [m for m in meanings_of(row) if _norm(m) not in {_norm(x) for x in have}]
    return {k: v for k, v in out.items() if v}


def left_out_meanings(session, term):
    """The meanings term is left out as (decidecard does not offer them)."""
    try:
        return rules(session).get(term, [])
    except Exception:  # noqa: BLE001  a list that cannot be read offers every meaning, as before
        diag.swallowed()
        return []


def _pattern(term):
    return re.compile(r"(?<![\w&])" + re.escape(term) + r"(?![\w&])")


def _address(term):
    """A US address line around a state code: a capitalized place name, a comma, the code, a ZIP (ZIP+4)."""
    return re.compile(r"[A-Z][\w.'-]*(?:[ \t]+[A-Z][\w.'-]*)*,\s*(" + re.escape(term) + r")\.?\s+\d{5}(?:-\d{4})?(?!\d)")


def reads_as(text, term, meanings):
    """True when every use of term in text reads as one of meanings (spelled out in its sentence, or a state code in an
    address); False when any use reads otherwise or the text has none."""
    text = str(text or "")
    pat = _pattern(term)
    uses = [m.start() for m in pat.finditer(text)]
    if not uses:
        return False
    wanted = [_norm(m) for m in meanings if _norm(m)]
    state = _norm(STATES.get(term.rstrip("."), ""))
    addr = {m.start(1) for m in _address(term.rstrip("."))
            .finditer(text)} if state and state in wanted else set()
    bounds, at = [], 0
    for m in _SENT.finditer(text):
        bounds.append((at, m.start())); at = m.end()
    bounds.append((at, len(text)))
    for u in uses:
        if u in addr:
            continue
        sent = next((_norm(text[a:b]) for a, b in bounds if a <= u < b), "")
        if not any(w in sent for w in wanted):
            return False
    return True


def _texts(session, locs):
    """{place: text}: each file's typed text, read again here (the scan keeps only the words around its finds); a place
    not in typed text (a picture) from the last scan's reading where it is kept."""
    import acrplace as AP
    out = {}
    paths = getattr(session, "scanned_paths", None) or {}
    for name in sorted({AP.doc_of(l) for l in locs if not AP.is_whole(l)}):
        p = paths.get(name)
        if not p or not os.path.isfile(p):
            continue
        try:
            import app_gui as A
            for label, text in A.typed_chunks(p):
                k = AG.place_of(label)
                out[k] = (out.get(k, "") + "\n" + str(text or "")).strip("\n")
        except Exception:  # noqa: BLE001  a file that cannot be read here keeps its places as they were
            diag.swallowed()
    cache = ((getattr(session, "last_scan", None) or {}).get("cache") or {})
    seen = set(out)
    for entry in cache.values():
        for label, text in (entry or {}).get("chunks") or []:
            k = AG.place_of(label)
            if k not in seen:
                out[k] = (out.get(k, "") + "\n" + str(text or "")).strip("\n")
    return out


def _put_back(session, term, d, locs):
    """The places an earlier apply took out, back (not one Not a term on this page took out itself)."""
    mine = set((session.ws.instance_excludes() or {}).get(term, [])) if getattr(session, "ws", None) else set()
    for l in locs:
        if l in mine:
            continue
        if l not in d.setdefault("locations", []):
            d["locations"].append(l)
            d["count"] = int(d.get("count", 0)) + 1
        d["excluded_instances"] = [x for x in d.get("excluded_instances", []) if x != l]
    if not d.get("excluded_instances"):
        d.pop("excluded_instances", None)
    pre = d.pop("_pre_instances", None)
    if pre is not None and d.get("locations"):
        d["excluded"] = False
        d["status"], d["selected_definition"] = pre[0], pre[1]


def apply(session):
    """After every scan and every change to the lists: each term's places that read as a meaning it is left out as are
    taken out of To decide; the places an earlier apply took out come back first. Returns how many are out."""
    results = getattr(session, "results", None) or {}
    try:
        got = rules(session)
    except Exception:  # noqa: BLE001  a list that cannot be read leaves every place as it was
        diag.swallowed()
        return 0
    terms = [t for t, d in results.items() if (d or {}).get("only_as_out") or t in got]
    texts = _texts(session, [l for t in terms if t in got for l in results[t].get("locations", [])]) if terms else {}
    n = 0
    for t in terms:
        d = results[t]
        was = d.pop("only_as_out", []) or []
        _put_back(session, t, d, was)
        ms = got.get(t)
        if not ms:
            continue
        out = []
        for loc in list(d.get("locations", [])):
            text = texts.get(AG.place_of(loc))
            if (loc in was and text is None) or (text is not None and reads_as(text, t, ms)):
                if session._drop_instance(d, loc):
                    out.append(loc)
        if out:
            d["only_as_out"] = out
            n += len(out)
    return n


def exclude(session, term, meaning, where):
    """Exclusion list: only as <meaning> on the card: a row on the Only as one meaning list of where ("effort" or
    "every"), then applied at once. Returns (added, locked). FileNotFoundError when the effort has no workbook."""
    L = getattr(session, "effort", None)
    book = XL.effort_book(session) if where == "effort" else None
    if where == "effort" and book is None:
        raise FileNotFoundError("no effort open")
    try:
        added = XL.add(XL.ONLY, [{"term": term, "meaning": meaning, "added_from": getattr(L, "name", "") or ""}], book) > 0
    except PermissionError:
        return False, True
    apply(session)
    session.save()
    return added, False


def unexclude(session, term, meaning, where):
    """Undo: the row off its list and the places back."""
    book = XL.effort_book(session) if where == "effort" else None
    XL.remove_only(term, meaning, book)
    apply(session)
    session.save()
