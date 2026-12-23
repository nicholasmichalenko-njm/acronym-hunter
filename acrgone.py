"""The finds taken out on a page (4.317.0): Not text, Not a term on this page, Not a term in this document. They leave the
term's places (acrplace), so the page never showed them again, not even with Show Not a Term. His words, 2026-12-23 11:45 MT:
"the tools that appear near the find dont clearly allow the user to see if the find is labeled as not text"; his card 11:57 MT:
"Gray, only with Show Not a Term ticked". Only what he took out himself, never a place left out by a list's meaning (acronlyas).
Standard library only."""
import acrpages as AG
import acrplace as AP


def _his(s):
    return s.ws.instance_excludes() if getattr(s, "ws", None) is not None else {}


def by_place(s):
    """{place: [terms he took out there]}."""
    out = {}
    for t, marks in _his(s).items():
        d = (s.results or {}).get(t)
        if not d or not AG._real(t, d):
            continue
        for l in d.get("excluded_instances") or []:
            if (l in marks or AP.doc_of(l) + AP.WHOLE in marks) and t not in out.setdefault(AG.place_of(l), []):
                out[AG.place_of(l)].append(t)
    return out


def on(s, key):
    """The terms taken out on the page key, and not found there any other way."""
    return {t for t in by_place(s).get(key, []) if not AP.here(s, t, key)}


def mine(s, t, key):
    """The term's places on the page he took out; [] when it is still a find there."""
    d = (getattr(s, "results", None) or {}).get(t) or {}
    if not d.get("excluded_instances") or t not in on(s, key):
        return []
    return [l for l in d["excluded_instances"] if AG.place_of(l) == key]


def whole(s, t, key):
    """Taken out of the whole document."""
    return AP.doc_of(key) + AP.WHOLE in _his(s).get(t, [])


def back(s, t, key):
    """Puts the term back on the page; everywhere in the document when it was taken out of all of it. Returns what came
    back, or [] (again() takes it out as it was)."""
    mark = AP.doc_of(key) + AP.WHOLE
    locs = mine(s, t, key)
    if locs and whole(s, t, key):
        locs = [l for l in s.results[t]["excluded_instances"] if AP.doc_of(l) == AP.doc_of(key)] + [mark]
    if locs:
        AP.undo(s, {t: locs})
    return locs


def again(s, t, locs):
    """Undo of back."""
    for l in locs:
        if AP.is_whole(l):
            ex = s.ws.instance_excludes()
            ex.setdefault(t, []).append(l)
            s.ws.save_instance_excludes(ex)
        else:
            s.exclude_instance(t, l)
    s.save()
