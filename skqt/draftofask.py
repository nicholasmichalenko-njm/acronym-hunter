"""Draft of, asked on Documents (4.193.0, step DV2; Nicholas's card answer V2 of 2026-12-14 22:51 MT: "Ask on tick,
change on right-click"). Ticking Draft on a document's Type (the tag or the right-click) asks Draft of in a small
window with the same choices and starting point as Add documents (draftof); Cancel leaves it unticked. A draft's
right-click has Draft of..., which changes its volume: its checks, flags, what was kept on Changes and the terms it
sent back move to the new name (draftrename). A volume that already has a draft is said, with Make it a new version of
that draft, or Cancel. Every function that would ask takes the answer (tests). Rules only; nothing leaves the PC."""
from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QInputDialog, QMessageBox, QVBoxLayout

import diag
import draftof as DO
from . import design as D
from counted import s as _pl

NEW = "*new"
AS_VERSION = "Make it a new version of that draft"


def _M(page):
    R = getattr(page.host, "review", None)
    return getattr(R, "M", None) if R is not None else None


def _session(page):
    ap = getattr(page.host, "acronym_page", None)
    return getattr(ap, "session", None) if ap is not None else None


def names_follow(host, lib, change=None):
    """D109: change() Documents, and every draft whose name that changed keeps its acronym work (draftnames.follow). The
    names are looked at before it too, so the work's name is known. Names that can't be moved now (a full disk) stop
    nothing else: the next look at Documents goes on from there. Returns {document id: what moved}."""
    import draftnames as DN
    ap = getattr(host, "acronym_page", None)
    s, path = getattr(ap, "session", None), getattr(host, "effort_path", "") or ""

    def follow():
        try:
            return DN.follow(host.ws, s, lib, path)
        except Exception:  # noqa: BLE001
            diag.swallowed()
            return {}
    if change is not None:
        follow()
        change()
    return follow()


class DraftOf(QDialog):
    """One question: the volume a draft is of."""

    def __init__(self, page, d, current=None):
        super().__init__(page)
        self.setWindowTitle("Draft of")
        self.setMinimumWidth(420)
        v = QVBoxLayout(self)
        v.addWidget(D.label(f"{d.get('name') or 'This document'} is a draft of:", None))
        self.box = QComboBox(); self.box.setAccessibleName("Draft of")
        M = _M(page)
        if current is None and DO.start(M) is None:
            self.box.addItem(DO.PICK, None)
        self.box.addItem("The whole response", DO.WHOLE)
        for n in DO.options(M, page.lib):
            self.box.addItem(n, n)
        self.box.addItem("New volume...", NEW)
        self.box.setCurrentIndex(max(0, self.box.findData(current if current is not None else DO.start(M))))
        v.addWidget(self.box)
        bb = QDialogButtonBox()
        self.ok = bb.addButton("OK", QDialogButtonBox.AcceptRole)
        bb.addButton(QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        v.addWidget(bb)
        self.box.currentIndexChanged.connect(lambda _i: self.ok.setEnabled(self.box.currentData() is not None))
        self.ok.setEnabled(self.box.currentData() is not None)

    def value(self, name=None):
        got = self.box.currentData()
        if got != NEW:
            return got
        if name is None:
            name, ok = QInputDialog.getText(self, "New volume", "Name of the volume:")
            name = name if ok else ""
        return " ".join((name or "").split()) or None


def choose(page, d, current=None, answer=None, run=True):
    """The volume picked, or None (Cancel). answer (tests): the value, or a new volume's name."""
    if answer is not None:
        return answer
    dlg = DraftOf(page, d, current)
    page._draftof = dlg
    if not run or dlg.exec() != QDialog.Accepted:
        return None
    return dlg.value()


def _taken(page, d, other, value, answer=None):
    """A volume that already has a draft: AS_VERSION or None (Cancel). answer (tests): the button's words."""
    if answer is not None:
        return answer if answer == AS_VERSION else None
    mb = QMessageBox(page)
    mb.setWindowTitle("Draft of")
    mb.setText(f"{DO.words(value)} already has a draft: {other.get('name') or DO.label(value)}. "
               f"Make {d.get('name') or 'this document'} a new version of that draft?")
    yes = mb.addButton(AS_VERSION, QMessageBox.AcceptRole)
    mb.addButton(QMessageBox.Cancel)
    mb.exec()
    return AS_VERSION if mb.clickedButton() is yes else None


def _done(page, text):
    page.host.toast(text)
    page.fill_tree(); page.fill()


def tick(page, d, answer=None, taken=None):
    """Draft ticked on d: Draft of is asked first. Returns True when d is a draft now (its own, or a new version of
    the draft its volume already has), False when Cancel left it unticked."""
    import draftrename as DR
    import draftvols as DVL
    lib = page.lib
    value = choose(page, d, None, answer)
    if value is None:
        return False
    other = DO.taken(lib, value, but=d["id"])
    if other is not None:
        if _taken(page, d, other, value, taken) != AS_VERSION:
            return False
        try:
            names_follow(page.host, lib)
            d["draft"] = True
            DR.merge(lib, page.host.ws, _session(page), d, other, page.host.effort_path)
        except Exception:  # noqa: BLE001  4.378.0 (D108): a full disk
            diag.swallowed()
            if lib.doc(d["id"]) is not None:
                d.pop("draft", None)
            page.host.toast(f"It could not be made a new version of {other.get('name')}. Nothing was lost.")
            return False
        _done(page, f"{d.get('name')} is now a newer version of {other.get('name')}, the draft of {DO.words(value)}.")
        return True
    was = {k: d[k] for k in ("volume", "draft") if k in d}
    try:
        DO.set_volume(lib, d, value, save=False)
        names_follow(page.host, lib, lambda: DVL.set_draft(lib, d, True))
    except Exception:  # noqa: BLE001  4.378.0 (D108)
        diag.swallowed()
        d.pop("volume", None); d.pop("draft", None); d.update(was)
        page.host.toast(f"{d.get('name') or 'The document'} could not be made a draft. Nothing was lost.")
        return False
    return True


def change(page, d, answer=None, taken=None, run=True):
    """Draft of... on a draft: its volume changed, and its work moves to the new name. Returns the new name, or None."""
    import draftrename as DR
    lib = page.lib
    if d is None or not d.get("draft"):
        return None
    value = choose(page, d, d.get("volume") or DO.WHOLE, answer, run)
    if value is None or DO.label(value) == DO.name_of(lib, d):
        return None
    other = DO.taken(lib, value, but=d["id"])
    try:
        if other is not None:
            if _taken(page, d, other, value, taken) != AS_VERSION:
                return None
            names_follow(page.host, lib)
            n = DR.merge(lib, page.host.ws, _session(page), d, other, page.host.effort_path)
            _done(page, f"{d.get('name')} is now a newer version of {other.get('name')}, the draft of {DO.words(value)}."
                  + (f" Its {n['checks']} check{_pl(n['checks'])} went with it." if n["checks"] else ""))
            return DO.name_of(lib, other)
        n = names_follow(page.host, lib, lambda: DO.set_volume(lib, d, value)).get(d["id"]) or {"checks": 0}
        now = DO.name_of(lib, d)
    except Exception:  # noqa: BLE001
        diag.swallowed()
        page.host.toast("Draft of could not be changed. Nothing was lost.")
        return None
    _done(page, f"{d.get('name')} is now the draft of {DO.words(value)}."
          + (f" Its {n['checks']} check{_pl(n['checks'])} went with it." if n["checks"] else ""))
    return now
