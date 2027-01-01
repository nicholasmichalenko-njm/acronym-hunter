"""Word's own heading numbers for a file shredded before the app read them (4.381.0, D102; the numbers: wordnumbers.py). An
effort under way never changes by itself: its rows keep "para 35" until the person takes the offer on Shred (skqt/numberline.py).

The file is read twice, without Word's numbers as the app used to and with them, so what differs is known piece by piece.
Only a row that still holds just what the app's own reader wrote is changed, and only its section and the section's title:
its words, marks, ID and place stay, and a section anyone typed is left alone. No AI; nothing leaves the PC."""
import os
import zipfile

import compliance as C
import setupdoc as SD

LEFT = "word_numbers_left"                                # the setup's list of the files the person left as they are
BUTTON, NO = "Add the Section Numbers", "Leave as They Are"
TIP = ("Only the section of each piece changes; its marks, notes and ID stay. Undo puts it back. A setup made after this prints "
       "the numbers, so its references read as changed from the last one")


def path(M, file):
    """The Word file the offer would read, or "": another kind, an older version, turned down, gone, or not numbered by Word."""
    St = SD.setup_of(M)
    if not (file or "").lower().endswith(".docx") or file in (St.get("superseded") or []) or file in (St.get(LEFT) or []):
        return ""
    p = M.path_of(file)
    try:
        with zipfile.ZipFile(p) as z:
            return p if "word/numbering.xml" in z.namelist() else ""
    except (OSError, ValueError, zipfile.BadZipFile):
        return ""


def sha(M, file):
    return next((s[1] for s in reversed(M.sources) if s and s[0] == file and len(s) > 3 and s[3] == M.path_of(file)), "")


def read(p, file, was):
    """(what each piece's section was and is, the headings now), or None: the file is not the one that was shredded.
    The slow part; it touches nothing of the matrix, so it can run on a worker thread."""
    import app_gui as A
    import compliance_read as CR
    if CR.sha256(p) != was:
        return None
    chunks = A.rfp_chunks(p)
    if not any(getattr(t, "numbers", None) for _w, t in chunks):
        return None
    heads, by = [], {}
    now = C.extract([(file, chunks)], heads)
    for a, b in zip(C.extract([(file, [(w, str(t)) for w, t in chunks])]), now):
        by.setdefault(b["key"], []).append(((a["section"], a["section_title"]), (b["section"], b["section_title"])))
    return by, heads


def compare(M, file, data):
    """{"rows": [(id, was, now)], "heads"} of the rows that would change, or None."""
    if not data:
        return None
    by, heads = data
    mine, out = {}, []
    for it in M.items:
        if it.get("file") == file:
            mine.setdefault(it.get("key"), []).append(it)
    for key, rows in mine.items():
        pairs = by.get(key) or []
        if len(rows) != len(pairs):                       # the same words more than once, and not all still here: which is not known
            pairs = pairs[:1] * len(rows) if len(set(pairs)) == 1 else []
        out += [(it["id"], was, now) for it, (was, now) in zip(rows, pairs)
                if was != now and (it.get("section") or "", it.get("section_title") or "") == was]
    order = {it["id"]: k for k, it in enumerate(M.items)}
    return {"rows": sorted(out, key=lambda r: order[r[0]]), "heads": heads} if out else None


def find(M, file):
    p = path(M, file)
    return compare(M, file, read(p, file, sha(M, file))) if p else None


def words(got):
    if not got:
        return ""
    n = len(got["rows"])
    num, title = next((now for _i, _w, now in got["rows"] if now[0]), ("", ""))
    return (f"Word numbers the headings of this document, and {n:,} piece{' does' if n == 1 else 's do'} not show that number yet"
            + (f" (the first is {num}{' ' + title if title else ''})." if num else "."))


def take(M, file, got):
    """The numbers go on the rows, and the file's headings are listed with them. Returns how many rows changed."""
    want = {i: (was, now) for i, was, now in got["rows"]}
    n = 0
    for it in M.items:
        was, now = want.get(it["id"], (None, None))
        if now and it.get("file") == file and (it.get("section") or "", it.get("section_title") or "") == was:
            it["section"], it["section_title"] = now
            n += 1
    have = {(h.get("num"), h.get("title")) for h in got["heads"]}
    at = next((k for k, h in enumerate(M.headings) if h.get("file") == file), len(M.headings))
    kept = [h for h in M.headings if h.get("file") != file or (h.get("num"), h.get("title")) not in have]
    M.headings[:] = kept[:at] + [dict(h) for h in got["heads"]] + kept[at:]
    M.log("matrix", f"{file}: Word's section numbers added to {n} piece{'' if n == 1 else 's'}")
    M.pending = True
    return n


def no(M, file):
    left = SD.setup_of(M).setdefault(LEFT, [])
    if file not in left:
        left.append(file)
    M.log("matrix", f"{file}: left without Word's section numbers")
    M.pending = True
