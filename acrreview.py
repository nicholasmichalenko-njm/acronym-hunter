"""Author review, a mark on a term (4.168.3, AR1; Nicholas 2026-12-09 11:19 MT: "I also need to be able to set a
definition for an item and tag it as author review"; card T22: "An Author review tick on the card").

The term is added with its definition and marked. The mark is kept with the effort among the flags (acronym_flags.json,
kind Author review, no place: acrflags keeps flags on places), so the Flagged filter and Flags (Excel) list it and the
file keeps its format. It keeps the sections of our drafts the term was found in when it was marked; the writer of each
(acrflags.writer_of, as FL2) gets the term and its definition under Terms to confirm at the top of their next author
packet, once. A term found in no section of ours stays on the list and in the export. He clears the mark on the row.

mark(ws, term, definition, places) -> the flag; marked(ws) -> {term: flag}; is_marked(ws, term); clear(ws, term) -> n;
put_back(ws, flags) -> n (Undo of clear)
for_author(ws, M, name, defs) -> [{"id", "term", "definition"}]; went(ws, ids, name)
GREEN: RG-A (open item 183), the fill of a marked term's row in the exported lists (Excel's light "good" green).
Rules only (No AI); nothing leaves the PC."""
import datetime
import uuid

import acrflags as FL

KIND = "Author review"
NONE = "No definition yet"
GREEN = "C6EFCE"
GREEN_SAYS = ("Green rows", "The meaning is marked Author review and not confirmed yet")


def _mine(f):
    return f.get("kind") == KIND and not f.get("place")


def marked(ws):
    return {f.get("term", ""): f for f in FL.flags(ws) if _mine(f)} if ws is not None else {}


def green(ws):
    """RG-A (his words 2026-12-16 10:58 MT: "Can I have select items highlighted in green upon exportn so they are
    flagged as needing review"; cards RG1 to RG3): the terms whose whole row is green in an exported list."""
    return set(marked(ws))


def of_folder(folder):
    """Another effort's marks, read from its app data folder without opening it (Every effort's list...)."""
    return type("WS", (), {"root": folder})()


def is_marked(ws, term):
    return term in marked(ws)


def _sections(places):
    out = []
    for p in places or []:
        sec = FL.section_of(p)
        if sec and sec not in out:
            out.append(sec)
    return out


def mark(ws, term, definition="", places=None):
    """Marks the term once; marking it again keeps the mark and takes the newer definition and places."""
    term = " ".join(str(term or "").split())
    if ws is None or not term or not FL._path(ws):
        return None
    d = FL._load(ws)
    note = " ".join(str(definition or "").split())
    f = next((x for x in d["flags"] if _mine(x) and x.get("term") == term), None)
    if f is None:
        f = {"id": uuid.uuid4().hex[:12], "term": term, "kind": KIND, "place": "", "file": "", "page": "", "para": None,
             "words": "", "volume": "", "section": "", "sent": [],
             "when": datetime.datetime.now().isoformat(timespec="minutes")}
        d["flags"].append(f)
    f["note"] = note
    if places is not None:
        f["sections"] = _sections(places)
    f.setdefault("sections", [])
    FL._save(ws, d)
    return f


def clear(ws, term):
    if ws is None:
        return 0
    d = FL._load(ws)
    keep = [f for f in d["flags"] if not (_mine(f) and f.get("term") == term)]
    n = len(d["flags"]) - len(keep)
    if n:
        d["flags"] = keep
        FL._save(ws, d)
    return n


def put_back(ws, kept):
    """Undo of clear (4.212.0): the flags as they were (same id, when, sections and sends), each once."""
    if ws is None or not kept:
        return 0
    d = FL._load(ws)
    have = {f.get("id") for f in d["flags"]}
    back = [dict(f) for f in kept if f and f.get("id") not in have]
    if back:
        d["flags"].extend(back)
        FL._save(ws, d)
    return len(back)


def for_author(ws, M, name, defs=None):
    """The marked terms not yet sent to this author, used in a section they write, each with the list's definition now."""
    import authorpacket as AP
    k = AP.key(name)
    out = []
    for t, f in sorted(marked(ws).items(), key=lambda x: x[0].casefold()):
        if k in [AP.key(n) for n in f.get("sent") or []]:
            continue
        if any(AP.key(FL.writer_of(M, sec)) == k for sec in f.get("sections") or []):
            out.append({"id": f["id"], "term": t, "definition": (defs or {}).get(t, f.get("note", "")) or ""})
    return out


def went(ws, ids, name):
    d = FL._load(ws)
    n = 0
    for f in d["flags"]:
        if _mine(f) and f.get("id") in ids and name not in (f.get("sent") or []):
            f["sent"] = list(f.get("sent") or []) + [name]
            n += 1
    if n:
        FL._save(ws, d)
    return n
