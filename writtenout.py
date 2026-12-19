"""Written out (4.211.1, UO-B of claude/stationkeeper-acronyms-direction.md, "Acronyms used only once", design 5 to 7).

His answer UO1, 2026-12-16 10:51 MT: "Kept, marked Written out". A term answered Write it out here on First use (Used
once) is marked in its row's Used in volumes as "Written out in <volume>", in place of that volume. Once no volume uses
it as an acronym, its status is Written out: it stays on the effort list, is left out of the export unless ticked and
out of the checks (effort.ready), and the next draft does not ask again. The acronym used again in that volume, Keep
the acronym, Undo, or Put back in the list (effort.set_status) take the mark off.

mark(L, term, volume) -> True when the status became Written out
unmark(L, term, volume) -> True when a mark came off
settle(L, volume, report, answered) -> how many terms came back: the volume's newest reading against its marks;
    answered: the volume's Used once findings with their answers ({"term", "kind", "answered"}), whose own single
    use answered Write it out is no use
written_in(row) -> [volumes]; without_marks(text) -> Used in volumes with the marks taken off (the volumes put back)
table_words(L, volume, term) -> what the volume's Acronyms table check says for a term written out there, or ""
from_answers(s, volume, findings, got, keyof) -> how many terms changed: Used once answers (Word's too) put on the list
Rules only (No AI); nothing leaves the PC."""
import effort as E

PREFIX = "Written out in "


def _parts(text):
    return [v.strip() for v in str(text or "").split(";") if v.strip()]


def written_in(row):
    return [v[len(PREFIX):] for v in _parts((row or {}).get("Used in volumes")) if v.startswith(PREFIX)]


def without_marks(text):
    out = []
    for v in _parts(text):
        v = v[len(PREFIX):] if v.startswith(PREFIX) else v
        if v not in out:
            out.append(v)
    return "; ".join(out)


def _used(row):
    return [v for v in _parts((row or {}).get("Used in volumes")) if not v.startswith(PREFIX)]


def mark(L, term, volume):
    row = L.rows.get(term) if L is not None else None
    if row is None or not volume or row.get("Status") == E.NOT:
        return False
    parts = [v for v in _parts(row.get("Used in volumes")) if v not in (volume, PREFIX + volume)]
    row["Used in volumes"] = "; ".join(parts + [PREFIX + volume])
    L._hist(term, PREFIX + volume)
    if not _used(row) and row.get("Status") != E.WRITTEN:
        row["Status"] = E.WRITTEN
        L._hist(term, f"status {E.WRITTEN}")
        return True
    return False


def unmark(L, term, volume):
    row = L.rows.get(term) if L is not None else None
    if row is None or volume not in written_in(row):
        return False
    row["Used in volumes"] = "; ".join(volume if v == PREFIX + volume else v for v in _parts(row.get("Used in volumes")))
    if row.get("Status") == E.WRITTEN:
        row["Status"] = E.IN
        L._hist(term, f"status {E.IN} (used in {volume} again)")
    return True


def settle(L, volume, report, answered=()):
    """A term marked written out in the volume and used there again (in the text or a figure), other than its one
    Used once place answered Write it out, is In the list again for that volume."""
    if L is None or not volume:
        return 0
    rep = report or {}
    use = dict(rep.get("use") or {})
    for t, n in ((rep.get("figures") or {}).get("use") or {}).items():
        use[t] = use.get(t, 0) + n
    gone = {a.get("term") for a in answered or () if a.get("kind") == "once" and a.get("answered") in ("fix", "fixed")}
    n = 0
    for t, row in L.rows.items():
        if volume not in written_in(row) or not use.get(t):
            continue
        if t in gone and use[t] == 1:
            continue
        row["Used in volumes"] = "; ".join(v for v in _parts(row.get("Used in volumes")) if v != PREFIX + volume)
        if row.get("Status") == E.WRITTEN:
            row["Status"] = E.IN
            L._hist(t, f"status {E.IN} (used in {volume} again)")
        n += 1
    return n


def table_words(L, volume, term):
    row = L.rows.get(term) if L is not None else None
    if row is None or volume not in written_in(row):
        return ""
    return f"written out in {volume}'s text: take it out of its Acronyms table"


def answer(s, term, volume, on):
    """First use's answer on a Used once finding, kept on the effort list: Write it out here marks the term (on=True);
    Keep the acronym or Undo takes the mark off (on=False). s is the Acronyms session. Returns True when the list
    changed."""
    L = getattr(s, "effort", None) if s is not None else None
    if L is None or term not in L.rows:
        return False
    if on:
        before = (L.rows[term].get("Used in volumes"), L.rows[term].get("Status"))
        mark(L, term, volume)
        changed = before != (L.rows[term].get("Used in volumes"), L.rows[term].get("Status"))
    else:
        changed = unmark(L, term, volume)
    if changed:
        s._save_effort_list()
        s.apply_effort()
        s.save()
    return changed


def from_answers(s, volume, findings, got, keyof):
    """The Used once answers kept for First use (the app's, or Word's First Use window's taken in by
    firstusefix.merge_word), put on the effort list: fix or fixed marks the term, leave takes the mark off.
    got: {key: answer}; keyof(finding) -> key. Returns how many terms changed."""
    n = 0
    for f in findings or ():
        a = (got or {}).get(keyof(f), "")
        if f.get("kind") == "once" and a in ("fix", "fixed", "leave") and answer(s, f.get("term"), volume, a != "leave"):
            n += 1
    return n
