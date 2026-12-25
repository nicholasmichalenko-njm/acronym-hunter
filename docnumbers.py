"""Document numbers left out by their letters (DN-A, 4.275.0, open item 218; claude/stationkeeper-acronyms-direction.md,
"Document numbers left out by their letters"). His words, 2026-12-21 14:26 MT: "I want to exclude all the long forms
above and add them to the Exclusion list for every effort. But I still want it to detect the SF and offer it as a
candidate. And if I define and add it to the effort, I want it to make that decision for all potential alphanumeric
things found like those above that contain SF so I don't have to decide for each and every one." His card answers:
DN-Q1 "SF, then a number"; DN-Q2 "No, it's a document number"; DN-Q3 "Both ways, no extra question".

A number rule is one row on an exclusion list's Acronyms, Abbreviations, Units tab, written with the letters and #
(KF#, note "KF, then a number"): on the shared Exclusion Lists it holds in every effort, on the effort's own Exclusion
List tab in that effort only. It leaves out every find made of those letters exactly as written (capitals included),
an optional hyphen, a digit, then letters and digits joined by "-", "/" or "." before a digit (KF-2201, KF4345, KF2201A,
KF-0207/51190/316, KF-2201.3). Other letters are never touched (KFX-12, AKF-1), nor a space after the letters (KF 2201),
nor the letters written alone, which stay a find to decide. Inside a number the letters are not a use of the letters
(count, first use, Used once). A row written exactly in the database, a customer list or the effort list wins.

The row is written by Not a term > Exclusion list on a number (from its letters in front) and by Add on the card for
letters that can have numbers (can_rule), with no question; the card says how many numbers went, and Undo takes the row
and the counts back. Deleting the row in Excel brings the numbers back at the next read. Rules only (No AI); nothing
leaves the PC; no Qt."""
import copy
import re

LETTERS = r"[A-Za-z]{2,8}"
TAIL = r"-?\d[A-Za-z0-9]*(?:[-/][A-Za-z0-9]+|\.\d[A-Za-z0-9]*)*"
NUMBER = re.compile(r"^(" + LETTERS + r")" + TAIL + r"$")
RULE = re.compile(r"^(" + LETTERS + r")#$")
NOTE = "{}, then a number"
CAT = "Designator (Candidate)"


def letters_of(term):
    """The letters in front of a number (KF of KF-2201), "" when the term is not letters then a number."""
    m = NUMBER.match(str(term or ""))
    return m.group(1) if m else ""


def rule_term(letters):
    return f"{letters}#"


def rule_letters(term):
    """KF for the rule row KF#, else ""."""
    m = RULE.match(str(term or ""))
    return m.group(1) if m else ""


def row(letters, added_from=""):
    return {"term": rule_term(letters), "note": NOTE.format(letters), "added_from": added_from or ""}


def can_rule(term):
    """A term added that can have numbers: letters only, two to eight, a capital first (KF, DoD; not dB, not K)."""
    t = str(term or "")
    return bool(RULE.match(t + "#")) and t[:1].isupper()


def covered(term, letters):
    """True when term is a number of one of the letters."""
    return bool(letters) and letters_of(term) in letters


def rules(book=None):
    """The letters with a rule row on a list's Acronyms, Abbreviations, Units tab (book None: the shared workbook)."""
    import exclusionlists as XL
    try:
        return {x for x in (rule_letters(r["term"]) for r in XL.read(book)[XL.ACRONYMS]) if x}
    except Exception:  # noqa: BLE001  a workbook that cannot be read: no rule from it
        __import__("diag").swallowed()
        return set()


def letters_now():
    """The letters with a rule for the read: the shared workbook's and the open effort's own (set_current)."""
    import exclusionlists as XL
    here = XL._current[0]
    return rules(None) | (rules(here) if here is not None else set())


def compile_for(letters):
    if not letters:
        return None
    alts = "|".join(re.escape(x) for x in sorted(letters, key=len, reverse=True))
    return re.compile(r"(?<![\w/.-])(?:" + alts + r")" + TAIL + r"(?![\w/-])")


def pattern():
    """The read's pattern for the numbers under a rule (None with no rule)."""
    return compile_for(letters_now())


def hold(text, loc, m, findings, held):
    """The read: each number under a rule is one find, whole, once a place (a row written exactly in the database or
    the customer's list reads as it is); returns held with their spans, inside which nothing else is found."""
    rx = m.get("number_rx")
    if rx is None:
        return held
    import app_gui as A
    out = []
    for mt in rx.finditer(text):
        a, b = mt.span()
        if any(x < b and a < y for x, y in held) or mt.group(0) in m["include_db"]:
            continue
        if mt.group(0) in m["exclude_db"]:
            A.record_excluded(findings, mt.group(0), loc, m["exclude_db"])
        else:
            A.record_candidate(findings, mt.group(0), CAT, loc)
        out.append((a, b))
    return held + out


def guard(term, own=()):
    """A regex prefix that keeps a term's own search out of its numbers ((?!KF-?\\d) for KF with a rule). A number the
    effort tied to the term as its form (Keep part of it: KF-8 of KF) is a use of it: then nothing is kept out."""
    if term not in letters_now() or any(letters_of(f) == term for f in own or ()):
        return ""
    return f"(?!{re.escape(term)}-?\\d)"


def count(results, letters):
    """How many finds are numbers of the letters."""
    return sum(1 for t in (results or {}) if letters_of(t) == letters)


def hold_now(s, letters):
    """A rule just written: the letters' finds inside its numbers, in the text the last read kept in this run, come off
    the letters' count at once (with no text kept, the next read does it). Returns what to put back for Undo."""
    res = getattr(s, "results", None) or {}
    d = res.get(letters)
    cache = ((getattr(s, "last_scan", None) or {}).get("cache") or {})
    if d is None or not cache:
        return {}
    was = {letters: {k: copy.deepcopy(d[k]) for k in ("count", "locations") if k in d}}   # only what moves here
    nrx = compile_for({letters})
    lrx = re.compile(r"(?<![A-Za-z0-9])" + re.escape(letters) + r"(?:'?s)?(?![A-Za-z0-9])")
    for entry in cache.values():
        for label, text in entry.get("chunks") or []:
            if label not in (d.get("locations") or []):
                continue
            sp = [mt.span() for mt in nrx.finditer(text or "")]
            if not sp:
                continue
            hits = [mt.span() for mt in lrx.finditer(text)]
            inside = [h for h in hits if any(a <= h[0] and h[1] <= b for a, b in sp)]
            if not inside:
                continue
            d["count"] = max(0, int(d.get("count") or 0) - len(inside))
            if len(inside) == len(hits):
                d["locations"] = [x for x in d["locations"] if x != label]
    return was


def put_back(s, was):
    """Undo of hold_now."""
    res = getattr(s, "results", None)
    for t, d in (was or {}).items():
        if res is not None and t in res:
            res[t].update(d)


def says(n, letters, where):
    """The card's line (design 4)."""
    place = "in this effort" if where == "effort" else "in every effort"
    if not n:                                                      # 4.350.0 (D48): none is found yet, the rule stands
        return f"{letters} numbers will be left out {place}."
    return f"Left out {n} {letters} number{'' if n == 1 else 's'} {place}."


def on_add(s, terms, added_from=""):
    """Add on the card (design 4): for each term that can have numbers and has no rule yet, the rule on the shared
    Exclusion Lists, with no question, even when no number is found yet. Returns (line, undo or None); the line says
    when Excel had the workbook open."""
    import acrskip as SK
    import exclusionlists as XL
    have = rules(None)
    new = [t for t in terms if can_rule(t) and t not in have and (getattr(s, "results", {}).get(t) or {}).get("category", "")
           .split(" ")[0] != "Unit"]
    if not new:
        return "", None
    try:
        XL.add(XL.ACRONYMS, [row(t, added_from) for t in new])
    except PermissionError:
        return f" {XL.LOCKED}", None
    except Exception:  # noqa: BLE001  the shared folder cannot be written: the term is still added
        __import__("diag").swallowed()
        return " The shared Exclusion Lists could not be written, so its numbers were not left out.", None
    kept = {t: hold_now(s, t) for t in new}
    SK.reapply(s)
    line = " ".join(says(count(s.results, t), t, "every") for t in new)

    def undo():
        try:
            XL.remove(XL.ACRONYMS, [rule_term(t) for t in new])
        except PermissionError:
            pass
        for was in kept.values():
            put_back(s, was)
        SK.reapply(s)
    return " " + line, undo
