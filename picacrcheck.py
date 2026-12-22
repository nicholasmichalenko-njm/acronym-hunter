"""Check acronyms on a picture, read-only (4.287.0, GI-C; claude/stationkeeper-roles-direction.md, his card "Read-only
check, in app"; his words 2026-12-21 17:35 MT: the draft's scan already reads its graphics, "I don't want to do double
work", and graphics change in review rounds). The picture is read with the scan's own reader and the terms on it are
compared with the open effort's acronym list and the Wall of Truth: a term not on the list, or written in a form the
Wall of Truth says is wrong, is returned with its box so Graphics Review can outline it. Nothing is saved, decided or
kept as a training sample (call g); the draft's acronym scan stays the only place acronyms are decided. Rules only."""
import re

NOT_LISTED, WRONG = "not on the effort's list", "wrong form"
_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9&/-]*[A-Za-z0-9]|[A-Z]")


def candidates(text):
    """[(term, start, end)]: words with two or more capitals (KTV, PoP, C4ISR), as written on the picture."""
    out = []
    for m in _TOKEN.finditer(text or ""):
        t = m.group(0)
        if 2 <= len(t) <= 15 and sum(c.isupper() for c in t) >= 2 and not t.isdigit():
            out.append((t, m.start(), m.end()))
    return out


def _known(term, known, low):
    if term in known or term.casefold() in low:
        return True
    return term.endswith("s") and (term[:-1] in known or term[:-1].casefold() in low)   # KTVs: KTV's plural


def _box(line_box, text, start, end):
    """A term's part of its line's box, by its place in the line's letters."""
    x0, y0, x1, y1 = line_box
    n = max(1, len(text))
    w = x1 - x0
    return (x0 + w * start / n, y0, x0 + w * end / n, y1)


def _overlap(p, q):
    return p[0] < q[2] and q[0] < p[2] and p[1] < q[3] and q[1] < p[3]


def check(readings, known, wrong_rules):
    """readings: [(box, text, confidence, how)] (app_gui.scan_readings); known: the effort list's terms; wrong_rules:
    [(right, [wrong forms])]. Returns [{"term", "box", "why", "right"}], one per place, in reading order."""
    from acrwrong import wrong_of
    known = set(known or ())
    low = {k.casefold() for k in known}
    out = []
    for box, text, _conf, _how in readings or []:
        for term, a, b in candidates(text):
            right = wrong_of(term, wrong_rules or [])
            if right:
                why = WRONG
            elif not _known(term, known, low):
                why = NOT_LISTED
            else:
                continue
            bx = tuple(round(v, 1) for v in _box(box, text, a, b))
            if any(f["term"] == term and _overlap(f["box"], bx) for f in out):   # the same place read by two passes
                continue
            out.append({"term": term, "box": bx, "why": why, "right": right or ""})
    return out


def rules_for(rec):
    """The Wall of Truth's wrong forms: the effort's own, then the Global Wall of Truth's."""
    import acrwrong
    got = list(acrwrong.rules(rec)) if rec is not None else []
    try:
        import teamsheet
        got += [(r["right"], list(r["wrong"])) for r in teamsheet.rows() if r.get("wrong")]
    except Exception:  # noqa: BLE001  the shared workbook may be away; the effort's own still count
        __import__("diag").swallowed()
    return got


def say(found):
    """One line for the result."""
    if not found:
        return "Every term on this picture is on the effort's list, in its right form. Nothing was saved."
    off = sum(1 for f in found if f["why"] == NOT_LISTED)
    wrong = len(found) - off
    parts = ([f"{off} not on the effort's list"] if off else []) + ([f"{wrong} in a wrong form"] if wrong else [])
    return "Outlined: " + " and ".join(parts) + ". Nothing was saved; decide acronyms on the draft."
