"""Authors (4.99.0; step A1 of claude/stationkeeper-setup-to-the-author-packet-direction-2026-11-25.md, UX decision 98):
who has what out, what is back and what is late, one row per author, late first. An author is anyone who leads or
writes a section of our outline (kickoff.authors) or owns a data call (datacalls). In A1 the only thing an author can
have out is a data call; the author packet (A2 to A4) adds storyboards and questions to the same rows.

4.101.0 (A3): a storyboard that went out in a packet to the section's lead is on the lead's row. It is Out until it is
Ready for review or Approved (authorback.py sets the first when a filled one is read back), then Back; Late when the
section's due date is a date that has passed. A storyboard never sent is on no row: the send is what makes it.

4.319.0 (AU-1, open item 251; his card pick of 2026-12-23, "Add people first"): the Authors tab hands rows() the effort's
people, so everyone has a row. Someone with no section and nothing owed (waiting()) comes last and is not counted as an
author; the Overview's line does not hand them in.

Reads the effort record and the open matrix; writes nothing and no file. Rules only (No AI); nothing leaves the PC."""
import datetime

import datacalls as DC

OPEN = ("Draft", "Sent")
NO_SECTION = "No Section Yet"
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


def rows(rec, M=None, today=None, people=()):
    """One row per author: {"name", "lead", "with", "out", "back", "late", "tosend", "next", "calls", "sbs"}, late
    first, then whoever has something out (soonest due first), then by name. "out" counts every Sent call and every
    storyboard that went out and is not ready yet (4.101.0), the late ones included. people (4.319.0): names that have a
    row whatever they lead or owe, after everyone else while they have neither."""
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
    for name in people:
        if key(name):
            row(name)
    for r in by.values():
        r["sbs"] = storyboards(rec, M, r, today)
        for x in r["sbs"]:
            r["back" if x["back"] else "out"] += 1
            r["late"] += 1 if x["late"] else 0
            if not x["back"] and x["date"] and (not r["next"] or x["date"] < r["next"]):
                r["next"] = x["date"]
        r["calls"] = items(r["calls"], today)
    return sorted(by.values(), key=lambda r: (1 if waiting(r) else 0, 0 if r["late"] else 1, -r["late"], 0 if r["out"] else 1, r["next"] or "9999",
                                              r["name"].casefold()))


def has_section(r):
    return bool(r["lead"] or r["with"])


def waiting(r):
    """4.319.0: on the effort's people, with no section yet and nothing out, back or to send."""
    return not (has_section(r) or r["calls"])


def storyboards(rec, M, r, today=None):
    """The storyboards a packet carried to this author for the sections they lead: [{"code", "label", "status", "due",
    "date" (the due date when it is a date, else ''), "back", "late"}], late first, then out, then back."""
    import re
    import authorpacket as AP
    import storyboard as SB
    if rec is None or not r["lead"]:
        return []
    t = (today or datetime.date.today()).isoformat()
    mine = {c for x in AP.sends(rec, r["name"]) for c in (x.get("storyboards") or [])}
    out = []
    for lab in r["lead"]:
        code = AP.sb_code(rec, lab, make=False)
        if not code or code not in mine:
            continue
        st = SB.get(rec, lab)["status"]
        due = AP.section_due(M, lab)
        date = due[:10] if re.match(r"\d{4}-\d{2}-\d{2}", due) else ""
        back = st in AP.DONE
        out.append({"code": code, "label": lab, "status": st, "due": due, "date": date, "back": back,
                    "late": bool(date) and date < t and not back})
    return sorted(out, key=lambda x: (0 if x["late"] else 2 if x["back"] else 1, int(x["code"][3:] or 0)))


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
    more = sum(1 for r in rs if waiting(r))
    rs = [r for r in rs if not waiting(r)]
    if not rs:
        return ("1 person, with no section yet." if more == 1 else f"{more} people, none with a section yet.") + \
               (f" {_n(loose, 'data call has', 'data calls have')} no owner." if loose else "")
    out, back, late, tosend = (sum(r[k] for r in rs) for k in ("out", "back", "late", "tosend"))
    who = [r["name"] for r in rs if r["late"]]
    s = f"{_n(len(rs), 'author')}: {out} out, {back} back, {late} late"
    s += f" ({', '.join(who[:3])}{' and others' if len(who) > 3 else ''})." if who else "."
    if tosend:
        s += f" {tosend} not sent yet."
    if loose:
        s += f" {_n(loose, 'data call has', 'data calls have')} no owner."
    if more:
        s += f" {more} more {'has' if more == 1 else 'have'} no section yet."
    return s


def sections_text(r):
    """What a row says of the author's sections ("Leads 2, writes in 1"), and the labels for its hover."""
    if not has_section(r):                                        # 4.319.0
        return NO_SECTION, "Nobody has given them a section. A section's lead is set in Matrix, in its Lead column."
    parts = ([f"Leads {len(r['lead'])}"] if r["lead"] else []) + ([("Writes" if not r["lead"] else "writes") + f" in {len(r['with'])}"] if r["with"] else [])
    tip = "\n".join(([("Leads: " + "; ".join(r["lead"]))] if r["lead"] else []) + ([("Writes in: " + "; ".join(r["with"]))] if r["with"] else []))
    return ", ".join(parts), tip
