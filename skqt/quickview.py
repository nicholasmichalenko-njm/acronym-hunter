"""Quick work in the window (4.93.0; quickhomes holds the rules): a Quick tool that starts with no effort open makes a
home named after the file, with nothing asked, and opens it; Move to an effort... is one small window (the effort's
name, filled in from the home's, and Saved in, chosen by the person: decisions 184, 185) that makes the home an effort.
The move goes by an effort package, as naming Unfiled did (skqt/unfiledview), so every path follows: the documents,
every mark in Shred, the matrix's setup, the record. Nothing is read again. A copy of the home's folder is kept in the
new effort's backups before the home's own folder goes. Every function that would ask takes the answer (tests).
Rules only (No AI); nothing leaves the PC."""
import datetime, os, shutil

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLineEdit, QVBoxLayout

import diag
import homes as HM
import quickhomes as QH
from . import design as D

TITLE = "Move to an effort"
BUTTON = "Move to an effort..."


def start(host, paths):
    """Make a home named after the first file and open it. Returns its name, or None (the status line says why)."""
    import app_gui
    try:
        name = QH.make(host.efforts, app_gui.DATA_DIR, paths)
    except OSError:
        diag.swallowed()
        host.status("The work could not be kept: Stationkeeper's own folder could not be written.")
        return None
    host.fill_efforts()
    if not host.open_effort(name):
        return None
    host.effort_box.setCurrentText(name)
    diag.activity("quick_home_made")
    return name


def counts(host):
    """(documents, shredded, total) of the home open now."""
    docs = shredded = total = 0
    try:
        import docversions as DV
        docs = len(DV.Library(host.ws.p("documents")).load().all)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    try:
        R = host.assign_page.R
        if R is not None and R.M is not None and R.M.items:
            import compliance as C
            pg = C.progress(R.M.items)
            shredded, total = pg["decided"], pg["total"]
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return docs, shredded, total


def name_problem(registry, quick, name):
    """'' when the effort can take the name; the home's own name is free to keep."""
    name = " ".join((name or "").split())
    if name and name.casefold() == (quick or "").casefold():
        return ""
    return HM.check_new(registry, name, "effort")


class MoveDialog(QDialog):
    """Move to an effort: what moves, the effort's name, and where it is saved."""

    def __init__(self, host, quick, holds=""):
        super().__init__(host)
        from .starteffort import SavedIn
        self.host, self.quick = host, quick
        self.setWindowTitle(TITLE); self.setMinimumWidth(520)
        v = QVBoxLayout(self)
        self.what = D.label(f"{quick}: {holds}. All of it moves, and nothing is read again." if holds else f"{quick}", None)
        self.what.setWordWrap(True); v.addWidget(self.what)
        v.addWidget(D.label("Effort name", "label"))
        self.name = QLineEdit(quick); v.addWidget(self.name)
        v.addWidget(D.label("Saved in", "label"))
        self.saved = SavedIn(host); v.addWidget(self.saved)
        self.reason = D.label("", "warn"); v.addWidget(self.reason)
        bb = QDialogButtonBox()
        self.go = bb.addButton("Move", QDialogButtonBox.AcceptRole)
        bb.addButton(QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        v.addWidget(bb)
        self.name.textChanged.connect(lambda _t: self.check())
        self.saved.changed.connect(self.check)
        self.check()

    def why(self):
        from .starteffort import saved_in_problem
        return name_problem(self.host.efforts, self.quick, self.name.text()) or saved_in_problem(self.host, self.saved.folder())

    def check(self):
        why = self.why()
        self.reason.setText(why); self.reason.setVisible(bool(why))
        self.go.setEnabled(not why)
        return why

    def values(self):
        return " ".join(self.name.text().split()), self.saved.folder()


def ask_move(host, quick=None, answer=None):
    """Ask the effort's name and where it is saved, then move. quick: the home (the open one when None). answer
    (tests): (name, folder). Returns the effort's name, or None."""
    h = host
    quick = quick or (h.effort_name if h.ws is not None else "")
    if not QH.is_quick(h.efforts, quick):
        h.status("Nothing here is waiting to be moved to an effort.")
        return None
    if answer is None:
        if (h.ws is None or h.effort_name != quick) and not h.open_effort(quick):
            return None
        d = MoveDialog(h, quick, QH.holds_text(*counts(h)))
        if d.exec() != QDialog.Accepted:
            return None
        answer = d.values()
    return move(h, quick, answer[0], answer[1])


def move(host, quick, name, folder):
    """The home named quick becomes the effort named name, in its own folder inside folder. Returns the name, or None
    (the status line says why, and the home is as it was)."""
    import app_gui
    import effort as E
    import effortfolders as EF
    import effortpkg as P
    import effortrec as RR
    import workspace as W
    from .starteffort import list_path, saved_in_problem
    h = host
    name = " ".join((name or "").split())
    why = name_problem(h.efforts, quick, name) or saved_in_problem(h, folder)
    if why:
        h.status(why)
        return None
    new_list = list_path(folder, name)
    dest = os.path.dirname(new_list)
    if os.path.exists(dest) and os.listdir(dest):
        h.status(f"A folder for {name} is already there. Pick another name or another folder.")
        return None
    if (h.ws is None or h.effort_name != quick) and not h.open_effort(quick):
        return None
    h.save_now()
    docs, shredded, total = counts(h)
    info = dict(h.efforts.get(quick) or {})
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    pkg = os.path.join(app_gui.SANDBOX_TEMP, f"quick-{stamp}{P.EXT}")
    try:
        man = h.record_page.save_package(pkg, library="all")
        if not man:
            return None
        old_folder = os.path.dirname(info.get("path", ""))
        h.close_effort()
        got = P.unpack(man["path"], dest, W.data_dir_for, list_name=os.path.basename(new_list))
        P.repoint(got["data"], got["customer_dir"], got["matrix"], got.get("moved"))
    except Exception as e:  # noqa: BLE001
        diag.swallowed()
        h.status(f"It could not be moved ({type(e).__name__}). Nothing changed: it is still kept in {quick}.")
        h.open_effort(quick)
        return None
    finally:
        try:
            os.remove(pkg)
        except OSError:
            pass
    h.efforts.forget(quick)
    EF.create_all(got["list"])
    h.efforts.put(name, path=got["list"], customer_dir=got["customer_dir"] or EF.folder(got["list"], "customer"),
                  volumes_dir=got["volumes_dir"] or EF.folder(got["list"], "volumes"), first_use=info.get("first_use", "volume"))
    try:
        L = E.EffortList(got["list"]).load()
        L.name = name; L.pending = True; L.save()
    except Exception:  # noqa: BLE001
        diag.swallowed()
    keep = os.path.join(got["data"], "backups", f"{QH.FOLDER} before it became {os.path.basename(dest)} {stamp}.zip")
    _retire(old_folder, keep)
    h.fill_efforts()
    if not h.open_effort(name):
        return None
    try:
        RR.Record(h.ws.root).log("effort", f"Moved from Quick tools ({len(man.get('files', {}))} files); it was kept as {quick}", save=True)
        __import__("datum").record_start(h.ws, h.config_dir)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    h.effort_box.setCurrentText(name)
    diag.activity("quick_home_moved", n=docs)
    h.go("assign" if docs else "overview")
    h.toast(QH.moved_text(quick, name, docs, shredded, total))
    return name


def _retire(folder, keep_zip):
    """The home's own folder goes once a copy of it is kept; with no copy it stays where it is."""
    import app_gui
    if not folder or not os.path.isdir(folder):
        return False
    root = os.path.normcase(os.path.abspath(QH.quick_dir(app_gui.DATA_DIR)))
    if not os.path.normcase(os.path.abspath(folder)).startswith(root + os.sep):
        return False
    try:
        import effortpkg as P
        os.makedirs(os.path.dirname(keep_zip), exist_ok=True)
        P.backup_folder(folder, keep_zip)
        if not os.path.isfile(keep_zip):
            return False
        shutil.rmtree(folder)
        return True
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return False
