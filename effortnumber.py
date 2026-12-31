"""One number for the effort (4.378.0, D103 (2); his card pick 2026-12-31: "Same number"): the A number of Effort Settings
and the Opportunity number of the effort's workbook are the same number. Typing either fills both, and headers and footers
use it. Two efforts' worth of history can hold two different ones: then neither is written over, both are shown on Effort
Settings, and the person picks.

It is kept in the effort's list (internal_no) and in its record (opportunity), as before, and in the effort's settings
(a_number) where the formatting reads it.

    two(rec, L)               (the A number, the opportunity number)
    differ(rec, L)            both are there and are not the same
    fill(ws, rec, L)          the empty one is filled from the other; False when the two differ or nothing was to do
    put(ws, rec, L, value)    one value for both. Raises when the list (open in Excel) or the record cannot be saved; both
                              are as they were then

Standard library only. Rules only (No AI); nothing leaves the PC."""
KEY = "a_number"


def _clean(v):
    return " ".join(str(v or "").split())[:200]


def two(rec, L):
    return _clean(L.internal_no if L is not None else ""), _clean(rec.data.get("opportunity"))


def differ(rec, L):
    a, b = two(rec, L)
    return bool(a and b) and a.casefold() != b.casefold()


def fill(ws, rec, L):
    a, b = two(rec, L)
    if L is None or differ(rec, L) or not (a or b):      # none in either: one kept in the settings alone is left there
        return False
    done = False
    if a != b and not (a and b):
        put(ws, rec, L, a or b); done = True
    return _hold(ws, a or b) or done


def put(ws, rec, L, value):
    value = _clean(value); before = L.internal_no if L is not None else None
    if L is not None and _clean(L.internal_no) != value:
        was, L.internal_no = L.internal_no, value
        try:
            L.pending = True
            L.save()
        except Exception:
            L.internal_no = was
            raise
    if _clean(rec.data.get("opportunity")) != value:
        old = rec.data.get("opportunity"); rec.data["opportunity"] = value
        try:
            rec.save()
        except Exception:
            rec.data["opportunity"] = old
            if L is not None and L.internal_no != before:
                L.internal_no, L.pending = before, True
                L.save()
            raise
    _hold(ws, value)
    return value


def _hold(ws, value):
    if ws is None or (ws.get(KEY) or "") == value:
        return False
    ws.set(KEY, value)
    return True
