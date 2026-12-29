"""The Acronyms page and the Effort Library (3.78.0; acronym review decision 9, Effort Library decision 6).

Scan files... inside an effort offers to add the files to the Effort Library first, so files scanned ahead of any
document stay with the effort; 3.82.0 (form q17) asks each time which Library folder each file goes to (Graphics for a
picture and Our Documents for the rest at first, never guessed as a customer document). Scan the library... scans the
newest version of every file in the categories ticked (Customer Documents and Graphics at first).
Rules only; nothing leaves the PC."""
import os
from PySide6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QVBoxLayout
import diag
import app_gui as A
from . import design as D

FIRST = ("customer", "graphics")


def _lib(page):
    import docversions as DV
    if page.host.ws is None or getattr(page, "tool", False):
        return None
    return DV.Library(page.host.ws.p("documents")).load()


DV_PICTURES = (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".gif", ".webp", ".svg")


def library_paths(lib, cats):
    out = []
    for d in lib.all:
        if d.get("category", "customer") not in cats:
            continue
        v = lib.latest(d)
        p = lib.path_of(v) if v else ""
        if p and os.path.isfile(p) and os.path.splitext(p)[1].lower() in A.SUPPORTED_EXTS:
            out.append(p)
    return out


def scan_library(page, cats=None, run=True):
    """Scan the library...: tick the categories, then scan their files. Returns the worker or None."""
    lib = _lib(page)
    if lib is None:
        return None
    if cats is None:
        dlg = QDialog(page); dlg.setWindowTitle("Scan the library")
        v = QVBoxLayout(dlg)
        v.addWidget(D.label("Scan the newest version of every file in the ticked folders of the Effort Library.", "muted"))
        boxes = {}
        counts = lib.counts_by_category()
        for k, n in lib.categories():
            cb = QCheckBox(f"{n} ({counts.get(k, 0)})"); cb.setChecked(k in FIRST); v.addWidget(cb); boxes[k] = cb
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel); bb.button(QDialogButtonBox.Ok).setText("Scan")
        bb.accepted.connect(dlg.accept); bb.rejected.connect(dlg.reject); v.addWidget(bb)
        page._scan_lib_dialog = dlg
        if not run or dlg.exec() != QDialog.Accepted:
            return None
        cats = [k for k, cb in boxes.items() if cb.isChecked()]
    paths = library_paths(lib, set(cats))
    if not paths:
        page.host.status("No files in those folders of the Effort Library yet.")
        return None
    diag.activity("library_terms_scan", files=len(paths))
    return page.scan(paths)


# ---------------------------------------------------------------------------------------------- 4.187.8
def _shas(paths):
    import docversions as DV
    out = {}
    for p in paths:
        try:
            out[p] = DV.sha256(p)
        except OSError:
            diag.swallowed()
    return out


def read_by_type(page, paths):
    """Read files that are in Documents by what they are there: a draft as a draft (its reading kept for Changes), any
    other file with the files read before. Returns "scan", "drafts" or None."""
    from . import acrdecidetab as ADT
    from . import acrextras as AX
    lib = _lib(page)
    from . import programdocpick as PDP
    if PDP.on(page):                                     # 4.295.0 (PB-B): each into its own document's list
        kept = [d["path"] for d in (PDP.PD.of_sha(page.host.ws, lib, h) for h in _shas(paths).values()) if d is not None]
        return "scan" if page.scan(kept or paths) is not None else "drafts"
    drafts, others = [], []
    for p, h in _shas(paths).items():
        got = lib.find_sha(h) if lib is not None else None
        (drafts if got is not None and got[0].get("draft") else others).append(p)
    if others:
        w = AX.read_more(page, others)
        if drafts and hasattr(w, "finished_ok") and getattr(page, "_after_read", None) is not None:
            w.finished_ok.connect(page._after_read.scanned)
        return "scan" if w is not None else None
    if drafts:
        ADT.read_drafts(page)
        return "drafts"
    return None


def through_documents(page, paths):
    """4.187.8 (Nicholas 2026-12-14: a draft re-uploaded on Acronyms was read as one of the customer's files, "no draft
    yet"): Add a file... on an effort's Acronyms page puts a file that is not in Documents through Documents' Add
    documents window, where its Type is picked (a Word file can be a Draft, and the folder fills it in). Once added,
    the page reads each file by its type. A file already in Documents is read by its type at once. Returns "documents"
    while the window is open, else what read_by_type returned."""
    lib = _lib(page)
    if lib is None:
        return None
    shas = _shas(paths)
    new = [p for p, h in shas.items() if lib.find_sha(h) is None]
    if not new:
        return read_by_type(page, paths)
    host = page.host
    lp = host.library_page
    want = set(shas.values())

    def then(made):
        mine = [e for e in getattr(lp, "_plan", None) or [] if e.get("sha") in want]
        if not mine and not any((v or {}).get("sha256") in want for _d, v in (made or [])):
            return None                                     # another add's end (this window was closed without adding)
        host.go("acronyms")
        return read_by_type(page, list(paths))
    host.go("library")
    lp.then = then
    if lp.add(new) is None:
        lp.then = None
        return None
    diag.activity("acronym_file_through_documents", n=len(new))
    return "documents"
