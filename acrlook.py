"""The card's suggestions and the picture look-alike rule (4.249.0, WT3 of claude/stationkeeper-acronyms-direction.md,
"Right forms on the Wall of Truth", design 3 and 7; OK'd 2026-12-14 12:25 MT).

suggest(term, listed) -> [right forms] a find may be a wrong form of, only against the terms already on the effort list
(the call: quiet, never his whole database): the same letters in other capitals (Pop, POP for PoP), one letter off
(CDRK for CDRL, a letter more or less: CDRLL, CDR is too short to count), or two letters side by side swapped (CDLR for
CDRL). Terms of three letters or more; a find that is itself on the list gets none.
label(term, right) -> "Wrong letter case of PoP?" or "Misspelling of CDRL?"
lookalike(found, right) -> True when the two differ only in letters that look the same in both cases (c, o, p, s, v, w,
x, z): read from a picture, such a find is "May read as POP: check the picture", never called an error.
Rules only (No AI); nothing leaves the PC; no Qt."""

LOOK = set("copsvwxz")
MIN = 3


def _one_off(a, b):
    """One letter changed, added or taken away (any capitals the same)."""
    a, b = a.casefold(), b.casefold()
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(1 for x, y in zip(a, b) if x != y) == 1
    if len(a) > len(b):
        a, b = b, a
    return any(b[:i] + b[i + 1:] == a for i in range(len(b)))


def _swapped(a, b):
    a, b = a.casefold(), b.casefold()
    if len(a) != len(b) or a == b:
        return False
    diff = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    return len(diff) == 2 and diff[1] == diff[0] + 1 and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]]


def _plural(a, b):
    """True when one is the other with s or es on the end (CDRLs and CDRL): a plural, never a misspelling."""
    a, b = a.casefold(), b.casefold()
    if len(a) < len(b):
        a, b = b, a
    return a in (b + "s", b + "es")


def suggest(term, listed):
    term = str(term or "")
    listed = [t for t in (listed or []) if t and any(c.isupper() for c in t)]     # a term, never a plain word
    if len(term) < MIN or term in listed:
        return []
    case = [t for t in listed if t != term and t.casefold() == term.casefold()]
    spell = [t for t in listed if len(t) >= MIN and t not in case and (_one_off(term, t) or _swapped(term, t))
             and any(c.isupper() for c in t) and not _plural(term, t)]
    return case + sorted(spell, key=lambda t: (not _swapped(term, t), t.casefold()))


def label(term, right):
    return f"Wrong letter case of {right}?" if term.casefold() == right.casefold() else f"Misspelling of {right}?"


def lookalike(found, right):
    """True when found and right differ only by capitals, and only in letters that look the same either way."""
    if found == right or len(found) != len(right) or found.casefold() != right.casefold():
        return False
    return all(x == y or x.casefold() in LOOK for x, y in zip(found, right))


def may_read(found, right):
    return f"May read as {found}: check the picture"
