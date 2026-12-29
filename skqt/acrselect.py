"""Acronyms > Decide, the empty page's way in (4.187.7). Nicholas, 2026-12-14 10:55 MT: "Upon going to the acronyms menu
page, it shouldn't start with Read again. It should be select a file and another button for add a file".

The empty Decide page has one button, Select a Document... (main; Select a file... before 4.338.0), listing the effort's own documents (the customer's, then
our drafts, as Documents holds them) to tick and read. 4.338.0 (AD-3): the window is docpicker's, the one
every tool has; Add a File From This PC... is in it.

4.217.0 (fix; Nicholas, 2026-12-17 14:49 MT, on 4.207.0: "when I try to select a file in acronyms, it claims there are no
files in the effort ... I already added them to the documents tab"): the list held only the customer's documents and
files typed Draft, so an effort whose Documents held only other files (Reference, no type, ours, a file in the
customer's folder kept for reference) said it had none. Every readable document in Documents is now listed; the
others come last, under "Other documents in this effort".

files(page) -> [(kind, name, path)]: kind "Customer", "Draft" (a draft's name is its volume) or "Other"
read(page, picked) -> what the reading started: the customer's and the other documents are read with the files read
    before, each draft picked is read as a draft (First use and Changes keep its reading). 4.235.0 (NR2): what is
    picked goes on Acronyms' own list (toollists); this window is Acronyms' Select a Document
choose(page, run=True) -> the dialog; run False (tests) leaves it open as page._select_dialog
Plain Qt; rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtWidgets import QDialog

import diag

CUSTOMER, DRAFT, OTHER = "Customer", "Draft", "Other"
HEADS = {CUSTOMER: "The customer's documents", DRAFT: "Our drafts", OTHER: "Other documents in this effort"}
OTHER_HEAD = HEADS[OTHER]


def _others(page, skip):
    """The newest file of every other document in Documents that can be read and is on this PC."""
    import app_gui as A
    import draftvols as DV
    lib = DV._library(getattr(page.host, "ws", None)) if not getattr(page, "tool", False) else None
    out = []
    for d in (lib.all if lib is not None else []):
        if d.get("category", "customer") == "customer" or d.get("draft") and not DV.deck_draft(lib, d):   # 4.371.0: a deck is read here
            continue
        v = lib.latest(d)
        p = lib.path_of(v) if v else ""
        if p and os.path.isfile(p) and os.path.splitext(p)[1].lower() in A.SUPPORTED_EXTS and os.path.normcase(p) not in skip:
            skip.add(os.path.normcase(p))
            out.append((OTHER, os.path.basename(p), p))
    return sorted(out, key=lambda g: g[1].casefold())


def files(page):
    import draftvols as DV
    ws = getattr(page.host, "ws", None)
    fp = getattr(page.host, "draftacr_page", None)
    try:
        drafts = [(DRAFT, r["volume"], r["file"]) for r in DV.drafts(ws, fp.M() if fp is not None else None) if r.get("file")]
    except Exception:  # noqa: BLE001  the customer's documents can still be picked
        diag.swallowed(); drafts = []
    ours = {os.path.normcase(p) for _k, _n, p in drafts}
    cust = [(CUSTOMER, os.path.basename(p), p) for p in page.customer_files() if os.path.normcase(p) not in ours]
    seen = ours | {os.path.normcase(p) for _k, _n, p in cust}
    return cust + drafts + _others(page, seen)


def _on_list(page, picked):
    """4.235.0 (NR2): what is picked here is on Acronyms' own list from then on (Scan again reads it)."""
    try:
        import toollists as TL
        from . import acrdoclist as AD
        lib = AD._lib(page)
        ids = [d["id"] for d in (TL.doc_of_path(lib, p) for _k, _n, p in picked) if d is not None]
        TL.add(page.host.ws, AD.TOOL, ids)
    except Exception:  # noqa: BLE001
        diag.swallowed()


def read(page, picked):
    if not getattr(page, "tool", False) and getattr(page.host, "ws", None) is not None:
        _on_list(page, picked)
    cust = [p for k, _n, p in picked if k in (CUSTOMER, OTHER)]
    vols = [n for k, n, _p in picked if k == DRAFT]
    diag.activity("acronym_select_files", files=len(cust), items=len(vols))
    if cust:
        from . import acrextras as AX
        w = AX.read_more(page, cust, "same")
        if w is not None and vols:                       # the drafts follow the customer's files, as Read again does
            page._select_after = vols
            w.finished_ok.connect(page._after_read.scanned)
        return w
    fp = getattr(page.host, "draftacr_page", None)
    if vols and fp is not None:
        from . import acrdecidetab as DT
        rows = fp.check(only=vols)
        DT.show_left(page)
        return rows
    return None


def choose(page, run=True):
    from . import programdocpick as PDP
    if PDP.on(page):                                     # 4.295.0 (PB-B): in a program, the document in the Document list
        return PDP.read(page)
    got = files(page)
    if not got:
        page.host.status("No documents in this effort yet: add them on Documents.")
        return None
    from . import docpicker as DP
    rows, back = rows_of(page, got)
    dlg = page._select_dialog = DP.window(page, "acronyms", rows, go="Read", line="Tick the documents to read. Every acronym, abbreviation, "
                                          "unit and symbol found comes to Decide.",
                                          groups=[(HEADS[k], [r for r in rows if back[r.path][0] == k]) for k in (CUSTOMER, DRAFT, OTHER)])
    if not run:
        return None
    ok = dlg.exec() == QDialog.Accepted
    if dlg.adding:
        return DP.add_from_pc(page, "acronyms")
    picked = [back[r.path] for r in dlg.picked()] if ok else []
    return read(page, picked) if picked else None


def rows_of(page, got):
    """4.338.0 (AD-3): the same lines every tool has (the name, its folder and version), and what each one is here."""
    import docchoice as DC
    known = {os.path.normcase(r.path): r for r in DC.rows(getattr(page.host, "ws", None), "acronyms")}
    rows, back = [], {}
    for g in got:
        r = known.get(os.path.normcase(g[2])) or DC.Row("", os.path.splitext(g[1])[0] if g[0] != DRAFT else g[1], g[2], "", "", (), True)
        if g[0] == DRAFT and g[1] != r.name:
            r = r._replace(name=f"{g[1]}: {r.name}" if r.id else g[1])       # the volume it is a draft of
        rows.append(r); back[r.path] = g
    return rows, back
