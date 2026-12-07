"""Flags on finds (4.137.0, step FL1 of claude/stationkeeper-acronyms-direction.md; his words 2026-12-06 21:06 MT:
"sometimes I find that things found are written incorrectly and I need to flag them for later to tell the authors or
address them"; his card answer 21:10 MT: "Flag on the find, sent in packet").

A flag is on one place, not on the term: one line on what is wrong and a kind. It is kept with the place (the file,
its page, its paragraph, the words around it) in acronym_flags.json in the effort's working folder (app only; the
macros never read it), so it stays when the term is decided. The Flagged filter on The list shows the flagged terms;
Flags (Excel) in its Export menu lists them all.

add(ws, term, place, kind, note, ...) -> flag; flags(ws) -> [flag]; terms(ws) -> {term}; remove(ws, id)
volume_of(ws, file) -> the volume whose checked draft is that file, or ""; export(ws, path) -> rows written

4.138.0 (FL2): each flag in our drafts goes to its section's writer (the Lead of the matrix section its heading names,
else a Writer) as Fixes in your section at the top of their next author packet, once (for_author, went); the next
check of that volume's draft says on Changes Fixed in this draft when the flagged words are gone, or Still there
(recheck, change_rows). A flag on a customer find stays on The list and the export (where it goes is his to say).
Rules only (No AI); nothing leaves the PC."""
import datetime
import os
import re
import uuid

FILE = "acronym_flags.json"
FORMAT = 1
KINDS = ("Spelled out wrong", "Not spelled out at first use", "Written another way", "Other")
COLS = ("Term", "Kind", "Note", "Volume", "Section", "Page", "The words around it", "Where", "Flagged")
_SEC = re.compile(r"section '([^']*)'")
FIXED, STILL = "Fixed in this draft", "Still there"


def _path(ws):
    root = getattr(ws, "root", None) or getattr(ws, "folder", None)        # an effort's workspace, or its record
    return os.path.join(root, FILE) if root else None


def _load(ws):
    import workspace as W
    p = _path(ws)
    d = W.read_json(p, {}) if p else {}
    return d if isinstance(d, dict) and isinstance(d.get("flags"), list) else {"format": FORMAT, "flags": []}


def _save(ws, d):
    import workspace as W
    p = _path(ws)
    if not p:
        return False
    d["format"] = FORMAT
    W.write_json(p, d)
    return True


def flags(ws):
    return list(_load(ws)["flags"]) if ws is not None else []


def terms(ws):
    return {f.get("term", "") for f in flags(ws)}


def of_term(ws, term):
    return [f for f in flags(ws) if f.get("term") == term]


def section_of(place):
    m = _SEC.search(place or "")
    return m.group(1) if m else ""


def volume_of(ws, file):
    """The volume whose newest checked draft is this file (Our drafts), or ""."""
    if not file or ws is None:
        return ""
    try:
        import acrchecks as AK
        for vol, snap in (AK.newest(ws) or {}).items():
            if os.path.basename(str((snap or {}).get("file") or "")).casefold() == os.path.basename(file).casefold():
                return vol
    except Exception:  # noqa: BLE001  a flag is kept without its volume
        __import__("diag").swallowed()
    return ""


def add(ws, term, place, kind, note, words="", page="", para=None, volume="", section="", file=""):
    """Keeps a flag on one place. Returns it, or None with no effort open or no term."""
    term = " ".join(str(term or "").split())
    if ws is None or not term or not _path(ws):
        return None
    file = file or re.split(r"\s+\(", place or "", 1)[0]
    f = {"id": uuid.uuid4().hex[:12], "term": term, "kind": kind if kind in KINDS else "Other",
         "note": " ".join(str(note or "").split()), "place": place or "", "file": file,
         "page": page or "", "para": para, "words": " ".join(str(words or "").split())[:400],
         "volume": volume or volume_of(ws, file), "section": section or section_of(place),
         "when": datetime.datetime.now().isoformat(timespec="minutes")}
    d = _load(ws)
    d["flags"].append(f)
    _save(ws, d)
    return f


def remove(ws, fid):
    d = _load(ws)
    n = len(d["flags"])
    d["flags"] = [f for f in d["flags"] if f.get("id") != fid]
    if len(d["flags"]) != n:
        _save(ws, d)
    return n - len(d["flags"])


def rows(ws):
    """Each flag as the export's row, in COLS order, by volume, then term."""
    out = [[f.get("term", ""), f.get("kind", ""), f.get("note", ""), f.get("volume", ""), f.get("section", ""),
            f.get("page", ""), f.get("words", ""), f.get("place", ""), f.get("when", "").replace("T", " ")] for f in flags(ws)]
    return sorted(out, key=lambda r: (r[3].casefold(), r[0].casefold(), r[8]))


def export(ws, path):
    """Flags (Excel): every flag, one row each. Returns how many."""
    import openpyxl
    from openpyxl.styles import Font
    wb = openpyxl.Workbook()
    sh = wb.active
    sh.title = "Flags"
    sh.append(list(COLS))
    for c in sh[1]:
        c.font = Font(bold=True)
    got = rows(ws)
    for r in got:
        sh.append(r)
    for col, wd in zip("ABCDEFGHI", (14, 26, 40, 22, 26, 22, 60, 40, 16)):
        sh.column_dimensions[col].width = wd
    sh.freeze_panes = "A2"
    wb.save(path)
    return len(got)


# ------------------------------------------------------------------ 4.138.0 (FL2): to the writer, and the next check
def _norm(t):
    return " ".join(re.sub(r"[^\w]+", " ", str(t or "").casefold()).split())


def _num(t):
    m = re.match(r"\s*((?:[A-Z]\.)?\d+(?:\.\d+)*)", str(t or ""))
    return m.group(1).rstrip(".") if m else ""


def writer_of(M, section):
    """The writer of the matrix section a heading names: its Lead, else a Writer; "" when no section matches."""
    if M is None or not section:
        return ""
    import kickoff as KO
    want, num = _norm(section), _num(section)
    best = ""
    for name, d in (KO.authors(M) or {}).items():
        for role in ("lead", "with"):
            for lab in d.get(role, []) or []:
                if _norm(lab) == want or (num and _num(lab) == num) or (want and _norm(lab).endswith(want)):
                    if role == "lead":
                        return name
                    best = best or name
    return best


def for_author(ws, M, name):
    """The flags in our drafts not yet sent, whose section this author writes."""
    import authorpacket as AP
    k = AP.key(name)
    return [f for f in flags(ws) if f.get("volume") and not f.get("sent_to") and AP.key(writer_of(M, f.get("section"))) == k]


def went(ws, ids, name, when=""):
    """Marks flags as sent in this author's packet (each goes once)."""
    d = _load(ws)
    n = 0
    for f in d["flags"]:
        if f.get("id") in ids and not f.get("sent_to"):
            f["sent_to"], f["sent_at"] = name, when or datetime.datetime.now().isoformat(timespec="minutes")
            n += 1
    if n:
        _save(ws, d)
    return n


def recheck(ws, volume, path):
    """After a check of a volume's draft: each flag in that volume made before it says Fixed in this draft when its
    words are no longer in the draft, or Still there. Returns how many were checked."""
    import acrfix as AFX
    try:
        text = _norm(AFX.draft_text(path))
    except Exception:  # noqa: BLE001  the flags stay as they were
        __import__("diag").swallowed()
        return 0
    d = _load(ws)
    n = 0
    now = datetime.datetime.now().isoformat(timespec="minutes")
    for f in d["flags"]:
        if f.get("volume") == volume and f.get("words"):
            f["state"] = STILL if _norm(f["words"]) in text else FIXED
            f["checked"] = now
            n += 1
    if n:
        _save(ws, d)
    return n


def change_rows(ws):
    """The Changes tab's lines for flags checked again: {"volume", "kind", "term", "said"}."""
    return [{"volume": f.get("volume", ""), "kind": f["state"], "term": f.get("term", ""),
             "said": f"{f.get('kind', '')}: {f.get('note') or f.get('words', '')[:80]}"
                     + (f" (sent to {f['sent_to']})" if f.get("sent_to") else "")}
            for f in flags(ws) if f.get("state") in (FIXED, STILL)]
