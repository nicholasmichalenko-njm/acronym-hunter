"""We Return It, on Documents (4.377.0, step CD-2 of claude/stationkeeper-documents-hub-direction.md, "A solicitation file that
is also our deliverable"; Nicholas's card of 2026-12-30: "When adding, or later on Documents"). The rules are ourcopy's.

menu(page, m, ids)        the choice in the right-click of one or several Customer Docs
set_how(page, how, ids)   the choice made: our copy, its type and its deliverable. Back to No asks what becomes of our copy
                          (call g); a file changed since it was read asks for the blank again (call e). Returns how many changed
after_add(page, plan)     the choices given in Add Documents and Start an Effort, once the files are in their folders
status_clicked(page, d)   the Status cell: Make Our Copy, or what to do about the customer's newer version (CD-3)
Every question takes its answer (tests). Rules only; nothing leaves the PC."""
import os

from PySide6.QtWidgets import QFileDialog, QMessageBox

import diag
import ourcopy as OC
from counted import s as _pl

TITLE = "We Return It"
KEEP, TRASH = "keep", "trash"
COMPARE, FRESH = "compare", "fresh"


def _box(page, title, text, buttons, default):
    """One question. buttons: [(words, answer)]; closing it is Cancel (None)."""
    box = QMessageBox(QMessageBox.Question, title, text, parent=page)
    got = {}
    for words, key in buttons:
        b = box.addButton(words, QMessageBox.AcceptRole)
        got[b] = key
        if key == default:
            box.setDefaultButton(b)
    box.setEscapeButton(box.addButton(QMessageBox.Cancel))
    box.exec()
    return got.get(box.clickedButton())


# ---------------------------------------------------------------------------------------------- the choice
def menu(page, m, ids):
    """We Return It, when every document picked is a Customer Doc. The choice they share is checked."""
    docs = [page.lib.doc(i) for i in ids]
    if not docs or not all(OC.can(page.lib, d) for d in docs):
        return None
    now = {OC.choice(page.lib, d) for d in docs}
    sub = m.addMenu(TITLE)
    for k, words in OC.HOWS:
        a = sub.addAction(words, lambda k=k: set_how(page, k, ids))
        a.setCheckable(True); a.setChecked(now == {k})
    return sub


def _volume(page, d, volume):
    if volume is not None:
        return volume
    from .draftofask import choose
    return choose(page, d)


def _unmark(page, lib, rec, d):
    """The customer's file itself goes back no more: its marks come off, and the deliverable they made."""
    import docreturn as DR
    for k in lib.returns_of(d):
        lib.set_returns(d["id"], [x for x in lib.returns_of(d) if x != k])
        DR.drop_tile(rec, lib, d["id"], mark=k)


def _no(page, lib, rec, d, ours, what):
    """Back to No: our copy kept as a document of ours, or into the Trash."""
    from .draftofask import names_follow
    if ours is not None and what == TRASH:
        from . import docmanage as DM
        OC.drop(rec, ours)
        return DM.delete(page, ours, answer=True) is not None
    if ours is not None:
        names_follow(page.host, lib, lambda: OC.let_go(rec, lib, ours))
    _unmark(page, lib, rec, d)
    return True


def _blank(page, d, blank):
    """The customer's blank, picked again, or None."""
    if blank is not None:
        return blank or None
    if _box(page, TITLE, f"{d['name']} was changed after it was added, so the customer's blank is gone. Add the blank again, and "
            "the file with the changes becomes our copy.", [("Add the Blank Again...", True)], True) is None:
        return None
    ext = os.path.splitext(d["versions"][-1].get("file", ""))[1]
    return QFileDialog.getOpenFileName(page, "The Customer's Blank", "", f"*{ext}")[0] or None


def _free(rec, lib, d, did):
    """The deliverable the app suggests, unless this document's copy has one or that one has its file already."""
    import deliverables as DL
    import delivnext as DN
    ours, got = OC.copy_of(lib, d["id"]), DL.get(rec, did) if did else None
    return None if ours is not None and OC.held(rec, ours) is not None or got is None or DN.has_file(got) else did


def _copy(page, lib, rec, d, how, volume, deliverable, blank):
    """Our copy of one document, with its deliverable. Raises ourcopy.Cannot."""
    from . import ownplaces, usedfor as UF
    from .draftofask import names_follow
    did = None
    if how != "draft":
        did = deliverable or _free(rec, lib, d, UF._auto(page, d, how))
    else:
        volume = _volume(page, d, volume)
        if volume is None:
            return None
    ownplaces.once(page.host, "copies")
    was = lib.returns_of(d)
    got = {}

    def go(b=None):
        names_follow(page.host, lib, lambda: got.update(ours=OC.make(lib, d["id"], how, volume=volume or "", blank=b)))
    try:
        go()
    except OC.Changed:
        b = _blank(page, d, blank)
        if b is None:
            return None
        go(b)
        page.host.watch_start()                            # its changed file is no longer one: the notice goes
    ours = got["ours"]
    if "redline" in was:                                   # it was Redline It: that deliverable goes, or lets go of the file
        import docreturn as DR
        DR.drop_tile(rec, lib, d["id"], mark="redline")
    OC.tile(rec, lib, ours, did)
    return ours


def set_how(page, how, ids=None, volume=None, deliverable=None, keep=None, blank=None, quiet=False):
    """We Return It, set on these documents. Answers (tests, and Add Documents): volume, deliverable (an id or "new"), keep
    (KEEP or TRASH, for our copy), blank (a path; "" is Cancel). Returns how many changed."""
    import effortrec as RR
    host, lib = page.host, page.lib
    if lib is None or host.ws is None:
        return 0
    docs = [d for d in (lib.doc(i) for i in ids or page.selected_ids()) if d is not None and OC.can(lib, d)]
    docs = [d for d in docs if OC.choice(lib, d) != how or how == "" and (OC.copy_of(lib, d["id"]) or lib.returns_of(d))]
    if not docs:
        return 0
    rec = RR.Record(host.ws.root)
    if how in ("", "redline"):
        had = [x for x in (OC.copy_of(lib, d["id"]) for d in docs) if x is not None]
        if had and keep is None:
            one = f"Our copy, {had[0]['name']}, stays in Documents as a file of ours." if len(had) == 1 else f"Our {len(had)} copies stay in Documents as files of ours."
            keep = _box(page, TITLE, one + " Or move " + ("it" if len(had) == 1 else "them") + " to the Trash.",
                        [("Keep " + ("Our Copy" if len(had) == 1 else "Our Copies"), KEEP), ("Move to the Trash", TRASH)], KEEP)
        if had and keep is None:
            return 0
    if how in ("fill", "submit") and len(docs) == 1 and deliverable is None and OC.copy_of(lib, docs[0]["id"]) is None and not OC.both(lib, docs[0]):
        from .usedfor import which_deliverable
        deliverable = which_deliverable(page, lib, docs[0], how)
        if deliverable is None:
            return 0
    ids, n, why = [d["id"] for d in docs], 0, []
    for i in ids:
        lib, d = page.lib, page.lib.doc(i)                 # the page reads the documents again after a delete
        if d is None:
            continue
        try:
            if how in ("", "redline"):
                n += bool(_no(page, lib, rec, d, OC.copy_of(lib, i), keep))
                if how:
                    import docreturn as DR
                    from .usedfor import _auto
                    lib, d = page.lib, page.lib.doc(i)
                    OC.make(lib, i, how)
                    DR.ensure_tile(rec, lib, d, how, did=deliverable or _free(rec, lib, d, _auto(page, d, how)))
            else:
                n += _copy(page, lib, rec, d, how, volume, deliverable, blank) is not None
        except OC.Cannot as e:
            why.append(str(e))
    diag.activity("documents_we_return_it", n=n)
    page.fill_tree(); page.fill()
    if why:
        host.status(" ".join(why[:3]) + (f" And {len(why) - 3} more." if len(why) > 3 else ""))
    elif n and not quiet:
        host.toast(f"{TITLE}: {dict(OC.HOWS)[how]}, {n} document{_pl(n)}" + (f". Our cop{'y is' if n == 1 else 'ies are'} under "
                   f"{'it' if n == 1 else 'them'}." if how in OC.COPIES else ""))
    return n


def after_add(page, plan):
    """What Add Documents' rows said, once each file is in its folder. Returns how many copies and marks were made."""
    n = 0
    for e in plan or ():
        d = page.lib.doc(e.get("made_doc")) if e.get("return_it") and e.get("made_doc") and e.get("choice") == "new" else None
        if d is not None:
            n += set_how(page, e["return_it"], [d["id"]], volume=e.get("return_volume"), deliverable=e.get("return_deliverable") or "new", quiet=True)
    return n


# ---------------------------------------------------------------------------------------------- the Status cell
def says(page, d, text):
    """The Status cell shows one of this module's two lines (a click on any other status is not for here)."""
    from .docfocus import OFFER
    return bool(text) and text in (OFFER, OC.newer_words(page.lib, d) if OC.link(d) else OFFER)


def status_clicked(page, d, answer=None):
    """Make Our Copy on an older effort's file, or the customer's newer version on our copy. Returns what was done, or None."""
    lib = page.lib
    if OC.both(lib, d):
        import deliverables as DL
        import docreturn as DR
        import effortrec as RR
        how = next(k for k in ("fill", "submit") if k in lib.returns_of(d))
        t = DR.tile_of(RR.Record(page.host.ws.root), d["id"], how)
        return how if set_how(page, how, [d["id"]], deliverable=t["id"] if t else "new") else None
    got = OC.newer(lib, d) if OC.link(d) else None
    if got is None:
        return None
    if answer is None:
        answer = _box(page, d["name"], f"{got[1]} is newer than {got[0]}, which our copy was made from. Nothing in our copy has changed.\n\n"
                      "A fresh copy is added as a new version of ours. The one here now is kept, under it.",
                      [("See the Changes", COMPARE), ("Start a Fresh Copy", FRESH)], COMPARE)
    if answer == COMPARE:
        return compare(page, d)
    if answer == FRESH:
        try:
            v = OC.fresh(lib, d)
        except OC.Cannot as e:
            page.host.status(str(e))
            return None
        import effortrec as RR
        OC.tile(RR.Record(page.host.ws.root), lib, d)
        diag.activity("documents_fresh_copy")
        page.fill_tree(); page.fill()
        page.host.toast(f"{v['file']}: a new version of ours, from {got[1]}")
        return FRESH
    return None


def compare(page, d):
    """The customer's version our copy was made from, with their newest."""
    from . import dochub as DH
    src = OC.source(page.lib, d)
    old = next((v for v in src["versions"] if v["id"] == OC.link(d).get("version")), None)
    return DH.compare(page, d=src, v=old, to=src["versions"][-1]) if old is not None else ""
