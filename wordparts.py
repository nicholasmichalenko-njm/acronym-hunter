"""Letters inside a word (4.141.0, WD1; Nicholas 2026-12-06 21:39 MT: "I also get acronym candidates hat do match what
I have in the database but they are often inside other words simply because that is how the word is spelled. Is there a
way to not suggest them if letters are clearly parts of a word and not really the acronym? ... how do in account for this
over time?").

A term from the database is matched where no letter is before it and no letter or digit after it, an s allowed after it
(RFPs), a digit allowed before it (25°C). Three shapes slipped through as finds that are parts of plain words:
  - an ordinal ending after a digit: st, nd, rd, th in 1st, 22nd, 3rd, 4th;
  - the front of a hyphenated plain word, a term not in capitals: co in co-located, re in re-entry, non in non-compliant;
  - a plain word with s: a term not in capitals whose plural is an ordinary word (ion in ions).
Over time: Part of a word on a term's card keeps the term and the word it sat in (acrskip, with the word); the scan then
never reports that term inside that word. Each mark is a rule on the list, shown under Left out always with its word, and
Take off Left out always removes it. Rules only (No AI); nothing leaves the PC."""
import re

ORDINALS = {"st", "nd", "rd", "th"}
_TOKEN = re.compile(r"[^\s()\[\]{},;:\"'“”‘’]+")


def rules(folder=None):
    """{term: {words, folded}} from the list's Part of a word marks."""
    import acrskip
    out = {}
    for r in acrskip.load(folder):
        if r["word"]:
            out.setdefault(r["term"], set()).add(r["word"].casefold())
    return out


def word_at(text, a, b):
    """The word (a run with no space or bracket) the span a..b sits in, with a full stop or comma at its end taken off."""
    for m in _TOKEN.finditer(text or ""):
        if m.start() <= a and b <= m.end():
            return m.group(0).rstrip(".!?")
    return (text or "")[a:b]


def around(text, a, b, term, common=None):
    """4.218.0 (PW2): the word the find text[a:b] of the term is part of, or "" when it stands alone. A reading that
    split the word (a picture read as "A djudicate", "ADJ UDICATE"; a large first letter) is joined: the piece after a
    find with no letter after it is taken when it goes on in the same case."""
    w = word_at(text, a, b)
    if w.casefold() != term.casefold():
        return w
    m = re.match(r" ([^\W\d_]+)", text[b:])
    if common is None:
        import app_gui as A
        common = A.common_words()
    if m and b - a <= 3 and m.group(1).casefold() not in common and (m.group(1).islower() or m.group(1).isupper() == term.isupper()):
        return (text[a:b] + m.group(1)).rstrip(".!?")
    return ""


def _split_in(text, a, b, words):
    """True when one of the words is written across the find with spaces the reading put in it (A djudicate)."""
    for w in words:
        if len(w) > 40:
            continue
        rx = re.compile(r"(?<![^\W\d_])" + r" ?".join(re.escape(c) for c in w) + r"(?![^\W\d_])", re.I)
        for m in rx.finditer(text, max(0, a - 2 * len(w)), min(len(text), b + 2 * len(w))):
            if m.start() <= a and b <= m.end():
                return True
    return False


def inside_word(text, a, b, whole_end, term, common=frozenset(), marked=None):
    """True when the find text[a:b] of the term (whole_end: where the match ends, past an s) is part of a plain word, not
    the term."""
    low = term.lower()
    caps = term == term.upper() and any(c.isalpha() for c in term)
    if low in ORDINALS and a > 0 and text[a - 1].isdigit():
        return True
    if not caps and len(term) <= 4 and b + 2 < len(text) and text[b] == "-" and text[b + 1:b + 3].isalpha() \
            and text[b + 1:b + 3].islower() and (a == 0 or not text[a - 1].isdigit()):
        return True
    if not caps and whole_end > b and text[a:whole_end].lower() in common:
        return True
    return marked_at(text, a, b, term, marked)


def marked_at(text, a, b, term, marked):
    """True when a Part of a word mark says the find text[a:b] of the term sits in its word (4.218.0, PW2: a split
    reading of the word too; used for candidates as well as database terms)."""
    words = (marked or {}).get(term)
    return bool(words and (word_at(text, a, b).casefold() in words or _split_in(text, a, b, words)))


def guess(page, term):
    """The word the term was found inside, from the typed text of its first places (Head start's card), or ""."""
    import app_gui as A
    from skqt.whereview import parse_loc
    import acrpages as AG
    d = (page.session.results.get(term) or {}) if page.session is not None else {}
    rx = re.compile(re.escape(term), re.I)
    for loc in (d.get("locations") or [])[:6]:
        try:
            path = page.path_of(parse_loc(loc)[0])
            text = dict(A.typed_chunks(path)).get(AG.place_of(loc)) if path else None
        except Exception:  # noqa: BLE001  a file that cannot be read gives no guess
            text = None
        for m in rx.finditer(text or ""):
            w = around(text, m.start(), m.end(), term)
            if w:
                return w
    return ""
