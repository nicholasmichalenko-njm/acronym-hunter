"""Move to another effort..., on Documents (4.181.0, step DC5 of the Acronyms drafts design; Nicholas 2026-12-11 11:17
MT, card P6: "On Documents, finds follow the file"). A document's right-click, and the row's Move to... window, open
this: pick an effort on this PC or New effort..., read what goes with the document, and tick whether the terms it alone
put on the list go too. The work is docmove's; the document then leaves this effort through its Trash, so nothing is
lost. Rules only; nothing leaves the PC."""
from PySide6.QtWidgets import QCheckBox, QComboBox, QDialog, QDialogButtonBox, QLineEdit, QVBoxLayout

import diag
import docmove as MV
from . import design as D

TITLE = "Move to another effort..."
NEW = "New effort..."


class Dialog(QDialog):
    """Where the document goes, what goes with it, and the terms only it put on the list."""

    def __init__(self, page, d):
        super().__init__(page)
        host = self.host = page.host
        self.d = d
        self.setWindowTitle(TITLE); self.setMinimumWidth(540)
        from . import docmanage as DM
        ap = DM.acr_page(host, d)
        lib = DM._lib(host)
        self.h = MV.holds(ap.session if ap is not None else None, host.ws, lib, d)
        try:
            import docremove as DR
            self.pieces = (DR.what_goes(lib, DM._M(host), d["id"]) or {}).get("pieces", 0)
        except Exception:  # noqa: BLE001
            diag.swallowed(); self.pieces = 0
        v = QVBoxLayout(self)
        self.what = D.label("", None); self.what.setWordWrap(True); v.addWidget(self.what)
        self.to_label = D.label("Move to", "label"); v.addWidget(self.to_label)
        self.to = QComboBox(); self.to.setAccessibleName("Move to")
        for n in MV.targets(host.efforts, host.effort_name):
            self.to.addItem(n, n)
        self.to.addItem(NEW, "")
        self.to_label.setBuddy(self.to)
        v.addWidget(self.to)
        self.name_label = D.label("Effort name", "label"); v.addWidget(self.name_label)
        self.name = QLineEdit(); self.name.setAccessibleName("Effort name"); v.addWidget(self.name)
        self.saved_label = D.label("Saved in", "label"); v.addWidget(self.saved_label)
        from .starteffort import SavedIn
        self.saved = SavedIn(host); v.addWidget(self.saved)
        self.terms = QCheckBox(MV.terms_text(self.h["listed"]) if self.h["listed"] else "")
        self.terms.setChecked(True); self.terms.setVisible(bool(self.h["listed"]))
        v.addWidget(self.terms)
        self.reason = D.label("", "warn"); v.addWidget(self.reason)
        bb = QDialogButtonBox()
        self.go = bb.addButton("Move", QDialogButtonBox.AcceptRole)
        bb.addButton(QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        v.addWidget(bb)
        self.name.textChanged.connect(lambda _t: self.check())
        self.saved.changed.connect(self.check)
        self.to.currentIndexChanged.connect(lambda _i: self.picked())
        self.picked()

    def target(self):
        return self.to.currentData() or ""

    def picked(self):
        new = not self.target()
        for w in (self.name_label, self.name, self.saved_label, self.saved):
            w.setVisible(new)
        t = self.target() or "the new effort"
        src = self.host.effort_name
        self.what.setText((f"{self.h['name']}: {MV.holds_text(self.h)}. All of it goes into {t} and leaves {src}. "
                           f"The acronym scan is not run again, and a term {t} has already decided keeps its decision."
                           if not new else
                           f"{self.h['name']}: {MV.holds_text(self.h)}. All of it goes into the new effort and leaves "
                           f"{src}. The acronym scan is not run again.") + MV.pieces_text(self.pieces, src, t))
        self.check()

    def why(self):
        if self.target():
            return ""
        import homes as HM
        from .starteffort import saved_in_problem
        return HM.check_new(self.host.efforts, " ".join(self.name.text().split()), "effort") or saved_in_problem(self.host, self.saved.folder())

    def check(self):
        why = self.why()
        self.reason.setText(why); self.reason.setVisible(bool(why))
        self.go.setEnabled(not why)
        return why

    def answer(self):
        a = {"terms": self.terms.isChecked() and bool(self.h["listed"])}
        if self.target():
            a["into"] = self.target()
        else:
            a.update(name=" ".join(self.name.text().split()), folder=self.saved.folder())
        return a


def menu_item(page, m, d):
    """On a document's right-click, under Move to...."""
    if d is not None:
        m.addAction(TITLE, lambda: run(page, d))


def _new_effort(host, answer, source):
    """The new effort made, and the effort the move began in opened again. Returns its name, or None with the reason said."""
    import homes as HM
    from .starteffort import list_path, saved_in_problem, start_effort
    name = " ".join((answer.get("name") or "").split())
    why = HM.check_new(host.efforts, name, "effort") or saved_in_problem(host, answer.get("folder", ""))
    if why:
        host.status(why)
        return None
    target = start_effort(host, {"name": name, "path": list_path(answer["folder"], name), "first_use": "volume"})
    if not target:
        host.status(host.statusBar().currentMessage() or "The effort was not created, so nothing moved.")
        return None
    host.fill_efforts()
    if not host.open_effort(source):
        host.status(f"{target} was made, but {source} could not be opened again, so nothing moved.")
        return None
    host.effort_box.setCurrentText(source)
    host.go("library")
    return target


def run(page, d=None, answer=None):
    """Ask (answer, for tests: {"into"} or {"name", "folder"}, and "terms"), then move the document. Returns the effort
    it went to, or None."""
    from . import docmanage as DM
    host = page.host
    if d is None:
        ids = page.selected_ids()
        d = page.lib.doc(ids[0]) if ids and page.lib is not None else None
    if d is None:
        host.status("Select the document to move first.")
        return None
    if answer is None:
        dlg = Dialog(page, d)
        if dlg.exec() != QDialog.Accepted:
            return None
        answer = dlg.answer()
    source, doc_id, name = host.effort_name, d["id"], d.get("name", "")
    target = answer.get("into") or ""
    if not target:
        target = _new_effort(host, answer, source)
        if not target:
            return None
        page = host.library_page
    lib = DM._lib(host)
    d = lib.doc(doc_id)
    ap = DM.acr_page(host, d)
    s = ap.session if ap is not None else None
    if d is None:
        host.status(f"{name} is no longer in {source}, so nothing moved.")
        return None
    try:
        if s is not None:
            s.flush()
        out = MV.move(host.efforts, target, host.ws, lib, s, d, source, who=getattr(host, "my_name", None) or None,
                      terms=bool(answer.get("terms", True)))
    except Exception as e:  # noqa: BLE001
        diag.swallowed()
        out = {"ok": False, "why": f"It could not all be moved ({type(e).__name__}). {name} is still in {source}."}
    if not out.get("ok"):
        host.status(out.get("why", "Nothing moved."))
        return None
    DM.delete(page, d, answer=True, moved=target)
    try:
        if MV.drop_listed(s, out.get("listed") or []) and ap is not None:
            ap.fill()
    except Exception:  # noqa: BLE001
        diag.swallowed()
    diag.activity("document_moved_to_effort")
    short, more = MV.moved_text(name, target, out)
    host.toast(short)
    if more:
        host.status(short + " " + more)
    return target
