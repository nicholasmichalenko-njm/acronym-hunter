"""Authors (4.99.0; step A1 of claude/stationkeeper-setup-to-the-author-packet-direction-2026-11-25.md, UX decision 98):
who has what out, what is back and what is late, one row per author, late first. An author is anyone who leads or
writes a section of our outline (kickoff.authors) or owns a data call (datacalls). In A1 the only thing an author can
have out is a data call; the author packet (A2 to A4) adds storyboards and questions to the same rows.

Reads the effort record and the open matrix; writes nothing and no file. Rules only (No AI); nothing leaves the PC."""
import datetime

import datacalls as DC

OPEN = ("Draft", "Sent")
ORDER = {"Sent": 1, "Draft": 2, "Answered": 3, "Placed": 4}


def key(name):
    return " ".join(str(name or "").split()).casefold()


def section_people(M):
    """{name: {"lead": [labels], "with": [labels]}} from the outline, or {} with no matrix open."""
    if M is None:
        return {}
    try:
        import kickoff as KO
        return KO.authors(M)
    except Exception:  # noqa: BLE001  a matrix the outline cannot be read from still shows the data calls
        return {}


def is_late(c, today=None):
    """A call the author has (Sent) whose due date has passed. A call not sent yet is not the author's to be late on."""
    t = (today or datetime.date.today()).isoformat()
    return c.get("status") == "Sent" and bool(c.get("due")) and c["due"][:10] < t


def rows(rec, M=None, today=None):
    """One row per author: {"name", "lead", "with", "out", "back", "late", "tosend", "next", "calls"}, late first, then
    whoever has something out (soonest due first), then by name. "out" counts every Sent call, the late ones included."""
    by = {}

    def row(name):
        name = " ".join(str(name or "").split())
        return by.setdefault(key(name), {"name": name, "lead": [], "with": [], "out": 0, "back": 0, "late": 0, "tosend": 0,
                                         "next": "", "calls": []})
    for name, d in section_people(M).items():
        if key(name):
            r = row(name)
            r["lead"], r["with"] = list(d.get("lead", [])), list(d.get("with", []))
    for c in (DC.items(rec) if rec is not None else []):
        if not key(c.get("owner")):
            continue
        r = row(c["owner"])
        r["calls"].append(c)
        st = c.get("status", "Draft")
        if st == "Sent":
            r["out"] += 1
            r["late"] += 1 if is_late(c, today) else 0
        elif st == "Draft":
            r["tosend"] += 1
        else:
            r["back"] += 1
        if st in OPEN and c.get("due") and (not r["next"] or c["due"][:10] < r["next"]):
            r["next"] = c["due"][:10]
    for r in by.values():
        r["calls"] = items(r["calls"], today)
    return sorted(by.values(), key=lambda r: (0 if r["late"] else 1, -r["late"], 0 if r["out"] else 1, r["next"] or "9999",
                                              r["name"].casefold()))


def items(calls, today=None):
    """One author's calls in the order to chase them: late, out, not sent yet, then what is back; DC-1 before DC-2."""
    return sorted(calls, key=lambda c: (0 if is_late(c, today) else ORDER.get(c.get("status", "Draft"), 2), c.get("num", 0)))


def unowned(rec):
    """Open calls nobody owns: they are on no author's row."""
    return [c for c in (DC.items(rec) if rec is not None else []) if not key(c.get("owner")) and c.get("status") in OPEN]


def _n(n, one, many=None):
    return f"{n} {one if n == 1 else (many or one + 's')}"


def line(rs, loose=0):
    """The line for the whole effort, above the rows."""
    if not rs:
        return "No authors yet." + (f" {_n(loose, 'data call has', 'data calls have')} no owner." if loose else "")
    out, back, late, tosend = (sum(r[k] for r in rs) for k in ("out", "back", "late", "tosend"))
    who = [r["name"] for r in rs if r["late"]]
    s = f"{_n(len(rs), 'author')}: {out} out, {back} back, {late} late"
    s += f" ({', '.join(who[:3])}{' and others' if len(who) > 3 else ''})." if who else "."
    if tosend:
        s += f" {tosend} not sent yet."
    if loose:
        s += f" {_n(loose, 'data call has', 'data calls have')} no owner."
    return s


def sections_text(r):
    """What a row says of the author's sections ("Leads 2, writes in 1"), and the labels for its hover."""
    parts = ([f"Leads {len(r['lead'])}"] if r["lead"] else []) + ([("Writes" if not r["lead"] else "writes") + f" in {len(r['with'])}"] if r["with"] else [])
    tip = "\n".join(([("Leads: " + "; ".join(r["lead"]))] if r["lead"] else []) + ([("Writes in: " + "; ".join(r["with"]))] if r["with"] else []))
    return ", ".join(parts), tip
