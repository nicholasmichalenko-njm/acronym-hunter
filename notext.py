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
    customer's list, this PC's database), since a real term on its own in a diagram would then be dropped too."""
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


def remove(readings):
    """Take off: those readings are read again in pictures from the next scan. Returns how many came off."""
    keys = {A.fold(str(r)).strip() for r in readings}
    have = rows()
    keep = [r for r in have if A.fold(r[0]).strip() not in keys]
    if len(keep) != len(have):
        A.write_ocr_ignore_rows(keep)
        A.refresh_ocr_ignore()
    return len(have) - len(keep)
