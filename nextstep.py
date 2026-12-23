"""4.313.0 (UF-2, G12 of claude/stationkeeper-user-flows.md): the one line with the next step, once a job here has nothing left:
after the last piece in Shred, after the last find on Decide, after files are added. It says what is done, what comes next
and which page or document that is. Nothing opens by itself. Each returns (text, button, where) or None; where is
("page", key), ("file", label) or ("type", [document ids]). Rules only (No AI); no Qt; nothing leaves the PC."""

LISTS, FIRST = ("page", "acrlist"), ("page", "draftacr")
AFTER_DECIDE = {"meaning": ("give every term on the list its meaning", "Open Lists", LISTS), "firstuse": ("answer first use", "Open First Use", FIRST),
                "exported": ("check the list and export it", "Open Lists", LISTS)}


def _n(n, one, many=None):
    return f"{n} {one if n == 1 else many or one + 's'}"


def after_piece(here, total, left, others, outlined):
    """Shred: the document open (its name, pieces and open pieces), the others [(label, open pieces, read)] in the list's
    order, and whether the outline holds sections a person chose."""
    if not total or left:
        return None
    more = [x for x in others if x[2] and x[1]] or [x for x in others if not x[2]]
    if more:
        label, n, read = more[0]
        name = label.split(" (")[0]
        return (f"Every piece of {here} is decided. Next: {name}, " + (f"{_n(n, 'piece')} left." if read else "not read yet."),
                "Open the next document", ("file", label))
    if not outlined:
        return ("Every piece of every document is decided. Next: the sections of our response.", "Open Outline", ("page", "outline"))
    return ("Every piece of every document is decided. Next: put each requirement in its section.", "Place requirements", ("page", "place"))


def after_find(s):
    """Decide: the acronyms job as its line reads it (donelist.status)."""
    lines = {x["line"]: x for x in (s or {}).get("lines") or []}
    if s is None or s.get("job") != "acronyms" or not all(lines.get(k, {}).get("done") for k in ("scanned", "decided")):
        return None
    k = next((k for k, x in lines.items() if k in AFTER_DECIDE and x["counts"] and not x["done"] and not x["wait"]), None)
    if k is None:
        return None
    words, button, where = AFTER_DECIDE[k]
    return f"Every find is decided. Next: {words}.", button, where


def after_add(types, new):
    """Documents: types {document id: its types}, new: the ids that are new documents (the others are new versions)."""
    ids = list(types)
    if not ids:
        return None
    said, bare = f"{_n(len(ids), 'document')} added. ", [i for i in ids if not types[i]]
    if bare:
        who = "It has" if len(ids) == 1 else "None has" if len(bare) == len(ids) else f"{len(bare)} {'has' if len(bare) == 1 else 'have'}"
        return said + f"{who} {'no' if who != 'None has' else 'a'} type, so no tool reads {'it' if len(bare) == 1 else 'them'} yet.", "Pick the type", ("type", bare)
    if any("customer" in types[i] for i in ids if i in new):
        return said + "Next: mark the customer's words in Shred.", "Open Shred", ("page", "assign")
    if any("customer" in types[i] for i in ids):
        return said + "Next: see what the new version changed.", "Open What Changed", ("page", "compare")
    if any("draft" in types[i] for i in ids):
        return said + "Next: check its acronyms.", "Open Acronyms", ("page", "acronyms")
    return None
