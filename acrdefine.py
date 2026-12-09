"""The define pass (4.168.3, DF1; Nicholas 2026-12-09 10:30 MT: "I need to be able to go through them quickly and select
and have them auto proceed to define"; cards T13 and T14).

The terms in the effort's list with no definition, each with the meanings known for it (the customer's list first, then
the customer's documents, then this PC's database: acrmeanings.others), and the ones that can be filled without a
choice: a term with exactly one known meaning. The customer's list wins over the database, so one meaning in the
customer's list is that one; a term with two or more meanings left to choose from is never filled.

todo(s) -> the terms with no definition, in the list's order (A to Z)
known(s, term) -> its known meanings, in the stated order
single(s) -> {term: definition} that Fill the ones with one meaning writes
line(s) -> "38 have no definition. 29 have one known meaning."
fill(s) -> {term: definition} written; undo(s, written) -> how many were taken back (one changed since is kept)
Rules only (No AI); nothing leaves the PC."""
import effort as E
import acrmeanings as MN


def todo(s):
    L = getattr(s, "effort", None)
    if L is None:
        return []
    return sorted((t for t in L.order if t in L.rows and L.rows[t].get("Status") == E.IN
                   and not (L.rows[t].get("Definition") or "").strip()), key=str.casefold)


def known(s, term):
    return MN.others(s, term, "")


def one(s, term):
    """The one meaning a term can be filled with, or ""."""
    xs = known(s, term)
    cust = [x for x in xs if x.get("customer")]
    pick = cust if cust else xs
    return pick[0]["definition"] if len(pick) == 1 else ""


def single(s):
    out = {}
    for t in todo(s):
        d = one(s, t)
        if d:
            out[t] = d
    return out


def line(s):
    n, k = len(todo(s)), len(single(s))
    return (f"{n} {'has' if n == 1 else 'have'} no definition. {k} {'has' if k == 1 else 'have'} one known meaning.")


def fill(s):
    written = {}
    for t, d in single(s).items():
        if s.home_set_definition(t, d, note=f"filled, its one known meaning: {d[:60]}"):
            written[t] = d
    if written:
        s.save()
    return written


def undo(s, written):
    L = getattr(s, "effort", None)
    n = 0
    for t, d in (written or {}).items():
        if L is None or t not in L.rows:
            continue
        if " ".join((L.rows[t].get("Definition") or "").split()).casefold() != " ".join(d.split()).casefold():
            continue                                    # changed since: his own, kept
        L.add_or_update(t, change_note="the fill taken back", Definition="")
        picks = dict(s.ws.get("picked_definitions", {}) or {}) if getattr(s, "ws", None) is not None else {}
        if picks.pop(t, None) is not None:
            s.ws.set("picked_definitions", picks)
        n += 1
    if n:
        s._save_effort_list()
        s.apply_effort()
        s.save()
    return n
