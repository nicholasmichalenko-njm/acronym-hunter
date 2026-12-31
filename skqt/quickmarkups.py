"""Reviewer markups keeps its work (4.107.0; the Quick tools row of claude/stationkeeper-direction-for-build-sessions.md;
Nicholas 2026-12-03 00:21 MT: "In the work"). Before, its Word file was written beside the PDF (or beside your Word
file) and the page kept nothing: the list of markups lived only in the Word file's sidecar. Now it works in a home and
asks nothing, the way Make a Word file from a PDF does (skqt/quickword):
- an effort is open: in that effort;
- quick work is open that already holds this very PDF: in that work;
- otherwise: kept under the PDF's own name as quick work, with "Kept in: <name>" across the page.
There the reviewer's PDF joins Documents as one of our drafts (a draft of ours is not a customer document, and it is not
a redline to return, so Redlining and Deliverables do not list it); its Word file is made in the Redlines folder, with
its sidecar, which holds the list of markups and says it is Reviewer markups' own (the key "markups"). The page lists
the Word files kept, and the markups of the one picked. Your own Word file is only read, never changed or moved.
Moving the work carries the PDF and the Word file with its sidecar (quickcarry.word_files), and the page there opens on
it (skqt/quickview.land). Rules only (No AI); nothing leaves the PC."""
import os

import diag
from counted import s as _pl

KEY = "markups"           # on a Word file's sidecar: made by Reviewer markups, so its page lists it


def kept(folder):
    """[(Word file, its sidecar)] that Reviewer markups made, in a Redlines folder, newest first."""
    import redlinecopy as RC
    out = []
    for c in RC.copies(folder) if folder and os.path.isdir(folder) else []:
        side = RC.sidecar(c) or {}
        if side.get(KEY):
            out.append((c, side))
    out.sort(key=lambda x: x[1].get("made", ""), reverse=True)
    return out


def only_markups(folder):
    """True when every Word file in a Redlines folder is Reviewer markups' own (and there is at least one)."""
    import redlinecopy as RC
    got = RC.copies(folder) if folder and os.path.isdir(folder) else []
    return bool(got) and len(kept(folder)) == len(got)


def counts(side):
    """{"markups", "changes", "comments", "listed"} of a sidecar's list of markups."""
    recs = side.get("comments") or []
    became = [r.get("became") for r in recs]
    return {"markups": len(recs), "changes": sum(1 for b in became if b in ("deletion", "insertion", "replacement")),
            "comments": sum(1 for b in became if b == "comment"), "listed": sum(1 for b in became if b == "listed only")}


def said(side):
    """'4 markups: 3 tracked changes, 1 Word comment' (and how many are listed only)."""
    n = counts(side)
    if not n["markups"]:
        return "No markups"
    s = (f"{n['markups']} markup{'' if n['markups'] == 1 else 's'}: {n['changes']} tracked change{'' if n['changes'] == 1 else 's'}, "
         f"{n['comments']} Word comment{'' if n['comments'] == 1 else 's'}")
    return s + (f", {n['listed']} listed only" if n["listed"] else "")


def _mark(path):
    """Say on the Word file's sidecar that Reviewer markups made it."""
    import redlineprep as RP
    try:
        RP._side_update(path, **{KEY: True})
    except OSError:
        diag.swallowed()


def add_pdf(lib, info, pdf, who=None):
    """The reviewer's PDF into Documents as one of our drafts. Returns (doc id, its version) or (None, None). A file
    Documents already has by content is used as it is. A PDF with the same words as a document there but other bytes
    is a document of its own: a reviewer's markups are in the PDF itself, so two reviewers' copies of one draft are
    two documents (Documents' Add window would otherwise take it as the one it already has)."""
    import acrcarry as AC
    import docintake as DI
    import effortfolders as EF
    _k, _w, cat, role = next(x for x in AC.WHAT if x[0] == "ours")
    entries = DI.plan(lib, [pdf], category=cat, by_likeness=False)
    e = entries[0] if entries else None
    if e is None:
        return None, None
    if e.get("dup") and e.get("dup_how") != "same text":
        d, v = e["dup"][0], e["dup"][1]
        return d.get("id"), (v or lib.latest(d))
    e["dup"] = None
    e.pop("dup_how", None)
    e["choice"], e["doc"], e["role"] = "new", None, role
    made = DI.apply(lib, entries, customer_dir=info.get("customer_dir") or EF.folder(info["path"], "customer"))
    return (made[0][0]["id"], made[0][1]) if made else (None, None)


def _source(host, pdf):
    """The reviewer's PDF kept in a home's Documents. Returns (its path there, the home's Redlines folder, its page
    copies folder), or None (the status line says why)."""
    import docintake as DI
    from . import offthread as OT
    from . import quickword as QW
    from .redlinepage import folder
    h = host
    if not QW.home_for(h, [pdf]):
        return None
    lib = QW._lib(h)
    try:
        import effortlib as EL
        EL.attach(lib, (h.efforts.get(h.effort_name) or {}).get("path", ""))
    except Exception:  # noqa: BLE001  a library that does not know its effort keeps the file in its own data
        diag.swallowed()
    info = dict(h.efforts.get(h.effort_name) or {})
    try:
        did, v = OT.run(h, "Adding it to Documents", os.path.basename(pdf) + ": read once, then its Word file is made",
                        lambda: add_pdf(lib, info, pdf, who=getattr(h, "my_name", None) or None))
    except DI.Spill as res:                               # marked above CUI: stop, nothing copied (2.97.0)
        from .sensgate import spill_stop
        spill_stop(h, res)
        return None
    except DI.Stopped:
        return None
    if not did:
        h.status(f"{os.path.basename(pdf)} could not be added to Documents, so nothing was made of it.")
        return None
    lib = QW._lib(h)
    d = lib.doc(did)
    sha = (v or {}).get("sha256") or ""           # the version that is this very file (a later version is another file)
    ver = next((x for x in (d or {}).get("versions") or [] if sha and x.get("sha256") == sha), None)
    ver = ver or ((d or {}).get("versions") or [None])[-1]
    path = lib.path_of(ver) if ver else ""
    if not path or not os.path.isfile(path):
        h.status(f"{os.path.basename(pdf)} is in Documents, but its file could not be found there.")
        return None
    try:
        h.library_page.refresh()
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return path, folder(h), h.ws.p("page copies")


def _opens(host, *paths):
    """4.354.1 (error E19): False, and said, when a file does not open, before a home is made or Documents holds it."""
    import redlineprep as RP
    why = RP.unreadable(*paths)
    if why:
        host.status(why)
        diag.activity("qt_markups_unreadable")
    return not why


def from_pdf(host, pdf):
    """A Word file made from the reviewer's PDF, each markup where it was made, kept in the work's Redlines folder.
    Returns the Word file's path, or None."""
    import redlineprep as RP
    from . import offthread as OT
    from .redlinepage import said_comments
    h = host
    got = _source(h, pdf) if _opens(h, pdf) else None
    if got is None:
        return None
    path, f, cf = got
    try:
        res = OT.run(h, "Making the Word file", os.path.basename(path) + ": its text, pictures and tables",
                     lambda: RP.prepare(path, f, cf))
    except ValueError as e:
        h.status(RP.told(e))
        return None
    except PermissionError:
        h.status("That Word file is open in Word: close it, then try again.")
        return None
    _mark(res["path"])
    h.toast(f"Made {os.path.basename(res['path'])}" + said_comments(res))
    diag.activity("qt_markups_from_pdf")
    return res["path"]


FIRST_FILE, THIS_ONE = "Use That File", "Use This Copy"


def which(page, docx, answer=None):
    """4.378.0 (D75): the Word file picked is a copy Stationkeeper prepared: said, with the file it was made from, and the
    person picks. Returns the path to use, or "" (Cancel). answer (tests): the button's words."""
    import docversions as DV
    import redlineprep as RP
    ws = getattr(page.host, "ws", None)
    lib = None
    try:
        lib = DV.Library(ws.p("documents")).load() if ws is not None and RP.made_from(docx) else None
    except Exception:  # noqa: BLE001  the files beside it are still looked at
        diag.swallowed()
    got = RP.made_from(docx, lib)
    if got is None:
        return docx
    if answer is None:
        from PySide6.QtWidgets import QMessageBox
        box = QMessageBox(QMessageBox.Question, "Which Word File?", f"{os.path.basename(docx)} is a copy Stationkeeper prepared"
                          + (f" from {got['name']}." if got["name"] else "."), parent=page)
        box.setInformativeText(f"Put the comments into {got['name']}, or into this copy?" if got["path"] else
                               "Put the comments into this copy all the same?" if not got["name"].lower().endswith((".docx", ".docm")) else
                               f"{got['name']} was not found, or it has changed since. Put the comments into this copy all the same?")
        first = box.addButton(FIRST_FILE, QMessageBox.AcceptRole) if got["path"] else None
        this = box.addButton(THIS_ONE, QMessageBox.AcceptRole if first is None else QMessageBox.ActionRole)
        box.addButton(QMessageBox.Cancel)
        box.setDefaultButton(first or this)
        box.exec()
        answer = "" if box.clickedButton() not in (first, this) else FIRST_FILE if first is not None and box.clickedButton() is first else THIS_ONE
    return got["path"] if answer == FIRST_FILE else docx if answer == THIS_ONE else ""


def into_word(host, pdf, docx):
    """The reviewer's markups into a dated copy of your Word file, kept in the work's Redlines folder; your file is not
    changed. Returns redlineprep.into_word's result, or None."""
    import redlineprep as RP
    h = host
    got = _source(h, pdf) if _opens(h, pdf, docx) else None
    if got is None:
        return None
    path, f, cf = got
    try:
        res = RP.into_word(path, docx, f, cf)
    except ValueError as e:
        h.status(str(e))
        return None
    except PermissionError:
        h.status("Today's copy of that Word file is open in Word: close it, then try again.")
        return None
    if res["comments"]:
        _mark(res["path"])
        h.toast(f"{len(res['comments'])} markup{_pl(len(res['comments']))} put into a copy of {os.path.basename(docx)}")
        diag.activity("qt_markups_into_word", n=len(res["comments"]))
    return res
