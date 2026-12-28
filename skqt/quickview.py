"""Quick work in the window (4.93.0; quickhomes holds the rules): a Quick tool that starts with no effort open makes a
home named after the file, with nothing asked, and opens it; Move to an effort... is one small window (the effort's
name, filled in from the home's, and Saved in, chosen by the person: decisions 184, 185) that makes the home an effort.
The move goes by an effort package, as naming Unfiled did (skqt/unfiledview), so every path follows: the documents,
every mark in Shred, the matrix's setup, the record. Nothing is read again. A copy of the home's folder is kept in the
new effort's backups before the home's own folder goes. Every function that would ask takes the answer (tests).

4.94.0: the same window offers the efforts that already exist (Move to: A new effort, then each effort by name). Picked,
the name and Saved in are not asked: the work is laid into that effort (quickcarry), a piece it has already marked
keeping its mark, and its Shred opens on the work. A copy of the effort from before, and of the home, is kept in the
effort's backups.

4.106.0: the Word files Make a Word file from a PDF made (the home's Redlines folder) move too, into a new effort and
into one that exists, and a move of such work opens Redlining on it, not an empty Shred.
Rules only (No AI); nothing leaves the PC."""
import datetime, os, shutil

from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QLineEdit, QVBoxLayout

import diag
import homes as HM
import quickhomes as QH
from . import design as D

TITLE = "Move to an effort"
BUTTON = "Move to an effort..."
NEW = "A new effort"


def targets(registry):
    """The efforts the work can move into: every effort on this PC, by name (not a program, not archived)."""
    import programs as PG
    return sorted(PG.effort_names(registry), key=str.casefold)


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


def word_files(host):
    """How many Word files the home open now has made from its PDFs (4.106.0), in its Redlines folder."""
    try:
        return len(QH.word_files(getattr(host, "effort_path", "") or "")) if host.ws is not None else 0
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return 0


def volumes(host):
    """How many volumes the home open now holds for its Submission Check (4.108.0)."""
    try:
        return len(host.ws.get("submission_volumes", []) or []) if host.ws is not None else 0
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return 0


def holds(host):
    """What the home open now holds, in words: its documents, how far Shred is, the Word files made, the volumes."""
    return QH.holds_text(*counts(host), copies=word_files(host), volumes=volumes(host))


def _markups_only(host):
    """Every Word file in the home's Redlines folder is Reviewer markups' own (4.107.0)."""
    try:
        import effortfolders as EF
        from . import quickmarkups as QM
        return QM.only_markups(EF.folder(getattr(host, "effort_path", "") or "", "redlines", make=False))
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return False


def land(host, docs, total, copies, doc_id="", markups=False, vols=0):
    """The page a move opens on: Shred when anything was read for it, Redlining when the work is a Word file made
    from a PDF (4.106.0: no page that looks empty), the Overview with no document. doc_id: the row to select.
    vols (4.108.0): work that is only a Submission Check's volumes opens Submission Check."""
    h = host
    if vols and not docs and not copies:
        h.go("finalcheck")
        return "finalcheck"
    if copies and not total and markups:                 # 4.107.0: Reviewer markups' own Word files: its page, not Redlining
        h.go("markups"); h.markups_page.show_files(True)      # 4.359.0: the Word files are behind the comments
        return "markups"
    if copies and not total:
        h.go("redline")
        try:
            rows = h.redline_page.rows + list(getattr(h.redline_page, "sugg", []))     # 4.235.0: suggested rows too
            h.redline_page.select(doc_id if any(r[0] == doc_id for r in rows) else (rows[0][0] if rows else ""))
        except Exception:  # noqa: BLE001
            diag.swallowed()
        return "redline"
    h.go("assign" if docs else "overview")
    return "assign" if docs else "overview"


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
        self.holds = holds
        self.what = D.label("", None)
        self.what.setWordWrap(True); v.addWidget(self.what)
        self.to_label = D.label("Move to", "label"); v.addWidget(self.to_label)
        self.to = QComboBox(); self.to.addItem(NEW, "")
        for n in targets(host.efforts):
            self.to.addItem(n, n)
        v.addWidget(self.to)
        self.to_label.setVisible(self.to.count() > 1); self.to.setVisible(self.to.count() > 1)   # no effort yet: nothing to pick
        self.name_label = D.label("Effort name", "label"); v.addWidget(self.name_label)
        self.name = QLineEdit(quick); v.addWidget(self.name)
        self.saved_label = D.label("Saved in", "label"); v.addWidget(self.saved_label)
        self.saved = SavedIn(host); v.addWidget(self.saved)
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
        """The effort picked, or '' for a new one."""
        return self.to.currentData() or ""

    def pick(self, name):
        i = self.to.findData(name or "")
        if i >= 0:
            self.to.setCurrentIndex(i)
        return i >= 0

    def picked(self):
        t = self.target()
        for w in (self.name_label, self.name, self.saved_label, self.saved):
            w.setVisible(not t)
        lead = f"{self.quick}: {self.holds}. " if self.holds else f"{self.quick}. "
        self.what.setText(lead + (f"All of it moves into {t}, and nothing is read again. A piece {t} has already marked keeps its mark."
                                  if t else "All of it moves, and nothing is read again."))
        self.check()

    def why(self):
        from .starteffort import saved_in_problem
        if self.target():
            return ""
        return name_problem(self.host.efforts, self.quick, self.name.text()) or saved_in_problem(self.host, self.saved.folder())

    def check(self):
        why = self.why()
        self.reason.setText(why); self.reason.setVisible(bool(why))
        self.go.setEnabled(not why)
        return why

    def values(self):
        return " ".join(self.name.text().split()), self.saved.folder()


def ask_move(host, quick=None, answer=None):
    """Ask where it moves (a new effort: its name and where it is saved; or an effort that exists), then move. quick:
    the home (the open one when None). answer (tests): (name, folder), or {"into": effort}. Returns the effort's name,
    or None."""
    h = host
    quick = quick or (h.effort_name if h.ws is not None else "")
    if not QH.is_quick(h.efforts, quick):
        h.status("Nothing here is waiting to be moved to an effort.")
        return None
    if answer is None:
        if (h.ws is None or h.effort_name != quick) and not h.open_effort(quick):
            return None
        d = MoveDialog(h, quick, holds(h))
        if d.exec() != QDialog.Accepted:
            return None
        answer = {"into": d.target()} if d.target() else d.values()
    if isinstance(answer, dict):
        return move_into(h, quick, answer.get("into", ""))
    return move(h, quick, answer[0], answer[1])


def move_into(host, quick, target):
    """The home named quick is laid into the effort named target (quickcarry), which then opens on Shred. Returns the
    effort's name, or None (the status line says why; the home is as it was)."""
    import compliance as C
    import quickcarry as QC
    h = host
    if target not in targets(h.efforts) or not QH.is_quick(h.efforts, quick):
        h.status("Pick an effort to move it to.")
        return None
    if (h.ws is None or h.effort_name != quick) and not h.open_effort(quick):
        return None
    h.save_now()
    docs, shredded, total = counts(h)
    made = word_files(h)                                # 4.106.0: the Word files made from its PDFs move too
    mk = _markups_only(h)                               # 4.107.0: all of them Reviewer markups' own
    nv = volumes(h)                                     # 4.108.0: the Submission Check's volumes move too
    info = dict(h.efforts.get(quick) or {})
    h.close_effort()
    if not h.open_effort(target):                       # held by another window or person: nothing changes
        h.status(f"{target} could not be opened, so nothing moved: it is still kept in {quick}.")
        h.open_effort(quick)
        return None
    h.save_now()
    mpath = (h.ws.get("compliance_path") or "") or h.out_path("compliance_matrix")
    tinfo = dict(h.efforts.get(target) or {})
    data = h.ws.root
    h.close_effort()
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    try:
        QC.keep_copy(tinfo, mpath, os.path.join(data, "backups", f"{programs_safe(target)} before {QH.FOLDER} moved in {stamp}.zip"))
        out = QC.carry(h.efforts, target, quick, mpath, who=getattr(h, "my_name", None) or None)
    except C.Locked:
        out = {"ok": False, "why": f"{target}'s matrix is open in Excel. Close it and move again: nothing of Shred moved, and it is still kept in {quick}."}
    except Exception as e:  # noqa: BLE001
        diag.swallowed()
        out = {"ok": False, "why": f"It could not all be moved ({type(e).__name__}). It is still kept in {quick}, and a copy of {target} "
                                   "from before is in its backups."}
    if not out.get("ok"):
        h.open_effort(quick)
        h.status(out.get("why", "Nothing moved."))
        return None
    h.efforts.forget(quick)
    _retire(os.path.dirname(info.get("path", "")), os.path.join(data, "backups", f"{QH.FOLDER} before it moved into {programs_safe(target)} {stamp}.zip"))
    h.fill_efforts()
    if not h.open_effort(target):
        return None
    h.effort_box.setCurrentText(target)
    diag.activity("quick_home_moved_into", n=docs)
    f = next(iter(out.get("moved_files") or []), "")
    if land(h, docs, total, made, _doc_of_file(h, f), mk, nv) == "assign":
        try:                                            # Shred opens on the work that moved, not on the effort's first document
            pg = h.assign_page
            if docs and pg.R is not None and f in pg.R.files() and pg.files.currentText() != f:
                pg.files.setCurrentText(f)
        except Exception:  # noqa: BLE001
            diag.swallowed()
    holds = QH.holds_text(docs, shredded, total, made, nv)
    full = QC.moved_text(quick, target, out["documents"].get("same", 0), out["pieces"], len(out.get("review") or []), holds)
    kept = (out.get("word_files") or {}).get("kept", 0)
    if kept:                                            # a Word file of that name was already the effort's: the effort's stays
        full += f" {target} already had {'a Word file' if kept == 1 else f'{kept} Word files'} of that name: its own stayed."
    short = QC.moved_text(quick, target, 0, {}, 0, holds)
    h.toast(short)                                      # the notice stays one short line; the status line says the rest
    if full != short:
        h.status(full)
    return target


def _doc_of_file(host, file):
    """The id of the effort's document whose newest file has this name ('' when none)."""
    try:
        import docversions as DV
        return next((d["id"] for d in DV.Library(host.ws.p("documents")).load().all
                     if d.get("versions") and d["versions"][-1].get("file") == file), "") if file else ""
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return ""


def programs_safe(name):
    import programs as PG
    return PG.safe_name(name) or "effort"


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
    made = word_files(h)
    mk = _markups_only(h)
    nv = volumes(h)                                     # 4.108.0: carried in the package's settings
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
    try:                                                # 4.106.0: the package does not hold the Redlines folder; it is laid in
        import quickcarry as QC                         # here, before the home's own folder goes
        QC.word_files(info.get("path", ""), got["list"])
    except Exception:  # noqa: BLE001  the copy kept in the new effort's backups still holds them
        diag.swallowed()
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
    land(h, docs, total, made, markups=mk, vols=nv)
    h.toast(QH.moved_text(quick, name, docs, shredded, total, made, nv))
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


TAKE_AWAY = "Take away"


def take_away(h, name):
    """4.132.0 (open item 52 m): an empty quick home taken off Recent work. Only one that holds nothing and is not open;
    its folder goes once a copy of it is kept in the app's backups (as a move does). Returns True when it went."""
    import app_gui
    if not name or not QH.is_quick(h.efforts, name):
        return False
    if h.ws is not None and h.effort_name == name:
        h.status(f"{name} is open. Open another effort or close it first, then take it away.")
        return False
    if not QH.empty(h.efforts, name):
        h.status(f"{name} holds work: move it to an effort instead. Only work that holds nothing can be taken away.")
        return False
    import datetime
    info = h.efforts.get(name) or {}
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H%M")
    folder = os.path.dirname(info.get("path", ""))
    keep = os.path.join(app_gui.DATA_DIR, "backups", f"{QH.FOLDER} {programs_safe(name)} taken away {stamp}.zip")
    if folder and os.path.isdir(folder) and not _retire(folder, keep):
        h.status(f"{name} could not be taken away: its folder is in use. Nothing changed.")
        return False
    h.efforts.forget(name)
    diag.activity("quick_home_taken_away")
    h.toast(f"{name} is taken away. It held nothing.")
    return True
