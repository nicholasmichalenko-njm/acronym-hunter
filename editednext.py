"""Copy Review's edited copy, offered as the draft's next version (4.312.0; UF-1, G7 of claude/stationkeeper-user-flows.md:
the copy was saved beside the draft and Documents never heard of it, so Formatting took it for the newest draft and
Acronyms did not). Nothing is filed until he presses the button; until then the copy is no tool's draft.

waiting(ws, path) -> {"path", "doc", "name"} or None: the newest edited copy of the file that Documents does not hold.
file(ws, offer) -> (document, "added" | "same" | "other") or None.   words(offer) -> the line.
Standard library only; rules only (No AI); nothing leaves the PC."""
import os, re

import draftoffer as DO
import draftvols as DV

BUTTON = "Add as the next draft"
COPY = re.compile(r" - edited \d{4}-\d{2}-\d{2}(?: \d{4}\.docx|(?: \((\d+)\))?\.pptx)$", re.I)   # 4.367.0 (LD-2): a deck's has its day, and (2) for
#                                                          a second one that day: the names SKP_TcStart (the macros' SKP_TeCopy) gives


# 4.358.0 (ID-1): a draft's Word copy with lost edits put back (incoming.py) is a working file until it is made the next draft
WORKING = re.compile(r" - not the current draft \d{4}-\d{2}-\d{2} \d{4}\.docx$", re.I)


def is_working(path):
    return bool(WORKING.search(os.path.basename(path or "")))


def is_copy(path):
    return bool(COPY.search(os.path.basename(path or ""))) or is_working(path)


def _made(name):
    got = COPY.search(name)
    return (name[:got.start(1) - 2], int(got[1])) if got and got[1] else (os.path.splitext(name)[0], 0)


def copies(path):
    """The edited copies beside the file, oldest first (the stamp in the name sorts by when each was made)."""
    folder, (stem, ext) = os.path.dirname(path or ""), os.path.splitext(os.path.basename(path or ""))
    if not stem or not os.path.isdir(folder):
        return []
    return [os.path.join(folder, n) for n in sorted(os.listdir(folder), key=_made)
            if n.lower().startswith(stem.lower()) and COPY.fullmatch(n[len(stem):])
            and n.lower().endswith(".pptx") == (ext.lower() in (".pptx", ".pptm"))]     # a deck beside a Word file of the same name


def loose(ws, path):
    """An edited copy Documents does not hold: not a draft yet."""
    if not is_copy(path):
        return False
    lib = DV._library(ws)
    return lib is None or not DO._on_documents(lib, path)


def waiting(ws, path):
    lib = DV._library(ws)
    got = copies(path)
    if lib is None or not got or DO._on_documents(lib, got[-1]):
        return None
    import docversions as DVS
    try:
        held = lib.find_sha(DVS.sha256_cached(path), ours=True)
    except OSError:
        held = None
    d = held[0] if held and (held[0].get("draft") or held[0].get("category") == "ours") else None
    return {"path": got[-1], "doc": d["id"] if d else "", "name": DO.name_of(lib, d) if d else "", "volume": ""}


def words(offer):
    if not offer:
        return ""
    return (f"{os.path.basename(offer['path'])} is not on Documents yet. " +
            (f"It would be the next draft of {offer['name']}." if offer["doc"] else "It would be a new draft."))


def file(ws, offer):
    return DO.file_next(ws, offer)
