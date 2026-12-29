"""Acronyms' own list of documents (4.235.0, step NR2 of the Documents hub; his card N1 of 2026-12-18 19:32 MT, "In each
tool, suggested by type"; calls c, d and g).

The documents Acronyms works on are the ones added there (toollists, tool "acronyms"): picked with Select a file...
(acrselect, Acronyms' Add from Documents), from the Document chooser on Decide, or with Check it on a new draft. A
Customer document or a Draft that is not on the list is suggested in the chooser; nothing reads it until it is picked.
Scan again reads every document on the list (Scan all); a document picked from the chooser is read alone. An effort
from before keeps what Acronyms already read: the files of its last scan and every draft read are on the list.

seed(page)                 paths(page) -> the files on the list (not drafts)     volumes(page) -> its drafts' volumes
extras(page) -> [(words, data)] for the chooser: not read yet, suggested, Add from Documents...
act(page, data) -> what the pick started
Rules only (No AI); nothing leaves the PC."""
import os

import diag
import toollists as TL

TOOL = "acronyms"
ADD, SCAN = "+add", "+scan:"
ADD_WORDS = "Select a Document..."


def _lib(page):
    import draftvols as DV
    return DV._library(getattr(page.host, "ws", None))


def _effort(page):
    return getattr(page.host, "ws", None) is not None and not getattr(page, "tool", False)


def _path(lib, d):
    import app_gui as A
    v = lib.latest(d) if d.get("versions") else None
    p = lib.path_of(v) if v else ""
    return p if p and os.path.isfile(p) and os.path.splitext(p)[1].lower() in A.SUPPORTED_EXTS else ""


def _word_draft(lib, d):
    """Read as a draft. 4.371.0: a draft that is a PowerPoint deck is read as the other documents are, for its terms."""
    import draftvols as DV
    return bool(d.get("draft")) and not DV.deck_draft(lib, d)


def seed(page):
    """call g: the documents Acronyms has read (its last scan's files, every draft read) are on its list, however they
    were read; one taken out stays out."""
    ws = page.host.ws
    if not _effort(page):
        return 0
    lib = _lib(page)
    if lib is None:
        return 0
    import draftread as DR
    s = page.session
    last = ((s.last_scan or {}).get("paths") or []) if s is not None else []
    ids = [d["id"] for d in (TL.doc_of_path(lib, p) for p in last) if d is not None]
    ids += [d["id"] for d in lib.all if d.get("draft") and DR.read_of(ws, d["id"])]
    return TL.seed(ws, TOOL, ids, once=False)


def _mine(page):
    seed(page)
    return set(TL.on(page.host.ws, TOOL))


def paths(page):
    """The newest file of every document on the list that is not a draft (drafts are read as drafts)."""
    if not _effort(page):
        return []
    from . import programdocpick as PDP                # 4.295.0 (PB-B): the open program document alone
    if PDP.on(page):
        d = PDP.doc(page)
        return ([d["path"]] if d and (PDP.scanned(page) or not PDP.PD.is_word(d)) else []) + (PDP.loose(page) if d else [])
    lib = _lib(page)
    if lib is None:
        return []
    mine = _mine(page)
    out = [p for p in (_path(lib, d) for d in lib.all if d["id"] in mine and not _word_draft(lib, d)) if p]
    s = page.session                                   # a file read from outside Documents (dropped on Acronyms) has no
    last = ((s.last_scan or {}).get("paths") or []) if s is not None else []      # document: its last scan keeps it
    return out + [p for p in last if p not in out and os.path.isfile(p) and TL.doc_of_path(lib, p) is None]


def volumes(page):
    """The volumes of the drafts on the list, as Documents names them (draftvols.drafts)."""
    if not _effort(page):
        return []
    from . import programdocpick as PDP
    if PDP.on(page):
        d = PDP.doc(page)
        return [d["name"]] if PDP.PD.is_word(d) else []
    import draftvols as DV
    mine = _mine(page)
    fp = getattr(page.host, "draftacr_page", None)
    try:
        rows = DV.drafts(page.host.ws, fp.M() if fp is not None else None)
    except Exception:  # noqa: BLE001
        diag.swallowed(); rows = []
    return [r["volume"] for r in rows if r.get("doc") in mine and r.get("file")]


def _read(page, lib, d):
    """Whether Acronyms has read this document: its file is in the last scan, or (a draft) a version was read."""
    import draftread as DR
    if _word_draft(lib, d):
        return bool(DR.read_of(page.host.ws, d["id"]))
    s = page.session
    last = {os.path.normcase(p) for p in (((s.last_scan or {}).get("paths") or []) if s is not None else [])}
    p = _path(lib, d)
    return bool(p) and os.path.normcase(p) in last


def extras(page):
    if not _effort(page) or __import__("skqt.programdocpick", fromlist=["x"]).on(page):
        return []
    lib = _lib(page)
    if lib is None:
        return []
    import typemarks as T
    mine = _mine(page)
    out = []
    for d in lib.all:
        if d["id"] in mine and _path(lib, d) and not _read(page, lib, d):
            out.append((f"{d['name']} (not read yet)", SCAN + d["id"]))
    for d in TL.suggested(page.host.ws, lib, TOOL):
        if _path(lib, d):
            kind = T.NAMES["draft" if d.get("draft") else "customer"]
            out.append((f"{d['name']} (suggested: {kind})", SCAN + d["id"]))
    out.append((ADD_WORDS, ADD))
    return out


def act(page, data):
    """A pick in the chooser that is not a document to show: read one document (on the list from then on), or Add from
    Documents (Select a file...)."""
    from . import acrselect as SL
    if data == ADD:
        return SL.choose(page)
    if not str(data).startswith(SCAN):
        return None
    lib = _lib(page)
    d = lib.doc(str(data)[len(SCAN):]) if lib is not None else None
    if d is None:
        return None
    TL.add(page.host.ws, TOOL, [d["id"]])
    diag.activity("acronym_list_pick")
    if _word_draft(lib, d):
        import draftvols as DV
        fp = getattr(page.host, "draftacr_page", None)
        rows = DV.drafts(page.host.ws, fp.M() if fp is not None else None)
        vol = next((r["volume"] for r in rows if r.get("doc") == d["id"]), None)
        return SL.read(page, [(SL.DRAFT, vol, _path(lib, d))]) if vol else None
    return SL.read(page, [(SL.OTHER, d["name"], _path(lib, d))])


def doc_of(page):
    """4.236.0 (NR3): the document on Acronyms' list picked in the Document chooser (a file or one of our drafts)."""
    if not _effort(page) or __import__("skqt.programdocpick", fromlist=["x"]).on(page):
        return None
    box = getattr(page, "showing_box", None)
    data = str(box.currentData() or "") if box is not None else ""
    lib = _lib(page)
    if not data or lib is None:
        return None
    mine = _mine(page)
    if data.startswith(SCAN):
        did = data[len(SCAN):]
        return did if did in mine else None
    import draftvols as DV
    if data.startswith(DV.FROM + ": "):
        vol = data[len(DV.FROM) + 2:]
        fp = getattr(page.host, "draftacr_page", None)
        try:
            rows = DV.drafts(page.host.ws, fp.M() if fp is not None else None)
        except Exception:  # noqa: BLE001
            diag.swallowed(); rows = []
        did = next((r.get("doc") for r in rows if r.get("volume") == vol), None)
    else:
        d = TL.doc_of_path(lib, data)
        did = d["id"] if d else None
    return did if did in mine else None


def menu_on(page):
    from . import toolask
    toolask.menu_on(page.showing_box, page.host, TOOL, lambda: doc_of(page))
