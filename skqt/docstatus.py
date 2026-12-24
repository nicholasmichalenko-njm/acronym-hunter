"""A document's status panel on Documents (4.0.0; canvas "Six Steps", board 1; claude/stationkeeper-six-steps-plan-4.0.md):
click a document and the panel says what has been done to it (its text checked, the shred, the changes from its last
version, whether it feeds the matrix, its text taken as context) and offers one button, its next thing: Check the text,
Review changes, Shred it (4.1.0: extracts it at once), Continue the shred. The right-click menu keeps five things about the file itself (Open,
Set type, Add a newer version, Leave out, Show in folder); the rest of what can be said about a document is under More.
Rules only (No AI); nothing leaves the PC."""
import os

import diag
import shredwords as SW
from counted import s as _pl

OK, WARN, NONE = "ok", "warn", "none"


def _verify(page, d):
    """(verified, pages, to look at) for a customer document's latest version, or None when there is no page copy yet."""
    if d.get("category", "customer") != "customer" or not d.get("versions"):
        return None
    try:
        import verifystate as VS
        h = page.host
        path = page.lib.path_of(d["versions"][-1])
        pdf = h.verify_page.pdf_of(path, make=False) if path else None
        if not pdf:
            return None
        c = VS.counts(pdf, VS.Store(h.ws.root), os.path.basename(path))
        return c["verified"], c["pages"], c["look"]
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return None


def warm(lib, made):
    """4.102.5 (open item B23): read the pages of the customer PDFs an add just made, on the add's own worker thread,
    before it ends. _verify asks whether the file has scanned pages (ocrpdf.scanned_pages), which reads every page
    (pagesent.doc_of, kept while the file is unchanged); asked first by the panel, that read held the window: about
    2.5 s for 300 pages. Nothing is written, and a file that cannot be read is left for the panel to say so."""
    import pagesent as PS
    for d, v in made or []:
        try:
            if d.get("category", "customer") != "customer":
                continue
            path = lib.path_of(v)
            if path and path.lower().endswith(".pdf") and os.path.isfile(path):
                PS.doc_of(path)
        except Exception:  # noqa: BLE001
            diag.swallowed()
    return made


def _changes(page, d):
    """None for a document with one version; else (opened, changes still to decide)."""
    if len(d.get("versions") or []) < 2:
        return None
    try:
        import changereview as CHR
        rv = CHR.Review(page.host.ws.root).load()
        pairs = [p for p in rv.pairs.values() if p.get("name") == d["name"]]
        if not pairs:
            return (False, 0)
        left = 0
        for p in pairs:
            done, n = rv.progress_of(p)
            left += max(0, n - done)
        return (True, left)
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return (False, 0)


def _pieces(page, d):
    """(pieces, not sorted) of this document in the shred, or None when it is not extracted (4.1.0)."""
    try:
        R = page.host.review
        f = (d.get("versions") or [{}])[-1].get("file", "")
        items = [it for it in (R.M.items if R is not None else []) if it.get("file") == f and it.get("header") != "Yes"]
        if not items:
            return None
        import shredtypes as ST
        return len(items), sum(1 for it in items if not ST.type_of(it))
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return None


def _acros(page, d):
    """(terms found on its pages, to decide), or None before a scan found any there (4.1.0)."""
    try:
        s = page.host.acronym_page.session
        if s is None or not s.results:
            return None
        import acrpages as AG
        f = (d.get("versions") or [{}])[-1].get("file", "")
        terms = {}
        for p in AG.pages(s.results):
            if p["name"] == f:
                terms.update(p["terms"])
        return (len(terms), sum(1 for v in terms.values() if v == "decide")) if terms else None
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return None


def _queued(page, d):
    try:
        import reshred as RS
        return sum(1 for x in RS.Queue(page.host.ws.root).load().open_items() if x.get("doc") == d.get("name"))
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return 0


def status(page, d, st=None):
    """[(what, detail, state)] for one document, state ok, warn or none; and its next thing (label, key) or None."""
    out = []
    lib = page.lib
    v = _verify(page, d)
    if d.get("category", "customer") == "customer":
        if v is None:
            out.append(("Text check", "Checked by itself when the document is extracted", NONE))
        else:
            ver, pages, look = v
            out.append(("Text check", f"{ver} of {pages} pages checked" + (f"; {look} to look at" if look else ""),
                        WARN if look else OK if ver == pages else NONE))
    text, _tone, key = page.review_state(d, st)
    shred = {"unread": ("Not extracted yet", NONE), "needs": (text.replace("Shred in progress", "In progress"), WARN),
             "reviewed": ("Marked shredded", OK), "not_needed": ("Left out", NONE)}[key]
    out.append(("Shred", shred[0], shred[1]))
    pc = _pieces(page, d)                                      # 4.1.0: its pieces and its acros and abs
    if pc is not None:
        out.append(("Pieces", SW.of_document(pc[0], pc[1]), WARN if pc[1] else OK))
    ac = _acros(page, d)
    if ac is not None:
        out.append(("Acronyms", f"{ac[0]} found" + (f", {ac[1]} to decide" if ac[1] else ", all decided"), WARN if ac[1] else OK))
    ch = _changes(page, d)
    if ch is not None:
        opened, left = ch
        out.append(("Changes from its last version", ("Not reviewed yet" if not opened else f"{left} to review" if left else "Reviewed"),
                    WARN if (not opened or left) else OK))
    role = lib.role_of(d)
    marks = ", ".join(lib.marks_of(d))
    if getattr(page, "focus", False):                 # 4.172.0 (DH3): the document's type, in the row's words
        import typemarks as TM
        marks = ", ".join(TM.names(lib, d))
        out.append(("Type", marks or "No Type", OK if marks else NONE))
    else:
        out.append(("Purpose", marks or "No mark: left out", OK if marks else NONE))
    try:
        import ctxdocs as CX
        nt = len(CX.Store(page.host.ws.root).load().of_doc(d["id"]))
    except Exception:  # noqa: BLE001
        nt = 0
    if nt:
        out.append(("Used as context", f"{SW.pieces(nt)} taken from it in the shred", OK))
    n = len(d.get("versions") or [])
    if not getattr(page, "focus", False):                    # 4.6.0: the panel lists the versions once
        out.append(("Versions", f"{n} version{_pl(n)}; the latest is the one in use" if n > 1 else "1 version", NONE))
    try:                                                       # 4.8.0: Redline's copy of it
        from . import redlinepage as RLP
        import redlineprep as RP
        p = path_of(page, d)
        at = RLP.folder(page.host, make=False) if RP.kind(p) else ""      # 4.337.0: looking makes no folder
        st = RP.state(at, p) if at else None
        if st and st["copy"]:
            out.append(("For redline", RP.said(st), OK))
    except Exception:  # noqa: BLE001
        diag.swallowed()
    nxt = None
    if key == "not_needed":                                  # left out: nothing to do until it is put back
        return out, None
    look = v[2] if v is not None else 0           # 4.25.0 (answer 2): the text is checked by itself; pages to look at never
    if ch is not None and (not ch[0] or ch[1]):   # stand before the shred. They are a status, and the last thing offered.
        nxt = ("Review changes" + (f" ({ch[1]} left)" if ch[0] and ch[1] else ""), "compare")
    elif key == "unread":
        nxt = ("Shred it", "read")
    elif _queued(page, d):
        nxt = (f"Re-shred {_queued(page, d)} passage{_pl(_queued(page, d))}", "reshred")
    elif key == "needs":
        nxt = ("Continue the shred", "assign")
    elif key == "reviewed":
        nxt = (f"Look at {look} page{_pl(look)}", "verify") if look else ("Open in Shred", "assign")
    return out, nxt


def go_next(page, d, key):
    """The panel's button: open the page its next thing is done on, with this document."""
    h = page.host
    if key == "verify":                                  # 4.2.0: Fix text, in Shred, on this document
        ok = page.read_in_assign(d["id"])
        __import__("skqt.fixtext", fromlist=["x"]).toggle(h.assign_page, True)
        return bool(ok)
    if key == "compare":
        h.go("compare")
        try:
            h.compare_page.open_pair(d["id"])
        except Exception:  # noqa: BLE001
            diag.swallowed()
        return True
    if key == "read":
        if page.lib.role_of(d) == "not_needed":
            return False
        from . import shredpick as SP                # 4.1.0: extracted at once, in the background, then opened in Shred
        h.go("assign")
        return bool(SP.extract(h.assign_page, d["id"]))
    if key == "assign":
        return page.read_in_assign(d["id"])
    if key == "reshred":                                 # 4.1.0: the passages Changes queued
        h.go("assign")
        return __import__("skqt.reshredbar", fromlist=["x"]).open_next(h.assign_page) is not None
    return False


# ------------------------------------------------------------------ the right-click menu: five things about the file
def row_menu(page, at=None, run=True):
    """Open, Set type, Add a newer version, Leave out (or Put back), Show in folder. Returns the menu."""
    from PySide6.QtWidgets import QMenu
    from . import dochub as DH
    if at is not None:                                            # 4.87.0: a group line has a menu of its own
        from PySide6.QtCore import Qt
        vp = page.table.viewport()
        row = page.table.rowAt(vp.mapFromGlobal(at).y())
        it = page.table.item(row, 0) if row >= 0 else None
        key = it.data(Qt.UserRole + 1) if it is not None and it.data(Qt.UserRole) is None else None
        if key is not None:
            from . import reissue
            return reissue.group_menu(page, key, at, run)
        if it is not None and it.data(DH.VERSION):                # 4.170.0 (DH1): an older version's own menu
            return DH.version_menu(page, row, at, run)
    ids = page.selected_ids()
    m = QMenu(page)
    if not ids or page.lib is None:
        return m
    d = page.lib.doc(ids[0])
    m.addAction("Open", lambda: open_file(page, d))
    from . import makedeliv as MK                                 # 4.114.0: his words of 2026-12-05
    MK.menu_item(page, m, ids)
    from . import usedfor as UF                                   # 4.25.2: Used for (the marks) and Source
    UF.menu(page, m, d)
    if not getattr(page, "focus", False):                          # 4.172.0 (DH3): Draft is one of Type's eight
        _draft_item(page, m, d)                                    # 4.149.2: Read as a draft (Our Documents)
    if getattr(page, "focus", False):                             # 4.170.0 (DH1): the right-click repeats the row
        m.addAction("Rename...", lambda: page.rename())
        m.addAction("Move to...", lambda: DH.move_to(page))
        from . import docmoveeffort as DME                            # 4.181.0 (DC5): Move to another effort...
        DME.menu_item(page, m, d)
        from . import docfinderout as DFO                             # 4.190.0 (EF2, his pick 2026-12-14): Take out to the Acronym Finder...
        DFO.menu_item(page, m, d)
        DH.menu_items(page, m, d)
        __import__("skqt.draftofask", fromlist=["x"]).menu_item(page, m, d)     # 4.193.0 (DV2): Draft of...
    m.addAction("Add a newer version...", lambda: newer_version(page, d))
    from . import docmanage as DM                                 # 4.17.0: the same version, its file replaced
    m.addAction("Replace the file...", lambda: DM.replace_file(page, d))
    if _edited(page, d):
        m.addAction("Read it again (the file was edited)", lambda: DM.read_again(page, d))
    m.addAction("Show in folder", lambda: show_in_folder(page, d))
    if __import__("redlineprep").kind(path_of(page, d)):          # 4.22.0: a PDF or a picture (4.8.0: a PDF; 4.228.0: or a Word file)
        m.addAction("Prepare for redline", lambda: prepare_redline(page, d))
    __import__("skqt.docfocus", fromlist=["x"]).more_items(page, m, d)     # 4.6.0: what left the panel
    __import__("skqt.docclean", fromlist=["x"]).menu_item(page, m)      # 4.62.0: the panel on the right, when wanted
    m.addSeparator()
    m.addAction("Delete...", lambda: DM.delete(page, d))                 # 4.17.0: into the effort's Trash
    page._menu = m
    if run and at is not None:
        m.exec(at)
    return m


def _draft_item(page, m, d):
    """4.149.2 (Nicholas 2026-12-07, "build both"): on a Word file in Our Documents, Read as a draft, ticked when on:
    Drafts > Read the drafts and Acronyms > Our drafts read it (draftvols.marked)."""
    import draftvols as DVL
    if not DVL.can_mark(page.lib, d):
        return None
    a = m.addAction("Read as a draft")
    a.setCheckable(True); a.setChecked(bool(d.get("draft")))
    a.toggled.connect(lambda on: _set_draft(page, d, on))
    return a


def _set_draft(page, d, on, volume=None):
    import draftvols as DVL
    if on:                                                         # 4.193.0 (DV2): Draft of is asked first
        if not __import__("skqt.draftofask", fromlist=["x"]).tick(page, d, volume):
            return False
    else:
        DVL.set_draft(page.lib, d, on)
    page.host.status(f"{d.get('name') or 'The document'}: " + ("read as a draft on Drafts and Acronyms > Our drafts."
                                                               if on else "no longer read as a draft."))
    return bool(on)


def prepare_redline(page, d):
    """4.25.3 (answer 25): Prepare for Redline lists what is marked Redlined Deliverable. Asking for it here marks the
    document (and makes its tile), then opens it there."""
    from . import usedfor as UF
    if "redline" not in page.lib.returns_of(d):
        UF.toggle(page, "redline", ids=[d["id"]])
    page.host.go("redline")
    return page.host.redline_page.select(d["id"])


def _edited(page, d):
    """4.17.0: the document's file was edited where it sits (its bytes are not the ones read)."""
    try:
        import docversions as DV
        v = d["versions"][-1] if d and d.get("versions") else None
        p = page.lib.path_of(v) if v else ""
        return bool(p and os.path.isfile(p) and v.get("sha256") and DV.sha256_cached(p) != v["sha256"])
    except Exception:  # noqa: BLE001
        return False


def path_of(page, d):
    try:
        return page.lib.path_of(d["versions"][-1]) if d and d.get("versions") else ""
    except Exception:  # noqa: BLE001
        return ""


def open_file(page, d):
    p = path_of(page, d)
    if not p or not os.path.isfile(p):
        page.host.status("The original file is not here.")
        return ""
    if not os.environ.get("AH_TEST"):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl.fromLocalFile(p))
    return p


def show_in_folder(page, d):
    p = path_of(page, d)
    folder = os.path.dirname(p) if p else ""
    if not folder or not os.path.isdir(folder):
        page.host.status("Its folder is not here.")
        return ""
    if not os.environ.get("AH_TEST"):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))
    return folder


def newer_version(page, d, path=None):
    """Pick the new file; it comes in through the same table as any file, offered as this document's next version."""
    if path is None:
        from PySide6.QtWidgets import QFileDialog
        path, _f = QFileDialog.getOpenFileName(page, f"A newer version of {d['name']}", "")
        if not path:
            return None
    return page.add([path], category=d.get("category", "customer"), edited="version")   # 4.17.0: a newer version, as asked
