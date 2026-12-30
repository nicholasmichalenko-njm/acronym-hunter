"""Picking a document in Shred extracts it (4.1.0; claude/stationkeeper-shred-plan-4.1.md, step 3). The document list on
Shred > Requirements names every customer document that builds the matrix; one not extracted yet reads "(not extracted
yet)". Picking it extracts it at once, in the background, with no question: its initial and type come from Documents or
are suggested, a new matrix goes where Settings > Folders and file names puts it, and the structure starts the usual way.
The extract's progress, Stop and how it ended show on Shred (the panel that was on the Extract tab), and the document
opens when it is done. The Extract tab is gone; go("read") lands on Shred.
4.234.0 (step NR1 of the Documents hub, his cards N1 and N4 of 2026-12-18): nothing is extracted by itself. The window's
timer no longer extracts every Customer document nor scans them for acronyms (auto_tick and auto_scan are gone); a
document is extracted when picked here, and a newer version or a replaced file of one already in the shred is listed
here as new and read when picked (offers, take).
4.235.0 (step NR2, his card N1 "In each tool, suggested by type"; calls c, d, g): the list is Shred's own (toollists):
the documents added there, then the Customer documents not on it as suggested (picked: added and extracted), then Add
from Documents... for any other document. An effort from before keeps what is already in the shred on the list.

Rules only (No AI); nothing leaves the PC."""
import os
import diag
from counted import s as _pl

TAIL = " (not extracted yet)"
HINT = "Nothing is extracted until you pick it. Pick a document above to extract it and see its pages."


def _lib(host):
    import docversions as DV
    return DV.Library(host.ws.p("documents")).load() if host.ws is not None else None


SUGG = " (suggested: Customer Doc)"
ADD = "Select a Document..."
EXTS = (".docx", ".pdf", ".xlsx", ".pptx")


def _seed(host, lib):
    """call g (4.235.0): every document in the shred is on Shred's list (not one taken out)."""
    import toollists as TL
    ws = host.ws
    have = {f.lower() for f in (host.review.files() if host.review is not None else [])}
    TL.seed(ws, "shred", [d["id"] for d in lib.all if any(v.get("file", "").lower() in have for v in d.get("versions", []))], once=False)


def _readable(lib, d):
    v = d["versions"][-1] if d.get("versions") else None
    p = (v or {}).get("path", "") or (lib.path_of(v) if v else "")
    return p if p and os.path.isfile(p) and p.lower().endswith(EXTS) else ""


def pending(host, versions=False):
    """[(label, doc id, path)]: the documents on Shred's list not extracted yet (4.235.0, NR2: Shred's own list; it was
    every customer document marked For the shred, 4.25.2). A newer version of a document already extracted is not one
    of them: it comes in through newversion (decision 9), so its unchanged sentences never appear twice. versions=True:
    only those newer versions."""
    import toollists as TL
    lib = _lib(host)
    if lib is None:
        return []
    _seed(host, lib)
    have = set(host.review.files()) if host.review is not None else set()
    mine = set(TL.on(host.ws, "shred"))
    out = []
    for d in lib.all:
        if d["id"] not in mine:
            continue
        path = _readable(lib, d)
        if not path or os.path.basename(path) in have:
            continue
        older = any(v.get("file") in have for v in d.get("versions", [])[:-1])
        if older == versions:
            out.append((d["name"] + TAIL, d["id"], path))
    return out


def suggested(host):
    """[(label, doc id)]: Customer documents not on Shred's list (shown as suggested; picked, added and extracted)."""
    import toollists as TL
    lib = _lib(host)
    if lib is None:
        return []
    _seed(host, lib)
    return [(d["name"] + SUGG, d["id"]) for d in TL.suggested(host.ws, lib, "shred") if _readable(lib, d)]


NEW = " (new version: pick to read it)"


def offers(host):
    """4.234.0 (NR1, his card N4 of 2026-12-18 20:10 MT: "Offer it, one click"): [(label, doc id)] for a document already
    in the shred that has something new to read: a newer version (newversion) or its file replaced (docmanage.reread).
    Nothing reads them by itself any more (the window's timer did, 4.2.0 to 4.233.0); each is listed on Shred and read
    when picked."""
    import docversions as DV
    lib = _lib(host)
    if lib is None:
        return []
    out = [(name[:-len(TAIL)], did) for name, did, _p in pending(host, versions=True)]
    have = set(host.review.files()) if host.review is not None else set()
    for d in lib.docs:
        v = lib.latest(d)
        if v is not None and v.get("reread") and v.get("file") in have and d["id"] not in {x for _n, x in out}:
            out.append((d["name"], d["id"]))
    return [(n + NEW, did) for n, did in out]


def take(host, doc_id):
    """Read what offers() offered for this document: its newer version, or its replaced file. Returns the worker."""
    from . import docmanage as DM
    w = DM.reread(host, doc_id)
    if w is not None:
        return w
    import newversion as NV
    return NV.extract(host, doc_id)


def _none_yet(page):
    """Nothing extracted: no matrix, or one with only the sections typed on Setup (4.367.0, D83: it counted as extracted, so
    the list stood on a document nobody had picked, and picking it did nothing)."""
    return page.R is None or not page.R.files()


def fill(page):
    """Add the documents to extract to Shred's document list (signals blocked by the caller). Returns {label: doc id}."""
    try:
        ents = pending(page.host)
    except Exception:
        diag.swallowed()
        ents = []
    try:
        ents = ents + [(lab, did, "") for lab, did in offers(page.host)] + [(lab, did, "") for lab, did in suggested(page.host)]
    except Exception:
        diag.swallowed()
    if page.host.ws is not None:
        ents = ents + [(ADD, ADD, "")]                     # 4.235.0 (NR2, call c): any document, from Documents
    page.extract_entries = {}
    if ents and page.files.count():
        page.files.insertSeparator(page.files.count())
    for lab, did, _p in ents:
        page.files.addItem(lab)
        page.extract_entries[lab] = did
    if _none_yet(page):                         # nothing extracted: the list asks for a pick, the page says how
        page.files.setCurrentIndex(-1)
        real = [e for e in ents if e[1] != ADD]
        page.files.setPlaceholderText("Pick a document to shred" if real else "No documents on Shred yet")
        page.note.setText(HINT if real else "Pick Select a Document... in the list above to choose the documents to shred. "
                          "Customer documents are suggested here.")
    else:                                       # 4.94.0: a matrix is open, so the list shows its document, never an earlier
        page.files.setPlaceholderText("")       # effort's "No customer documents yet" (Qt picks no row while a placeholder is set)
        if page.files.currentIndex() < 0 and page.files.count():
            page.files.setCurrentIndex(0)
    return page.extract_entries


def extract(page, doc_id, out=None):
    """Extract one document now, in the background, and open it in Shred when done. Returns the worker or None."""
    h = page.host
    rp = h.read_page
    if rp.running():
        h.status("An extract is running. Wait for it to finish, or press Stop.")
        return None
    if doc_id == ADD:                                     # 4.235.0 (NR2, call c)
        from . import toolpick as TP
        page.files.blockSignals(True); page.files.setCurrentIndex(-1 if _none_yet(page) else 0); page.files.blockSignals(False)
        return TP.choose(page, "shred")
    import toollists as TL
    if any(did == doc_id for _l, did in suggested(h)):    # suggested: on Shred's list once picked, then extracted
        TL.add(h.ws, "shred", [doc_id])
    ent = next((e for e in pending(h) if e[1] == doc_id), None)
    if ent is None and any(did == doc_id for _l, did in offers(h)):       # 4.234.0 (NR1): a new version, read when picked
        w = take(h, doc_id)
        if w is not None:
            page.note.setText("Reading the new version. Text that stayed keeps its pieces; it opens here when it is done.")
            diag.activity("shred_new_version_on_pick")
        return w
    if ent is None:
        h.status("That document is extracted already, or it is left out.")
        return None
    name, path = ent[0][:-len(TAIL)], ent[2]
    if out is None and h.review is None:
        out = h.out_path("compliance_matrix")
        if out:
            os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    rp.refresh()
    f = os.path.basename(path)
    rp._then = lambda: open_after(page, f)
    w = rp.read(paths=[path], out=out, identities="suggested", start="auto")
    if w is None:
        rp._then = None
        return None
    page.note.setText(f"Extracting {name}. It opens here when it is done; you can keep working meanwhile.")
    diag.activity("shred_extract_on_pick")
    return w


def extract_paths(host, paths, then_file="", out=None, go=True):
    """Extract several documents (Documents' Open in Shred, before any matrix): no question, the first opens after.
    4.235.0 (NR2): sent to Shred, so on Shred's list."""
    try:
        import toollists as TL
        lib = _lib(host)
        TL.add(host.ws, "shred", [d["id"] for d in (TL.doc_of_path(lib, p) for p in paths) if d is not None])
    except Exception:
        diag.swallowed()
    rp = host.read_page
    if rp.running():
        host.status("An extract is running. Wait for it to finish, or press Stop.")
        return None
    if out is None and host.review is None:
        out = host.out_path("compliance_matrix")
        if out:
            os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    rp.refresh()
    page = host.assign_page
    rp._then = (lambda: open_after(page, then_file)) if then_file else None
    w = rp.read(paths=paths, out=out, identities="suggested", start="auto")
    if w is None:
        rp._then = None
    elif go:
        host.go("assign")
    else:
        host.status(f"Extracting {len(paths)} document{_pl(len(paths))} for the shred, in the background.")
    return w


def extract_file(host, f):
    """Extract a file by name (Text check's Next, Verify's read it again): a document not extracted yet is extracted;
    one extracted already is read again, every decision kept. Opens it in Shred when done. Returns the worker or None."""
    import compliance_read as CR
    page = host.assign_page
    lib = _lib(host)
    d = lib.doc_of_file(os.path.basename(f)) if lib is not None else None
    if d is not None and any(did == d["id"] for _l, did, _p in pending(host)):
        host.go("assign")
        return extract(page, d["id"])
    path = next((p for _n, _l, p in CR.effort_docs(host.ws) if os.path.basename(p) == os.path.basename(f)), "")
    if not path:
        host.status(f"{os.path.basename(f)} is not one of the customer documents: add it in Documents.")
        return None
    return extract_paths(host, [path], then_file=os.path.basename(path))


def open_after(page, f):
    page.note.setText("")
    page.load_files_keep()
    if page.R is not None and f in page.R.files():
        was = page.file
        page.files.setCurrentText(f)
        if page.file == was and not __import__("skqt.shredpages", fromlist=["x"]).fresh(page):
            page.open_file(f)                   # 4.367.0 (D83): the list stood on it already, so no change opened it (or
                                                # drew what was just read). 4.375.0 (E35): not a second time
    return f


def doc_of(page):
    """4.236.0 (NR3): the document on Shred's list picked in the document list, or None (Add, a suggestion, a separator)."""
    import docversions as DV
    import toollists as TL
    h = page.host
    if getattr(h, "ws", None) is None:
        return None
    lab = page.files.currentText()
    lib = DV.Library(h.ws.p("documents")).load()
    did = (getattr(page, "extract_entries", {}) or {}).get(lab)
    if did is None:
        d = TL.doc_of_path(lib, lab)
        did = d["id"] if d else None
    return did if did and did != ADD and TL.has(h.ws, "shred", did) else None


def menu_on(page):
    from . import toolask
    toolask.menu_on(page.files, page.host, "shred", lambda: doc_of(page))
