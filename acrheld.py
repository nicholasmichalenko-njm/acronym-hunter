"""A term on the effort list holds its pieces (PT-A; his words 2026-12-16 10:53 MT: "In the example of Eb/N0, this is a
single unit of measurement. The app detects just the N0 but I don't have a way of saying this is part of Eb/N0 and any
subsequent search needs to know this. only if N0 appears alone can it then become a candidate.").

Every term In the list of the open effort (and its other writings) that has a piece the reader could find alone (a
term with a slash, a hyphen, a space or a digit before a letter: Eb/N0, C/N0, OC-N) is looked for by its letters in
every read of the effort, longest first, as the database's terms are. Where it is written, its pieces are not finds:
N0 inside Eb/N0 counts for Eb/N0 only (count, first use, Used once, Used in volumes). N0 written alone is found and
decided as usual. Taking Eb/N0 off the list (or Not a term) gives the next read N0 inside it again. The rule is the
effort list itself, so it holds on every page, every file and every later draft of this effort, and no other effort.

use(s) tells the module which session is open (before a read, and when the list changes); terms() the held terms;
pattern() the read's pattern; guard(term) a regex prefix that keeps a term's own search out of the held terms around it
(the draft checks and first use); hold_now(s, whole) moves the pieces' finds into a term just put on the list, from the
text the last read kept. Rules only (No AI); nothing leaves the PC."""
import re
import weakref

_SESSION = None
_EDGE = r"(?<![^\W\d_])"            # as the database's terms: no letter before (a digit may touch a unit)
_TAIL = r"(?:'?s)?(?!\w)"


def use(s):
    """The open session (None: no effort, nothing held)."""
    global _SESSION
    _SESSION = weakref.ref(s) if s is not None else None


def _session():
    return _SESSION() if _SESSION is not None else None


def holds(term):
    """True when the term has a piece the reader could find alone: a character that is not a letter or a digit
    (Eb/N0, OC-N, Wi Fi), or a digit right before a letter (3QRX)."""
    t = str(term or "")
    return len(t) >= 3 and (any(not c.isalnum() for c in t) or bool(re.search(r"\d[^\W\d_]", t)))


def held_of(s):
    """{held term: its row's Type} for the session's effort list: rows In the list and their other writings."""
    L = getattr(s, "effort", None) if s is not None else None
    if L is None:
        return {}
    import effort as E
    import acrsought as SO
    out = {}
    rows = getattr(L, "rows", None) or {}
    for t, r in rows.items():
        if r.get("Status") != E.IN:
            continue
        kind = (r.get("Type") or "").strip()
        if holds(t):
            out[t] = kind
        try:
            import app_gui as A
            for a in A.parse_alts(r.get("Alt forms", "")):
                if holds(a):
                    out.setdefault(a, kind)
        except Exception:                                         # noqa: BLE001  a row the list cannot parse
            pass
    for form, base in (getattr(s, "forms", None) or {}).items():   # A form of... (FY27 of FY): held with its term
        if (rows.get(base) or {}).get("Status") == E.IN and holds(form) and not SO.is_split(s, form):   # 4.297.0 (FP-A)
            out.setdefault(form, (rows.get(base) or {}).get("Type", ""))
    return out


_MEMO = [None, {}]


def terms():
    """held_of the open session, worked out again only when its list or forms change (the draft checks ask per term)."""
    s = _session()
    L = getattr(s, "effort", None) if s is not None else None
    if L is None:
        return {}
    sig = (id(L), tuple((t, r.get("Status"), r.get("Alt forms"), r.get("Type")) for t, r in (getattr(L, "rows", None) or {}).items()),
           tuple(sorted((getattr(s, "forms", None) or {}).items())), str((getattr(s, "rules_extra", None) or {}).get("sought")))
    if _MEMO[0] != sig:
        _MEMO[0], _MEMO[1] = sig, held_of(s)
    return dict(_MEMO[1])


def compile_terms(held):
    if not held:
        return None
    alts = "|".join(re.escape(t) for t in sorted(held, key=len, reverse=True))
    return re.compile(_EDGE + "(" + alts + ")" + _TAIL)


def pattern():
    """(the read's pattern for the held terms or None, {term: category for a new find})."""
    held = terms()
    cats = {t: (k if k in ("Acronym", "Abbreviation", "Unit", "Symbol") else "Acronym") + " (Candidate)" for t, k in held.items()}
    return compile_terms(held), cats


def _piece_at(whole, part):
    """The places in whole where part sits as a piece (no letter or digit joined to it on either side)."""
    out = []
    for m in re.finditer(re.escape(part), whole):
        a, b = m.span()
        if (a == 0 or not whole[a - 1].isalnum()) or (whole[a - 1].isdigit() and part[:1].isalpha()):
            if b == len(whole) or not whole[b].isalnum():
                if (a, b) != (0, len(whole)):
                    out.append(a)
    return out


def _own_forms(term):
    """The open session's writings that are the term itself: its forms (QVRA-8 of QVRA, FY27 of FY) and its row's other
    writings. A use of one of them is a use of the term, so they never hold the term out."""
    s = _session()
    if s is None:
        return set()
    out = {f for f, base in (getattr(s, "forms", None) or {}).items() if base == term}
    L = getattr(s, "effort", None)
    r = ((getattr(L, "rows", None) or {}).get(term) or {}) if L is not None else {}
    if r.get("Alt forms"):
        try:
            import app_gui as A
            out.update(A.parse_alts(r.get("Alt forms", "")))
        except Exception:                                         # noqa: BLE001  a row the list cannot parse
            pass
    return out


def guard(term, held=None):
    """A regex prefix put before a term's own search: no match where the term is a piece of a held term around it
    ((?!(?<=Eb/)N0) for N0 in Eb/N0). "" when nothing holds it."""
    held = terms() if held is None else held
    own = _own_forms(term)
    out = []
    for h in held:
        if h == term or len(h) <= len(term) or h in own:     # QVRA-8 tied to QVRA is a use of QVRA, not a hold on it
            continue
        for a in _piece_at(h, term):
            before, after = h[:a], h[a:]
            out.append("(?!" + (f"(?<={re.escape(before)})" if before else "") + re.escape(after) + ")")
    return "".join(dict.fromkeys(out)) + __import__("docnumbers").guard(term, own)   # 4.275.0 (DN-A): KF in KF-2201 is no use


def outside(term, text):
    """The starts of the term in text that are not inside a held term (for counting a use)."""
    rx = re.compile(r"(?<![A-Za-z0-9])" + guard(term) + re.escape(term) + r"s?(?![A-Za-z0-9])")
    return [m.start() for m in rx.finditer(text or "")]


def record(findings, term, cat, loc, m):
    """A held term found by its letters: known as the database knows it, else a find of the row's type (the effort list
    then gives it its row)."""
    import app_gui as A
    if term in m["include_db"]:
        A.record_included(findings, term, loc, m["include_db"])
    elif term in m["exclude_db"]:
        A.record_excluded(findings, term, loc, m["exclude_db"])
    else:
        A.record_candidate(findings, term, cat, loc)


def spans(text, loc, m, findings):
    """The read: each held term written in the text is a find (record); returns its spans, inside which no other
    pattern finds anything."""
    rx = m.get("held_re")
    if rx is None:
        return []
    out = []
    for mt in rx.finditer(text):
        term = mt.group(1)
        record(findings, term, (m.get("held_cats") or {}).get(term, "Acronym (Candidate)"), loc, m)
        out.append(mt.span(1))
    return out


def hold_now(s, whole):
    """A term just put on the list (Add selected as a term): its pieces' finds inside it, in the text the last read kept
    in this run, move to it at once, with their places. Returns {piece: finds moved}. With no text kept (the app was
    started after the read) nothing moves here; the next read holds it."""
    out = {}
    if not holds(whole):
        return out
    cache = ((getattr(s, "last_scan", None) or {}).get("cache") or {})
    res = getattr(s, "results", None) or {}
    pieces = [p for p in res if p != whole and _piece_at(whole, p)]
    if not cache or not pieces:
        return out
    wrx = compile_terms({whole: ""})
    wd = res.get(whole)
    total = 0
    for entry in cache.values():
        for label, text in entry.get("chunks") or []:
            sp = [mt.span(1) for mt in wrx.finditer(text or "")]
            if not sp:
                continue
            total += len(sp)
            if wd is not None and label not in wd.setdefault("locations", []):
                wd["locations"].append(label)
                if not wd.get("manual"):
                    wd["count"] = int(wd.get("count") or 0) + len(sp)
            for p in pieces:
                d = res.get(p) or {}
                if label not in (d.get("locations") or []):
                    continue
                prx = compile_terms({p: ""})
                hits = [mt.span(1) for mt in prx.finditer(text)]
                inside = [h for h in hits if any(a <= h[0] and h[1] <= b for a, b in sp)]
                if not inside:
                    continue
                d["count"] = max(0, int(d.get("count") or 0) - len(inside))
                if len(inside) == len(hits):
                    d["locations"] = [x for x in d["locations"] if x != label]
                out[p] = out.get(p, 0) + len(inside)
    if wd is not None and wd.get("manual"):          # added by hand: its count is every place it is written
        wd["count"] = max(int(wd.get("count") or 0), total)
    for p in out:
        d = res.get(p) or {}
        if not d.get("locations"):
            d["part_of"] = whole
            d["status"] = f"Part of {whole}"
            d["count"] = 0
    return out
