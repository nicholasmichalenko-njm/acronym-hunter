"""Check a new draft... (4.169.2): one way to bring the next draft in and see what changed.

His words, 2026-12-10 10:50 MT: "I need to clearly be able to check against new draft and have a way to see what was
changed, added, removed", and "the first use page is confusing because open drafts jumps to drafts in the left side
menu but doesn't run the acronym on a draft".

Pick the Word file. One question: which draft it is, A new version of each draft already in Documents (the likely one
picked) or A new draft. The file is filed in Documents under Our Documents as one of our drafts (a new version of that
document, or a new document), the drafts are read, and Changes opens on what is New, Gone or different since the draft
before. A file Documents already holds is not copied again; it is read all the same.

choices(lib) -> [(words, document id or "")]; file_draft(lib, path, doc_id) -> (document, "added" | "same") or None
ask(host, path=None, answer=None) -> the document's name, or None; answer (tests): a document id, or "" for a new draft
Plain Qt; rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFileDialog, QVBoxLayout

import diag
from . import design as D

BUTTON = "Check a new draft..."
NEW = "A new draft"
TIP = ("The next draft as a Word file: filed in Documents as one of our drafts, read, and compared with the draft "
       "before on Changes")


def choices(lib):
    return [(f"A new version of {d.get('name') or 'a draft'}", d["id"]) for d in lib.all if d.get("draft")] + [(NEW, "")]


def likely(lib, entry):
    """The draft the file most likely is: the one its words match, else the only one, else a new draft."""
    ids = [i for _w, i in choices(lib) if i]
    doc = entry.get("doc") if entry.get("choice") == "version" else None
    if doc in ids:
        return doc
    return ids[0] if len(ids) == 1 else ""


def _plan(lib, path, likeness=True):
    import docintake as DI
    got = DI.plan(lib, [path], category="ours", by_likeness=likeness)
    return got[0] if got else None


def file_draft(lib, path, doc_id="", entry=None):
    import docintake as DI
    e = entry or _plan(lib, path)
    if e is None:
        return None
    if e.get("dup"):                                        # Documents holds this very file already
        d = lib.doc(e["dup"][0].get("id")) or e["dup"][0]
        if d.get("category", "customer") != "ours" and not d.get("draft"):
            return d, "other"                               # the customer's file, or a reference: never made a draft
        d["draft"] = True
        lib.save()
        return d, "same"
    e["choice"], e["doc"], e["role"] = ("version", doc_id, "reference") if doc_id else ("new", None, "reference")
    e["category"] = "ours"
    made = DI.apply(lib, [e])
    if not made:
        return None
    d = made[0][0]
    d["draft"] = True
    lib.save()
    return d, "added"


class Which(QDialog):
    def __init__(self, parent, lib, path, pick=""):
        super().__init__(parent)
        self.setWindowTitle("Check a new draft"); self.setMinimumWidth(480)
        v = QVBoxLayout(self)
        v.addWidget(D.label(os.path.basename(path), None))
        v.addWidget(D.label("Which draft is this?", "label"))
        self.box = QComboBox()
        for words, i in choices(lib):
            self.box.addItem(words, i)
        self.box.setCurrentIndex(max(0, self.box.findData(pick)))
        v.addWidget(self.box)
        v.addWidget(D.label("A new version is compared with the version before. A new draft has nothing to compare "
                            "with until its next version.", "muted"))
        bb = QDialogButtonBox()
        bb.addButton("File it and read it", QDialogButtonBox.AcceptRole); bb.addButton(QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        v.addWidget(bb)

    def answer(self):
        return self.box.currentData() or ""


def ask(host, path=None, answer=None, seen=None):
    import draftvols as DV
    if getattr(host, "ws", None) is None:
        host.status("Open an effort first: a draft is kept with its effort.")
        return None
    if path is None:
        path, _ = QFileDialog.getOpenFileName(host, "Check a new draft: its Word file", "", "Word (*.docx)")
        if not path:
            return None
    if not str(path).lower().endswith(".docx") or not os.path.isfile(path):
        host.status("A draft is a Word file (.docx).")
        return None
    lib = DV._library(host.ws)
    if lib is None:
        host.status("Documents could not be opened, so the draft was not filed.")
        return None
    try:
        entry = _plan(lib, path)
        if answer is None and entry is not None and not entry.get("dup") and len(choices(lib)) > 1:
            d = Which(host, lib, path, likely(lib, entry))
            if seen is not None:
                seen.append(d)
            if getattr(host, "no_dialogs", False) or d.exec() != QDialog.Accepted:
                return None
            answer = d.answer()
        got = file_draft(lib, path, answer or "", entry)
    except Exception as e:  # noqa: BLE001
        diag.swallowed()
        host.status(f"The draft could not be filed ({type(e).__name__}). Nothing was changed.")
        return None
    if got is None:
        host.status("The draft could not be read as a Word file, so it was not filed.")
        return None
    doc, how = got
    name = doc.get("name") or os.path.basename(path)
    if how == "other":
        host.status(f"{os.path.basename(path)} is already in Documents as {name}, which is not one of our drafts. "
                    "Nothing was changed.")
        return None
    try:
        host.library_page.refresh()
    except Exception:  # noqa: BLE001
        diag.swallowed()
    from . import acrdecidetab as DT
    host.go("acronyms")
    try:
        DT.read_drafts(host.acronym_page)
    except Exception as e:  # noqa: BLE001  filed, not read: say so, the file stays in Documents
        diag.swallowed()
        host.status(f"{name} is filed in Documents, but it could not be read ({type(e).__name__}). Press Read again on Decide.")
        return name
    host.go("acrchanges")
    host.toast(f"{os.path.basename(path)} " + ("is already in Documents" if how == "same" else f"filed in Documents as {name}")
               + " and read. Changes compares it with the draft before.")
    diag.activity("acronym_new_draft")
    return name
