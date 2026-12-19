"""Not a term, in this place only (4.26.1; Nicholas 2026-11-12, the sixth answers, 3: "Not a term dismisses this place
only by default; everywhere in this effort (n) is the second choice"). The S read out of DEFENSE on one page is not a
term there; a real S elsewhere in the effort stays found. This uses the effort's excluded instances (kept in the
effort's working data since 2.13.0 and applied after every scan), keyed by the page. Standard library only."""
import acrpages as AG


def here(s, term, key):
    """The term's places on the page key."""
    d = s.results.get(term) or {}
    return [l for l in d.get("locations", []) if AG.place_of(l) == key]


def places(s, term):
    """How many places the term is found in, over the effort."""
    return len((s.results.get(term) or {}).get("locations", []))


def not_here(s, terms, key):
    """Each term is not a term on this page. Returns {term: [the places taken out]} for Undo."""
    was = {}
    for t in terms:
        took = [l for l in here(s, t, key) if s.exclude_instance(t, l)]
        if took:
            was[t] = took
    if was:
        s.save()
    return was


def undo(s, was):
    """Puts back the places not_here took out. Returns how many."""
    n = 0
    ex = s.ws.instance_excludes()
    for t, locs in (was or {}).items():
        d = s.results.get(t)
        ex[t] = [l for l in ex.get(t, []) if l not in locs]
        if d is None:
            continue
        for l in locs:
            if is_whole(l):                       # 4.220.0: the document's mark is not a place
                continue
            if l not in d.setdefault("locations", []):
                d["locations"].append(l)
                d["count"] = int(d.get("count", 0)) + 1
                n += 1
        d["excluded_instances"] = [l for l in d.get("excluded_instances", []) if l not in locs]
        if not d["excluded_instances"]:
            d.pop("excluded_instances", None)
        pre = d.pop("_pre_instances", None)
        if pre is not None:                       # every place had been taken out: the term is back as it was
            d["excluded"] = False
            d["status"], d["selected_definition"] = pre[0], pre[1]
    s.ws.save_instance_excludes(ex)
    s.save()
    return n


WHOLE = " (whole document)"     # 4.220.0: a mark for every place in one document, now and in later scans


def doc_of(loc):
    """The document a location names ('Section L.pdf (p.3)' -> 'Section L.pdf'; a draft's place keeps its volume's name)."""
    from skqt.whereview import parse_loc
    loc = str(loc or "")
    if loc.endswith(WHOLE):
        return loc[: -len(WHOLE)]
    return parse_loc(place_of_loc(loc))[0]


def place_of_loc(loc):
    return str(loc or "").split(" [OCR fix", 1)[0].strip()


def is_whole(loc):
    return str(loc or "").endswith(WHOLE)


def in_doc(s, term, name):
    """The term's places in the document name."""
    d = s.results.get(term) or {}
    return [l for l in d.get("locations", []) if doc_of(l) == name]


def not_in_doc(s, terms, name):
    """4.220.0 (his words 2026-12-17 15:26 MT: "assign a candidate as not a term for this document as well as for the
    whole effort"): each term is not a term anywhere in the document name. The places found now are taken out, and a
    mark for the whole document is kept with the effort's places left out, so a later scan of the same document leaves
    it out too; the effort's other documents still find it. Returns {term: [the places taken out]} for Undo."""
    was = {}
    if not name:
        return was
    mark = name + WHOLE
    ex = s.ws.instance_excludes()
    for t in terms:
        took = [l for l in in_doc(s, t, name) if s.exclude_instance(t, l)]
        ex = s.ws.instance_excludes()
        if mark not in ex.setdefault(t, []):
            ex[t].append(mark)
            s.ws.save_instance_excludes(ex)
            took.append(mark)
        if took:
            was[t] = took
    if was:
        s.save()
    return was


def whole_drop(d, mark, drop):
    """After a scan: drop(d, loc) for each of the term's places in the document the mark names. Returns how many."""
    name = mark[: -len(WHOLE)]
    return sum(bool(drop(d, l)) for l in [l for l in d.get("locations", []) if doc_of(l) == name])


def combined(items):
    """The one term several finds side by side spell (U and S: US; the letters of a spaced title). Finds on a picture
    are read left to right on their line and joined with no space when they touch, with a space when they stand apart;
    finds in typed text are joined in reading order the same way, by what lies between them."""
    its = [x for x in items if x.get("term")]
    if len(its) < 2:
        return its[0]["term"] if its else ""
    if all("box" in x for x in its):
        its = sorted(its, key=lambda x: (round(x["box"][1] / max(1.0, (x["box"][3] - x["box"][1]) * 0.6)), x["box"][0]))
        out = its[0]["term"]
        for a, b in zip(its, its[1:]):
            h = max(1.0, a["box"][3] - a["box"][1])
            gap = b["box"][0] - a["box"][2]
            out += ("" if gap < 0.45 * h else " ") + b["term"]
        return out
    if all("span" in x for x in its):
        its = sorted(its, key=lambda x: x["span"][0])
        out = its[0]["term"]
        for a, b in zip(its, its[1:]):
            out += ("" if b["span"][0] - a["span"][1] <= 0 else " ") + b["term"]
        return out
    return " ".join(x["term"] for x in its)


def together(s, parts):
    """4.29.3 (Nicholas 2026-11-13 11:12): {part: [its places]} at every place in the effort where all the parts are
    found side by side on the same page, as they were where the person combined them. Decided once, the same finds
    elsewhere are part of the whole term too and are not left to decide again."""
    import acrparts as APS
    parts = [t for t in parts if (s.results.get(t) or {}).get("locations")]
    if not parts:
        return {}
    at = {t: {} for t in parts}
    for t in parts:
        for l in s.results[t]["locations"]:
            at[t].setdefault(APS.place(l), []).append(l)
    shared = set(at[parts[0]])
    for t in parts[1:]:
        shared &= set(at[t])
    return {t: [l for k in sorted(shared) for l in at[t][k]] for t in parts} if shared else {}
