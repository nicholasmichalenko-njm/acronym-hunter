"""The customer's file name rule as the words every name must hold (4.361.0; G10 of the pressure test, scenario W12; LU-3).
"KES-26-R-0042_<Offeror Name>_Vol<Roman numeral>.pdf" fixes KES-26-R-0042 and Vol: what stands in brackets, and a part
that is a word for something else (OfferorName), changes from file to file and is not held. A rule only read holds nothing
until a person confirms it (SF-1). Rules only (No AI).

words(text, solicitation) -> the fixed words; rule(rows) -> the row of the rule; asked(rows, held, solicitation) -> the words of a
rule nobody has confirmed, less the ones already held; missing(name, words)"""
import re

_PLACE = r"<[^<>]{1,60}>|\[[^\[\]]{1,60}\]|\{[^{}]{1,60}\}"
_PATTERN = re.compile(rf"(?:[\w.\-]|{_PLACE})+\.(?:pdf|docx?|docm|xlsx?|pptx?|zip)\b", re.I)
_STANDS_FOR = re.compile(r"offeror|company|contractor|vendor|name|number|title|numeral|yyyy|xx|^x$|^n$|^#+$", re.I)
_NUMBER = re.compile(r"(?=[\w-]{8,})(?=\D*\d)[A-Z0-9]+(?:-[A-Z0-9]+){2,}", re.I)
_ASKS_NUMBER = re.compile(r"\b(?:solicitation|RFP|RFQ)\s+(?:number|no\b)", re.I)


def words(text, solicitation=""):
    text, sol = " ".join((text or "").split()), (solicitation or "").strip()
    m = max(_PATTERN.finditer(text), key=lambda x: len(x.group(0)), default=None)
    out = []
    if m:
        name = m.group(0).rsplit(".", 1)[0]
        parts = [p.strip(" -.") for p in re.split(rf"{_PLACE}|_", name)]
        if re.search(_PLACE, name) or any(_STANDS_FOR.search(p) for p in parts):
            out = [p for p in parts if len(p) > 1 and re.search(r"[^\W_]", p) and not _STANDS_FOR.search(p)]
        else:                                             # one file's name as an example: only the number is in every name
            out = [p for p in parts if _NUMBER.fullmatch(p)]
    if not out and sol and _ASKS_NUMBER.search(text):
        out = [sol]
    return list(dict.fromkeys(out))


def rule(rows):
    return next((r for r in rows or () if r.get("subject") == "File naming"), None)


def missing(name, held):
    return [w for w in held if w and w.casefold() not in (name or "").casefold()]


def asked(rows, held=(), solicitation=""):
    import subreq as SR
    r = rule(rows)
    if r is None or not SR.unconfirmed(r):
        return []
    have = {w.casefold() for w in held or ()}
    return [w for w in words(r.get("value"), solicitation) if w.casefold() not in have]
