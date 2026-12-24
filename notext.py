"""LR3 (4.166.0, claude/stationkeeper-acronyms-direction.md, Learning from his decisions): No text here, everywhere.
Not text on a find read from a picture also puts that reading on this PC's ignored readings in pictures
(config/ocr_ignore.csv, the list Stationkeeper Training's Not text writes), so a speck read as "II" is not read again
in the next effort. Acronyms > Show > Skipped and corrected terms... lists them, each with Take off. Only text read
from a picture is ever dropped; typed document text never is. These readings do not change the reader's signature
(app_gui.ocr_signature), so a Not text never makes the kept picture text of every effort stale: they apply to pictures
read from then on. Rules only (No AI); nothing leaves the PC."""
import datetime
import app_gui as A

NOTE = "Not text, Acronyms page"


def rows():
    """[[reading, note]] on this PC, as kept."""
    return A.read_ocr_ignore_rows()


def add(reading, where=""):
    """Puts one reading on the list (the same reading once, case and width folded). True when it was added."""
    reading = " ".join(str(reading or "").split())
    key = A.fold(reading).strip()
    if not key:
        return False
    have = rows()
    if any(A.fold(r[0]).strip() == key for r in have):
        return False
    have.append([reading, f"{NOTE} {datetime.date.today().isoformat()}" + (f", {where}" if where else "")])
    A.write_ocr_ignore_rows(have)
    A.refresh_ocr_ignore()
    return True


def from_find(session, term):
    """Not text on a find: the reading goes on the list unless the term has a known meaning (the effort's list, the
    customer's list, the Acronym Database), since a real term on its own in a diagram would then be dropped too."""
    import acrsuggest as AS
    d = (getattr(session, "results", None) or {}).get(term) or {}
    if AS.suggestions(d):
        return False
    try:
        return add(term)
    except OSError:                       # the list is open in Excel: the Not a term still stands
        import diag
        diag.swallowed()
        return False


STATUS = "Not text in pictures (this PC)"


def apply(results):
    """WF4 (4.167.1; walk 1, item 11): a term marked Not text from the Acronyms page is left out of a later scan where
    every place it was found is a picture and the effort has not decided it, even where the reader read it inside a
    longer line or from readings kept from before (the list itself drops only a whole line read as exactly that).
    A term taken off the list comes back. Returns how many were left out."""
    try:
        on = {A.fold(r[0]).strip() for r in rows() if r[1].startswith(NOTE)}
    except OSError:
        return 0
    n = 0
    for t, d in (results or {}).items():
        mine = d.get("status") == STATUS
        locs = [l for l in d.get("locations") or [] if l]
        hit = A.fold(t).strip() in on and locs and all(A.loc_kind(l) == "figure" for l in locs) and not d.get("effort")
        if hit and not mine and not d.get("excluded"):
            d.update(excluded=True, status=STATUS, not_text_was=d.get("status", ""))
            n += 1
        elif mine and not hit:
            d["excluded"] = False
            d["status"] = d.pop("not_text_was", "")
    return n


def take_mine(reading):
    """4.317.0: Bring It Back. Takes off only what Not text on the Acronyms page put there; a row another tool put on the
    list stays. Returns (the rows taken off, True when the reading is still on the list)."""
    key = A.fold(str(reading)).strip()
    try:
        have = rows()
        same = [r for r in have if A.fold(r[0]).strip() == key]
        off = [r for r in same if r[1].startswith(NOTE)]
        if off:
            A.write_ocr_ignore_rows([r for r in have if r not in off])
            A.refresh_ocr_ignore()
    except OSError:                       # the list is open in Excel
        import diag
        diag.swallowed()
        return [], True
    return off, len(same) > len(off)


def put_back(taken):
    """Undo of take_mine: the same rows, note and all."""
    have = rows()
    new = [r for r in taken if r not in have]
    if new:
        A.write_ocr_ignore_rows(have + new)
        A.refresh_ocr_ignore()


def remove(readings):
    """Take off: those readings are read again in pictures from the next scan. Returns how many came off."""
    keys = {A.fold(str(r)).strip() for r in readings}
    have = rows()
    keep = [r for r in have if A.fold(r[0]).strip() not in keys]
    if len(keep) != len(have):
        A.write_ocr_ignore_rows(keep)
        A.refresh_ocr_ignore()
    return len(have) - len(keep)
