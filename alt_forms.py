"""Alternate forms of a term (2.26.0): TT&C written as TTC, or SATCOM as SatCom.

An alternate form is never a row of its own. It is kept with its primary term:
  - effort list: the "Alt forms" column of the primary's row
  - master database: the "Alt forms" column of the primary's row
  - any list the app reads: a term cell written "TT&C (TTC)" means primary TT&C with alternate form TTC
  - 4.204.0 (CF-A): so does a cell typed "TT&C/TTC", "TT&C, TTC", "TT&C; TTC", "TT&C or TTC" or with a line break
    between them, when every piece has the same letters (A/C keeps being one term)
Every list the app writes shows the primary with its alternate forms in parentheses: "TT&C (TTC)".
Pure functions; nothing is read or written here.
"""
import re

ALT_COL = "Alt forms"
_SF = re.compile(r"^[A-Za-z0-9Ͱ-Ͽ][A-Za-z0-9&/\-.+Ͱ-Ͽ°µ]{0,15}$")
_SPLIT = re.compile(r"\s*(?:\||;|,|/(?=\s)|\bor\b)\s*")
_CELL = re.compile(r"\s*(?:[\r\n]+|/|;|,|\|)\s*|\s+or\s+")       # 4.204.0: the separators typed in one term cell


def looks_like_term(s):
    """A short form: no spaces, has a capital or a digit or a symbol, at most 16 characters."""
    s = (s or "").strip()
    return bool(_SF.match(s)) and (any(c.isupper() or c.isdigit() for c in s) or not s.isalpha())


def parse_alts(text):
    """'TTC | T&C', 'TTC, T&C' or 'TTC; T&C' -> ['TTC', 'T&C'] (order kept, no repeats, blanks dropped)."""
    out = []
    for a in _SPLIT.split(text or ""):
        a = a.strip().strip("()").strip()
        if a and a not in out:
            out.append(a)
    return out


def letters(term):
    """4.204.0: a term's letters and digits, case set aside: TT&C, TTC and T.T.C. all give 'ttc'."""
    return "".join(c for c in (term or "").casefold() if c.isalnum())


def _same_letters(s):
    """4.204.0 (CF-A; his answer CF1 of 2026-12-16 09:27 MT, "Any separator, same letters"): 'DEV/Dev', 'PoP / POP',
    'DEV, Dev', 'DEV; Dev', 'DEV or Dev' or a line break between them -> ('DEV', ['Dev']) when every piece is a short
    form with the same letters once case, periods, hyphens, ampersands and spaces are set aside. None otherwise, so
    'A/C', 'C2/C4' and 'CDRL/CDRLs' stay as typed."""
    pieces = []
    for x in _CELL.split(s):
        x = x.strip()
        if x and x not in pieces:
            pieces.append(x)
    if len(pieces) < 2 or not all(looks_like_term(x) for x in pieces):     # S/S or DEV/DEV stays as typed
        return None
    key = letters(pieces[0])
    if not key or any(letters(x) != key for x in pieces[1:]):
        return None
    return pieces[0], pieces[1:]


def split_term(cell):
    """'TT&C (TTC)' -> ('TT&C', ['TTC']). 4.204.0: 'TT&C/TTC', 'TT&C, TTC', 'TT&C or TTC' and the like too, when the
    pieces have the same letters. Any other cell comes back unchanged with no alt forms, so 'Statement of Work',
    'C(3)' or 'A/C' stay as they are."""
    s = (cell or "").strip()
    m = re.match(r"^(.+?)\s+\(([^()]+)\)\s*$", s)          # a space before the parenthesis: "C(3)" stays whole
    if not m:
        if _CELL.search(s):
            same = _same_letters(s)
            if same is not None:
                return same
        return s, []
    primary, inside = m.group(1).strip(), m.group(2)
    alts = parse_alts(inside)
    if not looks_like_term(primary) or not alts or not all(looks_like_term(a) for a in alts):
        return s, []
    return primary, [a for a in alts if a != primary]


def join_term(primary, alts):
    """('TT&C', ['TTC']) -> 'TT&C (TTC)'; no alt forms -> the primary alone."""
    alts = [a for a in (alts if isinstance(alts, (list, tuple)) else parse_alts(alts)) if a and a != primary]
    return f"{primary} ({', '.join(alts)})" if alts else primary


def merge_alts(*lists):
    """Union of several alt-form lists or 'A | B' strings, order kept -> 'A | B'."""
    out = []
    for x in lists:
        for a in (x if isinstance(x, (list, tuple)) else parse_alts(x)):
            if a and a not in out:
                out.append(a)
    return " | ".join(out)
