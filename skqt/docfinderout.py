"""Take out to the Acronym Finder..., on Documents (4.190.0, the last piece of step EF2; Nicholas 2026-12-14 22:50 MT,
card: "Finish on Documents (gap only)"; his P6 of 2026-12-11: "On Documents, finds follow the file"). A document's
right-click opens this, beside Move to another effort...: it says what goes, offers to take the terms only this
document put on the effort's list off it too, and then makes a Finder job named by the document with its files, its
finds and their decisions (docfinder). The document leaves the effort through its Trash, so Put back returns it. The
Acronym Finder then opens on the new job. Rules only; nothing leaves the PC."""
from PySide6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QVBoxLayout

import diag
import docfinder as DF
import docmove as MV
from . import design as D

TITLE = "Take out to the Acronym Finder..."


def terms_text(listed):
    n = len(listed)
    shown = ", ".join(listed[:3]) + (f" and {n - 3} more" if n > 3 else "")
    return f"Also take off this effort's list the {MV._n(n, 'term')} only this document put there: {shown}"


class Dialog(QDialog):
    def __init__(self, page, d):
        super().__init__(page)
        host = page.host
        self.setWindowTitle(TITLE.rstrip(".")); self.setMinimumWidth(520)
        from . import docmanage as DM
        ap = DM.acr_page(host, d)
        self.h = DF.holds(ap.session if ap is not None else None, host.ws, DM._lib(host), d)
        v = QVBoxLayout(self)
        said = (f"{self.h['name']}: {MV.holds_text(self.h)}. It leaves {host.effort_name} and becomes a job of its own "
                "in the Acronym Finder, with its finds and what was decided about them. The acronym scan is not run "
                "again. Put back in this effort's Trash returns it here.")
        self.what = D.label(said, None); self.what.setWordWrap(True); v.addWidget(self.what)
        self.terms = QCheckBox(terms_text(self.h["listed"]) if self.h["listed"] else "")
        self.terms.setChecked(True); self.terms.setVisible(bool(self.h["listed"]))
        v.addWidget(self.terms)
        bb = QDialogButtonBox()
        self.go = bb.addButton("Take out", QDialogButtonBox.AcceptRole)
        bb.addButton(QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        v.addWidget(bb)

    def answer(self):
        return {"terms": self.terms.isChecked() and bool(self.h["listed"])}


def menu_item(page, m, d):
    """On a document's right-click, after Move to another effort...."""
    if d is not None:
        m.addAction(TITLE, lambda: run(page, d))


def _finder_root(host):
    import os
    import app_gui
    from .acrtool import FOLDER
    return os.path.join(getattr(host, "config_dir", None) or app_gui.CONFIG_DIR, FOLDER)


def _show(host, job, open_it=True):
    """The Acronym Finder on the new job: an open Finder window lists it, and opens it unless a scan is running."""
    from . import acrtool as AT
    w = next(iter(AT._OPEN), None)
    if w is None and not open_it:
        return None
    if w is None:
        w = AT.open_tool(getattr(host, "config_dir", None) or __import__("app_gui").CONFIG_DIR)
    else:
        w.show(); w.raise_()
    if not w.open_list(job):
        w.fill_lists()
    return w


def run(page, d=None, answer=None, open_it=True):
    """Ask (answer, for tests: {"terms"}), then take the document out. Returns the Finder job's name, or None.
    open_it False (tests) leaves a Finder window closed."""
    from . import docmanage as DM
    host = page.host
    if d is None:
        ids = page.selected_ids()
        d = page.lib.doc(ids[0]) if ids and page.lib is not None else None
    if d is None:
        host.status("Select the document to take out first.")
        return None
    if answer is None:
        dlg = Dialog(page, d)
        if dlg.exec() != QDialog.Accepted:
            return None
        answer = dlg.answer()
    source, name = host.effort_name, d.get("name", "")
    lib = DM._lib(host)
    d = lib.doc(d["id"])
    if d is None:
        host.status(f"{name} is no longer in {source}, so nothing was taken out.")
        return None
    ap = DM.acr_page(host, d)
    s = ap.session if ap is not None else None
    try:
        if s is not None:
            s.flush()
        alone = MV.P.listed_alone(MV.part_of(s, host.ws, lib, d))
        out = DF.take_out(_finder_root(host), host.ws, lib, s, d, source)
    except Exception as e:  # noqa: BLE001
        diag.swallowed()
        out = {"ok": False, "why": f"It could not all be taken out ({type(e).__name__}). {name} is still in {source}."}
    if not out.get("ok"):
        host.status(out.get("why", "Nothing was taken out."))
        return None
    job = out["job"]
    DM.delete(page, d, answer=True, moved=f"the Acronym Finder ({job})")
    if answer.get("terms", True):
        try:
            if MV.drop_listed(s, alone) and ap is not None:
                ap.fill()
        except Exception:  # noqa: BLE001
            diag.swallowed()
    diag.activity("document_taken_out_to_finder")
    short, more = DF.taken_text(name, job, out)
    host.toast(short)
    if more:
        host.status(short + " " + more)
    try:
        _show(host, job, open_it)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return job
