"""4.309.0: how a saved day or time reads on screen. One style everywhere: Jan 16, and Jan 16, 2025 for another year.
What is saved, exported or typed keeps its own form (2026-01-16); only what a person reads goes through here."""
import datetime, re

_SAVED = re.compile(r"(?<![\w-])20\d\d-\d\d-\d\d(?:[T ]\d\d:\d\d(?::\d\d(?:\.\d+)?)?(?:Z|[+-]\d\d:\d\d)?)?(?![\w-]|\.\w)")      # a file's name keeps its date


def _read(text):
    t = str(text or "").strip().replace(" ", "T", 1)[:19]
    try:
        return datetime.datetime.fromisoformat(t)
    except ValueError:
        return None


def day(text, today=None):
    """'2026-01-16T09:05' -> 'Jan 16' ('Jan 16, 2025' for another year). Words that are no date come back as they are."""
    d = _read(text)
    if d is None:
        return str(text or "")
    return f"{d.strftime('%b')} {d.day}" + ("" if d.year == (today or datetime.date.today()).year else f", {d.year}")


def moment(text, today=None):
    """'2026-01-16T09:05' -> 'Jan 16, 9:05 a.m.'; a day with no time -> 'Jan 16'."""
    d = _read(text)
    if d is None or len(str(text).strip()) <= 10:
        return day(text, today)
    return f"{day(text, today)}, {d.hour % 12 or 12}:{d.minute:02d} {'a.m.' if d.hour < 12 else 'p.m.'}"


def words(text, today=None):
    """A saved line with days in it, as a person reads it: 'due 2026-12-20' -> 'due Dec 20'."""
    return _SAVED.sub(lambda m: moment(m.group(0), today), str(text or ""))
